"""Puts the rare misreadings of a book right by its own common words: a word that differs from a far commoner one in one mistaken letter, or in its signs."""
import collections
import re


class Frequent:
    def __init__(self, paragraphs, pairs, signs, floor=6):
        """`pairs`: (what is read, what stands there); `signs`: a table for str.translate that takes the signs off the letters."""
        self.pairs, self.signs, self.floor = pairs, signs, floor
        self.count = collections.Counter(w for p in paragraphs for w in re.findall(r"[^\W\d_]+", p))
        self.bare = collections.defaultdict(collections.Counter)
        for w, n in self.count.items():
            self.bare[w.translate(signs)][w] += n
        self.changed = 0

    def word(self, w):
        count, n = self.count, self.count[w]
        best = self.bare[w.translate(self.signs)].most_common(1)
        if best and best[0][1] > 8 * n and best[0][1] > 4:
            return best[0][0]
        if len(w) < 3 or n > 60:
            return w
        least = max(self.floor, 2 * self.floor if n < 3 and len(w) > 3 else 30 * n)
        found = [(count[x], x) for a, b in self.pairs for m in re.finditer(re.escape(a), w) if count[x := w[:m.start()] + b + w[m.end():]] >= least]
        return max(found)[1] if found else w

    def text(self, p):
        def one(m):
            new = self.word(m[0])
            self.changed += new != m[0]
            return new
        return re.sub(r"[^\W\d_]+", one, p)
