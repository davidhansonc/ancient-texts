"""
The reformers: Martin Luther, John Calvin, Philip Melanchthon, Huldrych Zwingli, Heinrich Bullinger,
Jacobus Arminius, William Tyndale.
"""
from catalogue import Entry, Text, ccel_text, gutenberg, latin_library, scanned, webpage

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
    yield Entry(A, "luther.table-talk", "Table Talk", book("tabletalk", "translated by William Hazlitt, 1848, CCEL", unlabel="Luther’s Table-Talk · "))
    yield Entry(A, "luther.genesis", "Commentary on Genesis 1: The Creation", web(48193, "translated by John Nicholas Lenker, 1904", start="Chapter I"))
    yield Entry(A, "luther.genesis-2", "Commentary on Genesis 2: Sin and the Flood", web(27978, "translated by John Nicholas Lenker, 1910", start="Commentary", unlabel="Commentary on Genesis · "))
    yield Entry(A, "luther.psalms", "A Manual of the Book of Psalms", web(75892, "translated by Henry Cole, 1837", start=r"By Martin Luther · Martin Luther to", unlabel=r"By Martin Luther · |The Book of Psalms · "))
    yield Entry(A, "luther.peter-and-jude", "The Epistles of St. Peter and St. Jude", book("stpeter_stjude", "translated by John Nicholas Lenker, 1904, CCEL"))
    yield Entry(A, "luther.selected-sermons", "Selected Sermons", book("sermons", "translated by John Nicholas Lenker and others, 1904-1909, CCEL"))
    yield Entry(A, "luther.epistle-sermons-2", "Epistle Sermons 2: Epiphany, Easter and Pentecost", web(28464, "translated by John Nicholas Lenker, 1909", start="First Sunday"))
    yield Entry(A, "luther.epistle-sermons-3", "Epistle Sermons 3: Trinity Sunday to Advent", web(30619, "translated by John Nicholas Lenker, 1909", start="Trinity"))
    weimar = lambda item, chapters, edition, language="de", **more: scanned(item, chapters, f"{edition}, in the Weimar edition", language=language, **{"reread": True, "critical": True, **more})
    summer = "Luther's church postil in the last form he approved, edited by Caspar Cruciger. Sermons for which the edition refers to another volume are left out."
    yield Entry(A, "luther.fastenpostille", "Fastenpostille: Episteln und Evangelien von Epiphanias bis Palmsonntag", weimar("werkekritischege0017luth_e0l5", "luther-fastenpostille", "Wittenberg 1525"),
                web(28464, "translated by John Nicholas Lenker, 1909", start="First Sunday", whole=True, pick=[n for k in range(1, 15) for n in (k, 0)][:27]))
    yield Entry(A, "luther.epistel-ostern", "Kirchenpostille: Episteln von Ostern bis Pfingsten", weimar("werkekritischege21luthuoft", "luther-epistel-2", "Wittenberg 1544"),
                web(28464, "translated by John Nicholas Lenker, 1909", start="First Sunday", whole=True, pick=(*range(15, 22), *range(23, 28)), less={3: slice(5, None), 10: slice(3, 32)}), info=summer)
    yield Entry(A, "luther.epistel-trinitatis", "Kirchenpostille: Episteln von Trinitatis bis Advent", weimar("2werkekritischeg22luthuoft", "luther-epistel-3", "Wittenberg 1544"),
                web(30619, "translated by John Nicholas Lenker, 1909", start="Trinity", whole=True, pick=(2, 3, 4, *range(6, 28)), less={15: slice(25, None)}), info=summer)
    yield Entry(A, "luther.katechismus", "Deudsch Catechismus (Der große Katechismus)", weimar("dmartinlutherswe1301luth", "luther-katechismus", "Wittenberg 1529"),
                book("largecatechism", "translated by F. Bente and W. H. T. Dau, 1921, CCEL", outer=1, pick=(0, *range(1, 25), 0, 25, 26, 0)))
    concordia = lambda key: Text(f"kept:luther-konkordie:{key}", edition="in the Concordienbuch, St. Louis 1881, archive.org concordienbuchda00luthuoft", language="de")
    yield Entry(A, "luther.schmalkalden", "Die Schmalkaldischen Artikel", concordia("schmalkalden"), book("smalcald", "Concordia Triglotta, 1921, CCEL"),
                info="Of those who signed after Luther, the German gives the first six; the English has them all.")
    yield Entry(A, "luther.kleiner-katechismus", "Der kleine Katechismus", concordia("kleiner-katechismus"))
    peter = lambda *chapters: book("stpeter_stjude", "translated by E. H. Gillett, 1859, CCEL", pick=chapters)
    yield Entry(A, "luther.petrus-1", "Epistel S. Petri gepredigt und ausgelegt", weimar("dmartinlutherswe112luth", "luther-petrus-1", "Wittenberg 1523"), peter(*range(2, 8)))
    yield Entry(A, "luther.petrus-2", "Die ander Epistel S. Petri und eine S. Judas gepredigt und ausgelegt", weimar("dmartinlutherswe114luth", "luther-petrus-2", "Wittenberg 1524", critical="below"),
                peter(*range(8, 13)))
    works_1 = lambda *chapters: web(31604, "Philadelphia 1915", start="Introduction", skip=SIDE, drop=NOTE, pick=chapters)
    works_2 = lambda *chapters: web(34904, "Philadelphia 1916", start="Introduction", skip=SIDE, drop=NOTE, pick=chapters)
    yield Entry(A, "luther.taufe", "Ein Sermon von dem heiligen hochwürdigen Sakrament der Taufe", weimar("dmartinlutherswe12luth", "luther-taufe", "Wittenberg 1519"), works_1(12))
    yield Entry(A, "luther.leiden", "Ein Sermon von der Betrachtung des heiligen Leidens Christi", weimar("dmartinlutherswe12luth", "luther-leiden", "Wittenberg 1519"),
                book("sermons", "translated by John Nicholas Lenker, 1904-1909, CCEL", pick=(9, 10, 11)))
    yield Entry(A, "luther.sakrament", "Ein Sermon von dem hochwürdigen Sakrament des heiligen wahren Leichnams Christi und von den Bruderschaften",
                weimar("dmartinlutherswe12luth", "luther-sakrament", "Wittenberg 1519"), works_2(2, 3))
    yield Entry(A, "luther.kurze-form", "Eine kurze Form der zehn Gebote, des Glaubens und des Vaterunsers", weimar("dmartinlutherswe17luth", "luther-kurze-form", "Wittenberg 1520"), works_2(*range(25, 32)))
    yield Entry(A, "luther.invocavit", "Acht Sermone, gepredigt zu Wittenberg in der Fasten (Invocavitpredigten)", weimar("dmartinlutherswe1103luth", "luther-invocavit", "printed 1523", critical="above"),
                works_2(*range(34, 42)), info="The first page, with the opening sentences of the first sermon, is missing from the scan of the German.")
    six = lambda chapters, year="Wittenberg 1520", **more: weimar("werkekritischege06luthuoft", chapters, year, **more)
    yield Entry(A, "luther.gute-werke", "Von den guten Werken", six("luther-gute-werke"),
                book("good_works", "translated by A. T. W. Steinhaeuser, 1915, CCEL", pick=range(2, 11)))
    yield Entry(A, "luther.bann", "Ein Sermon von dem Bann", six("luther-bann"), works_2(5))
    yield Entry(A, "luther.neues-testament", "Ein Sermon von dem neuen Testament, das ist von der heiligen Messe", six("luther-neues-testament"), works_1(49))
    yield Entry(A, "luther.papsttum", "Von dem Papsttum zu Rom wider den hochberühmten Romanisten zu Leipzig", six("luther-papsttum"), works_1(51, 52))
    yield Entry(A, "luther.adel", "An den christlichen Adel deutscher Nation von des christlichen Standes Besserung", six("luther-adel"), works_2(7, 0, 8, 9, 10))
    yield Entry(A, "luther.tessaradecas", "Tessaradecas consolatoria pro laborantibus et oneratis", six("luther-tessaradecas", language="lat", calm=True),
                works_1(27, 28, *range(29, 45)))
    yield Entry(A, "luther.confitendi-ratio", "Confitendi ratio", six("luther-confitendi-ratio", language="lat", calm=True), works_1(0, 13, 14, 15, 0, *range(16, 25)))
    yield Entry(A, "luther.psalmen", "Summarien über die Psalmen und Ursachen des Dolmetschens", weimar("dmartinlutherswe138luth", "luther-psalmen", "Wittenberg 1531-1533"),
                web(75892, "translated by Henry Cole, 1837", start=r"By Martin Luther · Martin Luther to", unlabel=r"By Martin Luther · |The Book of Psalms · ",
                    pick=(0, *range(3, 34), (34, 35), *range(36, 154), (154, 155), 0)))
    genesis = lambda chapters: weimar("werkekritischege42luthuoft", chapters, "lectures of 1535-1538, Wittenberg 1544", language="lat", calm=True, clean=(r"^[\d.]{1,5}(?:-\d+)? ?(?=[A-ZÀ])",), witness=r"(?:.{0,6}\s)?Dr\] ?|s (?=habitatione|sed .ab ante)")
    yield Entry(A, "luther.genesis-lat-1", "In primum librum Mose enarrationes 1: Genesis 1-4", genesis("luther-genesis-1"),
                web(48193, "translated by John Nicholas Lenker, 1904", start="Chapter I", pick=range(1, 22)))
    yield Entry(A, "luther.genesis-lat-2", "In primum librum Mose enarrationes 2: Genesis 4-17", genesis("luther-genesis-2"),
                web(27978, "translated by John Nicholas Lenker, 1910", start="Commentary", unlabel="Commentary on Genesis · ",
                    pick=(*range(2, 8), 10, 11, 12, 13, 15, (16, 17), 18, 19, 20, 21, 22, 23, 24, 25, 27, 28, 30, 31, 32, 33, 34, 36, 37, 38, (39, 40), 41, 42, 43, 44, 45, *[0] * 8)))
    yield Entry(A, "luther.menschenlehre", "Von Menschenlehre zu meiden und Antwort auf Sprüche", weimar("dmartinlutherswe1102luth", "luther-menschenlehre", "Wittenberg 1522"), works_2(*range(43, 55)))
    sources = (r"\W{0,3}\(?(?:[AÀ4]|CA|AS?)[.,(]{0,2}\s?[\d°S][^()]{0,90}?\d[^()\s]{0,4}(?: ?V[ge]l[^()]{0,60})?\)+", r"(?<=[\w,.;:“]) ?[®©$#§Ü!?*°»«]{1,2}\)")       # where other editions have a piece: "(A. 371. — St. 379. — S. 347.)"
    for n, item in (1, "dmartinluthersti0102luth"), (2, "dmartinluthersti0304luth"):
        yield Entry(A, f"luther.tischreden-{n}", f"Tischreden oder Colloquia {n}",
                    german(item, f"luther-tischreden-{n}", "after Johannes Aurifaber 1566, edited by K. E. Förstemann, Leipzig 1844-1848", clean=sources),
                    info="The English Table Talk is a selection from this, about a third of it, and stands by itself.")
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
    yield from calvin_latin()
    for n, name in enumerate(CALCOM, 1):
        yield Entry(A, f"calvin.commentary-{n:02d}", f"Commentary on {name}", ccel_text("calvin", f"calcom{n:02d}", "Calvin Translation Society, 1844-1856, CCEL"))


THOLUCK = [                                          # the volume at archive.org, (the book in the list of chapters, its name, in English, CCEL's volumes, the pieces before its first chapter)
    ("ioanniscalviniin0003calv", "ioannes", [("Ioannes", "in Evangelium Ioannis", "John", (34, 35), (r"Calvin's Epistle", "Argument"))]),
    ("ioanniscalviniin0004calv", "acta", [("Acta", "in Acta Apostolorum", "Acts", (36, 37), ("Calvin's Dedication", "Argument"))]),
    ("ioanniscalviniin0005calv", "romanos", [("Romanos", "in Epistolam ad Romanos", "Romans", (38,), ("Dedication to Simon", "Argument")), ("1 Corinthios", "in Epistolam priorem ad Corinthios", "1 Corinthians", (39, 40), ("Second Epistle Ded", "Argument")),
                                         ("2 Corinthios", "in Epistolam alteram ad Corinthios", "2 Corinthians", (40,), ("Calvin's Dedicatory", "Argument"))]),
    ("ioanniscalviniin0006calv", "galatas", [("Galatas", "in Epistolam ad Galatas", "Galatians", (41,), ("Calvin's Dedication", "Argument.*Galat")), ("Ephesios", "in Epistolam ad Ephesios", "Ephesians", (41,), ("Argument.*Ephes",)),
                                         ("Philippenses", "in Epistolam ad Philippenses", "Philippians", (42,), ("Argument.*Philip",)), ("Colossenses", "in Epistolam ad Colossenses", "Colossians", (42,), ("Argument.*Colos",)),
                                         ("1 Thessalonicenses", "in Epistolam priorem ad Thessalonicenses", "1 Thessalonians", (42,), ("Dedicat.*(?:First|1).*Thess", "Argument.*(?:First|1).*Thess")), ("2 Thessalonicenses", "in Epistolam alteram ad Thessalonicenses", "2 Thessalonians", (42,), ("Dedicat.*(?:Second|2).*Thess", "Argument.*(?:Second|2).*Thess")),
                                         ("1 Timotheum", "in Epistolam priorem ad Timotheum", "1 Timothy", (43,), ("Dedicat.*(?:First|1).*Tim", "Argument.*(?:First|1).*Tim")), ("2 Timotheum", "in Epistolam alteram ad Timotheum", "2 Timothy", (43,), ("Argument.*(?:Second|2).*Tim",)),
                                         ("Titum", "in Epistolam ad Titum", "Titus", (43,), ("Titus.*Dedicat", "Titus.*Argument")), ("Philemonem", "in Epistolam ad Philemonem", "Philemon", (43,), ())]),
    ("ioanniscalviniin0007calv", "hebraeos", [("Hebraeos", "in Epistolam ad Hebraeos", "Hebrews", (44,), ("Calvin's (?:Epistle )?Dedic", "Argument")), ("1 Petri", "in Epistolam priorem Petri", "1 Peter", (45,), ("Calvin's Dedication", "Argument.*First Peter")),
                                          ("2 Petri", "in Epistolam alteram Petri", "2 Peter", (45,), ("Argument.*Second Peter",)), ("1 Ioannis", "in Epistolam Ioannis", "1 John", (45,), ("Argument.*John",)), ("Iacobi", "in Epistolam Iacobi", "James", (45,), ("James.*Argument",)), ("Iudae", "in Epistolam Iudae", "Jude", (45,), ("Jude.*Argument",))]),
]

COMMENTAIRES = [                                     # the key in data/calvin-commentaires, the title, in English, CCEL's volumes, the pieces before its first chapter
    ("jean", "sur l'Évangile selon sainct Jehan", "John", (34, 35), ()),
    ("actes", "sur les Actes des Apostres", "Acts", (36, 37), ("Calvin's Dedication", "Argument")),
    ("romains", "sur l'Épistre aux Romains", "Romans", (38,), ("Dedication to Simon", "Argument")),
    ("1-corinthiens", "sur la première Épistre aux Corinthiens", "1 Corinthians", (39, 40), ("Second Epistle Ded", "Argument")),
    ("2-corinthiens", "sur la seconde Épistre aux Corinthiens", "2 Corinthians", (40,), ("Calvin's Dedicatory", "Argument")),
    ("galatiens", "sur l'Épistre aux Galatiens", "Galatians", (41,), ("Calvin's Dedication", "Argument.*Galat")),
    ("ephesiens", "sur l'Épistre aux Éphésiens", "Ephesians", (41,), ("Argument.*Ephes",)),
    ("philippiens", "sur l'Épistre aux Philippiens", "Philippians", (42,), ("Argument.*Philip",)),
    ("colossiens", "sur l'Épistre aux Colossiens", "Colossians", (42,), ("Argument.*Colos",)),
    ("1-thessaloniciens", "sur la première Épistre aux Thessaloniciens", "1 Thessalonians", (42,), ("Argument.*(?:First|1).*Thess",)),
    ("2-thessaloniciens", "sur la seconde Épistre aux Thessaloniciens", "2 Thessalonians", (42,), ("Argument.*(?:Second|2).*Thess",)),
    ("1-timothee", "sur la première Épistre à Timothée", "1 Timothy", (43,), ("Dedicat.*(?:First|1).*Tim", "Argument.*(?:First|1).*Tim")),
    ("2-timothee", "sur la seconde Épistre à Timothée", "2 Timothy", (43,), ("Argument.*(?:Second|2).*Tim",)),
    ("tite", "sur l'Épistre à Tite", "Titus", (43,), ("Titus.*Dedicat", "Titus.*Argument")),
    ("philemon", "sur l'Épistre à Philémon", "Philemon", (43,), ("Philemon.*Argument",)),
    ("hebrieux", "sur l'Épistre aux Hébrieux", "Hebrews", (44,), ("Calvin's (?:Epistle )?Dedic", "Argument")),
    ("1-pierre", "sur la première Épistre de sainct Pierre", "1 Peter", (45,), ("Calvin's Dedication", "Argument.*First Peter",)),
    ("2-pierre", "sur la seconde Épistre de sainct Pierre", "2 Peter", (45,), ("Argument.*Second Peter",)),
    ("1-jehan", "sur la première Épistre de sainct Jehan", "1 John", (45,), ("Argument.*John",)),
    ("jaques", "sur l'Épistre de sainct Jaques", "James", (45,), ("James.*Argument",)),
    ("jude", "sur l'Épistre de sainct Jude", "Jude", (45,), ("Jude.*Argument",)),
]


# the English name, the key in calvini.py, the Latin title, the volumes of the Calvini opera, those of the English, what comes before the first chapter, whether lectures
OPERA = [
    ("Genesis", "genesis", "Genesin", 23, (1, 2), r"^The Argument", False),
    ("Joshua", "iosue", "librum Iosue", 25, (7,), r"^The Argument", False),
    ("Isaiah", "isaias", "Isaiam prophetam", "36-37", (13, 14, 15, 16), r"^Calvin's Preface", False),
    ("Jeremiah", "ieremias", "Ieremiam", "37-39", (17, 18, 19, 20, 21), r"Preface to Jeremiah", True),
    ("Lamentations", "lamentationes", "Lamentationes Ieremiae", 39, (21,), r"Preface.*Lament", True),
    ("Ezekiel", "ezechiel", "Ezechielis prophetae viginti capita priora", 40, (22, 23), r"^Chapter 1 · Lecture first$", True),
    ("Daniel", "daniel", "Danielem prophetam", "40-41", (24, 25), r"^Calvin's Preface", True),
    ("Hosea", "hosea", "Hoseam", 42, (26,), r"^The Argument", True),
    ("Joel", "ioel", "Ioelem", 42, (27,), r"Preface to Joel", True),
    ("Amos", "amos", "Amos", 43, (27,), r"Introduction to Amos", True),
    ("Obadiah", "abdias", "Abdiam", 43, (27,), r"^Introduction .*Obadiah", True),
    ("Jonah", "ionas", "Ionam", 43, (28,), r"Jonah · Introduction", True),
    ("Micah", "michaeas", "Michaeam", 43, (28,), r"Micah · Preface", True),
    ("Nahum", "nahum", "Nahum", 43, (28,), "", True),
    ("Habakkuk", "habacuc", "Habacuc", 43, (29,), r"Preface to Habakkuk", True),
    ("Zephaniah", "sophonias", "Sophoniam", 44, (29,), "", True),
    ("Haggai", "haggaeus", "Haggaeum", 44, (29,), r"Preface to Haggai", True),
    ("Zechariah", "zacharias", "Zachariam", 44, (30,), r"Preface to Zechariah", True),
    ("Malachi", "malachias", "Malachiam", 44, (30,), r"Preface .*Malachi", True),
]


def calvin_latin():
    """The commentaries in Calvin's Latin, with the English verse by verse beside them."""
    english = lambda volumes, **more: ccel_text("calvin", f"calcom{volumes[0]:02d}", "Calvin Translation Society, 1844-1856, CCEL", also=tuple(f"calcom{v:02d}" for v in volumes[1:]), **more)
    latin = lambda key, volumes, **more: Text(f"kept:calvini-opera:{key}", language="lat", edition=f"Calvini opera {volumes}, Brunswick 1882-1891, archive.org", **more)
    opera = "Calvin gave these as lectures, taken down by his hearers."
    for name, key, title, volumes, books, lead, lectures in OPERA:
        yield Entry("John Calvin", f"calvin.commentarius-{name.lower()}", f"{'Praelectiones' if lectures else 'Commentarius'} in {title} (Commentary on {name})", latin(key, volumes),
                    english(books, bible={"Genesis": "Gen", "Joshua": "Josh"}.get(name, name), lead=(lead,) if lead else ()), info=opera if lectures else "", sections=True)
    for n, psalms, ours, theirs in ((1, "1-72", range(1, 74), range(1, 74)), (2, "73-150", range(74, 152), range(74, 152))):
        yield Entry("John Calvin", f"calvin.commentarius-psalms-{n}", f"Commentarius in Librum Psalmorum {n}: Psalmi {psalms} (Commentary on the Psalms)", latin("psalmi", "31-32", pick=tuple(ours)),
                    english((8, 9, 10, 11, 12), bible="Psalm", lead=("Author.s Preface",), pick=tuple(theirs)), sections=True)
    yield Entry("John Calvin", "calvin.commentarius-law", "Commentarii in quatuor reliquos libros Mosis in formam harmoniae digesti (Harmony of the Law)", latin("lex", "24-25"),
                english((3, 4, 5, 6), skip=r"Translator|Harmony of"), info="Exodus to Deuteronomy, the laws in the order of the Ten Commandments.", sections="places")
    yield Entry("John Calvin", "calvin.commentarius-gospels", "Commentarius in Harmoniam Evangelicam (Harmony of Matthew, Mark and Luke)", latin("evangelia", "45"),
                english((31, 32, 33), skip=r"Translator|Paget|Harmony of|John Calvin's Epistle"), sections="places")
    for item, chapters, books in THOLUCK:
        for label, title, name, volumes, lead in books:
            beside = ccel_text("calvin", f"calcom{volumes[0]}", "Calvin Translation Society, 1844-1856, CCEL", also=tuple(f"calcom{v}" for v in volumes[1:]), bible=name.replace("Hebrews", "Heb"), lead=lead)
            yield Entry("John Calvin", f"calvin.commentarius-{name.lower().replace(' ', '-')}", f"Commentarius {title} (Commentary on {name})",
                        scanned(item, f"calvin-{chapters}", "ed. A. Tholuck, Berlin 1833-1834, archive.org", language="lat", reread=True, calm=True, part=label), beside, sections=True)
    french = lambda key: Text(f"kept:calvin-commentaires:{key}", edition="Commentaires de Jehan Calvin sur le Nouveau Testament, Paris 1854-1855, archive.org", language="fr")
    yield Entry("John Calvin", "calvin.commentaires-gospels", "Commentaires sur l'Harmonie évangélique (Harmony of Matthew, Mark and Luke)", french("harmonie"),
                english((31, 32, 33), skip=r"Translator|Paget|Harmony of|John Calvin's Epistle"), sections="places", info="Calvin's commentary in the French of his own day.")
    for key, title, name, volumes, lead in COMMENTAIRES:
        beside = ccel_text("calvin", f"calcom{volumes[0]}", "Calvin Translation Society, 1844-1856, CCEL", also=tuple(f"calcom{v}" for v in volumes[1:]), bible=name.replace("Hebrews", "Heb"), lead=lead)
        yield Entry("John Calvin", f"calvin.commentaires-{name.lower().replace(' ', '-')}", f"Commentaires {title} (Commentary on {name})", french(key), beside, sections=True, info="Calvin's commentary in the French of his own day.")


def melanchthon():
    A = "Philip Melanchthon"
    numbers = "I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI".split()
    abuses = ["XXII. De utraque specie", "XXIII. De coniugio sacerdotum", "XXIV. De missa", "XXV. De confessione", "XXVI. De discrimine ciborum", "XXVII. De votis monachorum", "XXVIII. De potestate ecclesiastica"]
    latin = ["De Deo", "De peccato originis", "De Filio Dei", "De iustificatione", "De ministerio ecclesiastico", "De nova obedientia", "De ecclesia", "Quid sit ecclesia", "De baptismo", "De coena Domini",
             "De confessione", "De poenitentia", "De usu sacramentorum", "De ordine ecclesiastico", "De ritibus ecclesiasticis", "De rebus civilibus", "De Christi reditu ad iudicium", "De libero arbitrio",
             "De causa peccati", "De bonis operibus", "De cultu sanctorum"]
    german = ["Von Gott", "Von der Erbsünde", "Von dem Sohne Gottes", "Von der Rechtfertigung", "Vom Predigtamt", "Vom neuen Gehorsam", "Von der Kirche", "Was die Kirche sei", "Von der Taufe",
              "Vom heiligen Abendmahl", "Von der Beichte", "Von der Buße", "Vom Gebrauch der Sakramente", "Vom Kirchenregiment", "Von Kirchenordnungen", "Von Polizei und weltlichem Regiment",
              "Von der Wiederkunft Christi zum Gericht", "Vom freien Willen", "Von der Ursache der Sünde", "Vom Glauben und guten Werken", "Vom Dienst der Heiligen", "Von beider Gestalt des Sakraments",
              "Vom Ehestand der Priester", "Von der Messe", "Von der Beichte", "Vom Unterschied der Speisen", "Von Klostergelübden", "Von der Bischöfe Gewalt"]
    augsburg = lambda language, *cuts, **more: webpage(607, "Concordia Triglotta, 1921, Project Gutenberg 607", language=language, cuts=cuts, **more)
    english = webpage(275, "translated by F. Bente and W. H. T. Dau, 1921, Project Gutenberg 275", pick=(2, *range(3, 23), (23, 24), *range(25, 33)))
    yield Entry(A, "melanchthon.confessio-augustana", "Confessio Augustana",
                augsburg("lat", ("Latin Text", "Praefatio"), *((rf"Art\.? {n}\. ", f"{n}. {name}") for n, name in zip(numbers, latin)),
                         *((rf"(?i)(?:[IV]+\. )?{name.split('. ')[1][:12]}.*\[Article", name) for name in abuses), ("Epilogus", "Epilogus"), ("German Text", None)),
                english, info="The confession presented to the emperor Charles V at Augsburg in 1530, written by Melanchthon.")
    yield Entry(A, "melanchthon.augsburger-konfession", "Die Augsburgische Konfession",
                augsburg("de", ("Vorrede", "Vorrede"), *((rf"Der {n}\. Artikel", f"{n}. {name}") for n, name in zip([*numbers, "XXII", "XXIII", "XXIV", "XXV", "XXVI", "XXVII", "XXVIII"], german)),
                         ("Schluss", "Schluß"), umlauts=True), english)
    yield Entry(A, "melanchthon.loci", "Loci communes rerum theologicarum (1521)",
                scanned("dielocicommunesi00mela", "melanchthon-loci", "ed. G. L. Plitt and Th. Kolde, Erlangen and Leipzig 1900, archive.org", language="lat", reread=True, foot="close", calm=True, tops=r"\W{0,3}(?:\d{2,3} )?(?:De|Loc|Vis|Quid|Epist|Leg)[\w ,.]{4,50}?\W{0,2}(?: \d{2,3})?\W?$|\W{0,3}\w[\w ]{5,40}\. \d{2,3}$", clean=(r"\s?[^\w\s,;.(]{0,2}(?<![\w.])\)(?=[\s,.;:?]|$)", r"(?<=[a-z])[*°?]{1,2}(?=\W)")))
    apology = lambda **more: ccel_text("melanchthon", "apology", "translated by F. Bente and W. H. T. Dau, 1921, CCEL", **more)
    yield Entry(A, "melanchthon.apologia", "Apologia Confessionis Augustanae",
                Text("kept:melanchthon-apologia:apologia", language="lat", edition="Concordia Triglotta, 1921, archive.org ConcordiaTriglotta_Latin"),
                apology(pick=(*range(1, 8), (8, 9, 10, 11), *range(12, 17), (17, 18), *range(19, 37), (37, 38))),
                info="Melanchthon's defence of the Augsburg Confession, in the text of 1531.")
    yield Entry(A, "melanchthon.apology", "Apology of the Augsburg Confession", apology())
    library = lambda name, heads, **more: latin_library(f"melanchthon/{name}", heads, **more)
    yield Entry(A, "melanchthon.vita-lutheri", "Historia de vita et actis Lutheri", library("hist", "HISTORIA DE VITA"))
    yield Entry(A, "melanchthon.laus-vitae-scholasticae", "De laude vitae scholasticae oratio", library("laude", "MELANCHTHON"))
    yield Entry(A, "melanchthon.obitus-lutheri", "De obitu Martini Lutheri", library("obitu", "MELANCHTHON"))


def arminius():
    A = "Jacobus Arminius"
    latin = lambda key: Text(f"kept:arminius-latin:{key}", edition="Opera theologica, Frankfurt 1631, archive.org", language="lat")

    def works(n, *pick):
        return ccel_text("arminius", f"works{n}", f"translated by {'W. R. Bagnall' if n == 3 else 'James Nichols'}, CCEL", pick=pick)

    span = lambda first, last: tuple(range(first, last + 1))
    yield Entry(A, "arminius.orationes", "Orations", latin("orationes"), works(1, 14, 1, (2, 3), span(4, 13), 15))
    yield Entry(A, "arminius.declaratio", "Declaration of Sentiments", latin("declaratio"), works(1, span(16, 42)))
    yield Entry(A, "arminius.apologia", "Apology against Thirty-one Defamatory Articles", latin("apologia"), works(1, 43, 44, (45, 46, 47), *span(48, 72), (73, 74)))
    yield Entry(A, "arminius.questions", "Nine Questions; Dedication of the Disputations", works(1, *span(75, 87)))
    yield Entry(A, "arminius.publicae", "Public Disputations", latin("publicae"), works(1, *span(88, 112)))
    yield Entry(A, "arminius.privatae", "Private Disputations", latin("privatae"), works(2, *span(1, 78), (79, 80)))
    yield Entry(A, "arminius.romanos-7", "Dissertation on the Seventh Chapter of Romans", latin("romanos-7"), works(2, (81, 82), span(83, 99), span(100, 104), (105, 106), 107, (108, 109), 110))
    yield Entry(A, "arminius.hippolytus", "Letter to Hippolytus a Collibus", latin("hippolytus"), works(2, span(111, 117)))
    yield Entry(A, "arminius.articuli", "Certain Articles to Be Diligently Examined and Weighed", latin("articuli"), works(2, span(118, 147)))
    yield Entry(A, "arminius.uytenbogard", "Letter to Uytenbogard on the Sin against the Holy Ghost", works(2, 148))
    yield Entry(A, "arminius.junius", "Friendly Conference with Francis Junius on Predestination", latin("junius"), works(3, (1, 2, 3), 4, *span(5, 30), span(31, 51)))
    yield Entry(A, "arminius.perkins", "Examination of Perkins on Predestination", latin("perkins"), works(3, (52, 53, 54), (55, 56), 57, (58, 59), 60, 61))
    yield Entry(A, "arminius.romanos-9", "Analysis of the Ninth Chapter of Romans", latin("romanos-9"))


TYNDALE = ("Gen=Genesis;Exod=Exodus;Lev=Leviticus;Num=Numbers;Deut=Deuteronomy;Jonah=Jonah;Matt=Matthew;Mark=Mark;Luke=Luke;John=John;Acts=Acts;Rom=Romans;1Cor=1 Corinthians;2Cor=2 Corinthians;Gal=Galatians;"
           "Eph=Ephesians;Phil=Philippians;Col=Colossians;1Thess=1 Thessalonians;2Thess=2 Thessalonians;1Tim=1 Timothy;2Tim=2 Timothy;Titus=Titus;Phlm=Philemon;Heb=Hebrews;Jas=James;1Pet=1 Peter;2Pet=2 Peter;"
           "1John=1 John;2John=2 John;3John=3 John;Jude=Jude;Rev=Revelation").split(";")


def tyndale():
    for n, names in enumerate(TYNDALE, 1):
        part, name = names.split("=")
        yield Entry("William Tyndale", f"tyndale.bible-{n:02d}", f"The Bible: {name}",
                    Text("https://raw.githubusercontent.com/gratis-bible/bible/master/en/tyndale.xml", part=part, edition="Tyndale's own spelling, 1525-1534 (github.com/gratis-bible/bible)"))
    yield Entry("William Tyndale", "tyndale.jonas", "The Prophete Jonas, with an Introduction", webpage(24890, "1531, Project Gutenberg 24890"))
    parker = lambda item, chapters, year, part: scanned(item, chapters, f"edited by Henry Walter for the Parker Society, Cambridge {year}, archive.org", aside=True, part=part)
    treatises = [("The Obedience of a Christian Man", "obedience"), ("The Parable of the Wicked Mammon", "mammon"), ("A Pathway into the Holy Scripture", "pathway"),
                 ("A Brief Declaration of the Sacraments", "sacraments"), ("Prologues and Addresses", "prologues")]
    for title, key in treatises:
        yield Entry("William Tyndale", f"tyndale.{key}", title, parker("doctrinaltreatis00tynduoft", "tyndale-treatises", 1848, title))
    for title, key in (("Exposition of Matthew V, VI, VII", "matthew"), ("Exposition of the First Epistle of St John", "john"), ("Notes on St Matthew's Gospel", "matthew-notes"), ("The Practice of Prelates", "prelates")):
        yield Entry("William Tyndale", f"tyndale.{key}", title, parker("expositionsnotes00tynduoft", "tyndale-expositions", 1849, title))
    for title, key in (("An Answer unto Sir Thomas More's Dialogue", "answer"), ("The Supper of the Lord", "supper"), ("The Testament of William Tracy Expounded", "tracy")):
        yield Entry("William Tyndale", f"tyndale.{key}", title, parker("ananswertosirtho00tynduoft", "tyndale-answer", 1850, title),
                    info="Printed without a name in 1533; the Parker Society's editor doubted that it is Tyndale's, and some give it to George Joye." if key == "supper" else "")


def zwingli():
    A = "Huldrych Zwingli"
    jackson = lambda n, **more: scanned(f"latinworkscorres0{n}zwin", f"zwingli-works-{n}", f"The Latin Works and the Correspondence of Huldreich Zwingli, edited by Samuel Macauley Jackson and others, {('New York 1912', 'Philadelphia 1922', 'Philadelphia 1929')[n - 1]}, archive.org", aside="*", **more)
    selected = lambda **more: scanned("selectedworksofh00zwin", "zwingli-selected", "Selected Works, edited by Samuel Macauley Jackson, Philadelphia 1901, archive.org", aside="*", **more)
    latin = lambda n, part, year: scanned(f"opera0{n}zwin", f"zwingli-latin-{n}", f"{year}, in Huldrici Zuinglii opera, ed. Schuler and Schulthess, Zürich 1832-1841, archive.org", language="lat", reread=True, foot="*", part=part)
    for n, key, title in [(1, "works-1", "Works 1: 1510-1522"), (2, "works-2", "Works 2: Original Sin, Providence, and the Christian Faith"), (3, "works-3", "Works 3: Commentary on True and False Religion")]:
        yield Entry(A, f"zwingli.{key}", title, jackson(n))
    yield Entry(A, "zwingli.selected", "The First Zurich Disputation and the Refutation of the Baptists", selected())
    german = lambda n, part, year: scanned(("huldreichzwingli00zwin", "opera02zwin")[n - 1], f"zwingli-deutsch-{n}", f"{year}, in Huldreich Zwinglis Werke, herausgegeben von Schuler und Schulthess, Zürich 1828-1832, archive.org",
                                           language="de", reread=True, foot="-", words="zwingli-words", part=part, calm=True, clean=(r"Zwing\w+ s[aäâ]m\w*\W{1,2}S\w+ \w{1,4}\W{1,3}Bd\W{0,3}\d{0,2}",))
    for n, key, title, year, english in [
        (1, "speisen", "Von Erkiesen und Freiheit der Speisen", "1522", jackson(1, pick=(8,))),
        (1, "freundliche-bitte", "Eine freundliche Bitte und Ermahnung an die Eidgenossen", "1522", jackson(1, pick=(12,))),
        (2, "schwyz", "Eine göttliche Vermahnung an die Eidgenossen zu Schwyz", "1522", jackson(1, pick=(10,))),
        (1, "klarheit", "Von Klarheit und Gewissheit des Wortes Gottes", "1522", None),
        (1, "maria", "Eine Predigt von der ewig reinen Magd Maria", "1522", None),
        (1, "erste-disputation", "Handlung der Versammlung zu Zürich", "1523", selected(pick=(1,))),
        (1, "schlussreden", "Auslegen und Gründe der Schlussreden", "1523", None),
        (1, "gerechtigkeit", "Von göttlicher und menschlicher Gerechtigkeit", "1523", None),
        (1, "zweite-disputation", "Akten der zweiten Disputation zu Zürich", "1523", None),
        (1, "einleitung", "Eine kurze christliche Einleitung", "1523", None),
        (1, "bilder", "Ratschlag von den Bildern und der Messe", "1524", None),
        (1, "antwort-hugo", "Christliche Antwort dem Bischof Hugo", "1524", None),
        (1, "hirt", "Der Hirt", "1524", None),
        (2, "aufruhr", "Welche Ursache gebe zu Aufruhr", "1524", None),
        (2, "compar", "Antwort an Valentin Compar", "1525", None),
        (2, "taufe", "Von der Taufe, von der Wiedertaufe und von der Kindertaufe", "1525", None),
        (2, "predigtamt", "Von dem Predigtamt", "1525", None),
        (2, "balthasar", "Antwort über Doktor Balthasars Taufbüchlein", "1525", None),
        (2, "ordnung", "Ordnung der Taufe und des Nachtmahls", "1525", None),
        (2, "nachtmahl", "Eine klare Unterrichtung vom Nachtmahl Christi", "1526", None),
        (2, "entschuldigung", "Entschuldigung etlicher Zwingli zugelegter Artikel", "1524", None),
        (2, "strauss", "Antwort über Doktor Strauss' Büchlein", "1527", None),
        (2, "verglimpfung", "Freundliche Verglimpfung und Ableinung über die Predigt Luthers", "1527", None),
        (2, "diese-worte", "Dass diese Worte: Das ist mein Leib, ewig den alten Sinn haben", "1527", None),
        (2, "luthers-bekenntnis", "Über Doktor Martin Luthers Buch, Bekenntnis genannt", "1528", None),
        (2, "bern", "Zwei Predigten zu Bern", "1528", None),
    ]:
        yield Entry(A, f"zwingli.{key}", title, german(n, title, year), english)
    for n, key, title, year, english in [
        (4, "fabula-bovis", "Bovis fabulosum centimetrum", "1510", jackson(1, pick=(2,))),
        (4, "gesta", "De gestis inter Gallos et Helvetios", "1512", jackson(1, pick=(3,))),
        (3, "consilium", "Consilium cuiusdam", "1520", jackson(1, pick=(6,))),
        (3, "legatio", "Epistola ad Erasmum Fabricium de actis legationis", "1522", jackson(1, pick=(9,))),
        (3, "supplicatio", "Supplicatio ad Hugonem episcopum Constantiensem", "1522", jackson(1, pick=(11,))),
        (3, "archeteles", "Apologeticus Archeteles", "1522", jackson(1, pick=(0, 0, 13))),
        (3, "suggestio", "Suggestio deliberandi super propositione Hadriani pontificis", "1522", None),
        (3, "canon-missae", "De canone missae", "1523", None),
        (3, "emser", "Adversus Hieronymum Emserum antibolon", "1524", jackson(3, pick=(32, 33, 34, 35, 37, 36))),
        (3, "alber", "Ad Matthaeum Alberum de coena dominica epistola", "1524", None),
        (3, "lambert", "Ad Franciscum Lambertum et fratres Argentorati", "1524", None),
        (3, "vera-religio", "De vera et falsa religione commentarius", "1525", jackson(3, pick=range(1, 32))),
        (3, "subsidium", "Subsidium sive coronis de eucharistia", "1525", None),
        (3, "bugenhagen", "Ad Ioannis Bugenhagii epistolam responsio", "1525", None),
        (3, "responsio-brevis", "Responsio brevis ad epistolam amici", "1526", None),
        (3, "billicanus", "Ad Theobaldi Billicani et Urbani Rhegii epistolas responsio", "1526", None),
        (3, "peccatum-originale", "De peccato originali declaratio", "1526", jackson(2, pick=(1,))),
        (3, "amica-exegesis", "Amica exegesis ad Martinum Lutherum", "1527", None),
        (3, "catabaptistae", "In catabaptistarum strophas elenchus", "1527", selected(pick=range(4, 10))),
        (4, "fidei-ratio", "Fidei ratio ad Carolum imperatorem", "1530", jackson(2, pick=(2,))),
        (4, "ad-principes", "Ad illustrissimos Germaniae principes epistola", "1530", jackson(2, pick=(4,))),
        (4, "providentia", "De providentia dei", "1530", jackson(2, pick=range(5, 14))),
        (3, "baptismus", "De sacramento baptismi quaestiones et responsio", "1530", None),
        (4, "expositio-fidei", "Christianae fidei expositio", "1531", jackson(2, pick=(14, *range(15, 26), 0))),
        (4, "adolescentes", "Quo pacto ingenui adolescentes formandi sint", "1523", None),
    ]:
        yield Entry(A, f"zwingli.{key}", title, latin(n, title, year), english)


def bullinger():
    A = "Heinrich Bullinger"
    E = "Sermonum decades quinque, Zurich 1567, archive.org bim_early-english-books-1641-1700_sermonum-decades-quinque_1567"
    for n, title, item in [(1, "Decades 1 and 2", "decadesofbulling01bulluoft"), (3, "Decade 3", "decadesofhenrybu02bulluoft"),
                           (4, "Decade 4", "decadesofhenrybu04bulluoft"), (5, "Decade 5", "decadesofbulling05bulluoft")]:
        yield Entry(A, f"bullinger.decades-{n}", f"The Decades: Fifty Sermons: {title}", Text(f"kept:bullinger-latin:decas-{n}", edition=E, language="lat"),
                    scanned(item, f"bullinger-decades-{n}", "translated by H. I., 1577; edited by Thomas Harding for the Parker Society, Cambridge 1849-1852, archive.org", aside=True, **({"pick": (11, *range(1, 11))} if n == 5 else {})))


def menno():
    A = "Menno Simons"
    for key, title in [("conversion", "Conversion, and Renunciation of the Church of Rome"), ("foundation", "A Foundation and Plain Instruction of the Saving Doctrine of Christ"), ("faith", "The True Christian Faith"),
                       ("new-birth", "A Fundamental Doctrine from the Word of the Lord, of the New Birth"), ("cross", "The Cross of Christ"), ("psalm-25", "A Pleasing Meditation on the Twenty-Fifth Psalm"),
                       ("resurrection", "The Spiritual Resurrection"), ("excommunication", "Explanation of the True Apostolic Separation or Excommunication"), ("children", "The Education of Children"), ("letters", "Letters"),
                       ("faber", "Reply to Gellius Faber"), ("supplication", "A Very Humble Supplication of the Poor, Despised Christians"), ("complaint", "A Brief Complaint or Apology of the Despised Christians"),
                       ("excommunication-2", "A Treatise on Excommunication"), ("lasco", "Confession and Demonstration of the Incarnation, to John A'Lasco"), ("triune", "A Confession of the Triune God"), ("baptism", "Explanation of Christian Baptism"),
                       ("reason", "The Reason Why Menno Simon Does Not Cease Teaching and Writing"), ("confession", "Confession of the Poor and Distressed Christians"), ("questions", "Questions and Answers on Church Discipline"),
                       ("sylis", "Thorough Answer to Zylis and Lemmekes"), ("defense", "A Humble and Christian Defense"), ("incarnation", "Brief and Clear Confession of the Incarnation"), ("micron", "Reply to Martin Micron"),
                       ("micron-epistle", "A Very Sincere Epistle to Martin Micron"), ("leyden", "Testimony Against John van Leyden"), ("admonition", "A Kind Admonition or Instruction")]:
        yield Entry(A, f"menno.{key}", title, Text(f"kept:menno:{key}", edition="The Complete Works of Menno Simon, translated from the Dutch, Elkhart 1871, archive.org completeworksofm00menn"))


def entries():
    for each in (luther, calvin, melanchthon, zwingli, bullinger, arminius, menno, tyndale):
        yield from each()
