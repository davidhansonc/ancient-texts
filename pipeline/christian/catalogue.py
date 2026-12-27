"""The books of the "Christian writers" pack: where each comes from, and how it is read.

A Text is one printed or typed text. `entries()` gives each work its text, or two: the original and an English
translation, lined up chapter by chapter where both have the same chapters and by length where they do not.

Only texts in the public domain are here: published before 1931, by an author who died before 1956. The one exception is
T. Austin-Sparks, whose publishers claim no copyright and ask that his texts be passed on unchanged and free of charge.
Left out on purpose: reprints whose wording was modernized (several of A. B. Simpson's on archive.org), and pieces of
M. E. Barber's first printed after 1930.
"""
import html
import re
from dataclasses import dataclass, field
from pathlib import Path

import scan
import texts
import thml
from model import Book, Passage, Work, attach, number_refs, split_long

HERE = Path(__file__).resolve().parent
ARCHIVE = "https://archive.org/download/"
VERSIONS = "Christian Classics Ethereal Library, Project Gutenberg and archive.org, December 2026"

SHARE = ("In keeping with T. Austin-Sparks' wishes that what was freely received should be freely given and not sold for profit, and that his "
         "messages be reproduced word for word, we ask if you choose to share these messages with others, to please respect his wishes and offer "
         "them freely - free of any changes, free of any charge (except necessary distribution costs) and with this statement included.")


@dataclass
class Text:
    item: str                # archive.org item, or the address of the file
    file: str = ""           # file in the item
    language: str = "en"
    edition: str = ""        # what the reader is shown as its source
    heads: str = None        # what opens a chapter, when texts.FAMILIES does not find it
    start: str = None
    end: str = None
    chapters: str = ""       # for a scan: its list in data/chapters
    verse: bool = False      # poems: lines and stanzas are kept
    reread: bool = False     # read anew by ocr.py: data/ocr/<item>.tsv.xz
    skip: str = r"$^"        # for CCEL: divisions left out, by title
    outer: int = 0           # for CCEL: how many outer titles all divisions share
    labels: dict = field(default_factory=dict)     # chapter labels put right by hand: {number in order: label}
    pick: tuple = ()         # the chapters taken and their order, by number, 0 for none that fits; empty for all

    @property
    def url(self):
        return self.item if self.item.startswith("https:") else f"{ARCHIVE}{self.item}/{self.file}"

    @property
    def local(self):
        """Where fetch.py puts it."""
        return re.sub(r"[^\w.-]+", "_", self.url.split("://")[1].replace("archive.org/download/", ""))


@dataclass
class Entry:
    author: str
    key: str
    title: str
    text: Text
    english: Text = None
    info: str = ""
    license: str = "Public domain"
    closing: str = ""        # a statement that goes with the text


@dataclass
class Chapter:
    label: str
    paragraphs: list
    notes: list = field(default_factory=list)      # (number of the paragraph, mark, words)


def listed(name):
    rows = (HERE / "data" / "chapters" / f"{name}.tsv").read_text("utf-8").splitlines()
    return [(int(r[0]), *(r[1:] + [""] * 3)[:3]) for r in (row.split("\t") for row in rows if row)]


def mended(paragraphs):
    """Joins the paragraphs that an e-book broke in the middle of a sentence."""
    out = []
    for p in paragraphs:
        if out and "\n" not in p + out[-1] and re.search(r"[\w,’'-]$", out[-1]) and re.match(r"['‘\"“(]?[a-z]", p) and not re.match(r"[ivxl]+\.", p):
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def garbled(p):
    """Whether a paragraph of a scan is a drawing or a torn table that was read as letters."""
    words = p.split()
    good = r"[\W_]*(?:[^\W\d_]{2,}(?:['’\-.—][^\W\d_]*)*|[AaIO&]|\d+(?:[:.,–-]\d+)*|[ivxlcIVXLC]+|[A-Za-z]\.)[\W_]*"
    return len(words) > 2 and sum(1 for w in words if not re.fullmatch(good, w)) > .42 * len(words)


def read(text, src):
    """The chapters of a text."""
    path = src / text.local
    if text.chapters:
        from repair import Mender, initial, ligatures
        book = scan.reread(HERE / "data" / "ocr" / f"{text.item}.tsv.xz") if text.reread else scan.pages(path)
        if text.language == "de":
            for line in (x for p in book for x in p.lines):
                line.text = ligatures(line.text)
        rows = [r for r in listed(text.chapters) if r[1] != "="]
        fixes = [(old, new) for _, mark, old, new in listed(text.chapters) if mark == "="]     # misread anywhere in the book
        for line in (x for p in book for x in p.lines if fixes):
            for old, new in fixes:
                line.text = line.text.replace(old, new)
        if text.verse:                                   # where the original of a poem stands
            for p in book:
                p.lines = [x for x in p.lines if not re.match(r"\((?:Vo|VoL)\S* ", x.text)]
        found = scan.chapters(book, [r[:3] for r in rows], text.verse)
        mender = Mender(text.language, " ".join(p for _, ps in found for p in ps))
        right = {(label, n): new for n, (_, label, _, new) in enumerate((r for r in rows if r[1] != "-")) if new}
        for n, (label, ps) in enumerate(found):          # the chapter's first word, by hand or by rule
            ps[:3] = [initial(p) if text.language == "en" and (label, n) not in right else p for p in ps[:3]]
            for old, new in (r.split("=>") for r in right.get((label, n), "").split(";;") if r):
                ps[:3] = [p.replace(old, new, 1) for p in ps[:3]]
        found = [Chapter(label, [mender.text(p) for p in ps if p.strip() and not garbled(p) and not re.fullmatch(r"\W*(?:CHAPTER|Chapter) [\w.]{1,8}\W*", p)]) for label, ps in found]
    elif path.suffix == ".xml":
        found = ccel(path, text)
    else:
        blocks = texts.epub(path) if path.suffix == ".epub" else texts.gutenberg(path)
        found = [Chapter(label, mended(ps)) for label, ps in (c[:2] for c in texts.sections(blocks, text.heads, text.start, text.end))]
    for i, c in enumerate(found, 1):
        c.label = text.labels.get(i, c.label)
    if text.pick:
        found = [found[i - 1] if i else Chapter("", []) for i in text.pick]
    if not found:
        raise SystemExit(f"nothing read from {text.local}")
    return found


def ccel(path, text):
    out = []
    for c in thml.chapters(path, text.skip):
        titles = [t for t in (c.titles[text.outer:] or c.titles[-1:]) if t]
        titles = [texts.tidy(t) for i, t in enumerate(titles) if t not in titles[:i]]
        if len(titles) > 1 and len(titles[0]) > 20:       # what sets a section apart comes first
            titles.reverse()
        # The heading is printed again over the text: it is the chapter's label already.
        named, n = scan.letters(" ".join(c.titles)), 0
        while n < min(5, len(c.paragraphs) - 1) and len(c.paragraphs[n]) < 140:
            t = scan.letters(c.paragraphs[n])
            if t in named or re.fullmatch(r"(?i)\W*(?:chapter|section|part|book|period|§|preface|[\w-]+ day|[ivxl]+|history|appendix|note)\b[\w .:]{0,12}\W*", c.paragraphs[n]):
                n += 1
            else:
                break
        notes = [(max(p - n, 1), mark, words) for p, mark, words in c.notes]
        out.append(Chapter(" · ".join(titles), [t for t in c.paragraphs[n:]], notes))
    return out


LANGUAGE = {"en": "English", "fr": "French", "de": "German", "nl": "Dutch", "es": "Spanish", "it": "Italian", "lat": "Latin", "zh": "Chinese"}


def book_of(number, chapter, title):
    passages, notes = [], []
    marks = {}
    for at, mark, words in chapter.notes:
        marks.setdefault(at, []).append((mark, words))
    for n, p in enumerate(chapter.paragraphs, 1):
        passages += [Passage(str(n), piece, (n,)) for piece in ([p] if "\n" in p else split_long(p))]
        notes += [(str(number), str(n), "en", mark, words) for mark, words in marks.get(n, [])]
    return Book(str(number), chapter.label or title, number_refs(passages), (number,)), notes


def work(entry, src):
    t, books, notes = entry.text, [], []
    chapters = read(t, src)
    if entry.closing:
        chapters.append(Chapter("Please share this freely", [entry.closing]))
    for i, c in enumerate(chapters, 1):
        b, more = book_of(i, c, entry.title)
        books.append(b)
        notes += more
    if len(books) == 1:
        books[0].ref = books[0].label = ""
        notes = [("", *n[1:]) for n in notes]
    name = LANGUAGE[t.language]
    w = Work(f"christian.{entry.key}", entry.author, entry.title, t.language, f"{name} · {t.edition}" if t.edition else name,
             t.edition, entry.license, entry.info, books=books, notes=notes)
    if entry.english:
        e = entry.english
        chapters = read(e, src)
        if len(chapters) == len(books):
            for b, c in zip(books, chapters):
                attach(b.passages, [((), p) for p in c.paragraphs])
        else:
            attach([p for b in books for p in b.passages], [((), p) for c in chapters for p in c.paragraphs])
        w.english = (f"English · {e.edition}", e.edition, 0.0)
    return w


def ccel_text(author, book, edition, **more):
    return Text(f"https://ccel.org/ccel/{author[0]}/{author}/{book}.xml", edition=edition, **more)


def gutenberg(number, edition, **more):
    return Text(f"https://gutenberg.pglaf.org/cache/epub/{number}/pg{number}.txt", edition=edition, **more)


def scanned(item, chapters, edition, **more):
    return Text(item, f"{item}_djvu.xml", edition=edition, chapters=chapters, **more)


def schaff():
    A = "Philip Schaff"
    for n, title, year, outer, by in [
        (1, "Apostolic Christianity, A.D. 1-100", "1882; 3rd edition 1890", 1, ""),
        (2, "Ante-Nicene Christianity, A.D. 100-325", "5th edition 1889", 0, ""),
        (3, "Nicene and Post-Nicene Christianity, A.D. 311-600", "5th edition 1889", 0, ""),
        (4, "Mediaeval Christianity, A.D. 590-1073", "1885", 1, ""),
        (5, "The Middle Ages, A.D. 1049-1294", "1907", 1, "Written by David S. Schaff, Philip Schaff's son, to complete his father's history."),
        (6, "The Middle Ages, A.D. 1294-1517", "1910", 0, "Written by David S. Schaff, Philip Schaff's son, to complete his father's history."),
        (7, "Modern Christianity: The German Reformation", "1888", 1, ""),
        (8, "Modern Christianity: The Swiss Reformation", "1892", 1, ""),
    ]:
        yield Entry(A, f"schaff.history-{n}", f"History of the Christian Church {n}: {title}", ccel_text("schaff", f"hcc{n}", f"{year}, CCEL", outer=max(outer, 1)), info=by)
    yield Entry(A, "schaff.person-of-christ", "The Person of Christ", ccel_text("schaff", "person", "CCEL", outer=1))
    yield Entry(A, "schaff.christ-of-the-gospels", "The Christ of the Gospels",
                ccel_text("schaff", "romance", "from The Romance of M. Renan, and the Christ of the Gospels, 1868, CCEL", skip=r"(?!The Christ of the Gospels)"))
    yield Entry(A, "schaff.oldest-church-manual", "The Oldest Church Manual, Called the Teaching of the Twelve Apostles",
                scanned("oldestchurchmanu00scha", "schaff-oldest-church-manual", "New York 1885", reread=True))
    yield Entry(A, "schaff.companion", "A Companion to the Greek Testament and the English Version",
                scanned("acompaniontotheg00schauoft", "schaff-companion", "New York 1883"))
    yield Entry(A, "schaff.bible-lands", "Through Bible Lands", scanned("throughbibleland00schauoft", "schaff-bible-lands", "New York 1878"))
    yield Entry(A, "schaff.literature-and-poetry", "Literature and Poetry", scanned("literaturepoetry00schauoft", "schaff-literature-and-poetry", "New York 1890", reread=True))
    yield Entry(A, "schaff.propaedeutic", "Theological Propaedeutic", scanned("theologicalpropd03scha", "schaff-propaedeutic", "New York 1893"))
    yield Entry(A, "schaff.apostolische-kirche", "Geschichte der apostolischen Kirche",
                scanned("geschichtederapo00schauoft", "schaff-apostolische-kirche", "Leipzig 1854", language="de", reread=True),
                scanned("historyoftheapos00schauoft", "schaff-apostolic-church", "History of the Apostolic Church, tr. E. D. Yeomans, 1853"))
    yield Entry(A, "schaff.alte-kirche", "Geschichte der alten Kirche",
                scanned("geschichtederal00schagoog", "schaff-alte-kirche", "Leipzig 1867", language="de", reread=True))
    yield Entry(A, "schaff.protestantismus", "Das Princip des Protestantismus",
                scanned("11340876bsb", "schaff-protestantismus", "Chambersburg 1845", language="de", reread=True))
    yield Entry(A, "schaff.suende", "Die Sünde wider den heiligen Geist",
                scanned("diesndewiderden01schagoog", "schaff-suende", "Halle 1841", language="de", reread=True))
    yield Entry(A, "schaff.neander", "August Neander: Erinnerungen",
                scanned("augustneander00scha", "schaff-neander", "Gotha 1886", language="de", reread=True))


TITLES = r"!(?-i:\d+\.\s+(?=[A-Z' ]{6}|\"[A-Z' ]{6}))"


def simpson():
    A = "A. B. Simpson"
    for key, title, year, item, file, more in [
        ("walking-in-the-spirit", "Walking in the Spirit", 1889, "WalkingInTheSpiritSimpson", "WalkingInTheSpirit", {}),
        ("fourfold-gospel", "The Fourfold Gospel", 1890, "TheFourfoldGospel", "", {}),
        ("larger-christian-life", "A Larger Christian Life", 1890, "ALargerChristianLife", "", {"heads": TITLES}),
        ("life-of-prayer", "The Life of Prayer", 1890, "TheLifeOfPrayer", "", {}),
        ("divine-emblems", "Divine Emblems in Genesis and Exodus", 1888, "DivineEmblemsInGenesisAndExodus", "", {}),
        ("holy-spirit", "The Holy Spirit, or Power from on High", 1895, "TheHolySpiritSimpson", "TheHolySpirit", {}),
        ("self-life-christ-life", "The Self Life and the Christ Life", 1897, "TheSelfLifeAndTheChristLife", "", {}),
        ("danger-lines", "Danger Lines in the Deeper Life", 1898, "DangerLinesInTheDeeperLife", "", {}),
        ("sweetest-christian-life", "The Sweetest Christian Life", 1899, "TheSweetestChristianLife", "", {}),
        ("service-for-the-king", "Service for the King", 1900, "ServiceForTheKing", "", {"heads": TITLES}),
        ("practical-christianity", "Practical Christianity", 1901, "PracticalChristianity", "", {}),
        ("cross-of-christ", "The Cross of Christ", 1910, "TheCrossOfChrist", "", {}),
        ("all-in-all", "All in All, or Christ in Colossians", None, "AllInAllSimpson", "AllInAll", {}),
        ("love-of-the-lord", "The Love of the Lord", None, "TheLoveOfTheLord", "TheLoveOfTheLord", {}),
        ("within-the-veil", "Within the Veil", None, "WithinTheVeilByAbSimpson", "WithinTheVeil", {}),
        ("challenge-of-missions", "The Challenge of Missions", 1926, "TheChallengeOfMissionsSimpson", "TheChallengeOfMissions", {}),
    ]:
        yield Entry(A, f"simpson.{key}", title, Text(item, f"{file or item}-A.B.Simpson.epub", edition=f"first published {year}, archive.org" if year else "archive.org", **more))
    for key, title, item, year in [
        ("christ-in-the-tabernacle", "Christ in the Tabernacle", "christintabernac00simp", 1888),
        ("fullness-of-jesus", "The Fulness of Jesus", "fullnessofjesuso00simp", 1890),
        ("names-of-jesus", "The Names of Jesus", "nameofjesus00simp", 1892),
        ("christ-of-the-forty-days", "The Christ of the Forty Days", "christoffortyday00simprich", 1890),
        ("heavenly-vision", "The Heavenly Vision", "heavenlyvision00simp", 1898),
        ("heaven-opened", "Heaven Opened: Expositions of the Book of Revelation", "heavenopened00simp", 1899),
        ("apostolic-church", "The Apostolic Church", "apostolicchurch00simp", 1900),
        ("when-the-comforter-came", "When the Comforter Came", "whencomfortercam00simp", 1911),
        ("life-more-abundantly", "Life More Abundantly", "lifemoreabundant00simp", 1912),
        ("earnests-of-the-coming-age", "Earnests of the Coming Age", "earnestsofcoming00simp", 1921),
    ]:
        yield Entry(A, f"simpson.{key}", title, scanned(item, f"simpson-{key}", str(year)))
    yield Entry(A, "simpson.days-of-heaven", "Days of Heaven upon Earth", gutenberg(28416, "1897, Project Gutenberg", heads=rf"!(?:{'|'.join(MONTHS)}) \d+\W*$"))
    yield Entry(A, "simpson.millennial-chimes", "Millennial Chimes: A Collection of Poems", scanned("millchimes00simp", "simpson-millennial-chimes", "1894", verse=True, reread=True))
    yield Entry(A, "simpson.songs-of-the-spirit", "Songs of the Spirit", scanned("songsofspirithit00simp", "simpson-songs-of-the-spirit", "1920", verse=True, reread=True))


MONTHS = "January February March April May June July August September October November December".split()


def murray():
    A = "Andrew Murray"
    yield Entry(A, "murray.abide-in-christ", "Abide in Christ", scanned("abideinchrist01murr", "murray-abide", "first published 1882"))
    yield Entry(A, "murray.like-christ", "Like Christ", scanned("likechristthough00murr", "murray-like-christ", "first published 1884"))
    for key, title, book, more in [
        ("school-of-prayer", "With Christ in the School of Prayer", "prayer", {}),
        ("new-life", "The New Life: Words of God for Young Disciples", "new_life", {}),
    ]:
        yield Entry(A, f"murray.{key}", title, ccel_text("murray", book, "CCEL", **more))
    yield Entry(A, "murray.holy-in-christ", "Holy in Christ", gutenberg(26990, "Project Gutenberg"))
    yield Entry(A, "murray.spirit-of-christ", "The Spirit of Christ", scanned("spiritofchristth00murr", "murray-spirit-of-christ", "first published 1888"))
    yield Entry(A, "murray.jesus-himself", "Jesus Himself", gutenberg(26003, "1893, Project Gutenberg", heads=r"!I{1,2}$", labels={2: "I", 3: "II"}))
    yield Entry(A, "murray.holiest-of-all", "The Holiest of All: An Exposition of the Epistle to the Hebrews", scanned("theholiestofall00murruoft", "murray-holiest", "first published 1894"))
    yield Entry(A, "murray.humility", "Humility: The Beauty of Holiness", gutenberg(57121, "Project Gutenberg"))
    yield Entry(A, "murray.have-mercy", "Have Mercy upon Me: The Prayer of the Penitent in the Fifty-First Psalm", scanned("havemercyuponmep00murr", "murray-have-mercy", "1896"))
    yield Entry(A, "murray.absolute-surrender", "Absolute Surrender", ccel_text("murray", "surrender", "CCEL"))
    yield Entry(A, "murray.waiting-on-god", "Waiting on God", ccel_text("murray", "waiting", "CCEL"))
    yield Entry(A, "murray.spiritual-life", "The Spiritual Life", scanned("spirituallife00murr", "murray-spiritual-life", "Chicago 1896"))
    yield Entry(A, "murray.money", "Money: Thoughts for God's Stewards", gutenberg(41994, "Project Gutenberg"))
    yield Entry(A, "murray.tafel", "De Tafel des Heeren",
                scanned("detafeldesheere00murrgoog", "murray-tafel", "Amsterdam and Cape Town 1904", language="nl"),
                ccel_text("murray", "lords_table", "The Lord's Table, 1897, CCEL", pick=(1, 32, *range(3, 11), *range(12, 24), *range(25, 31))))
    yield Entry(A, "murray.ministry-of-intercession", "The Ministry of Intercession", gutenberg(29296, "Project Gutenberg"))
    yield Entry(A, "murray.fruit-of-the-vine", "The Fruit of the Vine", scanned("fruitofvine00murr", "murray-fruit-of-the-vine", "1898"))
    yield Entry(A, "murray.true-vine", "The True Vine", ccel_text("murray", "true_vine", "CCEL"))
    yield Entry(A, "murray.two-covenants", "The Two Covenants and the Second Blessing", ccel_text("murray", "covenants", "CCEL", outer=1))
    yield Entry(A, "murray.school-of-obedience", "The School of Obedience", ccel_text("murray", "obedience", "CCEL"))
    yield Entry(A, "murray.deeper-christian-life", "The Deeper Christian Life", ccel_text("murray", "deeper", "CCEL"))
    yield Entry(A, "murray.masters-indwelling", "The Master's Indwelling", ccel_text("murray", "indwelling", "CCEL"))
    yield Entry(A, "murray.thy-will-be-done", "Thy Will Be Done", scanned("thywillbedoneble00murr", "murray-thy-will", "1900"))
    yield Entry(A, "murray.working-for-god", "Working for God", ccel_text("murray", "working", "CCEL"))
    yield Entry(A, "murray.key-to-missions", "The Key to the Missionary Problem", scanned("keymissionarypro00murruoft", "murray-key-to-missions", "1901"))
    yield Entry(A, "murray.inner-chamber", "The Inner Chamber and the Inner Life", scanned("innerchamberinne00murr", "murray-inner-chamber", "1905"))
    yield Entry(A, "murray.full-blessing", "The Full Blessing of Pentecost", scanned("fullblessingpent00murruoft", "murray-full-blessing", "1908"))
    yield Entry(A, "murray.state-of-the-church", "The State of the Church", scanned("thestateofthechu00murruoft", "murray-state-of-church", "1911"))


def guyon():
    A = "Madame Guyon"
    opuscules = dict(language="fr", reread=True)
    yield Entry(A, "guyon.moyen-court", "Moyen court et très-facile de faire oraison",
                scanned("lesopusculesspir01guyo", "guyon-moyen-court", "Les Opuscules spirituels, 1790", **opuscules),
                ccel_text("guyon", "prayer", "A Short and Easy Method of Prayer, CCEL", skip=r"Preface|Introduction|The Author"))
    yield Entry(A, "guyon.torrens", "Les Torrens spirituels",
                scanned("lesopusculesspir01guyo", "guyon-torrens", "Les Opuscules spirituels, 1790", **opuscules),
                ccel_text("guyon", "spiritual_torrents", "Spiritual Torrents, CCEL", pick=(0, *range(2, 18))))
    yield Entry(A, "guyon.apologie", "Courte apologie pour le Moyen court", scanned("lesopusculesspir01guyo", "guyon-apologie", "Les Opuscules spirituels, 1790", **opuscules))
    yield Entry(A, "guyon.opuscules-2", "Opuscules spirituels: Purification de l'âme, Réunion de l'âme à Dieu, Enfance de Jésus, Instruction chrétienne",
                scanned("lesopusculesspir02guyo", "guyon-opuscules-2", "Les Opuscules spirituels, 1790", **opuscules))
    yield Entry(A, "guyon.autobiography", "Autobiography", ccel_text("guyon", "auto", "CCEL"))
    yield Entry(A, "guyon.song", "The Song of Songs of Solomon, with Explanations and Reflections", ccel_text("guyon", "song", "tr. James W. Metcalf 1865, CCEL"))
    yield Entry(A, "guyon.letters", "Letters", gutenberg(30083, "tr. P. L. Upham 1858, Project Gutenberg", start=r"LETTERS OF MADAM GUYON\.$",
                                                        heads=r"!(?-i:[A-Z][A-Z’' ,.;-]{5,}$)"))
    yield Entry(A, "guyon.poems", "Poems", scanned("poemsmotte00guyo", "guyon-poems", "tr. William Cowper, 1887", verse=True, reread=True))


def penn_lewis():
    A = "Jessie Penn-Lewis"
    war = "war-on-the-saints-1925-fourth-edition"
    yield Entry(A, "penn-lewis.job", "The Story of Job", scanned("storyofjobglimps0000unse", "penn-lewis-job", "first published 1902"))
    yield Entry(A, "penn-lewis.conquest-of-canaan", "The Conquest of Canaan", Text("the-conquest-of-canaan", "the conquest of canaan_djvu.xml", edition="1911", chapters="penn-lewis-conquest-of-canaan"))
    yield Entry(A, "penn-lewis.war-on-the-saints", "War on the Saints",
                Text(war, "War On The Saints 1925 Fourth Edition_djvu.xml", edition="4th edition 1925, the full text", chapters="penn-lewis-war-on-the-saints"),
                info="Written with Evan Roberts.")
    yield Entry(A, "penn-lewis.soul-and-spirit", "Soul and Spirit", Text("SoulAndSpiritByJessiePenn-lewis", "SoulAndSpirit-JessiePenn-lewis.epub", edition="archive.org"))
    yield Entry(A, "penn-lewis.touchstone", "The Cross: The Touchstone of Faith", scanned("crosstouchstoneo00penn", "penn-lewis-touchstone", "archive.org"))
    yield Entry(A, "penn-lewis.dying-to-live", "Dying to Live", scanned("dyingtolive00penn", "penn-lewis-dying-to-live", "1930"))


def austin_sparks():
    A = "T. Austin-Sparks"
    for key, title, item, file, more in [
        ("school-of-christ", "The School of Christ", "TheSchoolOfChrist", "TheSchoolOfChrist",
         {"heads": SCHOOL, "labels": {1: "The Foundation of Spiritual Education", 2: "The Object of Our Schooling Is First Comprehensively Presented",
                                      5: "Learning Under the Anointing", 9: "The Governing Law of Divine Love"}}),
        ("centrality-and-universality-of-the-cross", "The Centrality and Universality of the Cross", "TheCentralityAndUniversalityOfTheCross", "TheCentralityAndUniversalityOfTheC", {}),
        ("centrality-and-supremacy", "The Centrality and Supremacy of the Lord Jesus Christ", "TheCentralityAndSupremacyOfTheLordJesusChrist", "TheCentralityAndSupremacyOfTheLord", {}),
        ("in-christ", "In Christ", "InChristByT.AustinSparks", "InChrist", {}),
        ("church-which-is-his-body", "The Church Which Is His Body", "TheChurchWhichIsHisBody", "TheChurchWhichIsHisBody", {}),
        ("spiritual-sight", "Spiritual Sight", "SpiritualSight", "SpiritualSight", {}),
        ("prophetic-ministry", "Prophetic Ministry", "PropheticMinistry", "PropheticMinistry", {}),
        ("leadership", "Leadership and Ministry", "LeadershipByT.AustinSparks", "Leadership", {}),
        ("power-with-god", "Power with God", "PowerWithGodByT.AustinSparks", "PowerWithGod", {}),
        ("divine-order", "Divine Order in Christ", "DivineOrderInChrist", "DivineOrderInChrist", {}),
        ("battle-for-life", "The Battle for Life", "TheBattleForLife", "TheBattleForLife", {}),
        ("cup-and-the-fire", "The Cup and the Fire", "TheCupAndTheFire", "TheCupAndTheFire", {}),
        ("faith-unto-enlargement", "Faith unto Enlargement through Adversity", "FaithUntoEnlargementThroughAdversity", "FaithUntoEnlargementThroughAdversity", {}),
        ("god-hath-spoken", "God Hath Spoken", "GodHathSpokenByT.AustinSparks", "GodHathSpoken", {}),
        ("great-transition", "The Great Transition from One Humanity to Another", "TheGreatTransition", "TheGreatTransition", {}),
        ("holy-spirits-biography", "The Holy Spirit's Biography of Christ", "TheHolySpiritsBiographyOfChrist", "TheHolySpiritsBiographyOfChrist", {}),
        ("israel-of-god", "The Israel of God", "TheIsraelOfGod", "TheIsraelOfGod", {}),
        ("men-whose-eyes", "Men Whose Eyes Have Seen the King", "MenWhoseEyesHaveSeenTheKing", "MenWhoseEyesHaveSeenTheKing", {}),
        ("nehemiah", "Nehemiah: A Living Message for God's People Today", "NehemiahByT.AustinSparks", "Nehemiah", {}),
        ("ruth", "Notes on the Book of Ruth", "NotesOnTheBookOfRuthByT.AustinSparks", "NotesOnTheBookOfRuth", {}),
    ]:
        yield Entry(A, f"austin-sparks.{key}", title, Text(item, f"{file}-T.AustinSparks.epub", edition="archive.org", **more), info=SHARE,
                    license="Shared freely, word for word, with the statement his publishers ask for", closing=SHARE)


SCHOOL = r"!(?-i:THE [A-Z' ]{8,}$|LEARNING UNDER THE ANOINTING$|A ZERO POINT$)"


def taylor():
    A = "Hudson Taylor"
    yield Entry(A, "taylor.retrospect", "A Retrospect", gutenberg(26744, "Project Gutenberg"))
    yield Entry(A, "taylor.union-and-communion", "Union and Communion", gutenberg(26172, "Project Gutenberg"))
    yield Entry(A, "taylor.ribband-of-blue", "A Ribband of Blue, and Other Bible Studies", gutenberg(23438, "Project Gutenberg", start=r"A Ribband Of Blue\.",
                heads=r"!(?:A Ribband of Blue|Blessed Prosperity|Blessed Adversity|Coming to the King|A Full Reward|Under the Shepherd’?'?s Care|Self-Denial versus Self-Assertion|All Sufficiency)"))
    yield Entry(A, "taylor.separation-and-service", "Separation and Service", gutenberg(26384, "Project Gutenberg", start=r"Numbers vi, vii\.$"))
    yield Entry(A, "taylor.unfailing-springs", "Unfailing Springs", gutenberg(57109, "Project Gutenberg"))


BARBER = [("verses", "Verses of a Pilgrim", "The Verses of a Pilgrim, 1930"), ("poems", "Other Poems", "poems printed 1897-1929"),
          ("letters", "Letters from China", "letters printed in magazines, 1896-1925")]


def barber():
    """data/barber.tsv: what the M. E. Barber Project (heritage.asweetsavor.org) collected, as far as it was printed by 1930."""
    rows = [r.split("\t") for r in (HERE / "data" / "barber.tsv").read_text("utf-8").splitlines()]
    for kind, title, edition in BARBER:
        books = []
        for i, (_, name, printed, text) in enumerate((r for r in rows if r[0] == kind), 1):
            stanzas = text.replace("\\n", "\n").split("\n\n")
            passages = [Passage(str(n), piece, (n,)) for n, s in enumerate(stanzas, 1) for piece in ([s] if kind != "letters" else split_long(s))]
            books.append(Book(str(i), f"{name} · {printed}" if printed else name, number_refs(passages), (i,)))
        yield Work(f"christian.barber.{kind}", "M. E. Barber", title, "en", f"English · {edition}", f"{edition}, collected by the M. E. Barber Project", "Public domain", books=books)


def entries():
    for each in (schaff, simpson, murray, guyon, penn_lewis, austin_sparks, taylor):
        yield from each()


def works(src):
    for e in entries():
        yield work(e, src)
    yield from barber()
