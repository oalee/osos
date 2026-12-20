"""Private fault reports. Only freshly encoded pixels may enter the notes queue."""
from base64 import b64encode
from io import BytesIO
from threading import BoundedSemaphore

if __package__:
    from . import notes
else:
    import notes


MAX_FILE = 2 << 20
MAX_BODY = MAX_FILE + 24576
MAX_PIXELS = 8_000_000
READERS = BoundedSemaphore(2)
FIELDS = {"fault": (), "journey": ("role", "device", "tried"), "design": ("affected", "unchanged")}


class InvalidImage(ValueError):
    pass


def uploads(settings, site):
    gate = settings.get("finding_uploads")
    return isinstance(gate, dict) and gate.get(site) is True


def target(value, lang, host):
    # A broken page need not exist in the build. Check the address before echoing it.
    place = notes.target(value, lang, host)
    if notes.request_guard.PRIVATE_DETAIL.search(place[len(lang) + 1:]):
        raise ValueError
    return place


def multipart(headers, raw):
    """Accept the browser's flat form only. No spooling, transfer encodings or nested parts."""
    fields = {}
    image = None
    for key, filename, body in notes.request_guard.form_parts(headers, raw, 16):
        if key == "screenshot":
            if image is not None or filename is None or bool(filename) != bool(body) or len(body) > MAX_FILE:
                raise InvalidImage
            image = body
        else:
            if key in fields or filename is not None or len(body) > 8192:
                raise ValueError
            fields[key] = body.decode("utf-8")
    if fields.get("lang") != "en" or fields.get("do") != "fault" or "metoo" in fields:
        raise ValueError
    return fields, image


def clean(raw):
    """Decode one still JPEG or PNG, flatten transparency, then encode a fresh RGB PNG."""
    if not raw or len(raw) > MAX_FILE:
        raise InvalidImage
    try:
        # Optional dependency. Never fall back to keeping the upload.
        from PIL import Image, ImageOps

        with Image.open(BytesIO(raw), formats=("JPEG", "PNG")) as source:
            if (source.width * source.height > MAX_PIXELS or max(source.size) > 8192
                    or getattr(source, "n_frames", 1) != 1):
                raise InvalidImage
            if source.format == "PNG":
                with Image.open(BytesIO(raw), formats=("PNG",)) as check:
                    check.verify()
            source.load()
            ImageOps.exif_transpose(source, in_place=True)
            pixels = source.convert("RGBA")
            clean_image = Image.new("RGB", pixels.size, "white")
            clean_image.paste(pixels, mask=pixels.getchannel("A"))
            output = BytesIO()
            clean_image.save(output, format="PNG")
            if output.tell() > MAX_FILE:
                raise InvalidImage
            return b64encode(output.getvalue()).decode("ascii")
    except Exception as exc:
        # Decoder failures, including malformed metadata, must reject the entire report.
        raise InvalidImage from exc


def validate(mode, data, image):
    extra = {}
    for key in FIELDS[mode]:
        extra[key] = notes.join_requests.field(data.pop(key), 240)
        if not extra[key]:
            raise ValueError
    values = notes.validate(data)
    if values["metoo"] and (mode != "fault" or image):
        raise ValueError
    if extra:
        notes.scan({"text": "\n".join(extra.values())})
        values.update(finding=mode, **extra)
    if image:
        values["screenshot_png"] = clean(image)
    return values
