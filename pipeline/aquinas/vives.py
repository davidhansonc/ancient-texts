"""The volumes of Thomas's Opera omnia (Paris: Vivès, 1871-80) as reread from the scans, line by line and paragraph by
paragraph, without running heads, notes in the margin, the editors' footnotes and their summaries of each article.

The rereadings (pipeline/scans) give for every line its leaf, place on the page and text. A page has two columns; what
Thomas wrote stands in larger type and wider apart than what the editors added at the foot.
"""
import difflib
import lzma
import re
import statistics
import unicodedata
from collections import Counter, defaultdict, namedtuple

Line = namedtuple("Line", "x0 y0 x1 y1 text")
# kind: "head" (centred), "para" (indented, opens a paragraph), "more" (goes on) or "small" (the editors)
Row = namedtuple("Row", "leaf column y kind text")
WIDTH = 1325                 # every volume is brought to columns of this width: lines of text are then about 77 apart, notes 63


def leaves(path):
    out = defaultdict(list)
    for r in lzma.open(path, "rt", encoding="utf-8"):
        f = r.rstrip("\n").split("\t")
        if len(f) >= 9:
            out[int(f[0])].append(Line(int(f[3]), int(f[4]), int(f[5]), int(f[6]), f[8]))
    widths = Counter((l.x1 - l.x0) // 10 for p in out.values() for l in p if len(l.text) > 35 and l.x1 - l.x0 < 1500)
    scale = WIDTH / (max(widths, key=lambda k: widths[k - 1] + widths[k] + widths[k + 1]) * 10 + 5)
    return {n: [Line(*(round(v * scale) for v in l[:4]), l.text) for l in p] for n, p in out.items()}


def leaning(points, share):
    """The edge of a column as a function of the height on the page, since pages lie askew."""
    points = sorted(points)
    n = max(1, len(points) // 6)
    knots = []
    for i in range(0, len(points), n):
        part = points[i:i + n]
        knots.append((statistics.mean(y for y, _ in part), sorted(x for _, x in part)[int(len(part) * share)]))
    my, mx = statistics.mean(y for y, _ in knots), statistics.mean(x for _, x in knots)
    slope = sum((y - my) * (x - mx) for y, x in knots) / (sum((y - my) ** 2 for y, _ in knots) or 1)
    return lambda y: mx + slope * (y - my)


def columns(lines):
    """[(lines, left edge, right edge)] of the two columns, or nothing for a page that is not set in columns."""
    full = [l for l in lines if 900 < l.x1 - l.x0 < 1500 and len(l.text) > 25]
    if len(full) < 8:
        return []
    middle = (min(l.x0 for l in full) + max(l.x1 for l in full)) / 2
    sides = [l for l in full if l.x0 + l.x1 < 2 * middle], [l for l in full if l.x0 + l.x1 >= 2 * middle]
    if min(map(len, sides)) < 3:
        return []
    edges = [(leaning([(l.y0, l.x0) for l in s], .4), leaning([(l.y0, l.x1) for l in s], .5)) for s in sides]
    out = [([], *e) for e in edges]
    for l in lines:
        for column, left, right in out:
            inside = min(l.x1, right(l.y0)) - max(l.x0, left(l.y0))
            if inside > 25 and (inside > .8 * (l.x1 - l.x0) - 30 or l.x1 - l.x0 < 260 and inside > .4 * (l.x1 - l.x0)):
                column.append(l)
                break
    for column, *_ in out:                                       # a line read in two pieces is one again
        column.sort(key=lambda l: l.y0)
        k = 1
        while k < len(column):
            a, b = sorted(column[k - 1:k + 1])
            if abs(a.y0 + a.y1 - b.y0 - b.y1) < 60 and b.x0 > a.x1 - 15 and b.x0 - a.x1 < 120:
                column[k - 1:k + 1] = [Line(a.x0, min(a.y0, b.y0), b.x1, max(a.y1, b.y1), f"{a.text} {b.text}")]
            else:
                k += 1
    return out


def smallness(column):
    """For each line how much it looks like small type (above 0) or like the text (below 0)."""
    out = []
    for i, l in enumerate(column):
        width, v = l.x1 - l.x0, 0
        if width > 450:
            v += max(-1, min(1, (len(l.text) / width - .034) / .0035))
        steps = [column[j].y0 - column[j - 1].y0 for j in (i, i + 1) if 0 < j < len(column)]
        steps = [d for d in steps if 45 < d < 92]
        if steps:
            v += 1.3 * max(-1, min(1, (70 - statistics.mean(steps)) / 7))
        out.append(v)
    return out


HEADING = re.compile(r"(?i)^\W*(?:[AÀ]R[TY]\w{0,3}[CGO]?U\w{1,3}|QU?.{0,3}[SŒ]T\w{1,3}|LE[CG]TI[O0]|CAP(?:UT|ITULUM)|DISTINCTI[O0]|SOLUTI[O0]|QU.STIUNC\w+)\s+\S+")
TITLE = re.compile(r"\W*(?:ARTIC|QU.?ST)[A-Z]{2,4} [A-Z1|!\]}l]{1,12}\W{0,3}\w?\W?$")
SUMMARY = re.compile(r"\W*(?:[Cc]o[a-zA-Z]{0,3}[A-Z][a-z]\S*|(?i:c[o0]\S{3,11}[.,]?\s*[—–-]+ ))")
NOTE = re.compile(r"\W*[1-9SI?]?\s?\W*(?:Non est [A-Z]|Cod, |Ita (?:cod|edit|mss)|(?:In |Sic )?Parm\.|Al\. ?[,:]|Nicola[iï]|Codd?\. )")


OPENING = re.compile(r"\W*(?:Respond\w+ dic|Sed contra|[A-Z]?d \w+um (?:ergo )?(?:dic|sic)|[\dSIl]{1,3}[.,]? ?Pr[æe]terea|[1-9]\d?[.,] (?:Item|Sed|Ulter)|S\w{4,6}[oO] ?[IVl1]{0,3}\. ?—)")


def tidy(s):
    """Without the marks that point to the editors' notes, and without accents, which only specks have put there."""
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).translate(str.maketrans("ıđłøĳ", "idlox"))
    s = re.sub(r"\s*[*^~`|_<>\\=“”‘]+\d?|(?<=\w)[!¹²³⁴⁵](?=[\s,.;:]|$)|(?<=[a-zæœ])['’\"°®?](?=[\s.,;:][ a-zæœ]|[.,;:]?$)", " ", s)
    s = re.sub(r"\s*\([a-z0¢]\)(?=[\s.,;:]|$)", "", s)
    s = re.sub(r"(?<=[a-zæœ.,;:])\s+[!'’\"é»]$", "", s) if "«" in s or not s.endswith("»") else s
    return re.sub(r"\s+(?=[.,])", "", re.sub(r"\s+", " ", s)).strip()


ACROSS = re.compile(r"^.{0,6}?\b(LE.TI[O0]|CAPUT|PSALM\w+|PRO[ŒEÆ]\w+|PROLOG\w+|LIBER|PR[ÆE]FATIO|EXPOSITIO|ARGUMENT\w+|SERMO|DISTINCTI[O0]|(?:QUADR|QUINQU|SEX|VI|TRI)A?GESIM\w+|TRACTATUS|EPISTOLA|DIVISIO)\b")


# A heading with specks of the margin read as part of it, "SAR CAPUT QUINTUM", "CAPUT SECUNDUM. t AN."
SPECKED = re.compile(r"\W*(?:\w{1,3}\W+){0,2}((?:CAPUT|DISTINCTI[O0])(?:\W+[A-Z]{4,}){0,2}\W+[A-Z]*U[MS]\b\.?"
                     r"|(?:CAPUT|PSALMUS?|DISTINCTI[O0])\b(?:\W+[A-Z]{4,})*(?:\W+[IVXLYJ1]{1,8}\b)?\.?)(?:\W+\w{1,3}\b){0,2}\W*$")


def whole_headings(lines):
    """"CAPUT" and "SECUNDUM", read as two lines at the same height, are one heading."""
    caput = lambda t: re.sub(r"^\W{0,3}[CG]\W?A ?P ?[UI] ?T ?\W?(?=[A-Z ]|$)", "CAPUT ", t).strip() if t.isupper() and len(t) < 50 else t
    out = [l._replace(text=caput(l.text)) for l in sorted(lines, key=lambda l: l.x0)]
    for i in range(len(out)):
        l = out[i]
        if l is None or not re.match(r"\W*(CAPUT|LE.TIO|PSALMUS)\b[^a-z]*$", l.text) or re.search(r"\d", l.text):
            continue
        for j in range(i + 1, len(out)):
            r = out[j]
            if r and abs(r.y0 + r.y1 - l.y0 - l.y1) < 60 and -20 < r.x0 - l.x1 < 200 and re.match(r"[^a-z]+$", r.text) and r.y1 - r.y0 < 130:
                l = out[i] = Line(l.x0, l.y0, r.x1, max(l.y1, r.y1), f"{l.text} {r.text}")
                out[j] = None
    return [l for l in out if l]


def bands(lines, sides):
    """[(heading, columns)]: a page whose headings run across both columns, stretch by stretch; what the heading is followed by
    in small type, the words of Scripture that are to be explained, is a stretch of its own."""
    middle = (sides[0][2](1800) + sides[1][1](1800)) / 2
    lines = [l._replace(text=re.sub(r"1\b", "I", m[1])) if l.y0 > 380 and l.x1 - l.x0 > 200 and (m := SPECKED.match(l.text)) else l for l in lines]
    heads = sorted((l for l in lines if l.y0 > 380 and l.x0 < middle - 25 and l.x1 > middle + 25
                    and (abs((l.x0 + l.x1) / 2 - middle) < 260 or SPECKED.match(l.text))
                    and ACROSS.match(l.text) and not re.search(r"\d\W*$", l.text)), key=lambda l: l.y0)
    if not heads:
        return [(None, sides)]
    out = []
    edges = [0, *(h.y0 for h in heads), 10 ** 6]
    for h, y, z in zip([None, *heads], edges, edges[1:]):
        part = [([l for l in c if y <= (l.y0 + l.y1) / 2 < z and not (h and l[:4] == h[:4])], left, right) for c, left, right in sides]
        cut = 0
        for c, *_ in part if h else ():
            for l, s in zip(c, smallness(c) if len(c) > 1 else ()):
                if s <= 0 and len(l.text) > 12:
                    break
                if len(l.text) > 12:
                    cut = max(cut, l.y0)
        if cut:
            out.append((h, [([l._replace(text="\x00" + l.text) for l in c if l.y0 <= cut + 5], left, right) for c, left, right in part]))
            out.append((None, [([l for l in c if l.y0 > cut + 5], left, right) for c, left, right in part]))
        else:
            out.append((h, part))
    return out


def rows(path, small_text=lambda leaf: False):
    """[Row] of a volume in reading order."""
    out, before, short = [], "", False
    for leaf, lines in sorted(leaves(path).items()):
        lines = whole_headings(lines)
        sides = columns([l for l in lines if re.search(r"\w", l.text)])
        for head, part in bands(lines, sides) if sides else ():
          if head:
            out.append(Row(leaf, 0, head.y0, "head", tidy(head.text)))
            before = ""
          for side, (column, left, right) in enumerate(part):
            if column and column[0].text[0] == "\x00":            # Scripture
                for l in column:
                    text = tidy(l.text[1:])
                    out.append(Row(leaf, side, l.y0, "more" if before else "para", text))
                    before = text
                continue
            column = [l for l in column if len(re.sub(r"\W", "", l.text)) > 1 or l.x1 - l.x0 > 200]
            column = [l for l in column if l.y0 >= 290 or l.x1 - l.x0 > 700 and re.search("[a-z]{4}", l.text)]
            if not column:
                continue

            def centred(l):
                a, b = l.x0 - left(l.y0), right(l.y0) - l.x1
                return a > 130 and b > 130 and abs(a - b) < 160
            score = smallness(column)
            blocks = []
            for k, l in enumerate(column):
                if not k or l.y0 - column[k - 1].y0 > 100:
                    blocks.append([])
                blocks[-1].append(k)
            notes = False                                        # past the text, at the foot of the page
            for block in blocks:
                small = set()
                total = best = 0                                 # where the notes begin in this block
                for q in range(len(block) - 1, -1, -1):
                    total += score[block[q]]
                    if total > best:
                        best, begins = total, q
                if best >= 2.5 and len(block) - begins >= 3:
                    gap = {q: column[block[q]].y0 - column[block[q - 1]].y0 for q in range(max(1, begins - 2), min(len(block), begins + 4))}
                    wide = max(gap, key=gap.get, default=0)
                    small.update(range(wide if gap and gap[wide] >= 87 else begins, len(block)))
                if sum(score[k] for k in block) > .5 * len(block):
                    small.update(range(len(block)))
                for q, k in enumerate(block):
                    if NOTE.match(column[k].text) and sum(score[x] for x in block[q:]) > -.4 * (len(block) - q):
                        small.update(range(q, len(block)))
                    if SUMMARY.match(column[k].text):            # to the end of the block, or until the text goes on
                        end = next((e for e in range(q + 1, len(block)) if OPENING.match(column[block[e]].text)), len(block))
                        small.update(range(q, end))
                mean = sum(score[k] for k in block) / len(block)
                if notes and not (len(block) > 4 and mean < -.8):
                    small.update(range(len(block)))
                if len(small) > 1 and len(block) - 1 in small and not any(SUMMARY.match(column[k].text) for k in block):
                    notes = True
                for q, k in enumerate(block):
                    l = column[k]
                    if q not in small or HEADING.match(l.text) and (centred(l) or TITLE.match(l.text)):
                        kind = "head" if centred(l) or TITLE.match(l.text) else "para" if 38 < l.x0 - left(l.y0) < 170 else "more"
                    else:
                        kind = "small"
                    text = l.text if kind == "small" else tidy(l.text)
                    if kind == "more" and re.search(r"[.?!»:;]\W*$", before) and (OPENING.match(text) or short and re.match(r"\W*[\dA-ZÆ]", text) and before[-1] in ".?!»"):
                        kind = "para"
                    if kind == "more" and len(re.sub(r"\W", "", text)) < 4 and re.search(r"[.?!»]\W*$", before) and not text.endswith("."):
                        continue                                 # specks after the end of a paragraph
                    if kind != "small":
                        before, short = text, right(l.y0) - l.x1 > 150
                    out.append(Row(leaf, side, l.y0, kind, text))
    return [r for r in out if r.text]


def ended(text):
    """A finished paragraph, without the specks read after its last word."""
    return re.sub(r"(?<=\w\w),$", ".", re.sub(r"(?<=[.?!»])\s+(?!»)[^\w»]*\w{0,3}[^\w.»]*$|(?<=[.?!»])\W*[:;,'’!]+$", "", text))


def join(text, line):
    """A line added to the text before it; a word broken at the line's end is made whole."""
    if re.search(r"[^\W\d_][-¬]$", text) and re.match(r"[a-zæœ]", line):
        return text[:-1] + line
    return f"{text} {line}" if text else line


# ---- headings ----

NUMERALS = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


UNITS = ["", "PRIM", "SECUND", "TERTI", "QUART", "QUINT", "SEXT", "SEPTIM", "OCTAV", "NON", "DECIM", "UNDECIM", "DUODECIM"]
TENS = {"DECIM": 10, "VIGESIM": 20, "VICESIM": 20, "TRIGESIM": 30, "TRICESIM": 30, "QUADRAGESIM": 40, "QUINQUAGESIM": 50, "SEXAGESIM": 60, "SEPTUAGESIM": 70,
        "OCTOGESIM": 80, "NONAGESIM": 90, "CENTESIM": 100}


def spelt(s):
    """13 for "DECIMUMTERTIUM", 0 if it is no such word."""
    def like(a, b):
        return a[:1] == b[:1] and len(a) > 3 and difflib.SequenceMatcher(None, a, b).ratio() > .75
    parts = [p for p in re.split(r"(?<=[A-Z]{3})(?:UMN$|UNM$|UM|US|[AO]$)(?=[A-Z]|$)", re.sub("[ÆŒ]", "E", s.upper()).replace("OU", "QU")) if p]
    n = 0
    for i, p in enumerate(parts):
        ten = max((k for k in TENS if like(p, k)), key=lambda k: difflib.SequenceMatcher(None, p, k).ratio(), default=None)
        unit = max((k for k in UNITS[1:] if like(p, k) or p == k), key=lambda k: difflib.SequenceMatcher(None, p, k).ratio(), default=None)
        if ten and (i + 1 < len(parts) or TENS[ten] > 10):
            n += TENS[ten]
        elif unit:
            return n + UNITS.index(unit)
        else:
            return n if i and len(p) < 3 else 0
    return n


def number(s):
    """The number of a heading: "PRIMUS", "II}.", "1V"."""
    s = re.sub(r"\([a-z0-9]\).*$", "", s.strip())
    s = re.sub(r"\bl(?=[IV])", "I", s)
    s = re.sub(r"\W", "", (re.split(r"[.,(]", s)[0].strip() or s).upper())
    if s[:4] in ("PRIM", "UNIC", "PHIM"):
        return 1
    if n := spelt(s):
        return n
    s = s.translate(str.maketrans("1!|JTYUW", "IIIIIVVV"))
    if re.search(r"I?L$|IL", s):
        s = s.replace("L", "I")
    v = [NUMERALS[c] for c in s if c in NUMERALS]
    return sum(-x if i + 1 < len(v) and v[i + 1] > x else x for i, x in enumerate(v))


def align(found, wanted, spare=1.0, lost=1.2, wrong=1.1):
    """[(i, j)] that pair the headings found with those a volume should have, both [(kind, number)] in order.

    A volume may begin and end anywhere in the list; a misread number is accepted between its neighbours.
    """
    cost, back = [[0.0] * (len(wanted) + 1)], [[0] * (len(wanted) + 1)]
    for i, f in enumerate(found, 1):
        above, c, b = cost[-1], [i * spare], [1]
        for j, w in enumerate(wanted, 1):
            same = 9 if f[0] != w[0] else 0 if f[1] == w[1] else wrong
            x = min((above[j - 1] + same, 0), (above[j] + spare, 1), (c[j - 1] + lost, 2))
            c.append(x[0])
            b.append(x[1])
        cost.append(c)
        back.append(b)
    i, j = len(found), min(range(len(wanted) + 1), key=cost[-1].__getitem__)
    out = []
    while i and j:
        if back[i][j] == 0:
            out.append((i - 1, j - 1))
        i, j = i - (back[i][j] != 2), j - (back[i][j] != 1)
    return out[::-1]
