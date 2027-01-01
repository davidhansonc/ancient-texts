"""
The preachers of the revivals, Jonathan Edwards, John Wesley, C. H. Spurgeon and F. B. Meyer, and Fulton J. Sheen on the radio.
"""
from catalogue import Entry, Text, ccel_text, webpage


def edwards():
    A = "Jonathan Edwards"
    works = lambda volume, part, **more: ccel_text("edwards", f"works{volume}", f"Works {volume}, London 1834, CCEL", **{"outer": 1, "part": part, **more})
    more = {"five-discourses": {"pick": (2, 3, 5, 6, 7, 8)}, "seven-sermons": {"split": r"SERMON [IVX]+\."},       # part of the first discourse stands twice
            **{key: {"outer": 2} for key in ("brainerd", "distinguishing-marks", "theological-observations")}}
    for key, title, volume, part in [
        ("freedom-of-the-will", "Freedom of the Will", 1, r"IV\. a careful"),
        ("religious-affections", "A Treatise Concerning Religious Affections", 1, r"VIII\. "),
        ("surprising-conversions", "Narrative of Surprising Conversions", 1, r"IX\. "),
        ("revival-in-new-england", "Thoughts on the Revival of Religion in New England", 1, r"X\. "),
        ("distinguishing-marks", "The Distinguishing Marks of a Work of the Spirit of God", 2, r"VI\. "),
        ("humble-attempt", "An Humble Attempt to Promote Explicit Agreement and Visible Union of God's People in Extraordinary Prayer", 2, r"VII\. "),
        ("end-of-creation", "The End for Which God Created the World", 1, r"V\. DISS"),
        ("true-virtue", "The Nature of True Virtue", 1, r"VI\. "),
        ("original-sin", "The Great Christian Doctrine of Original Sin Defended", 1, r"VII\. "),
        ("work-of-redemption", "A History of the Work of Redemption", 1, r"XIII\. "),
        ("qualifications-for-communion", "Inquiry Concerning the Qualifications for Communion", 1, r"XI\. "),
        ("misrepresentations-corrected", "Misrepresentations Corrected and Truth Vindicated", 1, r"XII\. "),
        ("theological-questions", "Theological Questions", 1, r"XV\b"),
        ("five-discourses", "Five Discourses on the Soul's Eternal Salvation", 1, r"XIV\b"),
        ("two-sermons", "Two Sermons", 2, r"TWO SERMONS"),
        ("five-sermons", "Five Sermons on Different Occasions", 2, r"Five Sermons"),
        ("fifteen-sermons", "Fifteen Sermons on Various Subjects", 2, r"Fifteen Sermons"),
        ("seven-sermons", "Seven Sermons on Important Subjects", 2, r"Seven Sermons"),
        ("miscellaneous-discourses", "Miscellaneous Discourses", 2, r"MISCELLANEOUS DISCOURSES"),
        ("occasional-sermons", "Seventeen Occasional Sermons", 2, r"XIV\. "),
        ("brainerd", "The Life and Diary of David Brainerd", 2, r"VIII\. "),
        ("theological-observations", "Miscellaneous Observations on Important Theological Subjects", 2, r"IX\. "),
        ("theological-controversies", "Remarks on Important Theological Controversies", 2, r"X\. "),
        ("miscellaneous-observations", "Miscellaneous Observations", 2, r"XI\. "),
        ("types-of-the-messiah", "Types of the Messiah", 2, r"XII\. "),
        ("notes-on-the-bible", "Notes on the Bible", 2, r"XIII\. "),
    ]:
        yield Entry(A, f"edwards.{key}", title, works(volume, part, **more.get(key, {})))
    yield Entry(A, "edwards.many-mansions", "The Many Mansions", ccel_text("edwards", "sermons", "Select Sermons, CCEL", part="Many Mansions"))
    yield Entry(A, "edwards.grace", "Treatise on Grace", ccel_text("edwards", "treatiseongrace", "first published 1865, CCEL"))
    yield Entry(A, "edwards.trinity", "An Essay on the Trinity", ccel_text("edwards", "trinity", "first published 1903, CCEL"))
    yield Entry(A, "edwards.life", "The Life of President Edwards", works(1, r"The Works|Appendix"), info="By Sereno E. Dwight, with Edwards' diary, resolutions and letters.")


def wesley():
    A = "John Wesley"
    yield Entry(A, "wesley.sermons", "Sermons on Several Occasions", ccel_text("wesley", "sermons", "CCEL", skip=r"(?:Title|Number) Index", drop=r"Sermon \d+"))
    yield Entry(A, "wesley.christian-perfection", "A Plain Account of Christian Perfection", ccel_text("wesley", "perfection", "CCEL", outer=1))
    yield Entry(A, "wesley.journal", "The Journal of John Wesley", ccel_text("wesley", "journal", "the shortened text of P. L. Parker, 1902, CCEL", part="The Journal", outer=1), info="Shortened by Percy Livingstone Parker.")
    yield Entry(A, "wesley.notes-new-testament", "Explanatory Notes upon the New Testament", ccel_text("wesley", "notes", "CCEL", part=r".*New Testament", outer=1))
    yield Entry(A, "wesley.notes-old-testament", "Explanatory Notes upon the Old Testament", ccel_text("wesley", "notes", "CCEL", part=r".*Old Testament", outer=1))
    works = lambda number, volume, **more: webpage(number, f"Works {volume}, Bristol 1771-1774, Project Gutenberg {number}", **more)
    yield Entry(A, "wesley.appeals", "An Earnest Appeal to Men of Reason and Religion, and A Farther Appeal", works(73833, 14, start=r"An E(?i:arnest)"))
    yield Entry(A, "wesley.people-called-methodists", "A Farther Appeal, Parts 2 and 3, and Writings on the People Called Methodists", works(77550, 15, start=r"A F(?i:arther)", skip=r"(?i)Errata", drop=r"♦.*"))
    yield Entry(A, "wesley.principles-of-a-methodist", "Advice to the People Called Methodists, The Principles of a Methodist, and Letters", works(79413, 16, start=r"A(?i:dvice)", skip=r"(?i)Errata", drop=r"♦.*"))
    yield Entry(A, "wesley.slavery", "Thoughts upon Slavery", webpage(68144, "London 1774, Project Gutenberg 68144", drop=r"FINIS|Transcriber’s Note|LONDON:|\[Price.*"))


def spurgeon():
    A = "C. H. Spurgeon"
    book = lambda name, edition="CCEL", **more: ccel_text("spurgeon", name, edition, **more)
    yield Entry(A, "spurgeon.all-of-grace", "All of Grace", book("grace"))
    yield Entry(A, "spurgeon.morning-and-evening", "Morning and Evening", book("morneve", outer=1, part=r"[JFMASOND][a-z]+$", skip=r"\d", drop=r"Go To (?:Morning|Evening) Reading|1st, 2nd.*"))
    yield Entry(A, "spurgeon.faiths-checkbook", "Faith's Checkbook", book("checkbook", skip=r"Index", split=r"(?:Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sept?|Oct|Nov|Dec)[a-z]*\.? \d+"))
    yield Entry(A, "spurgeon.till-he-come", "Till He Come: Communion Meditations and Addresses", book("till_he_come", drop=r"PREFATORY NOTE\."))
    yield Entry(A, "spurgeon.commenting", "Commenting and Commentaries: Two Lectures", book("comment"))
    yield Entry(A, "spurgeon.catechism", "A Puritan Catechism", book("catechism"))
    web = lambda number, **more: webpage(number, f"Project Gutenberg {number}", **more)
    yield Entry(A, "spurgeon.wicket-gate", "Around the Wicket Gate", web(60669, start="Preface"))
    yield Entry(A, "spurgeon.talks-to-farmers", "Talks to Farmers", web(42518, start="Talks to Farmers. The", unlabel=r"Talks to Farmers\. "))
    yield Entry(A, "spurgeon.art-of-illustration", "The Art of Illustration", web(42558, start="Publisher"))
    yield Entry(A, "spurgeon.gleanings", "Gleanings among the Sheaves", web(42657, start=r"Gleanings Among the Sheaves · ", unlabel="Gleanings Among the Sheaves · "))
    yield Entry(A, "spurgeon.treasury-1", "The Treasury of David 1: Psalms 1-26", web(79723, start="Preface", skip="Index of Authors"))
    yield Entry(A, "spurgeon.treasury-2", "The Treasury of David 2: Psalms 27-57", web(79727, start="Preface", skip="Index of Authors"))
    for n in range(1, 64):
        yield Entry(A, f"spurgeon.sermons-{n}", f"Sermons {n}, {1854 + n}", book(f"sermons{n:02d}", f"New Park Street and Metropolitan Tabernacle Pulpit {n}, CCEL", drop=r"(?i)A Sermon|\(?No\. ?[\d, -]+\)?"))


def meyer():
    A = "F. B. Meyer"
    yield Entry(A, "meyer.secret-of-guidance", "The Secret of Guidance", ccel_text("meyer", "guidance", "CCEL"))
    yield Entry(A, "meyer.way-into-the-holiest", "The Way into the Holiest", ccel_text("meyer", "into_holiest", "CCEL", outer=1), info="Expositions of the Epistle to the Hebrews.")
    yield Entry(A, "meyer.daily-homily", "Our Daily Homily: I Samuel to Job", ccel_text("meyer", "homily2", "Our Daily Homily 2, CCEL"))
    yield Entry(A, "meyer.love-to-the-uttermost", "Love to the Uttermost: Expositions of John 13-21", webpage(22376, "Project Gutenberg 22376", start="This Book"))
    yield Entry(A, "meyer.john-the-baptist", "John the Baptist", webpage(25904, "Project Gutenberg 25904", start=r"I\. The Interest"))


def sheen():
    """What he published by 1930; the renewal of The Mystical Body of Christ (1935) is R314498, 29 April 1963."""
    A = "Fulton J. Sheen"
    yield Entry(A, "sheen.life-of-all-living", "The Life of All Living: The Philosophy of Life",
                Text("kept:sheen-life:life", edition="The Century Co., New York 1929, archive.org lifeofalllivingp0000unse"))
    yield Entry(A, "sheen.divine-romance", "The Divine Romance: Seven Addresses Delivered in the Catholic Radio Hour",
                Text("kept:sheen-romance:romance", edition="Our Sunday Visitor, Huntington, Indiana 1930, distantreader.org"),
                info="The addresses as first broadcast from March 9, 1930, and printed that year. The book of the same name from The Century Co. is a revised edition of them.")


def entries():
    for each in (edwards, wesley, spurgeon, meyer, sheen):
        yield from each()
