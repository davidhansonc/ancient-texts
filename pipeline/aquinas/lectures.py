"""The lectures on Aristotle: each has his text in two translations, headed ANTIQUA and RECENS, above what Thomas says of it."""
import re

from outline import heading
from vives import number

OLD = re.compile(r"\W*(?:\w{1,3}\W+)?ANTI[QO]\w*\W*(?:\w\W*)?")
NEW = re.compile(r"\W*(?:\w{1,3}\W+)?R[EB][CG][EB]N\w*\W*(?:\w\W*)?")
LOOSE = re.compile(r"\W*(?:\w{1,3}\W+)?L[EB][CGO]T\w{0,4}\b(.{0,14})")


def numbered(read, begun=False, after=0, spare=0.6):
    """The numbers of lectures as the reading has them (0 where it has none), made to rise. A gap costs `spare` for each one passed over;
    a 0 may be no lecture at all, and gets None. `begun`: something stands before the first, which may be the second."""
    best = {(after, 0): 0.1 if begun else 0.0}                   # (last number, how many None in a row) -> cost
    if begun:
        best[1, 0] = 0.0
    trail = []
    for r in read:
        here, back = {}, {}
        for state, cost in sorted(best.items()):
            last, none = state
            steps = [((n, 0), n, spare * (n - last - 1) + (0 if n == r else 0.3 if not r else 1)) for n in range(last + 1, last + 6)]
            if not r and not none:
                steps.append(((last, 1), None, 0.8))
            for new, n, more in steps:
                if new not in here or cost + more < here[new] - 1e-9:
                    here[new], back[new] = cost + more, (state, n)
        trail.append(back)
        best = here
    state, out = min(sorted(best), key=lambda k: round(best[k], 3)), []
    for back in reversed(trail):
        state, n = back[state]
        out.append(n)
    return out[::-1]


def with_small(rows):
    """Where the two translations are in the small print of the notes, they are kept, the second moved up to stand after the first."""
    out, i, first = [], 0, None                       # first: where in `out` the ANTIQUA in small print ends
    while i < len(rows):
        r = rows[i]
        old, new = OLD.fullmatch(r.text), NEW.fullmatch(r.text)
        i += 1
        if not (old or new):
            out.append(r)
            continue
        run = [r._replace(kind="para")]
        while i < len(rows) and rows[i].kind == "small" and rows[i].leaf == r.leaf and rows[i].column == r.column and not (OLD.fullmatch(rows[i].text) or NEW.fullmatch(rows[i].text)):
            run.append(rows[i]._replace(kind="more"))
            i += 1
        if len(run) < 3:
            out += [run[0]] + [x._replace(kind="small") for x in run[1:]]
            first = None
        elif old or first is None:
            out += run
            first = len(out) if old else None
        else:
            out[first:first] = run
            first = None
    return out


def lectures(rows, start, end, after=0):
    """The rows of one book from the leaf `start` to `end`, every lecture under a heading "LECTIO 12", found by its ANTIQUA where it was not read.
    `after`: the last number of the volume before, for a book that goes on from it."""
    rows = with_small([r for r in rows if start <= r.leaf <= end])
    out, heads, since = [], [], None          # since: where in `out` the last heading stands, until its ANTIQUA has come
    for r in rows:
        h = heading(r, ["lectio"])
        loose = None if h else LOOSE.fullmatch(r.text) if r.kind != "small" and len(r.text) < 24 else None
        if h or loose and r.text.isupper():
            n = h[1] if h else number(loose[1])
            if since is None or len(out) - since > 12:
                since = len(out)
                heads.append((since, n))
                out.append(r)
            elif n and not heads[-1][1]:
                heads[-1] = (since, n)
        elif OLD.fullmatch(r.text):
            if since is None:
                at = len(out)
                while at and len(out) - at < 9 and out[at - 1].leaf == r.leaf and out[at - 1].kind != "small" and (out[at - 1].text.isupper() or out[at - 1].kind == "head"):
                    at -= 1
                heads.append((at, 0))
                out.insert(at, r)
            since = None
            out.append(r._replace(kind="para", text="Translatio antiqua."))
        elif NEW.fullmatch(r.text):
            out.append(r._replace(kind="para", text="Translatio recens."))
        else:
            out.append(r)
    numbers = numbered([n for _, n in heads], begun=not after and bool(heads) and out[heads[0][0]].leaf > start + 2, after=after)
    for (i, _), n in zip(heads, numbers):
        if n:
            out[i] = out[i]._replace(kind="head", text=f"LECTIO {n}.")
        elif heading(out[i], ["lectio"]) or OLD.fullmatch(out[i].text):
            out[i] = out[i]._replace(kind="small")
    if numbers and numbers[0] == 2:                       # the first begins the book, without a heading that could be read
        at = next((i + 1 for i, r in enumerate(out[:12]) if heading(r, ["liber"])), 0)
        out.insert(at, out[0]._replace(kind="head", text="LECTIO 1."))
    return out


def lessons(rows, start, end):
    """The rows of a commentary on Scripture with the lectures of each chapter counted anew, as far as their headings were read."""
    out, chapters = [], [[0, []]]                                # chapters: [where it begins in `out`, [(where, number read)]]
    for r in rows:
        if not start <= r.leaf <= end:
            continue
        h = heading(r, ["caput", "lectio"])
        loose = LOOSE.fullmatch(r.text) if not h and r.kind != "small" and len(r.text) < 24 and r.text.replace("l", "I").replace("ı", "I")[:7].isupper() else None
        if h and h[0] == "caput":
            chapters.append([len(out), []])
        elif h or loose:
            found = chapters[-1][1]
            n = h[1] if h else number(loose[1])
            if not found or len(out) - found[-1][0] > 12:
                found.append((len(out), n))
        out.append(r)
    for at, found in chapters:
        if not found:
            continue
        for (i, _), n in zip(found, numbered([n for _, n in found], begun=found[0][0] - at > 30)):
            out[i] = out[i]._replace(kind="head", text=f"LECTIO {n}.") if n else out[i]._replace(kind="small")
    return out
