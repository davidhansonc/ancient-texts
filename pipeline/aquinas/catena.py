"""
The Catena aurea, volumes 16 and 17, beside the Oxford English of 1841-45.

The English (dhspriory.org's page of tables, github.com/Geremia/AquinasOperaOmnia) comes with a Latin of its own, which is used
only to find the places in the Paris text where each of its paragraphs begins; the text itself is that of Paris.
"""
import bisect
import html
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher

from mend import mended
from model import ABBREVIATIONS, Book, Passage, number_refs, split_long
from vives import ended, join

GRAM = 9
CAPUT = re.compile(r"\W*CAPUT(?: [A-ZÆŒ]{3,})+\W*$")
FATHERS = ("augustinus chrysostomus hieronymus ambrosius gregorius origenes hilarius beda theophylactus remigius rabanus glossa cyrillus basilius "
           "titus eusebius athanasius maximus leo isidorus dionysius damascenus severianus alcuinus theodoretus theophilus bernardus nyssenus").split()


def plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")).strip()


def letters(s):
    return re.sub(r"[^a-z]", "", s.lower().replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u"))


def english(path):
    """[(chapter, lectio, Latin to find it by, English of the verses, English)] in order."""
    t = path.read_text(encoding="utf-8")
    rows, out, chapter, lectio, verses = [], [], None, 1, ""
    # Chapters begin at an anchor named by their number; most, not all, also have a heading.
    for piece in re.split(r'(?i)(?=<a name="\d+")', t):
        n = re.match(r'(?i)<a name="(\d+)"', piece)
        rows += ([int(n[1])] if n and n[1] != "0" else []) + re.split(r"(?i)<tr\b", piece)[1:]
    for row in rows:
        if isinstance(row, int):
            if row != chapter:
                chapter, lectio = row, 1
            continue
        cells = [c for c in (plain(re.sub(r"(?i)<br\s*/?>|<p\b[^>]*>", " ", c)) for c in re.split(r"(?i)<td\b[^>]*>", row)[1:]) if c]
        if not cells:
            continue
        if m := re.match(r"Caput (\d+)$", cells[0]):
            if int(m[1]) > (chapter or 0):                       # (Mark 4 is headed "Caput 3")
                chapter, lectio = int(m[1]), 1
            continue
        if m := re.match(r"Lectio (\d+)$", cells[0]):
            lectio = int(m[1])
            continue
        if chapter is None or len(cells) < 2:
            continue
        eng = re.sub(r"\s*\[p\. \d+\]|\s*\[margin note:?[^\]]*\]", "", cells[1])
        eng = re.sub(r"\s*\[[^\]]{40,}\]", "", eng)              # additions of our time
        if re.search(r"[α-ωἀ-ῼ]{3}", cells[0]):                  # the Gospel verse, Greek beside English
            verses = eng
            continue
        out.append((chapter, lectio, letters(cells[0]), verses, eng))
        verses = ""
    return out


def places(text, wanted):
    """For each of the texts wanted, in order, where it begins in the letters of `text`; None if it is not found."""
    grams = defaultdict(list)
    for i in range(len(text) - GRAM):
        grams[text[i:i + GRAM]].append(i)
    found = []
    for n, w in enumerate(wanted):
        votes = Counter()
        for o in range(0, min(len(w) - GRAM, 260)):
            at = grams.get(w[o:o + GRAM], ())
            if len(at) < 12:
                for p in at:
                    votes[(p - o) // 12] += 1
        near = Counter()
        for k, v in votes.items():
            near[k] = v + votes[k + 1]
        for k, v in near.most_common(3):
            if v >= max(6, 0.12 * min(len(w), 260)):
                found.append((n, max(0, k * 12 + 6), v))
    # the heaviest chain that runs forward in both
    best, back, ends = [0] * len(found), [None] * len(found), []
    order = sorted(range(len(found)), key=lambda i: (found[i][0], -found[i][1]))
    keys, chain = [], []                                         # by place: the best chain that ends there
    for i in order:
        n, p, v = found[i]
        k = bisect.bisect_left(keys, p)
        before = chain[k - 1] if k else None
        best[i], back[i] = v + (best[before] if before is not None else 0), before
        if before is not None and best[before] >= best[i]:
            continue
        if k < len(keys) and best[chain[k]] >= best[i] and keys[k] == p:
            continue
        keys.insert(k, p)
        chain.insert(k, i)
        while k + 1 < len(keys) and best[chain[k + 1]] <= best[i]:
            del keys[k + 1], chain[k + 1]
    at, i = {}, chain[-1] if chain else None
    while i is not None:
        at[found[i][0]] = found[i][1]
        i = back[i]
    return [at.get(n) for n in range(len(wanted))]


def short(before):
    """Whether the text stops at an abbreviation, "AUGUSTINUS, De cons. evang. lib.", and so goes on."""
    m = re.search(r"([^\s(\[«.]+)\.\s*$", before[-30:])
    return bool(m) and (m[1] in ABBREVIATIONS or m[1].lower() in ("circ", "cir", "fin", "com", "comm", "comment", "commen", "par", "serm", "aliq", "evang"))


def father(after):
    """Whether one of the Fathers is named here, as the print does in capitals, often misread: "AuGus- TINUS, De cons.", "CHRYsosTOMUS in hom."."""
    m = re.match(r"[\W\d]{0,3}([^\W\d_]{2,}(?:- ?[^\W\d_]+)?)", after)
    word = re.sub(r"\W", "", m[1]) if m else ""
    if len(word) < 4 or re.fullmatch("[IVXLC]+", word):
        return False
    alike = max(SequenceMatcher(None, word.lower(), f).ratio() for f in FATHERS)
    return alike > (.55 if sum(c.isupper() for c in word) > 2 else .85)


def opening(text, x, marks, after):
    """Where the paragraph that was found to begin near x begins in truth: at the name of the Father it is taken from, which stands before the
    place cited, at a paragraph of the print, or at the end of a sentence. after: where the one before it begins."""
    lo = max(0, after + 1, x - 170)
    stops = [lo + m.end() for m in re.finditer(r"[.?!»:)]\s+(?=[A-ZÆ«(])", text[lo:x + 60]) if not short(text[max(0, lo + m.end() - 40):lo + m.end()])]
    near = [m for m in marks if x - 40 <= m <= x + 40]
    named = [s for s in {*stops, *(m for m in marks if lo <= m)} if s <= x + 15 and father(text[s:s + 40])]
    if named:
        return max(named)
    if near:
        return min(near, key=lambda m: abs(m - x))
    if close := [s for s in stops if s > x - 60] or stops:
        return min(close, key=lambda s: abs(s - x))
    return text.rfind(" ", 0, x + 1) + 1                         # never within a word


def books(rows, start, end, pairs, log=print, name=""):
    """[Book], one for each chapter of the Gospel, from the leaves of the volume and the pairs of `english`."""
    printed = []
    for r in rows:
        if start <= r.leaf <= end and r.kind != "small":
            if not printed or r.kind in ("para", "head") and not short(printed[-1]):
                printed.append(r.text)
            else:
                printed[-1] = join(printed[-1], r.text)
    marks, length = [], 0                                        # where the print begins a paragraph
    for p in printed:
        marks.append(length)
        length += len(p) + 1
    text = " ".join(printed)
    known = {c: letters(c) for c in set(text)}
    where = [i for i, c in enumerate(text) for _ in known[c]]
    at = places("".join(known[c] for c in text), [p[2] for p in pairs])
    starts = []
    for i, (p, a) in enumerate(zip(pairs, at)):
        if a is None:
            continue
        x = where[min(a, len(where) - 1)]
        first = i == 0 or pairs[i - 1][:2] != p[:2]
        x = opening(text, x, marks, starts[-1][0] if starts else -1)
        if first:                                                # with the verses of the Gospel, printed before the comments
            lemma = [m for m in marks if x - 1500 < m < x and re.match(rf"\W{{0,3}}{p[1]}[.,] ", text[m:m + 9])]
            x = lemma[0] if lemma else x
        if i and pairs[i - 1][0] != p[0]:                        # a chapter begins below its heading
            below = [b for a, b, t in zip(marks, marks[1:], printed) if CAPUT.match(t) and abs(a - x) < 4000]
            x = min(below, key=lambda m: abs(m - x)) if below else x
        starts.append((x, i))
    clean = []
    for x, i in starts:
        if not clean or x > clean[-1][0]:
            clean.append((x, i))
    if len(clean) < 2:
        raise SystemExit(f"{name}: the Catena was not found")
    out = {}
    for k, (x, i) in enumerate(clean):
        chapter, lectio = pairs[i][:2]
        stop = clean[k + 1][0] if k + 1 < len(clean) else len(text)
        last = clean[k + 1][1] if k + 1 < len(clean) else len(pairs)
        b = out.setdefault(chapter, Book(str(chapter), f"Caput {chapter}", []))
        inside = [m for m in marks if x < m < stop]
        parts = [ended(t) for a, z in zip([x, *inside], [*inside, stop]) if not CAPUT.match(t := text[a:z].strip())]
        pieces = [q for part in parts if part for q in split_long(mended(part))]
        eng = [y for j in range(0 if k == 0 else i, last) for y in pairs[j][3:] if y]
        for n, q in enumerate(pieces):
            b.passages.append(Passage(str(lectio), q, (lectio,), eng if n == 0 else []))
    front = text[:clean[0][0]]
    parts = [ended(text[a:z].strip()) for a, z in zip(marks, marks[1:]) if z <= len(front)]
    if len(front) > 500:
        out = {0: Book("pr", "Prooemium", [Passage("pr", q, ()) for p in parts if p for q in split_long(mended(p))]), **out}
    for b in out.values():
        number_refs(b.passages)
    log(f"  {name}: {len(clean)} of {len(pairs)} paragraphs placed, {len(front)} letters before the first, {len(out)} chapters")
    return list(out.values())
