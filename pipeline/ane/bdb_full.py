"""The complete Brown-Driver-Briggs, Hebrew and Aramaic, as light HTML.

Source: github.com/eliranwong/unabridged-BDB-Hebrew-lexicon (unabridged-BDB-Hebrew-lexicon.csv.zip): the text of
the 1906 lexicon, public domain, formatted by Eliran Wong. One row per entry: BDB id, Strong's number(s), HTML.
Verse references there are in the Hebrew Bible's own numbering. The Arabic, Syriac and Ethiopic words were lost
before that edition was made; "[…]" stands where one was.
"""
import html
import re
import zipfile

TAG = re.compile(r"<(/?)([A-Za-z]+\d*)\b([^>]*?)/?>")
NEQ = {"ᵐ5": "LXX", "ᵑ6": "Syr", "ᵑ7": "Targ", "ᵑ9": "Vulg", "ᵑ0": "MT", "⅏": "Sam"}


def rows(path):
    """-> [(id, [Strong's numbers], aramaic, source html)]"""
    if str(path).endswith(".zip"):
        z = zipfile.ZipFile(path)
        name = [n for n in z.namelist() if n.endswith(".csv") and not n.startswith("__")][0]
        text = z.read(name).decode("utf-8")
    else:
        text = open(path, encoding="utf-8").read()
    out = []
    for line in text.split("\n")[1:]:
        c = line.rstrip("\r").split("\t")
        if len(c) == 3:
            out.append((c[0], [s for s in c[1].split("_") if s and s != "H0"], "BIBLICAL ARAMAIC" in c[2][:900], c[2]))
    return out


def body(src, ref=None, good=None):
    """The entry as light HTML: <b> <i> <sup> <sub> <br>, and what ref(book, chapter, verse, shown) makes of a
    reference. good(book, c, v): False for a verse that is not there (the edition marks some of these itself)."""
    s = re.sub(r"<h1>.*?</h1>", "", src)
    s = re.sub(r'<div class="navigation">.*?</div>', "", s)
    s = s.replace("\\&emsp;", " ").replace("<wrongReferenceRemoved/>", "").replace("<checkingNeeded/>", "")
    s = s.replace("ֺ", "ֹ")                                          # holam haser for vav -> holam
    # an abbreviated word: the stroke stands before its letters in the source
    s = re.sub(r"<(bdbheb|bdbarc)>׳</\1>\s*<(bdbheb|bdbarc)>([^<]*?)\s*</\2>", r"<\2>\3׳</\2>", s)
    s = re.sub(r"<placeholder\d+/?>", "[…]", s)
    s = re.sub(r"«[^»]*»", "", s)
    s = re.sub(r"(\w|[,;:.])(<(?:bdbheb|bdbarc|grk)>)", r"\1 \2", s)
    s = re.sub(r"(</b>|[^\W\d])(<sup>)?(<ref )", r"\1 \2\3", s)
    s = re.sub(r"\bv (<ref )", r"\1", s)
    out, pos = [], 0
    for m in re.finditer(r'<ref ref="([^"]*)"[^>]*>(.*?)</ref>', s):
        out.append(_light(s[pos:m.start()]))
        pos = m.end()
        shown = _light(m.group(2))
        r = re.match(r"([1-3]?[A-Za-z]+) (\d+)(?::(\d+))?", m.group(1))
        if r and good and not good(r[1], int(r[2]), int(r[3] or 1)):
            out.append(shown + " (?)")
        elif r and ref:
            out.append(ref(r[1], int(r[2]), int(r[3]) if r[3] else None, shown))
        else:
            out.append(shown)
    out.append(_light(s[pos:]))
    t = "".join(out)
    t = re.sub(r"ᵐ5|ᵑ[0-9]|⅏", lambda m: NEQ.get(m[0], m[0]), t)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\s*<br>\s*", "<br>", t)
    t = re.sub(r"(?:<br>){2,}", "<br>", t)
    t = re.sub(r"<([bi]|sup|sub)>(\s*)</\1>", r"\2", t)
    return re.sub(r"^(?:<br>|\s)+|(?:<br>|\s)+$", "", t)


KEEP = {"b": "b", "highlight": "i", "highlightword": "i", "sup": "sup", "sub": "sub", "big": "", "u": ""}


def _light(s):
    def one(m):
        end, name = m.group(1), m.group(2).lower()
        if name in ("br", "hr"):
            return "<br>"
        if name in ("p", "div"):
            return "<br>"
        k = KEEP.get(name, "")
        return f"<{end}{k}>" if k else ""
    return _escape(TAG.sub(lambda m: "\x01" + one(m) + "\x02", s))


def _escape(s):
    """Escape the text between the marks, leave the tags."""
    out = []
    for i, part in enumerate(re.split(r"\x01([^\x02]*)\x02", s)):
        out.append(part if i % 2 else html.escape(html.unescape(part), quote=False))
    return "".join(out)


def head(src):
    """The headword: the first Hebrew or Aramaic word of the entry (with its vowels), and other spellings before
    the part of speech."""
    s = re.sub(r"<h1>.*?</h1>|<div class=\"navigation\">.*?</div>", "", src).replace("ֺ", "ֹ")
    upto = re.split(r"<b>|<highlight", s, maxsplit=1)[0]
    ws = re.findall(r"<(?:bdbheb|bdbarc)>([^<]*[א-ת][^<]*)</", upto) or re.findall(r"<(?:bdbheb|bdbarc)>([^<]*[א-ת][^<]*)</", s)[:1]
    seen = []
    for w in ws:
        w = w.strip(" ,;׃")
        if w and w not in seen:
            seen.append(w)
    return seen[:4]


def gloss(src):
    g = re.findall(r"<highlightword>(.*?)</highlightword>", src)
    if not g:
        g = [x for x in re.findall(r"<highlight>(.*?)</highlight>", src)
             if not re.match(r"\W*(?:<[^>]+>\W*)*(id|ib|perfect|imperfect|participle|infinitive|imperative|absolute|construct|active|passive|"
                             r"perhaps|especially|q\.? ?v|\w*[^\x00-\x7f])", x, re.I)][:1]
    t = html.unescape(re.sub(r"<[^>]+>", "", ", ".join(g[:3])))
    return re.sub(r"\s+", " ", t).strip(" ,;.")
