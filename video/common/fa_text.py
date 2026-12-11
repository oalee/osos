"""Persian text helpers: numbers to words (voice), digits (captions/charts), speech text, pronunciation map."""
import re, json
ONES = "صفر یک دو سه چهار پنج شش هفت هشت نه ده یازده دوازده سیزده چهارده پانزده شانزده هفده هجده نوزده".split()
TENS = {2: "بیست", 3: "سی", 4: "چهل", 5: "پنجاه", 6: "شصت", 7: "هفتاد", 8: "هشتاد", 9: "نود"}
HUND = {1: "صد", 2: "دویست", 3: "سیصد", 4: "چهارصد", 5: "پانصد", 6: "ششصد", 7: "هفتصد", 8: "هشتصد", 9: "نهصد"}
SCALE = [(10**9, "میلیارد"), (10**6, "میلیون"), (10**3, "هزار")]
FD = "۰۱۲۳۴۵۶۷۸۹"
def to_fa_digits(s): return str(s).translate({ord(str(i)): FD[i] for i in range(10)}).replace(".", "٫")
def to_en_digits(s): return s.translate({ord(FD[i]): str(i) for i in range(10)})
def _below_1000(n):
    out = []
    if n >= 100: out.append(HUND[n // 100]); n %= 100
    if n >= 20:
        out.append(TENS[n // 10]); n %= 10
        if n: out.append(ONES[n])
    elif n or not out: out.append(ONES[n]) if (n or not out) else None
    return " و ".join(out)
def num_words(n):
    if n == 0: return ONES[0]
    parts = []
    for v, name in SCALE:
        if n >= v:
            q, n = divmod(n, v)
            parts.append(name if (q == 1 and v == 1000) else _below_1000(q) + " " + name)
    if n: parts.append(_below_1000(n))
    return " و ".join(parts)
def speech(text, pron=None):
    """caption text -> text for the voice: digits to words, percent sign to a word, ZWNJ kept, names respelled"""
    t = to_en_digits(text)
    t = re.sub(r"(\d+)(?:[.٫](\d+))?\s*[%٪]", lambda m: num_words(int(m[1])) + (" ممیز " + num_words(int(m[2])) if m[2] else "") + " درصد", t)
    t = re.sub(r"\d+", lambda m: num_words(int(m[0])), t)
    for a, b in (pron or {}).items(): t = t.replace(a, b["spoken"] if isinstance(b, dict) else b)   # entry: {spoken, why, reviewed} or a plain string
    return t
def norm(s):
    s = speech(s).replace("ي", "ی").replace("ك", "ک").replace("ۀ", "ه").replace("ؤ", "و")
    s = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", s).replace("\u200c", " ").replace("أ", "ا").replace("إ", "ا")
    s = re.sub(r"[^\w\s]|_", " ", s.lower()); return s.split()
def ed(r, h):
    D = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, D[0] = D[0], i
        for j in range(1, len(h) + 1):
            cur = D[j]; D[j] = min(D[j] + 1, D[j - 1] + 1, prev + (r[i - 1] != h[j - 1])); prev = cur
    return D[-1]
if __name__ == "__main__":
    for x in (1922, 1928, 465, 2023, 8, 21, 1000, 2000, 100, 120):
        print(x, num_words(x))
    print(speech("حدود ۸ درصد در آوریل ۲۰۲۳ و MEK", {"MEK": "ام ای کی"}))

# the label every Farsi picture and player carries (docs/PLAN-2026-12-11-FARSI-VIDEO.md F4): machine translation and voice, not reviewed
LABEL = "ترجمه و صدای ماشینی؛ هنوز هیچ فارسی‌زبانی آن را بازبینی نکرده است"
