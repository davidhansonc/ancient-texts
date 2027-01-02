#!/usr/bin/env python3
"""
Readings of later Christian writers whose editions number their notes: "(3) Añadido. (Ms. de Jaén)", "3. [On les.]", "1) C: patres deum".
Run by hand on tables of lines (see made_later.py; djvu XML of archive.org is read as well); the results are kept in data/, and
load_readings.py puts them into the packs.

    python made_writers.py PACK.db SCANS OUT.tsv.xz --set medieval|reformers|writers|puritans

A note is put where its number stands in the text. The scans often lose the small numbers, so a note whose own number is not found is kept
only when the numbers found before and after it (or the edges of the page) are in one passage of the pack, or when its first words are
the words of the text it speaks of. All others are left out.

The notes of Teresa, John of the Cross and Catherine are in the pack already, see own_notes.py; from John's edition this adds the list at
the end of its first volume.
"""
from __future__ import annotations

import argparse
import html
import lzma
import re
import sqlite3
import statistics
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import Aligned        # noqa: E402
from made_later import words        # noqa: E402
from made_vulgate import near        # noqa: E402

FRENCH = r"\[|surcharge|en marge|barr[ée]|effac|d'abord|\bCopie\b|manuscrit|dict[ée]e?\b|Port-Royal|la ligne|main étrang|corrig|ajout"
CALVIN = r"\b15[3-6]\d\b|[Ll]atin|manque|ancien te|n'est pas|omis|ajout|répét"
# scans, works, languages, how the notes are marked, what makes a note a reading, heading
SETS = {
    "medieval": [
        (r"patrologiaecur15[89]mign\.c", "christian.anselm.", ("lat",), "lemma", r"\bms+\b|\bmss?\.|\b[Ee]dit", "Gerberon's edition, in Migne PL 158"),
        (r"obrasdelmisticod01john-apendice", "christian.john-of-the-cross.ascent", ("es",), "apéndice", r".", "Gerardo's edition, 1912-1914"),
    ],
    "reformers": [
        (r"dielocicommunesi00mela", "christian.melanchthon.", ("lat",), "n)", r"^[ABC]\b(?!\. ?R)|[Ff]ehlt (?:in|bei)|\b[Ii]n [ABC]\b|\b(?:erst|auch|schon|richtig) (?:die |in |bei )?[ABC]\b", "Plitt and Kolde's edition (early printings)"),
        (r"dieunverndertea00tschgoog", "christian.melanchthon.confessio-augustana", ("lat",), "]", r"(?s)^(?!.*(?:Nürn|Ansb|eutl|Zerbst|Mainz|Konst\.|Dresd\.? 1)).*(?:\b(?:Nor|Hann|Marb|Dresd|Onold|Dess|Wirc|Rat)\b|autoritativen Codices|allen Codices)", "Tschackert's edition, 1901"),
        (r"dieunverndertea00tschgoog", "christian.melanchthon.augsburger-konfession", ("de",), "]", r"Nürnb|Ansb|Reutl|Zerbst|Mainz|Konst\.|Dresd\.? 1", "Tschackert's edition, 1901"),
        (r"operaquaesupersu003[12]calv", "christian.calvin.institution", ("fr",), "n)", CALVIN, "Calvini opera 3-4 (earlier printings and the Latin)"),
    ],
    "writers": [
        (r"explicationdesm00fn", "christian.fenelon.maxims", ("fr",), "[n]", r".", "Chérel's edition, 1911 (the first printing, 1697)"),
        (r"thomaehemerkena03pohlgoog", "christian.kempis.", ("lat",), "kempis", r".", "Pohl's edition, 1904 (the autograph of 1441)"),
    ],
    "puritans": [
        (r"pensesnouvdc0[12]pasc|pensesdeblaisep01pascgoog", "christian.pascal.pensees", ("fr",), "n", FRENCH, "Brunschvicg's edition, 1904 ([ ] = crossed out in the manuscript)"),
    ],
}
NUMBER = {"(n)": r"\((\d{1,3})\)", "n)": r"(\d{1,2}|[?*&]{1,2}) ?\)", "n": r"(\d{1,2}|[Il](?=\.))[.]?(?= )"}


def pages(path: Path):
    """(number, page width, [(left, top, right, bottom, text)]) of each page"""
    if path.suffix == ".xml":
        for n, page in enumerate(open(path, encoding="utf-8", errors="ignore").read().split("<OBJECT")[1:]):
            lines = []
            for line in re.split(r"<LINE>", page)[1:]:
                w = re.findall(r'coords="(\d+),(\d+),(\d+),(\d+)[^"]*"[^>]*>([^<]*)', line)
                if w:
                    lines.append((int(w[0][0]), min(int(x[3]) for x in w), int(w[-1][2]), max(int(x[1]) for x in w), html.unescape(" ".join(x[4].strip() for x in w))))
            yield n, int(re.search(r'width="(\d+)"', page)[1]), lines
        return
    here, number = [], None
    for line in open(path, encoding="utf-8"):
        r = line.rstrip("\n").split("\t")
        if len(r) < 9:
            continue
        if r[0] != number and here:
            yield number, width, here
            here = []
        number, width = r[0], int(r[1])
        here.append((int(r[3]), int(r[4]), int(r[5]), int(r[6]), r[8].strip()))
    if here:
        yield number, width, here


def columns(width, lines, two):
    """The columns of a page, each with its own notes."""
    if two:
        middle = width / 2
        return [[x for x in lines if x[2] < middle * 1.04], [x for x in lines if x[2] >= middle * 1.04 and x[0] > middle * 0.9]]
    return [lines]


def foot(lines, mark):
    """Where the notes begin: the first line that opens with a number, in small type and after which the numbers go up."""
    heights = [b - t for _, t, _, b, _ in lines]
    tall = statistics.median(heights)
    for i in range(len(lines) // 6, len(lines)):
        if re.match(r"^\W{0,2}" + NUMBER[mark], lines[i][4]):
            small = statistics.median(heights[i:])
            if small < 0.9 * tall or (mark == "(n)" and small < 1.02 * tall and not [x for x in lines[i + 1:] if re.match(r"^[a-z]", x[4]) and len(x[4]) > 55]):
                return i
    return len(lines)


def joined(lines) -> str:
    out = ""
    for t in lines:
        out = out[:-1] + t if re.search(r"\w[-¬]$", out) else f"{out} {t}"
    return re.sub(r"\s+", " ", out).strip()


def numbered(lines, mark):
    """[(number, note)] out of the notes of a page"""
    found, last, text, begins = [], 0, "", set()
    for t in lines:
        text = text[:-1] + t if re.search(r"\w[-¬]$", text) else f"{text} {t}".strip()
        begins.add(len(text) - len(t))
    for m in re.finditer(r"(?:(?<=\s)|^)[^\w\s(\[«]{0,2}" + NUMBER[mark] + r" ?(?=[\w\[«\"“.…¿¡(])", text):
        if mark == "n" and m.start() not in begins:
            continue                                         # a number without brackets opens a note only where a line begins
        n = int(m[1]) if m[1].isdigit() else 1 if m[1] in "Il" else last + 1
        if last < n <= last + 3 or (not last and (mark == "(n)" or n < 4)):
            found.append((n, m.start(), m.end()))
            last = n
    return [(n, re.sub(r"\s+", " ", text[b:c]).strip()) for (n, _, b), c in zip(found, [a for _, a, _ in found[1:]] + [len(text)])]


LOST = {"(n)": None, "n)": r"(?<=\w)[.,;:]? ?([\d?*&!°”\"'’“„]{1,2}) ?\)", "n": r"(?<=[^\W\d])[.,;:!?»]?(?: ?([*°”\"“„²³¹])|(['’‘])(?=[\s.,;:!?)]|$)|([1-9])(?!\d))"}


def reference(text, i):
    """Whether the place is inside a bracket, as the 41 of "(v. 41)" is"""
    return text.rfind("(", max(0, i - 40), i) > text.rfind(")", max(0, i - 40), i)


def marks(body, mark, listed):
    """({number: how many words of the page stand before it}, the page's words, bounds): the numbers found in the text, in order.
    Where the scan shows as many marks as there are notes, each mark is its note's, even if its number was misread."""
    text = " ".join(t if not re.search(r"\w[-¬]$", t) else t[:-1] + "\x00" for t in body).replace("\x00 ", "")
    at = lambda i: len(words(re.sub(r"\d", " ", text[:i])))        # noqa: E731
    wanted, total = {n for n, _ in listed}, max([n for n, _ in listed], default=0)
    shape = {"(n)": r"\((\d{1,3})\)", "n)": r"(\d{1,2}) ?\)", "n": r"\((\d{1,2})\)|(?<=[^\W\d])[.,;:»\"]?([1-9])(?!\d)"}[mark]
    found, last = {}, 0
    for m in re.finditer(shape, text):
        if mark == "n)" and reference(text, m.start()):
            continue
        n = int(next(g for g in m.groups() if g))
        if n in wanted and last < n <= (last or n) + 4:
            found[n] = at(m.start())
            last = n
    here = words(re.sub(r"\d", " ", text))
    bounds = {n: (max([v for k, v in found.items() if k < n], default=0), min([v for k, v in found.items() if k > n], default=len(here))) for n in wanted}
    if LOST[mark] and len(found) < total < 30:
        seen = [(at(m.start()), next((g for g in m.groups() if g), "")) for m in re.finditer(LOST[mark], text) if mark != "n)" or not reference(text, m.start())]
        missing = total - len(seen)
        agree = all(not g.isdigit() or k + 1 <= int(g) <= k + 1 + missing for k, (_, g) in enumerate(seen))
        if missing == 0 and agree:
            found = {k + 1: i for k, (i, _) in enumerate(seen)}
        elif missing > 0 and agree:
            for n in wanted:
                lo, hi = n - 1 - missing, len(seen) - (total - n - missing)
                bounds[n] = (max(bounds[n][0], seen[lo - 1][0] if lo > 0 else 0), min(bounds[n][1], seen[hi][0] if 0 <= hi < len(seen) else len(here)))
    return found, here, bounds


class Pack:
    def __init__(self, db, prefix, languages):
        self.words, self.where, self.notes = [], [], defaultdict(list)
        for work, chapter, ref, text in sqlite3.connect(db).execute("SELECT w.key, b.ref, n.ref, n.text FROM notes n JOIN books b ON b.id = n.book_id JOIN works w ON w.id = b.work_id "
                                                                    "WHERE w.key LIKE ?", (prefix + "%",)):
            self.notes[work, chapter or "", ref].append(set(words(text)))
        for work, chapter, ref, language, text in sqlite3.connect(db).execute(
                "SELECT w.key, b.ref, p.ref, v.language, p.text FROM passages p JOIN versions v ON v.id = p.version_id JOIN books b ON b.id = p.book_id JOIN works w ON w.id = b.work_id "
                f"WHERE w.key LIKE ? AND v.language IN ({','.join('?' * len(languages))}) ORDER BY w.id, v.ord, b.ord, p.ord", (prefix + "%", *languages)):
            ws = words(re.sub(r"\d", " ", text))
            self.words += ws
            self.where += [(work, chapter or "", ref, language)] * len(ws)


def clean(text, heading=""):
    text = re.sub(r"\s+", " ", re.sub(r"[|_=~^{}<>\\*]+", " ", text)).strip(" ;,—-")
    if heading.startswith("Brunschvicg"):
        text = re.split(r"(?:\b\d{1,3} )?C[fFEÉ£]\.? ?B\.|[‘'“]? ?\bPage \d+ (?:du|de la)", text)[0]           # the heading of the next fragment's notes
        if text.count("[") > text.count("]"):
            text = re.sub(r"[)}](?=[^)}\]]*$)", "]", text) if re.search(r"[)}][^\]]*$", text) else text
    if heading.startswith("Calvini"):
        text = re.sub(r"(?<!\w)[/1IJ7l][eéoó](?= )", "le", text)
        text = re.sub(r"(?<=[Ll]e )l[aàuú][tl][a-zéóûü.']{1,3}n?(?= )|\blat[éeoó]n\b", "latin", text)
        text = re.sub(r"\b[mwn]['’]est\b", "n'est", text).replace(" dams ", " dans ")
        text = re.sub(r"\s+(?:\w{0,2}[\d?*&X]{1,2}\w? ?\)|[\d.,:; \"]+)$", "", text)
        text = re.sub(r"[.,;:]? [(]?(?:\d{1,2}|[?*&]) ?\)[ .,]+(?=[A-Za-zÀ-ÿ\d«])", "\n", text)                # a note whose number was not seen in time
        text = re.sub(r"(?:^|(?<=\n))[(]€ ", "le ", text)
        if not re.sub(r"\b(?:ss?|Ch|p|pp|et|suiv|[IVXLCivxlc]+|S|éd|de|la|l|l')\b|[\W\d]", "", text):
            return ""                                        # only the place in the earlier printings
    if heading.startswith("Chérel"):
        text = re.sub(r"(?:\[\d+(?:-\d+)?\w?[\]jJ]|^[. ]+|(?:[IVXL]+\.? )?(?:Vrai|Faux)\W*$)", " ", text)
        text = re.sub(r"\s+", " ", re.sub(r"(?: ?\.){2,}", " … ", text)).strip(" .,")
        if len([w for w in words(text) if len(w) > 2]) < 4:
            return ""
        text = f"1697: {text}"
    if sum(c.isalpha() or c in " .,;:'’-" for c in text) < 0.8 * len(text) and not re.search(r"\d{4}|\[", text):
        return ""                                            # misread
    return text.strip(" ;,—-")


def lemma_notes(text, here, reading):
    """Anselm: "Facere scivit mss. facere, sic scivit": the edition's words, then the manuscripts and what they have. The numbers are lost,
    so a note begins where its words begin as the text does."""
    last = 0
    for part in re.split(r"(?:^|(?<=[\s.]))\S{0,2}[\d\"'*^?°!”“%«»&§](?:\S{0,3}|[ \d\"'*^?°!”“—]{1,5}) ?(?=[A-ZÆŒ][a-zæœ])", text):
        m = re.search(r",? (?:ita |sic )?(?:in )?(?:ms+\b|mis\b|miss\b|edit\b)", part)
        if not m or len(part) > 300 or not reading.search(part):
            continue
        ws = words(part[:m.start()])
        if not 1 < len(ws) <= 25 or len(re.findall(r"\bm[iu]?ss?\b", part)) > 4:
            continue
        spots = [k for k in range(last, len(here) - 1) if all(near(a, b) for a, b in zip(ws[:2], here[k:k + 2])) and (len(ws) == 2 or near(ws[2], (here + [""])[k + 2]))]
        if spots and (len("".join(ws[:3])) > 8 or len(spots) == 1):
            last = spots[0]
            rest = re.sub(r"[\W\d]+$", "", re.sub(r"\b(?:mis|miss)\b", "mss", part[m.start():]))
            yield spots[0], part[:m.start()].strip(" ,.;") + "]" + re.sub(r"^,", "", rest)


def bracket_notes(text, here):
    """Tschackert: "18 In negocio hoc] So alle Codices. — vestrae] ..." """
    last = 0
    text = re.sub(r"(?<=\w)[\])jJI|!}]? ?[\])}|] ?(?=(?:So|Dagegen|Also|In|Nor|Hann|Dresd|Marb|Onold|Dess|Nürnb|Ansb|Reutl|Zerbst|Mainz)\b)|(?<=\w)[jJ] (?=So )", "] ", text)
    text = re.sub(r"( \d{1,2} [^\W\d][\w, ]{1,45}?)!? (?=So (?:alle|Nor|Hann|Dresd|Marb|Onold|Dess|Nürnb|Ansb|Reutl|Zerbst)\b)", r"\1] ", text)
    for m in re.finditer(r"(?:^|(?<=[\s—]))(?:\d{1,2} )?([^\].—:]{2,60}?)\] ?([^\]]+?)(?=(?: —)? (?:\d{1,2} )?[^\].—:]{2,60}\]|$)", text):
        ws = words(re.sub(r"\d", " ", m[1]))
        k = next((k for k in range(last, len(here) - len(ws) + 1) if ws and all(near(a, b) for a, b in zip(ws, here[k:k + len(ws)]))), None)
        if k is not None:
            last = k
            yield k, f"{re.sub(r'^[^a-zA-ZäöüÄÖÜ(]+', '', m[1])}] {re.sub(r'[ —]+[0-9]{1,2}$', '', m[2])}"


def kempis(path, pack, heading):
    """Pohl's lists of what Thomas added in the margin and between the lines, by page and line: "12, 2 fu(er)it; 31, 31 militantes"."""
    leaves = {int(n): sorted(lines, key=lambda x: x[1]) for n, _, lines in pages(path)}
    stream, at = [], {}
    for n in range(28, 455):
        body = [x for x in leaves.get(n, []) if len(x[4]) > 3]
        body = [x for x in body if not (x is body[0] and re.search(r"cap|Cap|lib", x[4]))]
        for k, x in enumerate(body, 1):
            at[n - 24, k] = len(stream)
            stream += words(re.sub(r"\d", " ", x[4]))
    line, found, tried = Aligned(stream, pack.words), defaultdict(list), Counter()

    def on_line(page, n, ws, near_by=1):
        """The place of the words on the line, or on a neighbouring one if they are long enough to be known there."""
        for d in (0, 1, -1)[:1 + 2 * near_by * (len("".join(ws)) > 4)]:
            if (page, n + d) in at:
                k = at[page, n + d]
                spots = [i for i in range(k, k + 9) if stream[i:i + len(ws)] == ws]
                if len(spots) == 1:
                    j = line(spots[0])
                    return j if j is not None and ws[0] in pack.words[max(0, j - 3):j + 4] else None
        return None

    def listed(first, last, start, end):
        text = joined([x[4] for n in range(first, last + 1) for x in leaves[n]])
        text = text[max(0, text.find(start)):]
        text = text[:text.find(end)] if end in text else text
        page = None
        for m in re.finditer(r"(?:(\d{1,3}) ?, ?)?(\d{1,2})(?:\. ?\d+)? ([^;,\d]{1,60})(?=[;,.]|$)", text):
            page = int(m[1]) if m[1] else page
            if page:
                tried[start] += 1
                yield page, int(m[2]), m[3]

    for *where, what in ((459, 461, "margine quidem suo", "Inter versus partim", "added in the margin of the autograph"),
                         (461, 462, "Inter versus partim", "Verba transmutanda", "added between the lines of the autograph")):
        for page, n, shown in listed(*where):
            shown = clean(re.sub(r"\[.*?\]", "", shown))
            j = on_line(page, n, words(shown)) if words(shown) else None
            if j is not None:
                found[pack.where[j]].append(f"{shown}] {what}")
    for page, n, shown in listed(462, 463, "8, 14", "Reliquum est"):        # "potest eciam": written so, with marks that the two change places
        ws = words(re.sub(r"[^A-Za-z ]", " ", shown))
        j = on_line(page, n, ws[::-1]) if len(ws) == 2 else None
        if j is not None:
            found[pack.where[j]].append(f"{ws[1]} {ws[0]}] first written {ws[0]} {ws[1]} in the autograph, with marks to change the order")
    for page, n, shown in listed(463, 464, "11, 6 pereunt", "His adposite"):
        m = re.fullmatch(r"([^\[]+)\[([^\]]+)\](.*)", shown)
        before = words(m[1]) if m else []
        j = on_line(page, n, before) if before else None
        if j is not None and len(m[2]) > 1:
            found[pack.where[j]].append(f"{clean(m[1])}] followed in the autograph by {clean(m[2])}, struck out")
    notes = []
    for leaf in range(498, 506):                                            # the critical notes, each a paragraph
        for x in leaves[leaf][1:-1]:
            if re.match(r"^[^\w\s]{1,2} ?[A-Z]|^\d [A-Z]", x[4]):
                break                                                       # the page's own footnotes
            m = re.match(r"^(\d{1,3}), ?(\d{1,2})[a-z]?(?:\. ?\d+)? (.*)", x[4])
            if m and int(m[1]) >= (notes[-1][0] if notes else 1):
                notes.append([int(m[1]), int(m[2]), [m[3]]])
            elif notes:
                notes[-1][2].append(x[4])
    for page, n, lines in notes:
        tried["notes"] += 1
        text = joined(lines)
        i = at.get((page, n))
        j = line(i) if i is not None else None
        if j is not None and len(text) < 260 and re.search(r"\b[ABCNGDF]{1,4}\b|codic", text):
            found[pack.where[j]].append(text)
    print(path.name, f"{line.share:.2f}", dict(tried), sum(map(len, found.values())), flush=True)
    return [(w, c, r, "var-" + lang, heading, "\\n".join(dict.fromkeys(x))) for (w, c, r, lang), x in found.items()]


def appendix(path, pack, heading):
    """Gerardo's list at the end of his first volume: on the left the page, the line and the words of his text, on the right the manuscripts'."""
    found, count, index = defaultdict(list), Counter(), defaultdict(list)
    for i in range(len(pack.words) - 2):
        index[tuple(pack.words[i:i + 3])].append(i)
    for page in open(path, encoding="utf-8", errors="ignore").read().split("<OBJECT")[655:659]:
        rows, right = [], []
        middle = int(re.search(r'width="(\d+)"', page)[1]) * 0.52
        for line in re.split(r"<LINE>", page)[1:]:
            w = [(int(a), int(b), html.unescape(t).strip()) for a, _, _, b, t in re.findall(r'coords="(\d+),(\d+),(\d+),(\d+)[^"]*"[^>]*>([^<]*)', line)]
            left = [x for x in w if x[0] < middle]
            if len(left) > 1 and left[0][0] < 260 and re.fullmatch(r"\d{2,3}", left[0][2]) and re.fullmatch(r"\d{1,2}", left[1][2]):
                rows.append([left[0][1], [x[2] for x in left[2:]], []])
            elif left and rows:
                rows[-1][1] += [x[2] for x in left]
            if len(w) > len(left):
                right.append((w[len(left)][1], [x[2] for x in w[len(left):]]))
        for y, text in right:
            mine = [r for r in rows if r[0] <= y + 22]
            if mine:
                mine[-1][2] += text
        for _, a, b in rows:
            a, b = (re.sub(r"(\w)[-¬] (?=[a-z])", r"\1", " ".join(x)) for x in (a, b))
            count["notes"] += 1
            ws = words(re.sub(r"\(.*?\)", "", a))
            spots = [i for i in index.get(tuple(ws[:3]), []) if sum(near(u, v) for u, v in zip(ws, pack.words[i:i + len(ws)])) >= 0.8 * len(ws)]
            if len(ws) > 2 and len(spots) == 1 and b and re.search(r"[\wáéíóú]{3}", b) and len(a) + len(b) < 420 and re.search(r"[.)]$", b):
                found[pack.where[spots[0]]].append(f"{clean(a).rstrip('.')}] {clean(b)}")
                count["placed"] += 1
    print(path.name, dict(count), flush=True)
    return [(w, c, r, "var-" + lang, heading, "\\n".join(dict.fromkeys(x))) for (w, c, r, lang), x in found.items()]


def read(job):
    if job[3] == "]":                                        # two columns: the critical text and the received one; which of them is the pack's?
        return max((read_one(job, side) for side in (0, 1)), key=len)
    return read_one(job)


def read_one(job, side=None):
    path, prefix, languages, mark, reading, heading, db = job
    pack, reading = Pack(db, prefix, languages), re.compile(reading)
    if mark == "kempis":
        return kempis(path, pack, heading)
    if mark == "apéndice":
        return appendix(path, pack, heading)
    stream, notes, count = [], [], Counter()
    for _, width, lines in pages(path):
        for lines in columns(width, lines, "calv" in path.name):
            lines = [x for x in lines if len(x[4]) > 2]
            if len(lines) < 6:
                continue
            if mark == "lemma":
                # Migne: the notes of both columns stand under the heading VARIAE LECTIONES
                i = next((i for i, x in enumerate(lines) if re.search(r"LECTI", x[4])), None)
                if i is None:
                    low = []
                else:
                    top = lines[i][1]
                    low = [x for x in lines if x[1] > top + 5 and "NOTA" not in x[4]]
                    lines = [x for x in lines if x[1] < top - 5]
            elif mark in ("]", "[n]"):
                i = next((i for i in range(len(lines) // 8, len(lines)) if (re.match(r"^\W*\d{1,2} [^\]]{2,60}\]", lines[i][4]) if mark == "]" else
                          re.match(r"^[\[(]\d{1,3}\w?[\])}jYJ]?\W{0,4}\.", lines[i][4]))), len(lines))
                low, lines = lines[i:], lines[:i]
                if side is not None:
                    half = [x for x in lines if (x[0] > 0.42 * width) == bool(side)]
                    lines = half if len(half) > 0.25 * len(lines) else lines
            else:
                i = foot(lines, mark)
                low, lines = lines[i:], lines[:i]
            text, start = joined([x[4] for x in low]), len(stream)
            body = [x[4] for x in lines]
            if mark in ("lemma", "]", "[n]"):
                here = words(re.sub(r"\d", " ", joined(body)))
                stream += here
                if mark == "[n]":
                    for part in re.split(r"(?:^| )[\[(]\d{1,3}\w?[\])}jYJ]?\W{0,4}(?=\.)", text):
                        shown = [w for w in words(part) if len(w) > 4]
                        hits = [k for k, w in enumerate(here) if w in shown]
                        if len(shown) > 2 and len(part) < 700 and hits:
                            count["notes"] += 1
                            best = max(hits, key=lambda k: sum(0 <= j - k < 20 for j in hits))
                            if sum(0 <= j - best < 20 for j in hits) > 1:
                                notes.append((start + best, None, part))
                    continue
                for k, part in (lemma_notes(text, here, reading) if mark == "lemma" else bracket_notes(text, here)):
                    if not reading.search(part) or len(part) > 700 or (mark == "]" and re.match(r"[^\]]*\] So [^—:]*$", part) and "orrektur" not in part):
                        continue
                    count["notes"] += 1
                    notes.append((start + k, None, part))
                continue
            listed = numbered([x[4] for x in low], mark)
            found, here, bounds = marks(body, mark, listed)
            stream += here
            for n, part in listed:
                if not reading.search(part) or len(part) > 450:
                    continue
                count["notes"] += 1
                if n in found:
                    notes.append((start + max(0, found[n] - 1), None, part))
                    continue
                lo, hi = bounds[n]
                shown = words(re.split(r"\.\.| n'est pas|,? manque|[,:;»\]]", part)[0])[:3] if mark != "n" else []
                spots = [k for k in range(lo, hi) if len(shown) > 1 and all(near(a, b) for a, b in zip(shown, here[k:k + len(shown)]))]
                if len(spots) == 1:
                    notes.append((start + spots[0], None, part))
                else:
                    notes.append((start + lo + 2, start + max(lo, hi - 3), part))
    line = Aligned(stream, pack.words)
    if line.share < 0.03:
        return []
    found = defaultdict(list)
    for a, b, part in notes:
        i, j = line(a), line(b) if b is not None else None
        if i is None or (b is not None and (j is None or pack.where[min(i, len(pack.where) - 1)] != pack.where[min(j, len(pack.where) - 1)])):
            count["unplaced"] += 1
            continue
        part = clean(part, heading)
        shown = set(words(part))
        if any(len(shown & o) >= 0.7 * len(shown) for o in pack.notes.get(pack.where[min(i, len(pack.where) - 1)][:3], [])):
            continue                                         # the pack has this footnote already: own_notes.py
        if len(part) > 3:
            found[pack.where[min(i, len(pack.where) - 1)]].append(part)
            count["placed"] += 1
    print(path.name, f"{line.share:.2f}", dict(count), flush=True)
    return [(w, c, r, "var-" + lang, heading, "\\n".join(dict.fromkeys(x))) for (w, c, r, lang), x in found.items()]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("scans", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--set", required=True, choices=SETS)
    a = ap.parse_args(argv)
    jobs = [(p, *rest, a.db) for pattern, *rest in SETS[a.set] for p in sorted(a.scans.iterdir()) if re.fullmatch(f"(?:{pattern})(?:\\.c)?\\.(?:tsv|xml)", p.name)
            and (p.suffix == ".tsv" or not [*a.scans.glob(p.stem + ".tsv"), *a.scans.glob(p.stem + ".c.tsv")])]
    rows = {}
    with ProcessPoolExecutor(4) as pool:
        for got in pool.map(read, jobs):
            for r in got:
                rows[r[:5]] = "\\n".join(dict.fromkeys((rows[r[:5]].split("\\n") if r[:5] in rows else []) + r[5].split("\\n")))
    with lzma.open(a.out, "wt", encoding="utf-8", preset=9) as f:
        for k, text in rows.items():
            f.write("\t".join(re.sub(r"\s", " ", x) for x in (*k, text.replace("\n", "\\n"))) + "\n")
    print(len(rows), sum(t.count("\\n") + 1 for t in rows.values()))


if __name__ == "__main__":
    main()
