"""
Medieval teachers and mystics: Anselm, Bernard of Clairvaux, Hugh of St. Victor, Bonaventure, Meister Eckhart, John Tauler, Julian of Norwich,
Catherine of Siena, Teresa of Ávila, John of the Cross, John Wycliffe, John Hus.

Left out as still in copyright: CCEL's Mind's Road to God (tr. Boas), and E. Allison Peers' translations of Teresa and John of the Cross.
"""
import dataclasses

from catalogue import Entry, Text, ccel_text, latin_library, scanned, webpage


def migne(key, volume):
    return Text(f"kept:medieval-latin:{key}", edition=f"Patrologia Latina {volume}, ed. J.-P. Migne", language="lat")


def anselm():
    A = "Anselm of Canterbury"
    deane = lambda first, last, **more: ccel_text("anselm", "basic_works", "tr. S. N. Deane, 1903, CCEL", pick=range(first, last + 1), unlabel=r"^\w+ · (?=\w)|(?<=[IVXL]) · .*", **more)
    latin = lambda key: migne(f"anselm.{key}", 158)
    yield Entry(A, "anselm.proslogion", "Proslogion", latin_library("anselmproslogion", r"Prooemium$|\d+ [A-Z]", unlabel=r"(?<=\d)(?= )"), deane(14, 40))
    yield Entry(A, "anselm.monologion", "Monologion", latin("monologion"), deane(41, 120))
    yield Entry(A, "anselm.gaunilo", "In Behalf of the Fool, by Gaunilo; and Anselm's Reply", latin("gaunilo"),
                ccel_text("anselm", "basic_works", "tr. S. N. Deane, 1903, CCEL", pick=range(121, 133)), info="Gaunilo of Marmoutiers' answer to the Proslogion, and Anselm's answer to him.")
    yield Entry(A, "anselm.cur-deus-homo", "Cur Deus Homo", latin("cur-deus-homo"), ccel_text("anselm", "basic_works", "tr. S. N. Deane, 1903, CCEL", pick=(*range(133, 175), (175, 176), *range(177, 182))))
    for key, title in [("grammatico", "De grammatico"), ("veritate", "De veritate"), ("arbitrio", "De libertate arbitrii"), ("casu", "De casu diaboli"), ("trinitate", "De fide Trinitatis et de incarnatione Verbi"),
                       ("conceptu", "De conceptu virginali et originali peccato"), ("processione", "De processione Spiritus Sancti"),
                       ("concordia", "De concordia praescientiae et praedestinationis et gratiae Dei cum libero arbitrio")]:
        yield Entry(A, f"anselm.{key}", title, latin(key))
    yield Entry(A, "anselm.meditations", "Meditations", latin("meditations"), ccel_text("anselm", "meditations", "tr. M. R., 1872, CCEL", skip="Cover|Prefatory", unlabel=r" · Medit.*"),
                info="Of the 21 meditations long printed under his name, only a few are Anselm's own (among them II, III and XI).")
    yield Entry(A, "anselm.devotions", "Devotions: Meditations, Prayers and Letters", ccel_text("anselm", "devotions", "tr. C. C. J. Webb, 1903, CCEL", pick=(*range(31, 52), *range(53, 58)), unlabel=" · .*"))


def bernard():
    A = "Bernard of Clairvaux"
    latin = lambda key: migne(f"bernard.{key}", 183 if key in ("cantica", "diversis", "sermones") else 182)
    yield Entry(A, "bernard.loving-god", "On Loving God", latin("diligendo"), ccel_text("bernard", "loving_god", "CCEL", pick=((1, 2), 3, 4, 5, (6, 7), (8, 9), *range(10, 17))))
    yield Entry(A, "bernard.consideration", "On Consideration", latin("consideratione"), scanned("bernarddeclirvau00bernuoft", "bernard-consideration", "tr. George Lewis, Oxford 1908, archive.org", foot="small"), info="Written for Pope Eugenius III, who had been his monk.")
    yield Entry(A, "bernard.grace", "On Grace and Free Will", latin("gratia"), scanned("treatiseofstbern00bern", "bernard-grace", "tr. Watkin W. Williams, London 1920, archive.org", critical=True, clean=(r"\s?'?\^",)))
    melleray = lambda n: scanned(f"stbernardssermon0{n}bern", f"bernard-canticle-{n}", "tr. by a priest of Mount Melleray, Dublin 1920, archive.org", foot="small")
    yield Entry(A, "bernard.canticle-1", "Sermons on the Song of Songs I-XLIII", dataclasses.replace(latin("cantica"), pick=range(2, 45)), melleray(1))
    yield Entry(A, "bernard.canticle-2", "Sermons on the Song of Songs XLIV-LXXXVI", dataclasses.replace(latin("cantica"), pick=range(45, 88)), melleray(2))
    for key, title in [("sermones", "Sermones de tempore et de sanctis"), ("diversis", "Sermones de diversis"), ("epistolae", "Epistolae"), ("gradibus", "De gradibus humilitatis et superbiae"),
                       ("apologia", "Apologia ad Guillelmum"), ("praecepto", "De praecepto et dispensatione"), ("laude", "De laude novae militiae"), ("clericos", "De conversione ad clericos"),
                       ("moribus", "De moribus et officio episcoporum"), ("baptismo", "De baptismo aliisque quaestionibus"), ("abaelardi", "Contra quaedam capitula errorum Abaelardi")]:
        yield Entry(A, f"bernard.{key}", title, latin(key))
    yield Entry(A, "bernard.letters", "Some Letters", ccel_text("bernard", "letters", "tr. S. J. Eales, 1904, CCEL", skip="To the Reader"))
    lawlor = lambda *pick: webpage(25761, "tr. H. J. Lawlor, 1920, Project Gutenberg 25761", pick=pick)
    yield Entry(A, "bernard.malachy", "The Life of St. Malachy of Armagh", latin("malachias"), lawlor(*range(6, 15)))
    yield Entry(A, "bernard.malachy-letters", "Letters and Sermons on St. Malachy", lawlor(15, 16))


def hugh():
    A = "Hugh of St. Victor"
    for n in range(1, 7):
        yield Entry(A, f"hugh.didascalicon-{n}", f"Didascalicon de studio legendi: Liber {n}", latin_library(f"hugo/hugo{n}", r"(?i)praefatio|caput [ivxl]+$"))
    yield Entry(A, "hugh.soliloquium", "Soliloquium de arrha animae", latin_library("hugo/hugo.solo", r"Prologus|Soliloquium de|Confessio"))
    for key, title in [("sacramentis", "De sacramentis Christianae fidei"), ("arca-morali", "De arca Noe morali"), ("arca-mystica", "De arca Noe mystica"), ("vanitate", "De vanitate mundi"),
                       ("ecclesiasten", "In Salomonis Ecclesiasten homiliae XIX"), ("novitiorum", "De institutione novitiorum"), ("modo-orandi", "De modo orandi"), ("laude-charitatis", "De laude charitatis"),
                       ("amore-sponsi", "De amore sponsi ad sponsam"), ("dicendi", "De modo dicendi et meditandi"), ("virginitate", "De beatae Mariae virginitate")]:
        yield Entry(A, f"hugh.{key}", title, migne(f"hugh.{key}", 175 if key == "ecclesiasten" else 176))


def bonaventure():
    A = "Bonaventure"
    latin = lambda key: Text(f"kept:bonaventure-latin:{key}", edition="Opera omnia, Quaracchi 1882-1902", language="lat")
    yield Entry(A, "bonaventure.itinerarium", "Itinerarium mentis in Deum", latin_library("bonaventura.itinerarium", r"PROLOGUS|CAPUT"))
    yield Entry(A, "bonaventure.breviloquium", "Breviloquium", latin("breviloquium"))
    yield Entry(A, "bonaventure.reductione", "De reductione artium ad theologiam", latin("reductione"))
    yield Entry(A, "bonaventure.triplici-via", "De triplici via (Incendium amoris)", latin("triplici-via"))
    yield Entry(A, "bonaventure.soliloquium", "Soliloquium de quatuor mentalibus exercitiis", latin("soliloquium"))
    yield Entry(A, "bonaventure.lignum-vitae", "Lignum vitae", latin("lignum-vitae"))
    yield Entry(A, "bonaventure.vitis-mystica", "Vitis mystica", latin("vitis-mystica"))
    yield Entry(A, "bonaventure.festivitatibus", "De quinque festivitatibus pueri Iesu", latin("quinque-festivitatibus"))
    yield Entry(A, "bonaventure.missam", "De praeparatione ad missam", latin("missam"))
    yield Entry(A, "bonaventure.perfectione", "Holiness of Life (De perfectione vitae ad sorores)", latin("perfectione-vitae"),
                scanned("holinessoflifebe00bona", "bonaventure-holiness", "tr. Laurence Costello, St. Louis 1923, archive.org", foot="small"))
    yield Entry(A, "bonaventure.regimine", "De regimine animae", latin("regimine-animae"))
    yield Entry(A, "bonaventure.sex-alis", "De sex alis Seraphim", latin("sex-alis"))
    yield Entry(A, "bonaventure.imitatione", "Epistola de imitatione Christi", latin("imitatione"))
    yield Entry(A, "bonaventure.apologia", "Apologia pauperum", latin("apologia-pauperum"))
    yield Entry(A, "bonaventure.legenda-maior", "The Life of Saint Francis (Legenda maior)", latin("legenda-maior"),
                scanned("TheLifeOfSaintFrancis", "bonaventure-francis", "tr. E. Gurney Salter, London 1904, archive.org", reread=True, aside=True))
    yield Entry(A, "bonaventure.legenda-minor", "Legenda minor sancti Francisci", latin("legenda-minor"))


def eckhart():
    A = "Meister Eckhart"
    german = lambda key, **more: Text(f"kept:eckhart-german:{key}", edition="ed. Franz Pfeiffer, Leipzig 1857", language="de", **more)
    evans = lambda pick: scanned("bwb_S0-BSM-411", "eckhart-evans", "tr. C. de B. Evans, London 1924, archive.org", reread=True, foot="small", pick=pick)
    yield Entry(A, "eckhart.predigten", "Sermons (Predigten)", german("predigten"), evans(range(1, 105)), info="In Middle High German. Not all that Pfeiffer printed is now held to be Eckhart's own.")
    yield Entry(A, "eckhart.traktate", "Tractates (Traktate)", german("traktate", pick=(*range(1, 17), 18)), evans((0, *range(106, 121), 122)))
    yield Entry(A, "eckhart.rede", "Die rede der underscheidunge", german("traktate", pick=(17,)))
    yield Entry(A, "eckhart.sprueche", "Sayings (Sprüche) and Liber positionum", german("traktate", pick=(19, 20)), evans((124, 125)))
    yield Entry(A, "eckhart.twofold-way", "The Kingdom of God; The Twofold Way; The Beatific Vision", evans((105, 121, 123)))
    yield Entry(A, "eckhart.mystische-schriften", "Mystische Schriften", ccel_text("eckhart", "mystische", "in modern German by Gustav Landauer, 1903, CCEL", language="de", pick=range(3, 35), labels={3: "1. Vom Schweigen"},
                                                                               unlabel=r"I+\. (?:Predigten|Traktate) · | · III.*"))
    yield Entry(A, "eckhart.sermons", "Sermons", ccel_text("eckhart", "sermons", "tr. Claud Field, 1909, CCEL", skip="Preface"))


def tauler():
    A = "John Tauler"
    yield Entry(A, "tauler.inner-way", "The Inner Way: Thirty-Six Sermons for Festivals", ccel_text("tauler", "inner_way", "tr. A. W. Hutton, 1901, CCEL", skip="Introduction", unlabel=r" · Three thought.*"))
    # Elliott leaves some sermons out and has the feasts of the saints in another order: his numbers, 0 where he has none.
    elliott = lambda pick: scanned("sermonsconferenc00tauluoft", "tauler-elliott", "tr. Walter Elliott, Washington 1910, archive.org", pick=pick)
    for n, title, pick in (
            (1, "Sermons, Advent to Easter (Predigten)", (1, 0, 0, 0, 2, 0, 3, 4, 5, 0, 0, *range(6, 24), 0, *range(24, 36), 0)),
            (2, "Sermons, Easter to Advent (Predigten)", (0, 36, 37, 0, 38, 39, 40, 41, 0, 42, 0, 0, 43, 44, 0, *range(45, 58), 0, *range(58, 64), 0, *range(64, 74), 0, 74, 75, 0, *range(76, 89), 0, *range(89, 95), 0, 95, 96)),
            (3, "Sermons, Feasts of the Saints (Predigten)", (97, 98, 99, 100, 0, 103, 0, 104, 105, 106, 107, 108, 0, 102, 109, 110, 0, 111, 101, *range(112, 118), 0, *range(118, 129)))):
        yield Entry(A, f"tauler.predigten-{n}", title,
                    scanned(f"johanntaulerspre0{n}taul", f"tauler-predigten-{n}", "Frankfurt 1826, archive.org", language="de", reread=True, foot="-", calm=True), elliott(pick))
    yield Entry(A, "tauler.following", "The Following of Christ (Das Buch von geistlicher Armuth)",
                Text("kept:geistliche-armuth:armuth", edition="ed. H. S. Denifle, Munich 1877", language="de"),
                ccel_text("tauler", "following", "tr. J. R. Morell, 1886, CCEL", skip="Cover|Prefatory", unlabel="^Part (?:First|Second) · ", pick=((1, 2), *range(3, 20))),
                info="A German book of the 1300s, The Book of Spiritual Poverty, long believed to be Tauler's.")
    yield Entry(A, "tauler.meditations", "Meditations on the Life and Passion of Our Lord Jesus Christ", ccel_text("tauler", "meditations", "tr. A. P. J. Cruikshank, 1875, CCEL"),
                info="From a Latin book printed by Surius under Tauler's name; probably not his.")


def julian():
    yield Entry("Julian of Norwich", "julian.revelations", "Revelations of Divine Love", scanned("sixteenrevelatio00juli", "julian-1670", "in her own English, as Serenus Cressy printed it in 1670; London 1864, archive.org"),
                webpage(52958, "ed. Grace Warrack, 1901, Project Gutenberg 52958", start="REVELATIONS OF DIVINE LOVE|Revelations of Divine Love", unlabel="Revelations of Divine Love · ", omit="Recorded|Glossary", pick=(*range(1, 67), (67, 68), 69, 70, (71, 72), *range(73, 87))))


def catherine():
    A = "Catherine of Siena"
    yield Entry(A, "catherine.dialogo", "Libro della divina dottrina (Dialogo della divina provvidenza)",
                webpage(26961, "ed. Matilde Fiorilli, Bari 1912, Project Gutenberg 26961", language="it", pick=range(1, 169)))
    yield Entry(A, "catherine.dialogue", "The Dialogue", ccel_text("catherine", "dialog", "tr. Algar Thorold, 1907, CCEL", skip="(?i)introd", unlabel=r" · A Treat.*"), info="Shortened by the translator.")
    for n, numbers in enumerate(("I-LXXI", "LXXII-CLII", "CLIII-CCXXXI", "CCXXXII-CCCX", "CCCXI-CCCLXXIII"), 1):
        yield Entry(A, f"catherine.lettere-{n}", f"Lettere {numbers}", scanned(f"lelettere0{n}cath", f"catherine-lettere-{n}", "ed. Niccolò Tommaseo and Piero Misciattelli, Siena 1913-1921", language="it", reread=True, foot="small",
                                                                             clean=(r" [*°®!](?= [a-zà-ÿ])", r"(?<=[a-zà-ÿ,;.]) ?[*°®]"), tops="LETTERE DI SANTA"))
    yield Entry(A, "catherine.letters", "Letters", webpage(7403, "tr. Vida D. Scudder, 1905, Project Gutenberg 7403", start="LETTERS OF SAINT|Letters of", unlabel="Letters of Catherine Benincasa.*?(?=To )", omit="$|Table|Letters of Catherine Benincasa$"),
                info="Notes at the head of the letters are the translator's.")


def silverio(item, chapters, tops):
    """A work of Teresa in the edition of Silverio de Santa Teresa, without its running heads."""
    return scanned(item, chapters, "ed. Silverio de Santa Teresa, Burgos 1915-1919", language="es", reread=True, foot="small", clean=(r" [-.*‘|—](?= [a-zà-ÿ])", r"(?<=[A-ZÑÁÉÍÓÚ])- (?=[A-ZÑÁÉÍÓÚ])", r" ?\(53\)"),
                   tops=tops + r"|^\W{0,3}\w?\W{0,2}CAP[IÍ]TUL\S* \S+ \S?\S?\s?\d\d+")


def teresa():
    A = "Teresa of Ávila"
    volume_4 = "obrasdestateresa04tere", "minorworksofstte00tere", "tr. the Benedictines of Stanbrook, London 1913, archive.org"
    minor = lambda chapters: scanned(volume_4[1], chapters, volume_4[2], foot="small", tops=r"MINOR WORKS|^\W*(?:CONCEPTIONS|EXCLAMATIONS)[^a-z]*$|OF THE LOVE OF GOD")
    yield Entry(A, "teresa.life", "Libro de la vida (Life)", silverio("obrasdestateresa01tere", "teresa-vida", r"VIDA DE SANTA TERESA|LIBRO DE LA VIDA"),
                ccel_text("teresa", "life", "tr. David Lewis, 1870, CCEL", pick=range(5, 46), unlabel="The (?:Life|Relations) · "))
    yield Entry(A, "teresa.relations", "Relations", ccel_text("teresa", "life", "tr. David Lewis, 1870, CCEL", pick=range(46, 58), unlabel="The (?:Life|Relations) · "))
    yield Entry(A, "teresa.camino", "Camino de perfección (The Way of Perfection)", silverio("obrasdesantatere03tere", "teresa-camino", "CAMINO DE PERFEC"),
                scanned("wayofperfection00tereuoft", "teresa-way", "tr. the Benedictines of Stanbrook, London 1919, archive.org", foot="small", tops=r"^\W*\w?.?[ch]h?a[pfi].{1,12}\]|THE WAY OF PERFECTION"))
    yield Entry(A, "teresa.interior-castle", "Moradas del castillo interior (The Interior Castle)", silverio(volume_4[0], "teresa-moradas", r"MORADAS [A-Z]+\W*\w*$|CASTILLO INTERIOR"),
                ccel_text("teresa", "castle2", "tr. the Benedictines of Stanbrook, 1921, CCEL", skip="Note|.*Introductory Note|Introduction$"))
    yield Entry(A, "teresa.fundaciones", "Libro de las fundaciones (The Foundations)", silverio("obrasdestateresa05tere", "teresa-fundaciones", "LAS FUNDACIONES"),
                scanned("bookoffoundation00tereuoft", "teresa-foundations", "tr. David Lewis, London 1913, archive.org", foot="small", tops=r"OF S\. TERESA|^\W*C[hH]\. [XVI]+"))
    yield Entry(A, "teresa.conceptos", "Conceptos del amor de Dios (Conceptions of the Love of God)", silverio(volume_4[0], "teresa-conceptos", "CONCEPTOS DEL AMOR"), minor("teresa-conceptions"))
    yield Entry(A, "teresa.exclamaciones", "Exclamaciones del alma a Dios (Exclamations of the Soul to God)", silverio(volume_4[0], "teresa-exclamaciones", "EXCLAMACIONES"), minor("teresa-exclamations"))


def john_of_the_cross():
    A = "John of the Cross"
    juan = lambda volume, chapters, tops: scanned(f"obrasdelmisticod0{volume}john", chapters, "ed. Gerardo de San Juan de la Cruz, Toledo 1912", language="es", reread=True, foot="small",
                                                  clean=(r" [-.*‘|—](?= [a-zà-ÿ])", r"(?<=[A-ZÑÁÉÍÓÚ])- (?=[A-ZÑÁÉÍÓÚ])"), tops=tops)
    lewis = lambda chapters, tops: scanned("darknightofsouls00sain", chapters, "tr. David Lewis, London 1891, archive.org", foot="small", tops=tops)
    yield Entry(A, "john-of-the-cross.ascent", "Subida del Monte Carmelo (The Ascent of Mount Carmel)", juan(1, "juan-subida", r"SUBIDA DEL MONTE|LIBRO [I1L]+, ?CAP|PR[ÓO]LOGO +\d"),
                scanned("ascentofmount00johnuoft", "john-ascent", "tr. David Lewis, London 1906, archive.org", foot="small", tops=r"OF MOUNT CARMEL|^\W*\w?\W?[BRn]OOK .{1,5}$|THE ASCENT"),
                info="The scan of the English lacks its second and third pages, with most of the stanzas and the beginning of the prologue.")
    yield Entry(A, "john-of-the-cross.dark-night", "Noche oscura (The Dark Night of the Soul)", juan(2, "juan-noche", r"NOCHE OSCURA|CANCIÓN \w+, VERSO"), lewis("john-dark-night", r"THE DARK NIGHT|^\W*\[?(?:BOOK|CHAP)\b.{1,9}\]"))
    yield Entry(A, "john-of-the-cross.spiritual-canticle", "Cántico espiritual (A Spiritual Canticle)", juan(2, "juan-cantico", r"CÁNTICO ESPIRITUAL|CANCIÓN [A-ZÉÁ]{6,} \d"),
                ccel_text("john_cross", "canticle", "tr. David Lewis, 1909, CCEL", skip="Introduction"))
    yield Entry(A, "john-of-the-cross.living-flame", "Llama de amor viva (The Living Flame of Love)", juan(2, "juan-llama", r"LLAMA DE AMOR VIVA|CANCIÓN [A-ZÉÁ]{6,} \d"), lewis("john-flame", r"THE LIVING FLAME|^\W*\[?STANZA\b.{1,9}\]"))


def hus():
    A = "John Hus"
    yield Entry(A, "hus.church", "The Church (De ecclesia)", scanned("deecclesiachurch00husjuoft", "hus-church", "translated by David S. Schaff, New York 1915, archive.org", aside="*"))
    yield Entry(A, "hus.letters", "Letters Written during His Exile and Imprisonment", webpage(77359, "ed. Émile de Bonnechose, tr. C. Mackenzie, 1846, Project Gutenberg 77359", pick=range(4, 80), unlabel="Preliminary Notice · |Letters of John Huss · "))
    yield Entry(A, "hus.epistolae", "Epistolae", Text("kept:hus-epistolae:epistolae", language="lat", edition="Documenta Mag. Joannis Hus, ed. František Palacký, Prague 1869, archive.org documentamagjoa00palagoog"),
                info="The letters Hus wrote in Czech stand in Czech, each followed by Palacký's Latin translation.")
    czech = lambda key, volume: Text(f"kept:hus-czech:{key}", language="cs", edition=f"Sebrané spisy české, ed. K. J. Erben, vol. {volume}, Prague 1865-1868, archive.org")
    yield Entry(A, "hus.viera", "Výklad viery, desatera a páteře (Exposition of the Faith, the Ten Commandments and the Lord's Prayer)", czech("viera", 1), info="In Old Czech, 1412. The edition has no chapter 31.")
    yield Entry(A, "hus.svatokupectvi", "Knížky o svatokupectví (On Simony)", czech("svatokupectvi", 1), info="In Old Czech, 1413.")
    yield Entry(A, "hus.postilla", "Postilla: Vyloženie svatých čtení nedělních (Sermons on the Sunday Gospels)", czech("postilla", 2), info="In Old Czech, 1413. The short glosses printed under the Gospel readings are left out.")
    yield Entry(A, "hus.piesnicky", "Výklad piesniček Šalamúnových (Exposition of the Song of Songs)", czech("piesnicky", 3), info="In Old Czech; printed among Hus's works by Erben.")
    yield Entry(A, "hus.dcerka", "Dcerka: O poznání cěsty pravé k spasení (The Daughter: On Knowing the True Way to Salvation)", czech("dcerka", 3), info="In Old Czech, 1412.")
    yield Entry(A, "hus.mensi", "Menší spisy české (Shorter Czech Writings)", czech("mensi", 3), info="In Old Czech: The Mirror of a Sinner, The Cord of Three Strands, On Six Errors, Against the Priest-Kitchenmaster, hymns and others. The two sermons on Antichrist and the admonition to the priests are old translations from his Latin.")


WYCLIFFE = ("Genesis;Exodus;Leviticus;Numbers;Deuteronomy;Joshua;Judges;Ruth;I Samuel=1 Samuel (1 Kings);II Samuel=2 Samuel (2 Kings);I Kings=1 Kings (3 Kings);"
            "II Kings=2 Kings (4 Kings);I Chronicles=1 Chronicles;II Chronicles=2 Chronicles;Ezra;Nehemiah;I Esdras=1 Esdras (3 Esdras);Tobit;Judith;Esther;Job;Psalms;Proverbs;"
            "Ecclesiastes;Song of Solomon;Wisdom;Sirach;Isaiah;Jeremiah;Lamentations;Baruch;Ezekiel;Daniel;Hosea;Joel;Amos;Obadiah;Jonah;Micah;Nahum;Habakkuk;Zephaniah;Haggai;"
            "Zechariah;Malachi;I Maccabees=1 Maccabees;II Maccabees=2 Maccabees;Prayer of Manasses;Matthew;Mark;Luke;John;Acts;Romans;I Corinthians=1 Corinthians;"
            "II Corinthians=2 Corinthians;Galatians;Ephesians;Philippians;Colossians;I Thessalonians=1 Thessalonians;II Thessalonians=2 Thessalonians;I Timothy=1 Timothy;"
            "II Timothy=2 Timothy;Titus;Philemon;Laodiceans=Laodiceans (apocryphal);Hebrews;James;I Peter=1 Peter;II Peter=2 Peter;I John=1 John;II John=2 John;III John=3 John;Jude;"
            "Revelation of John=Revelation").split(";")


def wycliffe():
    for n, names in enumerate(WYCLIFFE, 1):
        part, _, name = names.partition("=")
        yield Entry("John Wycliffe", f"wycliffe.bible-{n:02d}", f"The Bible: {name or part}",
                    Text("https://raw.githubusercontent.com/scrollmapper/bible_databases/master/formats/json/Wycliffe.json", part=part, edition="the later version, about 1395, in Middle English"),
                    info="Translated from the Latin by Wycliffe and his followers.")


def wyclif_english():
    A = "John Wycliffe"
    kept = lambda key, edition: Text(f"kept:wyclif-english:{key}", edition=edition)
    arnold = "Select English Works, ed. Thomas Arnold, Oxford 1869-1871"
    yield Entry(A, "wycliffe.sermons-1", "English Sermons 1-123, on the Gospels", kept("sermons-1", arnold), info="In Middle English. How much of the English writing under Wycliffe's name is his own is disputed.")
    yield Entry(A, "wycliffe.sermons-2", "English Sermons 124-239, and Sermons on the Epistles", kept("sermons-2", arnold))
    yield Entry(A, "wycliffe.tracts-1", "English Tracts", kept("tracts-1", arnold), info="In Middle English. Not all of these tracts are now held to be Wycliffe's own.")
    yield Entry(A, "wycliffe.tracts-2", "English Works Hitherto Unprinted", kept("tracts-2", "ed. F. D. Matthew, Early English Text Society, London 1880"), info="In Middle English. Not all of these tracts are now held to be Wycliffe's own.")


def wyclif_latin():
    A = "John Wycliffe"
    for key, title, edition, info in (
            ("trialogus", "Trialogus cum Supplemento Trialogi", "ed. Gotthard Lechler, Oxford 1869", "Truth, Falsehood and Wisdom converse; his last summary of his teaching, 1382."),
            ("ecclesia", "De ecclesia", "ed. Johann Loserth, Wyclif Society, London 1886", "1378."),
            ("officio", "De officio regis", "ed. A. W. Pollard and Charles Sayle, Wyclif Society, London 1887", "1379."),
            ("eucharistia", "De eucharistia tractatus maior", "ed. Johann Loserth, Wyclif Society, London 1892", "1379."),
            ("confessione", "De eucharistia et poenitentia, sive De confessione", "ed. Johann Loserth, Wyclif Society, London 1892", "")):
        yield Entry(A, f"wycliffe.{key}", title, Text(f"kept:wyclif-latin:{key}", language="lat", edition=f"{edition}, archive.org"), info=info)


def entries():
    for each in (anselm, bernard, hugh, bonaventure, eckhart, tauler, julian, catherine, teresa, john_of_the_cross, wyclif_latin, wyclif_english, wycliffe, hus):
        yield from each()
