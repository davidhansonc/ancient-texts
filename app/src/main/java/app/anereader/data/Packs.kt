package app.anereader.data

/**
 * The libraries ("packs") the app can download, each on its own: a database in the shared schema
 * (pipeline/db.py) published with a manifest.json on a GitHub release. Only installed packs are opened;
 * the reader sees them as one library (see [Library]).
 *
 * All are published on this repository's releases: "pack-ane" and "pack-world" (with their lexicons) by
 * build-ane-*.yml / build-world-*.yml (pipeline/ane, pipeline/world: the pipelines of the former ane-reader and
 * world-religion-reader repositories), "pack-greek" and "pack-latin" by build-packs.yml (pipeline/packs/),
 * "pack-fathers" by build-fathers.yml (pipeline/fathers), "pack-aquinas" by build-aquinas.yml
 * (pipeline/aquinas) and "pack-NAME" of the later Christian writers
 * ("writers", "preachers", "reformers" and those after them) by build-christian.yml (pipeline/christian).
 *
 * Never reorder or reuse [index]: ids handed to the screens carry it (see [Library]).
 */
data class Pack(
    val key: String,
    val index: Int,
    val name: String,
    val blurb: String,
    val dbName: String,
    val manifestUrl: String,
    /** The lexicon download that goes with this pack (several packs may share one), or null. */
    val lexicon: String?,
    val sources: List<Pair<String, String>>,
)

/** A lexicon database (pipeline/build_lexicon.py) published beside a pack. */
data class LexiconPack(
    val key: String,
    val index: Int,
    val name: String,
    val blurb: String,
    val dbName: String,
    val manifestUrl: String,
)

object Packs {
    private const val GH = "https://github.com/davidhansonc"

    val ane = Pack(
        key = "ane", index = 1, name = "Ancient Near East",
        blurb = "Hebrew Bible and its ancient versions (Septuagint, Vulgate, Peshitta, Targums), Dead Sea Scrolls, " +
            "rabbinic literature, Coptic, Sumerian and Akkadian cuneiform, with English where it is open.",
        dbName = "ane.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-ane/manifest.json",
        lexicon = "ane",
        sources = ANE_SOURCES,
    )
    val greek = Pack(
        key = "greek", index = 2, name = "Greek",
        blurb = "Ancient Greek literature from Homer to the Church Fathers (Perseus and First1KGreek), " +
            "with the open English translations they carry.",
        dbName = "greek-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-greek/manifest.json",
        lexicon = "ane",
        sources = GREEK_SOURCES,
    )
    val latin = Pack(
        key = "latin", index = 3, name = "Latin",
        blurb = "Classical and late Latin literature (Perseus canonical-latinLit), with the open English " +
            "translations it carries. The Vulgate is in the Ancient Near East pack, beside the Hebrew.",
        dbName = "latin-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-latin/manifest.json",
        lexicon = "ane",
        sources = LATIN_SOURCES,
    )
    val world = Pack(
        key = "world", index = 4, name = "World religions",
        blurb = "Qur'an and hadith, the Pali Canon and Chinese Āgamas, the Vedas, Gita and epics, the Avesta, " +
            "Sikh scriptures, the Chinese classics and the Latter-day Saint scriptures.",
        dbName = "wrr.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-world/manifest.json",
        lexicon = "world",
        sources = WORLD_SOURCES,
    )

    val fathers = Pack(
        key = "fathers", index = 5, name = "Church Fathers",
        blurb = "Irenaeus, Augustine, Chrysostom, Ambrose, Jerome, the Cappadocians and some 200 more, complete in Latin, " +
            "Greek or Syriac where an open text exists, with the Ante-Nicene and Nicene Fathers and other older English " +
            "translations beside them. Works already in the Greek and Latin packs are mostly not repeated.",
        dbName = "fathers-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-fathers/manifest.json",
        lexicon = "ane",
        sources = FATHERS_SOURCES,
    )

    val aquinas = Pack(
        key = "aquinas", index = 6, name = "Thomas Aquinas",
        blurb = "His works in Latin, 87 titles, with English beside the Summa theologiae, the Summa contra Gentiles " +
            "and the Catena aurea.",
        dbName = "aquinas-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-aquinas/manifest.json",
        lexicon = "ane",
        sources = AQUINAS_SOURCES,
    )
    val writers = Pack(
        key = "writers", index = 7, name = "Christian writers",
        blurb = "Philip Schaff, A. B. Simpson, Andrew Murray, Madame Guyon, Jessie Penn-Lewis, Mary E. McDonough, " +
            "T. Austin-Sparks, Hudson Taylor, Fénelon, Brother Lawrence, Molinos, Thomas à Kempis, William Law, Darby, C. H. Mackintosh, George " +
            "Müller and others, and the creeds and confessions of the churches, in English and, where it could be found, in the " +
            "language they wrote.",
        dbName = "writers-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-writers/manifest.json",
        lexicon = null,
        sources = WRITERS_SOURCES,
    )

    val preachers = Pack(
        key = "preachers", index = 8, name = "Preachers",
        blurb = "Charles Spurgeon, John Wesley, Jonathan Edwards, F. B. Meyer and two early books of Fulton Sheen: sermons, journals, " +
            "treatises and commentaries.",
        dbName = "preachers-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-preachers/manifest.json",
        lexicon = null,
        sources = PREACHERS_SOURCES,
    )
    val reformers = Pack(
        key = "reformers", index = 9, name = "Reformers",
        blurb = "Luther, Calvin, Melanchthon, Zwingli, Bullinger, Arminius, Menno Simons and Tyndale: treatises, sermons and " +
            "commentaries in English, and where they could be found in the authors' own German and Latin; Luther's German Bible of " +
            "1545 and Tyndale's Bible.",
        dbName = "reformers-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-reformers/manifest.json",
        lexicon = "ane",
        sources = REFORMERS_SOURCES,
    )
    val puritans = Pack(
        key = "puritans", index = 11, name = "Puritans",
        blurb = "John Bunyan, John Owen, Richard Baxter and Thomas Watson, and Matthew Henry's commentary on the whole Bible; Arndt, " +
            "Spener, Francke, Tersteegen and Pascal in English and in their own German and French.",
        dbName = "puritans-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-puritans/manifest.json",
        lexicon = null,
        sources = PURITANS_SOURCES,
    )
    val evangelists = Pack(
        key = "evangelists", index = 12, name = "Preachers of the 1800s",
        blurb = "J. C. Ryle, Alexander Maclaren's expositions of Scripture, Charles Finney, D. L. Moody, R. A. Torrey and E. M. Bounds; " +
            "Kierkegaard in Danish and English, Abraham Kuyper in Dutch and English.",
        dbName = "evangelists-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-evangelists/manifest.json",
        lexicon = null,
        sources = EVANGELISTS_SOURCES,
    )
    val medieval = Pack(
        key = "medieval", index = 10, name = "Medieval writers",
        blurb = "Anselm, Bernard of Clairvaux, Hugh of St. Victor, Bonaventure, Meister Eckhart, Tauler, Julian of Norwich, Catherine " +
            "of Siena, Teresa of Ávila, John of the Cross, Wycliffe with his Bible and John Hus, in English and in their own Latin, " +
            "German, Italian, Spanish and Czech.",
        dbName = "medieval-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-medieval/manifest.json",
        lexicon = "ane",
        sources = MEDIEVAL_SOURCES,
    )

    val orthodox = Pack(
        key = "orthodox", index = 13, name = "Orthodox writers",
        blurb = "Theodore the Studite, Photius, Symeon the New Theologian, Theophylact, Gregory Palamas, Cabasilas and others in Greek; the " +
            "Russian Philokalia, Nil Sorsky, Tikhon of Zadonsk, Philaret, Ignatius Brianchaninov, Theophan the Recluse, The Way of a Pilgrim and John of Kronstadt in Russian.",
        dbName = "orthodox-pack.db",
        manifestUrl = "$GH/ancient-texts/releases/download/pack-orthodox/manifest.json",
        lexicon = "ane",
        sources = ORTHODOX_SOURCES,
    )

    val all = listOf(ane, greek, latin, fathers, aquinas, medieval, orthodox, writers, reformers, puritans, preachers, evangelists,
        world)

    fun byKey(key: String): Pack? = all.firstOrNull { it.key == key }
    fun byIndex(index: Int): Pack? = all.firstOrNull { it.index == index }

    val lexicons = listOf(
        LexiconPack(
            key = "ane", index = 1, name = "Hebrew, Aramaic, Syriac, Greek, Latin, Coptic, cuneiform",
            blurb = "BDB, Strong's, Jastrow, Payne Smith, LSJ, Middle Liddell, Lewis & Short, Abbott-Smith, Dodson, " +
                "Crum's Coptic (via the Comprehensive Coptic Lexicon) and the ORACC glossaries.",
            dbName = "lexicon.db",
            manifestUrl = "$GH/ancient-texts/releases/download/pack-ane/lexicon-manifest.json",
        ),
        LexiconPack(
            key = "world", index = 2, name = "Arabic, Sanskrit, Pali, Chinese",
            blurb = "Lane, Monier-Williams, Macdonell, Apte, the PTS and Digital Pali dictionaries, CC-CEDICT and Unihan.",
            dbName = "lexicon-world.db",
            manifestUrl = "$GH/ancient-texts/releases/download/pack-world/lexicon-manifest.json",
        ),
        LexiconPack(
            key = "parsing", index = 3, name = "Word forms and parsing (Greek, Latin, Hebrew, Aramaic)",
            blurb = "The dictionary form and parsing of a word without AI: Morpheus (Perseus) for Greek and Latin, " +
                "MorphGNT and CATSS for Koine, the Open Scriptures Hebrew Bible for Hebrew and Biblical Aramaic.",
            dbName = "parsing.db",
            manifestUrl = "$GH/ancient-texts/releases/download/parsing/manifest.json",
        ),
    )

    fun lexiconByKey(key: String): LexiconPack? = lexicons.firstOrNull { it.key == key }
}

private val ANE_SOURCES = listOf(
    "Bible versions" to "Westminster Leningrad Codex, Septuagint (Rahlfs), Clementine Vulgate, JPS 1917, " +
        "Brenton's Septuagint, Douay-Rheims and Etheridge's Targum Onkelos, from eBible.org (public domain).",
    "Peshitta" to "ETCBC Peshitta (github.com/ETCBC/peshitta), CC BY-NC 4.0.",
    "Dead Sea Scrolls" to "ETCBC DSS, based on Martin Abegg's transcriptions (github.com/ETCBC/dss), CC BY-NC 4.0. " +
        "Compared with the Open Scriptures Hebrew Bible (CC BY 4.0). Dates of the scrolls mostly after Wikipedia, " +
        "“List of the Dead Sea Scrolls” (CC BY-SA).",
    "Targums and rabbinic literature" to "Sefaria (sefaria.org) database export; each version keeps its own " +
        "license (public domain, CC0, CC BY, CC BY-SA, CC BY-NC).",
    "Coptic" to "Coptic SCRIPTORIUM (copticscriptorium.org, github.com/CopticScriptorium/corpora): Sahidic and " +
        "Bohairic Bible, Shenoute, Nag Hammadi and other texts, with their English translations; CC BY 4.0 or " +
        "CC BY-SA 4.0 (a few CC BY-NC-SA 4.0). English New Testament: World English Bible (public domain).",
    "Cuneiform (ORACC)" to "Open Richly Annotated Cuneiform Corpus projects, from the ORACC Zenodo snapshot; " +
        "CC BY-SA 3.0 unless a project states otherwise.",
    "Sumerian literature (ETCSL)" to "The Electronic Text Corpus of Sumerian Literature, University of Oxford " +
        "(etcsl.orinst.ox.ac.uk); for non-commercial use.",
    "Cuneiform signs" to "Generated from the transliterations with the ORACC Sign List (github.com/oracc/osl, CC0), " +
        "shown in Noto Sans Cuneiform (SIL Open Font License). Signs use standard modern shapes; broken text shows as ….",
    "Cuneiform (CDLI)" to "Cuneiform Digital Library Initiative transliterations (github.com/cdli-gh/data), CC0.",
    "Go to and cross-references" to "Verse-number maps between the Hebrew, English, Septuagint and Vulgate numberings: " +
        "STEPBible TVTMS (STEPBible.org, CC BY 4.0). Cross-references between Bible verses: OpenBible.info (CC BY). " +
        "Links between the Bible and the rabbinic texts: Sefaria, where its export provides them.",
    "Manuscript readings" to "Hebrew Bible: the margin's readings from the Open Scriptures Hebrew Bible (CC BY 4.0) and the Samaritan " +
        "Pentateuch of the University of Copenhagen (github.com/DT-UCPH/sp, CC BY-NC 4.0). Septuagint: H. B. Swete's edition, read by " +
        "machine in First1KGreek (CC BY-SA 4.0). Sumerian literature: ETCSL. Targums: the ETCBC's texts of Onkelos, Pseudo-Jonathan, " +
        "Neofiti, the Fragment Targums and the Cairo Genizah (github.com/ETCBC/targum, CC BY-NC 4.0). Peshitta: ETCBC. Vulgate: " +
        "Vercellone, Variae lectiones (1860–64), and the Codex Amiatinus by Heyse and Tischendorf (1873), read by machine.",
)

private val GREEK_SOURCES = listOf(
    "Greek texts" to "Perseus Digital Library canonical-greekLit (Tufts University) and First1KGreek (Open Greek and " +
        "Latin), CC BY-SA 4.0, as built for the Greek Reader app (with its text corrections).",
    "English translations" to "The English translations in the same two corpora (CC BY-SA 4.0), each anchored to the " +
        "Greek passage where it starts.",
    "Manuscript readings" to "The notes of the printed editions in the same two corpora, mostly read by machine, so some are garbled. " +
        "New Testament: transcriptions of the early manuscripts by the Center for New Testament Restoration (greekcntr.org, CC BY-SA 4.0).",
)

private val LATIN_SOURCES = listOf(
    "Latin texts" to "Perseus Digital Library canonical-latinLit (Tufts University), CC BY-SA 4.0.",
    "English translations" to "The English translations in canonical-latinLit (CC BY-SA 4.0), each anchored to the " +
        "Latin passage where it starts.",
    "Manuscript readings" to "The notes of the printed editions in canonical-latinLit (CC BY-SA 4.0).",
)

private val FATHERS_SOURCES = listOf(
    "Latin Fathers" to "Corpus Scriptorum Ecclesiasticorum Latinorum in the digital text of Open Greek and Latin " +
        "(github.com/OpenGreekAndLatin/csel-dev, CC BY-SA 4.0), and Migne's Patrologia Latina in the digital text of " +
        "Corpus Corporum (University of Zurich), as collected in github.com/len-rtz/patristic-sources.",
    "Irenaeus, Against Heresies" to "The old Latin translation, complete, from Migne's Patrologia Graeca 7 (Massuet's text), " +
        "read by machine (github.com/Fabio3rs/BibliothecaPatristica, CC0) and divided into Massuet's chapters and sections. " +
        "Some sections of books 3 to 5 are damaged where the page prints Greek beside the Latin.",
    "Nestorius" to "The Bazaar of Heracleides in Syriac from Bedjan's edition (1910), with the English of Driver and Hodgson " +
        "(1925) as transcribed by Roger Pearse; letters, sermons and fragments in Greek, Latin and Syriac from Loofs, " +
        "Nestoriana (1905). Read by machine from scans at archive.org and corrected. All public domain.",
    "Greek Fathers" to "Patristic Text Archive, Berlin-Brandenburg Academy (github.com/PatristicTextArchive/pta_data, CC BY and " +
        "CC BY-SA 4.0). The rest is Migne's Patrologia Graeca, read by machine and not corrected " +
        "(github.com/clement315/Patrologiae-Graecae-Patris-Migne, MIT): expect a wrong letter every line or two. A few " +
        "works are repeated from the Greek pack (CC BY-SA 4.0) so that their English stands beside them.",
    "English translations" to "Ante-Nicene Fathers, Nicene and Post-Nicene Fathers (both series) and other translations of the " +
        "19th and early 20th centuries (public domain), from the River Study Tools Church Fathers database " +
        "(github.com/riverstudytools/fathers-lookup). They are lined up with the original by chapter and section " +
        "numbers where both have them, and by length where they do not.",
    "Manuscript readings" to "The notes of the editions in the Corpus Scriptorum Ecclesiasticorum Latinorum, the Patristic Text Archive and " +
        "First1KGreek, partly read by machine, so some are garbled.",
)

private val WRITERS_SOURCES = listOf(
    "Texts" to "Public domain books from the Christian Classics Ethereal Library (ccel.org), Project Gutenberg and scans on " +
        "archive.org; the edition is named with each text. The scans were read by machine and corrected by rule, so some " +
        "misread words remain. The long s of old French and German books is written s; their spelling is kept.",
    "T. Austin-Sparks" to "Not in the public domain, but shared freely: his publishers claim no copyright and ask that his words " +
        "be passed on unchanged and free of charge, with the statement that closes each of his books here. From archive.org.",
    "Mary E. McDonough" to "God's Plan of Redemption, the American edition of 1920 as given by marymcdonough.ccws.org. Its twelve " +
        "figures are redrawn from the descriptions in the text.",
    "M. E. Barber" to "Poems and letters printed by 1930, collected by the M. E. Barber Project (heritage.asweetsavor.org).",
    "Left out" to "Later reprints whose wording was modernized or that are still under copyright, among them several of Simpson's " +
        "books.",
    "Creeds and confessions" to "From Schaff's Creeds of Christendom, 6th edition 1931, which prints them in their own languages. Where " +
        "it gives an English text, that stands beside the original.",
    "Originals beside English" to "Paired chapter by chapter; inside a chapter, paragraphs are matched by length.",
    "Manuscript readings" to "Thomas à Kempis: what he added, moved and struck out in the manuscript he wrote in 1441, from Pohl's edition (1904). Fénelon's " +
        "Maxims: the wording of the first printing (1697), which he corrected himself in the text shown here, from Chérel's edition (1911). Read by machine, so some are garbled.",
)

private val AQUINAS_SOURCES = listOf(
    "Latin" to "Doctoris angelici divi Thomae Aquinatis opera omnia, ed. S. E. Fretté and P. Maré (Paris: Vivès, 1871–1880), read by " +
        "machine from the scans at archive.org and corrected by rule, so some misread letters remain.",
    "English" to "Summa theologiae (1920) and Summa contra Gentiles (1923–29) by the Fathers of the English Dominican Province; " +
        "Catena aurea, Oxford 1841–45; from github.com/pantaleonfassbender-coder/Aquinas-summa, " +
        "github.com/ajmc/aquinas-summa-contra-gentiles (corrected by Andrew McAlorum, CC BY 4.0) and github.com/Geremia/AquinasOperaOmnia.",
    "Left out" to "Works of the edition that are not his, and what others added to his unfinished works. Most translations of his other " +
        "works are still under copyright.",
    "Manuscript readings" to "The notes of the Leonine edition (1882–1918), read by machine, so some are garbled. Its later volumes are not included.",
)

private val PREACHERS_SOURCES = listOf(
    "Texts" to "Public domain books from the Christian Classics Ethereal Library (ccel.org), Project Gutenberg and scans on " +
        "archive.org; the edition is named with each text.",
)

private val REFORMERS_SOURCES = listOf(
    "Texts" to "Public domain books from the Christian Classics Ethereal Library (ccel.org), Project Gutenberg and scans on " +
        "archive.org; the edition is named with each text. The Latin and the older French come from scans read by machine and " +
        "corrected by rule, so some misread words remain.",
    "Originals beside English" to "Calvin's Latin and French Institutes stand beside Beveridge's English section by section, his Latin commentaries " +
        "beside the Calvin Translation Society's, and the Augsburg Confession's Latin and German beside its English. The Latin commentaries are " +
        "from Tholuck's New Testament (1833-1834) and the Calvini opera (Brunswick 1882-1891).",
    "Bibles" to "Luther's in modern spelling from github.com/scrollmapper/bible_databases; Tyndale's in his own from github.com/gratis-bible/bible.",
    "Left out" to "Later translations still under copyright, and modern introductions printed with older texts.",
    "Manuscript readings" to "Luther: differences between the early printings, from the notes of the Weimar edition. Calvin's French Institutes: the " +
        "earlier printings and the Latin, from the Calvini opera, vols. 3–4. Augsburg Confession: Tschackert's edition (1901). Melanchthon's Loci: " +
        "Plitt and Kolde's. All read by machine, so many are garbled.",
)

private val ORTHODOX_SOURCES = listOf(
    "Greek" to "Migne's Patrologia Graeca, volumes 99 to 160, as read by machine in github.com/Fabio3rs/BibliothecaPatristica (CC0) and corrected " +
        "by rule, so some misread words remain.",
    "Russian" to "Books at archive.org and at azbyka.ru, named with each text. Nil Sorsky is from the edition of 1912, Tikhon's On True " +
        "Christianity from that of 1889.",
    "Left out" to "Tikhon's other works, which could only be found rewritten in modern Russian.",
    "English" to "Only two could be found that are free: Blackmore's translation of Philaret's catechism (1845) and Goulaeff's of My Life in Christ (1897).",
)

private val PURITANS_SOURCES = listOf(
    "Texts" to "Public domain books from the Christian Classics Ethereal Library (ccel.org) and Project Gutenberg, among them George " +
        "Offor's edition of Bunyan's works; the edition is named with each text.",
    "Originals" to "Scans on archive.org read by machine and corrected by rule, so some misread words remain.",
    "Manuscript readings" to "Pascal's Pensées: what he crossed out and changed in the manuscript, from Brunschvicg's edition (1904), read by machine, so some " +
        "are garbled.",
)

private val EVANGELISTS_SOURCES = listOf(
    "Texts" to "Public domain books from the Christian Classics Ethereal Library (ccel.org) and Project Gutenberg; the edition is named " +
        "with each text.",
    "Originals" to "Scans on archive.org read by machine and corrected by rule, so some misread words remain.",
)

private val MEDIEVAL_SOURCES = listOf(
    "Texts" to "The Latin Library (thelatinlibrary.com, from github.com/cltk/lat_text_latin_library), the Christian Classics Ethereal Library " +
        "(ccel.org) and Project Gutenberg; the edition is named with each text. Translations printed by 1930.",
    "Originals" to "Scans on archive.org read by machine and corrected by rule, so some misread words remain. The Latin of Anselm, Bernard and Hugh is Migne's, partly from github.com/Fabio3rs/BibliothecaPatristica.",
    "Wycliffe and Hus" to "Wycliffe's Latin from Lechler's Trialogus (1869) and the Wyclif Society's editions (1886-1892); Hus's Czech from " +
        "Erben's edition (1865-1868).",
    "Wycliffe's Bible" to "The later version, about 1395, from github.com/scrollmapper/bible_databases (public domain).",
    "Manuscript readings" to "Read by machine from the Wyclif Society's editions, Lechler's Trialogus (1869) and the Quaracchi edition of " +
        "Bonaventure, and from the notes of Gerberon's Anselm (Migne, PL 158), Silverio's Teresa (1915–1919), " +
        "Gerardo's John of the Cross (1912–1914) and Misciattelli's Catherine, so some are garbled.",
)

private val WORLD_SOURCES = listOf(
    "Qur'an" to "Arabic text of the Tanzil Project (tanzil.net, CC BY 3.0, unmodified) with the public-domain English " +
        "of Pickthall, Yusuf Ali (1934), Palmer, Rodwell and Sale, from github.com/fawazahmed0/quran-api.",
    "Hadith" to "Arabic and English of Bukhari, Muslim, Abu Dawud, Tirmidhi, Nasa'i, Ibn Majah, the Muwatta and three " +
        "forty-hadith collections, from github.com/fawazahmed0/hadith-api (sunnah.com texts).",
    "Latter-day Saint scriptures" to "Book of Mormon, Doctrine and Covenants and Pearl of Great Price, from " +
        "github.com/bcbooks/scriptures-json (public domain text, without the copyrighted introductions). Beside it, the Book of " +
        "Mormon's first edition (1830) and the printer's manuscript (1829-30) as its scribes left it, transcribed by Latter-day " +
        "Saint Restoration Documents (github.com/lds-restoration-documents, MIT) with AI from photographs of the pages; not fully proofread.",
    "Buddhism" to "The Pali Canon (Mahāsaṅgīti edition) with the English of Bhikkhu Sujato and Bhikkhu Brahmali, and the " +
        "Chinese Āgamas, from SuttaCentral's bilara-data (CC0).",
    "Hinduism" to "Rigveda from VedaWeb (University of Cologne; Sanskrit CC BY 4.0, Griffith and Müller public domain). " +
        "Bhagavad Gita, Valmiki Ramayana, Mahabharata (critical edition), Atharvaveda, Yajurveda, Samaveda (Griffith) and " +
        "Ramcharitmanas from DharmicData (github.com/bhavykhatri/DharmicData, Open Database License).",
    "Sikhism" to "Guru Granth Sahib, Dasam Granth, Sarbloh Granth, Bhai Gurdas and Bhai Nand Lal from the Shabad OS " +
        "database (github.com/shabados/shabados, MIT), with the English translations it carries.",
    "Chinese classics" to "Analects in Chinese and English from James Legge's Chinese Classics (Project Gutenberg, public " +
        "domain); Mencius, the Great Learning, the Doctrine of the Mean and the Book of Odes from chinese-poetry (MIT); " +
        "the Daodejing from openbilly/daodejing_json with Legge's English (Project Gutenberg).",
    "Original scripts" to "Pali in Brahmi, Sinhala and Devanagari, and the Avesta in Avestan script, are generated in the app " +
        "from the romanized texts (fonts: Noto Sans Brahmi and Noto Sans Avestan, SIL OFL). AI translation always works from the romanized text.",
    "Manuscript readings" to "Pali Canon and Chinese Āgamas: the variant notes of SuttaCentral (CC0). Qur'an: the readings of six other " +
        "transmitters (github.com/quran-ws/quran-text, CC BY 4.0). Book of Mormon: the manuscript of 1829 and the edition of 1830 compared with today's text. " +
        "Mahabharata, Gita and Ramayana: the critical editions of Pune and Baroda, and the " +
        "Paippalada Atharvaveda (CC BY-NC-SA 4.0), all from GRETIL.",
)
