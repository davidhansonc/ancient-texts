#!/usr/bin/env python3
"""
Manuscript readings for the world-religions pack, as footnotes in the finished wrr.db.

    python world_readings.py wrr.db --bilara bilara-data [--quran word-index.json]

  Pali Canon, Chinese Agamas  the variants of SuttaCentral's bilara-data (CC0)
  Qur'an                      where the other transmitted readings (Shubah, Warsh, Qalun, al-Bazzi, al-Duri, al-Susi) differ from
                              Hafs, from quran-ws/quran-text (CC BY 4.0)
  Book of Mormon              where the printer's manuscript and the first edition, both in the pack, differ from the current text
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sqlite3
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apparatus import add        # noqa: E402

PALI = "SuttaCentral's variant readings"
EDITIONS = {
    "bj": "Sinhala", "sya-all": "Thai", "sya1ed": "Thai, 1st ed.", "sya2ed": "Thai, 2nd ed.", "sya1": "Thai 1", "sya2": "Thai 2",
    "km": "Cambodian", "mr": "Burmese", "pts1ed": "PTS, 1st ed.", "pts2ed": "PTS, 2nd ed.", "pts-vp-pli1": "PTS",
    "pts-vp-pli2": "PTS 2", "pts-vp-pli1-2": "PTS 1–2", "si": "Sinhala", "csp1ed": "Chaṭṭha Saṅgāyana, 1st ed.",
    "csp2ed": "Chaṭṭha Saṅgāyana, 2nd ed.", "katthaci": "in some places", "aṭṭha.": "commentary", "ṭīkā": "subcommentary", "cck": "Thai (Chulachomklao)", "maku": "Thai (Mahamakut)",
    "宋": "Song", "元": "Yuan", "明": "Ming", "聖": "Shōsōin", "大": "Taishō", "cbeta": "CBETA", "yinshun": "Yinshun"}
READERS = {"shubah": "Shubah", "warsh": "Warsh", "qalun": "Qalun", "bazzi": "al-Bazzi", "duri": "al-Duri", "susi": "al-Susi"}


def named(text: str) -> list[str]:
    """"virato → paṭivirato (katthaci) | a → b (bj, km)" as lines "virato] paṭivirato in some places"."""
    def names(m):
        parts = [x.strip() for x in m[1].split(",")]
        return f"({', '.join(EDITIONS[x] for x in parts)})" if all(x in EDITIONS for x in parts) else m[0]
    out = []
    for part in text.split(" | "):
        part = re.sub(r"\(([^()]*)\)", names, part.strip())
        if part:
            out.append(re.sub(r"\s*→\s*", "] ", part, count=1))
    return out


def bilara(con, folder: Path, count: Counter):
    variants = {p.name.split("_variant")[0]: p for p in (folder / "variant").rglob("*.json")}
    for book, uid, version, language in con.execute(
            "SELECT b.id, b.ref, v.id, v.language FROM books b JOIN works w ON w.id = b.work_id JOIN versions v ON v.work_id = w.id AND v.kind = 'original' "
            "WHERE w.key LIKE 'pli.%' OR w.key LIKE 'lzh.%' ORDER BY b.id").fetchall():
        p = variants.get(uid)
        if not p:
            continue
        refs = {r for r, in con.execute("SELECT ref FROM passages WHERE book_id = ? AND version_id = ?", (book, version))}
        root = next((folder / "root").rglob(f"{uid}_root-*.json"))
        here, notes, data = None, defaultdict(list), json.loads(p.read_text(encoding="utf-8"))
        for seg in json.loads(root.read_text(encoding="utf-8")):
            ref = seg.split(":", 1)[1] if ":" in seg else seg
            here = seg if seg in refs else ref if ref in refs else here
            if (v := data.get(seg, "").strip()) and here:
                notes[here] += named(v)
            elif v:
                count["lost"] += 1
        for ref, lines in notes.items():
            count["pali and chinese"] += len(lines)
            yield book, ref, f"var-{language}", PALI, "\n".join(lines)


WASLA = re.compile("(?:[\u0671\u0870-\u0882]|\u0627[\u064b-\u0652]?(?=\u06ec))[\u064b-\u0652\u06ec]*")
VOWELS = "\u064e\u064f\u0650"


def sound(w: str) -> str:
    """
    A word of the Qur'an without what each printed edition writes in its own way and without what is only pronunciation:
    hamza, imala, the assimilation between words, the long -humu. What is left differs only where the word does.
    """
    w = unicodedata.normalize("NFD", WASLA.sub("\u0627", w)).replace("\u0671", "\u0627")
    for mark, plain in zip("\u08f0\u08f1\u08f2\u0657\u065e\u0656", "\u064b\u064c\u064d\u064b\u064c\u064d"):
        w = w.replace(mark, plain)
    w = re.sub("[^\u0621-\u063a\u0641-\u0651\u0670\u06cc\u06d2]", "", w)
    w = re.sub("[\u0649\u064a\u06cc\u06d2]\u064e?\u0670", "\u0627", w)
    w = re.sub("[\u0649\u06d2\u06cc]", "\u064a", w).replace("\u0670", "\u0627").replace("\u0621", "")
    w = re.sub("([\u064b-\u0650])\u0651", "\u0651\\1", w)
    w = re.sub("^([\u0621-\u064a])\u0651", "\\1", w)
    w = re.sub("\u0644\u0651\u064e?", "\u0644", w)
    w = re.sub("([\u064b-\u064d])([\u0627\u064a])$", "\\2\\1", w)
    w = re.sub("([\u0647\u0643\u062a])([\u064f\u0650]?)\u0645[\u064f\u0650]$", "\\1\\2\u0645", w)
    w = re.sub("\u064e(?=\u0627)|\u0650(?=\u064a)|\u064f(?=\u0648)", "", w)
    return re.sub("\u0627+", "\u0627", w)


def differs(a: str, b: str) -> bool:
    a, b = sound(a), sound(b)
    if a == b:
        return False
    if a.rstrip(VOWELS) == b.rstrip(VOWELS) and (a[-1:] not in VOWELS or b[-1:] not in VOWELS):
        return False                                     # a last vowel that is only not written
    vowel = re.compile("\u0627([\u064e-\u0650]?)")
    if vowel.sub("\u0627", a) == vowel.sub("\u0627", b):     # so with the vowel of a first alif
        return any(x and y and x != y for x, y in zip(vowel.findall(a), vowel.findall(b)))
    return True


def quran(con, path: Path, count: Counter):
    books = {r: b for b, r in con.execute("SELECT b.id, b.ref FROM books b JOIN works w ON w.id = b.work_id WHERE w.key = 'quran'")}
    notes, last = defaultdict(list), {}
    for w in json.loads(path.read_text(encoding="utf-8"))["words"]:
        surah, forms = str(w["surah"]), w["forms"]
        ayah = (w.get("hafs") or {}).get("ayah") or last.get(surah)
        last[surah] = ayah
        if not ayah or surah not in books:
            continue
        lemma, by = forms.get("hafs"), {}
        for k, form in forms.items():
            if k != "hafs" and (not lemma or differs(lemma, form)):
                by.setdefault(sound(form), (form, []))[1].append(READERS[k])
        said = [f"{form} {', '.join(who)}" for form, who in by.values()]
        missing = [name for k, name in READERS.items() if k not in forms]
        if lemma and missing:
            said.append(f"omitted {', '.join(missing)}")
        if said:
            notes[surah, str(ayah)].append(f"{lemma or '(not in Hafs)'}] {'; '.join(said)}")
    for (surah, ayah), lines in notes.items():
        count["quran"] += len(lines)
        yield books[surah], ayah, "var-ar", "Other transmitted readings, quran.ws", "\n".join(lines)


def mormon(con, count: Counter):
    fold = lambda w: re.sub(r"[^\w]", "", w.lower().replace("&", "and"))
    for work, in con.execute("SELECT id FROM works WHERE key LIKE 'bom.%' ORDER BY id").fetchall():
        v = dict(con.execute("SELECT key, id FROM versions WHERE work_id = ?", (work,)))
        early = [(v[k], name) for k, name in (("en-ms1829", "printer's manuscript"), ("en-1830", "1830 edition")) if k in v]
        if "en" not in v or not early:
            continue
        text = lambda version: {(b, r.split(" (")[0]): t for b, r, t in con.execute(
            "SELECT p.book_id, p.ref, p.text FROM passages p WHERE p.version_id = ? ORDER BY p.id", (version,))}
        now, others = text(v["en"]), [(text(x), name) for x, name in early]
        for (book, ref), t in now.items():
            base, found = t.split(), defaultdict(list)
            a = [fold(w) for w in base]
            for verses, name in others:
                ws = verses.get((book, ref), "").split()
                if not ws:
                    continue
                for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, [fold(w) for w in ws], autojunk=False).get_opcodes():
                    if op != "equal" and "".join(a[i0:i1]) != "".join(fold(w) for w in ws[j0:j1]):
                        found[(i0, i1, " ".join(ws[j0:j1]).strip(".,;:"))].append(name)
            clean = lambda ws: " ".join(ws).strip(".,;:")
            lines = [f"{clean(base[i0:i1]) if i1 > i0 else 'after ' + clean(base[i0 - 1:i0]) if i0 else 'at the beginning'}] "
                     f"{('added ' if i0 == i1 else '') + said if said else 'omitted'} ({', '.join(names)})"
                     for (i0, i1, said), names in sorted(found.items())]
            if lines:
                count["book of mormon"] += len(lines)
                yield book, ref, "var-en", "Printer's manuscript (1829–30) and first edition (1830)", "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("db", type=Path)
    ap.add_argument("--bilara", type=Path, required=True)
    ap.add_argument("--quran", type=Path)
    a = ap.parse_args(argv)
    con = sqlite3.connect(a.db)
    con.execute("PRAGMA synchronous=OFF")
    count = Counter()
    rows = list(bilara(con, a.bilara, count)) + (list(quran(con, a.quran, count)) if a.quran else []) + list(mormon(con, count))
    add(con, rows)
    con.commit()
    print(json.dumps({"notes": len(rows), **count}))


if __name__ == "__main__":
    main()
