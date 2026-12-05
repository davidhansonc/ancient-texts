"""Cuneiform tablets from the Cuneiform Digital Library Initiative bulk dump (github.com/cdli-gh/data)."""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from sources import cuneify
from db import ENGLISH, ORIGINAL, Writer
from sources.atf import parse_body

LICENSE = "CC0 1.0 (CDLI data)"
SOURCE = "https://cdli.mpiwg-berlin.mpg.de/artifacts/"
SKIP_LANGS = {"qpc", "qpe"}   # undeciphered proto-cuneiform and proto-Elamite (numbers and signs only)

LANG_NAMES = {
    "sux": "Sumerian", "akk": "Akkadian", "elx": "Elamite", "xhu": "Hurrian", "xur": "Urartian",
    "uga": "Ugaritic", "hit": "Hittite", "peo": "Old Persian", "qeb": "Eblaite", "nlc": "Akkadian",
    "qcu": "Undetermined", "arc": "Aramaic",
}
LANG_ORDER = ["Sumerian", "Akkadian", "Eblaite", "Elamite", "Hurrian", "Urartian", "Hittite", "Ugaritic",
              "Old Persian", "Aramaic", "Undetermined"]


def period_key(p: str) -> int:
    m = re.search(r"ca\.\s*(\d+)", p or "")
    return -int(m.group(1)) if m else 10_000


def read_catalogue(path: Path) -> dict[str, dict]:
    csv.field_size_limit(sys.maxsize)
    cat = {}
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            tid = row.get("id_text") or ""
            if tid.isdigit():
                cat["P" + tid.zfill(6)] = row
    return cat


def read_atf(path: Path):
    """Yield (P-number, designation, lang code, body lines)."""
    pid = desig = lang = None
    body: list[str] = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("&P"):
                if pid:
                    yield pid, desig, lang, body
                head = line[1:].strip()
                pid, _, desig = head.partition("=")
                pid, desig, lang, body = pid.strip(), desig.strip(), None, []
                continue
            if pid is None:
                continue
            m = re.match(r"#atf:\s*lang\s+(\S+)", line)
            if m:
                lang = re.sub(r"[^a-z]", "", m.group(1).lower())[:3]
                continue
            body.append(line)
    if pid:
        yield pid, desig, lang, body


def load(w: Writer, corpora: Path, skip: set[str], limit: int | None = None):
    root = corpora / "cdli"
    atf, catf = root / "cdliatf_unblocked.atf", root / "cdli_cat.csv"
    if not atf.exists():
        print("  missing cdli")
        return
    cat = read_catalogue(catf) if catf.exists() else {}
    items = []
    for pid, desig, lang, body in read_atf(atf):
        if pid in skip or (lang or "") in SKIP_LANGS:
            continue
        row = cat.get(pid, {})
        lname = LANG_NAMES.get(lang or "", None) or (row.get("language") or "Undetermined").split(";")[0].strip().title()
        if lname.lower() in ("undetermined", "uncertain", "") and lang in SKIP_LANGS:
            continue
        period = (row.get("period") or "Unknown period").strip() or "Unknown period"
        genre = (row.get("genre") or "Other").strip() or "Other"
        items.append((LANG_ORDER.index(lname) if lname in LANG_ORDER else 99, lname, period_key(period),
                      period, genre, pid, desig, lang, body, row))
        if limit and len(items) >= limit:
            break
    items.sort(key=lambda x: x[:5] + (x[5],))
    for _, lname, _, period, genre, pid, desig, lang, body, row in items:
        tab = parse_body(body)
        if not tab.lines:
            continue
        gid = w.group(("Cuneiform", "CDLI tablets", lname, period, genre))
        info = "; ".join(x for x in (row.get("provenience"), row.get("museum_no"), row.get("primary_publication"),
                                     row.get("subgenre")) if x)
        title = f"{desig} ({pid})" if desig else pid
        work = w.work(gid, f"cdli.{pid}", title, info=info or None, citation="line")
        code = lang or "akk"
        cuneify.add_signs(w, work, tab.lines, code, SOURCE + pid, "cdli", corpora, None, title)
        vid = w.version(work, "atf", f"{lname} · transliteration (CDLI)", code, ORIGINAL,
                        license=LICENSE, source=SOURCE + pid)
        for ref, text in tab.lines:
            w.passage(work, vid, None, title, ref, text, "cdli")
        if tab.tr:
            evid = w.version(work, "en", "English · CDLI translation", "en", ENGLISH, license=LICENSE,
                             source=SOURCE + pid)
            for ref, text in tab.lines:
                if ref in tab.tr:
                    w.passage(work, evid, None, title, ref, " ".join(tab.tr[ref]), "cdli")
