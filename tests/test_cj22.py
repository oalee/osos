"""Offline J14. Real HTTP framing, image codecs and queue serialization, no service or disk."""
from base64 import b64decode
from collections import defaultdict, deque
from contextlib import nullcontext
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from PIL import Image, PngImagePlugin

from say_fixture import request, server
from say import findings, notes, receipts, status_page
from tools import contribution_door as door, privacy_scan

sys.path.insert(0, str(notes.ROOT / "tools"))
sys.path.insert(0, str(notes.ROOT / "editor"))
import test_cjp1 as review
import tasks

PAGE = "/en/learn/missing/"
BASE = dict(lang="en", do="fault", on=PAGE, text="Next lesson leads to a missing page.")
TYPE = "multipart/form-data; boundary=----fixture"
FORM = "application/x-www-form-urlencoded"


def encoded(fields, image=None, *, duplicate=False, filename="Private-location.jpg"):
    parts = [(f'name="{k}"\r\n\r\n{v}').encode() for k,v in fields.items()]
    if image is not None:
        part = f'name="screenshot"; filename="{filename}"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + image
        parts.extend([part] * (2 if duplicate else 1))
    return b"".join(b'------fixture\r\nContent-Disposition: form-data; ' + p + b'\r\n' for p in parts) + b'------fixture--\r\n'


def sample(fmt="JPEG"):
    out = BytesIO()
    exif = Image.Exif()
    exif[34853] = {1:"N", 2:(52.,22.,15.), 3:"E", 4:(4.,53.,30.)}
    exif[315] = "Private author"
    exif[274] = 6
    info = PngImagePlugin.PngInfo()
    info.add_text("Location", "Private place")
    info.add_itxt("XML:com.adobe.xmp", "Private position", zip=True)
    pixels = Image.new("RGB", (37, 19), (100, 50, 20))
    pixels.save(out, fmt, exif=exif, pnginfo=info, icc_profile=b"Private profile")
    return out.getvalue()


def send(image, fields=BASE, **options):
    return request("/say?note", encoded(fields, image, **options), content_type=TYPE)


def get(mode="fault", on=PAGE):
    code, body = request("/say?note&" + urlencode(dict(lang="en", do="fault", on=on, mode=mode)))
    assert code == 200, body
    return BeautifulSoup(body.decode(), "html.parser")


class Findings(unittest.TestCase):
    def setUp(self):
        self.rows = []
        self.settings = dict(note_kinds={"preview":["fault"]}, receipt_withdraw=True,
                             finding_uploads={"preview":True}, answer_days=9)
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC="fixture"))
        self.enterContext(patch.multiple(server, SITE="preview", HITS=defaultdict(deque), PENDING="memory-only"))
        self.enterContext(patch.object(notes, "settings", return_value=self.settings))
        self.enterContext(patch.object(notes, "EDITOR", read_text=lambda **kw: '{"features":{"reader_reports":true}}'))
        self.enterContext(patch.object(privacy_scan, "words", return_value=["private word"]))
        self.enterContext(patch.object(notes, "locked", side_effect=lambda *a: nullcontext(self.rows)))
        self.enterContext(patch.object(notes, "append_line", side_effect=lambda _, line: self.rows.append(json.loads(line))))

    def test_location_removed_before_storage(self):
        for fmt in ("PNG","JPEG"):
            raw = sample(fmt)
            with Image.open(BytesIO(raw)) as original:
                self.assertIn(2, original.getexif().get_ifd(34853))
            code, response = send(raw)
            self.assertEqual(code, 201, response)
            receipt = BeautifulSoup(response, "html.parser").select_one("#code")["value"]
            row = self.rows[-1]
            self.assertTrue(row["private"])
            self.assertEqual(row["receipt_hash"], receipts.digest(receipt))
            self.assertEqual(row["target"], PAGE)
            self.assertNotIn("Private", json.dumps(row))
            self.assertNotIn(row["screenshot_png"].encode(), response)
            clean = b64decode(row["screenshot_png"], validate=True)
            self.assertNotIn(b"Private", clean)
            with Image.open(BytesIO(clean)) as result:
                self.assertEqual((result.format, result.size, result.mode), ("PNG", (19, 37), "RGB"))
                self.assertFalse(result.getexif())
                self.assertFalse(result.info)
                self.assertLess(abs(result.getpixel((0,0))[0] - 100), 4)

    def test_refuse_whole_submission(self):
        raw = sample()
        for bad in (b"", b"bad", b"<svg/>", b"%PDF-1.6", raw[:90], sample("PNG")[:-30], b"x"*(findings.MAX_FILE+1)):
            code, response = send(bad)
            self.assertEqual(code, 400)
            self.assertIn(b"Nothing was sent", response)
        with patch.object(findings, "MAX_PIXELS", 5):
            self.assertEqual(send(raw)[0], 400)
        with patch.object(Image.Image, "save", side_effect=OSError):
            self.assertEqual(send(raw)[0], 400)
        self.assertEqual(send(raw, duplicate=True)[0], 400)
        self.assertEqual(send(raw, filename="")[0], 400)
        self.assertEqual(request("/say?note", b"x"*(findings.MAX_BODY+1), content_type=TYPE)[0],413)
        self.assertEqual(request("/say?note", encoded(BASE,raw)[:-9], content_type=TYPE)[0],400)
        self.assertEqual(self.rows, [])

    def test_still_pixels_only(self):
        out = BytesIO()
        frame = Image.new("RGBA", (8,8), (1,2,3,0))
        frame.save(out, "PNG")
        clean = b64decode(findings.clean(out.getvalue()))
        self.assertEqual(Image.open(BytesIO(clean)).getpixel((0,0)), (255,255,255))
        out = BytesIO()
        frame.save(out, "PNG", save_all=True, append_images=[Image.new("RGBA", (8,8), "red")])
        self.assertEqual(send(out.getvalue())[0], 400)
        self.assertFalse(self.rows)

    def test_switches_origin_and_limits(self):
        raw = sample()
        self.assertFalse(findings.uploads({}, "preview"))
        self.assertFalse(findings.uploads(self.settings, "live"))
        self.assertEqual(request("/say?note",encoded(BASE,raw),content_type=TYPE,origin="https://other.invalid")[0],403)
        self.assertEqual(request("/say?status",encoded(BASE,raw),content_type=TYPE)[0],403)
        with patch.object(server, "limited", return_value=True):
            self.assertEqual(send(raw)[0],429)
        with patch.object(findings, "clean", side_effect=AssertionError):
            for change in (dict(do="error"), dict(lang="fa"), dict(on="/en/wlf-paper/"),
                           dict(on="https://other.invalid/en/"), dict(on="/en/../etc/"), dict(screenshot_png="x")):
                self.assertEqual(send(raw,dict(BASE, **change))[0],400)
            self.settings["finding_uploads"]["preview"] = False
            self.assertFalse(get().select("[type=file]"))
            self.assertEqual(send(raw)[0],403)
            self.settings["finding_uploads"]["preview"] = True
            self.settings["note_kinds"]["preview"] = []
            self.assertEqual(send(raw)[0],403)
        self.assertFalse(self.rows)

    def test_no_script_forms_and_scans(self):
        doc = get()
        self.assertEqual(doc.form["enctype"], "multipart/form-data")
        self.assertEqual(doc.select_one("input[type=file]")["name"], "screenshot")
        self.assertEqual(doc.select_one("[name=on]")["value"], PAGE)
        self.assertFalse(doc.select("script, [onsubmit]"))
        self.assertIn("9 days", doc.text)
        self.assertEqual(send(b"", filename="")[0],201)
        self.assertNotIn("screenshot_png", self.rows[0])
        self.assertIn("I saw this too", get().text)
        self.assertEqual(request("/say?note",urlencode(dict(lang="en",do="fault",on=PAGE,metoo="yes")).encode(),content_type=FORM)[0],201)
        self.assertEqual(self.rows[0]["group"], self.rows[1]["group"])
        for mode, fields in [("journey", dict(role="Student", device="Phone", tried="Start the next lesson")),
                             ("design",dict(affected="Students", unchanged="They lose their place"))]:
            doc = get(mode, "")
            data = dict(BASE, mode=mode, **fields)
            for key in ["on", *fields]:
                self.assertTrue(doc.select_one(f"[name={key}][required]"))
            self.assertEqual(send(sample(),dict(data, **{next(iter(fields)):"@unsafe"}))[0],400)
            self.assertEqual(send(sample(),dict(BASE,mode=mode))[0],400)
            self.assertEqual(send(sample(),data)[0],201)
            self.assertEqual(self.rows[-1]["finding"],mode)
            self.assertNotEqual(self.rows[0]["group"], self.rows[-1]["group"])
        self.assertEqual(len(self.rows),4)

    def test_author_detail_only(self):
        self.assertEqual(send(sample())[0],201)
        box = review.Inbox()
        self.addCleanup(box.doCleanups)
        box.setUp()
        box.rows = self.rows
        row = box.rows[0]
        view = review.review.present(box.store, review.AUTHOR)
        self.assertNotIn("screenshot_png", json.dumps(view))
        group, = view["waiting"]
        self.assertEqual(group["lane"], "Platform")
        detail = review.review.present(box.store, review.AUTHOR, group["group"])
        self.assertEqual(detail["items"][0]["screenshot_png"], row["screenshot_png"])
        box.grant.update(scopes=["language:en"], kinds=["fault"])
        self.assertFalse(review.review.present(box.store, review.MAINT)["waiting"])
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.assertFalse(review.review.present(box.store, review.AUTHOR)["waiting"])
        with self.assertRaises(ValueError):
            box.send("accept")
        box.send("accept", note="Fixed in the December release.")
        box.flush()
        self.assertFalse(box.rows)
        original, = box.book.execute("SELECT original FROM decisions").fetchone()
        self.assertNotIn("screenshot_png", original)
        result = box.answers[row["receipt_hash"]]
        page = status_page.page("en", 9, result)
        self.assertIn("Fixed in the December release.", page)
        self.assertNotIn(row["screenshot_png"], page)
        self.assertEqual(box.draft.commits, [])

    def test_entries(self):
        page = "<body><main></main></body>"
        with patch.object(door,"live_kinds",return_value={"fault"}):
            footer = door.finding_footer(page, PAGE+"index.html")
            self.assertEqual(door.finding_footer(footer,PAGE+"index.html"),footer)
            self.assertIn("Was something hard to use here?",footer)
            self.assertIn("on=%2Fen%2Flearn%2Fmissing%2F",footer)
            for path in ("/fa/index.html", "/en/wlf-project/index.html", "/en/../index.html",
                         "/en/home/example/index.html", "/en/c123456789/index.html"):
                self.assertEqual(door.finding_footer(page,path),page)
            with patch.object(tasks,"write_page") as write:
                tasks.render(Path("."),"design",[])
                self.assertIn("mode=journey",write.call_args_list[0].args[4])
        with patch.object(door,"live_kinds",return_value=set()):
            self.assertEqual(door.finding_footer(footer,PAGE+"index.html"),page)


if __name__ == "__main__":
    unittest.main()
