"""The other works, each by its place in the volumes and the headings that divide it."""
import re

from lectures import lectures, lessons
from mend import mended
from model import Book, Passage, number_refs, split_long
from outline import sections
from vives import join
from scholastic import members

NAMES = {"liber": "Liber", "pars": "Pars", "tractatus": "Tractatus", "distinctio": "Distinctio", "psalmus": "Psalmus", "caput": "Caput",
         "lectio": "Lectio", "quaestio": "Quaestio", "quodlibet": "Quodlibet", "articulus": "Articulus", "opusculum": "Opusculum"}


def outlined(levels, places, implied=True):
    """[Section] of a work; places: [(rows, start leaf, end leaf, what it begins in)]."""
    out = []
    for rows, start, end, begin in places:
        prefix = tuple(b for b in begin if b[0] not in levels)
        out += [s._replace(path=prefix + s.path) for s in sections(rows, levels, start, end, begin=tuple(b for b in begin if b[0] in levels), implied=implied)]
    return out


def book_list(levels, places, disputed=False):
    """[Book]: one for each question of disputed questions, with their articles in it; else one for each lecture or chapter."""
    books, order = {}, []
    for s in outlined(levels, places, disputed):
        path = [(l, n) for l, n in s.path if not (disputed and l == "articulus")]
        ref = ".".join(str(n) for _, n in path) or "pr"
        if s.name and not disputed:
            ref, label = ref, ", ".join(f"{NAMES[l]} {n}" for l, n in path)
        else:
            label = ", ".join(f"{NAMES[l]} {n}" for l, n in path)
        title = mended(s.title)
        if ref not in books:
            order.append(ref)
            head = title if not (disputed and dict(s.path).get("articulus")) else ""
            books[ref] = Book(ref, (label[:1] + label[1:].lower() if label else "Prooemium") + (f" · {head}" if head and len(head) < 160 else ""), [])
        b = books[ref]
        paragraphs = [mended(p) for p in s.paragraphs]
        if not disputed and len(paragraphs) > 1 and re.match(r"[a-zæœ].{0,90}[.?]$", paragraphs[0]):          # the end of the editors' summary
            del paragraphs[0]
        article = dict(s.path).get("articulus") if disputed else None
        found = members(str(article), paragraphs) if article else [("", p) for p in paragraphs]
        for i, (r, p) in enumerate(found):
            b.passages += [Passage(r, t, ()) for t in split_long((f"{title}\n\n" if article and title and not i else "") + p)]
    for r in list(books):                                        # the heading of the first lecture was not read
        if not disputed and re.fullmatch(r"\d+", r) and f"{r}.1" not in books and any(x.startswith(f"{r}.") for x in books):
            b = books[r]
            b.ref, b.label = f"{r}.1", f"{b.label.split(' · ')[0]}, lectio 1"
        elif "lectio" in levels and not disputed and re.fullmatch(r"\d+", r) and f"{r}.1" in books:          # what stands before it is part of it
            books[f"{r}.1"].passages[:0] = books[r].passages
            books[r].passages = []
    out = [books[r] for r in order if books[r].passages]
    for b in out:
        if not disputed:
            for n, p in enumerate(b.passages, 1):
                p.ref = str(n)
        number_refs(b.passages)
    return out


def titled(books):
    """Where the heading of a chapter, in small letters, came as its first paragraph or two, it is made the title."""
    for b in books:
        head = ""
        while " · " not in b.label and len(b.passages) > 1 and len(b.passages[0].text) < 180 and not re.search(r"[.?]$", head) and re.match(r"[A-ZÆŒ]" if not head else r".", b.passages[0].text):
            head = join(head, b.passages.pop(0).text) if head else b.passages.pop(0).text
        if head:
            b.label += f" · {head.rstrip('.')}"
            for n, p in enumerate(b.passages, 1):
                p.ref = str(n)


# (key, title, levels, [(volume, first leaf, last leaf, what is counted on from)])
COMMENTARIES = [
    ("job", "Expositio super Iob (on Job)", "caput lectio", [(18, 9, 235, ())]),
    ("psalms", "In Psalmos expositio (on Psalms 1-51)", "psalmus", [(18, 236, 561, ())]),
    ("isaiah", "In Isaiam (on Isaiah)", "caput lectio", [(18, 678, 829, ()), (19, 9, 76, (("caput", 40),))]),
    ("jeremiah", "In Ieremiam (on Jeremiah)", "caput lectio", [(19, 77, 208, ())]),
    ("lamentations", "In Threnos (on Lamentations)", "caput lectio", [(19, 209, 234, ())]),
    ("matthew", "In Matthaeum (on Matthew)", "caput", [(19, 235, 680, ())]),
    ("john", "In Ioannem (on John)", "caput lectio", [(19, 681, 850, ()), (20, 9, 384, (("caput", 4),))]),
    ("romans", "In epistolam ad Romanos (on Romans)", "caput lectio", [(20, 385, 609, ())]),
    ("1-corinthians", "In epistolam I ad Corinthios (on 1 Corinthians)", "caput lectio", [(20, 610, 768, ()), (21, 9, 65, (("caput", 12),))]),
    ("2-corinthians", "In epistolam II ad Corinthios (on 2 Corinthians)", "caput lectio", [(21, 66, 181, ())]),
    ("galatians", "In epistolam ad Galatas (on Galatians)", "caput lectio", [(21, 182, 266, ())]),
    ("ephesians", "In epistolam ad Ephesios (on Ephesians)", "caput lectio", [(21, 267, 350, ())]),
    ("philippians", "In epistolam ad Philippenses (on Philippians)", "caput lectio", [(21, 351, 385, ())]),
    ("colossians", "In epistolam ad Colossenses (on Colossians)", "caput lectio", [(21, 386, 420, ())]),
    ("1-thessalonians", "In epistolam I ad Thessalonicenses (on 1 Thessalonians)", "caput lectio", [(21, 421, 443, ())]),
    ("2-thessalonians", "In epistolam II ad Thessalonicenses (on 2 Thessalonians)", "caput lectio", [(21, 444, 459, ())]),
    ("1-timothy", "In epistolam I ad Timotheum (on 1 Timothy)", "caput lectio", [(21, 460, 509, ())]),
    ("2-timothy", "In epistolam II ad Timotheum (on 2 Timothy)", "caput lectio", [(21, 510, 539, ())]),
    ("titus", "In epistolam ad Titum (on Titus)", "caput lectio", [(21, 540, 562, ())]),
    ("philemon", "In epistolam ad Philemonem (on Philemon)", "caput lectio", [(21, 563, 568, ())]),
    ("hebrews", "In epistolam ad Hebraeos (on Hebrews)", "caput lectio", [(21, 569, 752, ())]),
]


def commentary(levels, places, load):
    """[Book] of one of these; load(volume) gives its rows."""
    levels = levels.split()
    return book_list(levels, [(lessons(load(v), a, b) if "lectio" in levels else load(v), a, b, begin) for v, a, b, begin in places])


# The commentaries on Aristotle: (key, title, [(book, volume, first leaf, last leaf)], the last lecture that is his)
ARISTOTLE = [
    ("on-interpretation", "In Perihermeneias (on Aristotle's On Interpretation I-II 2)", [(1, 22, 9, 65), (2, 22, 66, 114)], (2, 2)),          # the rest is Cajetan's
    ("posterior-analytics", "In Posteriorum Analyticorum libros (on Aristotle's Posterior Analytics)", [(1, 22, 115, 240), (2, 22, 241, 303)], None),
    ("physics", "In Physicorum libros (on Aristotle's Physics)", [(1, 22, 304, 349), (2, 22, 350, 392), (3, 22, 393, 432), (4, 22, 433, 505), (5, 22, 506, 537),
                                                                  (6, 22, 538, 596), (7, 22, 597, 630), (8, 22, 631, 722)], None),
    ("on-the-heavens", "In De caelo et mundo (on Aristotle's On the Heavens I-III 8)", [(1, 23, 9, 108), (2, 23, 109, 204), (3, 23, 205, 248)], (3, 8)),   # Peter of Auvergne's
    ("generation-and-corruption", "In De generatione et corruptione (on Aristotle's Generation and Corruption I 1-17)", [(1, 23, 276, 350)], (1, 17)),
    ("meteorology", "In Meteorologicorum libros (on Aristotle's Meteorology I-II 10)", [(1, 23, 395, 447), (2, 23, 448, 506)], (2, 10)),
    ("on-the-soul", "In De anima (on Aristotle's On the Soul)", [(1, 24, 9, 62), (2, 24, 63, 140), (3, 24, 141, 204)], None),
    ("sense", "In De sensu et sensato (on Aristotle's On Sense)", [(0, 24, 205, 276)], None),
    ("memory", "In De memoria et reminiscentia (on Aristotle's On Memory)", [(0, 24, 277, 300)], None),
    ("metaphysics", "In Metaphysicorum libros (on Aristotle's Metaphysics)", [(1, 24, 343, 409), (2, 24, 410, 423), (3, 24, 424, 468), (4, 24, 469, 518), (5, 24, 519, 597), (6, 24, 598, 616),
                                                                             (7, 24, 617, 660), (7, 25, 9, 51), (8, 25, 52, 71), (9, 25, 72, 101), (10, 25, 102, 140), (11, 25, 141, 191), (12, 25, 192, 238)], None),
    ("ethics", "In decem libros Ethicorum (on Aristotle's Nicomachean Ethics)", [(1, 25, 239, 295), (2, 25, 296, 328), (3, 25, 329, 388), (4, 25, 389, 437), (5, 25, 438, 487), (6, 25, 488, 527),
                                                                                (7, 25, 528, 578), (8, 25, 579, 622), (9, 26, 9, 49), (10, 26, 50, 96)], None),
    ("politics", "In libros Politicorum (on Aristotle's Politics I-III 6)", [(1, 26, 97, 146), (2, 26, 147, 212), (3, 26, 213, 233)], (3, 6)),    # Peter of Auvergne's
    ("de-causis", "Super librum De causis (on the Book of Causes)", [(0, 26, 522, 579)], None),
]


def aristotle(places, last, load):
    """[Book] of one of these; load(volume) gives its rows."""
    out, done = [], {}
    for book, volume, start, end in places:
        rows = lectures(load(volume), start, end, done.get(book, 0))
        for b in book_list(["lectio"], [(rows, start, end, ())]):
            n = int(b.ref) if b.ref.isdigit() else 0
            if last and (book, n) > last:
                break
            done[book] = n
            if book:
                b.ref = f"{book}.{n}" if n else f"{book}.pr"
                b.label = f"Liber {book}, {b.label[:1].lower()}{b.label[1:]}"
            out.append(b)
    return out


# The shorter works that are his: (key, title, levels, volume, first leaf, last leaf, the last chapter that is his). Each begins a page of its own.
OPUSCULA = [
    ("compendium", "Compendium theologiae (Compendium of Theology)", "caput", 27, 9, 135, None),
    ("reasons-of-faith", "De rationibus fidei (Reasons for the Faith)", "caput", 27, 136, 151, None),
    ("ten-commandments", "In duo praecepta caritatis et in decem legis praecepta (On the Ten Commandments)", "caput", 27, 152, 178, None),
    ("articles-of-faith", "De articulis fidei et Ecclesiae sacramentis (On the Articles of Faith and the Sacraments)", "caput", 27, 179, 190, None),
    ("lords-prayer", "Expositio orationis Dominicae (On the Lord's Prayer)", "caput", 27, 191, 206, None),
    ("hail-mary", "Expositio de Ave Maria (On the Hail Mary)", "caput", 27, 207, 210, None),
    ("creed", "In Symbolum Apostolorum (On the Apostles' Creed)", "caput", 27, 211, 237, None),
    ("hundred-and-eight-articles", "Responsio de CVIII articulis (Reply on 108 Articles)", "quaestio", 27, 238, 255, None),
    ("forty-two-articles", "Responsio ad magistrum Ioannem de Vercellis de articulis XLII (Reply on 42 Articles)", "articulus", 27, 256, 263, None),
    ("thirty-six-articles", "Responsio de articulis XXXVI ad lectorem Venetum (Reply on 36 Articles)", "articulus", 27, 264, 271, None),
    ("six-articles", "Responsio de VI articulis ad lectorem Bisuntinum (Reply on 6 Articles)", "quaestio", 27, 272, 273, None),
    ("separate-substances", "De substantiis separatis (On Separate Substances)", "caput", 27, 281, 318, None),
    ("unity-of-the-intellect", "De unitate intellectus contra Averroistas (On the Unity of the Intellect)", "caput", 27, 319, 343, None),
    ("kingship", "De regno ad regem Cypri (On Kingship I-II 4)", "liber caput", 27, 344, 420, (2, 4)),          # the rest is Ptolemy of Lucca's
    ("duchess-of-brabant", "Epistola ad ducissam Brabantiae (Letter to the Duchess of Brabant)", "caput", 27, 421, 424, None),
    ("absolution", "De forma absolutionis (On the Form of Absolution)", "caput", 27, 425, 431, None),
    ("decretals", "Expositio super primam et secundam Decretalem", "caput", 27, 432, 446, None),
    ("lots", "De sortibus (On the Casting of Lots)", "caput", 27, 447, 456, None),
    ("astrology", "De iudiciis astrorum (On the Judgements of the Stars)", "caput", 27, 457, 457, None),
    ("eternity-of-the-world", "De aeternitate mundi (On the Eternity of the World)", "caput", 27, 458, 461, None),
    ("being-and-essence", "De ente et essentia (On Being and Essence)", "caput", 27, 476, 487, None),
    ("principles-of-nature", "De principiis naturae (On the Principles of Nature)", "caput", 27, 488, 494, None),
    ("mixture-of-elements", "De mixtione elementorum (On the Mixture of Elements)", "caput", 27, 510, 511, None),
    ("hidden-workings", "De occultis operibus naturae (On the Hidden Workings of Nature)", "caput", 27, 512, 515, None),
    ("motion-of-the-heart", "De motu cordis (On the Motion of the Heart)", "caput", 27, 516, 519, None),
    ("buying-and-selling", "De emptione et venditione ad tempus (On Buying and Selling on Credit)", "caput", 28, 473, 474, None),
    ("boethius-hebdomads", "In librum Boetii De hebdomadibus (on Boethius' De hebdomadibus)", "caput", 28, 476, 489, None),
    ("boethius-trinity", "In librum Boetii De Trinitate (on Boethius On the Trinity)", "quaestio articulus", 28, 490, 558, None),
    ("contra-impugnantes", "Contra impugnantes Dei cultum et religionem (Against Those Who Assail the Worship of God and Religion)", "pars caput", 29, 11, 126, None),
    ("perfection", "De perfectione spiritualis vitae (On the Perfection of the Spiritual Life)", "caput", 29, 127, 166, None),
    ("contra-retrahentes", "Contra doctrinam retrahentium homines a religionis ingressu (Against Those Who Keep Men from Religious Life)", "caput", 29, 167, 200, None),
    ("corpus-christi", "Officium de festo Corporis Christi (Office for the Feast of Corpus Christi)", "caput", 29, 345, 353, None),
    ("errors-of-the-greeks", "Contra errores Graecorum (Against the Errors of the Greeks)", "caput", 29, 354, 383, None),
    ("divine-names", "In librum Dionysii De divinis nominibus (on Dionysius' Divine Names)", "caput lectio", 29, 384, 590, None),
]


def opusculum(entry, load):
    """[Book] of one of these."""
    key, title, levels, volume, start, end, last = entry
    levels = levels.split()
    books = book_list(levels, [(load(volume), start, end, ())], disputed=levels[-1] == "articulus" and len(levels) > 1)
    titled(books)
    if last:
        books = [b for b in books if tuple(int(n) for n in re.findall(r"\d+", b.ref)) <= last]
    return books
