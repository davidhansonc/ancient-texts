#!/usr/bin/env python3
"""
Words the machine misread, put right by the words Thomas uses often.

    python mend.py find LATIN_PACK FATHERS_PACK VOLUME...  > data/misreadings.tsv     once, by hand
    mended(text)                                                         when the pack is built

A word is only taken for misread if it is rare, the authors of the Latin and Fathers packs do not have it, and one common
word stands a letter or two from it. Numbers of chapters ("cap. xıv", "Eccli., m, 25") are put right by rule.
"""
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
WORD = re.compile(r"[^\W\d_]+")
# what the reader takes for one another in this print, the right letters second
SHAPES = [("y", "v"), ("e", "c"), ("c", "e"), ("æœ", "œ"), ("pæœ", "pœ"), ("ce", "æ"), ("æ", "œ"), ("œ", "æ"), ("u", "n"), ("n", "u"), ("h", "b"), ("b", "h"), ("l", "t"), ("t", "l"), ("f", "t"), ("t", "f"), ("i", "l"),
          ("l", "i"), ("ii", "u"), ("ð", "b"), ("ð", "d"), ("rn", "m"), ("m", "rn"), ("ni", "m"), ("ri", "n"), ("cl", "d"), ("z", "x"), ("z", "s"), ("s", "f"), ("f", "s"), ("vy", "v"),
          ("yv", "v"), ("j", "i"), ("x", "z"), ("q", "g"), ("vw", "v"), ("w", "v"), ("k", "h"), ("nc", "ne"), ("ee", "æ"), ("tt", "ti"), ("li", "h")]


def plain(w):
    w = w.lower().replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u")
    return w


def one_off(w):
    """Words one letter away, each letter dropped, added or changed."""
    letters = "abcdefghilmnopqrstuvxyæœj"
    for i in range(len(w) + 1):
        if i < len(w):
            yield w[:i] + w[i + 1:]
            for c in letters:
                yield w[:i] + c + w[i + 1:]
        for c in letters:
            yield w[:i] + c + w[i:]


KEEP = {"sect", "lit", "cut", "elicit", "extrav", "albius", "tale", "aet"}          # words after all, or cut short


def misread(words, known):
    """{bad: good} for the words, a Counter in lower case."""
    out = {}
    grams = Counter()
    for w, n in known.items():
        if n >= 3:
            grams.update({f" {w} "[i:i + 4] for i in range(len(w) - 1)})

    def strange(w):
        """It has four letters in a row that hardly any Latin word has."""
        w = f" {plain(w)} "
        return min((grams[w[i:i + 4]] for i in range(len(w) - 3)), default=0) < 4

    def attested(w, v=None):
        """In use elsewhere; not only as the same misreading of a very common word."""
        return known[plain(w)] >= 2 and not (v and known[plain(v)] > 250 * known[plain(w)])

    def parts(w):
        """"suntintelligendæ" as the words run together, if they are all common."""
        best = {0: (0.0, [])}
        for j in range(1, len(w) + 1):
            for i in range(max(0, j - 16), j):
                p = w[i:j]
                n = words[p]
                if i in best and n >= (3000 if len(p) == 1 else 400 if len(p) < 4 else 25):
                    s = best[i][0] + (len(w) ** 0.5) / n ** 0.5 + 1
                    if j not in best or s < best[j][0]:
                        best[j] = s, best[i][1] + [p]
        return best.get(len(w), (0, []))[1]

    for w, n in words.items():
        if len(w) < 3 or n > (200 if "y" in w else 40) or known[plain(w)] >= 60 or w in KEEP or re.fullmatch("[ivxlcmnuyj]+", w):
            continue
        found = {}
        edge = {w}
        for depth in (1, 2):
            step = set()
            for e in edge:
                for bad, good in SHAPES:
                    at = e.find(bad)
                    while at >= 0:
                        step.add(e[:at] + good + e[at + len(bad):])
                        at = e.find(bad, at + 1)
            for v in step:
                if v not in found and words[v]:
                    found[v] = words[v] / (1 if depth == 1 else 12)
            edge = step
        if len(w) > 5 and strange(w):
            for v in one_off(w):
                if v not in found and words[v]:
                    found[v] = words[v] / 6
        found.pop(w, None)
        ranked = sorted(found.items(), key=lambda x: -x[1])
        good = ranked and ranked[0][1] >= max(4 if len(w) > 5 else 40, 6 * n) and (len(ranked) < 2 or ranked[0][1] > 4 * ranked[1][1])
        if good and attested(w, ranked[0][0]):
            continue
        if good and plain(w) != plain(ranked[0][0]):
            out[w] = ranked[0][0]
        elif len(w) > 6 and n < 4 and not attested(w) and strange(w) and 1 < len(p := parts(w)) < 6 and max(map(len, p)) > 3 and len(p) <= len(w) / 3:
            out[w] = " ".join(p)
    return out


@lru_cache(None)
def table():
    return dict(r.rstrip("\n").split("\t")[:2] for r in open(DATA / "misreadings.tsv", encoding="utf-8"))


ROMAN = re.compile(r"c{0,3}(?:xc|xl|l?x{0,4})(?:ix|iv|v?i{0,4})")


def numeral(s):
    """"xıv" for "x1v", "iii" for "m"; nothing if it cannot be a number."""
    low = s.lower()
    for a, b in (("m", "iii"), ("u", "ii"), ("n", "ii"), ("1", "i"), ("|", "i"), ("y", "v"), ("j", "i"), ("t", "i"), ("r", "i"), ("w", "vi"), ("e", "c")):
        low = low.replace(a, b)
    for v in (low, re.sub("l", "i", low), re.sub("(?<=.)l", "i", low)):
        if v and ROMAN.fullmatch(v) and "iiii" not in v:
            return v
    return ""


BOOK = r"(?:\b(?:cap|c|lib|psal|ps|dist|qu|quæst|serm|epist|ep|hom|tract|tr|lect|sect)\. ?,? ?)"
CITED = re.compile(rf"(?i)({BOOK})([ivxlcmunyjtrw1|e]{{1,9}})(?=[,.;: )])|(?<=[a-zæœ])([.,]{{1,2}} ?)([ivxlcmunyjtrw1|IVXLC]{{1,8}})(?=, ?\d)")


STRAY = re.compile(r"(?<=[a-zæœ])(?: (?:['°’‘\"*º®]|\?(?= [a-z]))(?=[ ,.;:])| ?!(?= [a-z])| ?\([1-9]\)(?=[ ,.;:]))")          # calls of the editors' notes


def mended(text):
    def word(m):
        w = m[0]
        good = table().get(w.lower())
        if not good or len(w) < 6 and m.string[m.end():m.end() + 1] == "." and " " not in good and not re.search(r"\W[A-ZÆ]", m.string[m.end():m.end() + 3]):
            return w
        return good.upper() if w.isupper() and len(w) > 2 else good[0].upper() + good[1:] if w[0].isupper() else good

    def cited(m):
        lead, s = (m[1], m[2]) if m[1] else (m[3], m[4])
        n = numeral(s)
        return f"{lead}{'' if lead.endswith(' ') else ' '}{n}" if n and (len(s) > 1 or s in "1mun" or n == s) else m[0]
    text = re.sub(r"(?<=[,.] )[$S] ?(?=\d)", "§ ", re.sub(r"\b[¢cC][o0][1lI!]\. ?(?=\d)|¢[o0]\w\. ?", "col. ", text))
    text = re.sub(r"\b(?:4|14|49|1)[°*º’'] (?=[^°]{3,400}\b[2][°*º])", "1° ", text, count=1)
    text = re.sub(r"(?<!\S)\(+(?=Q[a-z])(?![^()]{0,300}\))", "", text)
    text = CITED.sub(cited, text)
    text = STRAY.sub("", text)
    text = re.sub(r"(?<= )([a-zæœ]{4,})(?<!psalmi)(?<!libro) [1-9]\. (?=[A-Z][a-zæœ])", r"\1. ", text)
    return WORD.sub(word, text)


if __name__ == "__main__":
    import sqlite3
    from vives import join, rows
    known = Counter()
    for pack in sys.argv[2:4]:
        for (t,) in sqlite3.connect(pack).execute("SELECT text FROM passages JOIN versions ON versions.id = version_id WHERE language = 'lat'"):
            known.update(plain(w) for w in WORD.findall(t))
    words = Counter()
    for path in sys.argv[4:]:
        text, lines = "", []
        for r in rows(Path(path)):
            if r.kind != "small":
                if len(text) > 5000:
                    lines.append(text)
                    text = ""
                text = join(text, r.text)
        words.update(w.lower() for t in [*lines, text] for w in WORD.findall(t))
    print(f"{sum(words.values())} words", file=sys.stderr)
    for bad, good in sorted(misread(words, known).items()):
        print(bad, good, words[bad], sep="\t")
