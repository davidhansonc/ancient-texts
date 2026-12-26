"""Which English translation in fathers.sqlite belongs to which work: {work key without "fathers.": "volume:slug ..."}.

Several names for one work are its books in order.
"""


def _table(prefix, rows):
    out = {}
    for line in rows.strip().splitlines():
        key, *names = line.split()
        volume, full = "", []
        for name in names:                              # a volume named once holds for the names after it
            volume, slug = name.split(":") if ":" in name else (volume, name)
            full.append(f"{volume}:{slug}")
        out[prefix + key] = full
    return out


ENGLISH = {
    **_table("fathers.", """
irenaeus.adversus-haereses anf01:against-heresies
greek.athanasius-contra-arianos npnf204:against-the-arians-orationes-contra-arianos-iv
greek.basil-epistulae npnf208:the-letters
greek.theodoret-historia-ecclesiastica npnf203:ecclesiastical-history-of-theodoret
"""),
    **_table("fathers.pta.", """
pta0022.pta001 npnf204:against-the-heathen-contra-gentes
pta0022.pta002 npnf204:the-incarnation-of-the-word
pta0022.pta003 npnf204:defence-of-the-nicene-definition-de-decretis
pta0022.pta004 npnf204:defence-of-dionysius-de-sententia-dionysii
pta0022.pta010 npnf204:apology-to-the-emperor-apologia-ad-constantium
pta0022.pta014 npnf204:synodal-letter-to-the-bishops-of-africa-ad-afros-epistola-synodica
pta0022.pta015 npnf204:synodal-letter-to-the-people-of-antioch-tomus-ad-antiochenos
"""),
    **_table("fathers.csel.", """
stoa0034.stoa001 anf06:the-seven-books-of-arnobius-against-the-heathen-adversus-gentes
stoa0040.stoa001 npnf101:the-confessions
stoa0040.stoa003 npnf102:city-of-god
stoa0040.stoa006 npnf103:a-treatise-on-faith-and-the-creed
stoa0040.stoa021 npnf105:a-treatise-against-two-letters-of-the-pelagians
stoa0040.stoa021a npnf104:against-the-epistle-of-manichaeus-called-fundamental
stoa0040.stoa024 npnf104:reply-to-faustus-the-manichaean
stoa0040.stoa024b npnf104:acts-or-disputation-against-fortunatus-the-manichaean
stoa0040.stoa027 npnf104:answer-to-the-letters-of-petilian-the-donatist
stoa0040.stoa029 npnf103:against-lying
stoa0040.stoa033 npnf105:a-treatise-on-the-soul-and-its-origin
stoa0040.stoa033a npnf104:on-baptism-against-the-donatists
stoa0040.stoa035 npnf103:on-the-good-of-marriage
stoa0040.stoa035a npnf103:on-the-good-of-widowhood
stoa0040.stoa037 npnf106:the-harmony-of-the-gospels
stoa0040.stoa037a npnf103:on-continence
stoa0040.stoa037c npnf103:on-care-to-be-had-for-the-dead
stoa0040.stoa040 npnf104:on-two-souls-against-the-manichaeans
stoa0040.stoa044 npnf105:a-work-on-the-proceedings-of-pelagius
stoa0040.stoa050 npnf103:on-lying
stoa0040.stoa053 npnf104:concerning-the-nature-of-good-against-the-manichaeans
stoa0040.stoa055 npnf103:of-the-work-of-monks
stoa0040.stoa056a npnf105:on-marriage-and-concupiscence
stoa0040.stoa056b npnf103:on-patience
stoa0040.stoa057 npnf105:a-treatise-on-the-merits-and-forgiveness-of-sins-and-on-the-baptism-of-infants
stoa0040.stoa057a npnf105:a-treatise-concerning-man-s-perfection-in-righteousness
stoa0040.stoa060 npnf103:of-holy-virginity
stoa0040.stoa064 npnf103:on-the-profit-of-believing
stoa0076c.stoa001 npnf211:conferences
stoa0076c.stoa002 npnf211:institutes
stoa0076c.stoa003 npnf211:on-the-incarnation-of-the-lord
stoa0096.stoa003 anf04:the-instructions-of-commodianus
stoa0104p.stoa001 anf05:anonymous-treatise-against-the-heretic-novatian
stoa0104p.stoa005 anf05:of-the-discipline-and-advantage-of-chastity
stoa0104p.stoa007 anf05:on-the-glory-of-martyrdom
stoa0104p.stoa010 anf05:anonymous-treatise-on-re-baptism
stoa0104p.stoa013 anf05:on-the-public-shows
stoa0104a.stoa001 anf05:the-epistles-of-cyprian#1
stoa0104a.stoa012 anf05:the-epistles-of-cyprian
stoa0104a.stoa003 anf05:on-the-advantage-of-patience
stoa0104a.stoa004 anf05:on-the-dress-of-virgins
stoa0104a.stoa005 anf05:exhortation-to-martyrdom-addressed-to-fortunatus
stoa0104a.stoa006 anf05:on-the-vanity-of-idols-showing-that-the-idols-are-not-gods-and-that-god-is-one-and-that-through-christ-salvation-is-given-to-believers
stoa0104a.stoa007 anf05:on-the-lapsed
stoa0104a.stoa008 anf05:on-the-mortality
stoa0104a.stoa009 anf05:on-works-and-alms
stoa0104a.stoa011 anf05:on-jealousy-and-envy
stoa0104a.stoa013 anf05:the-seventh-council-of-carthage-under-cyprian-concerning-the-baptism-of-heretics
stoa0104a.stoa014 anf05:three-books-of-testimonies-against-the-jews
stoa0104a.stoa015 anf05:on-the-lord-s-prayer
stoa0171.stoa002 anf07:of-the-manner-in-which-the-persecutors-died
stoa0171.stoa006 anf07:a-treatise-on-the-anger-of-god-addressed-to-donatus
stoa0171.stoa007 anf07:on-the-workmanship-of-god-or-the-formation-of-man
stoa0171.stoa008 anf07:the-epitome-of-the-divine-institutes
stoa0171.stoa009 anf07:the-divine-institutes
stoa0215a.stoa001 pearse20:against-the-donatists
stoa0233d.stoa001 anf05:the-life-and-passion-of-cyprian-bishop-and-martyr-by-pontius-the-deacon
stoa0270.stoa001 npnf211:the-sacred-history-of-sulpitius-severus
stoa0270.stoa002 npnf211:on-the-life-of-st-martin
stoa0270.stoa003 npnf211:dialogues-of-sulpitius-severus
stoa0270.stoa005 npnf211:the-letters-of-sulpitius-severus
stoa0276.stoa003 anf03:appendix-against-all-heresies
stoa0276.stoa006 anf04:a-strain-of-jonah-the-prophet
stoa0276.stoa010 anf04:a-strain-of-sodom
stoa0292e.stoa001 anf07:commentary-on-the-apocalypse-of-the-blessed-john
stoa0292e.stoa002 anf07:on-the-creation-of-the-world
"""),
    **_table("fathers.pl.", """
origen-latin-versions-de-principiis anf04:origen-de-principiis
cyprian-of-carthage-ad-demetrianum anf05:an-address-to-demetrianus
cyprian-of-carthage-de-unitate-ecclesiae anf05:on-the-unity-of-the-church
hilary-of-poitiers-de-trinitate npnf209:de-trinitate-or-on-the-trinity
hilary-of-poitiers-liber-de-synodis-seu-fide-orientalium npnf209:de-synodis-or-on-the-councils
ambrose-of-milan-de-spiritu-sancto npnf210:on-the-holy-spirit
ambrose-of-milan-de-excessu-fratris-sui-satyrus npnf210:on-the-decease-of-his-brother-satyrus
ambrose-of-milan-de-fide npnf210:exposition-of-the-christian-faith
ambrose-of-milan-de-mysteriis npnf210:on-the-mysteries
ambrose-of-milan-de-officiis-ministrorum npnf210:on-the-duties-of-the-clergy
ambrose-of-milan-de-poenitentia npnf210:concerning-repentance
ambrose-of-milan-de-viduis npnf210:concerning-widows
ambrose-of-milan-de-virginibus npnf210:concerning-virgins
ambrose-of-milan-epistolae-ambrosii pearse19:letters
jerome-epistolae npnf206:the-letters-of-st-jerome
jerome-adversus-jovinianum npnf206:against-jovinianus
jerome-apologia-adversus-libros-rufini npnf203:apology-against-rufinus
jerome-contra-joannem-hierosolymitanum npnf206:to-pammachius-against-john-of-jerusalem
jerome-contra-vigilantium npnf206:against-vigilantius
jerome-de-virginitate-b-mariae npnf206:the-perpetual-virginity-of-blessed-mary
jerome-de-viris-illustribus npnf203:lives-of-illustrious-men
jerome-dialogus-contra-luciferianos npnf206:the-dialogue-against-the-luciferians
jerome-dialogus-contra-pelagianos npnf206:against-the-pelagians
jerome-vita-malchi-monachi-captivi npnf206:the-life-of-malchus-the-captive-monk
jerome-vita-s-hilarionis npnf206:the-life-of-s-hilarion
jerome-vita-s-pauli-primi-eremitae npnf206:the-life-of-paulus-the-first-hermit
augustine-of-hippo-epistolae npnf101:letters-of-st-augustin
augustine-of-hippo-soliloquia npnf107:two-books-of-soliloquies
augustine-of-hippo-moribus npnf104:on-the-morals-of-the-catholic-church on-the-morals-of-the-manichaeans
augustine-of-hippo-de-moribus-ecclesiae npnf104:on-the-morals-of-the-catholic-church on-the-morals-of-the-manichaeans
augustine-of-hippo-de-doctrina-christiana npnf102:on-christian-doctrine
augustine-of-hippo-de-sermone-domini-in-monte npnf106:our-lord-s-sermon-on-the-mount
augustine-of-hippo-in-epistolam-joannis-ad-parthos-tractatus-x npnf107:ten-homilies-on-the-first-epistle-of-john
augustine-of-hippo-in-joannis-evangelium-tractatus-cxxiv npnf107:lectures-or-tractates-on-the-gospel-according-to-st-john
augustine-of-hippo-enarrationes-in-psalmos npnf108:expositions-on-the-book-of-psalms
augustine-of-hippo-sermones npnf106:sermons-on-selected-lessons-of-the-new-testament
augustine-of-hippo-de-catechizandis-rudibus npnf103:on-the-catechising-of-the-uninstructed
augustine-of-hippo-de-fide-rerum-quae-non-videntur npnf103:concerning-faith-of-things-not-seen
augustine-of-hippo-de-fide-spe-et-charitate npnf103:the-enchiridion
augustine-of-hippo-sermo-i-de-symbolo npnf103:on-the-creed
augustine-of-hippo-de-trinitate npnf103:on-the-holy-trinity
augustine-of-hippo-de-correptione-et-gratia npnf105:a-treatise-on-rebuke-and-grace
augustine-of-hippo-de-gratia-et-libero-arbitrio npnf105:a-treatise-on-grace-and-free-will
augustine-of-hippo-de-praedestinatione-sanctorum npnf105:a-treatise-on-the-predestination-of-the-saints
augustine-of-hippo-de-dono-perseverantiae npnf105:a-treatise-on-the-gift-of-perseverance
augustine-of-hippo-epistolae-ad-valentinum npnf105:two-letters-to-valentinus
gregory-the-great-moralia-in-job web01:morals-on-the-book-of-job
gregory-the-great-regula-pastoralis npnf212:pastoral-rule
gennadius-of-marseille-de-scriptoribus-ecclesiasticis npnf203:lives-of-illustrious-men-gennadius
novatian-de-cibis-judaicis anf05:on-the-jewish-meats
novatian-de-trinitate anf05:a-treatise-of-novatian-concerning-the-trinity
rufinus-of-aquileia-apologia-ad-anastasium npnf203:rufinus-apology-in-defence-of-himself
rufinus-of-aquileia-apologia-in-sanctum-hieronymum npnf203:apology-of-rufinus
rufinus-of-aquileia-commentarius-in-symbolum-apostolorum npnf203:a-commentary-on-the-apostles-creed
leo-the-great-epistolae npnf212:letters-of-leo
leo-the-great-sermones npnf212:sermons-of-leo
"""),
    **_table("fathers.pg.", """
athanasius-of-alexandria-pg025-expositio-fidei npnf204:statement-of-faith-expositio-fidei
athanasius-of-alexandria-pg025-in-illud-omnia-mihi-tradita npnf204:on-luke-x-22-illud-omnia-c
athanasius-of-alexandria-pg025-epistola-encyclica npnf204:encyclical-letter-epistola-encyclica
athanasius-of-alexandria-pg025-apologia-contra-arianos npnf204:defence-against-the-arians-apologia-contra-arianos
athanasius-of-alexandria-pg025-ad-episcopos-aegypti-et-libyae npnf204:circular-to-bishops-of-egypt-and-libya-ad-episcopos-aegypti-et-libyae-epistola-encyclica
athanasius-of-alexandria-pg025-apologia-de-fuga npnf204:defence-of-his-flight-apologia-de-fuga
athanasius-of-alexandria-pg025-historia-arianorum npnf204:arian-history-historia-arianorum-ad-monachos
athanasius-of-alexandria-pg026-de-synodis npnf204:on-the-councils-of-ariminum-and-seleucia-de-synodis
athanasius-of-alexandria-pg026-vita-antonii npnf204:life-of-antony-vita-antoni
basil-of-caesarea-pg029-hexaemeron npnf208:the-hexaemeron
basil-of-caesarea-pg032-de-spiritu-sancto npnf208:de-spiritu-sancto
cyril-of-jerusalem-pg033-procatechesis npnf207:procatechesis
cyril-of-jerusalem-pg033-catecheses-i npnf207:catechetical-lectures
gregory-of-nazianzus-pg035-oratio npnf207:orations
gregory-of-nazianzus-pg037-epistolae npnf207:letters-of-gregory-nazianzen
gregory-of-nyssa-pg044-de-hominis-opificio npnf205:on-the-making-of-man
gregory-of-nyssa-pg045-oratio-catechetica npnf205:the-great-catechism
gregory-of-nyssa-pg045-ad-ablabium-quod-non-sint-tres-dii npnf205:on-not-three-gods
gregory-of-nyssa-pg045-ad-simplicium-de-fide npnf205:on-the-faith
gregory-of-nyssa-pg045-epistolae-ad-petrum npnf205:letter-to-peter-on-against-eunomius
gregory-of-nyssa-pg045-contra-eunomium npnf205:against-eunomius
gregory-of-nyssa-pg045-contra-eunomium-xiib npnf205:answer-to-eunomius-second-book
gregory-of-nyssa-pg045-adversus-macedonianos npnf205:on-the-holy-spirit
gregory-of-nyssa-pg046-de-anima-et-resurrectione npnf205:on-the-soul-and-the-resurrection
gregory-of-nyssa-pg046-de-infantibus-praemature-abreptis npnf205:on-infants-early-deaths
gregory-of-nyssa-pg046-de-virginitate npnf205:on-virginity
gregory-of-nyssa-pg046-in-diem-luminum npnf205:on-the-baptism-of-christ
gregory-of-nyssa-pg046-in-meletium npnf205:funeral-oration-on-meletius
john-chrysostom-pg047-ad-theodorum-lapsum npnf109:an-exhortation-to-theodore-after-his-fall
john-chrysostom-pg048-ad-viduam-juniorem npnf109:letter-to-a-young-widow
john-chrysostom-pg048-de-sacerdotio npnf109:treatise-concerning-the-christian-priesthood
john-chrysostom-pg049-ad-populum-antiochenum npnf109:homilies-on-the-statues
john-chrysostom-pg049-catechesis-ad-illuminandos npnf109:instructions-to-catechumens
john-chrysostom-pg049-de-diabolo-tentatore npnf109:three-homilies-concerning-the-power-of-demons
john-chrysostom-pg050-in-s-babylam npnf109:homily-on-s-babylas
john-chrysostom-pg050-in-s-ignatium npnf109:homily-on-s-ignatius
john-chrysostom-pg051-in-illud-pater-si-possibile-est npnf109:homily-on-matt-xxvi-39-father-if-it-be-possible
john-chrysostom-pg051-in-paralyticum-demissum-per-tectum npnf109:homily-on-the-paralytic-let-down-through-the-roof
john-chrysostom-pg051-de-profectu-evangelii npnf109:homily-concerning-lowliness-of-mind
john-chrysostom-pg051-de-non-publicandis-fratrum-peccatis npnf109:homily-against-publishing-the-errors-of-the-brethren
john-chrysostom-pg052-quod-nemo-laeditur npnf109:no-one-can-harm-the-man-who-does-not-injure-himself
john-chrysostom-pg052-epistolae-ad-innocentium npnf109:correspondence-of-st-chrysostom-with-the-bishop-of-rome
john-chrysostom-pg057-hom-in-matthaeum npnf110:homilies-on-the-gospel-of-saint-matthew
john-chrysostom-pg059-hom-in-joannem npnf114:homilies-on-the-gospel-of-st-john
john-chrysostom-pg060-hom-in-acta npnf111:homilies-on-the-acts-of-the-apostles
john-chrysostom-pg060-hom-in-romanos npnf111:homilies-on-the-epistle-to-the-romans
john-chrysostom-pg061-hom-in-1-cor npnf112:homilies-on-first-corinthians
john-chrysostom-pg061-hom-in-2-cor npnf112:homilies-on-second-corinthians
john-chrysostom-pg061-commentarius-in-galatas npnf113:commentary-on-galatians
john-chrysostom-pg062-hom-in-ephesios npnf113:homilies-on-ephesians
john-chrysostom-pg062-hom-in-philippenses npnf113:homilies-on-philippians
john-chrysostom-pg062-hom-in-colossenses npnf113:homilies-on-colossians
john-chrysostom-pg062-hom-in-1-thess npnf113:homilies-on-first-thessalonians
john-chrysostom-pg062-hom-in-2-thess npnf113:homilies-on-2-thessalonians
john-chrysostom-pg062-hom-in-1-tim npnf113:homilies-on-1-timothy
john-chrysostom-pg062-hom-in-2-tim npnf113:homilies-on-2-timothy
john-chrysostom-pg062-hom-in-titum npnf113:homilies-on-titus
john-chrysostom-pg062-hom-in-philemonem npnf113:homilies-on-philemon
john-chrysostom-pg063-hom-in-hebraeos npnf114:homilies-on-the-epistle-to-the-hebrews
cyril-of-alexandria-pg073-in-joannem pearse17:commentary-on-john
theodoret-of-cyrus-pg083-eranistes npnf203:dialogues-eranistes
theodoret-of-cyrus-pg083-epistolae npnf203:letters-of-theodoret
john-of-damascus-pg094-fons-scientiae-3-expositio-fidei npnf209:exposition-of-the-orthodox-faith
"""),
}
del ENGLISH["fathers.pl.augustine-of-hippo-moribus"]

# Translations that number their chapters otherwise than the original's edition.
SCHEMES = {
    "anf05:the-epistles-of-cyprian": "oxford",
    "npnf106:sermons-on-selected-lessons-of-the-new-testament": "ben",
    "npnf108:expositions-on-the-book-of-psalms": "lxx",
    "anf02:visions": 0, "anf02:commandments": 5, "anf02:similitudes": 17,       # the Shepherd's 27 parts, counted through
}

# Works whose chapters the translators divided otherwise: lined up by length alone.
UNNUMBERED = {"fathers.csel.stoa0171.stoa008"}

# Later translations still possibly in copyright, and second copies of a translation given beside its original.
ENGLISH_SKIP = {"pearse05", "pearse08", "pearse10", "archive01", "npnf210:letters-of-ambrose"}

ENGLISH_AUTHORS = {
    "Irenæus": "Irenaeus of Lyons", "Athanasius": "Athanasius of Alexandria", "Augustine": "Augustine of Hippo",
    "Basil": "Basil of Caesarea", "Ambrose": "Ambrose of Milan", "Ephraim the Syrian": "Ephrem the Syrian",
    "Gregory Nazianzen": "Gregory of Nazianzus", "Hippolytus": "Hippolytus of Rome", "Rufinus": "Rufinus of Aquileia",
    "Sulpitius Severus": "Sulpicius Severus", "Theodoret": "Theodoret of Cyrus", "Pseudo-Cyprian": "Cyprian of Carthage (attributed)",
    "Pseudo-Tertullian": "Tertullian (attributed)", "Pseudo-Clement": "Clement of Rome (attributed)",
    "Pseudo-Hippolytus": "Hippolytus of Rome (attributed)", "Pseudo-Irenaeus": "Irenaeus of Lyons (attributed)",
    "Pseudo-Gregory Thaumaturgus": "Gregory Thaumaturgus (attributed)", "Pseudo-Isidore": "False Decretals (Pseudo-Isidore)",
    "Ignatius": "Ignatius of Antioch", "Polycarp": "Polycarp of Smyrna", "Theophilus": "Theophilus of Antioch",
    "Melito": "Melito of Sardis", "Papias": "Papias of Hierapolis", "Methodius": "Methodius of Olympus",
    "Bardesanes": "Bardaisan", "Mathetes": "Epistle to Diognetus", "Anonymous": "Anonymous and apocryphal",
}


def _borrowed(rows):
    out = []
    for line in rows.strip().splitlines():
        key, author, title, parts, *names = (x.strip() for x in line.split("|"))
        works = []
        for part in parts.split():
            urn, _, number = part.partition("=")
            works.append((urn, int(number) if number else None, f"Book {number}" if number else ""))
        out.append((key, author, title, works))
        for name in names:
            ENGLISH.update(_table("fathers.edited.", f"{key} {name}"))
    return out


# Works that another pack has in an edited text, repeated here so that their English stands beside them: the Greek pack's
# (tlg) and the Latin pack's (stoa). key | author | title | urn=book number ... | English, as in ENGLISH.
BORROWED = [
    ("athanasius-contra-arianos", "Athanasius of Alexandria", "Orationes contra Arianos",
     [("tlg2035.tlg130", 1, "Oratio 1"), ("tlg2035.tlg131", 2, "Oratio 2"), ("tlg2035.tlg132", 3, "Oratio 3"), ("tlg2035.tlg117", 4, "Oratio 4")]),
    ("basil-epistulae", "Basil of Caesarea", "Epistulae", [("tlg2040.tlg004", None, "")]),
    ("theodoret-historia-ecclesiastica", "Theodoret of Cyrus", "Historia ecclesiastica", [("tlg4089.tlg003", None, "")]),
    *_borrowed("""
clement-of-rome-ad-corinthios | Clement of Rome | Epistula I ad Corinthios (First Epistle) | tlg1271.tlg001 | anf09:the-first-epistle-of-clement-to-the-corinthians
clement-of-rome-ad-corinthios-ii | Clement of Rome | Epistula II ad Corinthios (Second Epistle) | tlg1271.tlg002 | anf09:the-second-epistle-of-clement
clement-of-rome-homiliae | Clement of Rome (attributed) | Homiliae Clementinae (Clementine Homilies) | tlg1271.tlg006 | anf08:the-clementine-homilies
clement-of-rome-ad-jacobum | Clement of Rome (attributed) | Epistula Clementis ad Jacobum (Clement to James) | tlg1271.tlg005 | anf08:epistle-of-clement-to-james
clement-of-rome-petri-ad-jacobum | Clement of Rome (attributed) | Epistula Petri ad Jacobum (Peter to James) | tlg1271.tlg003 | anf08:epistle-of-peter-to-james
didache | Anonymous and apocryphal | Didache (Teaching of the Twelve Apostles) | tlg1311.tlg001 | anf07:the-teaching-of-the-twelve-apostles
barnabas-epistula | Barnabas | Epistula Barnabae (Epistle of Barnabas) | tlg1216.tlg001 | anf01:the-epistle-of-barnabas
hermas-pastor | Hermas | Pastor (The Shepherd) | tlg1419.tlg001 | anf02:visions commandments similitudes
ignatius-epistulae | Ignatius of Antioch | Epistulae VII (Seven Epistles) | tlg1443.tlg001 | anf01:epistle-to-the-ephesians-shorter-and-longer-versions@short epistle-to-the-magnesians-shorter-and-longer-versions@short epistle-to-the-trallians-shorter-and-longer-versions@short epistle-to-the-romans-shorter-and-longer-versions@short epistle-to-the-philadelphians-shorter-and-longer-versions@short epistle-to-the-smyrnaeans-shorter-and-longer-versions@short epistle-to-polycarp-shorter-and-longer-versions@short
polycarp-ad-philippenses | Polycarp of Smyrna | Epistula ad Philippenses | tlg1622.tlg001 | anf01:epistle-to-the-philippians
polycarp-martyrium | Polycarp of Smyrna | Martyrium Polycarpi (Martyrdom of Polycarp) | tlg1484.tlg001 | anf01:the-martyrdom-of-polycarp
diognetus | Epistle to Diognetus | Epistula ad Diognetum | tlg0646.tlg004 | anf01:epistle-to-diognetus
justin-apologia-i | Justin Martyr | Apologia I (First Apology) | tlg0645.tlg001 | anf01:the-first-apology
justin-apologia-ii | Justin Martyr | Apologia II (Second Apology) | tlg0645.tlg002 | anf01:the-second-apology
justin-dialogus | Justin Martyr | Dialogus cum Tryphone (Dialogue with Trypho) | tlg0645.tlg003 | anf01:dialogue-with-trypho
tatian-ad-graecos | Tatian | Oratio ad Graecos (Address to the Greeks) | tlg1766.tlg001 | anf02:address-to-the-greeks
athenagoras-legatio | Athenagoras | Legatio pro Christianis (Plea for the Christians) | tlg1205.tlg001 | anf02:a-plea-for-the-christians
athenagoras-de-resurrectione | Athenagoras | De resurrectione | tlg1205.tlg002 | anf02:the-resurrection-of-the-dead
theophilus-ad-autolycum | Theophilus of Antioch | Ad Autolycum | tlg1725.tlg001 | anf02:theophilus-to-autolycus
clement-protrepticus | Clement of Alexandria | Protrepticus (Exhortation to the Heathen) | tlg0555.tlg001 | anf02:exhortation-to-the-heathen
clement-paedagogus | Clement of Alexandria | Paedagogus (The Instructor) | tlg0555.tlg002 | anf02:the-instructor
clement-stromata | Clement of Alexandria | Stromata | tlg0555.tlg004 | anf02:the-stromata-or-miscellanies
clement-quis-dives | Clement of Alexandria | Quis dives salvetur (Who Is the Rich Man That Shall Be Saved?) | tlg0555.tlg006 | anf02:who-is-the-rich-man-that-shall-be-saved
clement-eclogae | Clement of Alexandria | Eclogae propheticae | tlg0555.tlg005 | anf08:prophetic-eclogues-eclogae-propheticae
hippolytus-refutatio | Hippolytus of Rome | Refutatio omnium haeresium (Refutation of All Heresies) | tlg2115.tlg060 | anf05:the-refutation-of-all-heresies
origen-contra-celsum | Origen | Contra Celsum (Against Celsus) | tlg2042.tlg001 | anf04:origen-against-celsus
origen-in-joannem | Origen | Commentarii in Joannem (Commentary on John) | tlg2042.tlg005 tlg2042.tlg079 | anf09:origen-s-commentary-on-the-gospel-of-john
origen-in-matthaeum | Origen | Commentarii in Matthaeum (Commentary on Matthew) | tlg2042.tlg029 tlg2042.tlg030 | anf09:origen-s-commentary-on-matthew
origen-philocalia | Origen | Philocalia | tlg2042.tlg019 | pearse12:philocalia
origen-ad-africanum | Origen | Epistula ad Africanum | tlg2042.tlg045 | anf04:a-letter-from-origen-to-africanus
methodius-symposium | Methodius of Olympus | Symposium (Banquet of the Ten Virgins) | tlg2959.tlg001 | anf06:the-banquet-of-the-ten-virgins-or-concerning-chastity
methodius-de-libero-arbitrio | Methodius of Olympus | De libero arbitrio (Concerning Free Will) | tlg2959.tlg002 | anf06:concerning-free-will
eusebius-historia-ecclesiastica | Eusebius of Caesarea | Historia ecclesiastica (Church History) | tlg2018.tlg002 | npnf201:church-history
eusebius-praeparatio | Eusebius of Caesarea | Praeparatio evangelica | tlg2018.tlg001 | pearse14:praeparatio-evangelica
eusebius-demonstratio | Eusebius of Caesarea | Demonstratio evangelica | tlg2018.tlg005 | pearse13:demonstratio-evangelica
eusebius-vita-constantini | Eusebius of Caesarea | Vita Constantini (Life of Constantine) | tlg2018.tlg020 | npnf201:life-of-constantine
eusebius-laus-constantini | Eusebius of Caesarea | De laudibus Constantini (Oration in Praise of Constantine) | tlg2018.tlg022 | npnf201:oration-in-praise-of-constantine
eusebius-martyres-palaestinae | Eusebius of Caesarea | De martyribus Palaestinae (Martyrs of Palestine) | tlg2018.tlg003 | npnf201:the-martyrs-of-palestine
constantine-ad-sanctos | Constantine | Oratio ad coetum sanctorum (Oration to the Assembly of the Saints) | tlg2018.tlg021 | npnf201:oration-of-constantine
socrates-historia-ecclesiastica | Socrates Scholasticus | Historia ecclesiastica | tlg2057.tlg002 | npnf202:ecclesiastical-history-of-socrates
sozomen-historia-ecclesiastica | Sozomen | Historia ecclesiastica | tlg2048.tlg001 | npnf202:ecclesiastical-history-of-sozomen
testamentum-abrahae | Anonymous and apocryphal | Testamentum Abrahae (Testament of Abraham) | tlg1701.tlg001=1 tlg1701.tlg002=2 | anf09:the-testament-of-abraham
minucius-octavius | Minucius Felix | Octavius | stoa0203.stoa001 | anf04:the-octavius-of-minucius-felix
tertullian-ad-martyras | Tertullian | Ad martyras | stoa0275.stoa001 | anf03:ad-martyras
tertullian-ad-nationes | Tertullian | Ad nationes | stoa0275.stoa002 | anf03:ad-nationes
tertullian-ad-scapulam | Tertullian | Ad Scapulam | stoa0275.stoa003 | anf03:to-scapula
tertullian-adversus-hermogenem | Tertullian | Adversus Hermogenem | stoa0275.stoa004 | anf03:against-hermogenes
tertullian-adversus-judaeos | Tertullian | Adversus Judaeos | stoa0275.stoa005 | anf03:an-answer-to-the-jews
tertullian-adversus-marcionem | Tertullian | Adversus Marcionem | stoa0275.stoa006 | anf03:the-five-books-against-marcion
tertullian-adversus-praxean | Tertullian | Adversus Praxean | stoa0275.stoa007 | anf03:against-praxeas
tertullian-adversus-valentinianos | Tertullian | Adversus Valentinianos | stoa0275.stoa008 | anf03:against-the-valentinians
tertullian-apologeticum | Tertullian | Apologeticum (Apology) | stoa0275.stoa009 | anf03:apology
tertullian-de-anima | Tertullian | De anima (On the Soul) | stoa0275.stoa010 | anf03:a-treatise-on-the-soul
tertullian-de-baptismo | Tertullian | De baptismo | stoa0275.stoa011 | anf03:on-baptism
tertullian-de-carne-christi | Tertullian | De carne Christi | stoa0275.stoa012 | anf03:on-the-flesh-of-christ
tertullian-de-resurrectione | Tertullian | De carnis resurrectione | stoa0275.stoa026 | anf03:on-the-resurrection-of-the-flesh
tertullian-de-corona | Tertullian | De corona | stoa0275.stoa013 | anf03:the-chaplet-or-de-corona
tertullian-de-cultu-feminarum | Tertullian | De cultu feminarum | stoa0275.stoa014 | anf04:on-the-apparel-of-women
tertullian-de-exhortatione-castitatis | Tertullian | De exhortatione castitatis | stoa0275.stoa015 | anf04:on-exhortation-to-chastity
tertullian-de-fuga | Tertullian | De fuga in persecutione | stoa0275.stoa016 | anf04:de-fuga-in-persecutione
tertullian-de-idolatria | Tertullian | De idololatria | stoa0275.stoa017 | anf03:on-idolatry
tertullian-de-ieiunio | Tertullian | De ieiunio | stoa0275.stoa018 | anf04:on-fasting
tertullian-de-monogamia | Tertullian | De monogamia | stoa0275.stoa019 | anf04:on-monogamy
tertullian-de-oratione | Tertullian | De oratione | stoa0275.stoa020 | anf03:on-prayer
tertullian-de-paenitentia | Tertullian | De paenitentia | stoa0275.stoa021 | anf03:on-repentance
tertullian-de-pallio | Tertullian | De pallio | stoa0275.stoa022 | anf04:on-the-pallium
tertullian-de-patientia | Tertullian | De patientia | stoa0275.stoa023 | anf03:on-patience
tertullian-de-praescriptione | Tertullian | De praescriptione haereticorum | stoa0275.stoa024 | anf03:the-prescription-against-heretics
tertullian-de-pudicitia | Tertullian | De pudicitia | stoa0275.stoa025 | anf04:on-modesty
tertullian-de-spectaculis | Tertullian | De spectaculis | stoa0275.stoa027 | anf03:the-shows-or-de-spectaculis
tertullian-de-testimonio-animae | Tertullian | De testimonio animae | stoa0275.stoa028 | anf03:the-soul-s-testimony
tertullian-de-virginibus-velandis | Tertullian | De virginibus velandis | stoa0275.stoa029 | anf04:on-the-veiling-of-virgins
tertullian-scorpiace | Tertullian | Scorpiace | stoa0275.stoa030 | anf03:scorpiace
tertullian-ad-uxorem | Tertullian | Ad uxorem | stoa0276.stoa002 | anf04:to-his-wife
"""),
]

# Homilies missing from a Migne series because the Greek pack has them in an edited text.
FILL = {"fathers.pg.gregory-of-nazianzus-pg035-oratio": [
    (f"tlg2022.tlg{n:03}", i, f"Oratio {i}") for n, i in ((7, 27), (8, 28), (9, 29), (10, 30), (11, 31))]}
