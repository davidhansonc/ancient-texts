"""The shape every source is read into before build_db.py writes it, and the lining up of an English translation."""
import bisect
import re
from dataclasses import dataclass, field

LONG_PASSAGE = 1500          # characters; longer paragraphs are split at sentence ends
LONG_BOOK = 300_000          # characters; longer books are cut into parts for the reader


@dataclass
class Passage:
    ref: str                 # the number printed beside it: "3.2", or a Migne column
    text: str
    nums: tuple = ()         # chapter and section numbers known for it, for lining up the English
    english: list = field(default_factory=list)


@dataclass
class Book:
    ref: str
    label: str
    passages: list
    numbers: tuple = ()      # the homilies, letters or books it covers


@dataclass
class Work:
    key: str
    author: str
    title: str
    language: str            # grc, lat, or en when only a translation is given
    label: str = ""
    source: str = ""
    license: str = ""
    info: str = ""
    books: list = field(default_factory=list)
    english: tuple = ()      # (label, source, approximate)
    extra: list = field(default_factory=list)      # further original versions: (key, label, language, license, source, {book ref: [(ref, text)]})
    notes: list = field(default_factory=list)      # footnotes: (book ref, section ref, language, source, text)

    def size(self):
        return sum(len(p.text) for b in self.books for p in b.passages)


ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def roman(s):
    v = [ROMAN[c] for c in s.upper()]
    return sum(-x if i + 1 < len(v) and v[i + 1] > x else x for i, x in enumerate(v))


def split_long(text, limit=LONG_PASSAGE):
    """A long paragraph in pieces of about 900 characters, cut at sentence ends."""
    if len(text) <= limit:
        return [text]
    pieces, start = [], 0
    inside = [m.span() for m in re.finditer(r"[(\[][^()\[\]]{0,80}[)\]]", text)]        # not within "(Psal. CXVIII, 106)"
    ends = [m.end() for m in re.finditer(r"[.?!;:·;]['\")»”’]*\s+(?=\S)", text)
            if not any(a < m.start() < b for a, b in inside)]
    while len(text) - start > limit:
        good = [e for e in ends if start + 600 <= e <= start + limit]
        if not good:
            space = text.find(" ", start + limit)
            if space < 0:
                break
            good = [space + 1]
        best = min(good, key=lambda e: abs(e - start - 950) + (0 if text[:e].rstrip()[-1] in ".?!" else 250))
        pieces.append(text[start:best].strip())
        start = best
    pieces.append(text[start:].strip())
    return [p for p in pieces if p]


def number_refs(passages):
    """Give repeated refs the "ref (n)" form the reader expects."""
    seen = {}
    for p in passages:
        n = seen[p.ref] = seen.get(p.ref, 0) + 1
        if n > 1:
            p.ref = f"{p.ref} ({n})"
    return passages


def rising(seq):
    """Positions of a longest non-decreasing run of the non-None values."""
    tails, tail_pos, back = [], [], {}
    for i, x in enumerate(seq):
        if x is None:
            continue
        k = bisect.bisect_right(tails, x)
        if k == len(tails):
            tails.append(x)
            tail_pos.append(i)
        else:
            tails[k] = x
            tail_pos[k] = i
        back[i] = tail_pos[k - 1] if k else None
    out, i = [], tail_pos[-1] if tail_pos else None
    while i is not None:
        out.append(i)
        i = back[i]
    return out[::-1]


def pickers(nums):
    yield lambda t: t if len(t) > 1 else None
    yield lambda t: t[-1:] or None
    yield lambda t: t[:1] or None


def attach(passages, paragraphs):
    """Hang English paragraphs [(nums, text)] on the original passages beside which they begin.

    Numbers that both sides share, in the same order, are fixed points; between
    them the text is shared out by length. Returns the share of fixed points.
    """
    if not passages or not paragraphs:
        return 0.0
    original = [0]
    for p in passages:
        original.append(original[-1] + len(p.text))
    english = [0]
    for _, t in paragraphs:
        english.append(english[-1] + len(t))

    def off(e, o):
        """How far a pair is from where the lengths alone would put it, as a share of the whole."""
        return abs(english[e] / (english[-1] or 1) - original[o] / (original[-1] or 1))

    best, best_score = {}, 0
    for of_original in pickers(None):
        first = {}
        for i, p in enumerate(passages):
            k = of_original(p.nums) if p.nums else None
            if k is not None:
                first.setdefault(k, i)
        if len(first) < 2:
            continue
        for of_english in pickers(None):
            seen, seq = set(), []
            for nums, _ in paragraphs:
                k = of_english(nums) if nums else None
                seq.append(first.get(k) if k is not None and k not in seen else None)
                seen.add(k)
            run = rising(seq)
            score = len(run) - 3 * sum(off(i, seq[i]) for i in run)
            if score > best_score and len(run) >= 0.5 * sum(x is not None for x in seq):
                best, best_score = {i: seq[i] for i in run}, score
    if len(best) < 0.4 * len(paragraphs):               # few numbers agree: drop those far from where the lengths put them
        slack = max(0.03, 3 / len(passages))
        best = {e: o for e, o in best.items() if off(e, o) < slack}
    points = [(0, 0)] + [(e, o) for e, o in sorted(best.items()) if e and o] + [(len(paragraphs), len(passages))]
    for (e0, o0), (e1, o1) in zip(points, points[1:]):
        span = max(1, english[e1] - english[e0])
        for e in range(e0, e1):
            at = original[o0] + (english[e] - english[e0]) / span * (original[o1] - original[o0])
            i = max(o0, min(bisect.bisect_right(original, at) - 1, max(o0, o1 - 1), len(passages) - 1))
            passages[i].english.append(paragraphs[e][1])
    return len(best) / len(paragraphs)


def cut_long_books(books):
    """Very long books in parts, each named by the refs it runs over."""
    out = []
    for b in books:
        size = sum(len(p.text) for p in b.passages)
        if size <= LONG_BOOK or len(b.passages) < 4:
            out.append(b)
            continue
        parts = round(size / 100_000)
        done, current = 0, []
        chunks = []
        for p in b.passages:
            if done >= size * (len(chunks) + 1) / parts and "(" not in p.ref:
                chunks.append(current)
                current = []
            current.append(p)
            done += len(p.text)
        chunks.append(current)
        for n, c in enumerate(chunks, 1):
            span = f"{c[0].ref.split(' ')[0]}–{c[-1].ref.split(' ')[0]}"
            label = f"{b.label}, {span}" if b.label else span
            out.append(Book(f"{b.ref}{'-' if b.ref else ''}part{n}", label, c, b.numbers))
    return out
