"""Calvin's French sermons on Job, Hezekiah's song and Isaiah 53, from the typed volumes 33 to 35 of his works on ccel.org."""
import html
import re
from collections import Counter

ORDINALS = ["PREMIER", "SECOND", "TROISIEME", "QUATRIEME", "CINQUIEME", "SIXIEME", "SEPTIEME"]
END = r"Or nous.nou[se] prosternerons"
WORD = r"[A-Za-zÀ-ÿœæ]+"


def roman(n):
    out = ""
    for v, s in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        out += s * (n // v)
        n %= v
    return out


def paragraphs(path):
    page = path.read_text("utf-8", errors="replace")
    found = (re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m[2]))).strip() for m in re.finditer(r"<(p|h\d)\b[^>]*>(.*?)</\1>", page, re.S))
    for p in found:
        if p and not re.match(r"(?:SERMON|IOB CHAP\.) *[IVXLl]+\.?$", p):
            for wrong, right in ((r"\bIa\b", "la"), (r"\b1a\b", "la"), (r"\b6n\b", "fin"), (r"\b6e\b", "se"), (r"\b8(e|on|a|es|i)\b", r"s\1")):
                p = re.sub(wrong, right, p)
            yield p


def capitals(p):
    letters = re.sub(rf"[^A-Za-zÀ-ÿ]", "", p)
    return len(letters) > 3 and letters.isupper() and len(p) < 170


def joined(ps, known):
    """The paragraphs with those put together again that a column or a page cut, also in the middle of a word."""
    out = []
    for p in ps:
        if out and not re.search(r"[.?!:;»)]\W*$", out[-1]):
            a, b = re.search(rf"({WORD})$", out[-1]), re.match(WORD, p)
            whole = a and b and b[0][0].islower() and known[(a[1] + b[0]).lower()] and (not known[a[1].lower()] > 3 or not known[b[0].lower()] > 3)
            out[-1] += ("" if whole else " ") + p
        elif out and re.match(r"[a-zà-ÿ]", p):
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def sermons(path, book):
    """[(label, [paragraph])] of "job", "ezechias" or "esaie"."""
    ps = list(paragraphs(path))
    known = Counter(w.lower() for p in ps for w in re.findall(WORD, p))
    song, isaiah = (next(i for i, p in enumerate(ps) if re.match(pattern, p)) for pattern in (r"SERMONS SUR LE CANTIQUE D'EZECHIAS\.", r"SERMONS DE LA PROPHETIE DE CHRIST,"))
    out = []
    if book == "job":
        for p in ps[:next(i for i, p in enumerate(ps) if p.startswith("LOVE SOIT DIEU"))]:
            chapter = re.search(r"S(?:U|.J)R .*CHAPITRE", p) if capitals(p) else None
            if chapter:
                out.append([])
            elif not capitals(p) and "VOLUMEN" not in p and out and not re.match(r"-{9}|[A-Z -]+ REPRINT", p):
                out[-1].append(p)
        out = [s for i, s in enumerate(out) if not i or s[1][:60] != out[i - 1][1][:60]]          # the 133rd stands twice
        return [("Sermons II and III" if n == 2 else f"Sermon {roman(n + (n > 2))}", joined(s, known)) for n, s in enumerate(out, 1)]       # nothing divides the two
    for p in ps[song:isaiah] if book == "ezechias" else ps[isaiah:]:
        if capitals(p):
            words = re.sub(r"[^A-Z ]", "", p)
            n = next((i for i, o in enumerate(ORDINALS) if words.startswith(o)), None)
            if n == len(out):
                out.append([])
        elif re.match(r"SERMONS$|Index of|Indexes|[\Wivxl\d]+$", p) or not out:
            continue
        else:
            out[-1].append(p)
    for before, after in zip(out, out[1:]):   # the heading stands over the column, not always over the sermon
        n = next((i for i, p in enumerate(after[:8]) if re.match(r"-?\d+[.,] |Isa", p)), 0)
        before += after[:n]
        del after[:n]
    if book == "ezechias":                    # what the editor says of the sermons on Isaiah
        out[-1] = out[-1][:next(i for i, p in enumerate(out[-1]) if "prosterner" in p) + 1]
    return [(f"Sermon {roman(n)}", joined(s, known)) for n, s in enumerate(out, 1)]
