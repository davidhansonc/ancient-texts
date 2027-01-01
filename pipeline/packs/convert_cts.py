#!/usr/bin/env python3
"""
Turn a Greek Reader-style database (greek.db or latin.db: authors / works / books / passages with para, built by
the Greek Reader pipeline from CTS TEI corpora) plus its english.db (build_translations.py) into a pack in the
app's shared schema (groups / works / versions / books / passages, as ane.db and wrr.db).

    python convert_cts.py greek.db english.db --lang grc --out dist/greek-pack.db
    python convert_cts.py latin.db latin-english.db --lang lat --out dist/latin-pack.db

Mapping
  authors   -> top-level groups (key "author.<tlg/phi id>")
  works     -> works; key = the edition URN (urn:cts:greekLit:tlg0012.tlg001.perseus-grc2), the key Greek Reader
               saved reading positions and bookmarks under
  the text  -> version "grc" / "lat" (kind original)
  English   -> one version per translation (key "eng.<edition id>", kind english), each segment a passage at its
               anchor ref, so the reader lines it up beside the passage where it starts
  passages  -> ref, or "ref (n)" for the paragraphs of a long passage (para n > 0); the app's OldAppImport.ctsRef
               does the same for Greek Reader bookmarks. Keep the two in step.
  notes/*.tsv -> footnotes (table notes): manuscript readings and ancient versions of a section, see read_notes
Also builds passage_fts (FTS4) over the English, for the app's word and AI search.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE groups (id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES groups(id), key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL, name_native TEXT, info TEXT, sort_key INTEGER NOT NULL, work_count INTEGER NOT NULL DEFAULT 0);
CREATE TABLE works (id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES groups(id), key TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL, title_native TEXT, info TEXT, citation TEXT NOT NULL, sort_key INTEGER NOT NULL, search TEXT NOT NULL);
CREATE TABLE versions (id INTEGER PRIMARY KEY, work_id INTEGER NOT NULL REFERENCES works(id), key TEXT NOT NULL,
    label TEXT NOT NULL, language TEXT NOT NULL, kind TEXT NOT NULL, rtl INTEGER NOT NULL DEFAULT 0, license TEXT,
    source TEXT, ord INTEGER NOT NULL, UNIQUE (work_id, key));
CREATE TABLE books (id INTEGER PRIMARY KEY, work_id INTEGER NOT NULL REFERENCES works(id), ref TEXT,
    label TEXT NOT NULL, ord INTEGER NOT NULL);
CREATE TABLE passages (id INTEGER PRIMARY KEY, book_id INTEGER NOT NULL REFERENCES books(id),
    version_id INTEGER NOT NULL REFERENCES versions(id), ref TEXT NOT NULL, ord INTEGER NOT NULL, text TEXT NOT NULL);
CREATE TABLE notes (id INTEGER PRIMARY KEY, book_id INTEGER NOT NULL REFERENCES books(id), ref TEXT NOT NULL,
    ord INTEGER NOT NULL, language TEXT NOT NULL, source TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
"""

INDEXES = """
CREATE INDEX groups_parent ON groups(parent_id, sort_key);
CREATE INDEX works_group ON works(group_id, sort_key);
CREATE INDEX versions_work ON versions(work_id, ord);
CREATE INDEX books_work ON books(work_id, ord);
CREATE INDEX passages_book ON passages(book_id, version_id, ord);
CREATE INDEX notes_book ON notes(book_id, ord);
"""

LANG_NAME = {"grc": "Greek", "lat": "Latin"}
SOURCE_NAME = {"perseus": "Perseus", "first1k": "First1KGreek"}
SOURCE_LONG = {
    "perseus": {"grc": "Perseus Digital Library, canonical-greekLit", "lat": "Perseus Digital Library, canonical-latinLit"},
    "first1k": {"grc": "Open Greek and Latin, First1KGreek", "lat": "Open Greek and Latin"},
}
LICENSE = "CC BY-SA 4.0"
NOTES = Path(__file__).resolve().parent / "notes"


def fold(s: str) -> str:
    """Lowercase without diacritics, for title search (same as db.fold / the app's foldForSearch)."""
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.lower().replace("ς", "σ")


def cts_ref(ref: str, para: int) -> str:
    return f"{ref} ({para})" if para else ref


def work_urn(edition_urn: str) -> str:
    """urn:cts:greekLit:tlg0012.tlg001.perseus-grc2 -> urn:cts:greekLit:tlg0012.tlg001"""
    head, _, ids = edition_urn.rpartition(":")
    return f"{head}:{'.'.join(ids.split('.')[:2])}"


def read_notes(folder: Path) -> dict[str, list[tuple]]:
    """
    The footnotes in notes/*.tsv, by work key: (book, ref, language, source, text). Columns: work key (the edition's
    URN), book ('' in a work without books), ref of the section, language, source, text, with \\n for a new line.
    Language "var-<code>" is a list of manuscript readings, one "words of the text] reading WITNESSES" to a line, and
    source the edition it is from; any other is a text that quotes or translates the section, and source says whose.
    Lines that start with # are comments. A section's notes are shown in the order of the file.
    """
    out: dict[str, list[tuple]] = {}
    for f in sorted(folder.glob("*.tsv")):
        for n, line in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
            if not line.strip() or line.startswith("#"):
                continue
            cols = line.split("\t")
            if len(cols) != 6 or not all(cols[i].strip() for i in (0, 2, 3, 4, 5)):
                raise ValueError(f"{f.name}:{n}: {len(cols)} columns, or an empty one")
            work, book, ref, lang, source, text = cols
            out.setdefault(work, []).append((book, ref, lang, source, unicodedata.normalize("NFC", text.replace("\\n", "\n"))))
    return out


def convert(src: Path, english: Path | None, lang: str, out: Path) -> dict:
    t0 = time.time()
    if out.exists():
        out.unlink()
    out.parent.mkdir(parents=True, exist_ok=True)
    g = sqlite3.connect(src)
    con = sqlite3.connect(out)
    con.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;")
    con.executescript(SCHEMA)
    e = sqlite3.connect(english) if english and english.exists() else None
    stats = {"groups": 0, "works": 0, "books": 0, "passages": 0, "english_versions": 0, "english_passages": 0,
             "english_unanchored": 0, "notes": 0, "notes_unplaced": []}
    notes = read_notes(NOTES)

    # English translations by work (without edition)
    eng_by_work: dict[str, list] = {}
    if e is not None:
        for row in e.execute("SELECT id, work_urn, urn, translator, title, year, description, license, source "
                             "FROM translations ORDER BY id"):
            eng_by_work.setdefault(row[1], []).append(row)

    authors = g.execute("SELECT id, tlg_id, name_eng, name_grc FROM authors ORDER BY sort_key").fetchall()
    for a_ord, (aid, tlg, name, native) in enumerate(authors):
        works = g.execute("SELECT id, urn, title_eng, title_grc, citation, source, edition_desc FROM works "
                          "WHERE author_id = ? ORDER BY sort_key", (aid,)).fetchall()
        if not works:
            continue
        gid = con.execute("INSERT INTO groups(parent_id, key, name, name_native, info, sort_key, work_count) "
                          "VALUES (NULL,?,?,?,NULL,?,?)",
                          (f"author.{tlg}", name, native if native != name else None, a_ord, len(works))).lastrowid
        stats["groups"] += 1
        for w_ord, (wid, urn, title, title_native, citation, source, desc) in enumerate(works):
            title = title or title_native or urn.rsplit(":", 1)[-1]
            search = fold(" ".join(x for x in (title, title_native, name, native) if x))
            new_wid = con.execute(
                "INSERT INTO works(group_id, key, title, title_native, info, citation, sort_key, search) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (gid, urn, title, title_native if title_native != title else None, desc, citation, w_ord, search)).lastrowid
            stats["works"] += 1
            ed = urn.rsplit(".", 1)[-1]
            vid = con.execute(
                "INSERT INTO versions(work_id, key, label, language, kind, rtl, license, source, ord) "
                "VALUES (?,?,?,?, 'original', 0, ?, ?, 0)",
                (new_wid, lang, f"{LANG_NAME[lang]} · {SOURCE_NAME.get(source, source)} ({ed})", lang, LICENSE,
                 SOURCE_LONG.get(source, {}).get(lang, source))).lastrowid

            book_ids: dict[str, int] = {}            # book ref ('' = single) -> new id
            refs_in_book: dict[str, set] = {}
            rows = []
            for bid, bref, label, bord in g.execute(
                    "SELECT id, ref, label, ord FROM books WHERE work_id = ? ORDER BY ord", (wid,)).fetchall():
                nb = con.execute("INSERT INTO books(work_id, ref, label, ord) VALUES (?,?,?,?)",
                                 (new_wid, bref, label, bord)).lastrowid
                book_ids[bref or ""] = nb
                stats["books"] += 1
                refs = refs_in_book.setdefault(bref or "", set())
                for ref, para, pord, text in g.execute(
                        "SELECT ref, para, ord, text FROM passages WHERE book_id = ? ORDER BY ord", (bid,)):
                    r = cts_ref(ref, para)
                    refs.add(r)
                    rows.append((nb, vid, r, pord, text))
            con.executemany("INSERT INTO passages(book_id, version_id, ref, ord, text) VALUES (?,?,?,?,?)", rows)
            stats["passages"] += len(rows)

            nrows = []
            for bref, ref, nlang, nsource, text in notes.pop(urn, []):
                # a long section split into paragraphs: the app puts the mark after the last
                if ref in refs_in_book.get(bref, ()) or f"{ref} (1)" in refs_in_book.get(bref, ()):
                    nrows.append((book_ids[bref], ref, len(nrows), nlang, nsource, text))
                else:
                    stats["notes_unplaced"].append(f"{urn} {bref}.{ref}")
            con.executemany("INSERT INTO notes(book_id, ref, ord, language, source, text) VALUES (?,?,?,?,?,?)", nrows)
            stats["notes"] += len(nrows)

            for v_ord, (tid, _, turn, translator, ttitle, year, tdesc, tlicense, tsource) in enumerate(
                    eng_by_work.get(work_urn(urn), []), start=1):
                tail = turn.rsplit(".", 1)[-1]
                who = ", ".join(x for x in (translator, str(year) if year else None) if x)
                label = f"English · {translator or ttitle or tail}" + (f" ({year})" if year and translator else "")
                evid = con.execute(
                    "INSERT INTO versions(work_id, key, label, language, kind, rtl, license, source, ord) "
                    "VALUES (?,?,?, 'en', 'english', 0, ?, ?, ?)",
                    (new_wid, f"eng.{tail}", label, tlicense or LICENSE,
                     SOURCE_LONG.get(tsource, {}).get(lang, tsource) + (f" ({tdesc})" if tdesc and not who else ""),
                     v_ord)).lastrowid
                stats["english_versions"] += 1
                erows = []
                for k, bref, pref, text in e.execute(
                        "SELECT ord, book_ref, passage_ref, text FROM segments WHERE translation_id = ? ORDER BY ord", (tid,)):
                    nb = book_ids.get(bref or "")
                    if nb is None:
                        stats["english_unanchored"] += 1
                        continue
                    refs = refs_in_book.get(bref or "", set())
                    if pref not in refs and f"{pref} (1)" in refs:
                        pref = f"{pref} (1)"            # a long passage split into paragraphs
                    erows.append((nb, evid, pref, k, text))
                con.executemany("INSERT INTO passages(book_id, version_id, ref, ord, text) VALUES (?,?,?,?,?)", erows)
                stats["english_passages"] += len(erows)
        if a_ord % 100 == 0:
            con.commit()
            print(f"  {a_ord}/{len(authors)} authors", file=sys.stderr)

    space = {"grc": ":greekLit:", "lat": ":latinLit:"}[lang]
    stats["notes_unplaced"] += [f"{urn} (no such work)" for urn in notes if space in urn]
    if stats["notes_unplaced"]:
        print(f"warning: {len(stats['notes_unplaced'])} footnotes without a section: {stats['notes_unplaced'][:10]}", file=sys.stderr)

    gmeta = dict(g.execute("SELECT key, value FROM meta"))
    con.executescript(INDEXES)
    con.executescript("""
        CREATE VIRTUAL TABLE passage_fts USING fts4(content="passages", text, tokenize=unicode61 "remove_diacritics=2");
        INSERT INTO passage_fts(docid, text)
            SELECT p.id, p.text FROM passages p JOIN versions v ON v.id = p.version_id WHERE v.language = 'en';
        INSERT INTO passage_fts(passage_fts) VALUES('optimize');
    """)
    meta = {
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "schema_version": str(SCHEMA_VERSION),
        "corpus_versions": gmeta.get("corpus_versions", ""),
        "source_built_at": gmeta.get("built_at", ""),
        "pack": lang,
    }
    con.executemany("INSERT INTO meta VALUES (?,?)", meta.items())
    con.commit()
    con.execute("VACUUM")
    con.close()
    stats["seconds"] = round(time.time() - t0, 1)
    stats["size_mb"] = round(out.stat().st_size / 1e6, 1)
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path)
    ap.add_argument("english", type=Path, nargs="?")
    ap.add_argument("--lang", choices=sorted(LANG_NAME), required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    a = ap.parse_args(argv)
    stats = convert(a.src, a.english, a.lang, a.out)
    print(json.dumps(stats))
    if a.report:
        a.report.write_text(json.dumps(stats, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
