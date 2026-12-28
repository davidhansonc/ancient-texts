"""
Kierkegaard's Danish out of scans in Fraktur, which Tesseract reads without the stroke of ø and with f for k: every word is
set against the words of the Danish books of Project Gutenberg, and where two are possible (for, før) its neighbours decide.
"""
import glob
import itertools
import math
import re
from collections import Counter
from functools import lru_cache

WORD = re.compile(r"[^\W\d_]+")
SWAPS = [("ff", "kk"), ("f", "k"), ("f", "s"), ("o", "ø"), ("O", "Ø"), ("D", "Ø"), ("F", "J"), ("F", "I"), ("J", "I"), ("e", "æ"), ("c", "e"), ("e", "c"), ("æ", "ø"), ("æ", "e"),
         ("n", "u"), ("u", "n"), ("b", "h"), ("h", "b"), ("x", "r"), ("r", "x"), ("l", "k"), ("i", "t"), ("t", "i"), ("s", "f"), ("V", "B"), ("B", "V"), ("R", "K"), ("N", "R"), ("m", "nn"), ("nn", "m"), ("ii", "u"), ("k", "f"), ("d", "b"), ("G", "S"), ("S", "G"), ("E", "C"),
         ("se", "ske"), ("Se", "Ske"), ("h", "k"), ("t", "k"), ("kt", "kk"), ("kf", "kk"), ("fk", "kk"), ("f", "kk"), ("u", "y"), ("o", "a"), ("a", "o"), ("I", "J"), ("li", "h"), ("rn", "m"), ("c", "k"), ("sk", "st"), ("st", "sk"), ("ﬁ", "fi")]
UNSEEN = {("o", "ø"), ("O", "Ø")}
COST = {("se", "ske"): 3, ("Se", "Ske"): 3, ("kt", "kk"): 3, ("f", "kk"): 3, ("kf", "kk"): 2, ("fk", "kk"): 2, ("st", "sk"): 3.5, ("ff", "kk"): 2.5, ("f", "k"): 2.5, ("J", "I"): 1, ("D", "Ø"): 3, ("F", "J"): 2, ("F", "I"): 2}


# Kierkegaard's own spellings and names, which the other books hardly have
HIS = {"hiin": 60000, "hiint": 9000, "eet": 20000, "een": 40000, "isaak": 3000, "sara": 500, "abraham": 3000, "agamemnon": 100, "skee": 800, "skeer": 800, "skeet": 2000, "faaer": 1500, "gaaer": 1500, "gaae": 500, "staaer": 1500,
       "slaaer": 300, "seer": 3000, "troer": 2000, "existens": 400, "existents": 100, "christus": 2000, "christen": 600, "christne": 600, "christendom": 1500, "christendommen": 1500, "christenhed": 600, "christenheden": 600, "christelig": 900,
       "christelige": 900, "christeligt": 500, "samtidig": 500, "samtidighed": 300, "sandhedsvidne": 200, "sandhedsvidner": 200, "mynster": 300, "martensen": 200, "paradox": 200, "paradoxet": 200, "øieblikket": 1500, "øieblik": 3000,
       "forargelse": 200, "forargelsen": 200, "indbydelsen": 100, "indbyderen": 100, "constantin": 300, "johannes": 500, "victor": 300, "eremita": 100, "qvinde": 800, "qvinden": 600, "modehandleren": 100, "qvindelige": 200, "elskov": 500}


class Danish:
    def __init__(self, books):
        self.one, self.two = Counter(), Counter()
        for path in books:
            words = [w.lower() for w in WORD.findall(open(path, encoding="utf-8", errors="replace").read())]
            self.one.update(words)
            self.two.update(zip(words, words[1:]))
        self.one.update(HIS)
        self.sum = sum(self.one.values())

    @lru_cache(None)
    def candidates(self, w):
        """{spelling: cost of getting there}, known words only."""
        out, now = {w: 0.0}, {w: 0.0}
        for step in range(3 if len(w) < 16 else 2):
            new = {}
            for x, c in now.items():
                for a, b in SWAPS:
                    price = 0.7 if (a, b) in UNSEEN else COST.get((a, b), 4.5)
                    if c + price > 9:
                        continue
                    i = x.find(a)
                    while i >= 0:
                        y = x[:i] + b + x[i + len(a):]
                        if y not in out or out[y] > c + price:
                            out[y] = new[y] = c + price
                        i = x.find(a, i + 1)
            now = new
            if len(out) > 60000:
                break
        return {y: c for y, c in out.items() if self.one[y.lower()] > (1 if y != w else 0)}

    @lru_cache(None)
    def compound(self, w):
        best = None
        for i in range(3, len(w) - 2):
            a, b = self.candidates(w[:i]), self.candidates(w[i:])
            if a and b:
                (x, s), (y, t) = (max(((k, math.log(self.one[k.lower()]) - c) for k, c in d.items()), key=lambda z: z[1]) for d in (a, b))
                if s + t > 8 and (best is None or s + t > best[1]):
                    best = x + y, s + t
        return best[0] if best else None

    def word(self, w, before, after):
        if w.lower() in HIS:
            return w
        found = self.candidates(w)
        if self.one[w.lower()] > 30:                           # a common word: only a lost stroke is likely
            found = {y: c if y.lower().replace("ø", "o") == w.lower() else c + 3 for y, c in found.items()}
        if not found:
            return self.compound(w) or w if len(w) > 6 else w
        if len(found) == 1:
            return next(iter(found))

        def score(y):
            k = y.lower()
            n = self.one[k]
            s = math.log(n) - found[y]
            if before:
                s += math.log((self.two[before, k] + 5 * n / self.sum) / (self.one[before] + 5))
            if after:
                s += math.log((self.two[k, after] + 5 * self.one[after] / self.sum) / (n + 5)) if self.one[after] else 0
            return s
        return max(found, key=score)

    def text(self, t):
        t = t.replace("ſ", "s").replace("œ", "æ").replace("Œ", "Æ").replace("ﬀ", "ff").replace("ﬅ", "st").replace("ö", "o").replace("ä", "æ")
        t = re.sub(r"\\(?=\w)", "s", t)
        t = re.sub(r"ææ", "æ", re.sub(r"sfk", "sk", re.sub(r"(?<=[pt])sf|(?<=\w)sf(?=[aæuiyo])(?!s)", lambda m: "f" if t[m.start() - 1] in "pt" else "sf", t)))
        t = re.sub(r"\bJ(?= [a-zæø])", "I", t)
        parts = re.split(r"([^\W\d_]+)", t)
        words = parts[1::2]
        for i, w in enumerate(words):
            if len(w) > 1:
                words[i] = self.word(w, words[i - 1].lower() if i else "", words[i + 1].lower() if i + 1 < len(words) else "")
        parts[1::2] = words
        return "".join(parts)


def books():
    return sorted(glob.glob("/home/user/src/da/*.txt"))
