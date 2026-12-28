"""
Puritans and pietists: John Bunyan, Richard Baxter, Thomas Watson, Matthew Henry, John Owen, Johann Arndt, Blaise Pascal.
"""
import dataclasses

from catalogue import Entry, Text, ccel_text, scanned, webpage

LAST = r"^.* · \[?|^\[|\.?\]$|(?:Hackney.{,20}?(?=Geo)|Geo\w*\W+Offor\W+|John Bunyan\. |J\.B\. )+(?=.)"     # leaves the innermost heading of a label


def bunyan():
    A = "John Bunyan"
    yield Entry(A, "bunyan.pilgrims-progress", "The Pilgrim's Progress", ccel_text("bunyan", "pilgrim", "CCEL"))
    yield Entry(A, "bunyan.holy-war", "The Holy War", ccel_text("bunyan", "holy_war", "CCEL"))
    # The collected works, ed. George Offor, Glasgow 1854: (volume, first and last chapter, without the editor's own)
    numbers = {1: 6046, 2: 6047, 3: 6048}
    for key, title, volume, first, last in [
        ("grace-abounding", "Grace Abounding to the Chief of Sinners", 1, 8, 17),
        ("imprisonment", "A Relation of the Imprisonment of Mr. John Bunyan", 1, 18, 33),
        ("jerusalem-sinner-saved", "The Jerusalem Sinner Saved; or, Good News for the Vilest of Men", 1, 34, 40),
        ("greatness-of-the-soul", "The Greatness of the Soul, and Unspeakableness of the Loss Thereof", 1, 41, 50),
        ("advocate", "The Work of Jesus Christ as an Advocate", 1, 51, 70),
        ("complete-saviour", "Christ a Complete Saviour", 1, 71, 78),
        ("come-and-welcome", "Come and Welcome to Jesus Christ", 1, 79, 97),
        ("imputed-righteousness", "Justification by an Imputed Righteousness", 1, 98, 103),
        ("saved-by-grace", "Saved by Grace", 1, 104, 115),
        ("strait-gate", "The Strait Gate", 1, 116, 127),
        ("light-in-darkness", "Light for Them that Sit in Darkness", 1, 128, 159),
        ("fear-of-god", "A Treatise of the Fear of God", 1, 160, 168),
        ("law-and-grace", "The Doctrine of the Law and Grace Unfolded", 1, 169, 187),
        ("israels-hope", "Israel's Hope Encouraged", 1, 188, 192),
        ("praying-in-the-spirit", "A Discourse Touching Prayer", 1, 193, 200),
        ("saints-privilege", "The Saints' Privilege and Profit", 1, 201, 207),
        ("acceptable-sacrifice", "The Acceptable Sacrifice; or, the Excellency of a Broken Heart", 1, 208, 219),
        ("pauls-departure", "Paul's Departure and Crown", 1, 220, 225),
        ("desire-of-the-righteous", "The Desire of the Righteous Granted", 1, 226, 234),
        ("saints-knowledge", "The Saints' Knowledge of Christ's Love", 2, 3, 5),
        ("antichrist", "Of Antichrist, and His Ruin", 2, 7, 35),
        ("resurrection", "The Resurrection of the Dead, and Eternal Judgment", 2, 36, 46),
        ("gospel-truths", "Some Gospel Truths Opened, and Its Vindication", 2, 48, 50),
        ("pharisee-and-publican", "A Discourse upon the Pharisee and the Publican", 2, 52, 57),
        ("defence-of-justification", "A Defence of the Doctrine of Justification by Faith in Jesus Christ", 2, 58, 62),
        ("first-day-sabbath", "Questions about the Nature and Perpetuity of the Seventh-Day Sabbath", 2, 75, 79),
        ("trinity-and-law", "Of the Trinity and a Christian; Of the Law and a Christian", 2, 81, 84),
        ("scriptural-poems", "Scriptural Poems", 2, 88, 121),
        ("holy-life", "A Holy Life the Beauty of Christianity", 2, 123, 129),
        ("caution-against-sin", "A Caution to Stir Up to Watch against Sin", 2, 131, 131),
        ("confession-of-faith", "A Confession of My Faith, and a Reason of My Practice", 2, 132, 137),
        ("instruction-for-the-ignorant", "Instruction for the Ignorant", 2, 140, 141),
        ("advice-to-sufferers", "Seasonable Counsel; or, Advice to Sufferers", 2, 142, 147),
        ("heavenly-footman", "The Heavenly Footman", 3, 14, 23),
        ("holy-city", "The Holy City; or, the New Jerusalem", 3, 24, 28),
        ("solomons-temple", "Solomon's Temple Spiritualized, and The House of the Forest of Lebanon", 3, 29, 29),
        ("water-of-life", "The Water of Life", 3, 32, 38),
        ("barren-fig-tree", "The Barren Fig-Tree", 3, 39, 41),
        ("badman", "The Life and Death of Mr. Badman", 3, 43, 63),
        ("sighs-from-hell", "A Few Sighs from Hell", 3, 64, 69),
        ("ebal-and-gerizzim", "One Thing Is Needful, and Ebal and Gerizzim", 3, 70, 81),
        ("book-for-boys-and-girls", "A Book for Boys and Girls", 3, 82, 132),
    ]:
        yield Entry(A, f"bunyan.{key}", title, webpage(numbers[volume], f"Works {volume}, ed. G. Offor, Glasgow 1854, Project Gutenberg {numbers[volume]}",
                                                       pick=range(first, last + 1), unlabel=LAST, omit=r"(?:Editor's )?Advertisement|Prefatory Remarks|Postscript|Or, (?:Good News|a Plain|a Discourse of Jesus|the Excellency|Great)|And Unsp|Clearly Ex|Showing What|Wherein is Briefly|J\.B$",
                                                       labels={29: "Solomon's Temple Spiritualized"} if key == "solomons-temple" else {}))


def baxter():
    A = "Richard Baxter"
    yield Entry(A, "baxter.saints-rest", "The Saints' Everlasting Rest", ccel_text("baxter", "saints_rest", "abridged by B. Fawcett 1758, CCEL", skip="Prefatory", unlabel=r" · The Saints.*"))
    yield Entry(A, "baxter.reformed-pastor", "The Reformed Pastor", ccel_text("baxter", "pastor", "1656, abridged by W. Brown 1829, CCEL"))
    yield Entry(A, "baxter.call-to-the-unconverted", "A Call to the Unconverted", ccel_text("baxter", "unconverted", "1658, CCEL", skip="A Short Account", unlabel="Prefatory Material · "))
    yield Entry(A, "baxter.making-light-of-christ", "Making Light of Christ and Salvation", ccel_text("baxter", "causes", "CCEL", unlabel=" · The Causes.*"))
    for n, (key, title, number) in enumerate([("ethics", "Christian Ethics", 41633), ("economics", "Christian Economics", 43800),
                                              ("ecclesiastics", "Christian Ecclesiastics", 44655), ("politics", "Christian Politics", 43967)], 1):
        yield Entry(A, f"baxter.directory-{key}", f"A Christian Directory {n}: {title}", webpage(number, f"Practical Works, London 1846, Project Gutenberg {number}", pick=range(2, 89) if n == 1 else (),
                                                                                                        unlabel="The Practical Works of · (?:A Or, )?|Cases of Conscience, About.*? · ", omit="$|Part III?\\. Ch|Cases of Conscience, About Matters Ecclesiastical$"))


def watson():
    A = "Thomas Watson"
    for key, title, book, more in [
        ("body-of-divinity", "A Body of Divinity", "divinity", dict(skip="Brief Memoir")),
        ("ten-commandments", "The Ten Commandments", "commandments", dict(unlabel=r"^Introduction · | · \d\. .*")),
        ("lords-prayer", "The Lord's Prayer", "prayer", {}),
        ("beatitudes", "The Beatitudes", "beatitudes", {}),
        ("divine-cordial", "A Divine Cordial (All Things for Good)", "cordial", {}),
        ("contentment", "The Art of Divine Contentment", "contentment", dict(skip="Original Table|Forward")),
    ]:
        yield Entry(A, f"watson.{key}", title, ccel_text("watson", book, "CCEL", **more))


def henry():
    A = "Matthew Henry"
    volumes = [("Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"),
               ("Joshua", "Judges", "Ruth", "First Samuel", "Second Samuel", "First Kings", "Second Kings", "First Chronicles", "Second Chronicles", "Ezra", "Nehemiah", "Esther"),
               ("Job", "Psalms", "Proverbs", "Ecclesiastes", "Song of Solomon"),
               ("Isaiah", "Jeremiah", "Lamentations", "Ezekiel", "Daniel", "Hosea", "Joel", "Amos", "Obadiah", "Jonah", "Micah", "Nahum", "Habakkuk", "Zephaniah", "Haggai",
                "Zechariah", "Malachi"),
               ("Matthew", "Mark", "Luke", "John"),
               ("Acts", "Romans", "First Corinthians", "Second Corinthians", "Galatians", "Ephesians", "Philippians", "Colossians", "First Thessalonians", "Second Thessalonians",
                "First Timothy", "Second Timothy", "Titus", "Philemon", "Hebrews", "James", "First Peter", "Second Peter", "First John", "Second John", "Third John", "Jude",
                "Revelation")]
    n = 0
    for volume, books in enumerate(volumes, 1):
        for book in books:
            n += 1
            yield Entry(A, f"henry.commentary-{n:02d}", f"Commentary on the Whole Bible: {book}", ccel_text("henry", f"mhc{volume}", "1706-1721, CCEL", outer=1, part=f"{book}$"),
                        info="Romans to Revelation were written by other ministers after Henry's death in 1714, partly from his notes." if volume == 6 and book != "Acts" else "")
    yield Entry(A, "henry.concise-commentary", "Concise Commentary on the Bible", ccel_text("henry", "mhcc", "CCEL"))


def owen():
    A = "John Owen"
    # What opens the title that CCEL repeats after every chapter's own stands last, where it is not the title given here.
    for key, title, book, *repeated in [
        ("communion-with-god", "Of Communion with God the Father, Son, and Holy Ghost", "communion"),
        ("glory-of-christ", "Meditations and Discourses on the Glory of Christ", "glory"),
        ("mortification", "Of the Mortification of Sin in Believers", "mort"),
        ("temptation", "Of Temptation", "temptation"),
        ("indwelling-sin", "The Nature, Power, Deceit, and Prevalency of Indwelling Sin in Believers", "indwellingsin"),
        ("dominion-of-sin-and-grace", "A Treatise of the Dominion of Sin and Grace", "sin_grace"),
        ("spiritually-minded", "The Grace and Duty of Being Spiritually Minded", "spirituallyminded", "Φρόνημα"),
        ("psalm-130", "A Practical Exposition upon Psalm CXXX", "psalm130"),
        ("holy-spirit", "Pneumatologia: A Discourse Concerning the Holy Spirit", "pneum"),
        ("death-of-death", "The Death of Death in the Death of Christ", "deathofdeath"),
        ("divine-justice", "A Dissertation on Divine Justice", "justice"),
        ("justification", "The Doctrine of Justification by Faith", "just"),
        ("faith-of-gods-elect", "Gospel Grounds and Evidences of the Faith of God's Elect", "faith"),
        ("perseverance", "The Doctrine of the Saints' Perseverance Explained and Confirmed", "perseverance"),
        ("display-of-arminianism", "A Display of Arminianism", "display"),
        ("trinity", "A Brief Declaration and Vindication of the Doctrine of the Trinity", "trinity"),
        ("apostasy", "Nature and Causes of Apostasy from the Gospel", "apostasy"),
        ("two-catechisms", "Two Short Catechisms", "catechisms"),
        ("evangelical-love", "A Discourse Concerning Evangelical Love, Church Peace, and Unity", "churchlove"),
        ("evangelical-churches", "An Inquiry into the Original, Nature, Institution, Power, Order, and Communion of Evangelical Churches", "evangelicalchurches"),
        ("eshcol", "Eshcol: A Cluster of the Fruit of Canaan", "eshcol"),
        ("pastors-and-people", "The Duty of Pastors and People Distinguished", "pastorspeople"),
        ("schism", "Of Schism", "schism"),
        ("liturgies", "A Discourse Concerning Liturgies, and Their Imposition", "liturgies"),
        ("worship-of-god", "A Brief Instruction in the Worship of God", "worship"),
        ("truth-and-innocence", "Truth and Innocence Vindicated", "truthinnocence"),
        ("vindiciae-evangelicae", "Vindiciae Evangelicae: The Mystery of the Gospel Vindicated", "vindicevang"),
        ("annotations-of-grotius", "A Review of the Annotations of Hugo Grotius", "grotius"),
        ("sacramental-discourses", "Sacramental Discourses", "discourses"),
        ("cases-of-conscience", "Several Practical Cases of Conscience Resolved", "conscience"),
        ("sermons", "Sermons", "sermons", r"$^"),
    ]:
        yield Entry(A, f"owen.{key}", title, ccel_text("owen", book, "Works, ed. W. H. Goold 1850-1853, CCEL", skip=r"Prefatory note|Analysis|Original title|Imprimatur|Title$",
                                                       unlabel=rf"(?i) · (?:{repeated[0] if repeated else title[:9]}).*"))


GERMAN = dict(language="de", reread=True, foot="-", calm=True)


def pietists():
    A = "Philipp Jakob Spener"
    yield Entry(A, "spener.pia-desideria", "Pia desideria", scanned("bub_gb_p9crAAAAYAAJ", "spener-pia-desideria", "Frankfurt 1675, in the edition of Leipzig 1841, archive.org", **GERMAN))
    A = "August Hermann Francke"
    yield Entry(A, "francke.nicodemus", "Nicodemus: A Treatise against the Fear of Man", scanned("nicodemusortreat00fran", "francke-nicodemus", "London 1831, archive.org"))
    yield Entry(A, "francke.guide", "A Guide to the Reading and Study of the Holy Scriptures", scanned("guidetoreadingst01fran_0", "francke-guide", "translated by William Jaques, Philadelphia 1823, archive.org"))
    yield Entry(A, "francke.paedagogische-schriften", "Pädagogische Schriften", scanned("pdagogischesch00franuoft", "francke-paedagogisch", "Langensalza 1876, archive.org", aside=True, **GERMAN))
    A = "Gerhard Tersteegen"
    yield Entry(A, "tersteegen.weg-der-wahrheit", "Weg der Wahrheit", scanned("wegderwarheitdie00ters", "tersteegen-weg-der-wahrheit", "Harrisburg 1850, archive.org", **GERMAN | {"foot": ""}))
    yield Entry(A, "tersteegen.spiritual-crumbs", "Spiritual Crumbs from the Master's Table", scanned("spiritualcrumbs00tersgoog", "tersteegen-crumbs", "translated by Samuel Jackson, London 1837, archive.org"))


def arndt():
    # Chapter 58 of the second book, on the influence of the stars, is not in the English.
    yield Entry("Johann Arndt", "arndt.true-christianity", "True Christianity",
                scanned("11554513bsb", "arndt-christenthum", "Berlin 1888, archive.org", **GERMAN),
                webpage(34736, "translated by A. W. Boehm, revised by Charles F. Schaeffer, 1868, Project Gutenberg 34736", pick=[*range(3, 118), 0, *range(118, 191)]))


def pascal():
    A = "Blaise Pascal"
    yield Entry(A, "pascal.pensees", "Thoughts (Pensées)",
                Text("kept:pascal-french:pascal.pensees", edition="ed. Léon Brunschvicg, Paris 1904", language="fr"),
                ccel_text("pascal", "pensees", "translated by W. F. Trotter, CCEL"), sections="within",
                info="The fragments are numbered as in Brunschvicg's edition, in the French and in Trotter's translation. "
                     "Fragments 925 and after are Pascal's notes for the Provincial Letters, which Trotter left out.")
    english = webpage(73959, "translated by Thomas M'Crie, Project Gutenberg 73959", start="Letter I$")
    yield Entry(A, "pascal.provincial-letters", "The Provincial Letters",
                scanned("lesprovincialesod00mpasc", "pascal-provinciales", "Paris 1875", language="fr", reread=True, foot="small",
                        tops=r"^\W*\w{0,4}\W{0,3}LETTRES? PROVINC"),
                dataclasses.replace(english, pick=tuple(range(1, 20))))
    yield Entry(A, "pascal.provincial-letter-19", "Fragment of a Nineteenth Provincial Letter", dataclasses.replace(english, pick=(20,), until="THE END$"))


def entries():
    for each in (bunyan, baxter, watson, henry, owen, arndt, pietists, pascal):
        yield from each()
