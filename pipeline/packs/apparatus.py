#!/usr/bin/env python3
"""
Manuscript readings out of the footnotes of a TEI edition, as notes to the sections of a finished pack.

    python apparatus.py PACK.db --tei DIR [--tei DIR ...] [--only tlg0018] [--report report.json] [--jobs 4]

Perseus, First1KGreek and the Vienna corpus (CSEL) print the editors' critical apparatus in <note>, which the reading
text leaves out. Two kinds are read:
  at the word    <note>εὐνοίας with S: εὔνοιαν</note>, right where it belongs
  page by page   one <note> under a page with everything on it, "3 τούτων ABP: τοιούτων aP 4 ...", by printed line
The TEI file is lined up with the pack's own text word by word, so this needs no knowledge of how a pack numbers its
sections. An entry of a page goes to the section that has its words (or a word much like them) nearest to its line.
Notes that are no readings (references, parallels, explanations) are left out.

Rows go into the pack's `notes` table with the language "var-grc" or "var-lat", one reading to a line.
"""
from __future__ import annotations

import argparse
import bisect
import json
import re
import sqlite3
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from lxml import etree

NOTES = """
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY, book_id INTEGER NOT NULL REFERENCES books(id), ref TEXT NOT NULL, ord INTEGER NOT NULL,
    language TEXT NOT NULL, source TEXT NOT NULL, text TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS notes_book ON notes(book_id, ord);
"""
SKIP = {"head", "label", "figDesc", "fw", "ref", "bibl", "orig", "sic", "teiHeader"}       # no reading text
WORD = re.compile(r"[^\W\d_]+")
GREEK = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]")
ID = "{http://www.w3.org/XML/1998/namespace}id"
PARSER = dict(recover=True, huge_tree=True, resolve_entities=False, no_network=True)


def fold(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return s.replace("ς", "σ").replace("ϲ", "σ").replace("v", "u").replace("j", "i")


def words(s: str) -> list[str]:
    return WORD.findall(fold(s))


# ---------------------------------------------------------------- the TEI file as one stream

class Stream:
    def __init__(self, path: Path):
        self.words: list[str] = []
        self.pages: list[int] = [0]                     # word index where each page begins
        self.lines: list[tuple[int, int]] = []          # (word index, printed line number)
        self.notes: list[tuple[int, str]] = []          # (word index, text)
        self.marked: list[tuple[int, str]] = []         # the same for readings in <app>
        root = etree.parse(str(path), etree.XMLParser(**PARSER)).getroot()
        self.source = edition(root)
        self.witnesses = {w.get(ID): name for w in root.iter() if local(w) == "witness" and (name := witness_name(w))}
        body = next((e for e in root.iter() if local(e) == "body"), None)
        self.buffer: list[str] = []
        if body is not None:
            self.walk(body)
        self.flush()

    def flush(self):
        self.words += words("".join(self.buffer))
        self.buffer = []

    def walk(self, el):
        tag = local(el)
        if tag == "note":
            self.flush()
            kind = el.get("type") or ""
            if not kind.startswith("marg") and kind not in ("translation", "altnum", "chapter", "section", "alttext"):
                text = re.sub(r"\s+", " ", note_text(el).replace("U+05D0", "ℵ")).strip()
                if text:
                    self.notes.append((len(self.words), text))
        elif tag in ("rdg", "rdgGrp", "witDetail"):
            pass
        elif tag and tag not in SKIP:
            if tag == "app":
                self.flush()
                self.app(el)
            if tag == "pb":
                self.flush()
                self.pages.append(len(self.words))
            elif tag == "lb" and (el.get("n") or "").isdigit():
                self.flush()
                self.lines.append((len(self.words), int(el.get("n"))))
            elif tag in ("p", "l", "lb", "div", "sp", "milestone"):
                self.buffer.append(" ")
            self.buffer.append(el.text or "")
            for child in el:
                self.walk(child)
        self.buffer.append(el.tail or "")

    def app(self, el):
        """A reading that is marked up as one: <app><lem>...</lem><rdg wit="#A #B">...</rdg></app>."""
        lem = next((c for c in el if local(c) == "lem"), None)
        found = [r for r in el.iter() if local(r) == "rdg" and nearest_app(r) is el and r.get("wit")]
        if lem is None or not found:
            return
        say = lambda e: " ".join(unicodedata.normalize("NFC", lemma_text(e)).split())
        groups = []
        for r in found:
            kind = r.get("type") or ""
            text = "omitted" if kind == "omission" or not say(r) else ("added " if kind == "addition" else "") + say(r)
            groups.append(f"{text} {' '.join(x.lstrip('#') for x in r.get('wit').split())}")
        self.marked.append((len(self.words), f"{shorten(say(lem)) or '(nothing)'}] {'; '.join(groups)}"))


def nearest_app(el):
    return next((a for a in el.iterancestors() if local(a) == "app"), None)


def lemma_text(el) -> str:
    """The words of a lemma or a reading, without the readings inside it."""
    out = [el.text or ""]
    for child in el:
        if local(child) and local(child) not in ("rdg", "rdgGrp", "note", "ref", "witDetail"):
            out.append(lemma_text(child))
        out.append(child.tail or "")
    return "".join(out)


def shorten(text: str) -> str:
    ws = text.split()
    return text if len(ws) <= 7 else " ".join(ws[:2] + ["…"] + ws[-2:])


def witness_name(el) -> str:
    return " ".join(" ".join("".join(c.itertext()).split()) for c in el if local(c) in ("name", "idno", "bibl", "msDesc")).strip(" .,;")


def local(el) -> str:
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


def note_text(el) -> str:
    """A note's words, without the notes the files sometimes have inside it."""
    out = [el.text or ""]
    for child in el:
        tag = local(child)
        if tag == "lb":
            out.append(" ")
        if tag and tag != "note":
            out.append(note_text(child))
        out.append(child.tail or "")
    return "".join(out)


def edition(root) -> str:
    """"Wallies, 1891": the printed edition, as the heading of its readings."""
    desc = next((e for e in root.iter() if local(e) == "sourceDesc"), None)
    if desc is None:
        return ""
    surname = lambda e: next((x for x in e.iter() if local(x) == "surname"), e)
    names = [" ".join("".join(surname(e).itertext()).split()) for e in desc.iter() if local(e) == "editor"]
    dates = [" ".join("".join(e.itertext()).split()) for e in desc.iter() if local(e) == "date"]
    names = [re.sub(r"\(.*?\)|,? ?(ed|eds|editor)\.?$|,? [A-Z][A-Za-z]?\. ?[A-Z]\.?$", "", n).strip(" ,.;") for n in names if n]
    names = [n.split(",")[0] if "," in n else n.split()[-1] for n in names if n]
    year = next((m[0] for d in dates if (m := re.search(r"1[5-9]\d\d|20\d\d", d))), "")
    return ", ".join(x for x in (" and ".join(dict.fromkeys(names[:2])), year) if x)


# ---------------------------------------------------------------- lining the stream up with the pack

def anchors(a: list[str], b: list[str], n: int = 4) -> list[tuple[int, int]]:
    """Word runs that stand once in each text, in the same order in both (a longest rising run)."""
    def once(ws):
        seen = {}
        for i in range(len(ws) - n + 1):
            k = tuple(ws[i:i + n])
            seen[k] = -1 if k in seen else i
        return seen
    sa, sb = once(a), once(b)
    pairs = sorted((i, sb[k]) for k, i in sa.items() if i >= 0 and sb.get(k, -1) >= 0)
    tails, pos, back = [], [], [None] * len(pairs)
    for x, (_, j) in enumerate(pairs):
        k = bisect.bisect_left(tails, j)
        if k == len(tails):
            tails.append(j)
            pos.append(x)
        else:
            tails[k] = j
            pos[k] = x
        back[x] = pos[k - 1] if k else None
    out, x = [], pos[-1] if pos else None
    while x is not None:
        out.append(pairs[x])
        x = back[x]
    return out[::-1]


class Aligned:
    def __init__(self, stream: list[str], pack: list[str]):
        self.pairs = anchors(stream, pack)
        self.at = [i for i, _ in self.pairs]
        self.share = len(self.pairs) / max(1, min(len(stream), len(pack)))

    def __call__(self, i: int) -> int | None:
        """The pack's word for the stream's word i, or None where the two have nothing in common nearby."""
        k = bisect.bisect_right(self.at, i) - 1
        before = self.pairs[k] if k >= 0 else None
        after = self.pairs[k + 1] if k + 1 < len(self.pairs) else None
        if before and i - before[0] <= 60:
            j = before[1] + (i - before[0])
            return min(j, after[1]) if after else j
        if after and after[0] - i <= 60:
            return max(0, after[1] - (after[0] - i))
        return None


# ---------------------------------------------------------------- what is a reading

MARK = re.compile(
    r"\]|\b(?:om|omm|add|codd?|mss?|vulg|vg|ci|coni|conj|corr|del|secl|seclus|transp|superscr|suprascr|supra scr|mg|mrg|marg|edd?|libr[ij]|scripsi|"
    r"scr|rell|cett?|ceteri|lac|ras|eras|expunx|inser|ins|suppl|delevi|addidi|inserui|correxi|dett|deteriores|uolg|uulg)\b\.?|"
    r"\b(?:omitted|omits?|added|adds|bracket(?:s|ed)|deleted|inserted|corrected|corrects|emend\w*|conject\w*|manuscripts?|reads?|readings?|MSS?)\b", re.I)
SIGLA = re.compile(r"(?<![\w.])(?:[A-Z][A-Za-z]{0,2}\d?|[A-Z]{1,8}|[a-z]|[Α-Ω]{1,3}|[α-ω]|\d?[A-Z]\d)(?![\w.])")
REFERENCE = re.compile(r"^(?:\(\d+\) )?[\[(]*(?:\(?(?:cf|vgl|cp|see|v|vid|vide|sc|i\.? ?e|id|ib|ibid|idem|p|pp|fr|sim|exc)\b|[=═]|(?:[IV]+ )?[A-ZΑ-Ω][\w]{0,6}\.? ?(?:[IVXLC]+|\d+)[ ,.:])", re.I)


PROSE = re.compile(r"\b(?:the|of|is|was|see|note|and|this|that|in|for|which)\b")
OF_MANUSCRIPTS = re.compile(r"\bMSS?\b|\b[Cc]odd?\b|\bom\.|\badd\.|\b(?:omit\w*|added|bracket\w*|deleted|insert\w*|emend\w*|conject\w*|manuscripts?|reads?|readings?)\b")


def is_reading(text: str, greek: bool) -> bool:
    bare = re.sub(r"\s+", " ", text)
    if len(PROSE.findall(bare)) >= 3 and not OF_MANUSCRIPTS.search(bare):
        return False                                     # an explanation in English
    if REFERENCE.match(bare) and "]" not in bare:
        return False
    if len(re.findall(r"\b(?:cf|vgl)\.?\b", bare)) and not re.search(r"\]|\bom\b|\badd\b|codd", bare):
        return False
    if MARK.search(bare):
        return True
    if greek:
        return bool(GREEK.search(bare)) and bool(SIGLA.search(re.sub(r"[\u0370-\u03ff\u1f00-\u1fff]{2,}", " ", bare)))
    return bool(re.search(r"[a-z]{2,}", bare)) and bool(SIGLA.search(bare)) and not re.search(r"\d+, ?\d+", bare)


NUMBER = re.compile(r"(?:(?<=^)|(?<=[\s|(—–]))(\d{1,3})(?:(?: ?[.,–—-] ?| )(\d{1,3}))*(?=[\s*(\[«»„“‘<—|]+[^\s\d])")


def entries(text: str) -> list[tuple[int, str]]:
    """A page's apparatus in its entries: [(printed line, text)]. Numbers that do not rise are part of an entry."""
    marks = []
    for m in NUMBER.finditer(text):
        n = int(m[1])
        before = text[max(0, m.start() - 9):m.start()].rstrip()
        if n == 0 or n > 130 or re.search(r"(?:\b(?:p|pp|cf|vgl|cap|fr|vs|man|lin|ep|nr|vol|fol|ed|lib|[a-z]\d?)\.|\b(?:p|pp|cf|vgl|cap|fol)|[,:=§]|\b(?:I{1,3}|I?[VX]I{1,3}|[XLC]{2,}[IVXLC]*|I[VX])|\d\.)$", before):
            continue
        marks.append((n, m.start(), m.end()))
    # the longest rising run of line numbers
    best = [1] * len(marks)
    back = [None] * len(marks)
    for i in range(len(marks)):
        for j in range(max(0, i - 40), i):
            if marks[j][0] <= marks[i][0] and best[j] + 1 > best[i]:
                best[i], back[i] = best[j] + 1, j
    if not marks:
        return []
    run, i = [], max(range(len(marks)), key=lambda k: best[k])
    while i is not None:
        run.append(marks[i])
        i = back[i]
    run.reverse()
    if run[0][1] > 40 and run[0][1] > 0.3 * len(text):
        return []
    ends = [s for _, s, _ in run[1:]] + [len(text)]
    return [(n, part.strip(" |‖—–\t")) for (n, _, e), stop in zip(run, ends)
            for part in re.split(r" ?[|‖] ?", text[e:stop]) if part.strip(" |‖—–.\t")]


# ---------------------------------------------------------------- words of the editors in English

ENGLISH = [(re.compile(p), r) for p, r in [
    (r"\bom(?:m|is)?\.", "omitted"), (r"\badd(?:id)?\.", "added"), (r"\bcodd\.", "the manuscripts"), (r"\bcod\.", "manuscript"),
    (r"\blibri\b", "the manuscripts"), (r"\b(?:ci|coni|conj|coniec)\.", "conjectured"), (r"\bcorr\.", "corrected"), (r"\bdel\.", "deleted"),
    (r"\b(?:secl|seclus)\.", "bracketed"), (r"\b(?:transp|trsp)\.", "moved"), (r"\b(?:in )?(?:mg|mrg|marg)\.", "in the margin"),
    (r"\b(?:in )ras\.", "over an erasure"), (r"\b(?:supers|supras|supra s)cr?r?\.", "above the line"), (r"\bedd\.", "the editions"),
    (r"\bvulg\.", "the common text"), (r"\b(?:ut )?vid(?:etur|\.)", "apparently"), (r"\b(?:cet|cett|rell|reliqui|ceteri)\b\.?", "the rest"),
    (r"\blac\.", "gap"), (r"\b(?:eras)\.", "erased"), (r"\bscripsi\b", "(this editor)"), (r"\b(?:suppl)\.", "supplied"), (r"\b(?:inser|ins)\.", "inserted"),
    (r"\bm\. ?2\b", "second hand"), (r"\bm\. ?1\b", "first hand"), (r"\bprob(?:at|\.)", "approved by"), (r"\bexpunx(?:it|\.)", "deleted"),
]]
ENGLISH_GREEK = [(re.compile(p), r) for p, r in [       # beside Greek these Latin words are always the editor's
    (r"\bpost\b", "after"), (r"\bante\b", "before"), (r"\balterum\b|\balt\.", "(second)"), (r"\bprius\b|\bpr\.", "(first)"),
    (r"\bin ras\b", "over an erasure"), (r"\bom\b", "omitted"), (r"\badd\b", "added"), (r"\bcorr\b", "corrected"), (r"\bfort\.|\bfortasse\b", "perhaps"),
    (r"\bex\b", "from"), (r"\bet\b", "and"), (r"\bdeest in\b", "missing in"), (r"\bcollocant\b|\bcolloc\.", "placed by"),
    (r"\bsed\b", "but"), (r"\bbis\b", "twice"), (r"\(\((first|second)\)\)", r"(\1)"),
]]


BETA = re.compile(r"(?<![\w*])(?!and/or\b)(?:\*[)(]?[/=\\]?)?[a-z](?:[)(](?=[/=\\]?[a-z]))?(?:[a-z][)(](?=[/=\\]?[a-z])|[a-z]|[/=\\]\|?|\||\+)*(?![\w])")
LETTERS = dict(zip("abgdezhqiklmncoprstufxyw", "αβγδεζηθικλμνξοπρστυφχψω"))
SIGNS = {")": "\u0313", "(": "\u0314", "/": "\u0301", "\\": "\u0300", "=": "\u0342", "|": "\u0345", "+": "\u0308"}


def greek_of(m) -> str:
    """Greek that a file still has in Beta code: "kuri/ou" -> "κυρίου"."""
    if not re.search(r"[)(/=\\]", m[0]):
        return m[0]
    out, held, upper = "", "", False
    for c in m[0]:
        if c == "*":
            upper = True
        elif c in SIGNS and upper:
            held += SIGNS[c]
        elif c in SIGNS:
            out += SIGNS[c]
        elif c in LETTERS:
            out += (LETTERS[c].upper() if upper else LETTERS[c]) + held
            held, upper = "", False
        else:
            out += c
    return unicodedata.normalize("NFC", re.sub("σ(?![α-ω\u0300-\u0345])", "ς", out))


def plain(text: str, greek: bool) -> str:
    if greek and re.search(r"[a-z]=|[a-z]\([a-z]|\*[)(]", text):
        text = BETA.sub(greek_of, text)
    for p, r in ENGLISH + (ENGLISH_GREEK if greek else []):
        text = p.sub(r, text)
    return re.sub(r"\s+([,.;:\])])", r"\1", re.sub(r"\s+", " ", text)).strip()


# ---------------------------------------------------------------- one work

def lemma_of(text: str, greek: bool) -> list[str]:
    head = text.split("]")[0] if "]" in text[:120] else re.split(r"[:;]", text)[0]
    found = [w for w in words(head) if len(w) > 1 and (not greek or GREEK.match(w))]
    return found[:4]


def near(word: str, other: str) -> bool:
    """Two forms of one word: a reading is mostly a letter or two away from the text."""
    if word == other:
        return True
    if min(len(word), len(other)) < 4 or abs(len(word) - len(other)) > 3:
        return False
    k = 0
    while k < min(len(word), len(other)) and word[k] == other[k]:
        k += 1
    return k >= max(3, 0.6 * max(len(word), len(other)))


def place(line: int, lines: int, text: str, page: tuple[int, int], stream: Stream, greek: bool) -> tuple[int, str]:
    """(word index, how it was found) of a page's entry."""
    a, b = page
    marks = [(n, i) for i, n in stream.lines[bisect.bisect_left(stream.lines, (a, 0)):bisect.bisect_left(stream.lines, (b, 0))]]
    points = [(1, a)]
    for n, i in marks:
        if n > points[-1][0] and i >= points[-1][1]:
            points.append((n, i))
    points.append((max(lines + 1, points[-1][0] + 5 if len(points) > 1 else 0), b))
    k = max(0, min(bisect.bisect_right([n for n, _ in points], line) - 1, len(points) - 2))
    (n0, i0), (n1, i1) = points[k], points[k + 1]
    guess = int(i0 + (i1 - i0) * min(1.0, (line - n0 + 0.5) / max(1, n1 - n0)))
    lemma = lemma_of(text, greek)
    here = stream.words[a:b]
    best = None
    for depth, test in ((2, str.__eq__), (1, str.__eq__), (1, near)):
        if len(lemma) < depth:
            continue
        for x in range(len(here) - depth + 1):
            if all(test(here[x + d], lemma[d]) for d in range(depth)):
                far = abs(a + x - guess)
                if best is None or far < best[0]:
                    best = (far, a + x)
        if best and best[0] <= 45 + 0.1 * (b - a):
            return best[1], "word"
        best = None
    return max(a, min(guess, b - 1)), "line"


def readings(path: Path, pack_words: list[str], greek: bool) -> tuple[list[tuple[int, str]], str, dict]:
    """[(pack word index, reading)] of a TEI file, its edition, and counts."""
    stream = Stream(path)
    stats = Counter(notes=len(stream.notes) + len(stream.marked))
    if not stats["notes"]:
        return [], stream.source, stats
    aligned = Aligned(stream.words, pack_words)
    stats["aligned"] = round(100 * aligned.share)
    found = []
    for at, text in stream.marked:
        j = aligned(at)
        stats["marked" if j is not None else "lost"] += 1
        if j is not None:
            found.append((j, text))
    pages = stream.pages + [len(stream.words)]
    for at, text in stream.notes:
        items = entries(text)
        if len(items) >= 2 or (len(items) == 1 and re.match(r"\d", text)):
            good = [is_reading(t, greek) for _, t in items]
            if sum(good) < 0.35 * len(good):
                stats["not readings"] += 1
                continue
            k = bisect.bisect_left(pages, at) - 1                # the note stands at the foot of its page
            page = (pages[max(0, k)], max(at, pages[max(0, k)] + 1))
            lines = max(n for n, _ in items)
            for (n, t), ok in zip(items, good):
                if not ok:
                    continue
                i, how = place(n, lines, t, page, stream, greek)
                j = aligned(i)
                stats[how if j is not None else "lost"] += 1
                if j is not None:
                    found.append((j, plain(t, greek)))
        elif is_reading(text, greek):
            j = aligned(max(0, at - 1))
            stats["inline" if j is not None else "lost"] += 1
            if j is not None:
                found.append((j, plain(text, greek)))
        else:
            stats["not readings"] += 1
    stats["witnesses"] = stream.witnesses
    return found, stream.source, stats


def key_to(text: str, witnesses: dict) -> str:
    """The manuscripts behind the letters that a section's readings use, where the edition lists them."""
    used = [w for w in witnesses if re.search(rf"(?<![\w]){re.escape(w)}(?![\w])", text)]
    return "Manuscripts: " + "; ".join(f"{w} {witnesses[w]}" for w in used) if used else ""


def work(job):
    """The notes of one work, from the edition it was made of (the best fitting, where there are several) or from several parts."""
    key, parts, language, passages = job
    rows, total = [], Counter()
    for paths in parts:
        best = None
        for path in paths:
            r, s = one_file(path, language, passages)
            if best is None or s.get("aligned", 0) > best[1].get("aligned", 0):
                best = r, s
        if best and (best[1].get("aligned", 0) >= 15):
            rows += best[0]
            total.update({k: v for k, v in best[1].items() if isinstance(v, int)})
    return key, rows, dict(total)


def one_file(path, language, passages):
    pack_words, starts, where = [], [], []
    for book, ref, text in passages:
        starts.append(len(pack_words))
        where.append((book, ref))
        pack_words += words(text)
    if not pack_words:
        return [], {}
    try:
        found, source, stats = readings(path, pack_words, language == "grc")
    except (etree.XMLSyntaxError, RecursionError) as e:
        return [], {"error": str(e)[:80]}
    sections: dict = {}
    for j, text in found:
        k = bisect.bisect_right(starts, min(j, len(pack_words) - 1)) - 1
        sections.setdefault(where[k], []).append(text)
    names, rows = stats.pop("witnesses", {}), []
    for (b, r), ts in sections.items():
        text = "\n".join(dict.fromkeys(ts))
        rows.append((b, r, f"var-{language}", source, "\n".join(x for x in (text, key_to(text, names)) if x)))
    return rows, dict(stats)


SWETE = dict(zip("GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH".split(), (1, 2, 3, 4, 5, 6, 8, 10, 11, 12, 13, 14, 15, 16)))
SWETE.update(dict(zip("PSA PRO ECC SNG JOB HOS AMO MIC JOL OBA JON NAM HAB ZEP HAG ZEC MAL ISA JER BAR LAM EZK WIS SIR JDT".split(),
                      (27, 29, 30, 31, 32, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 53, 33, 34, 20))))


def parts_of(key: str, files: dict) -> list[list[Path]]:
    """The TEI files a work was made of: [[editions of part 1], [editions of part 2]...]."""
    by_work = lambda short: [p for name, ps in files["short"].items() if name == short for p in ps]
    if key.startswith("bible."):                         # Swete's readings beside the Septuagint of the Bible books
        n = SWETE.get(key[6:])
        return [by_work(f"tlg0527.tlg{n:03d}")] if n else []
    if key.startswith(("fathers.csel.", "fathers.pta.")):
        return [by_work(key.split(".", 2)[2])]
    if key.startswith("fathers."):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fathers"))
        from english_map import BORROWED
        return [by_work(urn) for name, _, _, parts in BORROWED if name == key.split(".", 2)[2] for urn, *_ in parts]
    name = key.rsplit(":", 1)[-1]
    return [[files["name"][name]]] if name in files["name"] else []


def jobs(con, dirs, only):
    files = {"name": {}, "short": {}}
    for p in (p for d in dirs for p in sorted(Path(d).rglob("*.xml"))):
        if re.search(r"-(?:grc|lat)", p.stem):
            files["name"][p.stem] = p
            files["short"].setdefault(".".join(p.stem.split(".")[:2]), []).append(p)
    for wid, key in con.execute("SELECT id, key FROM works ORDER BY id").fetchall():
        if only and only not in key:
            continue
        parts = [p for p in parts_of(key, files) if p]
        v = con.execute("SELECT id, language FROM versions WHERE work_id = ? AND kind != 'english' AND language IN ('grc', 'lat') "
                        "ORDER BY language, ord", (wid,)).fetchone() if parts else None
        if v:
            yield key, parts, v[1], con.execute(
                "SELECT p.book_id, p.ref, p.text FROM passages p JOIN books b ON b.id = p.book_id "
                "WHERE b.work_id = ? AND p.version_id = ? ORDER BY b.ord, p.ord", (wid, v[0])).fetchall()


def add(con, rows):
    """Put notes after those a book already has."""
    con.executescript(NOTES)
    last = dict(con.execute("SELECT book_id, max(ord) FROM notes GROUP BY book_id"))
    for book, *rest in rows:
        last[book] = last.get(book, -1) + 1
        con.execute("INSERT INTO notes(book_id, ref, ord, language, source, text) VALUES (?,?,?,?,?,?)",
                    (book, rest[0], last[book], *rest[1:]))


def begin(con):
    """Take out the readings of an earlier run, and remember where this run's begin."""
    con.executescript(NOTES)
    row = con.execute("SELECT value FROM meta WHERE key = 'readings_from'").fetchone()
    if row:
        con.execute("DELETE FROM notes WHERE id >= ?", (int(row[0]),))
    first = con.execute("SELECT coalesce(max(id), 0) + 1 FROM notes").fetchone()[0]
    con.execute("INSERT OR REPLACE INTO meta VALUES ('readings_from', ?)", (str(first),))


def check(con, least):
    """Stop a build whose readings came out empty or hang on sections that are not there."""
    first = int(con.execute("SELECT value FROM meta WHERE key = 'readings_from'").fetchone()[0])
    rows, books = con.execute("SELECT count(*), count(DISTINCT book_id) FROM notes WHERE id >= ?", (first,)).fetchone()
    lost = con.execute("SELECT count(*) FROM notes n WHERE id >= ? AND NOT EXISTS "
                       "(SELECT 1 FROM passages p WHERE p.book_id = n.book_id AND p.ref = n.ref)", (first,)).fetchone()[0]
    print(json.dumps({"sections with readings": rows, "books": books, "without a passage": lost}))
    if rows < least or lost:
        raise SystemExit("the readings are not right")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", type=Path)
    ap.add_argument("--tei", type=Path, action="append", default=[])
    ap.add_argument("--only")
    ap.add_argument("--skip", nargs="*", default=[], help="works whose readings come from elsewhere")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--begin", action="store_true", help="only take out the readings of an earlier run")
    ap.add_argument("--check", action="store_true", help="only look at what the readings came to")
    ap.add_argument("--least", type=int, default=1000, help="with --check: how many sections must have readings")
    a = ap.parse_args(argv)
    sys.setrecursionlimit(10000)
    con = sqlite3.connect(a.pack)
    if a.begin or a.check:
        begin(con) if a.begin else check(con, a.least)
        con.commit()
        return
    con.execute("PRAGMA synchronous=OFF")
    total, report = Counter(), {}
    with ProcessPoolExecutor(a.jobs) as pool:
        todo = (j for j in jobs(con, a.tei, a.only) if not any(s in j[0] for s in a.skip))
        for key, rows, stats in pool.map(work, todo, chunksize=4):
            if rows:
                add(con, rows)
                total.update(works=1, sections=len(rows), readings=sum(r[4].count("\n") + 1 for r in rows))
            total.update({k: v for k, v in stats.items() if isinstance(v, int) and k != "aligned"})
            if stats.get("notes"):
                report[key] = {**stats, "sections": len(rows)}
    con.commit()
    con.close()
    print(json.dumps(total))
    if a.report:
        a.report.write_text(json.dumps({"total": total, "works": report}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
