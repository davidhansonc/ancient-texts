"""Syriac Peshitta Old Testament from ETCBC/peshitta (plain text, CC BY-NC 4.0)."""
from __future__ import annotations

import re
from pathlib import Path

import bible
from db import ANCIENT, Writer
from sources.usfm import add_verse

LICENSE = "CC BY-NC 4.0"
SOURCE = "https://github.com/ETCBC/peshitta"


def parse(text: str):
    """Yield (chapter, verse, text). Verses can wrap onto following lines."""
    chapter = None
    verse = None
    buf: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"Chapter\s+(\d+)$", line)
        if m:
            if verse:
                yield chapter, verse, " ".join(buf)
            chapter, verse, buf = m.group(1), None, []
            continue
        m = re.match(r"(\d+)\s+(.*)$", line)
        if m and chapter:
            if verse:
                yield chapter, verse, " ".join(buf)
            verse, buf = m.group(1), [m.group(2)]
        elif verse:
            buf.append(line)
    if verse:
        yield chapter, verse, " ".join(buf)


def load(w: Writer, corpora: Path, only: set[str] | None = None):
    root = corpora / "peshitta" / "plain"
    versions = sorted(p for p in root.iterdir() if p.is_dir()) if root.exists() else []
    if not versions:
        print("  missing peshitta")
        return
    folder = versions[-1]
    for f in sorted(folder.glob("*.txt")):
        book_id = bible.PESHITTA_TO_ID.get(f.stem)
        if not book_id or (only and book_id not in only):
            continue
        for ch, v, t in parse(f.read_text(encoding="utf-8")):
            add_verse(w, book_id, "peshitta", "Syriac · Peshitta", "syc", ANCIENT, LICENSE, SOURCE, ch, v, t)
