"""The two oldest complete texts of the Book of Mormon, beside the current one that lds.py loads:

* the first edition (Palmyra, 1830), spelling, grammar and misprints as printed;
* the printer's manuscript (1829-30), as the scribes left it: their own corrections applied, but not the
  typesetter's punctuation or Joseph Smith's changes for the 1837 edition.

Both come from the lds-restoration-documents repositories (MIT; read by AI from photographs of the pages and
partly checked by people). Neither text has verses, so each is lined up word by word with a text that does: the
1830 edition with the current one, and the manuscript with the 1830 edition. Old chapter headings and summaries
stay in the text, at the start of the verse they stand before.
"""
from __future__ import annotations

import json
import re
from bisect import bisect_left
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

import db
from db import ORIGINAL, Writer
from sources.lds import FRONT, PREFACE, slug

REPO = "github.com/lds-restoration-documents/"
REPO_1830, REPO_MS = "1830-grandin-palmyra-book-of-mormon", "1829-cowdery-smith-book-of-mormon-printers-manuscript"
LICENSE = "Public domain text; transcription by Latter-day Saint Restoration Documents (MIT), made with AI, not fully proofread"
FRONT_HEADS = ("THE TESTIMONY OF THREE WITNESSES.", "AND ALSO THE TESTIMONY OF EIGHT WITNESSES.")


@dataclass
class Tok:
    text: str
    para: bool = False   # a paragraph starts here
    head: bool = False   # part of a heading or chapter summary
    line: bool = False   # a manuscript line starts here
    hyphen: bool = False # ... and the scribe opened it with a hyphen: the word began on the line before
    norm: str = ""

    def __post_init__(self):
        self.norm = norm(self.text)


def norm(word: str) -> str:
    word = word.replace("&", "and").lower()
    return "".join(c for c in word if c.isalnum())


# --- reading the two transcriptions ------------------------------------------------------------------

def read_1830(md: str) -> list[Tok]:
    md = re.sub(r"\A---\n.*?\n---\n", "", md, flags=re.S)
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S).replace("GHAPTER", "CHAPTER")
    out: list[Tok] = []
    for block in re.split(r"\n\s*\n", md):
        block = block.strip()
        if not block or re.fullmatch(r"-{3,}", block):
            continue
        text = re.sub(r"^#+\s*", "", block).replace("*", "")
        # Headings, chapter summaries (in italics), imprint and signatures.
        head = block[0] == "#" or (block[0] == "*" and block[-1] == "*") or "<br>" in block or text == text.upper()
        for line in text.split("<br>"):
            # A dash joins two words without a space; split after it so that each lines up by itself.
            words = re.sub(r"—(?=\w)", "— ", line).split()
            out += [Tok(x, para=i == 0, head=head) for i, x in enumerate(words)]
    return out


def scribes_text(page: str) -> list[str]:
    """The lines of a manuscript page with the scribes' own corrections, and none of the later ones."""
    s = re.sub(r"<!--.*?-->", "", page, flags=re.S)
    s = re.sub(r"\{[^}\n]*\}@(?:pencil|ink)", "", s)
    s = re.sub(r"~~([^~\n]*)~~(@(?:1837|1830|later))?", lambda m: m[1] if m[2] else "", s)
    s = re.sub(r"\^([^^\n]*)\^(@(?:1837|1830|later))?", lambda m: "" if m[2] else m[1], s)
    s = re.sub(r"@(?:1837|1830|later)", "", s)
    return [x.strip() for x in s.split("\n") if x.strip()]


# Written between two lines and transcribed there as a line of its own; it belongs after "disputations among you".
BETWEEN_LINES = re.compile(r"\n(as there hath hitherto been neither shall there be disputations among\s+you)\n(.*? disputations among you)")


def read_manuscript(pages: Path) -> list[Tok]:
    out: list[Tok] = []
    for f in sorted(pages.glob("page-*.md")):
        lines = "\n".join(scribes_text(f.read_text(encoding="utf-8")))
        for line in BETWEEN_LINES.sub(r"\n\2 \1", lines).split("\n"):
            hyphen = line.startswith("-")
            words = re.sub(r"—(?=\w)", "— ", line.lstrip("- ")).split()
            out += [Tok(x, line=i == 0, hyphen=hyphen and i == 0) for i, x in enumerate(words)]
    return out


# --- lining up two texts -----------------------------------------------------------------------------

def blocks(a: list[str], b: list[str]) -> list[tuple[int, int, int]]:
    """Matching runs (i, j, n) of two long texts: first the word groups that occur once in each, then what lies between."""
    def once(x, n):
        seen: dict[tuple, int] = {}
        for i in range(len(x) - n + 1):
            k = tuple(x[i:i + n])
            seen[k] = -1 if k in seen else i
        return {k: i for k, i in seen.items() if i >= 0}

    n = 6
    ua, ub = once(a, n), once(b, n)
    pairs = sorted((i, ub[k]) for k, i in ua.items() if k in ub)
    # The longest run of anchors that rises in both texts.
    tails, tail_at, prev = [], [], [-1] * len(pairs)
    for x, (_, j) in enumerate(pairs):
        p = bisect_left(tails, j)
        prev[x] = tail_at[p - 1] if p else -1
        if p == len(tails):
            tails.append(j)
            tail_at.append(x)
        else:
            tails[p], tail_at[p] = j, x
    chain, x = [], tail_at[-1] if tail_at else -1
    while x >= 0:
        chain.append(pairs[x])
        x = prev[x]
    out, i, j = [], 0, 0
    for ai, bj in [*reversed(chain), (len(a), len(b))]:
        if ai < i or bj < j:
            continue
        if ai > i and bj > j:
            m = SequenceMatcher(None, a[i:ai], b[j:bj], autojunk=False)
            out += [(i + s.a, j + s.b, s.size) for s in m.get_matching_blocks() if s.size]
        if ai < len(a):
            out.append((ai, bj, 1))
        i, j = ai + 1, bj + 1
    return out


def mapping(a: list[Tok], b: list[Tok]) -> list[int]:
    """For each word of a, the word of b it matches, or -1."""
    m = [-1] * len(a)
    for i, j, n in blocks([t.norm for t in a], [t.norm for t in b]):
        for k in range(n):
            m[i + k] = j + k
    return m


def like(a: str, b: str) -> float:
    return 1.0 if a == b else SequenceMatcher(None, a, b, autojunk=False).ratio()


def distance(a: list[str], b: list[str]) -> float:
    row = [float(j) for j in range(len(b) + 1)]
    for i, x in enumerate(a, 1):
        new = [float(i)]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + 1, new[j - 1] + 1, row[j - 1] + 1.5 * (1 - like(x, y))))
        row = new
    return row[-1]


def carry(starts: list[int], m: list[int], a: list[Tok], b: list[Tok]) -> list[int]:
    """Where the places [starts] of a fall in b."""
    before, last = [], -1           # the nearest match before each word of a
    for x in m:
        before.append(last)
        last = x if x >= 0 else last
    out = []
    for s in starts:
        if m[s] >= 0:
            j = m[s]
            # Words the verses don't have ("And it came to pass that") open this one if a sentence starts with them.
            for k in range(j, before[s], -1):
                if b[k].para or b[k - 1].text[-1] in ".;:!?":
                    j = k
            out.append(j)
            continue
        # The verse opens with words the other text hasn't: take the best place between the matches around it.
        e = s
        while e < len(m) and m[e] < 0:
            e += 1
        lo, hi = before[s] + 1, m[e] if e < len(m) else len(b)
        p = s
        while p > 0 and m[p - 1] < 0:
            p -= 1
        pre, post = [t.norm for t in a[p:s]], [t.norm for t in a[s:e]]
        if hi - lo > 40 or len(pre) + len(post) > 60:
            out.append(max(lo, hi - len(post)))
            continue
        def cost(j):
            opens = b[j].para or (j > 0 and b[j - 1].text[-1] in ".;:!?—,") if j < len(b) else False
            return distance(pre, [t.norm for t in b[lo:j]]) + distance(post, [t.norm for t in b[j:hi]]) - 0.8 * opens
        out.append(min(range(lo, hi + 1), key=cost))
    return out


def join_broken_words(ms: list[Tok], ref: list[Tok]) -> tuple[list[Tok], int]:
    """The scribes broke words at the end of a line, often without a hyphen: join them where the 1830 text has one word."""
    known = {t.norm for t in ref}
    m = mapping(ms, ref)
    left, last = [], -1
    for x in m:
        left.append(last)
        last = x if x >= 0 else last
    right, nxt = [0] * len(ms), len(ref)
    for i in range(len(ms) - 1, -1, -1):
        right[i] = nxt
        nxt = m[i] if m[i] >= 0 else nxt
    out: list[Tok] = []
    joined = 0
    for i, t in enumerate(ms):
        if t.line and out and i > 0:
            a, b = ms[i - 1], t
            both = a.norm + b.norm
            split_ok = m[i - 1] >= 0 and m[i] == m[i - 1] + 1
            if a.norm and b.norm and not split_ok and "]" not in a.text and "[" not in b.text:
                lo, hi = left[i - 1] + 1, right[i]
                here = [r.norm for r in ref[lo:hi]] if hi - lo <= 12 else []
                s = i - 1
                while s > 0 and m[s - 1] < 0:
                    s -= 1
                e = i + 1
                while e < len(ms) and m[e] < 0:
                    e += 1
                pre, post = [x.norm for x in ms[s:i - 1]], [x.norm for x in ms[i + 1:e]]
                if here and len(pre) + len(post) <= 12:
                    gain = distance([*pre, a.norm, b.norm, *post], here) - distance([*pre, both, *post], here)
                else:
                    gain = 1.0 if both in known and not (a.norm in known and b.norm in known) else 0.0
                if t.hyphen:
                    gain += 0.25
                # Never glue together two words that only happen to differ from the print ("Chapter 1" + "Now").
                if both not in known and (b.text[0].isupper() or max((like(both, r) for r in here), default=0) < 0.8):
                    gain = 0.0
                if gain > 0.2:
                    p = out[-1]
                    out[-1] = Tok(p.text.rstrip("-") + t.text, p.para, p.head, p.line, p.hyphen)
                    joined += 1
                    continue
        out.append(t)
    return out, joined


# --- the verses --------------------------------------------------------------------------------------

@dataclass
class Place:
    work: str
    book: str | None
    label: str
    ref: str
    start: int   # first word in the text that has the places


def headings_forward(starts: list[int], toks: list[Tok]) -> list[int]:
    """A heading that falls at the end of a verse belongs to the next one."""
    out = []
    for n, s in enumerate(starts):
        floor = starts[n - 1] + 1 if n else 0
        while s > floor and toks[s - 1].head:
            s -= 1
        out.append(s)
    return out


def manuscript_headings(starts: list[int], places: list[Place], print_: list[Tok], ms: list[Tok]) -> list[int]:
    """The scribes put "Chapter 1st" before the name of the book, the printer after it: keep both with what follows."""
    out = list(starts)
    for n, p in enumerate(places):
        if not n or not print_[p.start].head:
            continue
        for i in range(max(out[n - 1] + 1, out[n] - 15), out[n]):
            words = [t.norm for t in ms[i:i + 5]]
            if ms[i].line and (words[0].startswith("chap") or ("book" in words[:3] and "of" in words[1:4] and words[0] in ("the", "book"))):
                out[n] = i
                break
    return out


def text_of(toks: list[Tok]) -> str:
    out = ""
    for i, t in enumerate(toks):
        if i:
            out += "\n" if t.para else "" if out.endswith("—") else " "
        out += t.text
    return out


def current_places(bom: dict) -> tuple[list[Tok], list[Place]]:
    toks: list[Tok] = []
    places: list[Place] = []
    for b in bom["books"]:
        for c in b["chapters"]:
            ch = str(c["chapter"])
            for v in c["verses"]:
                places.append(Place(f"bom.{slug(b['book'])}", ch, f"Chapter {ch}", str(v["verse"]), len(toks)))
                toks += [Tok(x) for x in v["text"].replace("—", "— ").split()]
    return toks, places


def front_places(toks: list[Tok]) -> tuple[list[Place], int, int]:
    """The paragraphs of the title page, copyright entry, preface and testimonies, and where the book itself starts and ends."""
    def find(phrase: str, start: int = 0) -> int:
        w = [norm(x) for x in phrase.split()]
        for i in range(start, len(toks) - len(w) + 1):
            if toks[i].para and [t.norm for t in toks[i:i + len(w)]] == w:
                return i
        raise ValueError(f"1830 edition: {phrase!r} not found")
    marks = [find("THE BOOK OF MORMON:") if toks[1].norm == "book" and not toks[1].para else 0,
             find("Northern District of New-York"), find("PREFACE."), find("THE FIRST BOOK OF NEPHI."),
             find(FRONT_HEADS[0]), find(FRONT_HEADS[1]), len(toks)]
    places = []
    sections = [(0, "title"), (1, "copyright"), (2, "preface"), (4, "three"), (5, "eight")]
    for k, ref in sections:
        n, body = 0, False
        for i in range(marks[k], marks[k + 1]):
            # A new number at each paragraph of running text; headings, imprint and names stay with their neighbours.
            if i == marks[k] or (toks[i].para and not toks[i].head and body):
                n += 1
                places.append(Place(PREFACE if ref in ("copyright", "preface") else FRONT, ref, "", str(n), i))
            body = body or not toks[i].head
    return places, marks[3], marks[4]


def load(w: Writer, corpora: Path):
    bom = json.loads((corpora / "lds" / "book-of-mormon.json").read_text(encoding="utf-8"))
    print_ = read_1830((corpora / "bom1830" / "book-of-mormon-1830.md").read_text(encoding="utf-8"))
    ms = read_manuscript(corpora / "bomms" / "book-of-mormon-printers-manuscript-pages")

    front, begin, end = front_places(print_)
    now, verses = current_places(bom)
    body = print_[begin:end]
    m = mapping(now, body)
    starts = headings_forward(carry([p.start for p in verses], m, now, body), body)
    starts[0] = 0
    places = [Place(p.work, p.book, p.label, p.ref, begin + s) for p, s in zip(verses, starts)]
    places = [p for p in front if p.start < begin] + places + [p for p in front if p.start >= end]

    ms, joined = join_broken_words(ms, print_)
    m2 = mapping(print_, ms)
    ms_starts = carry([p.start for p in places], m2, print_, ms)
    ms_starts[0] = 0
    ms_starts = manuscript_headings(ms_starts, places, print_, ms)

    labels = {"title": "Title page", "copyright": "Copyright entry", "preface": "Preface",
              "three": "Testimony of Three Witnesses", "eight": "Testimony of Eight Witnesses"}
    notes = {"words_1830": len(print_), "words_manuscript": len(ms), "joined_line_breaks": joined,
             "matched_1830": round(sum(x >= 0 for x in m) / len(m), 4),
             "matched_manuscript": round(sum(x >= 0 for x in m2) / len(m2), 4)}
    for key, label, repo, toks, at in (
        ("en-1830", "English · First edition (1830)", REPO_1830, print_, [p.start for p in places]),
        ("en-ms1829", "English · Printer's manuscript (1829–30)", REPO_MS, ms, ms_starts),
    ):
        empty = []
        for n, p in enumerate(places):
            stop = at[n + 1] if n + 1 < len(at) else len(toks)
            text = text_of(toks[at[n]:stop])
            if not text:
                empty.append(f"{p.work} {p.book}:{p.ref}")
                continue
            work = w.works[p.work]
            vid = w.version(work, key, label, "en", ORIGINAL, license=LICENSE, source=REPO + repo)
            w.passage(work, vid, p.book, labels.get(p.book, p.label), p.ref, text, "lds_early")
        notes[f"empty_{key}"] = empty
    db.NOTES["lds_early"] = notes
    if min(notes["matched_1830"], notes["matched_manuscript"]) < 0.85:
        raise ValueError(f"The early Book of Mormon texts don't line up: {notes}")
