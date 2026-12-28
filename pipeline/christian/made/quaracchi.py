"""
Bonaventure's Opera omnia (Quaracchi 1882-1902) out of their reading in two columns (ITEM.c of pipeline/scans): the author's text without
the glosses in the margin and the editors' notes, which fill the lower half of most pages, with the centred headings.
"""
import dataclasses
import itertools
import re
from collections import Counter
import statistics

def middle(l):
    return (l.left + l.right) / 2


def edges(page):
    """(left of column 1, right of column 1, left of column 2, right of column 2), in the units of the page."""
    wide = [l for l in page.lines if .34 * page.width < l.right - l.left < .46 * page.width]
    if len(wide) < 8:
        return None
    cut = page.width / 2
    # the page may lie to one side: the gutter is where no wide line passes
    best = min((sum(l.left < x < l.right for l in wide), abs(x - page.width / 2), x) for x in range(int(.38 * page.width), int(.62 * page.width), max(1, page.width // 200)))
    cut = best[2]
    one, two = [l for l in wide if middle(l) < cut], [l for l in wide if middle(l) >= cut]
    if not one or not two:
        return None
    m = statistics.median
    return m(l.left for l in one), m(l.right for l in one), m(l.left for l in two), m(l.right for l in two)


def notes_begin(page, body):
    """Where the notes begin: the smaller type below the last gap that both columns have."""
    lines = sorted((l for l in body if l.right - l.left > .3 * page.width), key=lambda l: l.top)
    if len(lines) < 12:
        return page.height
    rows = []
    for l in lines:
        if rows and abs(rows[-1][0] - l.top) < .006 * page.height:
            rows[-1][1].append(l)
        else:
            rows.append((l.top, [l]))
    tops = [y for y, _ in rows]
    for i, (y, z) in enumerate(zip(tops, tops[1:]), 1):
        steps = [b - a for a, b in zip(tops[i:i + 7], tops[i + 1:i + 7])]
        if z - y > .0145 * page.height and steps and statistics.median(steps) < .0127 * page.height and max(steps) < .03 * page.height:
            return z
    return page.height


def cropped(l, left, right):
    """The words of a line between two edges, by their share of its width: a gloss of the margin ran into it."""
    text, wide = l.text, l.right - l.left
    if l.left < left:
        at = round(len(text) * (left - l.left) / wide)
        cut = min((m.start() for m in re.finditer(r"(?<=\s)\S", text)), key=lambda i: abs(i - at), default=0)
        text = text[cut if abs(cut - at) < 7 else at:]
    if l.right > right:
        at = round(len(l.text) * (l.right - right) / wide)
        end = len(text) - at
        cut = min((m.start() for m in re.finditer(r"\s", text)), key=lambda i: abs(i - end), default=len(text))
        text = text[:cut if abs(cut - end) < 7 else end]
    return text.strip()


def text_of(page):
    """[(kind, line)]: kind "head" for the centred lines, "new" for a line that opens a paragraph, "" for the others."""
    e = edges(page)
    if not e:
        return []
    a, b, c, d = e
    slack = .02 * page.width
    gutter = (b + c) / 2
    top = min(l.top for l in page.lines)
    body, heads = [], []
    for l in page.lines:
        if l.top < top + .012 * page.height and page.lines and l.top < .11 * page.height:
            continue                                                        # the running head
        across = l.left < b - slack and l.right > c + slack or l.left > a + .2 * (b - a) and l.right < d - .2 * (d - c) and l.left < gutter < l.right
        if across:
            heads.append(l)
            continue
        x, y = (a, b) if middle(l) < gutter else (c, d)
        if l.right < x + slack or l.left > y - slack:                       # a gloss in the margin
            continue
        if l.left < x - slack or l.right > y + slack:
            l = dataclasses.replace(l, text=cropped(l, x if l.left < x - slack else l.left, y if l.right > y + slack else l.right), left=max(l.left, int(x)), right=min(l.right, int(y)))
        if l.text:
            body.append(l)
    foot = notes_begin(page, body)
    body, heads = [l for l in body if l.top < foot - 2], sorted((l for l in heads if l.top < foot - 2), key=lambda l: l.top)
    out, at = [], 0
    for h in [*heads, None]:
        zone = [l for l in body if l.top >= at and (h is None or l.top < h.top)]
        for side, (x, y) in ((0, (a, b)), (1, (c, d))):
            for l in sorted((l for l in zone if (middle(l) >= gutter) == bool(side)), key=lambda l: l.top):
                width = y - x
                inner = l.left - x > .1 * width and y - l.right > .1 * width and abs((l.left - x) - (y - l.right)) < .16 * width
                short = l.right - l.left < .7 * width
                if inner and (short or l.right - l.left < .8 * width):
                    out.append(("head", l.text))
                else:
                    out.append(("new" if l.left - x > .045 * width else "", l.text))
        if h is not None:
            out.append(("head", h.text))
            at = h.top
    return out


def heading(words):
    """("Capitulum", rest) of a centred line that opens a part, None for another."""
    w = re.sub(r"[^\w§$ .]", "", words).strip()
    kinds = [("Capitulum", r"C[aA][prPRvVuU]\w{0,3}[TtU]?[UuLlMmTt]*\b\.?|CAPITULUM|CAP?(?= )|C[aA][prv]?(?=[. ])|Ap(?=[.] N)"), ("Prologus", r"PRO+LOGUS|PRO+EMIUM|PRAEFATIUNCULA"), ("Collatio", "C[oO][lL]{2}[aA][tT][iI][oO]"), ("Fructus", r"F[rRnN][uU][cC][tT]?[rR]?[uU][sS](?= [IVXlL]+[.])"),
             ("§", r"[$§S](?= ?[IVX]+L?[.] )"), ("Festivitas", r"F[eE][sS][tT][iI][vV][iI][tT][aA][sS]"), ("Pars", "PARS"), ("Quaestio", r"Q[uU]+[aA][eE][sS][tT][iI][oO]"), ("Epistola", r"EPISTOLA(?= [IVX])"), ("Articulus", "ARTICULUS"), ("", r"(?:ET PRIMO )?D[Eg] (?=[A-Z]{3})|INCIPI|EXPOSITIO|CONCLUSIO|ADDITAMENTUM|SECUNDO, DE|PRIMO, DE")]
    for name, pattern in kinds:
        if m := re.match(rf"(?:{pattern})", w):
            return name, w[m.end():].strip(" .")
    return None


def numeral(rest):
    s = rest.split(" ")[0].replace("l", "I").replace("|", "I").replace("1", "I").upper().strip(".")
    if not re.fullmatch("[IVXLC]+", s):
        return 0
    v = [dict(I=1, V=5, X=10, L=50, C=100)[c] for c in s]
    return sum(-a if any(b > a for b in v[i + 1:i + 2]) else a for i, a in enumerate(v))


def mended(p, latin):
    p = re.sub(r"(?<=[a-z])[-¬] (?:[IVXl]+\. )?(?=[a-z])", "", p)          # a numeral here is one of the margin
    p = re.sub(r"[-¬] (?=[^\W\d_])", "", p)
    p = re.sub(r"\b([a-z]*)([A-Z])([a-z]+)", lambda m: m[1] + m[2].lower() + m[3] if m[1] else m[0], p)
    p = re.sub(r"\s*[«»]\s*(?=[,.;:])", "»", p)
    p = re.sub(r"(?<=\w)\s?[*°^”'!?\"`]+(?=\s?[,.;:])|(?<=[\w,;:])\s?[*°^”`]+(?=\s)|(?<=[a-z]) ?[?!](?= [a-z(])|(?<=[a-z]) ?!(?=[,.;:])", "", p)       # the calls of the notes
    head = re.match(r"\d+\. ", p)
    body = re.sub(r"(?<=[\w,.;:»]) \d{1,2}(?=[\s,.;:]|$)", "", p[head.end():] if head else p)
    return (head[0] if head else "") + re.sub(r"\s+([,.;:])", r"\1", latin.text(" ".join(body.split())))


def modern(module):
    """Lets latin.py alone where the print has no long s."""
    module.FROM["f"] = [x for x in module.FROM["f"] if x[1] == "l"]


def titled(lines, i, numbered):
    """(title, next line) of the heading before line `i`: up to a paragraph with a number, or to a full stop."""
    got = []
    for j in range(i, min(i + 6, len(lines))):
        x = lines[j][1]
        if re.match(r"\W?[1Il]\s?[.,] ?[A-Z]", x) or heading(x) and lines[j][0] == "head" and not re.match("DE ", x):
            return " ".join(got), j
        got.append(x)
        if not numbered and re.search(r"[a-z]{3}\s?\.\W*\d?\W*$", x):
            return " ".join(got), j + 1
    return "", i


def italics(p, known):
    """`p` with the italic letters that were read as strokes and signs."""
    def word(m):
        w = m[0]
        spots = [i for i, c in enumerate(w) if c in "/?!*#"]
        if len(spots) > 2 or not re.search("[a-z]{2}", w):
            return w
        best = (0, w)
        for new in itertools.product(("", "f", "ff", "l", "ll", "i", "I", "t"), repeat=len(spots)):
            x = list(w)
            for i, c in zip(spots, new):
                x[i] = c
            x = "".join(x)
            best = max(best, (known.get(x.lower().replace("v", "u").replace("j", "i"), 0), x))
        return best[1]
    p = re.sub(r"(?:[A-Za-z]*[/?!*#]+)+[a-z]+", word, p)
    p = re.sub(r"\bS\?(?= )", "Si", re.sub(r"\b[ilJj]es(us?|um)\b", r"Ies\1", p))
    p = re.sub(r"(?:(?<= )|^)[^\w\s«»—(\[.§]+(?: |$)", "", p)                # signs that stand alone
    p = re.sub(r"(?<=[a-z»]) \d{1,2}[?!*°^]+(?=[ ,.;:])|(?<=[a-z])[?!](?= [a-z])|(?<=[a-z])\d{1,2}(?=[\s,.;:?]|$)|[*°^`”\x22]+", "", p)
    p = re.sub(r"(?:^|(?<= ))[/?|\[](?=[nm]\b)", "i", p)
    return re.sub(r"(?<=[a-z]{4})\. (?=[a-z])", " ", p).strip()


def without(title, ps):
    """The paragraphs without what was read of the chapter's title among them."""
    words = re.findall(r"\w+", title)
    if not ps or not words:
        return ps
    first = re.findall(r"\w+", ps[0])
    if len(first) <= len(words) and len(set(first) - set(words)) <= len(first) / 3:
        return ps[1:]
    for n in range(len(words) - 1, 0, -1):
        tail = r"\W+".join(words[-n:])
        if m := re.search(rf"(?<=\w) {tail}\.,? (?=[a-z])", ps[0][:900]):
            return [ps[0][:m.start()] + " " + ps[0][m.end():], *ps[1:]]
    return ps


def counted(ps):
    """The paragraphs with their numbers in order, where one was misread."""
    last, out = 0, []
    for p in ps:
        if m := re.match(r"(\d+)\. ", p):
            n = int(m[1])
            if last and not last < n <= last + 3:
                n = last + 1
            p, last = f"{n}. {p[m.end():]}", n
        out.append(p)
    return out


def work(pages, leaves, start, end, latin, titles=(), numbered=True, only=None):
    """[(label, paragraphs)] of the leaves, from after the line with `start` to the line with `end`.

    titles: the names of the chapters, for where the print's own is broken; only: the headings that open a part, as a pattern of their first word."""
    lines = [x for n in leaves for x in pages.get(n, [])]
    at = next((i for i, (_, x) in enumerate(lines) if re.search(start, x)), None) if start else -1
    if at is None:
        raise SystemExit(f"no line {start!r} on {leaves[0]}")
    lines = lines[at + 1:]
    stop = next((i for i, (_, x) in enumerate(lines) if i and end and re.search(end, x)), len(lines))
    lines, titles = lines[:stop], list(titles)
    out, count, i = [("", [])], Counter(), 0
    while i < len(lines):
        kind, x = lines[i]
        i += 1
        h = (kind == "head" or kind and re.match(r"[$§] [IVX]+\. De |DE [A-Z]{4}|F\w{5,7} [IVX]+[.] [A-Z]{4}", x)) and heading(x)
        if h and (not only or re.match(only, h[0] or x)):
            name, rest = h
            if name == "Prologus":
                out.append((name, []))
                continue
            title, i = titled(lines, i, numbered) if name else ("", i)
            if not name:
                while i < len(lines) and lines[i][0] == "head" and lines[i][1].upper() == lines[i][1]:
                    i += 1
                name = x.strip(" .*!'^°")
                name = name[0] + name[1:].lower()
            else:
                n = numeral(rest)
                count[name] = n if count[name] < n <= count[name] + 2 else count[name] + 1
                name = f"{name} {count[name]}"
            if titles:
                title = titles.pop(0)
                if title.startswith("="):
                    name, title = title[1:], ""
            else:
                title = re.sub(r"\s*[*!?'°^\"$]+|(?<=[a-z])[ .]*\d$", "", latin.text(re.sub(r"- (?=[a-z])", "", title))).strip(" .,|")
            out.append((name + (": " + title if title else ""), []))
            continue
        ps = out[-1][1]
        if kind == "head":
            x = re.sub(r"^[$S] ?(?=\d|[:^])", "§ ", x)
        if ps and kind == "head" and lines[i - 2][0] == "head" and not re.match("I?[lIJ]?esus", x) or ps and kind == "" or ps and kind == "new" and not re.search(r"[.?!:»]\W*\d*\W*$", ps[-1]):
            ps[-1] += " " + x
        else:
            ps.append(x)
    done = []
    for label, ps in out:
        ps = without(label.partition(": ")[2], [p for p in (mended(p, latin) for p in ps) if re.search(r"\w{3}", p)])
        done.append((label, counted([italics(p, latin.one) for p in ps])))
    if titles:
        raise SystemExit(f"titles left over: {titles}")
    return [x for x in done if x[1]]
