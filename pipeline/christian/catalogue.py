"""The books of the "Christian writers" pack: where each comes from, and how it is read.

A Text is one printed or typed text. `entries()` gives each work its text, or two: the original and an English
translation, lined up chapter by chapter where both have the same chapters and by length where they do not.

Only texts in the public domain are here: published before 1932, by an author who died before 1957. The one exception is
T. Austin-Sparks, whose publishers claim no copyright and ask that his texts be passed on unchanged and free of charge.
Left out on purpose: reprints whose wording was modernized (several of A. B. Simpson's on archive.org), and pieces of
M. E. Barber's first printed after 1930.
"""
import dataclasses
import functools
import html
import importlib
import itertools
import json
import re
import unicodedata
import statistics
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

import latinlibrary
import scan
import texts
import thml
import web
from model import Book, Passage, Work, attach, number_refs, split_long

HERE = Path(__file__).resolve().parent
ARCHIVE = "https://archive.org/download/"
VERSIONS = "Christian Classics Ethereal Library, Project Gutenberg and archive.org, December 2026"

SHARE = ("In keeping with T. Austin-Sparks' wishes that what was freely received should be freely given and not sold for profit, and that his "
         "messages be reproduced word for word, we ask if you choose to share these messages with others, to please respect his wishes and offer "
         "them freely - free of any changes, free of any charge (except necessary distribution costs) and with this statement included.")


@dataclass
class Text:
    item: str                # archive.org item, or the address of the file
    file: str = ""           # file in the item
    language: str = "en"
    edition: str = ""        # what the reader is shown as its source
    heads: str = None        # what opens a chapter, when texts.FAMILIES does not find it
    start: str = None
    end: str = None
    chapters: str = ""       # for a scan: its list in data/chapters
    verse: bool = False      # poems: lines and stanzas are kept
    reread: bool = False     # read anew by pipeline/scans/ocr.py: data/ocr/<item>.tsv.xz
    critical: object = False # for a scan: a critical edition, with readings at the foot and places of the Bible in the margin; "below": and with notes in Latin over the German; "above": and with a second printing under the first
    numbered: bool = False   # a scan with line numbers in the margin
    bands: bool = False      # a scan with two columns a page and headings across both
    witness: str = ""        # for a scan: what opens the text wanted, on pages that have another witness of it above; what stands over it is left out
    aside: bool | str = False # a scan with notes in the margin and an editor's "[1 ...]" at the foot, both left out; "*" when those notes have other marks
    columns: bool = False    # a scan with two columns a page: leaf n is counted as 2n-1 and 2n
    feet: str = ""           # for a scan: what may stand below the last line of a page (signatures, numbers)
    tops: str = ""           # for a scan: the line over the page, which goes with the specks above it
    early: bool = False      # for a scan in German: printed in the spelling of 1520, which is kept
    foot: bool | str = False # for a scan: footnotes "1) ..." below the page, called by "word1)" in it; "*" where some are "*) ..."; "small" where they open "1 ..." and only their print tells them
    body: str = ""           # for a scan: how the author's own words begin in every chapter; an editor's summary before them is left out
    skip: str = r"$^"        # for CCEL and web pages: divisions left out, by title
    umlauts: bool = False    # German typed with ae, oe, ue
    omit: str = ""              # for web pages: chapters left out, by their whole label
    until: str = ""          # for web pages: the paragraph the advertisements after the book begin with
    depth: int = 6           # for Project Gutenberg's web pages: how deep the headings go that open a chapter
    cuts: tuple = ()         # for a web page whose headings do not help: ((what a chapter opens with, label), ...) in order, None for what is left out
    outer: int = 0           # for CCEL: how many outer titles all divisions share
    part: str = ""           # for CCEL: only the outermost division so entitled; for a scan: the work whose name opens the labels ("Work · Chapter")
    words: str = ""          # for a scan: a list of words of the time in data, which stay as they are
    split: str = ""          # for CCEL: a paragraph that opens a chapter of its own; the paragraph after it is the chapter's title
    drop: str = r"$^"        # for CCEL and web pages: paragraphs left out
    unlabel: str = r"$^"     # what is taken out of the chapter labels
    labels: dict = field(default_factory=dict)     # chapter labels put right by hand: {number in order: label}
    bible: str = ""          # for a commentary of CCEL: the book of the Bible whose chapters are taken, each with all its parts
    also: tuple = ()         # the other volumes of CCEL that belong to it
    lead: tuple = ()         # with bible: what the labels of the pieces before the first chapter have; None for one that is not there
    calm: bool = False       # for a scan in Latin: accents and full stops that the reading made of specks are taken out; in German the signs of its glosses
    exact: bool = False      # for a scan: its list skips the headings, so no line of a chapter is taken for one
    clean: tuple = ()        # for a scan: patterns taken out of the paragraphs, which go when nothing is left
    whole: bool = False      # all chapters under one outer title are one: "Title · First", "Title · Second"
    less: dict = field(default_factory=dict)       # after `pick`: {chapter: the slice of its paragraphs left out}
    creed: str = ""          # for Schaff's Creeds: the one wanted, as creeds.py calls it; "volume" for all in English; the language tells its side
    pick: object = ()        # the chapters taken and their order, by number, 0 for none that fits, (3, 4) for two in one; empty for all

    @property
    def url(self):
        return self.item if self.item.startswith("https:") else f"{ARCHIVE}{self.item}/{self.file}"

    @property
    def local(self):
        """Where fetch.py puts it."""
        return re.sub(r"[^\w.-]+", "_", self.url.split("://")[1].replace("archive.org/download/", ""))

    def reading(self, src):
        """The new reading of a scan: kept in data/ocr, or fetched from the release where .github/workflows/reread-scans.yml puts it."""
        kept = HERE / "data" / "ocr" / f"{self.item}.tsv.xz"
        return kept if kept.exists() else src / kept.name


@dataclass
class Entry:
    author: str
    key: str
    title: str
    text: Text
    english: Text = None
    info: str = ""
    license: str = "Public domain"
    sections: bool | str = False # the original and the English have the same numbered sections; "within" where a chapter does not begin with the first
    closing: str = ""        # a statement that goes with the text


@dataclass
class Chapter:
    label: str
    paragraphs: list
    notes: list = field(default_factory=list)      # (number of the paragraph, mark, words)


def listed(name):
    rows = (HERE / "data" / "chapters" / f"{name}.tsv").read_text("utf-8").splitlines()
    return [(int(r[0]), *(r[1:] + [""] * 3)[:3]) for r in (row.split("\t") for row in rows if row)]


def mended(paragraphs):
    """Joins the paragraphs that an e-book broke in the middle of a sentence."""
    out = []
    for p in paragraphs:
        if out and "\n" not in p + out[-1] and re.search(r"[\w,’'-]$", out[-1]) and re.match(r"['‘\"“(]?[a-z]", p) and not re.match(r"[ivxl]+\.", p):
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def joined(chapters):
    """Several chapters as one, where the other language has only one."""
    if len(chapters) == 1:
        return chapters[0]
    out = Chapter(chapters[0].label, [])
    for c in chapters:
        out.notes += [(at + len(out.paragraphs), mark, words) for at, mark, words in c.notes]
        out.paragraphs += c.paragraphs
    return out


def garbled(p):
    """Whether a paragraph of a scan is a drawing or a torn table that was read as letters."""
    words = p.split()
    good = r"[\W_]*(?:[^\W\d_]{2,}(?:['’\-.—][^\W\d_]*)*|[AaIO&]|\d+(?:[:.,–-]\d+)*|[ivxlcIVXLC]+|[A-Za-z]\.)[\W_]*"
    return len(words) > 2 and sum(1 for w in words if not re.fullmatch(good, w)) > .42 * len(words)


def typed(path, rows):
    """A plain text with a paragraph on every line; data/chapters has the lines where the chapters begin."""
    lines = [html.unescape(x).strip() for x in path.read_text("utf-8").splitlines()]
    feet = dict(m.groups() for x in lines[rows[-1][0]:] if (m := re.fullmatch(r"(\d+)\s{1,3}(\D.*)", x)))
    out = []
    for (line, label, words), after in zip(rows, rows[1:]):
        if not lines[line - 1].startswith(words):
            raise SystemExit(f"{path.name}, line {line}: expected {words!r}")
        if label == "-":
            continue
        c = Chapter(label, [])
        for x in lines[line:after[0] - 1]:
            if re.search(r"[^\W\d_]", x) and scan.letters(x) not in scan.letters(label):
                c.notes += [(len(c.paragraphs) + 1, m[1], feet[m[1]]) for m in re.finditer(r"\[(\d+)\]", x) if m[1] in feet]
                c.paragraphs.append(re.sub(r"\s*\[\d+\]", "", x))
        out.append(c)
    return out


def without_title(paragraph, label):
    """A chapter's first paragraph less the title that the scan ran into it."""
    title = scan.letters(re.sub(r"\(.*?\)$", "", label.split(" · ")[-1]))
    if len(title) < 8:
        return paragraph
    for m in re.finditer(r"\S+", paragraph[:len(label) + 40]):
        head = scan.letters(paragraph[:m.end()])
        if abs(len(head) - len(title)) <= 2 and re.search(r"[.!?]\W*$", m[0]) and SequenceMatcher(None, head, title, autojunk=False).ratio() > 0.88:
            return re.sub(r"^A\. ?D\. ?[\d–-]+\W*$", "", paragraph[m.end():].lstrip(" -—"))
    return paragraph


READ = {}


def read_once(item, src, text):
    """The chapters of a scan that holds several works; only the last such scan is kept in mind."""
    if (item, text.chapters) not in READ:
        READ.clear()
        READ[item, text.chapters] = read(text, src)
    return READ[item, text.chapters]


def read(text, src):
    """The chapters of a text."""
    path = src / text.local
    if text.item.startswith("kept:"):                    # "kept:FILE:KEY": in data/FILE.txt.xz
        import greek
        _, name, key = text.item.split(":")
        found = [Chapter(label or "Introduction", ps) for label, ps in greek.read(name)[key][1]]
        found = [c for c in found if c.label != "Introduction" or len(found) == 1 or sum(map(len, c.paragraphs)) > 200]
        if len(found) == 1:
            found[0].label = ""
    elif text.chapters and text.part:
        whole = read_once(text.item, src, dataclasses.replace(text, part="", pick=(), labels={}))
        found = [Chapter(c.label.partition(" · ")[2] or c.label, [*c.paragraphs], [*c.notes]) for c in whole if c.label.split(" · ")[0] == text.part]
    elif text.chapters and path.suffix == ".txt":
        found = typed(path, [r[:3] for r in listed(text.chapters)])
    elif text.chapters:
        from repair import Mender, initial, ligatures, ligatures_1520
        book = scan.reread(text.reading(src)) if text.reread else scan.pages(path)
        if text.aside and text.reread:
            scan.without_margins(book)
        elif text.aside:
            scan.without_asides(book, text.aside != "*")
        for p in book if text.witness else ():
            if (here := next((i for i, x in enumerate(p.lines) if re.match(text.witness, x.text)), None)) is not None:
                p.lines = p.lines[here:]
                p.lines[0].text = re.sub(text.witness, "", p.lines[0].text)
        if text.critical:
            scan.take_off_apparatus(book, two=text.critical == "above")
        if text.numbered or text.critical:
            scan.take_off_numbers(book)
        if text.critical:
            scan.take_off_running_heads(book)
        for p in book if text.tops else ():
            over = next((i for i, x in enumerate(p.lines[:7]) if re.search(text.tops, x.text)), None)
            if over is not None:
                p.lines = p.lines[over + 1:]
        for p in book if text.feet else ():
            while p.lines and re.fullmatch(text.feet, p.lines[-1].text.strip()):
                p.lines.pop()
        if text.columns:
            book = [half for p in book for half in scan.halves(p)]
        if text.critical:
            import weimar
        if text.critical == "below":
            weimar.without_latin(book)
        if text.critical and text.language == "de":
            for line in (x for p in book for x in p.lines):
                line.text = weimar.plain(line.text)
        elif text.language == "de":
            for line in (x for p in book for x in p.lines):
                line.text = ligatures_1520(line.text) if text.early else ligatures(line.text)
        elif text.language == "nl":                      # rules and dirt read as signs; one letter read as two or three
            for p in book:
                p.lines = [x for x in p.lines if not re.search(r"__|—_|_—|\.{5}|…\.|\W{6}", x.text) or len(re.findall(r"[a-z]{3,}", x.text)) > 3]
            for line in (x for p in book for x in p.lines):
                line.text = re.sub("i?ĳj?", "ij", line.text)
        rows = [r for r in listed(text.chapters) if r[1] not in ("=", "~")]
        fixes = [(old, new) for _, mark, old, new in listed(text.chapters) if mark == "="]     # misread anywhere in the book
        for line in (x for p in book for x in p.lines if fixes):
            for old, new in fixes:
                line.text = line.text.replace(old, new)
        if text.bands:
            columns = scan.bands(book)
            feet = lift_feet([c for _, c in columns], r"\W?{}(?=[\s.,;:]|$)", r"\W?[\dlîiS)][)»] ?\S", 0.7)
            book = scan.rejoined(columns, len(book))
        else:
            if text.foot == "*":
                erlangen(book)
            if text.foot == "close":
                close_feet(book)
            if text.foot in ("-", "close"):
                without_notes(book)
            feet = lift_feet(book, first=r"\W{0,3}[\dl]\)\W{0,2}(?=[A-Z1-3])|In ed\. ", stars=True) if text.foot == "*" else lift_small_feet(book) if text.foot == "small" else lift_feet(book) if text.foot and text.foot != "-" else {}
        if text.verse:                                   # where the original of a poem stands
            for p in book:
                p.lines = [x for x in p.lines if not re.match(r"\((?:Vo|VoL)\S* ", x.text)]
        found = scan.chapters(book, [r[:3] for r in rows], text.verse, text.exact)
        if text.body:
            found = [(label, from_body(ps, text.body)) for label, ps in found]
        if text.bands:
            found = [(label, section_numbers(ps) if "·" in label else ps) for label, ps in found]
        if text.critical:                                # the editors' word on where a sermon comes from
            found = [(label, [weimar.tidy(p) for p in ps if len(p) > 900 or not re.search(r"\bUn[sf]re Aus\S{0,3}\. Bd|nachstehend verzeichneten Abw", p)]) for label, ps in found]
        if text.foot == "small" and text.language == "en":       # the first of numbered paragraphs, set or read as "i."
            found = [(label, [re.sub(r"^\W{0,2}[iIl]\. (?=[A-Z])", "1. ", p) for p in ps]) for label, ps in found]
        for pattern in text.clean:
            found = [(label, [q for p in ps if (q := re.sub(pattern, "", p).strip())]) for label, ps in found]
        mender = weimar.Reader() if text.critical and text.language == "de" else None if text.language == "lat" or text.early else Mender(text.language, " ".join(p for _, ps in found for p in ps), words=text.words)
        right = {(label, n): new for n, (_, label, _, new) in enumerate((r for r in rows if r[1] != "-")) if new}
        for n, (label, ps) in enumerate(found):          # the chapter's first word, by hand or by rule
            if text.language == "en" and ps and ps[0]:
                ps[0] = without_title(ps[0], label)
            ps[:3] = [initial(p) if text.language == "en" and (label, n) not in right else p for p in ps[:3]]
            for old, new in (r.replace("\\n", "\n").split("=>") for r in right.get((label, n), "").split(";;") if r):
                ps[:3] = [p.replace(old, new, 1) for p in ps[:3]]
        found = [Chapter(label, [mender.text(p) if mender else p for p in ps if p.strip() and not garbled(p) and not re.fullmatch(r"\W*(?:CHAPTER|Chapter) [\w.]{1,8}\W*", p)]) for label, ps in found]
        if feet:
            found = [with_lifted(c, feet) for c in found]
        for _, mark, old, new in listed(text.chapters):  # put right by hand in the finished text, where it stands once: "\\n" ends a line, "\\n\\n" a paragraph
            if mark == "~":
                old, new = old.replace("\\n", "\n"), new.replace("\\n", "\n")
                wholes = ["\n\n".join(c.paragraphs) for c in found]
                if sum(w.count(old) for w in wholes) != 1:
                    raise SystemExit(f"{text.chapters}: {old!r} stands {sum(w.count(old) for w in wholes)} times")
                at = next(i for i, w in enumerate(wholes) if old in w)
                found[at].paragraphs = [p for p in wholes[at].replace(old, new).split("\n\n") if p.strip()]
        if text.foot == "*":                             # calls whose notes were not read
            for c in found:
                c.paragraphs = [re.sub(r"(?<=[a-zà-ÿ.,;:?!])[1-9]\)(?=[\s.,;:?]|$)|(?<=[A-Za-z][.,] \d)[1-9]\)|(?<=[A-Za-z][.,] \d\d)[1-9]\)|(?<=[A-Za-z][.,] \d\d\d)[1-9]\)", "", p) for p in c.paragraphs]
    elif path.name.endswith("_calvin_sermons.xml"):
        import job
        found = [Chapter(*c) for c in job.sermons(path, text.part)]
    elif path.name.endswith("pg274.txt"):
        import theses
        found = [Chapter(*c) for c in theses.theses(path)]
    elif path.name.endswith("_en_tyndale.xml"):          # a Bible of github.com/gratis-bible/bible
        verses = {}
        for chapter, verse in re.findall(rf"<verse osisID='{text.part}\.(\d+)\.\d+'[^>]*>(.*?)</verse>", path.read_text("utf-8"), re.S):
            if verse := html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", verse))).strip():
                verses.setdefault(chapter, []).append(verse)
        found = [Chapter(f"Chapter {n}", ps) for n, ps in verses.items()]
    elif text.creed and text.creed != "volume":
        import creeds
        found = [Chapter(label, english if text.language == "en" else ours, [] if text.language == "en" else notes)
                 for label, ours, english, notes in creeds.creed(path, text.creed)]
    elif path.suffix == ".xml":
        found = ccel(path, text)
    elif path.suffix == ".json":                         # a Bible of github.com/scrollmapper/bible_databases: a verse is a paragraph
        chosen = next(b for b in json.loads(path.read_text("utf-8"))["books"] if b["name"] == text.part)
        word = "Kapitel" if text.language == "de" else "Chapter"
        found = [Chapter(f"{word} {c['chapter']}", [v["text"].strip() for v in c["verses"] if v["text"].strip()]) for c in chosen["chapters"]]
    elif text.item.startswith(latinlibrary.URL):
        found = [Chapter(*c, []) for c in latinlibrary.chapters(path, text.heads, text.start)]
    elif text.cuts:
        found = cut(web.chapters(path, heads=r"$^"), text.cuts)
        for c in found:
            c.paragraphs = [re.sub(r"^\d+\] ", "", p) for p in c.paragraphs]
    elif path.suffix == ".html":
        found = [with_feet(Chapter(*c), text.drop) for c in web.chapters(path, text.depth, text.heads, text.skip, text.start)]
        if text.end:
            found = found[:next(i for i, c in enumerate(found) if re.match(text.end, c.label))]
    else:
        blocks = texts.epub(path) if path.suffix == ".epub" else texts.gutenberg(path)
        found = [Chapter(label, mended(ps)) for label, ps in (c[:2] for c in texts.sections(blocks, text.heads, text.start, text.end))]
    for i, c in enumerate(found, 1):
        c.label = text.labels.get(i, re.sub(text.unlabel, "", c.label))
    if text.umlauts:
        from repair import umlauts
        found = [Chapter(umlauts(c.label), [umlauts(p) for p in c.paragraphs], c.notes) for c in found]
    if text.bible or text.also:
        for volume in text.also:
            found += read(dataclasses.replace(text, item=re.sub(r"[^/]+(?=\.xml$)", volume, text.item), also=(), bible="", lead=(), pick=()), src)
        if text.bible:
            found = by_book(found, text.bible, text.lead)
    if text.calm:
        for c in found:
            c.paragraphs = [(calmed_german if text.language == "de" else calmed)(p) for p in c.paragraphs]
    if text.whole:
        found = [joined(list(cs)) for _, cs in itertools.groupby(found, key=lambda c: c.label.split(" · ")[0])]
    if text.pick:
        found = [joined([found[n - 1] for n in (i if isinstance(i, tuple) else (i,))]) if i else Chapter("", []) for i in text.pick]
    for n, out in text.less.items():
        del found[n - 1].paragraphs[out]
    found = [c for c in found if not text.omit or not re.match(text.omit, c.label or "")]
    for until, after in ((text.until, 0), (r"(?i)transcriber.s notes?\b", 0.8)):      # the notes of Project Gutenberg's proofreaders are left out too
        at = [(k, i) for k, c in enumerate(found) for i, p in enumerate(c.paragraphs) if until and k >= after * (len(found) - 1) and re.match(until, p)]
        if at:
            k, i = at[0]
            found[k].paragraphs = found[k].paragraphs[:i]
            found = found[:k + bool(i)]
        elif until == text.until and until:
            raise SystemExit(f"{text.local} does not end with {until!r}")
    if not found:
        raise SystemExit(f"nothing read from {text.local}")
    return found


def by_book(chapters, name, lead):
    """The parts of a commentary, labelled "Chapter 3 · Acts 3:1-8", as the chapters of the book, after those that `lead` asks for."""
    at, now = {}, 0
    for c in chapters:
        m = re.search(rf"\b{name} (\d+)(?:: ?\d+|$)", c.label) or name in c.label and re.search(r"Chapter (\d+)", c.label) or name in ("Philemon", "Jude") and re.search(rf"{name} \d()", c.label)
        if m and "Translation" not in c.label:
            now = int(m[1] or 1)
            at.setdefault(now, []).append(c)
        elif now and re.search(r"\bLecture\b", c.label) and (more := re.search(r"Chapter (\d+)", c.label)) and int(more[1]) in (now, now + 1):     # the prayer that ends a lecture, and the opening of the next
            at.setdefault(int(more[1]), []).append(c)
        else:
            now = 0
    first = [next((c for c in chapters if part and re.search(part, c.label)), Chapter("", [])) for part in lead]
    return first + [Chapter(f"Chapter {n}", (j := joined(cs)).paragraphs, j.notes) for n, cs in sorted(at.items())]


SHORT = r"cap|vers|epist|lib|etc|comm|hom|vid|psal|esai|ier|matth|marc|luc|ioan|act|rom|cor|gal|ephes|philip|col|thess|tim|tit|hebr|iac|petr|apoc|gen|exod|levit|num|deut|ios|iud|sam|reg|iob|prov|eccl|ezech|dan|hos|ioel|amos|mich|hab|zach|mal|augustin|hieron"


def calmed(p):
    """Specks of an old page read as accents, quotation marks and full stops."""
    p = "".join(c for c in unicodedata.normalize("NFD", p) if unicodedata.category(c) != "Mn")
    p = re.sub(r"[„“”‚‘’`´'<>~^|_\\{}\[\]=*%]+", "", p)
    p = re.sub(r"\b(\w{2,})\s?[.:]\.?,? (?=[a-z]{2})", lambda m: m[0] if re.fullmatch(SHORT, m[1].lower()) or m[1].isdigit() else m[1] + (": " if ":" in m[0] else " "), p)
    p = re.sub(r"([.,;:?!])(?:\s?[.,;:])+", r"\1", p)
    p = re.sub(r"(?<=[a-z])([,;:.])(?=[A-Za-z]{2})", r"\1 ", p)
    return re.sub(r"\s+([.,;:?!])", r"\1", re.sub(r"\s+", " ", p)).strip()


def calmed_german(p):
    """The raised numbers of an edition's glosses, which are read as all kinds of signs."""
    p = re.sub(r"[|_\\{}\[\]^~=*%#<>+¡$„“”\"®©°»«]+|(?<=\w)!(?=\s?[a-zäöü])", " ", p)
    p = re.sub(r"\s+([.,;:?!])", r"\1", re.sub(r"(?<=\w)\s?['‘’`]+(?=[\s,.;:]|$)|(?<=\w)\s-(?=\s)", "", p))
    p = re.sub(r"([.,;:?!])(?:\s?[.,;:-])+(?=\s|$)", r"\1", p)
    return re.sub(r"\s+", " ", re.sub(r"(?<=[a-zäöüß])([,;:.])(?=[A-Za-zäöü]{2})", r"\1 ", p)).strip()


def cut(chapters, cuts):
    """A journal cut into chapters where a paragraph opens with the next of `cuts`."""
    found, wanted = [Chapter(None, [])], list(cuts)
    for _, paragraphs, notes in chapters:
        for n, p in enumerate(paragraphs, 1):
            if wanted and re.match(wanted[0][0], p):
                found.append(Chapter(wanted.pop(0)[1], []))
            found[-1].paragraphs.append(p)
            found[-1].notes += [(len(found[-1].paragraphs), *rest) for at, *rest in notes if at == n]
    if wanted:
        raise SystemExit(f"no paragraph opens with {wanted[0][0]!r}")
    return [c for c in found if c.label]


MARGIN = re.compile(r"^\[(?:Intro,)?[A-Z][a-z]+(?:-\d+)+\w?\]\s*")       # "[Way-1-12] ", the numbers William Law's editor gave the paragraphs


def from_body(paragraphs, pattern):
    """The paragraphs of a chapter from the one that opens as `pattern` says, or from the place inside one of the first."""
    for i, p in enumerate(paragraphs[:8]):
        if re.match(pattern, p):
            return paragraphs[i:]
    for i, p in enumerate(paragraphs[:3]):
        inside = re.search(rf"(?<=[.\s]\s){pattern}(?=[A-Z][a-z]+ [a-z])", p)
        if inside:
            return [p[inside.start():], *paragraphs[i + 1:]]
    return paragraphs


MISREAD = {"0": "0OoQ", "1": "14lIiJîh", "2": "2âîz", "3": "38S", "4": "41&k", "5": "5S", "6": "6CG", "7": "7", "8": "8S", "9": "9g"}


def as_number(n):
    """A pattern for the number as the scan may have read it: "1 4", "44" and "l4" for 14."""
    return r"\W{0,2}" + r"\s?".join(f"[{MISREAD[d]}]" for d in str(n)) + r"\W{0,2}\s"


def section_numbers(paragraphs):
    """Sections that open with "2 Quant à ce que" get "2. ", and one that the scan ran into the section before is cut off."""
    out, now = [], 0
    for i, p in enumerate(paragraphs):
        if not i:
            p, now = "1. " + re.sub(r"^\W*(?:[1lIih4îK\\]{1,2}\W?\s+)?\W*(?=\w)", "", p), 1
        else:
            n, m = next(((n, m) for n in range(now + 1, now + 7) if (m := re.match(as_number(n) + r"\W{0,2}(?=[A-ZÀ-ÝŒ])", p))), (0, None))
            if not m and (m := re.match(r"\W{0,2}(?=[^ ]*[\d\\M])[\dlIiMUb\\-]{1,4}\W{0,2} (?=(?:1[1Il] )?[A-ZÀ-ÝŒ][a-zà-ÿ'])", p)):
                n = now + 1                 # a number, but not to be made out
            if m:
                for missed in range(now + 1, n):
                    for k in range(len(out) - 1, -1, -1):
                        if inside := re.search(r"(?<=[.?!:»*] )" + as_number(missed) + r"(?=[A-ZÀ-ÝŒ][a-zà-ÿ' ])", out[k]):
                            out[k:k + 1] = [out[k][:inside.start()].strip(), f"{missed}. {out[k][inside.end():]}"]
                            break
                        if re.match(r"\d+\. ", out[k]):
                            break
                p, now = f"{n}. {p[m.end():]}", n
        out.append(p)
    return out


def erlangen(book):
    """The Erlangen edition of Luther's Latin works: its running heads off, "*)" made "7)" for lift_feet, and what the scan often misread."""
    one = {"!": "1", "?": "2", "^": "1"}
    for p in book:
        heads = [n for n, x in enumerate(p.lines[:4]) if p.leaf != 124 and len(x.text) < 75 and re.search(
            r"(?i)erasmum r\S*\W*[\dIVXlSO]*\W*$|d\. ?m\. ?l\.|\bserv\S* arb\S* d|mart\S* luth\S* pr|de capt\S* bab|pra?e+[lh][ui]?d\S*\W*[\dIVXl]*\W*$", x.text)]
        if heads:
            del p.lines[:heads[-1] + 1]
        while p.lines and re.fullmatch(r"\W*\w{0,3}\W*", p.lines[0].text):
            p.lines.pop(0)
        for line in p.lines:
            s = re.sub(r" +(?=[,;:.](?:\s|$))", "", line.text)
            s = re.sub(r"&(?=[A-Z])", "", s).replace("&", "a")          # this edition never writes "&"
            s = re.sub(r"^([!?^])\)", lambda m: one[m[1]] + ")", s)
            s = re.sub(r"(\w[,.;:]?) ?([!?^])\s?\)", lambda m: m[1] + one[m[2]] + ")" if "(" not in s[:m.start()].rpartition(")")[2] else m[0], s)
            s = re.sub(r"( ?)(\*{1,3})\s?\)", lambda m: (m[1] if not m.start() else "") + f"{6 + len(m[2])})", s)
            s = re.sub(r"\s*[\^|•»«]\s*", " ", s).strip()
            line.text = re.sub(r"(?<=\w)[- .]*-[ -]*$", "-" if re.search(r"\w-|\.-$|- -$", s[-4:]) else "", re.sub(r"^\W*[-—]\W*(?=[a-z])", "", s))


def close_feet(book):
    """Takes the notes off the feet of the pages where only their closer lines tell them, with those carried over from the page before."""
    steps = lambda p: [(b.top - a.top) / p.height for a, b in zip(p.lines, p.lines[1:])]
    usual = statistics.median(x for p in book if len(p.lines) > 8 for x in steps(p)[:4])
    for p in book:
        s, at = steps(p), len(p.lines)
        while at > 2 and (s[at - 2] < 0.9 * usual or at < len(p.lines) and s[at - 2] < 1.25 * usual and statistics.median(s[max(0, at - 4):at - 1]) < 0.9 * usual):
            at -= 1
        if len(p.lines) - at > 1:
            p.lines = p.lines[:at - 1] if s[at - 2] < 0.9 * usual else p.lines[:at]


def without_notes(book):
    """Luther's works in German (Erlangen 1826-1857): the readings of other editions, "a) Orig. ...", off the foot of the pages, and their calls."""
    note = re.compile(r"[\W_]{0,3}(?:[\da-zſß]{1,2}|[*†]{1,3}|\w?\W{1,2})\s?\)\W{0,2}\s?\S")
    signature = re.compile(r"(?i).{0,14}(?:luth\w*|uthers|buthers)\W.{0,24}(?:bd|b0|schr|sch|\d)\W.{0,12}")
    for p in book:
        while p.lines and (signature.fullmatch(p.lines[-1].text) or re.fullmatch(r"[\W_]*\w{0,3}[\W_]*\w{0,2}[\W_]*", p.lines[-1].text)):
            p.lines.pop()
        size = statistics.median(x.bottom - x.top for x in p.lines) if p.lines else 0
        at = next((i for i in range(len(p.lines) // 3, len(p.lines)) if note.match(p.lines[i].text)
                   and statistics.median(x.bottom - x.top for x in p.lines[i:]) <= size and all(note.match(x.text) or not x.starts for x in p.lines[i:i + 2])), None)
        if at:
            p.lines = p.lines[:at]
        for x in p.lines:
            x.text = re.sub(r"(?<=[\w,.;:?!])(\s?)\W{0,2}(?:\d{1,3}|[a-z])\W?\s?\)(?![\w])", lambda m: m[0] if "(" in x.text[:m.start()].rpartition(")")[2] else "", x.text)


def lift_feet(book, call=r" ?{}\)(?![\w)])", first=r"\W?[1l]\) ", above=0.4, stars=False):
    """Takes the footnotes "1) ..." off the feet of the pages and marks their places in the lines; returns them by mark."""
    kept = {}
    for p in book:
        start = next((i for i in range(int(len(p.lines) * above), len(p.lines)) if re.match(first, p.lines[i].text)), None)
        if start is None or not stars and any(re.match(r"\d+\. [A-Z]", x.text) for x in p.lines[start:]):
            continue
        words = " ".join(x.text.strip() for x in p.lines[start:])
        p.lines = p.lines[:start]
        words = re.sub(r"[¬-] (?=[a-z])", "", words)
        parts = re.split(r"(?:^|(?<=\s))\W?([1-9l])\) ?", "1) " + re.sub(r"^\W?\w?\W{1,2}\s?", "", words) if words[:1] != "2" else words)[1:]
        for number, note in zip(parts[::2], parts[1::2]):
            number = number.replace("l", "1")
            mark = f"\x02{len(kept)}\x03"
            for line in p.lines:
                text = re.sub(r"(?<=[a-zà-ÿA-Z.,;:?!])" + call.format(number), mark, line.text, count=1)
                if text != line.text:
                    line.text = text
                    break
            else:
                if not p.lines:
                    continue
                p.lines[-1].text += mark
            kept[len(kept)] = ("*" * (int(number) - 6) if stars and number > "6" else number, note.strip())
    return kept


# The notes in Gerardo's edition of John of the Cross, whose type is often no smaller: "(1) c. A. y B.", "(2) Añadido.", "(3) «Levemente.» (Mss. de Baeza"
OF_MANUSCRIPTS = (r"\W?\(\d\) ?\W?(?:\d?[.:]? ?[acC]{1,2}1?[-.:]{1,3} ?(?:y c\. ?)?[A-D]\b|[2s]?[.:]? ?4?[A-D]\. ?(?:y|[B-DP]\b)|[csa]{1,2}e?\. [«<]|Mss?\.|Añadid|Variad|\W{0,2}Lo que sigue hasta|"
                  r"«.{0,90}» ?\.? ?\((?:Mss?|Edic|A|B)\b|La primera Llama|Debe faltar|Quodlibeto)")


def lift_small_feet(book):
    """Footnotes in smaller print, "1 ...", each opening a line, called by "word (1)" or "word1" on the page; returns them by mark."""
    kept = {}
    usual = statistics.median([statistics.quantiles([x.bottom - x.top for x in p.lines], n=10)[5] for p in book if len(p.lines) > 5] or [0])
    for p in book:
        for x in p.lines:                                # specks of the margin
            x.text = re.sub(r"^(?:[—|\[\];:,!'‘_“»*“]{1,2} )+(?=[a-zà-ÿ])", "", x.text)
        sizes = [x.bottom - x.top for x in p.lines]
        if len(sizes) < 6:
            continue
        size = statistics.quantiles(sizes, n=10)[5]
        size = usual if size < 0.9 * usual else size     # a page that is mostly notes
        start = next((i for i in range(2, len(sizes)) if re.match(r"\W?\d{1,2}[*.]?\)? \W?\w|[*†‡] ?\w", p.lines[i].text)
                      and max(statistics.mean(sizes[i:]), statistics.median(sizes[i:])) < (0.95 if p.lines[i].text.startswith("(1) ") else 0.88) * size
                      or i > 0.4 * len(sizes) and re.match(OF_MANUSCRIPTS, p.lines[i].text)), None)
        start = len(sizes) if start is None else start
        small = lambda i: sizes[i] < 0.8 * size and len(p.lines[i].text) > 20
        while start > 2 and (small(start - 1) or start > 4 and sizes[start - 1] < 0.9 * size and small(start - 2) and small(start - 3)):   # the end of a note from the page before
            start -= 1
        notes, last = [], None
        for x in p.lines[start:]:
            m = re.match(r"\W?(\d{1,2}|[*†‡])[*.]?\)? ?(?=\W?\w)", x.text)
            if m and (last is None or m[1].isdigit() and last.isdigit() and int(m[1]) == int(last) + 1):
                last = m[1]
                notes.append([last, [x.text[m.end():]]])
            elif notes:
                notes[-1][1].append(x.text)
            elif kept:
                number, words = kept[len(kept) - 1]
                kept[len(kept) - 1] = number, re.sub(r"[¬-] (?=[a-zà-ÿ])", "", f"{words} {x.text.strip()}")
        p.lines = p.lines[:start]
        for number, words in notes:
            mark = f"\x02{len(kept)}\x03"
            call = rf" ?\({number}\)" if number.isdigit() else rf" ?{re.escape(number)}"
            digits = number if number.isdigit() else re.escape(number)
            for pattern in (call, rf"(?<=[a-zà-ÿ][.,;:?!'’])\*?{digits}(?![\d\w])|(?<=[a-zà-ÿ]){digits}(?![\d\w])"):
                line = next((x for x in p.lines if re.search(pattern, x.text)), None)
                if line:
                    line.text = re.sub(pattern, mark, line.text, count=1)
                    break
            else:
                p.lines[-1].text += mark
            kept[len(kept)] = (number, re.sub(r"[¬-] (?=[a-zà-ÿ])", "", " ".join(w.strip() for w in words)))
        for x in p.lines:                                # calls whose notes were not read
            x.text = re.sub(r"(?<=\w) ?\(\d\)(?=[\s.,;:]|$)", "", x.text)
    return kept


def with_lifted(chapter, kept):
    notes = []
    for n, p in enumerate(chapter.paragraphs, 1):
        notes += [(n, *kept[int(k)]) for k in re.findall(r"\x02(\d+)\x03", p)]
    return Chapter(chapter.label, [re.sub(r"\x02\d+\x03", "", re.sub(r"(?<=[a-zà-ÿ])-((?:\x02\d+\x03)+) (?=[a-zà-ÿ])", r"\1", p)) for p in chapter.paragraphs], notes)


def split_at(chapters, pattern):
    """Chapters cut where a paragraph like "SERMON II." stands."""
    out = []
    for c in chapters:
        at = [i for i, p in enumerate(c.paragraphs) if re.fullmatch(pattern, p)]
        if not at:
            out.append(c)
            continue
        first = re.fullmatch(r"(\D+)2", c.paragraphs[at[0]])
        if at[0] and first:         # the first one was read as a title: "Jan. 1"
            c = Chapter(c.label, [first[1] + "1", *c.paragraphs], [(n + 1, *more) for n, *more in c.notes])
            at = [0, *(i + 1 for i in at)]
        if at[0]:
            at.insert(0, 0)
        for a, z in zip(at, at[1:] + [len(c.paragraphs)]):
            label, first = c.label, a
            if re.fullmatch(pattern, c.paragraphs[a]):
                label, first = f"{texts.tidy(c.paragraphs[a])} · {texts.tidy(c.paragraphs[a + 1])}", a + 2
            out.append(Chapter(label, c.paragraphs[first:z], [(max(n - first, 1), *more) for n, *more in c.notes if a < n <= z]))
    return out


SMALL = str.maketrans("¹²³⁴⁵⁶⁷⁸⁹⁰", "1234567890")


def with_feet(chapter, drop):
    """Paragraphs like "¹ Page 32." put at the foot, as notes to the paragraph that has the mark; `drop` paragraphs left out."""
    kept, notes, at = [], [], {}
    for i, p in enumerate(chapter.paragraphs, 1):
        foot = re.match(r"([¹²³⁴⁵⁶⁷⁸⁹⁰]+)\s*(.+)", p, re.S)
        if foot and kept:
            home = next((n for n in range(len(kept), max(len(kept) - 6, 0), -1) if foot[1] in kept[n - 1]), len(kept))
            kept[home - 1] = kept[home - 1].replace(foot[1], "", 1)
            notes.append((home, foot[1].translate(SMALL), foot[2]))
        elif not re.fullmatch(drop, p):
            kept.append(p.replace("♦", ""))
        at[i] = len(kept)
    return Chapter(chapter.label.replace("♦", ""), kept, sorted([(max(at[n], 1), *more) for n, *more in chapter.notes] + notes, key=lambda n: n[0]))


@functools.lru_cache(maxsize=1)          # one file may hold many works
def divisions(path, skip):
    return thml.chapters(path, skip)


def ccel(path, text):
    out = []
    if text.creed:
        import creeds
    for c in creeds.volume(path, text.skip) if text.creed else divisions(path, text.skip):
        if not re.match(text.part, c.titles[0]):
            continue
        titles = [t for t in (c.titles[text.outer:] or c.titles[-1:]) if t]
        titles = [texts.tidy(t) for i, t in enumerate(titles) if t not in titles[:i]]
        if len(titles) > 1 and len(titles[0]) > 20:       # what sets a section apart comes first
            titles.reverse()
        # The heading is printed again over the text: it is the chapter's label already.
        named, n = scan.letters(" ".join(c.titles)), 0
        while n < min(5, len(c.paragraphs) - 1) and len(c.paragraphs[n]) < 140:
            t = scan.letters(c.paragraphs[n])
            if t in named or re.fullmatch(r"(?i)\W*(?:chapter|section|part|book|period|§|preface|[\w-]+ day|[ivxl]+|history|appendix|note)\b[\w .:]{0,12}\W*", c.paragraphs[n]):
                n += 1
            else:
                break
        gone = [i for i, t in enumerate(c.paragraphs, 1) if i <= n or re.fullmatch(text.drop, t)]
        notes = [(max(p - sum(i <= p for i in gone), 1), mark, words) for p, mark, words in c.notes]
        out.append(Chapter(" · ".join(titles), [MARGIN.sub("", t) for i, t in enumerate(c.paragraphs, 1) if i not in gone], notes))
    return [c for c in (split_at(out, text.split) if text.split else out) if c.paragraphs]


LANGUAGE = {"en": "English", "fr": "French", "de": "German", "nl": "Dutch", "da": "Danish", "es": "Spanish", "it": "Italian", "cs": "Czech", "ru": "Russian", "grc": "Greek", "lat": "Latin", "zh": "Chinese"}


def book_of(number, chapter, title, language):
    passages, notes = [], []
    marks = {}
    for at, mark, words in chapter.notes:
        marks.setdefault(at, []).append((mark, words))
    for n, p in enumerate(chapter.paragraphs, 1):
        passages += [Passage(str(n), piece, (n,)) for piece in ([p] if "\n" in p else split_long(p))]
        notes += [(str(number), str(n), language, mark, words) for mark, words in marks.get(n, [])]
    return Book(str(number), chapter.label or title, number_refs(passages), (number,)), notes


def sections_of(items, words, jump=4):
    """{number of the section: the items in it}, where the sections open with "1. ", "2. " ...; of two rows of numbers the second counts."""
    starts = [(i, int(m[1])) for i, x in enumerate(items) if (m := re.match(r"\W{0,2}(\d+)[.,] ", words(x)))]
    ones = [i for i, n in starts if n == 1]
    out, now = {0: []}, 0
    begin = ones[-1] if ones else 0
    at = {i: n for i, n in starts if i >= begin}
    for i, x in enumerate(items[begin:] if ones else items, begin):
        if now < at.get(i, 0) <= now + jump:
            now = at[i]
        out.setdefault(now, []).append(x)
    return out


def sections_within(items, words, jump=4):
    """The same for a part of a chapter, whose numbers begin anywhere: "7. ", "8. " ... and again "7. "."""
    starts = [(i, int(m[1])) for i, x in enumerate(items) if (m := re.match(r"\W{0,2}(\d+)[.,] ", words(x)))]
    rows = [(i, n) for (i, n), (_, after) in zip(starts, starts[1:]) if n <= starts[0][1] + 1 and n < after <= n + jump]
    begin, now = (rows[-1][0], rows[-1][1] - 1) if rows else (0, max(0, starts[0][1] - 1) if starts else 0)
    at, out = {i: n for i, n in starts if i >= begin}, {0: []}
    for i, x in enumerate(items[begin:], begin):
        if now < at.get(i, 0) <= now + jump:
            now = at[i]
            out[now] = [x]
        else:
            out[now if now in out else 0].append(x)
    return out


def meeting(left, right, words):
    """How well two sides cut into sections agree: the sections both have, less those that stand elsewhere in the text."""
    size = [sum(len(f(x)) for part in side.values() for x in part) or 1 for side, f in ((left, words), (right, str))]
    told, score = [0, 0], 0
    for n in sorted(set(left) | set(right)):
        if left.get(n) and right.get(n):
            score += 1 if abs(told[0] / size[0] - told[1] / size[1]) < 0.2 else -2
        told = [told[0] + sum(len(words(x)) for x in left.get(n, [])), told[1] + sum(map(len, right.get(n, [])))]
    return score


def attach_sections(passages, paragraphs, jump=4, within=False):
    """English beside an original with the same numbered sections: each beside its own."""
    words = lambda p: p.text
    left, right = max(((cut(passages, words, jump), cut(paragraphs, str, jump)) for cut in ((sections_of, sections_within) if within else (sections_of,))),
                      key=lambda x: meeting(*x, words))
    here = sorted(k for k in left if left[k])
    beside = {k: [] for k in here}
    for n in sorted(right):
        beside[max((k for k in here if k <= n), default=here[0])] += right[n]
    for k in here:
        if beside[k]:
            attach(left[k], [((), p) for p in beside[k]])


BIBLE = {"Exodus": "Exod", "Leviticus": "Levit", "Numbers": "Numer", "Deuteronomy": "Deuter", "Matthew": "Matth", "Mark": "Marc", "Luke": "Luc"}


def places(label):
    """{(book, chapter, verse)} of "Exodus 34:17; Leviticus 19:4, 26:1" or "Exodi 34, 17 · Levitici 19, 4"."""
    out, book = set(), None
    for m in re.finditer(r"([A-Z][a-z]+) (?=\d)|(\d+):(\d+)|(\d+), (\d+)(?= ·|$)|(\d+)(?= ·|$)", label):
        if m[1]:
            book = next((i for i, (e, l) in enumerate(BIBLE.items()) if m[1] == e or m[1].startswith(l)), None)
        elif book is not None:
            out.add((book, int(m[2] or m[4] or m[6]), int(m[3] or m[5] or 0)))
    return out


def in_step(ours, theirs):
    """[(parts of ours, parts of theirs)] of a harmony, both in Calvin's order, but cut at other places: a part that opens with no
    place of the other's goes with the part before it."""
    a, b = [places(x) for x in ours], [places(x) for x in theirs]

    def fit(x, y):
        return 3 * len(x & y) + (bool({p[:2] for p in x} & {p[:2] for p in y}))
    best = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) - 1, -1, -1):
        for j in range(len(b) - 1, -1, -1):
            f = fit(a[i], b[j])
            best[i][j] = max(best[i + 1][j], best[i][j + 1], f and f + best[i + 1][j + 1])
    i = j = 0
    out = [([], [])]
    while i < len(a) or j < len(b):
        f = i < len(a) and j < len(b) and fit(a[i], b[j])
        if f and best[i][j] == f + best[i + 1][j + 1]:
            out.append(([i], [j]))
            i, j = i + 1, j + 1
        elif j == len(b) or i < len(a) and best[i][j] == best[i + 1][j]:
            out[-1][0].append(i)
            i += 1
        else:
            out[-1][1].append(j)
            j += 1
    return out


def spoken(labels):
    """The places of some parts of the English as one heading: "Exodus 1:1-22"."""
    found = list(dict.fromkeys(s for x in labels for s in x.split(" · ") if re.match(rf"(?:{'|'.join(BIBLE)}) \d+:\d", s)))
    single = [re.fullmatch(r"(\w+ \d+):(\d+)(?:-(\d+))?", s) for s in found]
    if len(found) > 1 and all(single) and len({m[1] for m in single}) == 1:
        return f"{single[0][1]}:{min(int(m[2]) for m in single)}-{max(int(m[3] or m[2]) for m in single)}"
    return "; ".join(re.sub(r";(?=\w)", "; ", s) for s in found)


def work(entry, src):
    t, books, notes = entry.text, [], []
    chapters = read(t, src)
    if entry.closing:
        chapters.append(Chapter("Please share this freely", [entry.closing]))
    for i, c in enumerate(chapters, 1):
        b, more = book_of(i, c, entry.title, t.language)
        books.append(b)
        notes += more
    if len(books) == 1:
        books[0].ref = books[0].label = ""
        notes = [("", *n[1:]) for n in notes]
    name = LANGUAGE[t.language]
    w = Work(f"christian.{entry.key}", entry.author, entry.title, t.language, f"{name} · {t.edition}" if t.edition else name,
             t.edition, entry.license, entry.info, books=books, notes=notes)
    if entry.english:
        e = entry.english
        chapters = read(e, src)
        if entry.sections == "places":
            for ours, theirs in in_step([b.label for b in books], [c.label for c in chapters]):
                beside = [p for j in theirs for p in chapters[j].paragraphs]
                if ours and beside:
                    attach_sections([p for i in ours for p in books[i].passages], beside, 15, within=True)
                    if len(ours) == 1 and len(heading := spoken(chapters[j].label for j in theirs)) in range(5, 160):
                        books[ours[0]].label = heading
        elif len(chapters) == len(books):
            for b, c in zip(books, chapters):
                if entry.sections == "rows":             # paragraph n beside paragraph n
                    even = b.passages and b.passages[-1].nums == (len(c.paragraphs),)
                    attach(b.passages, [((n,) if even else (), p) for n, p in enumerate(c.paragraphs, 1) if p])
                    continue
                if entry.sections:
                    attach_sections(b.passages, c.paragraphs, 15 if e.bible else 4, within=entry.sections == "within")
                    continue
                attach(b.passages, [((), p) for p in c.paragraphs])
        else:
            attach([p for b in books for p in b.passages], [((), p) for c in chapters for p in c.paragraphs])
        w.english = (f"English · {e.edition}", e.edition, 0.0)
    return w


def ccel_text(author, book, edition, **more):
    return Text(f"https://ccel.org/ccel/{author[0]}/{author}/{book}.xml", edition=edition, **more)


def gutenberg(number, edition, **more):
    return Text(f"https://gutenberg.pglaf.org/cache/epub/{number}/pg{number}.txt", edition=edition, **more)


def webpage(number, edition, **more):
    """A book of Project Gutenberg from its web page, which has headings and footnotes."""
    return Text(f"https://gutenberg.pglaf.org/cache/epub/{number}/pg{number}-images.html", edition=edition, **more)


def latin_library(name, heads, **more):
    return Text(f"{latinlibrary.URL}{name}.txt", edition="The Latin Library", language="lat", heads=heads, **more)


def scanned(item, chapters, edition, **more):
    return Text(item, f"{item}_djvu.xml", edition=edition, chapters=chapters, **more)


def schaff():
    A = "Philip Schaff"
    for n, title, year, outer, by in [
        (1, "Apostolic Christianity, A.D. 1-100", "1882; 3rd edition 1890", 1, ""),
        (2, "Ante-Nicene Christianity, A.D. 100-325", "5th edition 1889", 0, ""),
        (3, "Nicene and Post-Nicene Christianity, A.D. 311-600", "5th edition 1889", 0, ""),
        (4, "Mediaeval Christianity, A.D. 590-1073", "1885", 1, ""),
        (5, "The Middle Ages, A.D. 1049-1294", "1907", 1, "Written by David S. Schaff, Philip Schaff's son, to complete his father's history."),
        (6, "The Middle Ages, A.D. 1294-1517", "1910", 0, "Written by David S. Schaff, Philip Schaff's son, to complete his father's history."),
        (7, "Modern Christianity: The German Reformation", "1888", 1, ""),
        (8, "Modern Christianity: The Swiss Reformation", "1892", 1, ""),
    ]:
        yield Entry(A, f"schaff.history-{n}", f"History of the Christian Church {n}: {title}", ccel_text("schaff", f"hcc{n}", f"{year}, CCEL", outer=max(outer, 1)), info=by)
    for n, title, skip, info in [
        (1, "The History of Creeds", r"(?i)\W*original\W*table", ""),
        (2, "The Greek and Latin Creeds", r"The Orthodox Confession of the Eastern Church\.$|The Confession of Dositheus",
         "Of the texts printed in two columns this has the English; the originals, with the English beside them, stand under Creeds and Confessions."),
        (3, "The Evangelical Protestant Creeds", r"(?i)\W*original\W*table|The Second Helvetic Confession\.$",
         "Of the texts printed in two columns this has the English; the originals, with the English beside them, stand under Creeds and Confessions."),
    ]:
        yield Entry(A, f"schaff.creeds-{n}", f"The Creeds of Christendom {n}: {title}", ccel_text("schaff", f"creeds{n}", "6th edition 1931, CCEL", outer=1, creed="volume", skip=skip), info=info)
    yield Entry(A, "schaff.person-of-christ", "The Person of Christ", ccel_text("schaff", "person", "CCEL", outer=1))
    yield Entry(A, "schaff.christ-of-the-gospels", "The Christ of the Gospels",
                ccel_text("schaff", "romance", "from The Romance of M. Renan, and the Christ of the Gospels, 1868, CCEL", skip=r"(?!The Christ of the Gospels)"))
    yield Entry(A, "schaff.bible-lands", "Through Bible Lands", scanned("throughbibleland00schauoft", "schaff-bible-lands", "New York 1878"))
    yield Entry(A, "schaff.propaedeutic", "Theological Propaedeutic", scanned("theologicalpropd03scha", "schaff-propaedeutic", "New York 1893"))
    yield Entry(A, "schaff.apostolische-kirche", "Geschichte der apostolischen Kirche",
                scanned("geschichtederapo00schauoft", "schaff-apostolische-kirche", "Leipzig 1854", language="de", reread=True),
                scanned("historyoftheapos00schauoft", "schaff-apostolic-church", "History of the Apostolic Church, tr. E. D. Yeomans, 1853", pick=range(2, 172)))
    yield Entry(A, "schaff.alte-kirche", "Geschichte der alten Kirche",
                scanned("geschichtederal00schagoog", "schaff-alte-kirche", "2nd edition, Leipzig 1867-1869, archive.org geschichtederal00schagoog", language="de", reread=True),
                info="Pages 384-394 (the end of § 118, § 119 and the start of § 120) are missing from the scan.")
    yield Entry(A, "schaff.suende", "Die Sünde wider den heiligen Geist",
                scanned("diesndewiderden01schagoog", "schaff-suende", "Halle 1841", language="de", reread=True))
    yield Entry(A, "schaff.neander", "August Neander: Erinnerungen",
                scanned("augustneander00scha", "schaff-neander", "Gotha 1886", language="de", reread=True))
    yield Entry(A, "schaff.oldest-church-manual", "The Oldest Church Manual, Called the Teaching of the Twelve Apostles",
                scanned("oldestchurchmanu00scha", "schaff-oldest-church-manual", "New York 1885, archive.org oldestchurchmanu00scha", reread=True))
    yield Entry(A, "schaff.companion", "A Companion to the Greek Testament and the English Version",
                scanned("companiontogreek00scharich", "schaff-companion", "4th edition, New York, archive.org companiontogreek00scharich"))
    yield Entry(A, "schaff.literature-and-poetry", "Literature and Poetry",
                scanned("literaturepoetry00schauoft", "schaff-literature-and-poetry", "New York 1890, archive.org literaturepoetry00schauoft", reread=True))


TITLES = r"!(?-i:\d+\.\s+(?=[A-Z' ]{6}|\"[A-Z' ]{6}))"


def creeds_and_confessions():
    """The creeds that Schaff prints in their own languages, with the English beside them."""
    import creeds
    edition = lambda key: f"in Philip Schaff, The Creeds of Christendom {creeds.CREEDS[key][0]}, 6th edition 1931, CCEL"
    for key, language, title, info in [
        ("trent", "lat", "Canones et Decreta Dogmatica Concilii Tridentini (Canons and Dogmatic Decrees of the Council of Trent, 1546-1563)", ""),
        ("tridentine-profession", "lat", "Professio Fidei Tridentinae (Profession of the Tridentine Faith, 1564)", ""),
        ("immaculate-conception", "lat", "Ineffabilis Deus (Decree on the Immaculate Conception, 1854)", "The definition only."),
        ("syllabus", "lat", "Syllabus Errorum (The Papal Syllabus of Errors, 1864)", ""),
        ("vatican", "lat", "Constitutiones Dogmaticae Concilii Vaticani (Dogmatic Decrees of the Vatican Council, 1870)", ""),
        ("immortale-dei", "lat", "Immortale Dei (Encyclical on the Christian Constitution of States, 1885)", ""),
        ("bonn", "de", "Vierzehn Thesen der Bonner Unions-Conferenz (Fourteen Theses of the Old Catholic Union Conference, 1874)", ""),
        ("mogila-greek", "grc", "Ὀρθόδοξος ὁμολογία (The Orthodox Confession of Peter Mogila, 1643)", "Schaff prints no English translation."),
        ("mogila-latin", "lat", "Orthodoxa Confessio (The Orthodox Confession of Peter Mogila, 1643; Latin)", "Schaff prints no English translation."),
        ("dositheus-greek", "grc", "Ὁμολογία Δοσιθέου (The Confession of Dositheus, Synod of Jerusalem, 1672)", "Schaff prints no English translation."),
        ("dositheus-latin", "lat", "Confessio Dosithei (The Confession of Dositheus, 1672; Latin)", "Schaff prints no English translation."),
        ("luther-catechism", "de", "Der Kleine Katechismus (Luther's Small Catechism, 1529)", ""),
        ("concord", "lat", "Epitome Formulae Concordiae (The Formula of Concord, 1576)", "The Epitome."),
        ("saxon-german", "de", "Christliche Visitations-Artikel (The Saxon Visitation Articles, 1592)", ""),
        ("saxon-latin", "lat", "Articuli Visitatorii (The Saxon Visitation Articles, 1592; Latin)", ""),
        ("zwingli-german", "de", "Die siebenundsechzig Artikel (Zwingli's Sixty-seven Articles, 1523)", "Schaff prints no English translation."),
        ("zwingli-latin", "lat", "Articuli LXVII (Zwingli's Sixty-seven Articles, 1523; Latin)", "Schaff prints no English translation."),
        ("berne-german", "de", "Die zehn Schlussreden von Bern (The Ten Theses of Berne, 1528)", "Schaff prints no English translation."),
        ("berne-latin", "lat", "Theses Bernenses (The Ten Theses of Berne, 1528; Latin)", "Schaff prints no English translation."),
        ("helvetic-1-german", "de", "Die erste helvetische Confession (The First Helvetic Confession, 1536)", "Schaff prints no English translation."),
        ("helvetic-1-latin", "lat", "Confessio Helvetica Prior (The First Helvetic Confession, 1536; Latin)", "Schaff prints no English translation."),
        ("helvetic-2", "lat", "Confessio Helvetica Posterior (The Second Helvetic Confession, 1566)", "By Heinrich Bullinger."),
        ("heidelberg", "de", "Der Heidelberger Katechismus (The Heidelberg Catechism, 1563)", ""),
        ("french", "fr", "Confession de foy (The French Confession of Faith, 1559)", ""),
        ("belgic", "fr", "La Confession de foi (The Belgic Confession, 1561)", ""),
        ("scotch-latin", "lat", "Confessio Scoticana (The Scotch Confession of Faith, 1560)", "The Latin version, beside the Scots original."),
        ("national-covenant", "lat", "Confessio Fidei Ecclesiae Scoticanae (The National Covenant, 1580)", "The Latin version, beside the Scots original."),
        ("thirty-nine-latin", "lat", "Articuli XXXIX (The Thirty-Nine Articles, 1563)", "Beside the Latin stands the English edition of 1571, in its own spelling."),
        ("lambeth", "lat", "Articuli Lambethani (The Lambeth Articles, 1595)", ""),
        ("remonstrance-dutch", "nl", "De vijf artikelen der Remonstranten (The Five Arminian Articles, 1610)", ""),
        ("remonstrance-latin", "lat", "Articuli Arminiani (The Five Arminian Articles, 1610; Latin)", ""),
        ("dort", "lat", "Canones Synodi Dordrechtanae (The Canons of the Synod of Dort, 1619)", "The English has the articles and the conclusion, without the preface and the rejections of errors."),
        ("westminster-latin", "lat", "Confessio Fidei Westmonasteriensis (The Westminster Confession, 1647)", "The Latin version of 1656, beside the English original."),
        ("westminster-catechism-latin", "lat", "Catechismus Minor (The Westminster Shorter Catechism, 1647)", "The Latin version of 1656, beside the English original."),
        ("waldenses", "fr", "Briève confession de foy (The Confession of the Waldenses, 1655)", ""),
        ("moravian", "de", "Litanei am Ostermorgen (Easter Litany of the Moravian Church, 1749)", ""),
        ("geneva", "fr", "Profession de foi (Confession of the Evangelical Free Church of Geneva, 1848)", ""),
        ("italy", "it", "Dichiarazione di principii (Creed of the Free Christian Church in Italy, 1870)", ""),
    ]:
        volume = f"creeds{creeds.CREEDS[key][0]}"
        bare = info.startswith("Schaff prints no")
        yield Entry("Creeds and Confessions", f"creeds.{key}", title, ccel_text("schaff", volume, edition(key), language=language, creed=key),
                    None if bare else ccel_text("schaff", volume, edition(key), creed=key), info=info, sections="rows")


def simpson():
    A = "A. B. Simpson"
    for key, title, year, item, file, more in [
        ("walking-in-the-spirit", "Walking in the Spirit", 1889, "WalkingInTheSpiritSimpson", "WalkingInTheSpirit", {}),
        ("fourfold-gospel", "The Fourfold Gospel", 1890, "TheFourfoldGospel", "", {}),
        ("larger-christian-life", "A Larger Christian Life", 1890, "ALargerChristianLife", "", {"heads": TITLES}),
        ("life-of-prayer", "The Life of Prayer", 1890, "TheLifeOfPrayer", "", {}),
        ("divine-emblems", "Divine Emblems in Genesis and Exodus", 1888, "DivineEmblemsInGenesisAndExodus", "", {}),
        ("holy-spirit", "The Holy Spirit, or Power from on High", 1895, "TheHolySpiritSimpson", "TheHolySpirit", {}),
        ("self-life-christ-life", "The Self Life and the Christ Life", 1897, "TheSelfLifeAndTheChristLife", "", {}),
        ("danger-lines", "Danger Lines in the Deeper Life", 1898, "DangerLinesInTheDeeperLife", "", {}),
        ("sweetest-christian-life", "The Sweetest Christian Life", 1899, "TheSweetestChristianLife", "", {}),
        ("service-for-the-king", "Service for the King", 1900, "ServiceForTheKing", "", {"heads": TITLES}),
        ("practical-christianity", "Practical Christianity", 1901, "PracticalChristianity", "", {}),
        ("cross-of-christ", "The Cross of Christ", 1910, "TheCrossOfChrist", "", {}),
        ("all-in-all", "All in All, or Christ in Colossians", None, "AllInAllSimpson", "AllInAll", {}),
        ("love-of-the-lord", "The Love of the Lord", None, "TheLoveOfTheLord", "TheLoveOfTheLord", {}),
        ("within-the-veil", "Within the Veil", None, "WithinTheVeilByAbSimpson", "WithinTheVeil", {}),
        ("challenge-of-missions", "The Challenge of Missions", 1926, "TheChallengeOfMissionsSimpson", "TheChallengeOfMissions", {}),
    ]:
        yield Entry(A, f"simpson.{key}", title, Text(item, f"{file or item}-A.B.Simpson.epub", edition=f"first published {year}, archive.org" if year else "archive.org", **more))
    for key, title, item, year in [
        ("christ-in-the-tabernacle", "Christ in the Tabernacle", "christintabernac00simp", 1888),
        ("fullness-of-jesus", "The Fulness of Jesus", "fullnessofjesuso00simp", 1890),
        ("names-of-jesus", "The Names of Jesus", "nameofjesus00simp", 1892),
        ("christ-of-the-forty-days", "The Christ of the Forty Days", "christoffortyday00simprich", 1890),
        ("heavenly-vision", "The Heavenly Vision", "heavenlyvision00simp", 1898),
        ("heaven-opened", "Heaven Opened: Expositions of the Book of Revelation", "heavenopened00simp", 1899),
        ("apostolic-church", "The Apostolic Church", "apostolicchurch00simp", 1900),
        ("when-the-comforter-came", "When the Comforter Came", "whencomfortercam00simp", 1911),
        ("life-more-abundantly", "Life More Abundantly", "lifemoreabundant00simp", 1912),
        ("earnests-of-the-coming-age", "Earnests of the Coming Age", "earnestsofcoming00simp", 1921),
    ]:
        yield Entry(A, f"simpson.{key}", title, scanned(item, f"simpson-{key}", str(year)))
    yield Entry(A, "simpson.days-of-heaven", "Days of Heaven upon Earth", gutenberg(28416, "1897, Project Gutenberg", heads=rf"!(?:{'|'.join(MONTHS)}) \d+\W*$"))
    yield Entry(A, "simpson.millennial-chimes", "Millennial Chimes: A Collection of Poems", scanned("millchimes00simp", "simpson-millennial-chimes", "1894", verse=True, reread=True))
    yield Entry(A, "simpson.songs-of-the-spirit", "Songs of the Spirit", scanned("songsofspirithit00simp", "simpson-songs-of-the-spirit", "1920", verse=True, reread=True))


MONTHS = "January February March April May June July August September October November December".split()


def murray():
    A = "Andrew Murray"
    yield Entry(A, "murray.abide-in-christ", "Abide in Christ", scanned("abideinchrist01murr", "murray-abide", "first published 1882"))
    yield Entry(A, "murray.like-christ", "Like Christ", scanned("likechristthough00murr", "murray-like-christ", "first published 1884"))
    for key, title, book, more in [
        ("school-of-prayer", "With Christ in the School of Prayer", "prayer", {}),
        ("new-life", "The New Life: Words of God for Young Disciples", "new_life", {}),
    ]:
        yield Entry(A, f"murray.{key}", title, ccel_text("murray", book, "CCEL", **more))
    yield Entry(A, "murray.holy-in-christ", "Holy in Christ", gutenberg(26990, "Project Gutenberg"))
    yield Entry(A, "murray.spirit-of-christ", "The Spirit of Christ", scanned("spiritofchristth00murr", "murray-spirit-of-christ", "first published 1888"))
    yield Entry(A, "murray.jesus-himself", "Jesus Himself", gutenberg(26003, "1893, Project Gutenberg", heads=r"!I{1,2}$", labels={2: "I", 3: "II"}))
    yield Entry(A, "murray.holiest-of-all", "The Holiest of All: An Exposition of the Epistle to the Hebrews", scanned("theholiestofall00murruoft", "murray-holiest", "first published 1894"))
    yield Entry(A, "murray.humility", "Humility: The Beauty of Holiness", gutenberg(57121, "Project Gutenberg"))
    yield Entry(A, "murray.have-mercy", "Have Mercy upon Me: The Prayer of the Penitent in the Fifty-First Psalm", scanned("havemercyuponmep00murr", "murray-have-mercy", "1896"))
    yield Entry(A, "murray.absolute-surrender", "Absolute Surrender", ccel_text("murray", "surrender", "CCEL"))
    yield Entry(A, "murray.waiting-on-god", "Waiting on God", ccel_text("murray", "waiting", "CCEL"))
    yield Entry(A, "murray.spiritual-life", "The Spiritual Life", scanned("spirituallife00murr", "murray-spiritual-life", "Chicago 1896"))
    yield Entry(A, "murray.money", "Money: Thoughts for God's Stewards", gutenberg(41994, "Project Gutenberg"))
    yield Entry(A, "murray.tafel", "De Tafel des Heeren",
                scanned("detafeldesheere00murrgoog", "murray-tafel", "Amsterdam and Cape Town 1904", language="nl"),
                ccel_text("murray", "lords_table", "The Lord's Table, 1897, CCEL", pick=(1, 32, *range(3, 11), *range(12, 24), *range(25, 31))))
    yield Entry(A, "murray.ministry-of-intercession", "The Ministry of Intercession", gutenberg(29296, "Project Gutenberg"))
    yield Entry(A, "murray.fruit-of-the-vine", "The Fruit of the Vine", scanned("fruitofvine00murr", "murray-fruit-of-the-vine", "1898"))
    yield Entry(A, "murray.true-vine", "The True Vine", ccel_text("murray", "true_vine", "CCEL"))
    yield Entry(A, "murray.two-covenants", "The Two Covenants and the Second Blessing", ccel_text("murray", "covenants", "CCEL", outer=1))
    yield Entry(A, "murray.school-of-obedience", "The School of Obedience", ccel_text("murray", "obedience", "CCEL"))
    yield Entry(A, "murray.deeper-christian-life", "The Deeper Christian Life", ccel_text("murray", "deeper", "CCEL"))
    yield Entry(A, "murray.masters-indwelling", "The Master's Indwelling", ccel_text("murray", "indwelling", "CCEL"))
    yield Entry(A, "murray.thy-will-be-done", "Thy Will Be Done", scanned("thywillbedoneble00murr", "murray-thy-will", "1900"))
    yield Entry(A, "murray.working-for-god", "Working for God", ccel_text("murray", "working", "CCEL"))
    yield Entry(A, "murray.key-to-missions", "The Key to the Missionary Problem", scanned("keymissionarypro00murruoft", "murray-key-to-missions", "1901"))
    yield Entry(A, "murray.inner-chamber", "The Inner Chamber and the Inner Life", scanned("innerchamberinne00murr", "murray-inner-chamber", "1905"))
    yield Entry(A, "murray.full-blessing", "The Full Blessing of Pentecost", scanned("fullblessingpent00murruoft", "murray-full-blessing", "1908"))
    yield Entry(A, "murray.state-of-the-church", "The State of the Church", scanned("thestateofthechu00murruoft", "murray-state-of-church", "1911"))


def guyon():
    A = "Madame Guyon"
    opuscules = dict(language="fr", reread=True)
    yield Entry(A, "guyon.moyen-court", "Moyen court et très-facile de faire oraison",
                scanned("lesopusculesspir01guyo", "guyon-moyen-court", "Les Opuscules spirituels, 1790", **opuscules),
                ccel_text("guyon", "prayer", "A Short and Easy Method of Prayer, CCEL", skip=r"Preface|Introduction|The Author"))
    yield Entry(A, "guyon.torrens", "Les Torrens spirituels",
                scanned("lesopusculesspir01guyo", "guyon-torrens", "Les Opuscules spirituels, 1790", **opuscules),
                ccel_text("guyon", "spiritual_torrents", "Spiritual Torrents, CCEL", pick=(0, *range(2, 18))))
    yield Entry(A, "guyon.apologie", "Courte apologie pour le Moyen court", scanned("lesopusculesspir01guyo", "guyon-apologie", "Les Opuscules spirituels, 1790", **opuscules))
    yield Entry(A, "guyon.opuscules-2", "Opuscules spirituels: Purification de l'âme, Réunion de l'âme à Dieu, Enfance de Jésus, Instruction chrétienne",
                scanned("lesopusculesspir02guyo", "guyon-opuscules-2", "Les Opuscules spirituels, 1790", **opuscules))
    yield Entry(A, "guyon.autobiography", "Autobiography", ccel_text("guyon", "auto", "CCEL"))
    for n, part, item, info in ((2, "Seconde partie", "laviedemadamejm01guyogoog", "The scan lacks two pages, with the beginning of chapter XXII."), (3, "Troisième partie", "laviedemadamejm00guyogoog", "")):
        yield Entry(A, f"guyon.vie-{n}", f"La Vie de Madame Guyon, écrite par elle-même: {part}", scanned(item, f"guyon-vie-{n}", "Paris 1791", **opuscules), info=info)
    yield Entry(A, "guyon.song", "The Song of Songs of Solomon, with Explanations and Reflections", ccel_text("guyon", "song", "tr. James W. Metcalf 1865, CCEL"))
    yield Entry(A, "guyon.letters", "Letters", gutenberg(30083, "tr. P. L. Upham 1858, Project Gutenberg", start=r"LETTERS OF MADAM GUYON\.$",
                                                        heads=r"!(?-i:[A-Z][A-Z’' ,.;-]{5,}$)"))
    yield Entry(A, "guyon.poems", "Poems", scanned("poemsmotte00guyo", "guyon-poems", "tr. William Cowper, 1887", verse=True, reread=True))


def penn_lewis():
    A = "Jessie Penn-Lewis"
    yield Entry(A, "penn-lewis.job", "The Story of Job", scanned("storyofjobglimps0000unse", "penn-lewis-job", "first published 1902"))
    yield Entry(A, "penn-lewis.conquest-of-canaan", "The Conquest of Canaan", Text("the-conquest-of-canaan", "the conquest of canaan_djvu.xml", edition="1911", chapters="penn-lewis-conquest-of-canaan"))
    yield Entry(A, "penn-lewis.war-on-the-saints", "War on the Saints",
                Text("war-on-the-saints-1925-fourth-edition", "War On The Saints 1925 Fourth Edition_djvu.xml",
                     edition="4th edition 1925, the full text", chapters="penn-lewis-war-on-the-saints", reread=True),
                info="Written with Evan Roberts.")
    yield Entry(A, "penn-lewis.soul-and-spirit", "Soul and Spirit", Text("SoulAndSpiritByJessiePenn-lewis", "SoulAndSpirit-JessiePenn-lewis.epub", edition="archive.org"))
    yield Entry(A, "penn-lewis.touchstone", "The Cross: The Touchstone of Faith", scanned("crosstouchstoneo00penn", "penn-lewis-touchstone", "archive.org"))
    yield Entry(A, "penn-lewis.dying-to-live", "Dying to Live", scanned("dyingtolive00penn", "penn-lewis-dying-to-live", "1930"))


def austin_sparks():
    A = "T. Austin-Sparks"
    for key, title, item, file, more in [
        ("school-of-christ", "The School of Christ", "TheSchoolOfChrist", "TheSchoolOfChrist",
         {"heads": SCHOOL, "labels": {1: "The Foundation of Spiritual Education", 2: "The Object of Our Schooling Is First Comprehensively Presented",
                                      5: "Learning Under the Anointing", 9: "The Governing Law of Divine Love"}}),
        ("centrality-and-universality-of-the-cross", "The Centrality and Universality of the Cross", "TheCentralityAndUniversalityOfTheCross", "TheCentralityAndUniversalityOfTheC", {}),
        ("centrality-and-supremacy", "The Centrality and Supremacy of the Lord Jesus Christ", "TheCentralityAndSupremacyOfTheLordJesusChrist", "TheCentralityAndSupremacyOfTheLord", {}),
        ("in-christ", "In Christ", "InChristByT.AustinSparks", "InChrist", {}),
        ("church-which-is-his-body", "The Church Which Is His Body", "TheChurchWhichIsHisBody", "TheChurchWhichIsHisBody", {}),
        ("spiritual-sight", "Spiritual Sight", "SpiritualSight", "SpiritualSight", {}),
        ("prophetic-ministry", "Prophetic Ministry", "PropheticMinistry", "PropheticMinistry", {}),
        ("leadership", "Leadership and Ministry", "LeadershipByT.AustinSparks", "Leadership", {}),
        ("power-with-god", "Power with God", "PowerWithGodByT.AustinSparks", "PowerWithGod", {}),
        ("divine-order", "Divine Order in Christ", "DivineOrderInChrist", "DivineOrderInChrist", {}),
        ("battle-for-life", "The Battle for Life", "TheBattleForLife", "TheBattleForLife", {}),
        ("cup-and-the-fire", "The Cup and the Fire", "TheCupAndTheFire", "TheCupAndTheFire", {}),
        ("faith-unto-enlargement", "Faith unto Enlargement through Adversity", "FaithUntoEnlargementThroughAdversity", "FaithUntoEnlargementThroughAdversity", {}),
        ("god-hath-spoken", "God Hath Spoken", "GodHathSpokenByT.AustinSparks", "GodHathSpoken", {}),
        ("great-transition", "The Great Transition from One Humanity to Another", "TheGreatTransition", "TheGreatTransition", {}),
        ("holy-spirits-biography", "The Holy Spirit's Biography of Christ", "TheHolySpiritsBiographyOfChrist", "TheHolySpiritsBiographyOfChrist", {}),
        ("israel-of-god", "The Israel of God", "TheIsraelOfGod", "TheIsraelOfGod", {}),
        ("men-whose-eyes", "Men Whose Eyes Have Seen the King", "MenWhoseEyesHaveSeenTheKing", "MenWhoseEyesHaveSeenTheKing", {}),
        ("nehemiah", "Nehemiah: A Living Message for God's People Today", "NehemiahByT.AustinSparks", "Nehemiah", {}),
        ("ruth", "Notes on the Book of Ruth", "NotesOnTheBookOfRuthByT.AustinSparks", "NotesOnTheBookOfRuth", {}),
    ]:
        yield Entry(A, f"austin-sparks.{key}", title, Text(item, f"{file}-T.AustinSparks.epub", edition="archive.org", **more),
                    license="Shared freely, word for word, with the statement his publishers ask for", closing=SHARE)


LAURENT, MOLINOS = "Laurent de la Résurrection - La Pratique de La Présence de Dieu.txt", "Miguel de Molinos - Guía espiritual.txt"
SCHOOL = r"!(?-i:THE [A-Z' ]{8,}$|LEARNING UNDER THE ANOINTING$|A ZERO POINT$)"


def mcdonough():
    yield Entry("Mary E. McDonough", "mcdonough.plan-of-redemption", "God's Plan of Redemption",
                Text("kept:mcdonough:plan-of-redemption", edition="the American edition of 1920, as given by marymcdonough.ccws.org"),
                info="An outline of Bible studies. The twelve figures are redrawn from the descriptions in the text.")


# Pictures in the text: {work: [(what calls it, caption, file in data/figures)]}; each stands after the first passage that calls it.
FIGURES = {"christian.mcdonough.plan-of-redemption": [(rf"See Fig\. {n}\.", f"Fig. {n}. {title}", f"mcdonough-{n}.png") for n, title in enumerate((
    "The Triune God: Uncreated Life", "The First Adam: Created Life", "Spirit, soul and body", "Dead to God", "The God-Man, the Last Adam", "Made sin for us",
    "The glorified God-Man", "Eternal Life in the Son", "The two spheres, and the Cross between them", "Regeneration", "The second crisis of appropriation",
    "The future glorification of the believer"), 1)]}


def taylor():
    A = "Hudson Taylor"
    yield Entry(A, "taylor.retrospect", "A Retrospect", gutenberg(26744, "Project Gutenberg"))
    yield Entry(A, "taylor.union-and-communion", "Union and Communion", gutenberg(26172, "Project Gutenberg"))
    yield Entry(A, "taylor.ribband-of-blue", "A Ribband of Blue, and Other Bible Studies", gutenberg(23438, "Project Gutenberg", start=r"A Ribband Of Blue\.",
                heads=r"!(?:A Ribband of Blue|Blessed Prosperity|Blessed Adversity|Coming to the King|A Full Reward|Under the Shepherd’?'?s Care|Self-Denial versus Self-Assertion|All Sufficiency)"))
    yield Entry(A, "taylor.separation-and-service", "Separation and Service", gutenberg(26384, "Project Gutenberg", start=r"Numbers vi, vii\.$"))
    yield Entry(A, "taylor.unfailing-springs", "Unfailing Springs", gutenberg(57109, "Project Gutenberg"))


def fenelon():
    A = "François Fénelon"
    paris = lambda chapters: Text("delexistenceded00unkngoog", "delexistenceded00unkngoog_djvu.xml", "fr", "ed. Charpentier, Paris 1880, archive.org delexistenceded00unkngoog", chapters=chapters, reread=True)
    works = lambda chapters: Text("oeuvrescomplte06fnuoft", "oeuvrescomplte06fnuoft_djvu.xml", "fr", "Œuvres complètes 6, Paris 1850, archive.org oeuvrescomplte06fnuoft", chapters=chapters, reread=True, columns=True)
    yield Entry(A, "fenelon.existence-of-god", "Traité de l'existence et des attributs de Dieu", paris("fenelon-existence"),
                ccel_text("fenelon", "existence_god", "The Existence of God, ed. Henry Morley, CCEL", pick=(*range(2, 94), *[0] * 8)),
                info="The English has the first part.")
    yield Entry(A, "fenelon.religion-and-church", "Lettres sur la religion et sur l'autorité de l'Église", paris("fenelon-lettres-religion"))
    yield Entry(A, "fenelon.sermons", "Deux sermons", paris("fenelon-sermons"))
    yield Entry(A, "fenelon.manuel-de-piete", "Manuel de piété", works("fenelon-manuel"))
    yield Entry(A, "fenelon.instructions", "Instructions et avis sur la morale et la perfection chrétienne", works("fenelon-instructions"),
                ccel_text("fenelon", "progress", "from Spiritual Progress, tr. J. W. Metcalf, 1853, CCEL", outer=0, skip=r"Spiritual Progress$|Editor|Method of Prayer|On The Way|Spiritual Maxims",
                          pick=(32, 0, 0, 0, 0, 17, 26, 0, 18, 0, 6, 0, 0, 0, 13, 0, 0, 2, 0, 0, 0, 30, (16, 23), 0, 21, 25, 8, 0, 31, 0, 0, 0, 11, 0, 27, 14, 22, 29, 28, 0, 0, 0)),
                info="The English is Metcalf's translation of nineteen of the pieces; all he translated is in Christian Counsel.")
    yield Entry(A, "fenelon.maxims", "Explication des maximes des saints sur la vie intérieure",
                Text("explicationdesm00fn", "explicationdesm00fn_djvu.xml", "fr", "Fénelon's own correction of the edition of 1697, ed. A. Chérel, Paris 1911, archive.org explicationdesm00fn", chapters="fenelon-maximes", reread=True))
    yield Entry(A, "fenelon.maxims-english", "Maxims of the Saints", ccel_text("fenelon", "maxims", "abridged by T. C. Upham, CCEL"),
                info="Upham's shortened English of the Explication des maximes des saints.")
    yield Entry(A, "fenelon.christian-counsel", "Christian Counsel and Spiritual Letters",
                ccel_text("fenelon", "progress", "from Spiritual Progress, tr. J. W. Metcalf, 1853, CCEL", outer=0, skip=r"Spiritual Progress$|Editor|Method of Prayer|On The Way|Spiritual Maxims"))


def lawrence():
    A = "Brother Lawrence"
    yield Entry(A, "lawrence.presence-of-god", "La Pratique de la présence de Dieu",
                Text("laurent-de-la-resurrection-la-pratique-de-la-presence-de-dieu", LAURENT, "fr", "after the editions of 1692 and 1693, Valdemar Teodoro Éditeur, archive.org", chapters="lawrence"),
                ccel_text("lawrence", "practice", "The Practice of the Presence of God, CCEL", pick=(0, 0, 2, 3, 4, 5, 0, 9, 10, 11, 12, 7, 0, 8, 13, 14, 15, 16, 6, 17, 18, 19, 20)),
                info="The life, the conversations, the maxims and the letters. The English has the conversations and fifteen of the sixteen letters.")


def molinos():
    yield Entry("Miguel de Molinos", "molinos.spiritual-guide", "Guía espiritual",
                Text("miguel-de-molinos-guia-espiritual_202310", MOLINOS, "es", "first published 1675, Valdemar Teodoro Editor, archive.org", chapters="molinos"),
                ccel_text("molinos", "guide", "The Spiritual Guide Which Disentangles the Soul, 1685 translation, CCEL",
                          pick=(7, (8, 9), 10, 11, 12, (13, 14), (15, 16), (17, 18), 19, (20, 21), 22, 23,
                                (24, 25), (26, 27), 28, 29, (30, 31), (32, 33), (34, 35), (36, 37), 38, 39, (40, 41),
                                (42, 43), 44, 45, 46, 47, (48, 49), 50, 51, 52, 53, 54, 55, 56, (57, 58), 59, 60, 61, 62)))
    yield Entry("Miguel de Molinos", "molinos.daily-communion", "A Brief Treatise on Daily Communion",
                ccel_text("molinos", "guide", "1685 translation, CCEL", pick=(65, 66, 67, 68)))


def kempis():
    A = "Thomas à Kempis"
    pohl = lambda chapters, **more: scanned("thomaehemerkena03pohlgoog", chapters, "ed. M. J. Pohl, Opera omnia 2, Freiburg 1904", language="lat", reread=True, **more)
    yield Entry(A, "kempis.imitation", "De imitatione Christi",
                pohl("kempis-imitation", pick=(*range(1, 38), *range(56, 115), *range(38, 56))),
                gutenberg(1653, "The Imitation of Christ, tr. William Benham, 1874, Project Gutenberg", pick=tuple(range(3, 117))),
                info="Pohl prints the text of Thomas's own manuscript of 1441. Fourteen pages missing in the scan (book III, chapters 31-32 and 52-56) come from the edition of 1888.")
    yield Entry(A, "kempis.disciplina", "Libellus de disciplina claustralium", pohl("kempis-disciplina"))
    yield Entry(A, "kempis.exercitium", "Libellus spiritualis exercitii", pohl("kempis-exercitium"))
    yield Entry(A, "kempis.fragilitas", "Libellus de recognitione propriae fragilitatis", pohl("kempis-fragilitas"))
    yield Entry(A, "kempis.opuscula", "Opuscula: Epistula ad regularem, Recommendatio humilitatis, De mortificata vita, De bona pacifica vita, De elevatione mentis, Brevis admonitio", pohl("kempis-opuscula"))
    yield Entry(A, "kempis.founders", "The Founders of the New Devotion: Lives of Gerard Groote, Florentius Radewin and Their Followers",
                ccel_text("kempis", "founders", "tr. J. P. Arthur, 1905, CCEL", skip=r"Prefatory Material"))
    yield Entry(A, "kempis.mount-st-agnes", "The Chronicle of the Canons Regular of Mount St. Agnes", webpage(16759, "tr. J. P. Arthur, 1906, Project Gutenberg"))


def law():
    A = "William Law"
    yield Entry(A, "law.christian-perfection", "A Practical Treatise upon Christian Perfection", ccel_text("law", "apracticaltreat", "first published 1726, CCEL", outer=1, pick=tuple(range(3, 17))))
    yield Entry(A, "law.serious-call", "A Serious Call to a Devout and Holy Life", ccel_text("law", "serious_call", "first published 1729, CCEL", skip=r"Appendix|Acknowledg"))
    yield Entry(A, "law.errors", "A Demonstration of the Gross and Fundamental Errors of a Late Book", ccel_text("law", "errors", "first published 1737, CCEL"))
    yield Entry(A, "law.regeneration", "The Grounds and Reasons of Christian Regeneration", ccel_text("law", "grounds", "first published 1739, CCEL"))
    yield Entry(A, "law.appeal", "An Appeal to All That Doubt or Disbelieve the Truths of the Gospel", ccel_text("law", "doubt", "first published 1740, CCEL"))
    yield Entry(A, "law.spirit-of-prayer", "The Spirit of Prayer", ccel_text("law", "prayer", "first published 1749-1750, CCEL"))
    yield Entry(A, "law.way-to-divine-knowledge", "The Way to Divine Knowledge", ccel_text("law", "waytodivine", "first published 1752, CCEL"))
    yield Entry(A, "law.spirit-of-love", "The Spirit of Love", ccel_text("law", "love2", "first published 1752-1754, CCEL", pick=(1, 3, 4, 5)))
    works = lambda *pick, **more: ccel_text("law", "humbleearnest", "The Works of the Reverend William Law, CCEL", pick=pick, **more)
    yield Entry(A, "law.letters", "A Collection of Letters", works(*range(7, 17), (17, 18), *range(19, 33)))
    yield Entry(A, "law.letters-to-a-lady", "Letters to a Lady Inclined to Enter into the Communion of the Church of Rome", works(34, 35, 36))
    yield Entry(A, "law.address-to-the-clergy", "An Humble, Earnest and Affectionate Address to the Clergy", works(5))


def mackintosh():
    A = "C. H. Mackintosh"
    book = lambda number, years, start, **more: webpage(number, f"{years}, Project Gutenberg {number}", start=start, **more)
    yield Entry(A, "mackintosh.genesis", "Notes on the Book of Genesis", book(37915, "American edition", "Preface", labels={3: "Chapter I"}))
    yield Entry(A, "mackintosh.exodus", "Notes on the Book of Exodus", book(40596, "American edition", "Preface", labels={3: "Chapter I"}))
    yield Entry(A, "mackintosh.leviticus", "Notes on the Book of Leviticus", book(40610, "American edition", "Preface$", labels={3: "Chapter I"}))
    yield Entry(A, "mackintosh.numbers", "Notes on the Book of Numbers", book(76552, "American edition", "Preface"))
    yield Entry(A, "mackintosh.deuteronomy-1", "Notes on the Book of Deuteronomy 1", book(41571, "American edition", "Preface"))
    yield Entry(A, "mackintosh.deuteronomy-2", "Notes on the Book of Deuteronomy 2", book(41584, "American edition", "Chapter VII$"))
    for n, number, title, start, labels in [
        (1, 41502, "The All-Sufficiency of Christ", "Forgiveness",
         {**{8 + i: f"The All-Sufficiency of Christ · Part {r}" for i, r in enumerate(("II", "III", "IV", "V"), 1)}, **{17 + i: f"Life and Times of Josiah · Part {r}" for i, r in enumerate(("II", "III", "IV", "V", "VI", "VII"), 1)}}),
        (2, 40556, "The Call of God, The Lord's Coming", '"God for Us"', {}),
        (3, 37274, "The Man of God, The Assembly of God, Papers on Evangelization", "The Man of God",
         {33 + i: f"Papers on Evangelization · Letters to an Evangelist · {r}" for i, r in enumerate(("I", "II", "III", "IV", "V", "VI", "VII"), 1)}),
        (4, 40575, "Conversion, Simon Peter, The Great Commission", "Conversion", {33: "The Tribe of Levi · Glad Tidings", 34: "The Tribe of Levi · The Ministry of Reconciliation"}),
        (5, 40515, "Elijah the Tishbite", "God's Fulness", {}),
        (6, 42343, "The Life and Times of David, King of Israel", "Christ in the Vessel", {23: "The Life and Times of David · Introduction"}),
    ]:
        yield Entry(A, f"mackintosh.writings-{n}", f"Miscellaneous Writings {n}: {title}", book(number, "Loizeaux Brothers", start, labels=labels))


MULLER = {"s": ("Supplies for the School", "The schools, Bibles, missions and tracts"), "o": ("(?:Supplies|Means) for the (?:support|Orphan)", "The orphans"),
          "h": ("(?:Full account|Account|Further [Aa]ccount)", "The new Orphan-Houses"), "m": ("Miscellaneous [Pp]oints", "The institution"), "p": ("Matters connected", "My own affairs")}


def muller():
    A = "George Müller"
    narrative = lambda number, edition, *cuts: webpage(number, f"{edition}, Project Gutenberg {number}", cuts=cuts)
    N = "A Narrative of Some of the Lord's Dealings with George Müller"
    period = [r"Account of the New", r"Further Account of the New", r"Full account of the reasons", r"Further account of the intended"]
    yield Entry(A, "muller.narrative-1", f"{N} 1", narrative(20379, "first published 1837, 9th edition 1895",
                ("TO THE$", "Prefaces"), ("NARRATIVE,$", "Early life, 1805-1829"), ("On March 19th, 1829", "1829-1830"), ("On October 7th, 1830", "1830-1831"), ("January 7, 1832", "1832"),
                ("January 4, 1833", "1833"), ("January 1, 1834", "1834"), ("January 1, 1835", "1835"), ("January 1, 1836", "1836"), ("January 2, 1837", "1837")))
    yield Entry(A, "muller.narrative-2", f"{N} 2", narrative(22034, "first published 1841",
                ("PREFACE TO", "Preface, and July to December 1837"), ("REVIEW OF THE YEAR 1837", "Review of the year 1837"), ("January 1, 1838", "1838"), ("REVIEW OF THE YEAR 1838", "Review of the year 1838"),
                ("January 1st, 2nd, and 3rd", "1839"), ("REVIEW OF THE YEAR 1839", "Review of the year 1839"), ("January 1, 1840", "1840"), ("REVIEW OF THE YEAR 1840", "Review of the year 1840")))
    yield Entry(A, "muller.narrative-3", f"{N} 3", narrative(22148, "first published 1845",
                ("PREFACE", "Preface"), ("NARRATIVE,", "December 1840"), ("Jan. 1, 1841", "1841"), ("REVIEW OF THE YEAR 1841", "Review of the year 1841"), ("January 1, 1842", "1842"),
                ("REVIEW OF THE YEAR 1842", "Review of the year 1842"), ("Jan. 21, 1843", "1843"), ("Jan. 1, 1844", "1844"), ("1. My Journal gives", "Conclusion")))
    parts = [("1844-1846", "sohm"), ("1846-1848", "sohm"), ("1848-1850", "somph"), ("1850-1851", "som"), ("1851-1852", "hsom"), ("1852-1853", "hsm"), ("1853-1854", "hsmp"), ("1854-1855", "hsm"), ("1855-1856", "hsomp")]
    yield Entry(A, "muller.narrative-4", f"{N} 4", narrative(20245, "first published 1856",
                ("PREFACE", "Preface"), *((MULLER[x][0], f"{MULLER[x][1]}, {years}") for years, order in parts for x in order)))
    yield Entry(A, "muller.answers-to-prayer", "Answers to Prayer, from George Müller's Narratives", webpage(25891, "compiled by A. E. C. Brooks, Project Gutenberg 25891", depth=2, start="How to Ascertain", labels={5: "Appendix A"}),
                info="Chosen from the Narratives by A. E. C. Brooks.")


def govett():
    A = "Robert Govett"
    for key, title, item, file, edition in [
        ("jews-gentiles-church", "The Jews, the Gentiles, and the Church of God in the Gospel of Matthew", "jews-gentiles-church-matthew", "jews-gentiles-church-matthew", "Norwich 1869"),
        ("tracts-on-the-kingdom", "Tracts on the Kingdom", "kingdom-future", "kingdom-future", "Norwich about 1870"),
        ("eternal-punishment", "Eternal Suffering of the Wicked, and Hades", "eternal-punishment", "eternal_punishment", "Norwich 1871"),
        ("galatians", "Moses or Christ? The Argument of the Epistle to the Galatians", "galatians_govett", "galatians", "Norwich 1872"),
        ("resurrection", "Christ's Resurrection and Ours, or 1 Corinthians 15 Expounded", "christsresurrec00govegoog", "christsresurrec00govegoog", "Glasgow 1876"),
        ("brides-bath", "The Bride's Bath", "Robert_Govett_Bath", "bath", "Norwich 1876"),
        ("how-interpret", "How Interpret the Apocalypse?", "how-to-interpret-the-apocalypse", "how-to-interpret-the-apocalypse", "Norwich 1879"),
        ("romans", "The Righteousness of God the Salvation of the Believer: Romans Expounded", "govett-romans", "romans", "Norwich 1891"),
        ("twofoldness", "The Twofoldness of Divine Truth", "twofoldness", "twofoldness", "Norwich 1892"),
        ("parables", "The Parables", "parables_202301", "parables", "tracts printed at Norwich in the 19th century"),
        ("sermon-on-the-mount", "The Sermon on the Mount Expounded", "sermon-on-the-mount", "sermon-on-the-mount", "8th edition"),
        ("apocalypse", "The Apocalypse Expounded by Scripture", "apocalypseexpoun00gove", "apocalypseexpoun00gove", "abridged from the four volumes of 1864, London 1920"),
        ("entrance", "Entrance into the Kingdom, or Reward According to Works", "entranceintoking00gove", "entranceintoking00gove", "2nd edition, London 1922"),
        ("calvinism", "Calvinism by Calvin", "calvinism-by-calvin", "calvin", "London 1840"),
    ]:
        yield Entry(A, f"govett.{key}", title, Text(item, f"{file}_djvu.xml", edition=f"{edition}, archive.org {item}", chapters=f"govett-{key}"),
                    info="Discourses by Calvin and the ministers of Geneva on God's election, translated by Govett, with his introduction." if key == "calvinism" else "")


def pember():
    A = "G. H. Pember"
    yield Entry(A, "pember.earths-earliest-ages", "Earth's Earliest Ages, and Their Connection with Modern Spiritualism and Theosophy", scanned("earthsearliestag00pemb", "pember-earths-earliest-ages", "London 1889, archive.org earthsearliestag00pemb", reread=True))
    yield Entry(A, "pember.great-prophecies", "The Great Prophecies Concerning the Gentiles, the Jews, and the Church of God", scanned("greatpropheciesc00pembuoft", "pember-great-prophecies", "London 1887, archive.org greatpropheciesc00pembuoft"))


BARBER = [("verses", "Verses of a Pilgrim", "The Verses of a Pilgrim, 1930"), ("poems", "Other Poems", "poems printed 1897-1929"),
          ("letters", "Letters from China", "letters printed in magazines, 1896-1925")]


def barber():
    """data/barber.tsv: what the M. E. Barber Project (heritage.asweetsavor.org) collected, as far as it was printed by 1930."""
    rows = [r.split("\t") for r in (HERE / "data" / "barber.tsv").read_text("utf-8").splitlines()]
    for kind, title, edition in BARBER:
        books = []
        for i, (_, name, printed, text) in enumerate((r for r in rows if r[0] == kind), 1):
            stanzas = text.replace("\\n", "\n").split("\n\n")
            passages = [Passage(str(n), piece, (n,)) for n, s in enumerate(stanzas, 1) for piece in ([s] if kind != "letters" else split_long(s))]
            books.append(Book(str(i), f"{name} · {printed}" if printed else name, number_refs(passages), (i,)))
        yield Work(f"christian.barber.{kind}", "M. E. Barber", title, "en", f"English · {edition}", f"{edition}, collected by the M. E. Barber Project", "Public domain", books=books)


def darby():
    A = "J. N. Darby"
    yield Entry(A, "darby.etudes", "Études sur la Parole, destinées à aider le chrétien dans la lecture du saint Livre",
                Text("tudessurlaparol00darbgoog", "tudessurlaparol00darbgoog_djvu.xml", "fr", "2nd edition, archive.org tudessurlaparol00darbgoog", chapters="darby-etudes", reread=True),
                info="The French original of the Synopsis, Genesis to II Samuel.")
    for n, item, books in [(1, "synopsisofbookso01darb", "Genesis to II Chronicles"), (2, "synopsisofbookso02darb", "Ezra to Malachi"), (3, "synopsisofbookso03darb", "Matthew to John"),
                           (4, "Synopsis4", "Acts to Philippians"), (5, "synopsisofbookso05darb", "Colossians to Revelation")]:
        yield Entry(A, f"darby.synopsis-{n}", f"Synopsis of the Books of the Bible {n}: {books}", Text(item, f"{item}_djvu.xml" if n != 4 else "Synopsis 4_djvu.xml", edition=f"London, G. Morrish, archive.org {item}", chapters=f"darby-synopsis-{n}", reread=n != 4,
                         feet=r"[\W\dIVXLCYUJTAMN]{1,22}|[YV]OL.{1,24}|(?=.*[—|§~{}<>\[\]])(?:\w{0,4}[\W_]+){3,}\w{0,4}|rr cui.*|a mee.*|.*HAW ritom.*|e gis.*|PAGE|\W*\w{1,2}\W*|[\W\divxl]{1,8}|.*G\. Morrish.*|END OF VOL.*|London: .{1,3} Morrish.*"))
    yield Entry(A, "darby.psalms", "Practical Reflections on the Psalms", scanned("practicalreflect00darb", "darby-psalms", "London, archive.org practicalreflect00darb"))
    yield Entry(A, "darby.spiritual-songs", "Spiritual Songs", scanned("spiritualsongs00darb", "darby-songs", "London 1883, archive.org spiritualsongs00darb", verse=True))


# What the reader is told on an author's page.
AUTHORS = {"T. Austin-Sparks": SHARE}


def entries():
    for each in (schaff, creeds_and_confessions, simpson, murray, guyon, penn_lewis, mcdonough, austin_sparks, taylor, fenelon, lawrence, molinos, kempis, law, darby, mackintosh, muller, govett, pember):
        yield from each()


# The packs besides "writers", each with a file of its own that holds its entries().
PACKS = ("preachers", "reformers", "evangelists", "puritans", "medieval", "orthodox")


def pack_entries(pack):
    return entries() if pack == "writers" else importlib.import_module(pack).entries()


def works(src, pack="writers"):
    for e in pack_entries(pack):
        yield work(e, src)
    if pack == "writers":
        yield from barber()
