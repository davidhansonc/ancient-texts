"""
Calvin's French commentaries on the New Testament (Commentaires de Jehan Calvin sur le Nouveau Testament, Paris 1854-1855, archive.org
commentairesdeje01calv to 04calv), from the readings of pipeline/scans/ocr.py into data/calvin-commentaires.txt.xz.

    python made/commentaires.py DIR        (DIR holds commentairesdeje01calv.tsv.xz ... and FreGeneve1669.json of github.com/scrollmapper/bible_databases)

A page has two columns of commentary; above them, across the page, the verses, and under these in small type the edition's references,
which are left out. The Harmony of Matthew, Mark and Luke has its verses in three columns, one for each evangelist; its parts are
named after the verses that open them.
"""
import difflib
import itertools
import json
import lzma
import re
import statistics
import sys
import unicodedata
from collections import Counter
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from wordfreq import zipf_frequency

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import scan

# key, volume, last leaf, pieces before the first chapter (leaf, label), how many chapters, the first leaf of chapter 1
BOOKS = [
    ("jean", 2, 425, [], 21, 9), ("actes", 2, 957, [(427, "Préface"), (433, "Argument")], 28, 437),
    ("romains", 3, 278, [(11, "Épistre dédicatoire"), (15, "Argument")], 16, 21), ("1-corinthiens", 3, 526, [(279, "Préface"), (282, "Argument")], 16, 287),
    ("2-corinthiens", 3, 662, [(527, "Préface"), (528, "Argument")], 13, 531), ("galatiens", 3, 760, [(663, "Épistre dédicatoire"), (665, "Argument")], 6, 669), ("ephesiens", 3, 848, [(761, "Argument")], 6, 763),
    ("philippiens", 4, 64, [(9, "Argument")], 4, 11), ("colossiens", 4, 117, [(65, "Argument")], 4, 67), ("1-thessaloniciens", 4, 159, [(118, "Argument")], 5, 119),
    ("2-thessaloniciens", 4, 188, [(160, "Argument")], 3, 161), ("1-timothee", 4, 272, [(189, "Épistre dédicatoire"), (191, "Argument")], 6, 193), ("2-timothee", 4, 320, [(273, "Argument")], 4, 275),
    ("tite", 4, 355, [(321, "Épistre dédicatoire"), (322, "Argument")], 3, 323), ("philemon", 4, 364, [(356, "Argument")], 1, 357), ("hebrieux", 4, 542, [(365, "Épistre dédicatoire"), (370, "Argument")], 13, 373),
    ("1-pierre", 4, 629, [(545, "Épistre dédicatoire"), (551, "Argument")], 5, 553), ("1-jehan", 4, 701, [(630, "Argument")], 5, 631), ("jaques", 4, 750, [(702, "Argument")], 5, 703),
    ("2-pierre", 4, 787, [(751, "Argument")], 3, 753), ("jude", 4, 801, [(788, "Argument")], 1, 789),
]
HEADING = re.compile(r"\W{0,3}(?:CHAP[TI]+RE\b|CHAP\b)")
NOTE = re.compile(r"^\W{0,2}[\dkl]{1,2}\) ?\S")
FIXES = [tuple(row.replace("\\n", "\n").split("\t")) for row in (HERE / "data/commentaires-fixes.tsv").read_text("utf-8").splitlines() if row]


TITLE = re.compile(r"[^a-zà-ü]*$|\W*SUR L|(?:\W*\w{1,3} )?ÉPISTRE|ARGUMENT")


def halves(r, rows, middle):
    """A line read across both columns as its two halves."""
    if not (r.left < middle - 120 and r.right > middle + 120) or NOTE.match(r.text):
        return [r]
    bar = [m.start() for m in re.finditer(r"\s[|{}\[\]]\s", r.text)]
    share = (middle - r.left) / (r.right - r.left)
    cut = min(bar, key=lambda k: abs(k / len(r.text) - share), default=None)
    if cut is None or abs(cut / len(r.text) - share) > 0.18:
        level = sum(0 < abs(x.top - r.top) < 100 and (x.right < middle + 60 or x.left > middle - 60) and x.right - x.left > 300 for x in rows)
        if level < 4:
            return [r]
        cut = min((m.start() for m in re.finditer(" ", r.text)), key=lambda k: abs(k / len(r.text) - share), default=None)
        if cut is None:
            return [r]
    parts = r.text[:cut].strip(" |"), r.text[cut:].strip(" |")
    return [x for x in (replace(r, right=int(middle) - 15, text=parts[0]), replace(r, left=int(middle) + 15, text=parts[1])) if x.text]


def joined(rows, middle):
    """Pieces of one line read apart, put together again."""
    out = []
    for r in sorted(rows, key=lambda r: r.left):
        for i in range(len(out) - 1, -1, -1):
            a = out[i]
            over = middle and a.right < middle + 45 and r.left > middle - 45
            if abs(a.top - r.top) < 26 and -20 < r.left - a.right < 120 and not over and not (r.right - r.left < 120 and not re.search(r"[a-zé]{2}", r.text)) and not NOTE.match(r.text):
                out[i] = replace(a, right=r.right, text=a.text + " " + r.text)
                break
        else:
            out.append(r)
    return sorted(out, key=lambda r: r.top)


def spans(page):
    """Each line of a page with its kind: head (of a chapter), column, band (across the page: verses, prefaces), note."""
    rows = [r for r in page.lines if r.text.strip()]
    narrow = [r for r in rows if 0.28 * page.width < r.right - r.left < 0.45 * page.width]
    left = [r for r in narrow if (r.left + r.right) / 2 < 0.5 * page.width]
    right = [r for r in narrow if r not in left]
    middle = (statistics.median(r.right for r in left) + statistics.median(r.left for r in right)) / 2 if len(left) > 3 and len(right) > 3 else None
    if narrow:
        edges = statistics.median(r.left for r in left or right) - 130, statistics.median(r.right for r in right or left) + 130
        rows = [r for r in rows if r.right > edges[0] + 110 and r.left < edges[1] - 110]                 # specks in the margins
    rows = joined(rows, middle)
    if middle:
        rows = [half for r in rows for half in halves(r, rows, middle)]
    lefts, rights = ([r for r in rows if r.right < middle + 60], [r for r in rows if r.left > middle - 60]) if middle else ([], [])
    beside = {id(r) for a, b in ((lefts, rights), (rights, lefts)) for r in a if any(abs(x.top - r.top) < 34 for x in b)}
    mode, before, out = None, None, []
    for r in rows:
        text, height = r.text.strip(), r.top - before.top if before else 999
        if r.top < 480 and (re.match(r"\W*(?:COMMENTAIRE|SUR L|C[a-zA-Z]{2,3}\W{1,2}\s?[IVXLHUTlif]+|ARGUMENT\W*$)", text) or not re.search(r"[a-zé]{3}", text)) and len(text) < 50 and not HEADING.match(text):
            continue
        if not re.search(r"[A-Za-zé]{2}", text):
            continue
        centre = (r.left + r.right) / 2 / page.width
        wide = middle is None or r.left < middle - 120 and r.right > middle + 120
        if HEADING.match(text) and 0.36 < centre < 0.66 and len(text) < 26:
            mode = "head"
        elif NOTE.match(text) or mode == "note" and 0 < height < 72 and sum(x.top > r.top for x in rows) < 16:
            mode = "note"
        elif wide:
            mode = "band"
        elif mode in ("band", "head") and 0 < height < 95 and r.left < middle - 120 and id(r) not in beside:
            mode = "band"
        else:
            mode = "column left" if r.left < middle - 120 else "column right"
        out.append((r, mode))
        before = r
    if not middle:
        return out
    # the columns between two bands: the left one first, each from top to bottom
    bars = sorted(r.top for r, m in out if not m.startswith("column"))
    zone = lambda r: sum(b < r.top for b in bars)
    return sorted(out, key=lambda x: (x[0].top, 0, 0) if not x[1].startswith("column") else (bars[zone(x[0]) - 1] + 1 if zone(x[0]) else 0, 1 + (x[1] == "column right"), x[0].top))


def read(pages, leaves, lines=False, kinds=None):
    """[(leaf, kind, text)] of paragraphs."""
    found, last = [], None
    for leaf in leaves:
        rows = kinds[leaf] if kinds else spans(pages[leaf])
        if "-d" in sys.argv:
            for r, k in rows:
                if re.match(r"[a-zéè]", r.text) and k.startswith("column") and r.right - r.left < 800 and not any(abs(x.left - r.left) < 90 and 40 < r.top - x.top < 100 and k == j for x, j in rows):
                    print("lost", leaf, k, r.left, r.top, r.right, r.text, [(x.top, x.left, x.right, j, x.text[:30]) for x, j in rows if abs(x.top - r.top) < 110 and x is not r][:5])
        for i, (r, kind) in enumerate(rows):
            text = r.text.strip()
            if kind == "note":
                continue
            near = [x.left for x, k in rows if k == kind and abs(x.top - r.top) < 420]
            indent = r.left - (statistics.median_low(near) if len(near) > 2 else min(near))
            capital = not re.search(r"[a-zéè]{2}", text) and re.search(r"[A-ZÉ]{6}", text)
            if capital or kind == "head" or not found or not re.search(r"[a-zéè]{2}", found[-1][2]) and re.search(r"[A-ZÉ]{6}", found[-1][2]) or last != kind.split()[0] or (not (lines and kind == "band") and 30 < indent < 130 and not (found[-1][2].endswith("-") and text[:1].islower())):
                found.append([leaf, kind.split()[0], text])
            elif lines and kind == "band":
                found[-1][2] += "\n" + text
            elif re.search(r"[a-zà-ü]-$", found[-1][2]):
                found[-1][2] = found[-1][2][:-1] + text
            else:
                found[-1][2] += " " + text
            last = kind.split()[0]
    return found


def tidy(text):
    text = re.sub(r"(?<=[\w,;:.!?])\s?[*¹²³⁴⁵⁶⁷⁸⁹°]+(?=[\s,;:.!?]|$)", "", text)              # marks of the references left out
    text = re.sub(r"(?<=[a-zé]{2})[‘'’]?\d(?=[\s,;:.]|$)", "", text)
    text = re.sub(r"\s+([,.])", r"\1", text)
    text = re.sub(r"^((?:\d+ )?)[A\W]{1,2} (?=[A-Z])", r"\1", text)
    text = re.sub(r"\s[|{}\[\]](?=\s)", "", text)
    return re.sub(r"\s+", " ", text).strip()


TOKEN = r"(?:\W{0,3}\b[\dA-Zklh]{1,3}|[^\w\s]{1,2})"


ENGLISH = dict(zip([b[0] for b in BOOKS], "John,Acts,Romans,I Corinthians,II Corinthians,Galatians,Ephesians,Philippians,Colossians,I Thessalonians,II Thessalonians,I Timothy,II Timothy,Titus,Philemon,Hebrews,I Peter,I John,James,II Peter,Jude".split(",")))
OPENS = re.compile(rf"{TOKEN}\s(?=\W{{0,2}}\w)")
missing = []


def plain(text):
    """Words without accents and without the spellings in which Calvin's text and the Geneva Bible of 1669 (read with f for the long s) differ."""
    text = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    words = re.findall(r"[a-z]+", text.translate(str.maketrans("fyzvj", "sisui")))
    return [w.replace("ll", "l").replace("st", "t") for w in words]


def strip_number(line):
    opens = OPENS.match(line)
    if not opens or re.match(r"[AOÔÀÙ] ", line) or re.match(r"(?:Or|Et|Ne|Il|Je|Tu|Ce|Le|La|Si|De|Ou|Car|Les|Mon|Ils|Que|Qui|Son|Par|Sur|Ces|Non) ", line):
        return "", line
    return opens[0], line[opens.end():]


def found_in(lines, bible):
    """{line: number in bible} of the lines where the verses of bible = [(number, text)] begin; and the numbers of those not found."""
    words, begins = [], []
    for mark, line in lines:
        begins.append(len(words))
        words += plain(line)
    theirs = [plain(text) for _, text in bible]
    flat = [(v, k) for v, ws in enumerate(theirs) for k in range(len(ws))]
    place_of = {}
    for m in difflib.SequenceMatcher(None, words, [theirs[v][k] for v, k in flat], autojunk=False).get_matching_blocks():
        for d in range(m.size):
            v, k = flat[m.b + d]
            if k < 9:
                place_of.setdefault(v, []).append(m.a + d - k)
    printed = [re.sub(r"\D", "", mark) for mark, _ in lines]
    starts, at = {}, -1                                                  # verse: line
    for v, (number, _) in enumerate(bible):
        guesses = place_of.get(v, [])
        best = min(range(at + 1, len(lines)), key=lambda n: (min(abs(begins[n] - g) for g in guesses) - 2 * bool(lines[n][0]) - 2 * (printed[n] == str(number[1])), n), default=None) if guesses else None
        if best is None or min(abs(begins[best] - g) for g in guesses) > 3:
            continue
        starts[v] = at = best
    for v, (number, _) in enumerate(bible):                              # by the printed number, where the words do not show it
        if v not in starts:
            low = max((starts[u] for u in starts if u < v), default=-1)
            high = min((starts[u] for u in starts if u > v), default=len(lines))
            hit = [n for n in range(low + 1, high) if printed[n] == str(number[1])]
            if hit and (low >= 0 or high < len(lines)):
                starts[v] = hit[0]
    for v in list(starts):                                               # taken for its neighbour, though the number is plain
        n = starts[v]
        for u in (v + 1, v - 1, v + 2, v - 2):
            if printed[n] and printed[n] != str(bible[v][0][1]) and 0 <= u < len(bible) and u not in starts and printed[n] == str(bible[u][0][1]) and all((w < u) == (m < n) for w, m in starts.items() if w != v):
                starts[u] = starts.pop(v)
                break
    left = [bible[v][0] for v in range(len(bible)) if v not in starts]
    return {n: bible[v][0] for v, n in starts.items()}, left


def joined_verses(lines, number_at, now=None):
    """[[number, text]] of the lines of a band."""
    out = []
    for n, (mark, line) in enumerate(lines):
        if n in number_at:
            out.append([number_at[n], line])
        elif out:
            before = out[-1][1]
            out[-1][1] = before[:-1] + line if re.search(r"[a-zà-ü]-$", before) else before + " " + (mark + line if mark and not re.search(r"\d", mark) else line)
        else:
            out.append([None, (mark if not re.search(r"\d", mark) else "") + line])
    return out


def commented(text, here, texts, last):
    """A paragraph of the commentary with the right number of the verse whose words it opens with, and that number."""
    mark, rest = strip_number(text)
    digits = re.sub(r"\D", "", mark)
    opening = plain(rest)[:6]
    best = (0, 0, None)
    for at, n in enumerate(here) if mark else []:
        if last not in here or at >= here.index(last) - 1:
            same = max((sum(a == b for a, b in zip(opening, texts[n][k:k + 6])) for k in range(max(1, len(texts[n]) - 2))), default=0)
            best = max(best, (same + 1.5 * (digits == str(n[1])), -at, n), key=lambda x: x[:2])
    if best[2] and (best[0] >= 2.5 or best[0] >= 1.5 and digits == str(best[2][1])):
        return best[2], f"{best[2][1]} {rest}"
    return last, rest if digits and digits == mark.strip() else text


def numbered(parts, bible, place):
    """A chapter's paragraphs: the verses, told apart by the Geneva Bible of 1669, and the comments on them, with their numbers."""
    lines = [(i, *strip_number(line)) for i, (kind, text) in enumerate(parts) if kind == "band" for line in text.split("\n")]
    number_at, left = found_in([x[1:] for x in lines], [((0, n), text) for n, text in enumerate(bible, 1)])
    missing.extend(f"{place}, {n}" for _, n in left)
    texts, out, here, last, done = {}, [], [], None, 0
    for i, (kind, text) in enumerate(parts):
        if kind == "band":
            mine = [x[1:] for x in lines if x[0] == i]
            verses = joined_verses(mine, {n - done: v for n, v in number_at.items() if done <= n < done + len(mine)})
            done += len(mine)
            out += [f"{n[1]} {tidy(t)}" if n else tidy(t) for n, t in verses]
            here = [n for n, _ in verses if n] or here
            texts.update((n, plain(t)) for n, t in verses if n)
        else:
            last, text = commented(text, here, texts, last)
            out.append(tidy(text))
    return out


NAMES = re.compile(r"(MA[TI]+H|MARC|LUC)\b\W*([IVXLTUHi1l]*)")
GOSPELS = {"MA": ("Matthieu", "Matthew"), "MR": ("Marc", "Mark"), "LU": ("Luc", "Luke")}


def gutters(lines, low, high, centres):
    """The columns of a band, [(left, right)]: cut where hardly a line runs through."""
    cover = {x: sum(r.left + 6 < x < r.right - 6 for r in lines) for x in range(int(low), int(high), 8)}
    best = (1, 0)
    for x in cover:
        if low + 200 < x < high - 200:
            sides = min(max(n for y, n in cover.items() if y < x), max(n for y, n in cover.items() if y > x))
            best = min(best, (cover[x] / sides if sides > 1 else 1, x))
    if best[0] > (0.55 if any(low < c < best[1] for c in centres) and any(best[1] < c < high for c in centres) else 0.3):
        mine = [r for r in lines if low - 30 < r.left and r.right < high + 30]
        return [(statistics.median_low(r.left for r in mine), max(r.right for r in mine))] if mine else []
    return gutters(lines, low, best[1], centres) + gutters(lines, best[1], high, centres)


def pairs_of(text):
    words = plain(text)
    return set(zip(words, words[1:]))


CUTS = {665: (1044, 1676), 710: (1215, 1820), 773: (890,)}                # columns too short or too close to be told apart


def columns(lines, heads, pairs, cuts=()):
    """The lines of a band of the Harmony, each with its evangelist, told by the verses and by the heading [(name, centre)]."""
    boxes = sorted(gutters(lines, min(r.left for r in lines), max(r.right for r in lines), [h[1] for h in heads if h[2]]))
    if cuts:
        boxes = [(a + 12, b - 12) for a, b in zip((min(r.left for r in lines) - 12, *cuts), (*cuts, max(r.right for r in lines) + 12))]
    order = list(GOSPELS)
    placed = assigned(lines, dict(enumerate(boxes)))
    texts = {i: pairs_of(" ".join(r.text for r, e in placed if e == i)) for i in range(len(boxes))}
    def score(i, name):
        common = [len(texts[i] & p) for p in pairs[name]]
        size = max(1, len(texts[i]) // 20)
        return max(sum(common[k:k + size]) for k in range(len(common))) + 4 * any(h[0] == name and boxes[i][0] - 30 < h[1] < boxes[i][1] + 30 for h in heads)
    boxes = boxes[:3]
    names = max(itertools.combinations(order, len(boxes)), key=lambda c: sum(score(i, e) for i, e in enumerate(c)))
    boxes = dict(zip(names, boxes))
    return assigned(lines, boxes), boxes


def assigned(lines, boxes):
    out = []
    order = sorted(boxes, key=lambda e: boxes[e][0])
    for r in lines:
        mine = [e for e in order if min(r.right, boxes[e][1]) - max(r.left, boxes[e][0]) > 90]
        if len(mine) < 2:
            e = mine[0] if mine else min(order, key=lambda e: abs((r.left + r.right) / 2 - sum(boxes[e]) / 2))
            out.append((r, e))
            continue
        text, left = r.text, r.left
        for e, after in zip(mine, mine[1:] + [None]):
            if not after:
                out.append((replace(r, text=text.strip(" |"), left=left), e))
                break
            share = ((boxes[e][1] + boxes[after][0]) / 2 - left) / (r.right - left)
            cut = min((m.start() for m in re.finditer(" |$", text)), key=lambda k: abs(k / len(text) - share) - 0.06 * (text[k:k + 2] == " |"))
            out.append((replace(r, text=text[:cut].strip(" |"), left=left, right=int(boxes[e][1])), e))
            text, left = text[cut:], int(boxes[after][0])
    return [(r, e) for r, e in out if r.text.strip()]


def harmony(pages, bible):
    """Calvin's Harmony: [(label, paragraphs)]."""
    kinds, carried = {}, None
    pairs = {e: [pairs_of(t) for c in bible[name] for t in c] for e, (_, name) in GOSPELS.items()}
    sheet = lambda page, rows: SimpleNamespace(lines=rows, width=page.width)
    for leaf in range(29, 792):
        page = pages[leaf]
        rows = sorted([r for r in page.lines if re.search(r"\w", r.text)], key=lambda r: r.top)
        rows = [r for r in rows if not (r.top < 340 and len(r.text) < 50 and (re.search(r"COMMENT|CONCOR|SUR L|HARMON|[ÉE]VANG", r.text) or not re.search(r"[a-zé]{3}", r.text)))]
        wide = sorted((r for r in rows if r.right - r.left > 300), key=lambda r: r.left)
        edges = (wide[len(wide) // 12].left, sorted(r.right for r in wide)[-1 - len(wide) // 12]) if wide else (0, page.width)
        heads = {}
        for r in rows:
            for m in NAMES.finditer(r.text) if len(r.text) < 60 and r.top > 330 else []:
                name = {"MA": "MA", "LU": "LU"}[m[0][:2]] if m[0][:4] != "MARC" else "MR"
                top = next((t for t in heads if abs(t - r.top) < 40), r.top)
                heads.setdefault(top, []).append((name, r.left + (r.right - r.left) * (m.start() + m.end()) / 2 / len(r.text), bool(m[2])))
        heads = {t: h for t, h in heads.items() if len(h) > 1 or sum(abs(r.top - t) < 35 for r in rows) == 1}
        out, at = [], 0                                                  # at: the first row not yet placed
        def band(start, boxes=None, names=None):
            end, top = start, rows[start].top if start < len(rows) else 0
            while end < len(rows) and rows[end].top - top < 93 and not NOTE.match(rows[end].text) and not any(abs(rows[end].top - t) < 40 for t in heads):
                top = max(top, rows[end].top)
                end += 1
            mine = rows[start:end]
            if not mine:
                return end, None
            placed, boxes = (assigned(mine, boxes), boxes) if boxes and len(mine) < 9 else columns(mine, names or [(e, sum(b) / 2, True) for e, b in boxes.items()], pairs, CUTS.get(leaf, ()) if names else ())
            out.extend((replace(r, text=f"{e}\t{r.text}"), "band") for r, e in placed)
            return end, boxes
        if carried and rows:
            old, boxes = carried
            first = [r for r in rows if r.top < rows[0].top + 300][:9]
            half = (edges[0] + edges[1]) / 2
            fits = lambda r, box: (abs(r.left - box[0]) < 45 or abs(r.left - box[0] - 62) < 35) and abs(r.right - box[1]) < 60
            body = sum(fits(r, b) for r in first for b in ((edges[0], half - 20), (half + 30, edges[1])))
            best = max(((sum(any(fits(r, b) for b in boxes2.values()) for r in first), -i, boxes2) for i, shift in enumerate((edges[0] - old[0], edges[1] - old[1])) for boxes2 in [{e: (a + shift, b + shift) for e, (a, b) in boxes.items()}]), key=lambda x: x[:2])
            if best[0] > body:
                at, _ = band(0, boxes=best[2])
        carried = None
        for top in sorted(heads) + [None]:
            upto = next((i for i, r in enumerate(rows) if top is not None and r.top > top - 40), len(rows))
            if upto > at:
                out += [(r, "column left" if k in ("band", "head") else k) for r, k in spans(sheet(page, rows[at:upto]))]
            if top is None:
                break
            out.append((replace(rows[upto], text="PARTIE"), "head"))
            start = next((i for i, r in enumerate(rows) if r.top > top + 30), len(rows))
            at, boxes = band(start, names=heads[top])
            rest = rows[at:]
            if boxes and all(NOTE.match(r.text) or r.top > page_foot(rows) for r in rest):
                carried = edges, boxes
        kinds[leaf] = out
        if "-h" in sys.argv:
            print(leaf, len(heads), {e: tuple(map(int, b)) for e, b in (carried or (0, {}))[1].items()})
    parts = []
    for leaf, kind, text in read(pages, list(kinds), True, kinds):
        if kind == "head":
            parts.append([])
        elif parts:
            parts[-1].append((kind, text, leaf))
        elif not (TITLE.match(text) and len(text) < 70):
            parts.append([(kind, text, leaf)])
    return [section(part, bible) for part in parts if part]


def page_foot(rows):
    return rows[-1].top - 60


def section(part, bible):
    verses = {}                                                          # evangelist: its lines
    for kind, text, leaf in part:
        if kind == "band":
            for row in text.split("\n"):
                e, line = row.split("\t", 1)
                verses.setdefault(e, []).append(strip_number(line))
    shown, texts, label = [], {}, []
    for e in [e for e in GOSPELS if e in verses]:
        mine, book = set(), bible[GOSPELS[e][1]]
        mine = plain(" ".join(line for _, line in verses[e]))
        pairs = set(zip(mine, mine[1:]))
        whole = [((c, n), t) for c, chapter in enumerate(book, 1) for n, t in enumerate(chapter, 1)]
        common = [len(pairs & set(zip(w, w[1:]))) for _, t in whole for w in [plain(t)]]
        size = max(1, round(len(mine) / 24))
        first = max(range(len(whole)), key=lambda i: (sum(common[i:i + size]), -i))
        near = whole[max(0, first - 5):first + size + 5]
        for around in (6, 4):                                            # the run of verses that stands here, without stray likenesses
            number_at, _ = found_in(verses[e], near)
            index = {n: i for i, (n, _) in enumerate(near)}
            runs = []
            for i in sorted(index[n] for n in number_at.values()):
                if runs and i - runs[-1][-1] <= around:
                    runs[-1].append(i)
                else:
                    runs.append([i])
            run = max(runs, key=len, default=[])
            number_at = {k: n for k, n in number_at.items() if index[n] in run}
            if run:
                near = near[max(0, run[0] - 4):run[-1] + 5]
        got = sorted(set(number_at.values()))
        missing.extend(f"{GOSPELS[e][0]} {c}, {n}" for (c, n), _ in near if got and got[0] < (c, n) < got[-1] and (c, n) not in got)
        for n, t in joined_verses(verses[e], number_at):
            shown.append((GOSPELS[e][0], n, t))
            if n:
                texts[(e, *n)] = plain(t)
        if got:
            label.append(f"{GOSPELS[e][0]} {got[0][0]}, {got[0][1]}")
        else:
            print("no verse of", e, part[0][2], verses[e][:3])
    out = []
    several = len({name for name, _, _ in shown}) > 1
    for i, (name, n, t) in enumerate(shown):
        out.append((f"{name} " if several and (i == 0 or shown[i - 1][0] != name) else "") + (f"{n[1]} " if n else "") + tidy(t))
    here, last = [(e, n) for e, _, n in texts], None
    here = [(k[0] + str(k[1]), k[2]) for k in texts]
    words = {(k[0] + str(k[1]), k[2]): w for k, w in texts.items()}
    for kind, text, _ in part:
        if kind != "band":
            _, text = commented(text, here, words, None)
            out.append(tidy(text))
    return " · ".join(label), out, part[0][2]


RULES = [(re.compile(a), b) for a, b in [
    (r"\bete\b(?=\.|,? [A-ZÉ])", "etc"), (r"\b(?:ll|I\]|!l|IH|Jl|I1|1l|l1)(?=\s)", "Il"), (r"(?<![,\d] )(?<!v\. )\b(?:11|1]) (?=[a-zà-ü])", "Il "), (r"(?<=[.?!] )(?:1|H|I) (?=(?:est|y|a|n’|n'|s’|s'|ne|dit|faut|m’|monstre)\b)", "Il "),
    (r"\b(?:Hs|lls|IIs|Jls|Jils)\b", "Ils"), (r"\bIN (?=[a-z])", "Il "), (r"\b(?:Ft|Fl|El|Æt|E[lt]t)\b(?! [IVX])", "Et"), (r"\bJ(?=(?:ut|ust|urent|ait|aire|aites|aut|eit|eirent|oy|euvent|ils|emme|emmes|aisoit|aisant|ormer|aict|orce)\b)", "f"),
    (r"\bF’(?=[a-z])", "l’"), (r"(?<=\b[lL])[?*](?=’)", ""), (r"(?<=’)’", ""), (r"(?<=[a-zé])- -(?=[a-zé])", "-"),
    (r"(?<=\b[yY] )[àâ]\b", "a"), (r"(?<=\b(?:il|Il|on|On) )à\b(?= (?:\w+é|est|dit|fait|mis|receu|voulu|peu|eu|fall?u|pleu|donné|bien|point|aussi|esté)\b)", "a"), (r"\b((?:qui|Qui|les|luy|leur) )à\b(?= (?:\w+é|dit|fait|faict|faits|mis|receu|voulu|peu|eu|pleu|esté|commandé)\b)", r"\1a"), (r"(?<=\b[nl]’)à\b", "a"),
    (r"(?<=[a-zé])[»©®‘!](?=[\s,;:.])(?<![a-z]! )", lambda m: m[0] if m[0] == "!" else ""), (r"\bot\b", "et"), (r"(?<=[,;:.] )el (?=[a-z])", "et "),
]]
SWAPS = [(a, b) for pair in "e c,t l,n u,i l,f t,f s,é e,è e,à a,j f,r n,o c,h b,m in,u ii,ce cc,ct et,d cl,a u,v y".split(",") for a, b in (pair.split(), pair.split()[::-1])] + [("j", "s"), ("fl", "st"), ("ii", "u")]


def mend(text):
    """Small misreadings of letters, righted where one such letter turns a word that stands nowhere else into one this book uses all the time."""
    for a, b in RULES:
        text = a.sub(b, text)
    words = Counter(re.findall(r"[^\W\d_]+", text))
    low = Counter()
    for w, n in words.items():
        low[w.lower()] += n
    now = {}
    for word, n in words.items():
        w = word.lower()
        if len(w) < 3 or w in ("manié", "vens", "nuy", "pune", "perclus", "ort") or word.isupper() or low[w] > 6 and not (w.startswith("sainet") or w == "yei") or low[w] > 1 and zipf_frequency(w, "fr") > 2.2 or zipf_frequency(w, "fr") > 3:
            continue
        made = {w[:i] + b + w[i + len(a):] for a, b in SWAPS for i in range(len(w)) if w.startswith(a, i)}
        best = max(made, key=lambda v: (low[v], v), default=w)
        best = {"sainet": "sainct", "sainets": "saincts"}.get(best, best)
        if low[best] >= max(12, 15 * low[w]) or w.startswith("sainet") or w == "yei":
            now[word] = best.capitalize() if word[0].isupper() else best
    print(len(now), "words righted,", sum(words[w] for w in now), "times")
    if "-v" in sys.argv:
        print(list(now.items())[::max(1, len(now) // 120)])
    return re.sub(r"(?m)^##.*|[^\W\d_]+", lambda m: now.get(m[0], m[0]), text)


def main(folder):
    volumes = {v: {p.leaf: p for p in scan.reread(Path(folder) / f"commentairesdeje{v:02d}calv.tsv.xz")} for v in (1, 2, 3, 4)}
    bible = {b["name"]: [[v["text"] for v in c["verses"]] for c in b["chapters"]] for b in json.loads((Path(folder) / "FreGeneve1669.json").read_text("utf-8"))["books"]}
    gospels = bible
    bible = {key: bible[name] for key, name in ENGLISH.items()}
    out = ["## harmonie\tCommentaires, Paris 1854-1855", "# Argument"]
    first = volumes[1]
    out += [tidy(t) for _, _, t in read(first, range(25, 29)) if not TITLE.match(t)]
    for label, texts, leaf in harmony(first, gospels):
        if not label:                                                    # the title
            continue
        out += [f"# {label}", *texts]
        if "-v" in sys.argv:
            print(leaf, label)
    for key, v, last, before, count, first in BOOKS:
        pages = volumes[v]
        out.append(f"## {key}\tCommentaires, Paris 1854-1855")
        for i, (leaf, label) in enumerate(before):
            end = before[i + 1][0] if i + 1 < len(before) else first
            out.append(f"# {label}")
            texts = [t for _, _, t in read(pages, [n for n in range(leaf, max(end, leaf + 1)) if n in pages])]
            begin = next((i for i, t in enumerate(texts[:12]) if re.match(r"\W*ARGUMENT", t)), 0)
            out += [tidy(t) for t in texts[begin:] if not TITLE.match(t) and not (len(t) < 90 and re.search(r"[A-ZÉ]{5}", t))]
        found = [[]] if count == 1 else []
        for leaf, kind, text in read(pages, [n for n in range(first, last + 1) if n in pages], True):
            if kind == "head":
                found.append([])
                print(key, leaf, text) if "-v" in sys.argv else None
            elif found and not (len(text) < 90 and (TITLE.match(text) or re.search(r"[A-ZÉ]{6}", text))):
                found[-1].append((kind, text))
        for number, parts in enumerate(found, 1):
            out += [f"# Chapitre {number}", *numbered(parts, bible[key][number - 1], f"{key} {number}")]
        if len(found) != count:
            print(key, len(found), "chapters of", count)
    text = "\n".join(out) + "\n"
    print(len(missing), "verses not found:", *missing, sep="; ")
    text = mend(text)
    for old, new in FIXES:
        if text.count(old) != 1:
            print("not once:", text.count(old), old)
        text = text.replace(old, new)
    (HERE / "data/calvin-commentaires.txt.xz").write_bytes(lzma.compress(text.encode(), preset=9))


if __name__ == "__main__":
    main(sys.argv[1])
