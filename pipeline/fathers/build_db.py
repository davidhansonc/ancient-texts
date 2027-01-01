#!/usr/bin/env python3
"""
Build the Church Fathers pack: the Latin and Greek Fathers the other packs do not have, with English beside them.

    python build_db.py --sources SRC --out dist/fathers-pack.db [--report dist/report.json] [--list works.txt]

SRC is the folder fetch.sh fills. Sources, best text first where two have the same work:
  irenaeus-lat.tsv (data/)   the old Latin Irenaeus, cut out of PG 7 by irenaeus.py
  nestorius-*.tsv (data/)    Nestorius in Syriac, Greek and Latin, see nestorius.py
  csel.db, pta.db            Vienna edition and Patristic Text Archive, built by Greek Reader's pipeline
  patristic-sources          Migne's Patrologia Latina from Corpus Corporum
  migne-greek                Migne's Patrologia Graeca, OCR mended by corrections.py
  missing-volumes.txt.xz     (data/) works from the volumes that set lacks, see missing_volumes.py
  greek-pack.db, latin-pack.db  the Greek and Latin packs, for the works whose English is only here
  fathers.sqlite             the English: ANF, NPNF and older public-domain translations
"""
import argparse
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "packs")]

import catalogue as C                                            # noqa: E402
import migne_greek                                               # noqa: E402
import migne_latin                                               # noqa: E402
import missing_volumes                                           # noqa: E402
import nestorius                                                 # noqa: E402
from convert_cts import INDEXES, SCHEMA, SCHEMA_VERSION, fold    # noqa: E402
from english import English                                      # noqa: E402
from english_map import BORROWED, ENGLISH, ENGLISH_AUTHORS, ENGLISH_SKIP, FILL, SCHEMES, UNNUMBERED    # noqa: E402
from model import Book, Passage, Work, attach, cut_long_books, number_refs, split_long    # noqa: E402


def numbers_in(ref):
    return tuple(int(x) for x in re.findall(r"\d+", ref.split(" (")[0]))


def from_cts(path, names, skip, tag, label, source, license_):
    """Works of a database built by Greek Reader's pipeline."""
    db = sqlite3.connect(path)
    for wid, author, tlg, urn, title, native in db.execute(
            "SELECT w.id, a.name_eng, a.tlg_id, w.urn, w.title_eng, w.title_grc FROM works w "
            "JOIN authors a ON a.id = w.author_id ORDER BY a.sort_key, w.sort_key"):
        short = ".".join(urn.split(":")[-1].split(".")[:2])
        name = names.get(tlg, names.get(author, author))
        if name is None or short in skip:
            continue
        books = []
        for bid, ref, blabel in db.execute("SELECT id, ref, label FROM books WHERE work_id = ? ORDER BY ord", (wid,)):
            passages = []
            for pref, text in db.execute("SELECT ref, text FROM passages WHERE book_id = ? ORDER BY ord", (bid,)):
                for piece in split_long(text):
                    passages.append(Passage(pref, piece, numbers_in(pref)))
            if passages:
                n = numbers_in(ref or "")
                books.append(Book(ref or "", blabel or "", number_refs(passages), n[:1]))
        if books:
            if len(books) == 1:
                books[0].ref = ""
            language = "lat" if re.search(r"-lat\d*$", urn) else "grc"
            yield Work(f"fathers.{tag}.{short}", name, (title or native or short).strip(), language, label, source, license_, books=books)


def irenaeus():
    """Against Heresies: the complete old Latin, with the Greek that others quote as footnotes."""
    books = {}
    for line in open(HERE / "data" / "irenaeus-lat.tsv", encoding="utf-8"):
        b, c, s, text = line.rstrip("\n").split("\t")
        text = re.sub(r"^PRÆFATIO\. ", "", text)
        ref = f"{c}.{s}" if c != "0" else f"pr.{s}"
        books.setdefault(b, []).extend(Passage(ref, t, (int(c), int(s))) for t in split_long(text))
    notes = []
    for line in open(HERE / "data" / "irenaeus-grc.tsv", encoding="utf-8"):
        b, c, s, source, text = line.rstrip("\n").split("\t")
        notes.append((b, f"{c}.{s}" if c != "0" else f"pr.{s}", "grc", source or "Migne, PG 7", text))
    return Work("fathers.irenaeus.adversus-haereses", "Irenaeus of Lyons", "Adversus haereses (Against Heresies)", "lat",
                "Latin · Migne", "Migne, Patrologia Graeca 7, page transcriptions by Fabio3rs (BibliothecaPatristica)", "CC0",
                "Irenaeus wrote in Greek, but the work is complete only in this old Latin translation. Where others quote "
                "the Greek (nearly all of book 1, pieces of the rest), it is a footnote: tap [Gr] after a section.",
                [Book(b, f"Liber {b}", number_refs(p), (int(b),)) for b, p in books.items()], notes=notes)


def pack_books(db, urn, number=None, label=""):
    """(books, source) of a work of the Greek or Latin pack, or one book numbered as told."""
    row = db.execute("SELECT w.id, v.id, v.source FROM works w JOIN versions v ON v.work_id = w.id "
                     "WHERE w.key LIKE ? AND v.kind = 'original'", (f"%{urn}.%",)).fetchone()
    if not row:
        raise SystemExit(f"not in the pack: {urn}")
    books = []
    for bid, ref, blabel in db.execute("SELECT id, ref, label FROM books WHERE work_id = ? ORDER BY ord", (row[0],)).fetchall():
        passages = number_refs([Passage(r.split(" (")[0], t, numbers_in(r)) for r, t in db.execute(
            "SELECT ref, text FROM passages WHERE book_id = ? AND version_id = ? ORDER BY ord", (bid, row[1]))])
        books.append(Book(ref or "", blabel or "", passages, numbers_in(ref or "")[:1]) if number is None
                     else Book(str(number), label, passages, (number,)))
    return books, row[2]


def letters_apart(books):
    """A one-book collection of letters ("2 (3)") as one book for each letter."""
    out = {}
    for b in books:
        for p in b.passages:
            out.setdefault(p.nums[0], []).append(Passage(str(p.nums[1]) if len(p.nums) > 1 else p.ref, p.text, p.nums[1:]))
    return [Book(str(n), f"Epistula {n}", number_refs(ps), (n,)) for n, ps in out.items()]


def borrowed(greek, latin):
    """Works whose original is in the Greek or the Latin pack, repeated here so that their English stands beside them."""
    greek, latin = sqlite3.connect(greek), sqlite3.connect(latin)
    for key, author, title, parts in BORROWED:
        is_latin = parts[0][0].startswith("stoa")
        books, source = [], ""
        for urn, number, label in parts:
            found, source = pack_books(latin if is_latin else greek, urn, number, label)
            books += found
        if key == "basil-epistulae":
            books = letters_apart(books)
        if len(books) == 1:
            books[0].ref = ""
        prefix = "greek" if f"fathers.greek.{key}" in ENGLISH else "edited"
        yield Work(f"fathers.{prefix}.{key}", author, title, "lat" if is_latin else "grc", "Latin" if is_latin else "Greek", source,
                   "CC BY-SA 4.0", books=books)


def add_english(work, names, english):
    """Line an English translation up with the work, book by book."""
    paragraphs = []
    for name in names:
        scheme = SCHEMES.get(name)
        chapters = english.renumbered(name, scheme) if scheme is not None else {}
        part = names.index(name) + 1 if not isinstance(scheme, int) else None
        for b, c, s, t in english.paragraphs(name):
            if scheme == "oxford" and c not in chapters:
                continue
            paragraphs.append((b if b is not None else (part if len(names) > 1 else None), chapters.get(c, c), s, t))
        if "@" not in name:                                     # the other version is still wanted
            english.used.add(name.split("#")[0])
    covered = {}
    for i, b in enumerate(work.books):
        for n in b.numbers:
            covered.setdefault(n, i)
    if len(work.books) == 1:
        groups = {0: [(tuple(x for x in (b, c, s) if x is not None), t) for b, c, s, t in paragraphs]}
    else:
        by_book = sum(b in covered for b, *_ in paragraphs)
        by_chapter = sum(c in covered for _, c, *_ in paragraphs)
        if by_book == 0 and by_chapter < len(paragraphs) / 2:
            by_chapter = 0
        sections = [s for *_, s, _ in paragraphs if s is not None]
        if not by_book and not by_chapter and sections == sorted(sections) and len(set(sections) & set(covered)) > 0.6 * len(covered):
            paragraphs = [(None, s, None, t) for *_, s, t in paragraphs]       # the original's books are the English sections
            by_chapter = len(sections)
        if work.key in UNNUMBERED:
            by_book = by_chapter = 0
        groups, extra, current, last = {}, {}, 0, None
        if by_book or by_chapter:
            for b, c, s, t in paragraphs:
                number, nums = (b, (c, s)) if by_book >= by_chapter else (c, (s,))
                nums = tuple(x for x in nums if x is not None)
                if number is None or (number == 0 and 0 not in covered):     # introductions, prologues
                    groups.setdefault(current, []).append((nums, t))
                elif number in covered:
                    current = covered[number]
                    if number != last and len(work.books[current].numbers) > 1:
                        t = f"[{number}.] {t}"                  # the original's own numbers are lost here
                    last = number
                    groups.setdefault(current, []).append((nums, t))
                else:
                    extra.setdefault(number, []).append((nums, t))
        else:                                                   # no shared numbers: by length over the whole work
            whole = [Passage(p.ref, p.text, b.numbers + tuple(p.nums), p.english) for b in work.books for p in b.passages]
            attach(whole, [(tuple(x for x in (b, c, s) if x is not None), t) for b, c, s, t in paragraphs])
        for number, items in sorted(extra.items()):
            word = re.sub(r"[\d–. ].*$", "", next((b.label for b in work.books if b.numbers), "")) or "Part"
            work.books.append(Book(f"{number}", f"{word} {number} (English only)",
                                   number_refs([Passage(".".join(map(str, n)) or "1", "", n, [t]) for n, t in items]), (number,)))
    fixed = total = 0
    for i, items in groups.items():
        share = attach(work.books[i].passages, items)
        fixed += share * len(items)
        total += len(items)
    title = english.works[re.split("[#@]", names[0])[0]][2]
    work.english = (f"English · {series_of(names[0])}", f"{title}", round(fixed / total, 2) if total else 0.0)


def series_of(name):
    volume = name.split(":")[0]
    m = re.match(r"(anf|npnf1|npnf2)(\d\d)$", volume)
    if m:
        return f"{'ANF' if m[1] == 'anf' else 'NPNF ' + m[1][-1] + '.'}{' ' if m[1] == 'anf' else ''}{int(m[2])}"
    return {"pearse11": "Robinson 1920", "pearse12": "Lewis 1911", "pearse13": "Ferrar 1920", "pearse14": "Gifford 1903",
            "pearse15": "Lee 1843", "pearse16": "Payne Smith 1859", "pearse17": "Pusey and Randell 1874–85",
            "pearse18": "Mitchell 1912–21", "pearse19": "Library of the Fathers 1881", "pearse20": "Vassall-Phillips 1917",
            "pearse21": "Budge 1894", "pearse22": "Brooks 1915–20", "pearse23": "Barnes 1895", "pearse01": "Crafer 1919",
            "pearse02": "Freese 1920", "pearse07": "Burkitt 1906", "pearse09": "Phillips 1876",
            "web01": "Library of the Fathers 1844–50"}.get(volume, volume)


def english_only(english):
    """Translations whose original is in another pack, in a language the packs do not have, or lost."""
    for name, (_, author, title) in english.works.items():
        volume = name.split(":")[0]
        if name in english.used or volume in ENGLISH_SKIP or name in ENGLISH_SKIP:
            continue
        items = english.paragraphs(name)
        if not items:
            continue
        books, single = {}, all(b is None for b, *_ in items)
        for b, c, s, t in items:
            nums = tuple(x for x in (c, s) if x is not None)
            books.setdefault(b, []).extend(Passage(".".join(map(str, nums)) or "1", p, nums) for p in split_long(t))
        yield Work(f"fathers.en.{name.replace(':', '.')[:110]}", ENGLISH_AUTHORS.get(author, author or "Anonymous"), title, "en",
                   f"English · {series_of(name)}", series_of(name), "Public domain",
                   books=[Book("" if single else str(b or "pr"), "" if single else (f"Book {b}" if b else "Preface"), number_refs(p))
                          for b, p in books.items()])


# Footnotes to a section ("10.2") of a book. Only this pack has the table so far; the app does without it.
NOTES = """
CREATE TABLE notes (
    id INTEGER PRIMARY KEY, book_id INTEGER NOT NULL REFERENCES books(id), ref TEXT NOT NULL, ord INTEGER NOT NULL,
    language TEXT NOT NULL, source TEXT NOT NULL, text TEXT NOT NULL);
CREATE INDEX notes_book ON notes(book_id, ord);
"""


def write(works, out, versions):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    con = sqlite3.connect(out)
    con.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;")
    con.executescript(SCHEMA)
    con.executescript(NOTES)
    by_author = {}
    for w in works:
        by_author.setdefault(w.author, []).append(w)
    keys = set()
    for a_ord, author in enumerate(sorted(by_author, key=lambda a: fold(a.replace("(attributed)", "~")))):
        mine = sorted(by_author[author], key=lambda w: (w.language == "en", fold(w.title)))
        gid = con.execute("INSERT INTO groups(key, name, sort_key, work_count) VALUES (?,?,?,?)",
                          ("author." + re.sub(r"[^a-z0-9]+", "-", fold(author)).strip("-"), author, a_ord, len(mine))).lastrowid
        for w_ord, w in enumerate(mine):
            key, n = w.key, 1
            while key in keys:
                n += 1
                key = f"{w.key}-{n}"
            keys.add(key)
            info = w.info
            wid = con.execute("INSERT INTO works(group_id, key, title, info, citation, sort_key, search) VALUES (?,?,?,?,?,?,?)",
                              (gid, key, w.title, info or None, "section", w_ord,
                               fold(" ".join([w.title, author, w.title, w.english[1] if w.english else "",
                                              author.replace(" of ", " ").replace(" the ", " "), w.title])))).lastrowid
            kind = "english" if w.language == "en" else "original"
            vid = con.execute("INSERT INTO versions(work_id, key, label, language, kind, license, source, ord) VALUES (?,?,?,?,?,?,?,0)",
                              (wid, "eng.1" if kind == "english" else w.language, w.label, w.language, kind, w.license, w.source)).lastrowid
            eid = None
            if w.english:
                eid = con.execute("INSERT INTO versions(work_id, key, label, language, kind, license, source, ord) "
                                  "VALUES (?,'eng.1',?,'en','english','Public domain',?,1)",
                                  (wid, w.english[0], w.english[1])).lastrowid
            books = cut_long_books(w.books)
            for b_ord, b in enumerate(books):
                bid = con.execute("INSERT INTO books(work_id, ref, label, ord) VALUES (?,?,?,?)",
                                  (wid, b.ref or None, b.label or w.title, b_ord)).lastrowid
                con.executemany("INSERT INTO passages(book_id, version_id, ref, ord, text) VALUES (?,?,?,?,?)",
                                [(bid, vid, p.ref, i, p.text) for i, p in enumerate(b.passages) if p.text])
                found = {p.ref.split(" (")[0] for p in b.passages}
                con.executemany("INSERT INTO notes(book_id, ref, ord, language, source, text) VALUES (?,?,?,?,?,?)",
                                [(bid, *n[1:2], i, *n[2:]) for i, n in enumerate(w.notes)
                                 if n[0] == b.ref.split("-part")[0] and n[1] in found])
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
        "corpus_versions": versions, "source_built_at": "", "pack": "fathers"}.items())
    con.commit()
    con.execute("VACUUM")
    con.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sources", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    a = ap.parse_args(argv)
    src, t0 = a.sources, time.time()
    english = English(src / "fathers.sqlite")

    def lengths_of(key):
        """English length of each homily, to find where homilies begin in a file that runs several together."""
        names = ENGLISH.get(key)
        if not names or len(names) > 1:
            return {}
        out = {}
        for b, c, _, t in english.paragraphs(names[0]):
            n = b if b is not None else c
            if n:
                out[n] = out.get(n, 0) + len(t)
        return out

    works = [irenaeus(), *nestorius.works()]
    works += from_cts(src / "csel.db", C.CSEL_AUTHORS, C.CSEL_SKIP, "csel", "Latin · CSEL",
                      "Corpus Scriptorum Ecclesiasticorum Latinorum, digital text of Open Greek and Latin (Leipzig)", "CC BY-SA 4.0")
    works += from_cts(src / "pta.db", C.PTA_AUTHORS, set(), "pta", "Greek · PTA",
                      "Patristic Text Archive (Berlin-Brandenburg Academy)", "CC BY 4.0 / CC BY-SA 4.0")
    works += borrowed(src / "greek-pack.db", src / "latin-pack.db")
    works += migne_latin.works(src / "patristic-sources", C.LATIN_AUTHORS, C.LATIN_SKIP, C.LATIN_MERGE)
    works += migne_greek.works(src / "migne-greek", C.GREEK_VOLUMES, C.greek_author, C.GREEK_SKIP, lengths_of)
    works += missing_volumes.works()
    originals = len(works)
    pack = sqlite3.connect(src / "greek-pack.db")
    for w in works:
        for urn, number, label in FILL.get(w.key, []):
            w.books += pack_books(pack, urn, number, label)[0]
        if w.key in FILL:
            w.books.sort(key=lambda b: b.numbers or (0,))
    unmatched = set(ENGLISH)
    for w in works:
        names = ENGLISH.get(w.key)
        unmatched.discard(w.key)
        if names:
            add_english(w, names, english)
    works += english_only(english)
    write(works, a.out, (src / "VERSIONS").read_text().strip() if (src / "VERSIONS").exists() else "")
    report = {
        "works": len(works), "originals": originals, "with_english": sum(bool(w.english) for w in works),
        "authors": len({w.author for w in works}), "seconds": round(time.time() - t0), "size_mb": round(a.out.stat().st_size / 1e6),
        "unmatched_english_keys": sorted(unmatched),
        "list": [[w.author, w.title, w.language, w.key, len(w.books), w.size(), w.english[2] if w.english else None] for w in works],
    }
    if a.report:
        a.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in report.items() if k != "list"})


if __name__ == "__main__":
    main()
