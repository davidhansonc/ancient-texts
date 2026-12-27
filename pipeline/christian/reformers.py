"""
The reformers: Martin Luther and John Calvin.
"""
from catalogue import Entry, Text, ccel_text, gutenberg, scanned, webpage

CALCOM = """Genesis 1-23|Genesis 24-50|Harmony of Exodus, Leviticus, Numbers and Deuteronomy 1|Harmony of the Law 2|Harmony of the Law 3|Harmony of the Law 4
Joshua|Psalms 1-35|Psalms 36-66|Psalms 67-92|Psalms 93-119|Psalms 119-150|Isaiah 1-16|Isaiah 17-32|Isaiah 33-48|Isaiah 49-66
Jeremiah 1-9|Jeremiah 10-19|Jeremiah 20-29|Jeremiah 30-47|Jeremiah 48-52 and Lamentations|Ezekiel 1-12|Ezekiel 13-20|Daniel 1-6|Daniel 7-12
Hosea|Joel, Amos and Obadiah|Jonah, Micah and Nahum|Habakkuk, Zephaniah and Haggai|Zechariah and Malachi
Harmony of Matthew, Mark and Luke 1|Harmony of Matthew, Mark and Luke 2|Harmony of Matthew, Mark and Luke 3|John 1-11|John 12-21|Acts 1-13|Acts 14-28
Romans|1 Corinthians 1-14|1 Corinthians 15-16 and 2 Corinthians|Galatians and Ephesians|Philippians, Colossians and Thessalonians
Timothy, Titus and Philemon|Hebrews|1 Peter, 1 John, James, 2 Peter and Jude""".replace("\n", "|").split("|")


# The books of the Bible as Luther names them, and as the file does.
BIBEL = """1. Mose=Genesis|2. Mose=Exodus|3. Mose=Leviticus|4. Mose=Numbers|5. Mose=Deuteronomy|Josua=Joshua|Richter=Judges|Ruth|1. Samuel=I Samuel|2. Samuel=II Samuel
1. Könige=I Kings|2. Könige=II Kings|1. Chronik=I Chronicles|2. Chronik=II Chronicles|Esra=Ezra|Nehemia=Nehemiah|Esther|Hiob=Job|Der Psalter=Psalms|Sprüche Salomos=Proverbs
Prediger Salomo=Ecclesiastes|Hohelied Salomos=Song of Solomon|Jesaja=Isaiah|Jeremia=Jeremiah|Klagelieder Jeremias=Lamentations|Hesekiel=Ezekiel|Daniel|Hosea|Joel|Amos
Obadja=Obadiah|Jona=Jonah|Micha=Micah|Nahum|Habakuk=Habakkuk|Zephanja=Zephaniah|Haggai|Sacharja=Zechariah|Maleachi=Malachi|Matthäus=Matthew|Markus=Mark|Lukas=Luke
Johannes=John|Apostelgeschichte=Acts|Römer=Romans|1. Korinther=I Corinthians|2. Korinther=II Corinthians|Galater=Galatians|Epheser=Ephesians|Philipper=Philippians
Kolosser=Colossians|1. Thessalonicher=I Thessalonians|2. Thessalonicher=II Thessalonians|1. Timotheus=I Timothy|2. Timotheus=II Timothy|Titus|Philemon|Hebräer=Hebrews
Jakobus=James|1. Petrus=I Peter|2. Petrus=II Peter|1. Johannes=I John|2. Johannes=II John|3. Johannes=III John|Judas=Jude
Offenbarung=Revelation of John""".replace("\n", "|").split("|")


SIDE, NOTE = r"(?i)scripture references", r"\[Sidenote:.*\]"


def erlangen(volume, chapters, year):
    return scanned(f"operalatinavari{volume:02d}schmgoog", chapters, f"{year}, in Opera latina varii argumenti, Frankfurt 1865-1873, archive.org",
                   language="lat", reread=True, foot="*", feet=r"(?i).{0,12}opp?\. V\. ?A\..*|.*(?:ad )?res,? hi\w*\..*|\W*\w{0,4}\W*(?: \w{1,2}\W*)*")


def luther():
    A = "Martin Luther"
    book = lambda name, edition="CCEL", **more: ccel_text("luther", name, edition, **more)
    web = lambda number, edition, **more: webpage(number, f"{edition}, Project Gutenberg {number}", **more)
    german = lambda item, chapters, edition, **more: scanned(item, chapters, edition, language="de", reread=True, foot="-", words="luther-words", **more)
    first = lambda part, **more: book("first_prin", "First Principles of the Reformation, London 1883, CCEL", part=part, **more)
    yield Entry(A, "luther.theses", "The Ninety-five Theses", first("First Principles", outer=1))
    yield Entry(A, "luther.theses-lat", "Disputatio pro declaratione virtutis indulgentiarum", gutenberg(274, "1517, Project Gutenberg 274", language="lat"),
                first("First Principles", outer=1, pick=(2,)), sections=True)
    yield Entry(A, "luther.primary-works", "The Three Primary Works: To the Christian Nobility, Concerning Christian Liberty, On the Babylonish Captivity of the Church", first("The Three Primary", outer=1))
    yield Entry(A, "luther.works-1", "Works of Martin Luther 1", web(31604, "Philadelphia 1915", start="Introduction", skip=SIDE, drop=NOTE))
    yield Entry(A, "luther.works-2", "Works of Martin Luther 2", web(34904, "Philadelphia 1916", start="Introduction", skip=SIDE, drop=NOTE))
    yield Entry(A, "luther.bondage-of-the-will", "The Bondage of the Will", book("bondage", "translated by Henry Cole, 1823, CCEL", skip="Preface by Henry Atherton"))
    yield Entry(A, "luther.de-servo-arbitrio", "De servo arbitrio", erlangen(5, "luther-de-servo-arbitrio", "1525"),
                book("bondage", "translated by Henry Cole, 1823, CCEL", skip="Preface by Henry Atherton", pick=range(2, 171)))
    primary = lambda *chapters: first("The Three Primary", pick=chapters)
    yield Entry(A, "luther.de-captivitate", "De captivitate Babylonica ecclesiae praeludium", erlangen(3, "luther-de-captivitate", "1520"), primary(*range(11, 19)))
    yield Entry(A, "luther.de-libertate", "Tractatus de libertate Christiana", erlangen(4, "luther-de-libertate", "1520"), primary(9, 10))
    yield Entry(A, "luther.freiheit", "Von der Freyheyt eyniß Christen menschen",
                scanned("sendbriefpapstle03luthuoft", "luther-freiheit", "Wittenberg 1520, in the reprint of J. K. F. Knaake, Halle 1879, archive.org", language="de", early=True, reread=True))
    yield Entry(A, "luther.good-works", "A Treatise on Good Works", book("good_works", "translated by A. T. W. Steinhaeuser, 1915, CCEL"))
    yield Entry(A, "luther.large-catechism", "The Large Catechism", book("largecatechism", "translated by F. Bente and W. H. T. Dau, 1921, CCEL", outer=1))
    yield Entry(A, "luther.smalcald-articles", "The Smalcald Articles", book("smalcald", "Concordia Triglotta, 1921, CCEL"))
    yield Entry(A, "luther.table-talk", "Table Talk", book("tabletalk", "translated by William Hazlitt, 1848, CCEL", unlabel="Luther’s Table-Talk · "))
    yield Entry(A, "luther.genesis", "Commentary on Genesis 1: The Creation", web(48193, "translated by John Nicholas Lenker, 1904", start="Chapter I"))
    yield Entry(A, "luther.genesis-2", "Commentary on Genesis 2: Sin and the Flood", web(27978, "translated by John Nicholas Lenker, 1910", start="Commentary", unlabel="Commentary on Genesis · "))
    yield Entry(A, "luther.psalms", "Commentary on the First Twenty-two Psalms", web(75892, "translated by Henry Cole, 1837", start=r"By Martin Luther · Martin Luther to", unlabel=r"By Martin Luther · |The Book of Psalms · "))
    yield Entry(A, "luther.peter-and-jude", "The Epistles of St. Peter and St. Jude", book("stpeter_stjude", "translated by John Nicholas Lenker, 1904, CCEL"))
    yield Entry(A, "luther.selected-sermons", "Selected Sermons", book("sermons", "translated by John Nicholas Lenker and others, 1904-1909, CCEL"))
    yield Entry(A, "luther.epistle-sermons-2", "Epistle Sermons 2: Epiphany, Easter and Pentecost", web(28464, "translated by John Nicholas Lenker, 1909", start="First Sunday"))
    yield Entry(A, "luther.epistle-sermons-3", "Epistle Sermons 3: Trinity Sunday to Advent", web(30619, "translated by John Nicholas Lenker, 1909", start="Trinity"))
    yield Entry(A, "luther.hymns-de", "Geistliche Lieder", web(47861, "herausgegeben von Conrad Höfer", language="de", start="Luther's Vorrede", verse=True))
    for n, names in enumerate(BIBEL, 1):
        name, _, english = names.partition("=")
        yield Entry(A, f"luther.bibel-{n:02d}", f"Die Bibel: {name}",
                    Text("https://raw.githubusercontent.com/scrollmapper/bible_databases/master/formats/json/GerBoLut.json", language="de", part=english or name,
                         edition="Luther's Bible of 1545, in modern spelling (M. Bolsinger)"))


def calvin():
    A = "John Calvin"
    beveridge = lambda *chapters: ccel_text("calvin", "institutes", "translated by Henry Beveridge, 1845, CCEL", skip=r"Introduction$|General Index", pick=chapters)
    yield Entry(A, "calvin.institutes", "Institutes of the Christian Religion", beveridge())
    for n, books, chapters in ((1, "I-III 10", (4, 7, *range(10, 28), *range(29, 46), *range(47, 57))), (2, "III 11-IV", (*range(57, 72), *range(73, 93)))):
        yield Entry(A, f"calvin.institutio-{n}", f"Institutio christianae religionis {n}: {books}",
                    scanned(f"joanniscalviniin{n:02d}calv", f"calvin-institutio-{n}", "Berlin 1874, archive.org", language="lat", body=r"1[.,] ", foot=True, feet=r"(?i)\W*(?:caput \w+|calvini institutio .*|\w{1,2})\W*(?: \w{1,2}\W*)*"),
                    beveridge(*chapters), sections=True)
    for n, books, chapters in ((1, "I-II", (7, 4, *range(10, 28), *range(29, 46))), (2, "III-IV", (*range(47, 72), *range(73, 93)))):
        yield Entry(A, f"calvin.institution-{n}", f"Institution de la religion chrestienne {n}: {books}",
                    scanned(f"institutiondelar{n:02d}calv", f"calvin-institution-{n}", "Calvin's own French, 1560, in the edition of Paris 1859, archive.org", language="fr", bands=True),
                    beveridge(*chapters), sections=True)
    yield Entry(A, "calvin.institutes-allen-1", "Institutes of the Christian Religion 1, Allen", webpage(45001, "translated by John Allen, Project Gutenberg 45001", start="The Translator"))
    yield Entry(A, "calvin.institutes-allen-2", "Institutes of the Christian Religion 2, Allen", webpage(64392, "translated by John Allen, Project Gutenberg 64392", start="Book III"))
    yield Entry(A, "calvin.relics", "A Treatise on Relics", webpage(32136, "translated by Count Valerian Krasinski, 1854, Project Gutenberg 32136", start="Preface", skip=r"List Of Works|Postscript"))
    for n, number in enumerate((45423, 45463), 1):
        yield Entry(A, f"calvin.letters-{n}", f"Letters of John Calvin {n}", webpage(number, f"compiled by Jules Bonnet, Project Gutenberg {number}", start=("Preface", r"Calvin.s Letters")[n - 1], unlabel=r"(?i)Calvin.s Letters\. "))
    sermons = lambda part: ccel_text("calvin", "sermons", "Calvini Opera 33-35, 1887, CCEL", language="fr", part=part)
    yield Entry(A, "calvin.sermons-job", "Sermons sur le livre de Job", sermons("job"))
    yield Entry(A, "calvin.sermons-ezechias", "Sermons sur le cantique du roi Ézéchias", sermons("ezechias"))
    yield Entry(A, "calvin.sermons-esaie", "Sermons de la prophétie de Christ, Ésaïe 53", sermons("esaie"))
    for n, name in enumerate(CALCOM, 1):
        yield Entry(A, f"calvin.commentary-{n:02d}", f"Commentary on {name}", ccel_text("calvin", f"calcom{n:02d}", "Calvin Translation Society, 1844-1856, CCEL"))


def entries():
    for each in (luther, calvin):
        yield from each()
