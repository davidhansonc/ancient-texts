#!/usr/bin/env python3
"""Check a finished pack of Christian writers before it is published: known sentences stand where they belong.

    python check.py dist/writers-pack.db writers
"""
import re
import sqlite3
import sys

# Of every pack: works that must be there and words of their (original, English) text; searches that must find a work; how many works an author has at
# least; how many footnotes there are at least.
PACKS = {
    "writers": {
        "passages": [
            ("christian.schaff.history-1", None, "Jews of the Dispersion"),
            ("christian.schaff.history-7", None, "Here I stand"),
            ("christian.schaff.apostolische-kirche", "Kirchengeschichte", "Church History"),
            ("christian.murray.abide-in-christ", None, "Abide in me"),
            ("christian.murray.humility", None, "Humility"),
            ("christian.murray.tafel", "drinkbeker", "cup"),
            ("christian.simpson.fourfold-gospel", None, "Christ our Healer"),
            ("christian.guyon.moyen-court", "oraison", "prayer"),
            ("christian.guyon.torrens", "torrent", "torrent"),
            ("christian.penn-lewis.war-on-the-saints", None, "deception"),
            ("christian.penn-lewis.conquest-of-canaan", None, "Curse ye bitterly the same"),      # on its last page
            ("christian.taylor.retrospect", None, "Ningpo"),
            ("christian.barber.verses", None, "If the path I travel"),
            ("christian.kempis.imitation", "sequitur me", "follow"),
            ("christian.fenelon.existence-of-god", "nature", "nature"),
            ("christian.darby.etudes", "Église", None),
            ("christian.mcdonough.plan-of-redemption", None, "call for Psalm 90:2"),
            ("christian.schaff.creeds-1", None, "Consensus and Dissensus"),
            ("christian.creeds.heidelberg", "einiger Trost", "only comfort"),
            ("christian.creeds.dositheus-greek", "Πιστεύομεν εἰς ἕνα Θεὸν", None),
        ],
        "searches": [("passage_fts", '"path I travel"', "christian.barber.verses"), ("orig_fts", "oraison", "christian.guyon.moyen-court"),
                     ("orig_fts", "kirchengeschichte", "christian.schaff.apostolische-kirche")],
        "authors": {"Philip Schaff": 18, "Creeds and Confessions": 38, "A. B. Simpson": 25, "Andrew Murray": 25, "Madame Guyon": 8, "Jessie Penn-Lewis": 6, "T. Austin-Sparks": 20,
                    "Hudson Taylor": 5, "M. E. Barber": 3, "Mary E. McDonough": 1},
        "notes": 11000,
        "figures": 12,               # McDonough's
    },
    "preachers": {
        "passages": [
            ("christian.edwards.two-sermons", None, "slide in due time"),
            ("christian.edwards.freedom-of-the-will", None, "moral necessity"),
            ("christian.wesley.sermons", None, "By grace are ye saved"),
            ("christian.wesley.journal", None, "strangely warmed"),
            ("christian.spurgeon.morning-and-evening", None, "fruit of the land of Canaan"),
            ("christian.spurgeon.sermons-1", None, "I am the Lord, I change not"),
            ("christian.meyer.secret-of-guidance", None, "guidance"),
        ],
        "searches": [("passage_fts", '"strangely warmed"', "christian.wesley.journal")],
        "authors": {"Jonathan Edwards": 28, "John Wesley": 8, "C. H. Spurgeon": 60, "F. B. Meyer": 5},
        "notes": 1500,
    },
    "reformers": {
        "passages": [
            ("christian.luther.theses", None, "indulgences"),
            ("christian.luther.bondage-of-the-will", None, "Free-will"),
            ("christian.luther.hymns-de", "Ein feste Burg", None),
            ("christian.calvin.institutes", None, "knowledge of ourselves"),
            ("christian.calvin.commentary-38", None, "Romans"),
            ("christian.calvin.commentarius-romans", "iustificati", "justified"),
            ("christian.calvin.commentarius-psalms-1", "Psalm", "Psalm"),
            ("christian.calvin.sermons-job", "craignant Dieu", None),
            ("christian.melanchthon.confessio-augustana", "Ecclesiae magno consensu", "Churches"),
            ("christian.melanchthon.augsburger-konfession", "Erbsünde", None),
            ("christian.tyndale.bible-10", None, "worde"),
            ("christian.tyndale.obedience", None, "ghostly"),
            ("christian.zwingli.works-3", None, "religion"),
            ("christian.bullinger.decades-1", None, "Dearly beloved"),
        ],
        "searches": [("orig_fts", "burg", "christian.luther.hymns-de"), ("orig_fts", "iob", "christian.calvin.sermons-job")],
        "authors": {"Martin Luther": 83, "John Calvin": 93, "Philip Melanchthon": 6, "Jacobus Arminius": 3, "William Tyndale": 46, "Huldrych Zwingli": 4, "Heinrich Bullinger": 4},
        "notes": 10000,
    },
    "evangelists": {
        "passages": [
            ("christian.ryle.holiness", None, "Sanctification"),
            ("christian.maclaren.psalms", None, "Blessedness"),
            ("christian.finney.revivals", None, "right use of the constituted means"),
            ("christian.moody.way-to-god", None, "love of God"),
            ("christian.torrey.how-to-pray", None, "importance of prayer"),
            ("christian.bounds.power-through-prayer", None, "God is looking for better men"),
        ],
        "searches": [("passage_fts", '"constituted means"', "christian.finney.revivals")],
        "authors": {"J. C. Ryle": 6, "Alexander Maclaren": 20, "Charles G. Finney": 5, "D. L. Moody": 16, "R. A. Torrey": 7, "E. M. Bounds": 6, "Søren Kierkegaard": 5, "Abraham Kuyper": 3},
        "notes": 40,
    },
    "medieval": {
        "passages": [
            ("christian.anselm.proslogion", "quo nihil maius cogitari", "nothing greater can be conceived"),
            ("christian.hugh.didascalicon-1", "sapientia", None),
            ("christian.bonaventure.itinerarium", "itinerarium", None),
            ("christian.bernard.loving-god", None, "love"),
            ("christian.julian.revelations", None, "all manner of thing shall be well"),
            ("christian.catherine.dialogo", "misericordia", None),
            ("christian.teresa.interior-castle", None, "mansion"),
            ("christian.wycliffe.bible-51", None, "word"),
        ],
        "searches": [("orig_fts", "misericordia", "christian.catherine.dialogo")],
        "authors": {"Anselm of Canterbury": 6, "Bernard of Clairvaux": 3, "Hugh of St. Victor": 7, "Teresa of Ávila": 2, "Catherine of Siena": 3, "John Wycliffe": 74},
        "notes": 2000,
    },
    "orthodox": {
        "passages": [
            ("christian.palamas.homilies", "θεοῦ", None),
            ("christian.cabasilas.life-in-christ", "Χριστ", None),
            ("christian.theophylact.matthew", "Χριστ", None),
            ("christian.theophan.romans", "Апостол", None),
            ("christian.symeon.homilies", "преступление Адамово", None),
            ("christian.philaret.catechism", "Катихизисъ", "Orthodox Catechism"),
            ("christian.pilgrim.tales", "непрестанно молитеся", None),
            ("christian.john.my-life-en", None, "united to God"),
        ],
        "searches": [("orig_fts", "катихизис", "christian.philaret.catechism"), ("orig_fts", "молиться", "christian.pilgrim.tales")],
        "authors": {"Theophylact of Ohrid": 36, "Gregory Palamas": 11, "Photius of Constantinople": 6, "Theodore the Studite": 6, "Theophan the Recluse": 9, "The Philokalia": 5, "John of Kronstadt": 3},
        "notes": 0,
    },
    "puritans": {
        "passages": [
            ("christian.bunyan.pilgrims-progress", None, "wilderness of this world"),
            ("christian.bunyan.come-and-welcome", None, "in no wise cast out"),
            ("christian.baxter.reformed-pastor", None, "Take heed"),
            ("christian.watson.body-of-divinity", None, "glorify God"),
            ("christian.henry.commentary-01", None, "In the beginning"),
            ("christian.owen.mortification", None, "be killing sin"),
        ],
        "searches": [("passage_fts", '"wilderness of this world"', "christian.bunyan.pilgrims-progress")],
        "authors": {"John Bunyan": 44, "Richard Baxter": 8, "Thomas Watson": 6, "Matthew Henry": 67, "John Owen": 30, "Johann Arndt": 1, "Blaise Pascal": 2},
        "notes": 2000,
    },
}
SHARE = "word for word, we ask if you choose to share these messages"


def main(path, pack):
    expected = PACKS[pack]
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    problems = []
    for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND rootpage > 0").fetchall():
        problems += [f"{table}: {m}" for (m,) in db.execute(f'PRAGMA integrity_check("{table}")') if m != "ok"]
    counts = dict(db.execute("SELECT g.name, count(*) FROM works w JOIN groups g ON g.id = w.group_id GROUP BY g.id"))
    problems += [f"{a}: {counts.get(a, 0)} works instead of {n} or more" for a, n in expected["authors"].items() if counts.get(a, 0) < n]
    for index, words, key in expected["searches"]:
        if not db.execute(f"SELECT 1 FROM passages p JOIN books b ON b.id = p.book_id JOIN works w ON w.id = b.work_id WHERE w.key = ? "
                          f"AND p.id IN (SELECT docid FROM {index} WHERE {index} MATCH ?)", (key, words)).fetchone():
            problems.append(f"{index}: {words} does not find {key}")
    for key, original, english in expected["passages"]:
        for kind, words in (("original", original), ("english", english)):
            if words and not db.execute("SELECT 1 FROM passages p JOIN books b ON b.id = p.book_id JOIN works w ON w.id = b.work_id JOIN versions v "
                                        "ON v.id = p.version_id WHERE w.key = ? AND v.kind = ? AND p.text LIKE '%' || ? || '%'", (key, kind, words)).fetchone():
                problems.append(f"{key}: no {kind} with “{words}”")
    for key, label in db.execute("SELECT w.key, b.label FROM books b JOIN works w ON w.id = b.work_id WHERE NOT EXISTS (SELECT 1 FROM passages p WHERE p.book_id = b.id)"):
        problems.append(f"{key}, {label}: no text")
    n = db.execute("SELECT count(*) FROM figures").fetchone()[0]
    if n != expected.get("figures", 0):
        problems.append(f"{n} figures instead of {expected.get('figures', 0)}")
    # T. Austin-Sparks may only be passed on with this statement.
    for (key,) in db.execute("SELECT key FROM works WHERE key LIKE 'christian.austin-sparks.%'"):
        if not db.execute("SELECT 1 FROM works w JOIN books b ON b.work_id = w.id JOIN passages p ON p.book_id = b.id WHERE w.key = ? "
                          "AND p.text LIKE '%' || ? || '%'", (key, SHARE)).fetchone():
            problems.append(f"{key}: without the statement that must go with it")
    junk = sum(1 for (t,) in db.execute("SELECT text FROM passages") if len(re.findall(r"[\^~|\\{}<>=]", t)) > 5)
    notes = db.execute("SELECT count(*) FROM notes").fetchone()[0]
    if notes < expected["notes"]:
        problems.append(f"only {notes} footnotes")
    print(f"{sum(counts.values())} works, {db.execute('SELECT count(*) FROM passages').fetchone()[0]} passages, {notes} footnotes, {junk} passages with stray signs")
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
