#!/usr/bin/env python3
"""Read-only static Farsi HTML audit. Pass the HTML root or its fa directory.

Counts are review hints, not a release gate. Use --json for all pages and
context samples. Redirects are checked separately from reading pages.
"""
import argparse
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

LETTER = r"[ء-غف-يپچژکگیۀ]"
FA = re.compile(LETTER)
ARABIC = re.compile("[يك]")
URL = re.compile(r"(?:https?://|www\.)\S+|[\w.+-]+@[\w.-]+|\b[\w.-]+\.[a-zA-Z]{2,}(?:/\S*)?")
EN = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*(?:[\s,.:;!?()–—]+[A-Za-z]+(?:['’-][A-Za-z]+)*){2,}")
MARK = re.compile(r"\(\s*به انگلیسی\s*\)")
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
YEAR = r"(?:19|20)[0-9]{2}"
DATE = re.compile(rf"\b(?:{YEAR}[-/]\d{{1,2}}[-/]\d{{1,2}}|\d{{1,2}}[-/]\d{{1,2}}[-/]{YEAR}|"
                  rf"(?:\d{{1,2}} {MONTH}|{MONTH} \d{{1,2}},?) {YEAR}|"
                  rf"\d{{1,2}} (?:ژانویه|فوریه|مارس|آوریل|مه|ژوئن|ژوئیه|اوت|سپتامبر|اکتبر|نوامبر|دسامبر) {YEAR})\b", re.I)
SOLAR = re.compile(r"\b(?:13|14)\d\d[-/]\d{1,2}[-/]\d{1,2}\b|فروردین|اردیبهشت|خرداد|تیرماه|مرداد|شهریور|مهرماه|آبان|آذر|دی‌ماه|بهمن|اسفند")
VERB = r"(?:کن|شو|توان|خواه|ده|بین|دان|نویس|خوان|رو|گوی|گیر|ساز|آی|یاب|مان|کش|رس|پرس|کرد|شد|گفت|رفت)"
ZWNJ = re.compile(
    rf"\bن?می ?{VERB}(?:م|ی|د|یم|ید|ند)?\b|"
    rf"{LETTER}{{2,}} (?:ها(?:یی?|یم|یش|یت)?|ای)\b|"
    rf"{LETTER}{{2,}}ها(?:ی(?:ی|[شمت](?:ان)?)?)?\b")
EXCEPTIONS = set("تنها آنها اینها اژدها منها بارها بعدها صدها رها انتها بها تنهایی تنهای میدان میدانی".split())
PUNCT = re.compile(rf"(?<={LETTER})[,;?]|[,;?](?=\s*{LETTER})|[A-Za-z][،؛؟](?=\s*[A-Za-z])|"
                   rf"(?<={LETTER})\s*\(\s*$|\){LETTER}+\(|[\u202a-\u202e]")
NUMBER = re.compile(r"\b(?:19|20)[0-9]{2}[-/][0-9]{1,2}[-/][0-9]{1,2}\b|(?<![A-Za-z0-9_./-])[0-9]+(?![A-Za-z0-9_/-])")
BLOCK = set("address article aside blockquote body br button dd div dl dt fieldset figcaption footer form h1 h2 h3 h4 h5 h6 header hr li main nav ol p section table td th title tr ul".split())
SKIP = set("script style template pre code kbd samp svg math textarea".split())
VOID = set("area base br col embed hr img input link meta param source track wbr".split())


def issues(line):
    line = URL.sub(" | ", line)
    line = re.sub(r"\b(?:CC BY(?:-SA)?|ISCED) [0-9.]+", " | ", line)
    for match in EN.finditer(line):
        words = re.findall("[A-Za-z]+", match[0])
        # Permit names and acronyms, and only the run adjacent to a marker.
        if all(w[0].isupper() or w in ("de", "van", "von", "da", "of", "for", "dei") for w in words):
            continue
        if (MARK.match(line[match.end():].lstrip(" .،:–-"))
                or re.search(MARK.pattern + r"\s*$", line[:match.start()])):
            continue
        yield "english", match[0]
    normalized = line.translate(DIGITS)
    # Report calendar candidates even on routes without a known date helper.
    if not SOLAR.search(normalized):
        for match in DATE.finditer(normalized):
            yield "gregorian", match[0]
    if not FA.search(line):
        return
    for kind, pattern in (("arabic", ARABIC), ("digits", NUMBER),
                          ("punctuation", PUNCT), ("zwnj", ZWNJ)):
        for match in pattern.finditer(line):
            word = match[0]
            if kind == "zwnj" and word in EXCEPTIONS:
                continue
            yield kind, line[max(0, match.start()-22):match.end()+22]


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = {}
        self.redirect = False
        self.hidden = []
        self.parts = []
        self.counts = Counter()
        self.samples = {}

    def add(self, kind, example):
        self.counts[kind] += 1
        samples = self.samples.setdefault(kind, [])
        if len(samples) < 3 and example not in samples:
            samples.append(example[:150])

    def flush(self):
        line = " ".join("".join(self.parts).split())
        self.parts.clear()
        for kind, example in issues(line):
            self.add(kind, example)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.root = attrs
        if (tag == "meta" and (attrs.get("http-equiv") or "").lower() == "refresh"
                and "url=" in (attrs.get("content") or "").lower()):
            self.redirect = True
        # Text explicitly marked as English (a citation, a title) is English by intent, not a missed translation.
        english = (attrs.get("lang") or "").lower().startswith("en") and tag != "html"
        if self.hidden or tag in SKIP or "hidden" in attrs or attrs.get("aria-hidden") == "true" or english:
            if tag not in VOID:
                self.hidden.append(tag)
            self.parts.append(" ")
            return
        if tag in BLOCK:
            self.flush()

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
        elif tag in BLOCK:
            self.flush()

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def check(source):
    parser = Audit()
    parser.feed(source)
    parser.close()
    parser.flush()
    for attr, expected in (("lang", "fa"), ("dir", "rtl")):
        value = (parser.root.get(attr) or "").lower()
        if value != expected and not (attr == "lang" and value.startswith("fa-")):
            parser.add(attr, value or "missing")
    return dict(redirect=parser.redirect, counts=dict(parser.counts), samples=parser.samples)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path, nargs="?", default=Path("site/_build/staging/html"))
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args()
    root = args.root if args.root.name == "fa" else args.root / "fa"
    pages = {path.relative_to(root).as_posix(): check(path.read_text(encoding="utf-8"))
             for path in sorted(root.rglob("*.html"))}
    if not pages:
        cli.error("No Farsi HTML found")
    if args.json:
        print(json.dumps(pages, ensure_ascii=False, indent=2))
        return
    totals = Counter()
    for path, page in pages.items():
        counts = page["counts"]
        totals.update(counts)
        print(path, "redirect" if page["redirect"] else "page", sum(counts.values()), counts)
    print(len(pages), "files", dict(totals))


if __name__ == "__main__":
    main()
