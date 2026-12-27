#!/usr/bin/env python3
"""
Where the sections of an English translation begin in a scan of the original that does not number them.

    align(english, book, start, end)   ->  [(section, leaf, opening words, score)]

`english` is [(label, text)]. Sentences are paired by their length and by the words the two languages share (names, and what
English took from Latin or has in common with German), so the result has to be read over; it is kept in data/chapters.
"""
import math
import re
import statistics
from collections import Counter

FOLD = str.maketrans("vjykzüäöß", "uiicsuaos")


def stems(text):
    words = re.findall(r"[a-zäöüß]{4,}", text.lower().replace("æ", "e").replace("ae", "e").replace("œ", "e").replace("oe", "e").replace("ph", "f").replace("th", "t"))
    return {w.translate(FOLD)[:5] for w in words}


def sentences(text, marks=()):
    """[(offset, sentence)], at least 30 letters long; one begins at every mark."""
    if marks:
        cuts = sorted({0, *marks, len(text)})
        return [(a + at, s) for a, b in zip(cuts, cuts[1:]) for at, s in sentences(text[a:b])]
    out, begin = [], 0
    for m in re.finditer(r"[.?!:][\"”’)]* +(?=[A-ZÄÖÜ“\"‘(—])", text):
        if m.end() - begin > 30:
            out.append((begin, text[begin:m.end()]))
            begin = m.end()
    if text[begin:].strip():
        out.append((begin, text[begin:]))
    return out


def running(book, start, end, junk):
    """The scan's text in one string, the leaf of every offset where a line begins, and the offsets of indented lines."""
    text, places, indented = "", [], []
    for leaf in range(start[0], end + 1):
        page = book[leaf - 1].lines
        lines = [l.text.strip() for l in page]
        edge = statistics.median(l.left for l in page)
        width = max(l.right for l in page) - edge
        inner = {l.text.strip() for a, l in zip([None] + page, page) if 0.03 * width < l.left - edge < 0.15 * width
                 and (a is None or a.left - edge < 0.03 * width) and re.match(r"\W?[A-ZÄÖÜ]", l.text.strip())}
        note = next((n for n, l in enumerate(lines) if n > 0.4 * len(lines) and re.match(r"\W?[1li*]\) ", l)), len(lines))
        lines = lines[:note]
        while lines and junk(lines[0]):
            lines.pop(0)
        if leaf == start[0]:
            lines = lines[next(n for n, l in enumerate(lines) if l.startswith(start[1])):]
        for l in lines:
            places.append((len(text), leaf))
            if l in inner and not re.search(r"[\w,-] ?$", text):
                indented.append(len(text))
            text = text + l + " " if not l.endswith("-") else text + l[:-1]
    return text, places, indented


BEADS = [(1, 1), (1, 0), (0, 1), (1, 2), (2, 1), (2, 2), (1, 3), (3, 1)]


def align(english, book, start, end, junk=lambda l: False, band=250):
    text, places, indented = running(book, start, end, junk)
    theirs = sentences(text, indented)
    ours, first = [], {}
    for label, body in english:
        first[len(ours)] = label
        ours += [s for _, s in sentences(body)]
    a, b = [stems(s) for s in ours], [stems(s) for _, s in theirs]
    seen_a, seen_b = Counter(w for s in a for w in s), Counter(w for s in b for w in s)
    weight = {w: 1 / math.sqrt(seen_a[w] * seen_b[w]) for w in seen_a if w in seen_b}
    ratio = sum(len(s) for _, s in theirs) / sum(map(len, ours))
    N, M = len(ours), len(theirs)
    opens = {j for j, (at, _) in enumerate(theirs) if at in set(indented)}
    best, back = [dict() for _ in range(N + 1)], [dict() for _ in range(N + 1)]
    best[0][0] = 0
    along_a, along_b = [0], [0]
    for s in ours:
        along_a.append(along_a[-1] + len(s) * ratio)
    for _, s in theirs:
        along_b.append(along_b[-1] + len(s))
    for i in range(N + 1):
        middle = M * i // N
        for j in range(max(0, middle - band), min(M, middle + band) + 1):
            top, how = best[i].get(j, -1e9), back[i].get(j)
            for x, y in BEADS:
                if i < x or j < y or j - y not in best[i - x]:
                    continue
                score = best[i - x][j - y]
                la, lb = along_a[i] - along_a[i - x], along_b[j] - along_b[j - y]
                if x and y:
                    shared = set().union(*a[i - x:i]) & set().union(*b[j - y:j])
                    score += 3 * sum(min(1, 3 * weight.get(w, 0)) for w in shared) - 4 * abs(math.log((la + 20) / (lb + 20))) - 0.7 * (x + y - 2)
                else:
                    score -= 2.5
                if score > top:
                    top, how = score, (x, y)
            if how and i in first:          # a section most often begins a paragraph
                top += 2 if j in opens else -1
            if how or i == j == 0:
                best[i][j], back[i][j] = max(top, 0 if i == j == 0 else top), how
    at, i, j = {}, N, max(best[N], key=best[N].get)
    while i or j:
        x, y = back[i][j]
        i, j = i - x, j - y
        at[i] = (j, x, y, best[i + x][j + y] - best[i][j])
    out = []
    for n, label in first.items():
        k = next(k for k in range(n, N) if k in at)
        j = min(at[k][0], M - 1)
        offset, words = theirs[j]
        leaf = max(p for p in places if p[0] <= offset)[1]
        near = [at[m][3] for m in range(n, min(n + 6, N)) if m in at]
        out.append((label, leaf, " ".join(words.split()[:8]), round(sum(near) / len(near), 1)))
    return out
