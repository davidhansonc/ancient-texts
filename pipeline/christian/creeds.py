"""Schaff's Creeds of Christendom (CCEL), whose volumes 2 and 3 print an original and its translation in two columns.

`volume` reads a whole volume in English; `creed` reads one creed's original with the English beside it, row by row."""
import re
import unicodedata
from collections import Counter

import thml

FOREIGN = {"LA", "EL", "DE", "FR", "IT", "NL", "HE"}
END = re.compile(r"[.?!:;—][\"'’”»)\]\d*†‡]*$")


def cells_of(tr):
    notes = []
    out = []
    for c in tr:
        mine = []
        words = unicodedata.normalize("NFC", thml.squeeze(thml.text_of(c, mine))).replace("l’ater", "Vater")
        out.append("" if re.fullmatch(r"[—\-– ]+", words) else words)
        notes.append(mine)
    if len(out) in (4, 6) and len(out) % 2 == 0:            # a list printed in two columns inside each column
        half = len(out) // 2
        out = [" ".join(x for x in out[:half] if x), " ".join(x for x in out[half:] if x)]
        notes = [sum(notes[:half], []), sum(notes[half:], [])]
    return out, notes


def english_columns(table):
    """The columns of a table that are in English, when others are not; None when all go together."""
    found, size = other_columns(table)
    return None if not found or found == set(size) else [i for i in sorted(size) if i not in found]


def foreign(table):
    return bool(other_columns(table)[0])


def other_columns(table):
    size, other = Counter(), Counter()
    for tr in table.iter("tr"):
        cells = list(tr)
        if len(cells) not in (2, 3):
            continue
        for i, c in enumerate(cells):
            size[i] += len("".join(c.itertext()))
            for s in c.iter():
                if (s.get("lang") or "").upper() in FOREIGN:
                    other[i] += len("".join(s.itertext()))
                    if s is c:
                        break
    return {i for i in size if other[i] > 0.4 * size[i]}, size


def volume(path, skip):
    """The chapters of a volume, from its two columns only the English."""
    def rows(table):
        wanted = english_columns(table)
        for tr in table.iter("tr"):
            cells, notes = cells_of(tr)
            pick = [i for i in range(len(cells)) if wanted is None or len(cells) < 2 or i in wanted]
            yield [cells[i] for i in pick], [n for i in pick for n in notes[i]], foreign(table)

    found = [c for c in thml.chapters(path, r"(?i)index|title page", rows) if not re.match(skip, c.titles[-1])]
    for c in found:
        if c.titles[-1].startswith("The Orthodox Confession of the Eastern Church, A.D. 1643"):       # CCEL's mistake
            c.titles[-1] = "The Dogmatic Decrees of the Vatican Council, A.D. 1870"
    return found


def columns(path, title, left, right, head):
    """[(label, [(original, English)], notes)] of the division so entitled. `left` and `right` are the numbers of the
    columns, `head` is what opens a chapter in the original's column. Sentences broken by the end of a page are joined."""
    found = [d for d in thml.parse(path).iter() if re.fullmatch(r"div\d", d.tag) and re.search(title, d.get("title") or "")]
    found = [d for d in found if not any(x is not d and x in found for x in d.iter())][:1]
    assert found, title
    out = [["", [], []]]
    naming = False
    for tr in found[0].iter("tr"):
        cells, notes = cells_of(tr)
        if right is not None and len(cells) == 1 and not any((x.get("lang") or "").upper() in FOREIGN for x in tr.iter()):
            cells, notes = [cells[0] if i == right else "" for i in range(max(left, right) + 1)], [notes[0] if i == right else [] for i in range(max(left, right) + 1)]
        if len(cells) <= left or not cells[left] and (right is None or len(cells) <= right or not cells[right]):
            continue
        ours, theirs = cells[left], cells[right] if right is not None and len(cells) > right else ""
        own = notes[left] + (notes[right] if right is not None and len(cells) > right else [])
        pairs = out[-1][1]
        if pairs and not ours:
            pairs[-1] = (pairs[-1][0], f"{pairs[-1][1]} {theirs}".strip())
            out[-1][2] += [(len(pairs), n, w) for n, w in own]
            continue
        if ours and re.match(head, ours) and len(ours) < 160:
            label = re.sub(r"(?<=[A-Z])8|8(?=[A-Z])", "S", ours).strip(" .,()")
            if len(pairs) == 1 and out[-1][0] and len(pairs[0][0]) < 30:      # two headings together
                out[-1][0] += " · " + label
            else:
                out.append([label, [], []])
            naming = len(ours) < 22
            pairs = out[-1][1]
        else:
            if naming and len(ours) < 110 and not re.match(r"Frage", ours):
                out[-1][0] += " · " + ours.strip("[] .,")
            naming = False
            last = pairs[-1] if pairs else None
            if last and len(last[0]) > 60 and (not END.search(last[0]) or last[1] and not END.search(last[1]) or ours[:1].islower()):
                pairs[-1] = (f"{last[0]} {ours}".strip(), f"{last[1]} {theirs}".strip())
                out[-1][2] += [(len(pairs), n, w) for n, w in own]
                continue
        pairs.append((ours, theirs))
        out[-1][2] += [(len(pairs), n, w) for n, w in own]
    return [c for c in out if c[1]]


def apart(path, title, cuts, english, english_cuts):
    """The same for a creed whose translation is printed after the original: both are cut at the headings given,
    [(what the heading is, label)], and the parts with the same label go together."""
    chapters = thml.chapters(path)

    def parts(title, cuts):
        c = next(c for c in chapters if re.search(title, c.titles[-1]))
        out, at, moved, now = {}, 0, {}, None
        for i, p in enumerate(c.paragraphs, 1):
            if at < len(cuts) and re.match(cuts[at][0], p):
                now = out.setdefault(cuts[at][1], ([], [])) if cuts[at][1] else None
                at += 1
            if now is None or re.fullmatch(r"[—\-– ]+", p):
                continue
            if now[0] and re.fullmatch(r"[IVXL]+\.|Articulus Primus\.|Art(icle|\.) [IVXL]+\.?", now[0][-1]):       # the number of an article stands alone
                now[0][-1] += " " + p
            else:
                now[0].append(p)
            now[1].extend((len(now[0]), n, w) for where, n, w in c.notes if where == i)
        assert at == len(cuts), (title, cuts[at])
        return out

    ours, theirs = parts(title, cuts), parts(english, english_cuts)
    return [[label, (ps, theirs.get(label, ([], []))[0]), notes] for label, (ps, notes) in ours.items()]


NONE = r"(?!)"
CANONS = ["I. De divina praedestinatione", "II. De morte Christi", "III et IV. De hominis corruptione et conversione", "V. De perseverantia sanctorum"]
# key: volume, title of the division in CCEL, column of the original, column of the English, what opens a chapter
CREEDS = {
    "trent": (2, r"Canones et Decreta", 0, 1, r"Sessio |Caput |Canon(es)?\b(?!.*—)|De(cretum|cretum)|DECRETUM"),
    "tridentine-profession": (2, r"Profession of the Trid", 0, 1, NONE),
    "immaculate-conception": (2, r"Immaculate Conc", 0, 1, NONE),
    "syllabus": (2, r"Papal Syllabus", 0, 1, r"§|II\.—RATIO"),
    "vatican": (2, r"Eastern Church, A.D. 1643", 0, 1, r"Constitutio|CONSTITUTIO|Caput|Canones|CANONES"),          # so CCEL entitles it
    "immortale-dei": (2, r"Leo XIII\., Imm", 0, 1, NONE),
    "bonn": (2, r"Fourteen Theses", 1, 0, r"Art"),
    "mogila-greek": (2, r"Eastern Church\.$", 0, None, r"(Ἐ|Ἑ|Ε)ρώτησις|\w+ μέρος"),
    "mogila-latin": (2, r"Eastern Church\.$", 1, None, r"Qu[aæ]+stio|Pars"),
    "dositheus-greek": (2, r"Dositheus", 0, None, r"Ὅρος|(Ἐ|Ἑ|Ε)ρώτησις"),
    "dositheus-latin": (2, r"Dositheus", 1, None, r"Decretum|Qu[aæ]+stio"),
    "luther-catechism": (3, r"Small Cat", 0, 1, r"\(?D(as|er) \w+ Haupt"),
    "concord": (3, r"Formula of Con", 0, 1, r"Art\.|De Compend"),
    "saxon-german": (3, r"Saxon Vis", 0, 2, r"Der \w+ Artikel|Falsche"),
    "saxon-latin": (3, r"Saxon Vis", 1, 2, r"Art\.|Falsa"),
    "zwingli-german": (3, r"Zwingli, A.D", 0, None, NONE),
    "zwingli-latin": (3, r"Zwingli, A.D", 1, None, NONE),
    "berne-german": (3, r"Berne", 0, None, NONE),
    "berne-latin": (3, r"Berne", 1, None, NONE),
    "helvetic-1-german": (3, r"First Helv", 0, None, r"\[?[IVX]+\.\]? "),
    "helvetic-1-latin": (3, r"First Helv", 1, None, r"\[?[IVX]+\.\]? "),
    "heidelberg": (3, r"Heidelberg Cat", 0, 1, r"Der \w+ Theil|Von "),
    "french": (3, r"French Conf", 0, 1, r"Art|[IVXL]+\.$|Au Roy"),
    "belgic": (3, r"Belgic", 0, 1, r"Art"),
    "scotch-latin": (3, r"^The Scotch", 1, 0, r"Art|Pr[aæ]+f"),
    "national-covenant": (3, r"Second Scotch", 1, 0, NONE),
    "thirty-nine-latin": (3, r"Thirty-Nine", 0, 1, r"[IVXL]+\. ?(\[|$)"),
    "lambeth": (3, r"Lambeth Art", 0, 1, NONE),
    "remonstrance-dutch": (3, r"Arminian", 0, 2, r"Art"),
    "remonstrance-latin": (3, r"Arminian", 1, 2, r"Art"),
    "westminster-latin": (3, r"American Alt", 1, 0, r"Cap"),
    "westminster-catechism-latin": (3, r"Shorter", 1, 0, NONE),
    "waldenses": (3, r"Waldenses", 0, 1, NONE),
    "geneva": (3, r"Free Church of Geneva", 0, 1, NONE),
    "italy": (3, r"Church in Italy", 0, 1, NONE),
    "moravian": (3, r"Moravian", 0, 1, NONE),
    "helvetic-2": (3, r"Second Helvetic Confession\.$", [(r"PRÆFATIO", "Præfatio")] + [(rf"CAP\. {n}\.$", n) for n in
                   "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII XXIII XXIV XXV XXVI XXVII XXVIII XXIX XXX".split()],
                   r"Helvetic Confession in English", None),
    "dort": (3, r"Synod of Dort", [(r"Judicium Synodi", "Præfatio")] + [x for name, head in zip(CANONS, ("primum", "Secundum", "Tertium et Q", "Quintum"))
             for x in ((head, name), (r"Rejectio Err", f"{name}: rejectio errorum"))] + [("Conclusio", "Conclusio"), ("Sententia Synodi", "Sententia Synodi de Remonstrantibus")]
             + [("The Canons of the Synod", None)], r"Synod of Dort",
             [(rf"{head}.*HEADS? OF DOC", name) for name, head in zip(CANONS, ("FIRST", "SECOND", "THIRD", "FIFTH"))] + [("Conclusion", "Conclusio")]),
}


def creed(path, key):
    """[(label, [the original's paragraphs], [the English ones], notes)]; where the two have as many, each stands beside its own."""
    _, title, left, right, head = CREEDS[key]
    if isinstance(left, list):
        english = head or [(r"CHAPTER " + what[6:-1] if what.startswith("CAP") else None, label) for what, label in left]
        found = apart(path, title, left, right, [x for x in english if x[0]])
        return [(f"Caput {label}" if re.fullmatch("[IVX]+", label) else label, *sides, notes) for label, sides, notes in found]
    return [(label, [a for a, _ in pairs], [b for _, b in pairs], notes) for label, pairs, notes in columns(path, title, left, right, head)]
