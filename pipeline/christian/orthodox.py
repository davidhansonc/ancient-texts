"""
Orthodox writers from Theodore the Studite to John of Kronstadt.

Greek: Migne's Patrologia Graeca (see greek.py). Russian: see russian.py.
"""
from pathlib import Path

from catalogue import Entry, Text

PAGES = "read by machine (github.com/Fabio3rs/BibliothecaPatristica)"


def greek(author, prefix, volume, titles, info=""):
    for line in titles.strip().split("\n"):
        key, title, *more = (x.strip() for x in line.split("|"))
        vol = more[1] if len(more) > 1 else volume
        yield Entry(author, f"{prefix}.{key}", title, Text(f"kept:orthodox-greek:{prefix}.{key}", language="grc", edition=f"Migne, Patrologia Graeca {vol}, {PAGES}"), info=more[0] if more else info)


def theodore():
    return greek("Theodore the Studite", "theodore", 99, """
        antirrhetics | Ἀντιρρητικοί (Refutations of the Iconoclasts)
        poems-refuted | Ἔλεγχος καὶ ἀνατροπὴ τῶν ἀσεβῶν ποιημάτων (Refutation of the Iconoclasts' Poems)
        problems | Προβλήματά τινα πρὸς εἰκονομάχους (Problems for the Iconoclasts)
        to-plato | Ἐπιστολὴ πρὸς Πλάτωνα (To Plato, on the Veneration of Images)
        letters-1 | Ἐπιστολαί, βιβλίον αʹ (Letters, Book 1)
        letters-2 | Ἐπιστολαί, βιβλίον βʹ (Letters, Book 2)""")


def photius():
    return greek("Photius of Constantinople", "photius", 101, """
        amphilochia | Ἀμφιλόχια (Questions to Amphilochius)
        manichaeans | Κατὰ Μανιχαίων (Against the Manichaeans) | | 102
        mystagogy | Περὶ τῆς τοῦ ἁγίου Πνεύματος μυσταγωγίας (Mystagogy of the Holy Spirit) | | 102
        homilies | Ὁμιλίαι (Homilies) | Beginnings of homilies and two whole ones. | 102
        library-1 | Βιβλιοθήκη αʹ (Library: Books He Had Read, 1) | The reviews of the books Photius had read, many of them lost since. | 103
        library-2 | Βιβλιοθήκη βʹ (Library: Books He Had Read, 2) | | 104""")


def symeon():
    yield from greek("Symeon the New Theologian", "symeon", 120, """
        chapters | Κεφάλαια πρακτικὰ καὶ θεολογικά (Practical and Theological Chapters)
        faith | Λόγος περὶ πίστεως (On Faith) | In the later Greek of the Philokalia.
        three-methods | Περὶ τῶν τριῶν τρόπων τῆς προσευχῆς (On the Three Methods of Prayer) | In the later Greek of the Philokalia; probably by a disciple.""")
    yield from greek("Nicetas Stethatos", "stethatos", 120, "centuries | Κεφαλαίων ἑκατοντάδες τρεῖς (Three Centuries of Chapters) | By Symeon's disciple.")


def theophylact():
    books = """matthew|Matthew|123;mark|Mark|123;luke|Luke|123;john|John|123-124;acts|Acts|125;acts-2|Acts, Another Text|125;romans|Romans|124;1-corinthians|1 Corinthians|124;2-corinthians|2 Corinthians|124;galatians|Galatians|124;
        ephesians|Ephesians|124;philippians|Philippians|124;colossians|Colossians|124;1-thessalonians|1 Thessalonians|124;2-thessalonians|2 Thessalonians|124;1-timothy|1 Timothy|125;2-timothy|2 Timothy|125;titus|Titus|125;
        philemon|Philemon|125;hebrews|Hebrews|125;james|James|125;1-peter|1 Peter|125;2-peter|2 Peter|125;1-john|1 John|126;2-john|2 John|126;3-john|3 John|126;jude|Jude|126;hosea|Hosea|126;jonah|Jonah|126;
        nahum|Nahum|126;habakkuk|Habakkuk|126"""
    lines = [x.strip().split("|") for x in books.split(";")]
    yield from greek("Theophylact of Ohrid", "theophylact", 126, "\n".join(f"{key} | Commentary on {name} | | {volume}" for key, name, volume in lines))
    yield from greek("Theophylact of Ohrid", "theophylact", 126, """
        letters | Ἐπιστολαί (Letters)
        presentation | Λόγος εἰς τὴν Εἴσοδον τῆς Θεοτόκου (On the Presentation of the Mother of God)
        martyrs-of-tiberiopolis | Μαρτύριον τῶν ἁγίων ἱερομαρτύρων ιεʹ (The Fifteen Martyrs of Tiberiopolis)
        royal-education | Παιδεία βασιλική (The Education of a Prince)
        alexius | Λόγος εἰς τὸν αὐτοκράτορα Ἀλέξιον (To the Emperor Alexius Comnenus)""")


def gregory_of_sinai():
    return greek("Gregory of Sinai", "gregory-of-sinai", 150, """
        acrostic | Κεφάλαια δι' ἀκροστιχίδος (Chapters in Acrostic)
        stillness | Περὶ ἡσυχίας καὶ προσευχῆς (On Stillness and Prayer)""")


def palamas():
    return greek("Gregory Palamas", "palamas", 150, """
        homilies | Ὁμιλίαι (Homilies 1-43) | | 151
        chapters | Κεφάλαια φυσικά, θεολογικά, ἠθικά τε καὶ πρακτικά (One Hundred and Fifty Chapters)
        hesychasts | Ὑπὲρ τῶν ἱερῶς ἡσυχαζόντων (In Defence of the Holy Hesychasts) | One treatise of the Triads, all that Migne prints.
        prayer | Περὶ προσευχῆς καὶ καθαρότητος καρδίας (On Prayer and Purity of Heart)
        to-xene | Πρὸς Ξένην, περὶ παθῶν καὶ ἀρετῶν (To the Nun Xene, on Passions and Virtues)
        decalogue | Δεκάλογος τῆς κατὰ Χριστὸν νομοθεσίας (A New Testament Decalogue)
        hagioritic-tome | Ἁγιορειτικὸς τόμος (The Declaration of the Holy Mountain)
        theophanes | Θεοφάνης (Theophanes, on Divinity)
        confession | Ὁμολογία πίστεως (Confession of the Orthodox Faith) | | 151
        peter-of-athos | Εἰς τὸν βίον τοῦ ὁσίου Πέτρου τοῦ Ἀθωνίτου (Life of Peter of Athos)
        soul-and-body | Προσωποποιίαι (The Soul and the Body before the Judges) | Printed among his works, but probably by Michael Choniates.""")


def cabasilas():
    return greek("Nicholas Cabasilas", "cabasilas", 150, """
        life-in-christ | Περὶ τῆς ἐν Χριστῷ ζωῆς (The Life in Christ)
        liturgy | Ἑρμηνεία τῆς θείας λειτουργίας (Commentary on the Divine Liturgy)
        usurers | Κατὰ τοκιζόντων (Against Usurers)
        theodora | Ἐγκώμιον εἰς τὴν ὁσίαν Θεοδώραν (In Praise of Theodora of Thessalonica)""")


def mark_of_ephesus():
    return greek("Mark of Ephesus", "mark", 160, "ceremonies | Ἐξήγησις τῆς ἐκκλησιαστικῆς ἀκολουθίας (Explanation of the Church's Services)")


def russian(author, prefix, titles):
    """key | title | edition | info"""
    for line in titles.strip().split("\n"):
        key, title, edition, *info = (x.strip() for x in line.split("|"))
        yield Entry(author, f"{prefix}.{key}", title, Text(f"kept:orthodox-russian:{prefix}.{key}", language="ru", edition=edition), info=info[0] if info else "")


def symeon_russian():
    return russian("Symeon the New Theologian", "symeon", """
        homilies | Слова (Homilies, in Russian) | translated by Theophan the Recluse, archive.org | Ninety-two homilies. The Greek of them is not in Migne, who prints a Latin translation.
        hymns | Божественные гимны (Hymns of Divine Love, in Russian) | translated by Panteleimon Uspensky (1917), archive.org""")


def nicodemus():
    return russian("Nicodemus the Hagiorite", "theophan", "unseen-warfare | Невидимая брань (Unseen Warfare) | translated by Theophan the Recluse, archive.org | Nicodemus's reworking of Lorenzo Scupoli's Spiritual Combat, in Theophan's Russian.")


def philokalia():
    names = ("Anthony, Macarius, Isaiah, Mark the Ascetic, Evagrius", "Cassian, Hesychius, Nilus, Ephrem, John Climacus, Barsanuphius and John, Dorotheus, Isaac", "Diadochus, John of Karpathos, Zosimas, Maximus, Thalassius, Theodore of Edessa, Philemon, Theognostus, Philotheus, Elias",
             "Theodore the Studite", "Symeon, Nicetas Stethatos, Theoleptus, Gregory of Sinai, Nicephorus, Palamas, Callistus and Ignatius, Symeon of Thessalonica")
    return russian("The Philokalia", "theophan", "\n".join(f"philokalia-{n} | Добротолюбие, том {n} (Philokalia, Volume {n}) | translated by Theophan the Recluse, archive.org | {who}. Theophan's Russian Philokalia is wider than the Greek one of 1782." for n, who in enumerate(names, 1)))


def philaret():
    edition = "printed in Moscow, archive.org bub_gb_H0aFlfTopQ4C"
    yield Entry("Philaret of Moscow", "philaret.catechism", "Пространный православный катихизисъ (The Longer Catechism)", Text("kept:orthodox-russian:philaret.catechism", language="ru", edition=edition),
                Text("kept:orthodox-russian:philaret.catechism-en", edition="translated by R. W. Blackmore, The Doctrine of the Russian Church (1845)"))


def ignatius():
    return russian("Ignatius Brianchaninov", "ignatius", "death | Слово о смерти (On Death) | Аскетическіе опыты (Ascetic Experiences), volume 3, archive.org")


def theophan():
    books = "romans|Romans;1-corinthians|1 Corinthians;2-corinthians|2 Corinthians;galatians|Galatians;ephesians|Ephesians;colossians-philippians|Colossians and Philippians;thessalonians-philemon|Thessalonians and Philemon, with an Introduction to Hebrews;pastoral-epistles|Titus and Timothy;psalm-118|Psalm 118 (119)"
    return russian("Theophan the Recluse", "theophan", "\n".join(f"{key} | Commentary on {name} | in Russian, archive.org Svt.FeofanZatvornik_biblecomments" for key, name in (b.split("|") for b in books.split(";"))))


def pilgrim():
    return russian("The Way of a Pilgrim", "pilgrim", "tales | Откровенные разсказы странника (The Way of a Pilgrim) | in Russian, archive.org strannik_202301 | The four tales of 1881 and the three printed after them in 1911. The author is not known.")


def john_of_kronstadt():
    yield from russian("John of Kronstadt", "john", """
        my-life-1 | Моя жизнь во Христѣ, томъ 1 (My Life in Christ, 1, in Russian) | St. Petersburg 1893, archive.org
        my-life-2 | Моя жизнь во Христѣ, томъ 2 (My Life in Christ, 2, in Russian) | St. Petersburg 1893, archive.org""")
    yield Entry("John of Kronstadt", "john.my-life-en", "My Life in Christ", Text("kept:orthodox-russian:john.my-life-en", edition="translated by E. E. Goulaeff (1897), archive.org MyLifeInChrist"), info="Extracts from the diary; the Russian original is in this pack too, in two volumes.")


def azbyka():
    """Works listed in data/azbyka-works.tsv, made by made/azbyka.py."""
    for row in (Path(__file__).resolve().parent / "data/azbyka-works.tsv").read_text("utf-8").splitlines():
        if not row.startswith("#"):
            author, key, _, title, edition, info, _ = row.split("\t")
            yield Entry(author, key, title, Text(f"kept:orthodox-azbyka:{key}", language="ru", edition=edition), info=info)


def entries():
    for each in (theodore, photius, symeon, symeon_russian, theophylact, gregory_of_sinai, palamas, cabasilas, mark_of_ephesus, philokalia, nicodemus, philaret, ignatius, theophan, pilgrim, john_of_kronstadt, azbyka):
        yield from each()
