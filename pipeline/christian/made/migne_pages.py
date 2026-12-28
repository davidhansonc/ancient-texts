"""
The typed volumes of Migne's Patrologia Latina (Fabio3rs/BibliothecaPatristica): pages, headings and works.
"""
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import migne                                                             # noqa: E402

ORDINALS = "|".join(migne.ORDINAL)
TITLE = re.compile(rf"\W*(?:\d+\S*\s+)?(?:CAPUT|LIBER|SERMO|EPISTOLA|ORATIO|MEDITATIO|HOMILIA|PROLOGUS|PR[ÆA]E?FATIO|TITULUS|PARS)\b(?:\s+{migne.NUMBER})?[^a-z]*$")

STRICT = re.compile(rf"\W*(?:\d+\S*\W+)?(?:CAPUT|SERMO|EPISTOLA)\s+{migne.NUMBER}\W*(?:al\. [IVXLC]+)?[^a-zæœ]*$")


def in_order(text):
    """[(kind, text)] of the blocks of a page: as they stand in the file, or column by column where that plainly reads better."""
    blocks = []
    for marks, block in re.findall(r"<bloco([^>]*)>(.*?)</bloco>", text, re.S):
        kind = re.search(r'tipo="([^"]*)"', marks)
        box = re.findall(r"\d+(?:\.\d+)?", (re.search(r'bbox="([^"]*)"', marks) or [0, ""])[1])
        blocks.append((kind[1] if kind else "", block, [float(x) for x in box] if len(box) == 4 else [0, 0, 1000, 0]))
    columns, zone = [], []
    for b in blocks:
        if b[2][0] < 400 and b[2][2] > 600:                                     # over both columns
            columns += sorted(zone, key=lambda b: b[2][0] + b[2][2] >= 1000) + [b]
            zone = []
        else:
            zone.append(b)
    columns += sorted(zone, key=lambda b: b[2][0] + b[2][2] >= 1000)

    def worth(blocks):
        texts = [re.sub(r"<[^>]+>", "", b).strip() for kind, b, _ in blocks if kind in ("texto_principal", "texto", "outro")]
        texts = [x for x in texts if x]
        heads = [migne.roman(m[1]) for x in texts if (m := re.match(rf"\W*(?:\d+\s+)?(?:CAPUT|EPISTOLA|SERMO)\s+({migne.NUMBER})(?=\W|$)", x))]
        falls = sum(b < a for a, b in zip(heads, heads[1:]))
        flows = sum((bool(re.match(r"(?:[A-D] )?[a-zæœ]", b)) - .5) * 2 for a, b in zip(texts, texts[1:]) if re.search(r"[a-zæœ,¬-]$", a) and not upper(a))
        return flows - 3 * falls
    return [(kind, block) for kind, block, _ in (columns if worth(columns) > worth(blocks) else blocks)]


def typed(folder):
    """{number of the page file: lines} of a typed volume, like migne.leaves, with the headings that were taken for running heads or margins."""
    out = {}
    for path in folder.glob("*.txt"):
        text = re.sub(r"\[/?(?:linha|texto|coluna|nota_marginal)\]|\[ileg[ií][bv]el\]|\[\?\]|Digitized by Google|Texto transcrito em script[^<]*", "", path.read_text("utf-8"))
        text = re.sub(r"\[([a-z]{1,3})\](?=[a-z\W])", r"\1", text).replace("CAPVT", "CAPUT").replace("[br/]", "\n").replace("\xa0", " ")

        def mend(m):
            words = [re.split(r"\s{4,}", x.strip())[0] for x in html.unescape(re.sub(r"<[^>]+>", "", m[3])).strip().splitlines()]
            box = [float(x) for x in re.findall(r"[\d.]+", (re.search(r'bbox="([^"]*)"', m[0]) or [0, "0,0,0,0"])[1])]
            if len(box) == 4 and box[3] < 100 and len(words) > 1:              # below the running head at once a heading
                at = next((i for i, x in enumerate(words) if i and STRICT.match(x)), None)
                return f'<bloco tipo="texto_principal" bbox="0,0,1000,90">' + "\n".join(words[at:]) + "</bloco>" if at else m[0]
            if len(box) != 4 or box[3] < 100:                                  # a running head
                return m[0]
            if box[1] < 60:                                                     # a running head and a heading together
                words = words[1:]
            if m[2] == "cabecalho" and words or any(TITLE.match(" ".join(x.split())) for x in words):
                return re.sub(r">$", "", f'<bloco{m[1]}tipo="texto_principal"') + ' bbox="' + ",".join(f"{x:g}" for x in box) + '">' + "\n".join(words) + "</bloco>"
            return m[0]
        text = re.sub(r'<bloco([^>]*?)tipo="(cabecalho|nota_marginal|rodape|nota|titulo|aparato_critico)"[^>]*>(.*?)</bloco>', mend, text, flags=re.S)
        lines = []
        for kind, block in in_order(text):
            block = html.unescape(re.sub(r"<[^>]+>", "", block)).strip()
            block = re.sub(r"([.?!»)\d]) +(?=CAPUT [IVXL]+\b[^a-z]{0,12}$)", r"\1\n", block, flags=re.M)
            block = re.sub(r"([.?!]) +(CAPUT [IVXL]+\.) +(?=[A-ZÆ])", r"\1\n\2\n", block)
            block = re.sub(rf"^(\W*(?:\d+\S*\W+)?CAP(?:UT|\.) {migne.NUMBER}[.:]*)\s+(?=[A-ZÆ«][^\n]{{8}})", r"\1\n", block, flags=re.M).splitlines()
            if kind == "rodape" and any(re.match(r"\W*(?:\S+ )?(?:SANCTI|CAPUT|LIBER)\b", x) for x in block) and not migne.APPARATUS.match(block[0]):
                kind = "texto_principal"
            if kind not in ("texto_principal", "outro", "linha", "texto"):
                continue
            notes = ""
            for line in block:
                line = " ".join(line.split())
                if re.match(r"(?i)\W*[co]?ons?p\w*[us]s? capit", line):              # the editor's summary, a paragraph
                    notes = "summary"
                elif migne.APPARATUS.match(line):
                    notes = "notes"
                elif STRICT.match(line) or notes == "summary" and not line:
                    notes = ""
                if line and not notes:
                    lines.append(line)
                if notes == "summary" and re.search(r"[.?]\W*$", line) and not re.match(r"(?i)\W*[co]?ons?p\w*[us]s? capitis\W*$", line):
                    notes = ""
            lines.append("")
        seen, own = set(), []                                                     # some lines were typed twice
        for line in lines:
            if len(line) < 32 or line not in seen:
                own.append(line)
            seen.add(line)
        lines = own
        out[int(path.stem.rsplit("-", 1)[1])] = lines
    return out


def flow(pages, first, last):
    return [(n, x) for n in range(first, last + 1) for x in pages.get(n, [])]


def cuts(lines, wanted, end=""):
    """[(label, paragraphs)]. `lines`: flow(); `wanted`: [(page, pattern of the heading, label)] in the order of the print, where a label that ends
    in ":" takes the title below the heading with it; end: the pattern of the line after the last."""
    starts, at = [], 0
    for page, pattern, label in wanted:
        i = next((i for i in range(at, len(lines)) if lines[i][0] >= page and re.search(pattern, lines[i][1])), None)
        if i is None or lines[i][0] > page + 1:
            raise SystemExit(f"no {pattern!r} on page {page} ({label})")
        starts.append((i, label))
        at = i + 1
    return bodies(lines, starts, next((i for i in range(at, len(lines)) if end and re.search(end, lines[i][1])), len(lines)))


def value(numeral):
    numeral = re.sub(r"[^IVXLCDM]", "", numeral.replace("1", "I").replace("l", "I").replace("Æ", "X"))
    each = [dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000)[c] for c in numeral]
    return sum(-v if any(w > v for w in each[i + 1:i + 2]) else v for i, v in enumerate(each))


def series(lines, word, first=1, add=(), label=None):
    """The starts [(line, label)] of a numbered series (letters, sermons). The numerals that rise together are trusted, a misread one takes
    the number after the last. add: {(page, pattern): number} for headings that are read too badly."""
    found = []
    for i, (page, line) in enumerate(lines):
        n = next((n for (p, pattern), n in dict(add).items() if p == page and re.search(pattern, line)), None)
        m = re.match(rf"\W*(?:\d+\S*\W+)?{word}\W+({ORDINALS}|[IVXLCDMÆ1l][IVXLCDMÆIl1. ]*)(?![a-zæœ\d])", line) if len(line) < 90 else None
        if n is not None or m:
            found.append((i, n if n is not None else migne.ORDINAL.get(m[1]) or value(m[1])))
    if not found:
        return []
    best = []                                                                   # (length, sum of steps, the one before) of the best rising run to each
    for k, (_, n) in enumerate(found):
        before = [(best[j][0] + 1, -best[j][1] - (n - found[j][1]), j) for j in range(k) if found[j][1] < n]
        length, cost, j = max(before, default=(1, -abs(n - first), None), key=lambda b: b[:2])
        best.append((length, -cost, j))
    k, run = max(range(len(best)), key=lambda k: (best[k][0], -best[k][1])), set()
    while k is not None:
        run.add(k)
        k = best[k][2]
    starts, last = [], first - 1
    for k, (i, n) in enumerate(found):
        if k not in run:
            n = last + 1
            if any(found[j][1] <= n for j in run if j > k):                      # no number is free here
                continue
        starts.append((i, f"{label or word.capitalize()} {n}:"))
        last = n
    return starts


def bodies(lines, starts, stop):
    out = []
    for (i, label), (j, _) in zip(starts, starts[1:] + [(stop, "")]):
        own = [x for _, x in lines[i + 1:j]]
        title = []
        while own and (not own[0] or (upper(own[0]) and len(own[0]) < 90)):
            title.append(own.pop(0))
        if label.endswith(":"):
            title = [x for x in title if x and re.match(r"\W*(?:AD|DE|RESCRIPTUM|EJUSDEM|EIUSDEM|\w+I[SI]?)\b", title[0] or title[-1])]
            while own and len(title) < 5 and not (title and re.search(r"[.?!)]\W*\d*\W*$", title[-1])):
                title.append(own.pop(0))
            words = re.sub(r"(?<=[a-zæœ])[-¬] (?=[a-zæœ])", "", " ".join(title))
            title = migne.tidy(words)
            if re.match(r"\d+\s*\.|\W*$", title) or len(words) > 300:              # the sermon has no title: its own first words
                own, label = [words, *own], label[:-1]
            else:
                label += " " + title
        while own and re.search(TITLE, own[-1]) or own and upper(own[-1]):       # the heading of a group before the next
            own.pop()
        out.append((label, migne.paragraphs(own)))
    return out


def upper(line):
    letters = re.sub(r"[\W\d_]", "", line)
    return len(letters) > 2 and sum(c.isupper() for c in letters) > .7 * len(letters)


def missing(chapters, word="Caput"):
    """Numbers that a series of chapters leaves out."""
    out, last = [], 0
    for label, _ in chapters:
        if m := re.search(rf"{word} (\d+)", label):
            n = int(m[1])
            if n > last + 1 and last:
                out += range(last + 1, n)
            last = n
    return out
