#!/usr/bin/env python3
"""
Two readings of one scan made into one: archive.org's own and Tesseract's.

    python agree.py ITEM_djvu.xml TESSERACT.tsv.xz WORDS OUT.tsv.xz

The lines are Tesseract's, whose columns and paragraphs are the better. Where the two readings of a word differ, the one that
Latin writers use is kept. WORDS has a word and how often it is found on each line ("domini 512").
"""
import difflib
import lzma
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "christian"))
import scan


def plain(w):
    return re.sub(r"[^a-z]", "", w.lower().replace("æ", "ae").replace("œ", "oe").replace("j", "i").replace("v", "u"))


def choose(ours, theirs, known, following=""):
    """The better of two readings of the same few words."""
    if ours == theirs or not theirs:
        return ours

    def worth(words):
        if not words:
            return -9
        total = 0
        for w in words:
            p = plain(w)
            n = known[p]
            if w.endswith("-"):                 # the rest is on the next line
                n = max(n, 3)
            total += 3 if n > 50 else 2 if n > 4 else 1 if n else -2 if p else 0
            total -= 0.5 * len(re.findall(r"[^\w.,;:?!()\"'*-]|(?<=[a-z])[A-Z\d]", w))
        return total / len(words)

    return theirs if worth(theirs) > worth(ours) else ours


def agreed(ours, theirs, known):
    a, b = ours.split(), theirs.split()
    out = []
    for op, i, j, k, l in difflib.SequenceMatcher(None, [plain(w) or w for w in a], [plain(w) or w for w in b], autojunk=False).get_opcodes():
        if op == "equal":
            out += a[i:j]
        elif op == "replace" and j - i == l - k:
            for x, y in zip(a[i:j], b[k:l]):
                word = choose([x], [y], known)[0]
                if word is y and plain(y) and x[-1:] in ".,;:?!":        # the stop is Tesseract's
                    word = re.sub(r"[^\w-]+$", "", y) + x[-1]
                out.append(word)
        elif op == "replace":
            out += choose(a[i:j], b[k:l], known)
        else:
            out += a[i:j]
    return " ".join(out)


SWAPS = (("e", "c"), ("c", "e"), ("ii", "u"), ("u", "n"), ("n", "u"), ("f", "s"), ("i", "l"), ("l", "i"), ("t", "l"), ("l", "t"), ("d", "cl"), ("m", "rn"), ("b", "h"), ("h", "b"))


ALIKE = [set("eco"), set("eas"), set("esg"), set("aeg"), set("oae"), set("ftri"), set("tlif"), set("num"), set("hbk"), set("hn"), set("rnu"), set("yi"), set("fs"), set("sn"), set("nq"), set("pn")]


class Near:
    """The common words one letter away from a word no one uses (two for a long one)."""

    def __init__(self, known, common=60):
        self.known, self.at = known, {}
        for w, n in known.items():
            if n >= common and 4 <= len(w) <= 18:
                for v in self.shorter(w):
                    self.at.setdefault(v, set()).add(w)

    @staticmethod
    def shorter(w):
        return {w, *(w[:i] + w[i + 1:] for i in range(len(w)))}

    def word(self, w):
        """The one likely word, or None."""
        found = Counter()
        for v in self.shorter(w) if len(w) < 8 else {x for v in self.shorter(w) for x in self.shorter(v)}:
            for x in self.at.get(v, ()):
                if abs(len(x) - len(w)) < 2:
                    ops = [(w[i1:i2], x[j1:j2]) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, w, x, autojunk=False).get_opcodes() if op != "equal"]
                    if not all(len(a) == len(b) and all(any({c, d} <= g for g in ALIKE) for c, d in zip(a, b)) for a, b in ops):
                        continue
                    wrong = sum(len(a) for a, _ in ops)
                    if wrong < (2 if len(w) < 8 else 3):
                        found[x] = self.known[x] / 60 ** wrong
        top = found.most_common(2)
        if top and (len(top) < 2 or top[0][1] > 6 * top[1][1]):
            return top[0][0]


def whole(text, known, near, broken, book):
    """What no single misread letter explains; `broken` where the line opens with the end of a word."""
    def better(m):
        w = m[0]
        p = plain(w)
        if broken and not m.start() or not w[1:].islower() or len(p) < 5 or known[p] > 1 or book[p] > 2:
            return w
        if w[0].isupper() and re.search(r"[\w,]\W*$", text[:m.start()]):         # a name
            return w
        if p.endswith("que") and known[p[:-3]] > 2 or p.endswith("ue") and known[p[:-2]] > 2:
            return w
        good = near.word(p)
        if not good or len(p) != len(w):
            return w
        out = "".join(w[i1:i2] if op == "equal" else good[j1:j2] for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, p, good, autojunk=False).get_opcodes())
        out = re.sub(r"^u(?=[aeiou])|(?<=[aeiour])u(?=[aeio])", "v", out)
        return out[0].upper() + out[1:] if w[0].isupper() else out
    return re.sub(r"[^\W\d_]+\b(?!-$)", better, text)


def mended(text, known):
    """A word no one uses becomes the one a single misread letter away that is common."""
    def better(m):
        w = m[0]
        if len(w) < 3 or w.isupper() or known[plain(w)] > 3:
            return w
        found = Counter()
        for bad, good in SWAPS:
            at = w.find(bad)
            while at >= 0:
                v = w[:at] + good + w[at + len(bad):]
                found[v] = known[plain(v)]
                at = w.find(bad, at + 1)
        top = found.most_common(2)
        if top and top[0][1] > 40 * max(1, known[plain(w)]) and (len(top) < 2 or top[0][1] > 5 * top[1][1]):
            return top[0][0]
        return w
    return re.sub(r"[^\W\d_]+\b(?!-$)", better, text)


def main(xml, tesseract, words, out):
    known = Counter({(f := r.split())[0]: int(f[1]) for r in open(words, encoding="utf-8")})
    other = {p.leaf: p for p in scan.pages(Path(xml))}
    neighbours, before = Near(known), ""
    with lzma.open(tesseract, "rt", encoding="utf-8") as f:
        book = Counter(plain(w) for w in re.findall(r"[^\W\d_]+", f.read()))
    changed = lines = 0
    with lzma.open(tesseract, "rt", encoding="utf-8") as f, lzma.open(out, "wt", encoding="utf-8") as g:
        for row in f:
            *place, text = row.rstrip("\n").split("\t", 8)
            leaf, w, h, left, top, right, bottom = map(int, place[:7])
            page = other.get(leaf)
            if page and page.width > 1:
                scale = page.height / h
                near = [x for x in page.lines if abs((x.top + x.bottom) / 2 / scale - (top + bottom) / 2) < 0.012 * h]
                best = max(near, key=lambda x: difflib.SequenceMatcher(None, x.text, text).ratio(), default=None)
                if best and difflib.SequenceMatcher(None, best.text, text).ratio() > 0.5:
                    new = agreed(text, best.text, known)
                    lines += 1
                    changed += new != text
                    text = new
            text = whole(mended(text, known), known, neighbours, before.endswith("-"), book)
            g.write("\t".join([*place, text]) + "\n")
            before = text
    print(f"{lines} lines compared, {changed} changed")


if __name__ == "__main__":
    main(*sys.argv[1:])
