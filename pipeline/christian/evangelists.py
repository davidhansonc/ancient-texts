"""
Preachers and thinkers of the 1800s: J. C. Ryle, Alexander Maclaren, Charles G. Finney, D. L. Moody, R. A. Torrey, E. M. Bounds, Søren Kierkegaard,
Abraham Kuyper.
"""
import dataclasses

from catalogue import Entry, Text, ccel_text, scanned, webpage


MONTHS = {"January": 31, "February": 28, "March": 31, "April": 30, "May": 31, "June": 30, "July": 31, "August": 31, "September": 30, "October": 31, "November": 30, "December": 31}
DAYS = tuple((rf"{month[:2]}\w+ {day}(?:st|nd|rd|th|d)\.?$", f"{month} {day}") for month, days in MONTHS.items() for day in range(1, days + 1))


def web(number, edition="", **more):
    return webpage(number, f"{edition}, Project Gutenberg {number}".strip(", "), **more)


def ryle():
    A = "J. C. Ryle"
    yield Entry(A, "ryle.holiness", "Holiness: Its Nature, Hindrances, Difficulties, and Roots", ccel_text("ryle", "holiness", "CCEL", outer=1))
    yield Entry(A, "ryle.practical-religion", "Practical Religion", web(38162, "1878", start="Preface", unlabel="Practical Religion (?=I )"))
    yield Entry(A, "ryle.matthew", "Expository Thoughts on the Gospels: Matthew", ccel_text("ryle", "matthew", "first published 1856, CCEL", outer=1, drop=r"m?matt[\d-]+"))
    yield Entry(A, "ryle.upper-room", "The Upper Room", ccel_text("ryle", "upper_room", "1888, CCEL"))
    yield Entry(A, "ryle.the-cross", "The Cross: A Tract for the Times", web(62001, start="The Cross", end="Tracts and Other"))
    yield Entry(A, "ryle.whitefield", "A Sketch of the Life and Labors of George Whitefield", web(34727, start="George"))


def maclaren():
    A = "Alexander Maclaren"
    for key, title, number, more in [
        ("genesis-numbers", "Genesis, Exodus, Leviticus and Numbers", 7069, dict(start="Abram and the Life", labels={1: "The Vision of Creation"})),
        ("deuteronomy-samuel", "Deuteronomy, Joshua, Judges, Ruth, I Samuel to II Kings 7", 8068, dict(start="The Lesson of Memory")),
        ("kings-ecclesiastes", "II Kings 8 to Ecclesiastes", 7883, dict(start="The Second Book of Kings · ")),
        ("psalms", "Psalms", 7925, dict(start="Blessedness and")),
        ("isaiah-jeremiah", "Isaiah and Jeremiah", 8069, dict(start="The Great Suit")),
        ("ezekiel-matthew-8", "Ezekiel, Daniel, the Minor Prophets, and Matthew 1-8", 15836, dict(start=r".* · ")),
        ("matthew-9", "Matthew 9-28", 7351, dict(start="Christ's Enc")),
        ("mark", "Mark", 8071, dict(start="What 'The", unlabel="What 'The Gospel' is · ")),
        ("luke", "Luke", 8200, dict(start="Elijah")),
        ("john-1", "John 1-14", 8070, {}),
        ("john-15", "John 15-21", 8381, dict(start="The True Vine", unlabel="'The Lord Thee Keeps' · ")),
        ("acts", "Acts", 8397, dict(start="The Asc")),
        ("romans-corinthians", "Romans, I Corinthians, II Corinthians 1-5", 13601, {}),
        ("corinthians-timothy", "II Corinthians 7-13, Galatians, Philippians, Colossians, Thessalonians and I Timothy", 21190, dict(unlabel=r"II\. Corinthians ")),
        ("ephesians-peter-john", "Ephesians, Peter and John", 24674, dict(start="Saints")),
    ]:
        yield Entry(A, f"maclaren.{key}", f"Expositions of Holy Scripture: {title}", web(number, "1904-1910", **more))
    for n, number, psalms, end in ((1, 42445, "1-38", ".*Beatitudes|.*Works by|The Gospel of St|The Music|Colossians"), (2, 42488, "39-89", None), (3, 44027, "90-150", None)):
        yield Entry(A, f"maclaren.expositor-psalms-{n}", f"The Psalms {n}: Psalms {psalms}", web(number, "The Expositor's Bible, 1893-1894", start=r"Psalm I$|Psalm XXXIX|Book IV", end=end, unlabel=r"Book IV\. Psalms \S+ · |(?<=Psalm XLI)\. Book.*"))
    yield Entry(A, "maclaren.expositor-colossians", "The Epistles of St. Paul to the Colossians and Philemon", web(37345, "The Expositor's Bible, 1887", start=r"I\. The", end=r".*Expositor.s Bible", labels={27 + n: f"The Epistle to Philemon. {r}" for n, r in enumerate(("I", "II", "III", "IV", "V", "VI"))}))
    yield Entry(A, "maclaren.life-of-david", "The Life of David as Reflected in His Psalms", web(21872, "1880", start="I.—Intro", end="Works by"))


def finney():
    A = "Charles G. Finney"
    yield Entry(A, "finney.revivals", "Lectures on Revivals of Religion", ccel_text("finney", "revivals", "first published 1835, CCEL", outer=1))
    yield Entry(A, "finney.professing-christians", "Lectures to Professing Christians", ccel_text("finney", "toprofessingchristians", "first published 1837, CCEL", outer=1, skip="Publisher"))
    yield Entry(A, "finney.systematic-theology", "Lectures on Systematic Theology", ccel_text("finney", "theology", "London 1851, CCEL", outer=1))
    yield Entry(A, "finney.gospel-themes", "Sermons on Gospel Themes", ccel_text("finney", "sermons", "1876, CCEL", skip="Sermons on Gospel"))
    yield Entry(A, "finney.power-from-on-high", "Power from on High", ccel_text("finney", "power", "CCEL"))


def moody():
    A = "D. L. Moody"
    yield Entry(A, "moody.way-to-god", "The Way to God and How to Find It", web(30449, "1884", start="Chapter I"))
    yield Entry(A, "moody.secret-power", "Secret Power, or the Secret of Success in Christian Life and Work", web(33341, "1881", until="WORKS BY", start="Preface"))
    yield Entry(A, "moody.overcoming-life", "The Overcoming Life, and Other Sermons", web(33015, "1896", until="THE RED LIB", start="Part I"))
    yield Entry(A, "moody.sovereign-grace", "Sovereign Grace: Its Source, Its Nature and Its Effects", web(30657, "1891", start="The Fountain of Grace"))
    yield Entry(A, "moody.prevailing-prayer", "Prevailing Prayer: What Hinders It?", web(61883, "1884", until="NOTICE.—All former", start="Prefatory"))
    yield Entry(A, "moody.to-the-work", "To the Work! To the Work! Exhortations to Christians", web(33014, "1884", start="Chapter I"))
    yield Entry(A, "moody.sowing-and-reaping", "Sowing and Reaping", web(30768, "1896", start="Sowing"))
    yield Entry(A, "moody.weighed-and-wanting", "Weighed and Wanting: Addresses on the Ten Commandments", web(33340, "1898", until="WORKS BY G", start="The Ten"))
    yield Entry(A, "moody.wondrous-love", "Wondrous Love, and Other Gospel Addresses", web(33520, "1876", start="Christ"))
    yield Entry(A, "moody.blessed-hope", "That Gospel Sermon on the Blessed Hope", web(27316, "1877", end="Book & Tract"))
    yield Entry(A, "moody.men-of-the-bible", "Men of the Bible", web(30740, "1898", start="Abraham"))
    yield Entry(A, "moody.bible-characters", "Bible Characters", web(54736, "1888", start=".*Described in His", end=".*as Depicted", unlabel="Bible Characters Described.*? · "))
    yield Entry(A, "moody.bible-study", "Pleasure and Profit in Bible Study", web(36655, "1895", start="Preface"))
    yield Entry(A, "moody.anecdotes", "Moody's Anecdotes and Illustrations", ccel_text("moody", "anecdotes", "Chicago 1877, CCEL", skip="Copyright|Publication|Revised"))
    yield Entry(A, "moody.stories", "Moody's Stories: A Second Volume of Anecdotes, Incidents, and Illustrations", web(33024, "1899", end="Topical Index", unlabel=r"INCIDENTS.*Stories\W* · "))
    yield Entry(A, "moody.quiet-hour", "Thoughts for the Quiet Hour", web(37292, "1900", cuts=DAYS), info="Chosen by Moody from many authors, for every day of the year.")


def torrey():
    A = "R. A. Torrey"
    yield Entry(A, "torrey.how-to-pray", "How to Pray", ccel_text("torrey", "pray", "1900, CCEL", outer=1))
    yield Entry(A, "torrey.revival-addresses", "Revival Addresses", ccel_text("torrey", "revival", "1903, CCEL", outer=1, skip="Note|Content|Colophon"))
    yield Entry(A, "torrey.holy-spirit", "The Person and Work of the Holy Spirit", ccel_text("torrey", "work_holy_spirit", "1910, CCEL"))
    yield Entry(A, "torrey.how-to-bring-men", "How to Bring Men to Christ", web(51931, "1893", until=r"Rev\. Frederick B", start="Preface"))
    yield Entry(A, "torrey.how-to-succeed", "How to Succeed in the Christian Life", web(55743, "1906", start="Introduction", end="Book cat"))
    yield Entry(A, "torrey.fundamental-doctrines", "The Fundamental Doctrines of the Christian Faith", web(52648, "1918", start="Preface"))
    yield Entry(A, "torrey.topical-textbook", "The New Topical Textbook", ccel_text("torrey", "ttt", "1897, CCEL", outer=1))


def bounds():
    A = "E. M. Bounds"
    yield Entry(A, "bounds.power-through-prayer", "Power Through Prayer", web(65115, drop=r"\{\d+\}", start="Forewords"), info="First published as Preacher and Prayer, 1907.")
    yield Entry(A, "bounds.purpose-in-prayer", "Purpose in Prayer", web(66112, "1920", start="Introduction"))
    yield Entry(A, "bounds.praying-men", "Prayer and Praying Men", web(70657, "1921", start="Introduction"))
    yield Entry(A, "bounds.reality-of-prayer", "The Reality of Prayer", web(73032, "1924", until="Printed in the United", start="Foreword"))
    yield Entry(A, "bounds.essentials-of-prayer", "The Essentials of Prayer", web(73271, "1925", start="The Essentials of Prayer · Foreword", unlabel="The Essentials of Prayer · "))
    yield Entry(A, "bounds.necessity-of-prayer", "The Necessity of Prayer", ccel_text("bounds", "necessity", "1929, CCEL"))
    yield Entry(A, "bounds.weapon-of-prayer", "The Weapon of Prayer", ccel_text("bounds", "weapon", "1931, CCEL"))


def kierkegaard():
    A = "Søren Kierkegaard"
    hollander = lambda first, last, **more: web(60333, "translated by L. M. Hollander, 1923", pick=range(first, last + 1), unlabel=r"^.*HOLLANDER · ", **more)
    danish = lambda key, volume: Text(f"kept:kierkegaard-danish:kierkegaard.{key}", edition=f"Samlede Værker {volume}, 2nd ed., Copenhagen 1920-1931", language="da")
    english = lambda *pick: web(60333, "translated by L. M. Hollander, 1923", pick=pick, unlabel=r"^.*HOLLANDER · ")
    yield Entry(A, "kierkegaard.diapsalmata", "Diapsalmata", hollander(3, 3), info="A selection from Either/Or, 1843; the Danish has all of them.")
    yield Entry(A, "kierkegaard.diapsalmata-danish", "Diapsalmata, complete", danish("diapsalmata", 1), info="From Either/Or (Enten — Eller), 1843.")
    yield Entry(A, "kierkegaard.banquet", "The Banquet (In Vino Veritas)", danish("in-vino-veritas", 6), english(0, *range(4, 10)), info="From Stages on Life's Way (Stadier paa Livets Vei), 1845.")
    yield Entry(A, "kierkegaard.fear-and-trembling", "Fear and Trembling", danish("frygt-og-baeven", 3), english(0, *range(11, 18), 0, 0, 0, 0),
                info="Frygt og Bæven, 1843. The English has the first half, the Preliminary Expectoration shortened.")
    yield Entry(A, "kierkegaard.preparation", "Practice in Christianity (Preparation for a Christian Life)", danish("indovelse", 12), english(0, 0, *range(19, 35), *[0] * 13),
                info="Indøvelse i Christendom, 1850. The English has the first of the three parts.")
    yield Entry(A, "kierkegaard.present-moment", "The Moment (The Present Moment)", danish("oieblikket", 14),
                english(35, 0, 0, 0, 0, 0, 0, 0, 36, 0, 0, 37, 0, 0, 0, 0, 0, 0, 0, 0, (38, 39, 40), 0, 0, 0, 0, 0, 0, 0, 0, 0, 41, 0, 0, 0, 42, 0, 0, 0, 0, 0, 43, 0, 0, 0, 0, 0, 0, 44, 45, 0, 0, 0, 0, 0, 46, 0, 0, 0, 0, 0, 0, 47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), info="Øieblikket, 1855, the ten numbers. The English has eleven of the pieces.")


def kuyper():
    A = "Abraham Kuyper"
    english = ccel_text("kuyper", "holy_spirit", "translated by Henri De Vries, 1900, CCEL", skip="Explanatory notes|Introductory Note")
    for n, item, title, chapters in ((1, "00", "The Work for the Church as a Whole", range(3, 42)), (2, "02", "The Work for the Individual", range(42, 83)),
                                     (3, "03", "The Work for the Individual, Continued", range(83, 126))):
        yield Entry(A, f"kuyper.holy-spirit-{n}", f"The Work of the Holy Spirit {n}: {title}",
                    scanned(f"hetwerkvandenhei{item}kuyp", f"kuyper-geest-{n}", f"Het werk van den Heiligen Geest {n}, Amsterdam 1888-1889", language="nl", reread=True, foot=True),
                    dataclasses.replace(english, pick=tuple(chapters)))
    yield Entry(A, "kuyper.calvinism", "Calvinism: Six Stone Lectures",
                scanned("hetcalvinismezes00kuyp", "kuyper-calvinisme", "Het Calvinisme, Amsterdam 1899, archive.org hetcalvinismezes00kuyp", language="nl", reread=True, foot=True),
                scanned("calvinismsixst00kuyp", "kuyper-calvinism", "Stone Lectures at Princeton, 1898, archive.org calvinismsixst00kuyp"))
    for n, title, item in ((1, "Het geschiedkundig gedeelte", "degemeenegratie01kuyp"), (2, "Het leerstellig gedeelte", "degemeenegra02kuyp"), (3, "Het practisch gedeelte", "degemeenegratie03kuyp")):
        yield Entry(A, f"kuyper.gemeene-gratie-{n}", f"De gemeene gratie {n}: {title}",
                    scanned(item, f"kuyper-gratie-{n}", f"De gemeene gratie {n}, archive.org {item}", language="nl", reread=True, foot=True, exact=True,
                            clean=(r"\s[_—|.,:;-]*(?:_|——|\.\.\.\.|…)[^A-Za-z]*(?:\S{1,4}[^A-Za-z]*){0,3}$", r"\s[^\w\s]*(?:_|——)[\W_\d]*(?=\s)")))
    theirs = scanned("encyclopediaofsa00unknuoft", "kuyper-encyclopedia", "Encyclopedia of Sacred Theology: Its Principles, translated by J. Hendrik de Vries, New York 1898, archive.org encyclopediaofsa00unknuoft", foot=True)
    for n, title, part in ((1, "Inleidend deel", (0, *range(1, 36))), (2, "Algemeen deel", range(36, 107)), (3, "Bijzonder deel", None)):
        yield Entry(A, f"kuyper.encyclopaedie-{n}", f"Encyclopaedie der heilige Godgeleerdheid {n}: {title}",
                    scanned(f"encyclopaedieder0{n}kuyp", f"kuyper-encyclopaedie-{n}", f"Amsterdam 1894, archive.org encyclopaedieder0{n}kuyp", language="nl", reread=True, foot=True, exact=True),
                    dataclasses.replace(theirs, pick=tuple(part)) if part else None,
                    info={1: "The English translation has § 1-35, not the history of theological encyclopedia.", 2: "", 3: "Never translated."}[n])
    yield Entry(A, "kuyper.near-unto-god", "To Be Near unto God", ccel_text("kuyper", "near", "translated by John Hendrik de Vries, 1918, CCEL"))
    yield Entry(A, "kuyper.gomer", "Gomer voor den Sabbath", web(37014, "1889", language="nl", pick=range(2, 62), unlabel=r"^.* · "))


def entries():
    for each in (ryle, maclaren, finney, moody, torrey, bounds, kierkegaard, kuyper):
        yield from each()
