"""Greek works of Migne's Patrologia Graeca for the Orthodox pack, from the page texts of github.com/Fabio3rs/BibliothecaPatristica (CC0).

    python greek.py FOLDER MODEL       # FOLDER: PGnnn.txt with "### leaf | text" before each page; MODEL: see mend_greek.py

writes data/orthodox-greek.txt.xz, which the build reads:

    ## key <tab> volume
    # chapter
    paragraph

The pages give the Greek and the Latin in turn. What is Greek is kept, by its letters; the lines that the reading of a page repeats are dropped.
"""
import functools
import html
import lzma
import re
import statistics
import sys
import unicodedata
from pathlib import Path

FILE = Path(__file__).resolve().parent / "data" / "orthodox-greek.txt.xz"
GREEK, LATIN = re.compile("[\u0370-\u03ff\u1f00-\u1fff]"), re.compile("[A-Za-zÀ-ÿœæ]")
ASIDE = {"nota_marginal", "nota_rodape", "rodape", "aparato", "aparato_critico", "apparato_critico", "aparto_critico", "outro", "nota", "ilegivel"}
VALUES = dict(zip("αβγδεϛζηθικλμνξοπϟρστυφχψω", (*range(1, 11), *range(20, 100, 10), *range(100, 900, 100)))) | {"ς": 6, "ϝ": 6}
LOOKALIKE = str.maketrans("ABEZHIKMNOPTYXϞF", "ΑΒΕΖΗΙΚΜΝΟΡΤΥΧϞϜ")


def number(word):
    """The value of a Greek numeral, None when it is none."""
    word = "".join(c for c in unicodedata.normalize("NFD", word.translate(LOOKALIKE)) if c.isalpha() or c in "ϛϟ").lower()
    word = word.replace("στ", "ϛ") if len(word) < 4 else word
    values = [VALUES.get(c) for c in word]
    if not values or None in values or len(set(values)) < len(values) or values != sorted(values, reverse=True):
        return None
    return sum(values)


def greek_runs(line):
    """The Greek of a line that has both columns in it."""
    runs, now = [], []
    for word in line.split():
        g, a = len(GREEK.findall(word)), len(LATIN.findall(word))
        if g or a:
            kind = g >= a
            if now and now[0] != kind:
                runs.append(now)
                now = []
            now = now or [kind]
        if now:
            now.append(word)
    runs.append(now)
    return [" ".join(r[1:]) for r in runs if r and r[0] and len(GREEK.findall(" ".join(r[1:]))) > 3]


def volume(folder, name):
    """{leaf: [(column, line)]} with the Greek lines only."""
    parts = re.split(r"(?m)^### (\d+) \| ?", (folder / f"{name}.txt").read_text("utf-8"))
    pages = {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}
    out = {}
    for leaf, text in sorted(pages.items()):
        tag, seen, lines, column = "", set(), [], None
        for line in html.unescape(text).split("\n"):
            line = line.strip()
            m = re.match(r"\[([a-z_]+)\]\s*(.*)", line)
            if m:
                tag, line = m[1], m[2]
            if not line:
                continue
            if column is None and re.search(r"\d", line):
                column = (re.findall(r"\b\d{1,4}\b", line) or [None])[0]
                line = re.sub(r"\b\d{1,4}\b", " ", line)
            if tag in ASIDE:
                continue
            g, a = len(GREEK.findall(line)), len(LATIN.findall(line))
            for piece in [line] if g and not a else greek_runs(line) if g > 3 and a else []:
                if len(piece) > 25 and piece in seen:
                    continue
                seen.add(piece)
                lines.append((column, piece.strip()))
        out[leaf] = lines
    return out


def clean(p):
    p = re.sub(r"\s*\*+|[⁰¹²³⁴⁵⁶⁷⁸⁹]+|[†‡|~^_]|\\", "", p)
    p = re.sub(r"(?<=[α-ωά-ώἀ-ῼ])-(?=[α-ωά-ώἀ-ῼ])", "", p)
    p = re.sub(r"\(\s*(?:\d{1,3}|[a-zα-ω]{1,2})\s*\)", "", p)
    p = re.sub(r"(?<=[ .,·;])\d{1,3}(?=[ .,])", "", p)                       # pages of older editions
    return re.sub(r"\s+([.,·;:])", r"\1", re.sub(r"\s+", " ", p)).strip()


NUMERAL = re.compile(r"^([Α-Ωα-ωϛϚϟϞ]{1,4})[ʹʼ'΄´᾽’`]+\.\s+")


def joined(lines):
    """The lines as paragraphs: one ends at a sentence's end in a line clearly shorter than most, or before a numeral that counts chapters."""
    width = statistics.median([len(x) for x in lines] or [0])
    out, now = [], ""
    for line in lines:
        if now and NUMERAL.match(line) and re.search(r"[.;·:!»]\W*$", now):
            out.append(now)
            now = ""
        now = now[:-1] + line if re.search(r"\w[-‐¬]$", now) else f"{now} {line}".strip()
        if len(line) < .8 * width and re.search(r"[.;!»]\W*$", line):
            out.append(now)
            now = ""
    return [c for p in (*out, now) if len(c := clean(p)) > 1]


def capitals(line):
    letters = [c for c in line if c.isalpha()]
    return len(letters) > 4 and sum(c.isupper() for c in letters) > .7 * len(letters)


def roman(word):
    values = [{"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}[c] for c in word]
    return sum(-v if v < max(values[i:]) else v for i, v in enumerate(values))


def latin_heads(folder, name, pattern):
    """{number: leaf} of the first page where the Latin has the heading of a chapter."""
    out = {}
    for m in re.finditer(r"(?ms)^### (\d+) \| ?(.*?)(?=^### |\Z)", (folder / f"{name}.txt").read_text("utf-8")):
        for h in re.finditer(pattern, m[2]):
            out.setdefault(int(m[1]), []).append(roman(h[1]))
    return out


def openings(pages, first, last, found, heads):
    """marks for the numbers that `found` lacks between the ones it has: where a new paragraph begins on the page with the Latin heading."""
    marks = {}
    for leaf, numbers in heads.items():
        if first <= leaf <= last:
            used = -1
            for n in sorted(set(numbers)):
                if n not in found and n not in marks and n <= max([*found, 0]) + 3:
                    lines = [x for _, x in pages[leaf]]
                    new = [i for i, x in enumerate(lines) if i and re.search(r"[.;!»]\W*$", lines[i - 1]) and len(lines[i - 1]) < 40]
                    new = [i for i in new if i > used and lines[i] not in lines[:i]]
                    new = [i for i in new if re.match(r"(?:Περὶ|Ὅτι|Παρ|ΚΕΦ)", lines[i])] or [i for i in new if lines[i][0] in "«"] or new
                    if new:
                        used = new[0]
                        marks[n] = (leaf, "^" + re.escape(lines[new[0]]))
    return marks


def numbers(said, fixed, after, step, sure):
    """{line: number}: the longest rising chain of the numbers read, and between its links the headings that were misread."""
    lines = sorted(said)
    best = {}                                    # {line: (length of the chain that ends here, the line before)}
    for at, i in enumerate(lines):
        if said[i] > after:
            before = [(best[j][0] + (100 if j in fixed else 1), j) for j in lines[:at] if j in best and said[j] < said[i]]
            best[i] = max(before, default=(0, None), key=lambda b: (b[0], b[1] or 0))
    end = max(best, key=lambda i: (best[i][0] + (100 if i in fixed else 1), -said[i]), default=None)
    chain = []
    while end is not None:
        chain.append(end)
        end = best[end][1]
    chain = chain[::-1]
    if not sure:                                 # a number far above its neighbours is a misreading that happens to rise
        chain = [i for k, i in enumerate(chain) if i in fixed or said[i] - (said[chain[k - 1]] if k else after) <= step or k + 1 < len(chain) and said[chain[k + 1]] - said[i] <= step]
    given = {i: said[i] for i in chain}
    n = after
    for at, i in enumerate(lines):
        if i in given:
            n = given[i]
        elif sure or not said[i]:
            following = next((given[j] for j in lines[at:] if j in given), 10 ** 6)
            if n + 1 < following:
                n += 1
                given[i] = n
    return given


def work(pages, first, last, start="", end="", heads="", names=None, label="", marks=None, after=0, step=4, titled=False, sure=False):
    """[(label, paragraphs)] from `start` on leaf `first` to `end` on leaf `last`.

    heads: what opens a chapter; its number, if it has one, must be near the one expected. names: {number: label} or None.
    marks: {number: (leaf, words)}: chapters whose heading was misread, opened where these words stand on the leaf.
    after: the number before the first; step: how far a number may jump; titled: the rest of the heading's line is the chapter's title;
    sure: a heading with a misread number counts as the next.
    """
    pages = {leaf: [x for _, x in pages.get(leaf, ())] for leaf in range(first, last + 1)}
    for n, (leaf, words) in (marks or {}).items():
        at, m = next(((i, m) for i, x in enumerate(pages[leaf]) if isinstance(x, str) and (m := re.search(words, x))), (None, None))
        if m is None:
            raise SystemExit(f"no {words!r} on leaf {leaf}")
        x = pages[leaf][at]
        pages[leaf][at:at + 1] = [*filter(None, [x[:m.start()]]), (n, x[m.start():])]
    lines = [x for leaf in range(first, last + 1) for x in pages[leaf]]
    if start:
        at = next((i for i, x in enumerate(lines) if isinstance(x, str) and re.search(start, x)), None)
        if at is None:
            raise SystemExit(f"no line {start!r} from leaf {first}")
        lines = lines[at:]
    if end:
        tail = len(pages[last])
        at = next((i for i, x in enumerate(lines) if i >= len(lines) - tail and isinstance(x, str) and re.search(end, x)), None)
        if at is None:
            raise SystemExit(f"no line {end!r} on leaf {last}")
        lines = lines[:at]
    said = {}                                    # {line: the number its heading gives, 0 for none that can be read}
    for i, x in enumerate(lines):
        if not isinstance(x, str):
            said[i] = x[0]
        elif heads and (m := re.match(heads, x)):
            said[i] = number(m[1]) or 0 if m.groups() and m[1] else 0
    given = numbers(said, {i for i in said if not isinstance(lines[i], str)}, after, step, sure or not re.compile(heads or "").groups)
    found = [["", []]]
    for i, x in enumerate(lines):
        if i in given:
            n = given[i]
            found.append([(names or {}).get(n) or f"{label} {n}".strip(), []])
            x = re.sub(f"^(?:{heads})" if heads else "$^", "", x if isinstance(x, str) else x[1]).strip(" .—")
            if titled and x:
                found[-1][0] = f"{n}. {clean(re.sub(r'\[.*', '', x)).strip(' .')}"
                continue
        if x:
            found[-1][1].append(x)
    out = []
    for name, ls in found:
        ls = [x for x in ls if not capitals(x)] if len(ls) > 8 else ls
        if ps := joined(ls):
            out.append((name, ps))
    return out


CAPUT = r"(?:\d+ )?[ΚK][ΕE][ΦF](?:[Α-ΩA-Zα-ωά-ώ]*[.᾽'ʹ]+\s*|[Α-ΩA-Z]*\s+)([Α-ΩϚA-Z]{1,6})(?![Α-Ωα-ωά-ώ])[\Wʹ]*"
MARK = r"['ʹ΄᾽΄’`]"
SCRIPTURE = "PG123 80 251 28 matthew;PG123 254 349 16 mark;PG123 351 587 24 luke;PG123 589 716 7 john;PG124 11 175 21 john;PG124 177 289 16 romans;PG124 290 421 16 1-corinthians;PG124 422 501 13 2-corinthians;" \
          "PG124 502 541 6 galatians;PG124 542 599 6 ephesians;PG124 600 632 4 philippians;PG124 633 669 4 colossians;PG124 670 693 5 1-thessalonians;PG124 694 710 3 2-thessalonians;PG125 9 50 6 1-timothy;" \
          "PG125 51 77 4 2-timothy;PG125 78 97 3 titus;PG125 98 104 1 philemon;PG125 105 288 13 hebrews;PG125 503 610 40 acts;PG125 611 645 1 acts-2;PG125 646 688 5 james;PG125 689 720 5 1-peter;PG125 721 745 3 2-peter;" \
          "PG126 9 39 5 1-john;PG126 40 45 1 2-john;PG126 46 48 1 3-john;PG126 49 60 1 jude"
HOMILIES = {2: (13, "^Εἰς τὴν κατὰ τὸν Τελών"), 4: (28, "^Εἰς τὸ Εὐαγγέλιον τῆς δευτ"), 6: (42, "^Προτρεπτικὴ πρὸς"), 8: (51, "^Περὶ πίστεως"), 9: (56, "^Ἐν τῷ καιρ"), 11: (66, "^Εἰς τὸν τίμιον"), 12: (77, "^Ἐν τῇ τετάρτῃ"),
            13: (83, "^Τῇ πέμπτῃ"), 18: (122, "^Τῇ Κυριακῇ τν Μυρο"), 20: (137, "^Εἰς τ κατὰ"), 21: (142, "^Εἰς τὴν Ἀνάληψιν"), 22: (147, "^Εἰς τὴν αὐτὴν"), 26: (170, "^Ἐκφων"), 27: (175, "^Ἐκφωνηθεῖσα καὶ"), 28: (181, "^Ἐκχωρηθεῖσα"),
            30: (192, "Υπόθεσις ἔχο"), 31: (198, "^Ἐκφων"), 33: (210, "^Περὶ ἀρετῶν"), 35: (222, "^Εἰς τὴν αὐτὴν τοῦ"), 36: (229, "ΟΜΙΛΙΑ ΛΖ"), 38: (241, "^Εἰς τὸ πρῶτον"), 39: (247, "ΟΜΙΛΙΑ ΑΘ"), 41: (261, "^Εἰς τὸ τῆς δεκά")}


def table():
    """(key, volume, leaves, how to divide)"""
    for line in SCRIPTURE.split(";"):
        volume, first, last, most, key = line.split()
        yield f"theophylact.{key}", volume, int(first), int(last), {"heads": CAPUT, "label": "Κεφ.", "latin": r"CAP(?:UT|\.) ([IVXL]+)\b" if not key.startswith("acts") else None, "most": int(most), "after": 7 if volume == "PG124" and key == "john" else 0}
    prophet = {"heads": r"(?:ΚΕΦΑΛΑΙΟΝ ΠΡΩΤΟΝ|ΚΕΦ\w*\.? ([Α-Ωα-ωϚς]{1,3}))(?![Α-Ωα-ωά-ώ])[\Wʹ]*", "label": "Κεφ.", "latin": r"CAP(?:UT|\.) ([IVXL]+)\b"}
    for key, first, last, most in (("hosea", 288, 415, 14), ("habakkuk", 416, 458, 3), ("jonah", 459, 490, 4), ("nahum", 491, 524, 3)):
        yield f"theophylact.{key}", "PG126", first, last, prophet | {"most": most}
    yield "theophylact.presentation", "PG126", 71, 81, {}
    yield "theophylact.martyrs-of-tiberiopolis", "PG126", 82, 118, {}
    yield "theophylact.royal-education", "PG126", 133, 149, {}
    yield "theophylact.alexius", "PG126", 150, 159, {}
    yield "theophylact.letters", "PG126", 185, 286, {"heads": r"(?:ΕΠΙΣΤΟΛΗ ΠΡΩΤΗ|ΕΠΙΣΤ\w*\. ([Α-Ωα-ωϚς]{1,3}))(?![Α-Ωα-ωά-ώ])[\Wʹ]*", "label": "Ἐπιστολή", "sure": True}
    yield "palamas.homilies", "PG151", 9, 279, {"heads": r"(?:\d+ )?[ΟὉ]ΜΙΛΙΑ ([Α-ΩϚ]+)\W", "label": "Ὁμιλία", "marks": HOMILIES}
    yield "palamas.theophanes", "PG150", 459, 484, {"start": "^Θεοφάνης"}
    yield "palamas.peter-of-athos", "PG150", 502, 525, {}
    yield "palamas.to-xene", "PG150", 526, 548, {}
    yield "palamas.decalogue", "PG150", 549, 554, {}
    yield "palamas.hesychasts", "PG150", 555, 562, {}
    yield "palamas.prayer", "PG150", 563, 564, {}
    yield "palamas.chapters", "PG150", 565, 616, {"start": "ΚΕΦΑΛΑΙΑ ΦΥΣΙΚΑ"}
    yield "palamas.hagioritic-tome", "PG150", 617, 623, {}
    yield "palamas.soul-and-body", "PG150", 678, 694, {}
    yield "palamas.confession", "PG151", 386, 389, {"start": "ΟΜΟΛΟΓΙΑ"}
    yield "gregory-of-sinai.acrostic", "PG150", 624, 655, {}
    yield "gregory-of-sinai.stillness", "PG150", 656, 677, {}
    yield "cabasilas.liturgy", "PG150", 188, 249, {"start": "ΕΡΜΗΝΕΙΑ", "heads": CAPUT, "label": "Κεφ.", "latin": r"CAP(?:UT|\.) ([IVXL]+)\b", "most": 53}
    yield "cabasilas.life-in-christ", "PG150", 251, 367, {"start": "ΛΟΓΟΣ ΠΡΩΤΟΣ", "heads": r"ΛΟΓΟΣ [Α-Ω]{4,}\.?$", "label": "Λόγος",
                                                          "marks": {5: (317, r"(?<=ΠΕΜΠΤΟΣ\. )Τίνα"), 6: (323, "ΛΟΓΟΣ ΕΚΤΟΣ"), 7: (347, "ΛΟΓΟΣ ΕΒΔΟΜΟΣ")}}
    yield "cabasilas.usurers", "PG150", 368, 380, {}
    yield "cabasilas.theodora", "PG150", 381, 390, {}
    yield "theodore.antirrhetics", "PG099", 168, 221, {"heads": r"ΑΝΤΙΡΡΗΤΙΚΟΣ", "label": "Ἀντιρρητικός", "marks": {2: (181, "^ὑποπεζίων"), 3: (199, "^Δαυὶδ")}}
    yield "theodore.poems-refuted", "PG099", 222, 241, {}
    yield "theodore.problems", "PG099", 243, 253, {}
    yield "theodore.to-plato", "PG099", 254, 256, {}
    letter = {"heads": rf"([Α-ΩϚϞ]{{1,4}}){MARK}?\.?\s*(?:\(\W*\d*\W*\))?\W*?(?:—|–|--?)\s*|(?=[Α-ΩἈ-Ὧ].{{2,60}}\[[α-ωϛςϞ]{{1,6}}{MARK}?\.?\]\.?$)", "titled": True, "step": 6, "sure": True}
    yield "theodore.letters-1", "PG099", 456, 561, letter
    yield "theodore.letters-2", "PG099", 562, 843, letter
    yield "symeon.chapters", "PG120", 308, 349, {}
    yield "symeon.faith", "PG120", 353, 356, {}
    yield "symeon.three-methods", "PG120", 357, 362, {}
    yield "stethatos.centuries", "PG120", 432, 510, {"heads": r"ΕΚΑΤΟΝΤΑΣ ΠΡΩΤΗ|ΤΟΥ ΑΥΤΟΥ ΔΕΥΤΕΡΑ|ΤΡΙΤΗ ΓΝΩΣΤ", "label": "Ἑκατοντάς"}
    question = {"heads": r"[ΕἘ]ΡΩΤΗΣΙΣ ([Α-Ωα-ωϚϛϞϟΞ]{1,4})(?![Α-Ωα-ωά-ώ])[\Wʹ]*", "label": "Ἐρώτησις", "step": 9, "sure": True}
    yield "photius.amphilochia", "PG101", 46, 610, question
    yield "photius.manichaeans", "PG102", 13, 135, {"heads": r"ΛΟΓΟΣ (?:ΠΡΩΤΟΣ|([ΒΓΔ])')", "label": "Λόγος"}
    yield "photius.mystagogy", "PG102", 157, 203, {}
    yield "photius.homilies", "PG102", 292, 304, {"heads": rf"([Α-ΩϚ]{{1,3}}){MARK}\. ", "label": "Ὁμιλία"}
    codex = {"heads": rf"([Α-ΩϚϞ]{{1,4}}){MARK}\W*$", "label": "Κῶδιξ", "step": 9, "sure": True}
    yield "photius.library-1", "PG103", 23, 720, codex
    yield "photius.library-2", "PG104", 9, 238, codex | {"after": 247}
    yield "mark.ceremonies", "PG160", 790, 806, {}


def main(folder, model=None):
    volumes, out, report = {}, [], []
    for key, name, first, last, how in table():
        pages = volumes.setdefault(name, volume(folder, name))
        how = dict(how)
        latin, most = how.pop("latin", None), how.pop("most", 999)
        if latin:
            have = {int(label.split()[-1]) for label, _ in work(pages, first, last, **how) if label}
            heads = {leaf: ns for leaf, ns in latin_heads(folder, name, latin).items()}
            found = openings(pages, first, last, have, heads)
            how["marks"] = {n: x for n, x in found.items() if how.get("after", 0) < n <= most} | how.get("marks", {})
        chapters = work(pages, first, last, **how)
        if not report or not report[-1].startswith(f"{key}:"):            # a work may go on in the next volume
            out.append(f"## {key}\t{name}")
        for label, ps in chapters:
            out += [f"# {label}", *ps]
        report.append(f"{key}: {len(chapters)} chapters, {sum(len(p) for _, ps in chapters for p in ps) // 1000}K")
    if model:
        import mend_greek
        out = mend_greek.lines(model, out)
    with lzma.open(FILE, "wt", encoding="utf-8", preset=9) as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(report))


@functools.lru_cache(1)
def read(name):
    """{key: (volume, [(label, paragraphs)])} of data/NAME.txt.xz"""
    out = {}
    for line in lzma.open(FILE.with_name(f"{name}.txt.xz"), "rt", encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("## "):
            key, vol = line[3:].split("\t")
            chapters = []
            out[key] = vol, chapters
        elif line.startswith("# "):
            chapters.append((line[2:], []))
        elif line:
            chapters[-1][1].append(line)
    return out


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:3]))
