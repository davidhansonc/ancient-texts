"""The Summa theologiae from volumes 1-6 of the Vivès edition, article by article and argument by argument."""
import json
import re

from mend import mended
from model import Book, Passage, split_long
from scholastic import ORDINAL, members, ordinal
from vives import align, ended, join, number, rows

VOLUMES = 6
PARTS = {"I": "Prima pars", "I-II": "Prima secundae", "II-II": "Secunda secundae", "III": "Tertia pars", "Suppl": "Supplementum"}
KIND = re.compile(r"(?i)^\W*(?:([AÀ]R[TY]\w{0,3}[CGO]?[UV]\w{1,3})|([QO0]U?.{0,3}[SŒ]T\w{1,3}|Q\S{4,7}O))\s+(.+)$")
ALONE = re.compile(r"\W*(?:[QO]U\W?\S{1,3}STI?[O0]|ARTICULUS) [IVXL1l]{1,8}\W{0,3}")            # a heading, though not in the middle of the column


def wanted(texts):
    """[(kind, number, part, question)] of all questions and articles, as the English has them."""
    out = []
    for part in PARTS:
        last = None
        for a in json.load(open(texts / f"{part}.json", encoding="utf-8"))["articles"]:
            if a["q"] != last:
                last = a["q"]
                out.append(("q", last, part, last))
            out.append(("a", a["a"], part, last))
    return out


def read(path, want, log=print):
    """{(part, question, article)} -> (title, [paragraph]); article 0 is the question's title and its opening words."""
    lines = rows(path)
    marks = [(i, m) for i, r in enumerate(lines) if (r.kind == "head" or r.kind == "more" and ALONE.fullmatch(r.text)) and (m := KIND.match(r.text))]
    found = [("a" if m[1] else "q", number(m[3])) for _, m in marks]
    pairs = align(found, [w[:2] for w in want])
    at = {marks[i][0]: j for i, j in pairs}
    span = range(pairs[0][1], pairs[-1][1] + 1)
    here = set(at.values())
    # a heading that was not read: the article opens "Ad tertium sic proceditur"
    keys = sorted(at)
    for a, b in zip(keys, keys[1:] + [len(lines)]):
        gap = [j for j in range(at[a] + 1, at.get(b, at[a] + 1)) if want[j][0] == "a"]
        for i in range(a + 6, b):
            m = re.match(rf"Ad {ORDINAL} (?:\w+ )?sic proc", lines[i].text)
            if gap and m and lines[i].kind == "para":
                n = ordinal(m[1])
                j = next((j for j in gap if want[j][1] == n), None)
                if j is not None:
                    k = i
                    while k > a + 1 and i - k < 5 and lines[k - 1].kind != "small" and lines[k - 1].y > lines[k].y - 200 and not lines[k - 1].text.endswith(".") or k == i:
                        k -= 1
                    at[k + (lines[k].text.endswith(".") and k < i - 1)] = j
                    here.add(j)
                    gap = [g for g in gap if g > j]
    lost = [want[j][2:] + (want[j][1] if want[j][0] == "a" else 0,) for j in span if j not in here]
    if lost:
        log(f"  {path.name}: headings not found: {', '.join('.'.join(map(str, x)) for x in lost)}")
    out, keys = {}, sorted(at)
    end = next((i for i in range(keys[-1] + 1, len(lines)) if lines[i].kind == "head" and (KIND.match(lines[i].text) or re.match(r"(?i)\W*(INDEX|FINIS|EXPLICIT)", lines[i].text))), len(lines))
    for a, b in zip(keys, keys[1:] + [end]):
        kind, n, part, q = want[at[a]]
        title, paragraphs, closed = [], [], False
        first = a + bool(KIND.match(lines[a].text))
        for r in lines[first:b]:
            if r.kind == "small":
                continue
            opens = re.match(r"(Ad|Circa|In) \w+ .{0,20}proced|(Deinde|Consequenter|Postquam|Circa|Quia|Post|Nunc) ", r.text)
            if not paragraphs and not closed and not (opens and r.kind == "para" or kind == "q" and r.kind == "para" and title and len(re.findall("[a-z]", r.text)) > 20 and r.text[0].isupper()):
                title.append(r.text)
                closed = bool(re.search(r"[.?]$", r.text)) and kind == "a"
            elif not paragraphs and kind == "q" and re.match(r"\W{0,2}\(?(Et|In) .{3,20}(quær|divis)", r.text):
                continue
            elif r.kind == "head" and not paragraphs:
                title.append(r.text)
            elif r.kind in ("para", "head") or not paragraphs:
                paragraphs.append(r.text)
            else:
                paragraphs[-1] = join(paragraphs[-1], r.text)
        name = ""
        for t in title:
            name = join(name, t)
        out[part, q, n if kind == "a" else 0] = (ended(name), [ended(p) for p in paragraphs], lines[a].leaf)
    return out


def books(found, want, names=PARTS):
    """[Book], one for each question."""
    out = {}
    for kind, n, part, q in want:
        got = found.get((part, q, n if kind == "a" else 0))
        if not got:
            continue
        b = out.setdefault((part, q), Book(f"{part}.{q}", f"{names[part]}, quaestio {q}" if names[part] else f"Quaestio {q}", []))
        name, paragraphs = mended(got[0]), got[1]
        if kind == "q":
            b.passages += [Passage("pr.", t, ()) for p in paragraphs for t in split_long(mended(p))]
            continue
        for i, (ref, p) in enumerate(members(n, [mended(p) for p in paragraphs])):
            b.passages += [Passage(ref, t, (n,)) for t in split_long((name + "\n\n" if name and not i else "") + p)]
    return list(out.values())


def english(books, texts, questions, log=print):
    """The Dominican Fathers' Summa beside the Latin, argument by argument."""
    titles = {(q["part"], q["n"]): q for q in json.load(open(questions, encoding="utf-8"))}
    here = {b.ref: b for b in books}
    lost = moved = 0
    for part in PARTS:
        seen = set()
        for a in json.load(open(texts / f"{part}.json", encoding="utf-8"))["articles"]:
            b, n = here.get(f"{part}.{a['q']}"), a["a"]
            info = titles.get((part, a["q"]), {})
            if not b:
                lost += 1
                continue
            at = {}
            for p in b.passages:
                at.setdefault(p.ref, p)
            if a["q"] not in seen:
                seen.add(a["q"])
                if info.get("t"):
                    b.label += f": {info['t'].rstrip('.')}"
                if info.get("pro"):
                    if "pr." not in at:
                        at["pr."] = Passage("pr.", "", ())
                        b.passages.insert(0, at["pr."])
                    at["pr."].english.append(f"{info['t']}. {info['pro']}")
            mine = [p for p in b.passages if p.nums == (n,)]
            if not mine:
                lost += 1
                continue
            last = mine[0]
            members = ([(f"{n} arg. {o['n']}", o["t"]) for o in a["ob"]] + [(f"{n} s. c.", a["sc"])] + [(f"{n} co.", a["co"])]
                       + [(f"{n} ad {r['n']}", r["t"]) for r in a["rp"]])
            first = f"{a['t']}\n\n"
            for ref, text in members:
                if not text:
                    continue
                # what the edition joins with the member before it stands beside that
                if ref in at:
                    last = at[ref]
                else:
                    moved += 1
                last.english.append(first + text)
                first = ""
    log(f"  Summa: {lost} English articles without Latin, {moved} members set beside the one before")
