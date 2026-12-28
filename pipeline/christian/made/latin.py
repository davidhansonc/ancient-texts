"""
Latin out of scans of old prints, where Tesseract reads the long s as f, ct as &, and runs words together: every word is set
against the words of clean Latin texts (the Latin Library and Thomas Aquinas), and where two are possible its neighbours decide.
u and v count as one letter, and the print's own choice between them stays.
"""
import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache

SWAPS = {("f", "s"): 0.3, ("s", "f"): 3.5, ("&", "ct"): 0.2, ("ét", "ct"): 0.2, ("é", "e"): 0.2, ("ė", "e"): 0.2, ("c", "e"): 2.5, ("e", "c"): 2.5, ("t", "r"): 3.5, ("r", "t"): 3.5, ("n", "u"): 2.5, ("u", "n"): 2.5,
         ("i", "l"): 2.5, ("l", "i"): 2.5, ("f", "l"): 3.5, ("l", "f"): 4, ("h", "b"): 3, ("b", "h"): 3, ("m", "in"): 3, ("m", "ni"): 3, ("in", "m"): 3, ("ni", "m"): 3, ("rn", "m"): 2.5, ("m", "rn"): 4, ("ii", "u"): 2.5, ("u", "ii"): 3,
         ("li", "h"): 3.5, ("a", "u"): 4.5, ("o", "e"): 4, ("e", "o"): 4, ("c", "o"): 4, ("o", "c"): 4, ("r", "e"): 4.5, ("t", "c"): 3, ("c", "t"): 3, ("i", "t"): 3.5, ("t", "i"): 3.5, ("t", "l"): 4, ("l", "t"): 4, ("ff", "ss"): 0.4,
         ("p", "q"): 4.5, ("q", "g"): 4, ("g", "q"): 4, ("cl", "d"): 3, ("d", "cl"): 3, ("fl", "st"): 1.5, ("ft", "st"): 0.2, ("il", "ll"): 4, ("nn", "m"): 4, ("z", "ae"): 1.5, ("e", "ae"): 3.5, ("ae", "e"): 3.5, ("oe", "ae"): 1.5, ("ae", "oe"): 1.5,
         ("fc", "st"): 3, ("sl", "st"): 2.5, ("a", "e"): 4.5, ("n", "ti"): 4.5, ("e", "t"): 4.5, ("x", "r"): 4.5, ("r", "x"): 4.5, ("w", "vv"): 0.5, ("n", "r"): 4.5, ("m", "n"): 4.5, ("n", "m"): 3.5, ("k", "h"): 4, ("ae", "a"): 5, ("i", ""): 5,
         ("&t", "ct"): 0.2, ("ti", "cti"): 3.5, ("tr", "ctr"): 3, ("ei", "ecti"): 3.5, ("ff", "st"): 2.5, ("8", "s"): 1, ("ſ", "s"): 0, ("g", "s"): 4.5, ("ij", "ii"): 0}
FROM = {}
for (a, b), c in SWAPS.items():
    if a:
        FROM.setdefault(a[0], []).append((a, b, c))
WORD = re.compile(r"[^\W\d_]+(?:&[^\W\d_]*)+|&(?=[^\W\d_])[^\W\d_]*|[^\W\d_]+")
ENDINGS = sorted("a ae am as is orum arum um us i o os e em es ibus ium ia ius iis ii io ionis ioni ionem ione iones ionum ionibus it at et ant ent unt iunt ur tur untur antur entur are ere ire ari eri iri atus ata atum ati atae ato atos atis atas "
                 "eris eri erit erint erat erant isset issent isse ens ens entis enti entem ente entes entium entibus andi ando andum enda endi endo endum endus andus que ne ve ius ior iorem iores ioris iori iora iter ter ax tas tatis tati tatem tate tates urus ura urum".split(), key=len, reverse=True)
ALONE = {"a", "e", "o"}


def plain(w):
    w = "".join(c for c in unicodedata.normalize("NFD", w) if unicodedata.category(c) != "Mn")
    return w.lower().replace("ı", "i").replace("ſ", "s").replace("æ", "ae").replace("œ", "oe").replace("v", "u").replace("j", "i")


class Latin:
    def __init__(self, one, two, own=()):
        """`one`, `two`: how often words and pairs of words occur in clean texts; `own`: {word: count} of the author's names."""
        self.one, self.two = Counter(), Counter()
        for w, n in one.items():
            self.one[plain(w)] += n
        for (a, b), n in two.items():
            self.two[plain(a), plain(b)] += n
        for w, n in dict(own).items():
            self.one[plain(w)] += n
        self.sum = sum(self.one.values())
        self.starts = {w[:i] for w in self.one for i in range(1, len(w) + 1)}

    @lru_cache(400000)
    def candidates(self, w, most=8.0):
        """{known spelling: cost}, by a walk along the word that keeps to the beginnings of known words."""
        edge, done = {("", 0): 0.0}, {}
        while edge:
            new = {}
            for (head, i), cost in edge.items():
                if i == len(w):
                    if head in self.one and cost < done.get(head, 99):
                        done[head] = cost
                    continue
                steps = [(w[i], w[i], 0.0)] + [s for s in FROM.get(w[i], ()) if w.startswith(s[0], i)]
                for a, b, c in steps:
                    b = b.replace("v", "u")
                    if cost + c <= most and (not b or head + b in self.starts):
                        k = head + b, i + len(a)
                        if cost + c < new.get(k, 99):
                            new[k] = cost + c
            edge = new
        return done

    @lru_cache(400000)
    def formed(self, w):
        """Whether an unknown word is a known one with another ending."""
        if len(w) < 6:
            return False
        for e in ("que", "ne", "ve"):
            if w.endswith(e) and self.one[w[:-len(e)]] > 2:
                return True
        stems = {w[:-len(e)] for e in ENDINGS if w.endswith(e) and len(w) - len(e) > 3}
        return any(self.one[stem + e] > 3 for stem in stems for e in ENDINGS)

    def weight(self, w):
        return math.log((self.one[w] + 0.01) / self.sum)

    @lru_cache(400000)
    def readings(self, w):
        """[(the words it may stand for, value)]: one word, or two that ran together."""
        out = [((x,), self.weight(x) - 1.6 * c) for x, c in self.candidates(w).items()]
        for x, c in {(w, 0.0), (w.replace("f", "s").replace("&t", "ct").replace("&", "ct"), 1.0)}:
            if x not in self.one and self.formed(x):
                out.append(((x,), math.log((1.5 if x.endswith("que") else 0.4) / self.sum) - c))
        best = max((v for _, v in out), default=-99)
        if len(w) > 4 and best < -17 or len(w) > 6 and not self.one[w] and best < -14:
            for i in range(1, len(w)):
                a, b = w[:i], w[i:]
                if len(a) == 1 and a not in ALONE or len(b) < 2:
                    continue
                aa, bb = self.candidates(a, 2.0), self.candidates(b, 2.0)
                for x, c in aa.items():
                    if self.one[x] > (300 if len(x) < 4 else 20):
                        for y, d in bb.items():
                            if self.one[y] > (300 if len(y) < 4 else 20):
                                out.append(((x, y), self.weight(x) + self.weight(y) - 1.6 * (c + d) + 1.0))
        out.sort(key=lambda r: -r[1])
        return out[:12]

    def pair(self, a, b):
        """How much likelier b is after a than by itself."""
        n = self.two[a, b]
        return math.log(1 + n * self.sum / (self.one[a] * self.one[b] + 500)) if n else 0.0

    def line(self, words):
        """The best reading of a run of words (Viterbi)."""
        states = {None: (0.0, [])}
        for w in words:
            p = plain(w)
            r = self.readings(p) or [((p,), -30.0)]
            new = {}
            for forms, v in r:
                s, path = max(((s + min(6.0, 0.8 * self.pair(last, forms[0])) if last else s, path) for last, (s, path) in states.items()), key=lambda t: t[0])
                s += v
                if forms[-1] not in new or s > new[forms[-1]][0]:
                    new[forms[-1]] = s, path + [forms]
            states = new
        return max(states.values(), key=lambda t: t[0])[1]

    def spell(self, word, forms):
        """The reading in the letters of the print: its capitals, its æ, its v."""
        old = word.replace("ſ", "s")
        out = " ".join(forms)
        if plain(old) == out:
            return "".join(c for c in unicodedata.normalize("NFD", old) if unicodedata.category(c) != "Mn").replace("ı", "i")
        if "æ" in word.lower() or "z" in word.lower() and "ae" in out:
            out = out.replace("ae", "æ")
        if "œ" in word.lower():
            out = out.replace("oe", "œ")
        head = [c for c in old[:1]]
        if len(forms) == 1:
            # v and j where the print had them, in the same place from the start or the end
            o = list(out)
            for i, c in enumerate(old.lower()):
                if c in "vj":
                    for k in (i, i + len(out) - len(old)):
                        if 0 <= k < len(o) and o[k] == {"v": "u", "j": "i"}[c]:
                            o[k] = c
                            break
            out = "".join(o)
        if old.isupper() and len(old) > 1:
            return out.upper()
        return out[0].upper() + out[1:] if head and head[0].isupper() else out

    def text(self, t):
        t = re.sub(r"(?<=[a-zſ])q(?:[;:3]|(?![\w]))", "que", re.sub(r"(?<=[a-zſ])[:3](?=[a-z])", "", t))
        t = re.sub(r"(?<=[a-zſ])[{\[](?=[a-zſ])|\{(?=[a-z])", "s", t)
        spans = list(WORD.finditer(t))
        out, at = [], 0
        for i in range(0, len(spans), 40):
            part = spans[i:i + 40]
            for m, forms in zip(part, self.line([m[0] for m in part])):
                w = m[0]
                out.append(t[at:m.start()])
                out.append(w.replace("ſ", "s") if len(w) == 1 or re.fullmatch(r"[IVXLCM]+", w) or t[m.end():m.end() + 1] == "." and len(w) < 5 and plain(w) not in self.one else self.spell(w, forms))
                at = m.end()
        out.append(t[at:])
        return "".join(out)
