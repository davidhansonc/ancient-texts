"""Puts back the accented vowels that the reading of Migne's pages (see greek.py) drops: "τς" is τῆς, τὰς or τοῖς by its neighbours.

    python mend_greek.py words GREEK-PACK.db MODEL      # counts the words and pairs of words of the Greek pack
    Mender(MODEL).text(paragraph)
"""
import math
import multiprocessing
import pickle
import re
import sqlite3
import sys
import unicodedata
from collections import Counter

WORD = re.compile("[\u0370-\u03ff\u1f00-\u1fff]+[’'ʼ᾽]?")
DROPPED = sorted({c for n in range(0x1F00, 0x1FFD) if (c := unicodedata.normalize("NFC", chr(n))).islower() and ord(c) >= 0x1F00})


def norm(word):
    return re.sub("[’'ʼ᾽]$", "’", word)


def count(pack, model):
    single, pairs = Counter(), Counter()
    for (text,) in sqlite3.connect(pack).execute("SELECT p.text FROM passages p JOIN versions v ON v.id = p.version_id WHERE v.language = 'grc'"):
        words = [norm(w) for w in WORD.findall(unicodedata.normalize("NFC", text))]
        single.update(words)
        pairs.update(zip(words, words[1:]))
        if len(pairs) > 9_000_000:
            pairs = Counter({k: v for k, v in pairs.items() if v > 1})
    pickle.dump((single, Counter({k: v for k, v in pairs.items() if v > 1})), open(model, "wb"))


class Mender:
    def __init__(self, model):
        self.single, self.pairs = pickle.load(open(model, "rb"))
        self.total = sum(self.single.values())
        self.made, self.known = Counter(), {}

    def likely(self, before, word):
        p = .3 * max(self.single[word], .02) / self.total
        if before and self.single[before]:
            p += .7 * self.pairs[before, word] / self.single[before]
        return math.log(p)

    def choices(self, word):
        """[(word, cost)]: the word itself and what it may have been before it lost a vowel."""
        if word in self.known:
            return self.known[word]
        bare = not any(unicodedata.decomposition(c) for c in word)               # no accent or breathing left
        out = [(word, 0. if self.single[word] > 20 and not (bare and len(word) < 4) else 1.5)]
        if self.single[word] < 400 or bare:
            small = word[0].lower() + word[1:]
            made = {small[:i] + c + small[i:] for i in range(len(word) + 1) for c in DROPPED}
            made = {m for m in made if self.single[m] > 4}
            out += [(m, 5.) for m in made]
        self.known[word] = out
        return out

    def text(self, text):
        text = unicodedata.normalize("NFC", text)
        spans = [m for m in WORD.finditer(text)]
        paths = {"": (0., None)}
        steps = []
        for m in spans:
            now = {}
            for word, cost in self.choices(norm(m[0])):
                value, before = max(((v + self.likely(b, word), b) for b, (v, _) in paths.items()))
                now[word] = (value - cost, before)
            steps.append(now)
            paths = now
        if not steps:
            return text
        word, chosen = max(paths, key=lambda w: paths[w][0]), []
        for now in reversed(steps):
            chosen.append(word)
            word = now[word][1]
        out, at = [], 0
        for m, word in zip(spans, reversed(chosen)):
            out.append(text[at:m.start()])
            old = norm(m[0])
            if word == old:
                out.append(m[0])
            else:
                self.made[old, word] += 1
                out.append(word[0].upper() + word[1:] if m[0][0].isupper() else word)
            at = m.end()
        return "".join(out) + text[at:]


def lines(model, out):
    """The lines of data/orthodox-greek.txt mended, but not their headings, on all processors."""
    global MENDER
    MENDER = Mender(model)
    with multiprocessing.get_context("fork").Pool() as pool:
        return pool.map(one, out, 200)


def one(line):
    return line if line.startswith("## ") else MENDER.text(line)


if __name__ == "__main__":
    count(*sys.argv[2:4])
