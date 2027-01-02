"""Where each printed line of Niese's Josephus stands in the text the app has: its words, with their sections."""
import bisect
import re
import sqlite3
import unicodedata
from collections import Counter
from dataclasses import dataclass
from difflib import SequenceMatcher

URN = "urn:cts:greekLit:tlg0526.tlg00%d.perseus-grc2"
VOLUMES = {1: [(1, range(1, 6))], 2: [(1, range(6, 11))], 3: [(1, range(11, 16))], 4: [(1, range(16, 21)), (2, None)], 5: [(3, None)], 6: [(4, None)]}


@dataclass
class Token:
    text: str
    key: str
    place: tuple        # work, book, section


def key(s):
    """Letters only, no accents; the letters a scan confuses or prints otherwise are one."""
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^\w]|[\d_ʼ]", "", s.translate(str.maketrans("ςϑϰφϕ", "σθκφφ")))


def volume(db, n):
    con, out = sqlite3.connect(db), []
    for work, books in VOLUMES[n]:
        for book, ref, text in con.execute("""select b.ref, p.ref, p.text from works w join books b on b.work_id = w.id join passages p on p.book_id = b.id
                                              where w.urn = ? order by b.ord, p.ord""", (URN % work,)):
            if books is None or int(book) in books:
                out += [Token(t, key(t), (work, book or "", ref)) for t in text.split() if key(t)]
    return out


def increasing(pairs):
    """The longest run of pairs that go forward in both texts."""
    tails, back, at = [], {}, []
    for i, (_, b) in enumerate(pairs):
        k = bisect.bisect_left(tails, b)
        tails[k:k + 1], at[k:k + 1] = [b], [i]
        back[i] = at[k - 1] if k else None
    out, i = [], at[-1] if at else None
    while i is not None:
        out.append(pairs[i])
        i = back[i]
    return out[::-1]


def grams(words, n=3):
    seen = Counter(tuple(words[i:i + n]) for i in range(len(words) - n + 1))
    return {tuple(words[i:i + n]): i for i in range(len(words) - n + 1) if seen[tuple(words[i:i + n])] == 1}


def lines(pages, tokens):
    """(leaf, line) -> the numbers of its first word and of the first word after it, for the lines found in the text."""
    words, starts = [], {}
    for page in pages:
        if page.rule is None:
            continue
        rows, number = page.text["Greek@1"] or page.text["grc@1"], 0
        edge = sorted(ws[0].left for _, ws in rows)[len(rows) // 2] if rows else 0
        for _, ws in rows:
            greek = [w.text for w in ws if len(re.findall(r"[\u0370-\u03ff\u1f00-\u1fff]", w.text)) > len(w.text) / 2 and key(w.text)]
            if sum(map(len, greek)) < (4 if ws[0].left < edge + 120 else 8):
                continue
            number += 1
            starts[page.leaf, number] = len(words)
            joined = bool(words) and words[-1].endswith("-")
            for i, w in enumerate(greek):
                if i == 0 and joined:
                    words[-1] = words[-1][:-1] + w
                    starts[page.leaf, number] = len(words) - 1      # the divided word belongs to both lines
                else:
                    words.append(w)
    printed, stored = [key(w) for w in words], [t.key for t in tokens]
    a, b = grams(printed), grams(stored)
    anchors = increasing(sorted((i, b[g]) for g, i in a.items() if g in b))
    pairs = {}
    for (i, j), (i2, j2) in zip([(0, anchors[0][1] - anchors[0][0])] + anchors, anchors + [(len(printed), min(len(stored), anchors[-1][1] + len(printed) - anchors[-1][0]))]):
        j = max(j, 0)
        if i2 - i < 2000 and j2 - j < 2000:
            for x, y, size in SequenceMatcher(None, printed[i:i2], stored[j:j2], autojunk=False).get_matching_blocks():
                pairs.update({i + x + k: j + y + k for k in range(size)})
    known = sorted(pairs)

    def where(i):
        k = bisect.bisect_left(known, i)
        if k < len(known) and known[k] == i:
            return pairs[i]
        sides = [x for x in known[max(0, k - 1):k + 1] if abs(x - i) < 12]
        if not sides:
            return None
        x = min(sides, key=lambda x: abs(x - i))
        return pairs[x] + i - x

    places = {}
    order = sorted(starts)
    for n, at in enumerate(order):
        first = where(starts[at])
        after = where(starts[order[n + 1]]) if n + 1 < len(order) else None
        if first is not None:
            places[at] = (max(first, 0), min(after + 1 if after and 0 < after - first < 20 else first + 10, len(tokens)))
    return places, len(known) / max(1, len(printed))
