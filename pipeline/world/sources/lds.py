"""Latter-day Saint scriptures from bcbooks/scriptures-json: Book of Mormon, Doctrine and Covenants, Pearl of Great Price."""
from __future__ import annotations

import json
from pathlib import Path

from db import ORIGINAL, Writer

TOP = "Latter-day Saints"
LICENSE = "Public domain (text of the 2013 edition, without copyrighted introductions)"
SOURCE = "github.com/bcbooks/scriptures-json"


FRONT = "bom.front"       # title page and testimonies; mormon_early.py adds the 1830 and manuscript texts
PREFACE = "bom.preface"   # copyright entry and preface, only in those two


def _version(w, work, label="English (original)"):
    return w.version(work, "en", label, "en", ORIGINAL, license=LICENSE, source=SOURCE)


def slug(name: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")


def load(w: Writer, corpora: Path):
    d = corpora / "lds"
    w.group((TOP,), info={TOP: "Scriptures of the Church of Jesus Christ of Latter-day Saints (the standard works besides the Bible)."})

    bom = json.loads((d / "book-of-mormon.json").read_text())
    gid = w.group((TOP, "Book of Mormon"))
    current = "English · Current edition (2013)"
    front = w.work(gid, FRONT, "Title Page and Testimonies", citation="part.paragraph")
    vid = _version(w, front, current)
    for n, text in enumerate(bom["title_page"]["text"], 1):
        w.passage(front, vid, "title", "Title page", str(n), text, "lds")
    w.work(gid, PREFACE, "Copyright Entry and Preface", citation="part.paragraph",
           info="Printed only in the first edition (1830); they are in the printer's manuscript too.")
    for ref, t in zip(("three", "eight"), bom["testimonies"]):
        w.passage(front, vid, ref, f"Testimony of {ref.title()} Witnesses", "1",
                  t["text"] + "\n" + "\n".join(t.get("witnesses", [])), "lds")
    for b in bom["books"]:
        # The 1830 and manuscript texts (mormon_early.py) join these works.
        work = w.work(gid, f"bom.{slug(b['book'])}", b["book"], info=b.get("full_title"), citation="chapter.verse")
        vid = _version(w, work, current)
        for c in b["chapters"]:
            ch = str(c["chapter"])
            for v in c["verses"]:
                w.passage(work, vid, ch, f"Chapter {ch}", str(v["verse"]), v["text"], "lds")

    dc = json.loads((d / "doctrine-and-covenants.json").read_text())
    gid = w.group((TOP, "Doctrine and Covenants"))
    work = w.work(gid, "dc", "Doctrine and Covenants", info=dc.get("subtitle"), citation="section.verse")
    vid = _version(w, work)
    for s in dc["sections"]:
        sec = str(s["section"])
        for v in s["verses"]:
            w.passage(work, vid, sec, f"Section {sec}", str(v["verse"]), v["text"], "lds")

    pgp = json.loads((d / "pearl-of-great-price.json").read_text())
    gid = w.group((TOP, "Pearl of Great Price"))
    for b in pgp["books"]:
        work = w.work(gid, f"pgp.{slug(b['book'])}", b["book"], info=b.get("full_title"), citation="chapter.verse")
        vid = _version(w, work)
        for c in b["chapters"]:
            ch = str(c["chapter"])
            for v in c["verses"]:
                w.passage(work, vid, ch, f"Chapter {ch}", str(v["verse"]), v["text"], "lds")
