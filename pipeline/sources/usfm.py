"""Bibles from ebible.org (USFM zips): Hebrew (WLC), Greek (LXX), Latin (Vulgate) and English."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

import bible
from db import ANCIENT, ENGLISH, ORIGINAL, Writer

# id on ebible.org -> (version key, label, language, kind, license, LXX psalm numbering?)
EBIBLE = {
    "hboWLC": ("wlc", "Hebrew · Westminster Leningrad Codex", "hbo", ORIGINAL, "Public Domain", False),
    "grclxx": ("lxx", "Greek · Septuagint (Rahlfs 1935)", "grc", ANCIENT, "Public Domain", True),
    "latVUC": ("vulgate", "Latin · Clementine Vulgate", "lat", ANCIENT, "Public Domain", True),
    "engjps": ("jps1917", "English · JPS 1917 (from the Hebrew)", "en", ENGLISH, "Public Domain", False),
    "eng-Brenton": ("brenton", "English · Brenton 1851 (from the Septuagint)", "en", ENGLISH, "Public Domain", True),
    "engDRA": ("douay", "English · Douay-Rheims (from the Vulgate)", "en", ENGLISH, "Public Domain", True),
    "engoke": ("onkelos-en", "English · Etheridge 1862 (Targum Onkelos)", "en", ENGLISH, "Public Domain", False),
}

# Books the Greek editions name or divide differently: (ebible id, book) -> function(chapter) -> (book, chapter)
REMAP = {
    ("grclxx", "ESG"): lambda c: ("EST", c),
    ("grclxx", "DAG"): lambda c: ("DAN", c),
    ("grclxx", "2ES"): lambda c: ("EZR", c),          # Esdras B 1-10 = Ezra (Nehemiah is its own book here)
    ("eng-Brenton", "ESG"): lambda c: ("EST", c),
    ("eng-Brenton", "DAG"): lambda c: ("DAN", c),
    ("eng-Brenton", "EZR"): lambda c: ("NEH", str(int(c) - 10)) if c.isdigit() and int(c) > 10 else ("EZR", c),
}

_FOOTNOTES = re.compile(r"\\(f|x|fe)\s.*?\\\1\*", re.S)
_WORD = re.compile(r"\\\+?w\s+([^|\\]*?)(?:\|[^\\]*)?\\\+?w\*")
_MARKER = re.compile(r"\\\+?[a-z]+[0-9]*\*?")


def _clean(text: str) -> str:
    text = _FOOTNOTES.sub("", text)
    text = _WORD.sub(r"\1", text)
    text = _MARKER.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_usfm(text: str):
    """Yield (book_id, chapter, verse, text) for each verse."""
    book = None
    chapter = None
    verse = None
    buf: list[str] = []

    def flush():
        if book and chapter and verse and buf:
            t = _clean(" ".join(buf))
            if t:
                yield book, chapter, verse, t

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"\\id\s+(\S+)", line)
        if m:
            yield from flush()
            book, chapter, verse, buf = m.group(1).upper(), None, None, []
            continue
        m = re.match(r"\\c\s+(\S+)", line)
        if m:
            yield from flush()
            chapter, verse, buf = m.group(1), None, []
            continue
        # Lines can hold several verses: split at each \v.
        parts = re.split(r"(\\v\s+\S+)", line)
        for part in parts:
            vm = re.match(r"\\v\s+(\S+)", part)
            if vm:
                yield from flush()
                verse, buf = vm.group(1), []
            elif verse is not None:
                # Headings and titles are not verse text.
                if re.match(r"\\(s\d?|ms\d?|mt\d?|mr|r|d|h|toc\d|cl|sp)\b", part):
                    continue
                buf.append(part)
    yield from flush()


def load(w: Writer, corpora: Path, only: set[str] | None = None):
    for eid, (key, label, lang, kind, lic, lxx_psalms) in EBIBLE.items():
        z = corpora / "ebible" / f"{eid}_usfm.zip"
        if not z.exists():
            print(f"  missing {z}")
            continue
        with zipfile.ZipFile(z) as zf:
            for name in sorted(zf.namelist()):
                if not name.lower().endswith((".usfm", ".sfm")):
                    continue
                text = zf.read(name).decode("utf-8-sig", errors="replace")
                for book_id, ch, v, t in parse_usfm(text):
                    remap = REMAP.get((eid, book_id))
                    if remap:
                        book_id, ch = remap(ch)
                    if book_id not in bible.NAMES:
                        continue
                    if only and book_id not in only:
                        continue
                    if lxx_psalms and book_id == "PSA" and ch.isdigit() and v.isdigit():
                        c2, v2 = bible.psalm_lxx_to_mt(int(ch), int(v))
                        ch, v = str(c2), str(v2)
                    add_verse(w, book_id, key, label, lang, kind, lic, f"https://ebible.org/Scriptures/details.php?id={eid}", ch, v, t)


def add_verse(w: Writer, book_id, vkey, label, lang, kind, lic, source, ch, v, text):
    name = bible.NAMES[book_id]
    native = next((b[2] for b in bible.TANAKH if b[0] == book_id), None)
    gid = w.group(bible.group_path(book_id), native=bible.SECTION_NATIVE)
    work = w.work(gid, bible.work_key(book_id), name, title_native=native, citation="chapter.verse")
    vid = w.version(work, vkey, label, lang, kind, license=lic, source=source)
    w.passage(work, vid, ch, f"Chapter {ch}", v, text, "bible")
