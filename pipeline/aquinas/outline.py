"""A work in its books, distinctions, lectures, questions and articles, by the headings that stand above them."""
import re
from collections import namedtuple

from vives import OPENING, ended, join, number, spelt

LEVELS = {
    "liber": r"LI?[BRE]{2,3}\w?",
    "pars": r"PARS",
    "tractatus": r"TRACTATUS",
    "distinctio": r"DIS\w?T[IN]\w{1,3}TI[O0]",
    "psalmus": r"PSALM(?!OS)\w{0,3}",
    "caput": r"C?[CG]AP\w{1,4}|CAPITULUM",
    "lectio": r"L[EB][CGO]TI[O0]",
    "quaestio": r"[QO0]U?.{0,3}[SŒ]T\w{1,3}|Q\S{4,7}O",
    "quodlibet": r"QUODLIB\w*",
    "articulus": r"[AÀ]R[TY]\w{0,3}[CGO]?[UV]\w{1,3}",
    "opusculum": r"OPUSC\w*",
}
SECTIONS = r"\W*(EXPOS\w+|DIV\w{3,5}O|PRO[ŒEÆ]\w+|PROLOG\w+|EPILOG\w+|PRÆFAT\w+|ARGUMENT\w+|TEXT\w+)\b"
Section = namedtuple("Section", "path name title paragraphs leaf")          # path: ((level, number), …)


def caps(s):
    big, small = len(re.findall(r"[A-ZÆŒ]", s)), len(re.findall(r"[a-zæœ]", s))
    return big > 3 and big > 2.5 * small


CITING = re.compile(r"\b(?:cap|lib|Gen|Exod|Levit|Num|Deut|Job|Ps|Psal|Prov|Eccl|Cant|Sap|Isa|Jer|Ezech|Dan|Matth|Marc|Luc|Joan|Act|Rom|Cor|Gal|Ephes|Coloss|Thess|Tim|Tit|Hebr|Jac|Petr|Apoc)\.$")


def cited(before, line):
    """Whether a line that looks like a new paragraph goes on with a place begun before it: "Dominus dicit Matth." and "vi, 21 : Ubi est"."""
    return bool(CITING.search(before[-12:])) and (before.endswith(", cap.") and not OPENING.match(line) and not caps(line)
                                                  or bool(re.match(r"\W{0,2}[,:;] ?\S|(?:\d{1,3}|[ivxlcIVXLC]+) ?[,:;]", line)))


def heading(row, levels):
    """(level, number, rest of the line) of a line that is a heading of the work."""
    if row.kind == "small" or len(row.text) > 60 or row.y < 400 and re.search(r"\d\d\W*$", row.text):          # (or a running head)
        return None
    if "caput" in levels and row.kind == "head" and re.fullmatch(r"\W*(?:QUADR|QUINQU|SEX|VI|TRI)A?GESIM\w+(?: [A-Z]+)?\W*", row.text):
        return "caput", number(row.text), ""
    for level in ("distinctio", "caput", "psalmus"):                       # its number was not read
        if level in levels and (row.kind == "head" and re.fullmatch(LEVELS[level], row.text.strip(" .")) or level == "psalmus" and re.fullmatch(r"(?:\w{1,2} ){0,2}PSALMUS?", row.text)):
            return level, 0, ""
    for level in levels:
        m = re.match(rf"\W*(?:\w{{1,3}}\W+){{0,2}}({LEVELS[level]})[\s.:,-]+(.{{1,32}}?)(?:[.,:—]\s*(.*))?$", row.text)
        if m and level == "psalmus" and (last := re.findall(r"[IVXLYJ1x]+", row.text)):
            return level, 1 if "PRIM" in row.text else number(last[-1]), ""
        if m and caps(m[1] + "XXX") and (row.kind == "head" or caps(row.text[m.start(1):])):
            n = number(m[2])
            if n or len(m[2]) < 6:
                return level, n, m[3] or ""
    return None


def sections(rows, levels, start=0, end=10 ** 6, begin=(), implied=True):
    """[Section] between two leaves. Numbers run on: a misread one is put right by those before and after it."""
    rows = [r for r in rows if start <= r.leaf <= end and r.kind != "small"]
    marks = [(i, h) for i, r in enumerate(rows) if (h := heading(r, levels))]
    path, out, last = list(begin), [], {l: n for l, n in begin}
    at = dict(marks)
    following = {}
    for (i, h), rest in zip(marks, range(1, len(marks) + 1)):     # the next heading of the same level, before one above it
        nxt = 0
        for _, g in marks[rest:]:
            if g[0] == h[0]:
                nxt = g[1]
                break
            if levels.index(g[0]) < levels.index(h[0]):
                break
        following[i] = nxt
    current = Section(tuple(path), "", [], [], rows[0].leaf if rows else 0)
    out.append(current)
    titled = False
    for i, r in enumerate(rows):
        if i in at:
            level, n, rest = at[i]
            depth = levels.index(level)
            before = last.get(level, 0)
            sure = re.fullmatch(r"LECTIO \d+\.", r.text)              # numbered already, by lectures()
            if not sure and n and n == before and following[i] in (0, n + 1) and not (current.paragraphs and level == levels[-1] and n == 1):
                continue                                         # a running head
            if not implied and depth and not any(l == levels[depth - 1] for l, _ in path):
                path = [p for p in path if levels.index(p[0]) < depth - 1] + [(levels[depth - 1], 1)]     # the heading of the first was not read
                last[levels[depth - 1]] = 1
            words = spelt(re.sub(r"\W", "", re.split(rf"{LEVELS[level]}", r.text)[-1]))
            if not implied and words > before and words < before + 12 or not before and n and not implied and words:
                n = words
            elif not implied and n == 1 and before and not (following[i] == 2 and depth and re.search(r"\sI\W*$|PRIMA", r.text)):
                n = before + 1
            elif n == 1 and before:                                 # a new question whose heading was not read
                above = levels[depth - 1] if depth else None
                if above and above != "distinctio" and above in last and not any(l == level and k == 0 for l, k in path):
                    path = [p for p in path if levels.index(p[0]) < depth - 1] + [(above, last[above] + 1)]
                    last[above] += 1
                    before = 0
                else:
                    n = before + 1
            elif n != before + 1 and not (before + 1 < n <= before + 4 and following[i] in (0, n + 1)):
                n = before + 1
            if sure:
                n = int(r.text[7:-1])
            path = [p for p in path if levels.index(p[0]) < depth] + [(level, n)]
            last = {l: k for l, k in last.items() if levels.index(l) < depth}
            last[level] = n
            current = Section(tuple(path), "", [rest] if len(rest) > 3 else [], [], r.leaf)
            out.append(current)
            titled = False
            continue
        if (m := re.match(SECTIONS, r.text)) and caps(r.text):
            word = m[1][:5]
            name = "expositio" if word == "EXPOS" else "divisio" if word.startswith("DIV") else "prooemium" if word.startswith("PR") else word.lower()
            keep = 1 + max((k for k, (l, _) in enumerate(path) if l in ("liber", "pars", "distinctio", "caput", "tractatus")), default=-1)
            current = Section(tuple(path[:keep]), name, [], [], r.leaf)
            out.append(current)
            titled = False
            continue
        if not current.paragraphs and not titled and (r.kind == "head" or caps(r.text) or current.title and current.title[-1].endswith("-") or re.match(r"(Utrum|An|De) ", r.text) and r.kind != "more" and current.path and current.path[-1][0] in ("articulus", "quaestio")
                                                     or current.title and current.title[-1][:5] == "Utrum" and not re.search(r"[.?]$", current.title[-1])):
            current.title.append(r.text)
            titled = r.kind != "head" and bool(re.search(r"[.?]$", r.text))
        elif not current.paragraphs or r.kind in ("para", "head") and not cited(current.paragraphs[-1], r.text):
            current.paragraphs.append(r.text)
        else:
            current.paragraphs[-1] = join(current.paragraphs[-1], r.text)
    done = []
    for s in out:
        title = ""
        for t in s.title:
            title = join(title, t)
        if s.title or s.paragraphs:
            done.append(s._replace(title=ended(re.sub(r"\s*\((?:Et|In) .{3,25}\)\.?", "", title)), paragraphs=[ended(p) for p in s.paragraphs]))
    return done
