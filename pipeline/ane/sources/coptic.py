"""Coptic texts from Coptic SCRIPTORIUM (github.com/CopticScriptorium/corpora), in Coptic script.

Reads the TreeTagger SGML files (*.tt, one tag per line): the <meta> line has the document's
metadata, <verse_n>/<translation> start a passage, and each <orig_group orig_group="..."> is one
bound group (word) of the text as written. Biblical books become Coptic versions of the Bible
works; everything else becomes its own work (one per corpus, one book per document).
"""
from __future__ import annotations

import html
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

import bible
from db import ANCIENT, ENGLISH, ORIGINAL, Writer

SOURCE = "https://github.com/CopticScriptorium/corpora"

# Not open, duplicated elsewhere, or without a license.
SKIP = {"coptic.treebank", "bohairic.treebank", "sahidica.nt", "sahidica.mark", "sahidica.1corinthians",
        "book.bartholomew"}

# Single-book editions first: they are more carefully annotated than the whole-Bible corpora,
# and a chapter already loaded from one is skipped in the others.
BIBLE_CORPORA = ["sahidic.ruth", "sahidic.jonah", "bohairic.mark", "bohairic.1corinthians", "bohairic.habakkuk",
                 "bohairic.jonah", "sahidic.ot", "bohairic.ot", "bohairic.nt"]

BOOKS = {
    # Sahidic OT (English names) and Bohairic OT (Latin names)
    "Genesis": "GEN", "Exodus": "EXO", "Leviticus": "LEV", "Numbers": "NUM", "Numeri": "NUM",
    "Deuteronomy": "DEU", "Deuteronomium": "DEU", "Joshua": "JOS", "Judges": "JDG", "Ruth": "RUT",
    "I Samuel": "1SA", "II Samuel": "2SA", "I Kings": "1KI", "II Kings": "2KI", "I Chronicles": "1CH",
    "II Chronicles": "2CH", "Esther": "EST", "Job": "JOB", "Iob": "JOB", "Psalms": "PSA", "Psalmi": "PSA",
    "Proverbs": "PRO", "Ecclesiastes": "ECC", "Song of Solomon": "SNG", "Isaiah": "ISA", "Isaias": "ISA",
    "Jeremiah": "JER", "Ieremias": "JER", "Lamentations": "LAM", "Lamentationes": "LAM", "Ezekiel": "EZK",
    "Ezechiel": "EZK", "Daniel": "DAN", "Hosea": "HOS", "Osee": "HOS", "Joel": "JOL", "Ioel": "JOL",
    "Amos": "AMO", "Obadiah": "OBA", "Abdias": "OBA", "Jonah": "JON", "Ionas": "JON", "Micah": "MIC",
    "Michaeas": "MIC", "Nahum": "NAM", "Habakkuk": "HAB", "Habacuc": "HAB", "Zephaniah": "ZEP",
    "Sophonias": "ZEP", "Haggai": "HAG", "Aggaeus": "HAG", "Zechariah": "ZEC", "Zacharias": "ZEC",
    "Malachi": "MAL", "Malachias": "MAL", "Tobit": "TOB", "Judith": "JDT", "Wisdom": "WIS", "Sirach": "SIR",
    "Baruch": "BAR", "Epistle of Jeremiah": "LJE", "Susanna": "SUS", "Bel and the Dragon": "BEL",
    "II Maccabees": "2MA", "Prayer of Manasses": "MAN",
    # New Testament
    "Matthew": "MAT", "Mark": "MRK", "Luke": "LUK", "John": "JHN", "Acts": "ACT", "Romans": "ROM",
    "I Corinthians": "1CO", "1Cor": "1CO", "II Corinthians": "2CO", "Galathians": "GAL", "Ephesians": "EPH",
    "Philippians": "PHP", "Colossians": "COL", "I Thessalonians": "1TH", "II Thessalonians": "2TH",
    "I Timothy": "1TI", "II Timothy": "2TI", "Titus": "TIT", "Philemon": "PHM", "Hebrews": "HEB",
    "James": "JAS", "I Peter": "1PE", "II Peter": "2PE", "I John": "1JN", "II John": "2JN",
    "III John": "3JN", "Jude": "JUD", "Revelation": "REV",
}
NT = ["MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH", "PHP", "COL", "1TH", "2TH", "1TI",
      "2TI", "TIT", "PHM", "HEB", "JAS", "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV"]
NT_NAMES = dict(zip(NT, ["Matthew", "Mark", "Luke", "John", "Acts", "Romans", "1 Corinthians", "2 Corinthians",
                         "Galatians", "Ephesians", "Philippians", "Colossians", "1 Thessalonians",
                         "2 Thessalonians", "1 Timothy", "2 Timothy", "Titus", "Philemon", "Hebrews", "James",
                         "1 Peter", "2 Peter", "1 John", "2 John", "3 John", "Jude", "Revelation"]))

TOP = "Coptic"
CATEGORIES = [
    ("Shenoute and Besa", lambda c: c.startswith("shenoute.") or c == "besa.letters"),
    ("Apocrypha and Nag Hammadi", lambda c: c in {"thomas.gospel", "pistis.sophia", "mysteries.john", "acts.pilate",
                                                  "dormition.john", "lament.mary"}),
    ("Monks, saints and martyrs", lambda c: c.startswith(("life.", "martyrdom.", "bohairic.life.")) or c in {
        "helias", "mercurius", "bohairic.lausiac", "apophthegmata.patrum", "pachomius.instructions",
        "johannes.canons"}),
    ("Homilies and sermons", lambda c: c.startswith(("pseudo.", "ps.")) or c in {
        "proclus.homilies", "theodosius.alexandria", "john.constantinople"}),
    ("Papyri and fragments", lambda c: c in {"doc.papyri", "magical.papyri", "lit.fragments"}),
]

TITLES = {
    "acts.pilate": "Acts of Pilate", "lament.mary": "Lament of Mary", "life.hilaria": "Life of Hilaria",
    "life.marina": "Life of Marina", "life.paul.tamma": "Life of Paul of Tamma", "doc.papyri": "Documentary papyri",
    "magical.papyri": "Magical papyri", "lit.fragments": "Literary fragments",
    "bohairic.life.shenoute": "Life of Shenoute (Bohairic)", "theodosius.alexandria": "Theodosius of Alexandria, Homilies",
    "apophthegmata.patrum": "Sayings of the Desert Fathers (Apophthegmata Patrum)", "johannes.canons": "Canons of Apa Johannes",
}

_ATTR = re.compile(r'(\w+)="([^"]*)"')
_TAG = re.compile(r"<(\w+)")


def attrs(line: str) -> dict[str, str]:
    return {k: html.unescape(v) for k, v in _ATTR.findall(line)}


def plain(s: str | None) -> str:
    s = html.unescape(re.sub(r"<[^>]*>", "", html.unescape(s or "")))
    return re.sub(r"\s+", " ", s).strip(" -")


class Seg:
    __slots__ = ("ref", "words", "translation")

    def __init__(self, ref: str):
        self.ref = ref
        self.words: list[str] = []
        self.translation: str | None = None


def parse_tt(text: str) -> tuple[dict[str, str], list[Seg]]:
    """Return the document's metadata and its passages (ref, Coptic words, English)."""
    meta: dict[str, str] = {}
    segs: list[Seg] = []
    cur: Seg | None = None
    chapter: str | None = None
    has_verses = "<verse_n" in text

    def new(ref: str) -> Seg:
        s = Seg(ref)
        segs.append(s)
        return s

    for line in text.splitlines():
        if not line.startswith("<") or line.startswith("</"):
            continue
        m = _TAG.match(line)
        if not m:
            continue
        tag = m.group(1)
        if tag == "meta" and not meta:
            meta = attrs(line)
        elif tag == "chapter_n":
            chapter = attrs(line).get("chapter_n", "").strip()
            chapter = chapter if re.search(r"\d", chapter) else None
        elif tag == "verse_n":
            a = attrs(line)
            v = a.get("verse_n", "").strip()
            if not re.search(r"\d", v):
                v = str(len(segs) + 1)
            cur = new(f"{chapter}.{v}" if chapter else v)
            if a.get("translation"):
                cur.translation = a["translation"]
        elif tag == "translation":
            t = attrs(line).get("translation")
            if cur is None or (not has_verses and (cur.words or cur.translation)):
                cur = new(str(len(segs) + 1))
            if cur.translation is None:
                cur.translation = t
        elif tag == "orig_group" or (tag == "norm_group" and "<orig_group" not in text):
            word = attrs(line).get(tag)
            if word:
                if cur is None:
                    cur = new("1")
                cur.words.append(word)
        elif tag == "gap_reason":
            if cur is not None:
                cur.words.append("[…]")
    # Files without verses or translations: one passage per ~60 words.
    if len(segs) == 1 and len(segs[0].words) > 120 and not segs[0].translation:
        words = segs[0].words
        segs = []
        for i in range(0, len(words), 60):
            s = Seg(str(i // 60 + 1))
            s.words = words[i:i + 60]
            segs.append(s)
    return meta, segs


def english(t: str | None) -> str | None:
    t = (t or "").strip()
    return t if t and t.strip(". …") else None


def documents(root: Path):
    """Yield (corpus name, file name, text) for every *.tt file, from folders and zips."""
    for d in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
        for tt_dir in sorted(d.glob("*_TT")):
            for f in sorted(tt_dir.glob("*.tt")):
                yield f.name, f.read_text("utf-8", errors="replace")
        for z in sorted(d.glob("*_TT.zip")):
            with zipfile.ZipFile(z) as zf:
                for n in sorted(zf.namelist()):
                    if n.endswith(".tt"):
                        yield Path(n).name, zf.read(n).decode("utf-8", errors="replace")


def dialect(meta: dict[str, str]) -> str:
    lang = (meta.get("languages") or meta.get("language") or "").lower()
    return "Bohairic" if "bohairic" in lang else "Sahidic"


_BIBLE_FILE = re.compile(r"^(?:\d+_|bohairic\.)?(.+?)_(\d+)\.tt$")


def bible_book(name: str) -> tuple[str, int] | None:
    m = _BIBLE_FILE.match(name)
    if not m:
        return None
    book = BOOKS.get(m.group(1).replace("_", " "))
    return (book, int(m.group(2))) if book else None


def load(w: Writer, corpora: Path, limit: int | None = None):
    root = corpora / "coptic"
    if not root.exists():
        print(f"  missing {root}")
        return
    docs: dict[str, list[tuple[str, dict, list[Seg]]]] = {}
    for name, text in documents(root):
        meta, segs = parse_tt(text)
        corpus = meta.get("corpus", "")
        if not corpus or corpus in SKIP or meta.get("redundant") == "yes" or not segs:
            continue
        docs.setdefault(corpus, []).append((name, meta, segs))
    print(f"  {sum(len(v) for v in docs.values())} documents in {len(docs)} corpora")

    # --- Bible --------------------------------------------------------------
    done: set[tuple[str, str, int]] = set()
    for corpus in BIBLE_CORPORA:
        for name, meta, segs in docs.pop(corpus, []):
            bc = bible_book(name)
            if not bc:
                print(f"  ? {corpus}/{name}")
                continue
            book, ch = bc
            dia = dialect(meta)
            key = (dia, book, ch)
            if key in done or ch == 0 and book != "LJE":
                continue
            done.add(key)
            ch = max(ch, 1)
            lic = plain(meta.get("license")) or "CC BY-SA 4.0"
            label = f"Coptic · {dia}" + (" (CoptOT)" if dia == "Sahidic" else "")
            if book in NT:
                gid = w.group((TOP, "New Testament (Bohairic)"))
                work = w.work(gid, f"coptic.nt.{book}", NT_NAMES[book], citation="chapter.verse")
                vid = w.version(work, dia.lower(), label, "cop", ORIGINAL, license=lic, source=SOURCE)
                eng = w.version(work, "web", "English · World English Bible", "en", ENGLISH,
                                license="Public Domain", source="https://ebible.org/web/")
            else:
                if book not in bible.NAMES:
                    continue
                native = next((b[2] for b in bible.TANAKH if b[0] == book), None)
                gid = w.group(bible.group_path(book), native=bible.SECTION_NATIVE)
                work = w.work(gid, bible.work_key(book), bible.NAMES[book], title_native=native,
                              citation="chapter.verse")
                vid = w.version(work, dia.lower(), label, "cop", ANCIENT, license=lic, source=SOURCE)
                eng = None   # the OT English here is Brenton, which the Bible works already have
            for s in segs:
                v = s.ref.rsplit(".", 1)[-1]
                c = ch
                if book == "PSA" and v.isdigit():
                    c, v2 = bible.psalm_lxx_to_mt(ch, int(v))
                    v = str(v2)
                w.passage(work, vid, str(c), f"Chapter {c}", v, " ".join(s.words), "coptic")
                if eng and english(s.translation):
                    w.passage(work, eng, str(c), f"Chapter {c}", v, s.translation, "coptic")

    # --- Other literature ---------------------------------------------------
    for corpus in sorted(docs):
        items = sorted(docs[corpus], key=lambda d: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", d[0])])
        if limit:
            items = items[:limit]
        cat = next((c for c, test in CATEGORIES if test(corpus)), "Other texts")
        first = items[0][1]
        counts = Counter(t for t in (plain(m.get("msItem_title")) for _, m, _ in items) if t not in {"", "NA", "none"})
        if corpus in TITLES:
            title = TITLES[corpus]
        elif len(items) == 1:
            title = plain(first.get("title") or first.get("msItem_title")) or corpus
        elif counts and counts.most_common(1)[0][1] * 2 >= len(items):
            title = counts.most_common(1)[0][0]
        elif plain(first.get("author")) not in {"", "unknown", "none", "NA", "Anonymous"}:
            title = "Works"
        else:
            title = corpus.replace(".", " ").title()
        author = plain(first.get("author"))
        if author and author.lower() not in {"unknown", "none", "na", "anonymous"} and author.lower() not in title.lower():
            title = f"{author}, {title}"
        info = plain(first.get("note"))[:600] or None
        gid = w.group((TOP, cat))
        work = w.work(gid, f"coptic.{corpus}", title, info=info, citation="section")
        dia = dialect(first)
        lic = plain(first.get("license")) or "CC BY 4.0"
        vid = w.version(work, dia.lower(), f"Coptic · {dia}", "cop", ORIGINAL, license=lic, source=SOURCE)
        eng = None
        single = len(items) == 1
        for name, meta, segs in items:
            label = plain(meta.get("title")) or Path(name).stem
            book_ref = None if single else Path(name).stem
            for s in segs:
                w.passage(work, vid, book_ref, label, s.ref, " ".join(s.words), "coptic")
                t = english(s.translation)
                if t:
                    if eng is None:
                        eng = w.version(work, "en", "English · Coptic SCRIPTORIUM translation", "en", ENGLISH,
                                        license=lic, source=SOURCE)
                    w.passage(work, eng, book_ref, label, s.ref, t, "coptic")


if __name__ == "__main__":   # quick check: python sources/coptic.py file.tt
    import sys
    m, ss = parse_tt(Path(sys.argv[1]).read_text("utf-8"))
    print(json.dumps({k: m.get(k) for k in ("title", "corpus", "license")}, ensure_ascii=False))
    for s in ss[:5]:
        print(s.ref, " ".join(s.words)[:120], "|", (s.translation or "")[:80])
