#!/usr/bin/env python3
"""
Build a pack of later Christian writers: "writers" (catalogue.py), "preachers" (preachers.py) or "reformers" (reformers.py).

    python build_db.py writers --sources SRC --out dist/writers-pack.db [--report dist/report.json]

SRC is the folder fetch.py fills.
"""
import argparse
import base64
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "fathers"), str(HERE.parent / "packs")]

import catalogue                                                 # noqa: E402
import index_originals                                           # noqa: E402
from convert_cts import INDEXES, SCHEMA, SCHEMA_VERSION, fold    # noqa: E402
from model import cut_long_books                                 # noqa: E402


# Footnotes to a section of a book, as in the Fathers pack.
NOTES = """
CREATE TABLE notes (
    id INTEGER PRIMARY KEY, book_id INTEGER NOT NULL, ref TEXT NOT NULL, ord INTEGER NOT NULL, language TEXT NOT NULL,
    source TEXT NOT NULL, text TEXT NOT NULL);
CREATE INDEX notes_book ON notes(book_id, ord);
-- Pictures that stand after a passage: PNG files as base64.
CREATE TABLE figures (
    id INTEGER PRIMARY KEY, book_id INTEGER NOT NULL, ref TEXT NOT NULL, ord INTEGER NOT NULL, caption TEXT NOT NULL, png TEXT NOT NULL);
CREATE INDEX figures_book ON figures(book_id, ord);
"""


def surname(author):
    """"A. B. Simpson" is filed under Simpson, "Thomas Aquinas" and "Madame Guyon" under Aquinas and Guyon."""
    return re.sub(r" \(.*", "", author).split(" ")[-1] + " " + author


def write(works, out, pack, versions):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    con = sqlite3.connect(out)
    con.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;" + SCHEMA + NOTES)
    by_author, keys = {}, set()
    for w in works:
        if w.key in keys:
            raise SystemExit(f"two works have the key {w.key}")
        keys.add(w.key)
        by_author.setdefault(w.author, []).append(w)
    for a_ord, author in enumerate(sorted(by_author, key=lambda a: fold(surname(a)))):
        mine = by_author[author]                                 # in the order of the catalogue
        gid = con.execute("INSERT INTO groups(key, name, info, sort_key, work_count) VALUES (?,?,?,?,?)",
                          ("author." + re.sub(r"[^a-z0-9]+", "-", fold(author)).strip("-"), author, catalogue.AUTHORS.get(author), a_ord, len(mine))).lastrowid
        for w_ord, w in enumerate(mine):
            wid = con.execute("INSERT INTO works(group_id, key, title, info, citation, sort_key, search) VALUES (?,?,?,?,?,?,?)",
                              (gid, w.key, w.title, w.info or None, "section", w_ord,
                               fold(" ".join([w.title, author, w.title, w.english[1] if w.english else "", w.title])))).lastrowid
            kind = "english" if w.language == "en" else "original"
            vid = con.execute("INSERT INTO versions(work_id, key, label, language, kind, license, source, ord) VALUES (?,?,?,?,?,?,?,0)",
                              (wid, "eng.1" if kind == "english" else w.language, w.label, w.language, kind, w.license, w.source)).lastrowid
            eid = None
            if w.english:
                eid = con.execute("INSERT INTO versions(work_id, key, label, language, kind, license, source, ord) "
                                  "VALUES (?,?,?,'en','english','Public domain',?,1)", (wid, "eng.2" if kind == "english" else "eng.1", w.english[0], w.english[1])).lastrowid
            noted = {}
            for ref, *note in w.notes:
                noted.setdefault(ref, []).append(note)
            for b_ord, b in enumerate(cut_long_books(w.books)):
                bid = con.execute("INSERT INTO books(work_id, ref, label, ord) VALUES (?,?,?,?)",
                                  (wid, b.ref or None, b.label or w.title, b_ord)).lastrowid
                con.executemany("INSERT INTO passages(book_id, version_id, ref, ord, text) VALUES (?,?,?,?,?)",
                                [(bid, vid, p.ref, i, p.text) for i, p in enumerate(b.passages) if p.text])
                here = {p.ref for p in b.passages}
                con.executemany("INSERT INTO notes(book_id, ref, ord, language, source, text) VALUES (?,?,?,?,?,?)",
                                [(bid, *n[:1], i, *n[1:]) for i, n in enumerate(noted.get(re.sub(r"-?part\d+$", "", b.ref), [])) if n[0] in here])
                for f_ord, (call, caption, file) in enumerate(catalogue.FIGURES.get(w.key, [])):
                    for ref in [p.ref for p in b.passages if re.search(call, p.text)][:1]:
                        con.execute("INSERT INTO figures(book_id, ref, ord, caption, png) VALUES (?,?,?,?,?)",
                                    (bid, ref, f_ord, caption, base64.b64encode((HERE / "data/figures" / file).read_bytes()).decode()))
                if eid:
                    con.executemany("INSERT INTO passages(book_id, version_id, ref, ord, text) VALUES (?,?,?,?,?)",
                                    [(bid, eid, p.ref, i, "\n\n".join(p.english)) for i, p in enumerate(b.passages) if p.english])
    con.executescript(INDEXES)
    con.executescript("""
        CREATE VIRTUAL TABLE passage_fts USING fts4(content="passages", text, tokenize=unicode61 "remove_diacritics=2");
        INSERT INTO passage_fts(docid, text)
            SELECT p.id, p.text FROM passages p JOIN versions v ON v.id = p.version_id WHERE v.language = 'en';
        INSERT INTO passage_fts(passage_fts) VALUES('optimize');
    """)
    con.executemany("INSERT INTO meta VALUES (?,?)", {
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "schema_version": str(SCHEMA_VERSION),
        "corpus_versions": versions, "source_built_at": "", "pack": pack}.items())
    con.commit()
    con.execute("VACUUM")
    con.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", choices=["writers", *catalogue.PACKS])
    ap.add_argument("--sources", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    a = ap.parse_args(argv)
    t0, works = time.time(), list(catalogue.works(a.sources, a.pack))
    write(works, a.out, a.pack, catalogue.VERSIONS)
    # The word index of the originals, here also for the modern languages (as in the app's data/OriginalText.kt).
    index_originals.SCRIPT.update({"fr": "lat", "de": "lat", "nl": "lat", "da": "lat", "es": "lat", "it": "lat", "cs": "lat", "ru": "cyr"})
    index_originals.SPECIAL.update({ord(a): b for a, b in {"ѣ": "е", "ѳ": "ф", "і": "и", "ѵ": "и"}.items()})     # the spelling before 1918
    index_originals.IN_WORD.update(map(ord, "ъЪ"))
    latin = index_originals.in_script
    index_originals.in_script = lambda ch, script: "а" <= ch <= "я" if script == "cyr" else latin(ch, script)
    index_originals.LANGS = tuple(index_originals.SCRIPT)
    index_originals.build(str(a.out))
    report = {
        "works": len(works), "originals": sum(w.language != "en" for w in works), "with_english": sum(bool(w.english) for w in works),
        "authors": len({w.author for w in works}), "seconds": round(time.time() - t0), "size_mb": round(a.out.stat().st_size / 1e6),
        "list": [[w.author, w.title, w.language, w.key, len(w.books), w.size(), w.english[2] if w.english else None] for w in works],
    }
    if a.report:
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in report.items() if k != "list"})


if __name__ == "__main__":
    main()
