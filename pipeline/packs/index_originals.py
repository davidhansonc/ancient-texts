#!/usr/bin/env python3
"""
Add the word index of the original-language texts to a finished pack: orig_fts, beside passage_fts (the English).

    python index_originals.py dist/ane.db          # in place

Covers the Greek, Latin, Hebrew and Aramaic versions (LANGS). A row is indexed by its words as [fold_table] spells
them: accents, breathings, vowel points, cantillation, macrons and editors' brackets dropped, capitals as small
letters, final letter forms as the usual ones, Latin v as u and j as i. Letters of another script (sigla, notes) are
left out. The app folds a query the same way (data/OriginalText.kt): keep the two in step.

orig_fts is contentless FTS4 (docid = passages.id): it finds passages; the app reads the text itself from passages.
An app without support for it ignores the table.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
import time
import unicodedata

SCRIPT = {"grc": "grc", "lat": "lat", "hbo": "heb", "arc": "heb"}      # language code -> script indexed
LANGS = tuple(SCRIPT)

SPECIAL = {
    **{ord(a): b for a, b in zip("ךםןףץ", "כמנפצ")},
    ord("ς"): "σ", ord("ϲ"): "σ", ord("Ϲ"): "σ",
    **{ord(a): b for a, b in {"v": "u", "V": "u", "j": "i", "J": "i", "æ": "ae", "Æ": "ae", "œ": "oe", "Œ": "oe"}.items()},
}
# Editors' marks inside a word (restored, deleted or doubtful letters) don't break it.
IN_WORD = set(map(ord, "[]⟦⟧⟨⟩<>{}⸢⸣〈〉†\u00ad\u200c\u200d\u200e\u200f\u2060׳״"))


def in_script(ch: str, script: str) -> bool:
    if script == "grc": return "α" <= ch <= "ω"
    if script == "heb": return "א" <= ch <= "ת"
    return "a" <= ch <= "z"


class fold_table(dict):
    """For str.translate: a character -> its folded letter(s), nothing (dropped) or a space (between words)."""

    def __init__(self, script: str):
        super().__init__()
        self.script = script

    def __missing__(self, cp: int) -> str:
        self[cp] = v = self.fold(cp)
        return v

    def fold(self, cp: int) -> str:
        if cp in IN_WORD: return ""
        c = chr(cp)
        if unicodedata.category(c) == "Mn": return ""
        out = ""
        for d in unicodedata.normalize("NFD", c):
            if unicodedata.category(d) == "Mn": continue
            d = SPECIAL.get(ord(d), d).lower()
            d = SPECIAL.get(ord(d), d) if len(d) == 1 else d
            if not all(in_script(x, self.script) for x in d): return " "
            out += d
        return out or " "


def build(path: str) -> dict:
    t0 = time.time()
    con = sqlite3.connect(path)
    tables = {k: fold_table(s) for k, s in SCRIPT.items()}
    con.executescript("""
        PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA cache_size=-400000;
        DROP TABLE IF EXISTS orig_fts;
        CREATE VIRTUAL TABLE orig_fts USING fts4(content="", text, matchinfo=fts3, tokenize=simple);
    """)
    stats = {k: 0 for k in LANGS}

    def rows():
        q = ("SELECT p.id, v.language, p.text FROM passages p JOIN versions v ON v.id = p.version_id "
             f"WHERE v.language IN ({','.join('?' * len(LANGS))}) ORDER BY p.id")
        for pid, lang, text in con.cursor().execute(q, LANGS):
            words = " ".join(text.translate(tables[lang]).split())
            if words:
                stats[lang] += 1
                yield pid, words

    con.executemany("INSERT INTO orig_fts(docid, text) VALUES (?,?)", rows())
    con.execute("INSERT INTO orig_fts(orig_fts) VALUES('optimize')")
    con.execute("INSERT OR REPLACE INTO meta VALUES ('orig_index', ?)", (" ".join(LANGS),))
    con.commit()
    con.execute("VACUUM")
    con.close()
    return {**stats, "seconds": round(time.time() - t0, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("db")
    a = ap.parse_args()
    stats = build(a.db)
    print("orig_fts:", stats)
    if not any(stats[k] for k in LANGS):
        sys.exit("No Greek, Latin, Hebrew or Aramaic passages found")


if __name__ == "__main__":
    main()
