"""The commentary on the Sentences, volumes 7-11: each distinction with Peter Lombard's text, its division, questions and exposition."""
import re
from collections import OrderedDict

from mend import mended
from model import Book, Passage, number_refs, split_long
from outline import SECTIONS, caps, heading, sections
from scholastic import members
from vives import NOTE, tidy

LEVELS = ["distinctio", "quaestio", "articulus"]


def with_lombard(rows, lost=()):
    """Peter Lombard's text, from the heading of a distinction to the next heading, stands in small type: here it is text. lost: leaves that begin a distinction whose
    heading, at the foot of the page before, was not read."""
    out, inside, before = [], False, ""
    for r in rows:
        if lost and r.leaf == lost[0]:
            out.append(r._replace(y=0, kind="head", text="DISTINCTIO"))
            lost, inside, before = lost[1:], True, ""
        if h := heading(r, LEVELS):
            inside, before = h[0] == "distinctio", ""
        elif re.match(SECTIONS, r.text) and caps(r.text):
            inside = False
        elif inside and r.kind == "small" and not NOTE.match(r.text):
            text = tidy(r.text)
            new = not before or re.search(r"[.?!»]\W*$", before) and (len(before) < 38 or len(text) < 45 and re.match(r"(?:De|Quod|Quid|An|Utrum|Quare|Quo\w+|Hic|Si|Cur|Item|Unde|Aliter|Alia) .*[.?]$", text))
            r = r._replace(kind="para" if new else "more", text=text)
        before = r.text if inside and not h else before
        out.append(r)
    return out


def book_list(volumes):
    """[Book] for each distinction. volumes: [(rows, first book of the Sentences in it, start leaf, end leaf, the distinction before it, with_lombard()'s lost leaves …)]."""
    books = OrderedDict()
    for rows, liber, start, end, after, *lost in volumes:
        for s in sections(with_lombard(rows, lost), LEVELS, start, end, begin=(("distinctio", after),) if after else ()):
            at = dict(s.path)
            d = at.get("distinctio", 0)
            ref = f"{liber}.{d}" if d else f"{liber}.pr"
            b = books.setdefault(ref, Book(ref, f"Liber {liber}, distinctio {d}" if d else f"Liber {liber}, prooemium", []))
            title = mended(s.title)
            paragraphs = [mended(p) for p in s.paragraphs]
            if at.get("quaestio") or at.get("articulus"):
                q = f"{at.get('quaestio', 1)}"
                if at.get("articulus"):
                    found = members(f"{q}.{at['articulus']}", paragraphs)
                else:                                            # what opens a question, or a question of one article
                    single = any(re.match(r"S\w{4,8} ?\W{0,2}[—–-]|Respondeo", p) for p in paragraphs)
                    found = members(f"{q}.1", paragraphs) if single else [(f"{q} pr.", p) for p in paragraphs]
            else:
                name = {"divisio": "div.", "expositio": "expos.", "prooemium": "pr."}.get(s.name, "textus" if d else "pr.")
                found = [(name, p) for p in paragraphs]
            for i, (r, p) in enumerate(found):
                b.passages += [Passage(r, t, ()) for t in split_long((f"{title}\n\n" if title and not i else "") + p)]
    for b in books.values():
        number_refs(b.passages)
    return [b for b in books.values() if b.passages]


VOLUMES = [(7, 1, 14, 576, 0), (8, 2, 10, 602, 0), (9, 3, 10, 660, 0), (10, 4, 10, 625, 0), (11, 4, 7, 580, 22, 418)]
