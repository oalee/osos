"""HTTP boundaries shared by the loopback editor and reader intake."""
import ipaddress
import re


PROXIES = {"127.0.0.1", "::1"}
# Keep local filesystem references and private account or review identifiers
# out of material that can be promoted to a public page.
PRIVATE_DETAIL = re.compile(
    r"(?:file://|[a-z]:\\|(?<!\w)(?:~/(?!/)|/(?:home|users|tmp|root|var|mnt|srv|opt)/)"
    r"|\b(?:[ucsx](?:(?=[0-9a-f]*[a-f])[0-9a-f]{6,32}|[0-9]{6,12})|[0-9a-f]{24}|[0-9a-f]{32})\b)", re.I)


def public_record(row):
    """Recheck release rows before projecting them into search, credit or follows."""
    withheld = ("private", "blind", "withdrawn", "draft", "hidden", "held", "removed")
    return (not any(row.get(key) for key in (*withheld, "test", "test_account"))
            and "test account" not in str(row.get("role", "")).casefold()
            and row.get("status") not in (*withheld, "duplicate")
            and row.get("state") not in withheld
            and row.get("public", True) is True and row.get("listed", True) is True
            and row.get("visibility", "public") == "public")


def address(value):
    if "%" in value:  # no scoped addresses in HTTP forwarding headers
        raise ValueError
    ip = ipaddress.ip_address(value)
    return getattr(ip, "ipv4_mapped", None) or ip


def client(request):
    """One visitor key. Trust only the local site proxy and the local HTTPS edge."""
    try:
        peer = address(request.client_address[0])
    except ValueError:
        return "unknown"
    ip = peer
    if str(peer) in PROXIES:
        fields = request.headers.get_all("X-Forwarded-For", [])
        if len(fields) == 1:
            # Caddy normally sends one address. During a rolling upgrade the
            # old chain may also contain the HTTPS edge's loopback address.
            hops = fields[0].rsplit(",", 2)
            try:
                ip = address(hops[-1].strip())
                if str(ip) in PROXIES and len(hops) > 1:
                    ip = address(hops[-2].strip())
            except ValueError:
                ip = peer
    if ip.version == 6 and not ip.is_loopback:
        ip = ipaddress.ip_network((ip, 64), strict=False).network_address
    return str(ip)


def same_origin(headers, *, local=False):
    hosts = headers.get_all("Host", [])
    if len(hosts) != 1 or headers.get_all("Sec-Fetch-Site", ["same-origin"]) != ["same-origin"]:
        return False
    scheme = "http://" if local else "https://"
    return headers.get_all("Origin", []) == [scheme + hosts[0]]


def framed(headers, maximum):
    values = headers.get_all("Content-Length", [])
    return ("Transfer-Encoding" not in headers and len(values) == 1
            and len(headers.get_all("Content-Type", [])) <= 1
            and bool(re.fullmatch(r"[0-9]{1,8}", values[0])) and int(values[0]) <= maximum)


def form_parts(headers, raw, maximum):
    """Flat browser multipart forms only. Bound parts before any MIME decoding."""
    boundary = headers.get_boundary() or ""
    if not re.fullmatch(r"[a-zA-Z0-9'()+_,./:=?-]{1,70}", boundary):
        raise ValueError
    delimiter = b"--" + boundary.encode()
    if not raw.startswith(delimiter):
        raise ValueError
    parts = raw[len(delimiter):].split(b"\r\n" + delimiter, maximum + 1)
    if not 2 <= len(parts) <= maximum + 1 or parts.pop() not in (b"--", b"--\r\n"):
        raise ValueError
    for part in parts:
        header, sep, body = part.partition(b"\r\n\r\n")
        if not sep or len(header) > 2048:
            raise ValueError
        match = re.fullmatch(
            rb'\r\nContent-Disposition: form-data; name="([a-z_]+)"'
            rb'(?:; filename="([^"\r\n]*)"(?:\r\nContent-Type: [^\r\n]+)?)?', header, re.I)
        if not match:
            raise ValueError
        yield match[1].decode(), match[2], body
