"""Names, choices between duplicate sources, and which English translation belongs to which work."""
import re

# Corpus Corporum folders. Those left out (Macrobius, Benedict's commentators...) are not Fathers.
LATIN_AUTHORS = {
    "CF008": "Sidonius Apollinaris", "CF009": "Origen (Latin versions)", "CF010": "Cyprian of Carthage",
    "CF012": "Hilary of Poitiers", "CF016": "Ambrose of Milan", "CF020": "Jerome", "CF021": "Augustine of Hippo",
    "CF024": "Boethius", "CF025": "Gregory the Great", "CF026": "Isidore of Seville", "CF031": "Marius Victorinus",
    "CF033": "Benedict of Nursia", "CF036": "Fulgentius of Ruspe", "CF037": "Gennadius of Marseille",
    "CF038": "Novatian", "CF039": "Quodvultdeus", "CF040": "Rufinus of Aquileia", "CF051": "Leo the Great",
    "CF052": "Prosper of Aquitaine", "CF041": "Cassiodorus", "CF013": "Athanasius of Alexandria",
    "CF014": "Basil of Caesarea", "CF017": "Didymus the Blind", "CF053": "Ephrem the Syrian",
    "CF035": "Dionysius of Alexandria", "CF022": "Cyril of Alexandria", "CF047": "Gregory of Nyssa",
}

# Files that are editors' notices, the Vulgate itself, or works taken from the Vienna edition or the Latin pack.
LATIN_SKIP = re.compile(
    r"Notitia|Prolegomena|Tabulae|Admonitio-in-sequens|De-sequentibus|De-subsequenti|Dictum-Rheticii"
    r"|0(28|29)_Hieronymus.*_(Liber|Libri|Canticum|Actus|Apocalypsis|Epistola|Evangelium)"
    r"|165_Hieronymus|003_Hieronymus|022_Augustinus|006_Augustinus|101_Augustinus|123_Augustinus|195_Augustinus"
    r"|031_Augustinus.*Confessiones|De-civitate-Dei|Annotationes-in-Job|042_Augustinus.*(Contra-Adimantum|Contra-Faustum"
    r"|Contra-epistolam-Manichaei|Contra-Fortunatum|De-actis-cum-Felice|De-duabus-animabus|De-utilitate-credendi)"
    r"|043_Augustinus|040_Augustinus.*De-agone|034_Augustinus.*(imperfectus|Speculum)"
    r"|044_Augustinus.*(De-anima-et|De-gratia-Christi|Notitia|Epistola-CCVII)|Rescriptum"
    r"|009_Hieronymus|073_Hieronymus"
    r"|014_Ambrosius.*(benedictionibus|Enarrationes|Hexaemeron)|015_Ambrosius.*(Lucam|psalmum)"
    r"|00[34]_Cyprianus.*(Epistola|Testimonia|exhortatione|idolorum|laude|spectaculis)"
    r"|010_Hilarius.*(secundus|Fragmenta)|064_Boetius_De-Trinitate|064_Boetius_Confessio|dlt0000(38|41|43|46|48)|064_Aristoteles"
    r"|045_Prosper|044_Prosper|027_Prosper|CF018|021_Hieronymus")

LATIN_MERGE = {
    "Sermones": ["038_Augustinus-Hipponensis_Sermones-de-Scripturis", "038_Augustinus-Hipponensis_Sermones-de-tempore",
                 "038_Augustinus-Hipponensis_Sermones-de-Sanctis", "039_Augustinus-Hipponensis_Sermones-de-diversis"],
    "Enarrationes in Psalmos": ["036_Augustinus-Hipponensis_Enarrationes-in-Psalmos-1",
                                "037_Augustinus-Hipponensis_Enarrationes-in-Psalmos-2"],
    "Moralia in Job": ["075_Gregorius-I_Moralia", "076_Gregorius-I_Moralia-II"],
    "Epistolae (Ambrosii)": ["016_Ambrosius-Mediolanensis_Epistolarum-classis-I",
                             "016_Ambrosius-Mediolanensis_Epistolarum-classis-II"],
}

# Vienna edition (CSEL): {author as catalogued there: name used here}; None leaves the author out.
CSEL_AUTHORS = {
    "Ambrose, Saint, Bishop of Milan": "Ambrose of Milan", "Augustine": "Augustine of Hippo",
    "Jerome, Saint": "Jerome", "Josephus": None, "Boethius": None, "Anonymous": "Pilgrims to the Holy Land",
    "Anonymous pilgrim of Piacenza": "Pilgrims to the Holy Land", "Itinera Hierosolymitana / Egragia": "Pilgrims to the Holy Land",
    "Theodosius": "Pilgrims to the Holy Land", "Petrus Diaconus, of Monte Cassino": "Pilgrims to the Holy Land",
    "Pseudo-Eucherius": "Pilgrims to the Holy Land", "Adamnan, Saint": "Pilgrims to the Holy Land",
    "Bede the Venerable": "Pilgrims to the Holy Land", "Cassian, John": "John Cassian",
    "Catholic Church. Pope": "Collectio Avellana", "Cyprian Saint, Bishop of Carthage": "Cyprian of Carthage",
    "Pseudo-Cyprian": "Cyprian of Carthage (attributed)", "Hilary, Saint, Bishop of Poitiers": "Hilary of Poitiers",
    "Pseudo-Hilarius": "Hilary of Poitiers (attributed)", "Hilary, Saint, Archbishop of Arles": "Hilary of Arles",
    "Severus, Sulpicius": "Sulpicius Severus", "Pseudo-Sulpicius Severus": "Sulpicius Severus (attributed)",
    "Rufinus, of Aquileia": "Rufinus of Aquileia", "Salvian, of Marseilles": "Salvian of Marseille",
    "Paulinus of Nola, Saint": "Paulinus of Nola", "Paulinus Petricordiae": "Paulinus of Périgueux",
    "Optatus, Saint, Bishop of Mileve": "Optatus of Milevis", "Victorinus, Saint, Bishop of Poetovio": "Victorinus of Pettau",
    "Victor, Claudius Marius": "Claudius Marius Victor", "Victorinus, Marius": "Marius Victorinus",
    "Lucifer, Bishop of Cagliari": "Lucifer of Cagliari", "Priscillian, Bishop of Avila": "Priscillian of Avila",
    "Philastrius, Saint, Bishop of Brescia": "Filastrius of Brescia", "Orosius, Paulus": "Orosius",
    "Orientius, Saint": "Orientius", "Juvencus, Caius Vettius Aquilinus": "Juvencus", "Eucherius of Lyon, Saint": "Eucherius of Lyon",
    "Ennodius, Magnus Felix": "Ennodius", "Firmicus Maternus, Julius": "Firmicus Maternus",
    "Evodius, Bishop of Uzalis": "Evodius of Uzalis", "Ruricius I, Bishop of Limoges": "Ruricius of Limoges",
    "Pseudo-Victor, Vitensis": "Victor of Vita (attributed)", "Victor Vitensis": "Victor of Vita",
    "Minucius Felix, Marcus": None, "Tertullian": None, "Pseudo-Tertullian": "Tertullian (attributed)",
    "Paul, the Apostle, Saint": None, "Remigius, of Auxerre": "Remigius of Auxerre", "Rusticus Presbyter": "Rusticus",
    "Secundinus Manichaeus": "Secundinus the Manichaean", "Sedulius": "Sedulius", "Evagrius Monachus": "Evagrius the Monk",
    "Pomponius": "Pomponius", "Mavortius": "Mavortius",
}

# Left out of the Vienna set: cut short in the digital edition, or taken from Migne because it is fuller there.
CSEL_SKIP = {
    "stoa0040.stoa011", "stoa0040.stoa062", "stoa0040.stoa063", "stoa0040.stoa054", "stoa0223.stoa002",
    "stoa0162.stoa004", "stoa0104a.stoa002", "stoa0104a.stoa010", "stoa0276.stoa002",
    "phi9500.phi035",
}

# Patristic Text Archive (Berlin): edited Greek, preferred to the Migne OCR.
PTA_AUTHORS = {
    "pta0001": "Severian of Gabala", "pta0002": "John Chrysostom", "pta0003": "Eusebius of Caesarea",
    "pta0005": "Cyril of Alexandria", "pta0006": "Hesychius of Jerusalem", "pta0013": "Amphilochius of Iconium",
    "pta0022": "Athanasius of Alexandria", "pta0029": "Athanasius of Alexandria (attributed)",
    "pta0030": "Eusebius of Alexandria", "pta0037": "Hippolytus of Rome", "pta0039": "John Chrysostom (attributed)",
    "pta0040": "Basil of Caesarea (attributed)", "pta0041": "Lives of saints", "pta0100": "Documents of the Arian controversy",
}

# Migne's Greek volumes and the author of each; titles that name another author are caught by GREEK_NAMES.
GREEK_VOLUMES = {f"PG{n:03}": a for a, ns in {
    "Dionysius the Areopagite": [3], "Maximus the Confessor": [4, 90, 91],
    "Athanasius of Alexandria": [25, 26, 27], "Athanasius of Alexandria (attributed)": [28],
    "Basil of Caesarea": [29, 31, 32], "Basil of Caesarea (attributed)": [30], "Cyril of Jerusalem": [33],
    "Gregory of Nazianzus": [35, 36, 37, 38], "Gregory of Nyssa": [44, 45, 46],
    "John Chrysostom": list(range(47, 65)), "Cyril of Alexandria": list(range(68, 78)),
    "Isidore of Pelusium": [78], "Nilus of Ancyra": [79], "Theodoret of Cyrus": [80, 81, 82, 83, 84],
    "Basil of Seleucia": [85], "John Climacus": [88], "Anastasius of Sinai": [89], "Chronicon Paschale": [92],
    "Olympiodorus of Alexandria": [93], "John of Damascus": [94, 95, 96], "Andrew of Crete": [97],
    "Germanus of Constantinople": [98]}.items() for n in ns}
GREEK_VOLUMES.update({"PG086_1": "Leontius of Byzantium", "PG086_2": "Leontius of Byzantium", "PG087_1": "Procopius of Gaza",
                      "PG087_2": "Procopius of Gaza", "PG087_3": "Sophronius of Jerusalem"})
GREEK_VOLUMES = dict(sorted(GREEK_VOLUMES.items()))

GREEK_NAMES = {
    "Dionysius Areopagita": "Dionysius the Areopagite", "Maximus Confessor": "Maximus the Confessor", "S. Maximus": "Maximus the Confessor",
    "Georgius Pachymeres": "George Pachymeres", "Scriptores varii": "Dionysius the Areopagite", "Cyrillus": "Cyril of Jerusalem",
    "Appendix": None, "Petrus II Alexandrinus": "Peter II of Alexandria", "Timotheus Alexandrinus": "Timothy of Alexandria",
    "Apollinaris Laodicenus": "Apollinaris of Laodicea", "Diodorus Tarsensis": "Diodore of Tarsus",
    "Elias Cretensis": "Elias of Crete", "Nicetas Serronius": "Nicetas of Heraclea", "Nonnus abbas": "Nonnus the Abbot",
    "Basilius Minimus": "Basil the Less", "Cosmas Hierosolymitanus": "Cosmas of Jerusalem", "Nicetas David": "Nicetas David",
    "S. Caesarius (Pseudo-Caesarius)": "Caesarius of Nazianzus (attributed)", "Eunomius": "Eunomius", "Palladius": "Palladius",
    "Symeon Metaphrastes": "Symeon Metaphrastes", "Appendix: Symeon Metaphrastes": "Symeon Metaphrastes",
    "S. Cyrillus Alexandrinus": "Cyril of Alexandria", "S. Cyrillus Alexandrinus (dubia)": "Cyril of Alexandria (attributed)",
    "S. Cyrillus et alii": "Cyril of Alexandria", "Theodotus Ancyranus": "Theodotus of Ancyra", "Paulus Emesenus": "Paul of Emesa",
    "Acacius Berrhoeensis": "Acacius of Beroea", "Joannes Antiochenus": "John of Antioch", "Memnon Ephesinus": "Memnon of Ephesus",
    "Acacius Melitenus": "Acacius of Melitene", "Firmus Caesariensis": "Firmus of Caesarea", "S. Isidorus Pelusiota": "Isidore of Pelusium",
    "Zosimus abbas": "Zosimas", "S. Nilus": "Nilus of Ancyra", "S. Nilus (Evagrius)": "Evagrius Ponticus",
    "Theodoretus": "Theodoret of Cyrus", "Basilius Seleuciensis": "Basil of Seleucia", "Euthalius": "Euthalius",
    "Eudocia Augusta": "Eudocia", "Aeneas Gazaeus": "Aeneas of Gaza", "Zacharias Mitylenaeus": "Zacharias of Mytilene",
    "Gelasius Cyzicenus": "Gelasius of Cyzicus", "Ammonius Alexandrinus": "Ammonius of Alexandria",
    "Gennadius Constantinopolitanus": "Gennadius of Constantinople", "Antipater Bostrensis": "Antipater of Bostra",
    "Joannes Carpathius": "John of Karpathos", "Timotheus presbyter CP": "Timothy of Constantinople",
    "Theodorus Lector": "Theodore the Reader", "Timotheus Hierosolymitanus": "Timothy of Jerusalem",
    "Dialogus Timothei christiani et Aquilae judaei": "Dialogue of Timothy and Aquila", "Timotheus Antiochenus": "Timothy of Antioch",
    "Eusebius Alexandrinus": "Eusebius of Alexandria", "Eusebius Emesenus": "Eusebius of Emesa",
    "Gregentius Taphrensis": "Gregentius of Zafar", "Epiphanius Constantinopolitanus": "Epiphanius of Constantinople",
    "Isaac Syrus": "Isaac the Syrian", "Barsanuphius": "Barsanuphius", "Eustathius monachus": "Eustathius the Monk",
    "Justinianus imperator": "Justinian", "Agapetus diaconus": "Agapetus", "Leontius Byzantinus (scholasticus)": "Leontius of Byzantium",
    "Leontius Byzantinus": "Leontius of Byzantium", "Leontius Hierosolymitanus": "Leontius of Jerusalem",
    "Leontius presbyter et Joannes": "Leontius and John", "Paulus Silentiarius": "Paul the Silentiary",
    "Eustratius presbyter": "Eustratius", "Eutychius Constantinopolitanus": "Eutychius of Constantinople",
    "Eulogius Alexandrinus": "Eulogius of Alexandria", "Symeon Stylita junior": "Symeon Stylites the Younger",
    "Zacharias Hierosolymitanus": "Zacharias of Jerusalem", "Incerti": "Anonymous (Greek)", "Modestus Hierosolymitanus": "Modestus of Jerusalem",
    "Jobius monachus": "Jobius the Monk", "Petrus Laodicenus": "Peter of Laodicea", "Procopius Gazaeus": "Procopius of Gaza",
    "Joannes Moschus": "John Moschus", "Sophronius Hierosolymitanus": "Sophronius of Jerusalem", "Alexander monachus": "Alexander the Monk",
    "Cosmas Indicopleustes": "Cosmas Indicopleustes", "Constantinus diaconus CP": "Constantine the Deacon",
    "Joannes Climacus": "John Climacus", "Agathias Scholasticus": "Agathias", "Dorotheus abbas": "Dorotheus of Gaza",
    "Gregorius Antiochenus": "Gregory of Antioch", "Joannes Jejunator": "John the Faster", "Anastasius Sinaita": "Anastasius of Sinai",
    "Anastasius I Antiochenus et alii": "Anastasius of Antioch", "Antiochus monachus": "Antiochus of Palestine",
    "Thalassius abbas": "Thalassius", "Theodorus Raithensis": "Theodore of Raithu", "Georgius Pisida": "George of Pisidia",
    "Olympiodorus Alexandrinus": "Olympiodorus of Alexandria", "Hesychius Hierosolymitanus": "Hesychius of Jerusalem",
    "Hesychius presbyter": "Hesychius of Sinai", "Leontius Neapolitanus": "Leontius of Neapolis",
    "Joannes Euboeensis": "John of Euboea", "Joannes Nicaenus": "John of Nicaea", "Joannes CP. patriarcha": "John of Constantinople",
    "Joannes Malalas": "John Malalas", "Andreas Cretensis": "Andrew of Crete", "Theodorus Abucara": "Theodore Abu Qurrah",
    "Germanus CP": "Germanus of Constantinople", "Germanus CP (attributed)": "Germanus of Constantinople (attributed)",
    "Cosmas Hierosolymitanus (Melodus)": "Cosmas of Jerusalem", "Leontius monachus": "Leontius the Monk",
    "Gregorius Agrigentinus": "Gregory of Agrigento", "Pantaleon diaconus CP": "Pantaleon", "Adrianus monachus": "Adrian",
    "Epiphanius diaconus Catanensis": "Epiphanius of Catania", "Pachomius monachus": "Pachomius the Monk",
    "Philotheus monachus": "Philotheus of Sinai", "Tarasius CP": "Tarasius of Constantinople",
    "Anonymus Becuccianus": "Anonymous (Greek)", "Spuria": "John Chrysostom (attributed)", "Spuria et dubia": "John Chrysostom (attributed)",
    "Dubia": "John Chrysostom (attributed)", "Opera": "John Chrysostom", "Spuria in Psalmos": "John Chrysostom (attributed)",
}

# Edited texts of these are in the Greek pack or the Patristic Text Archive, or the file is not the work itself.
GREEK_SKIP = {
    "PG025/contra_gentes", "PG025/de_incarnatione", "PG025/de_decretis", "PG025/de_sententia_dionysii",
    "PG025/epistola_ad_dracontium", "PG025/apologia_ad_constantium", "PG026/oratio_1_contra_arianos",
    "PG026/oratio_2_contra_arianos", "PG026/oratio_3_contra_arianos", "PG026/oratio_4_contra_arianos",
    "PG026/tomus_ad_antiochenos", "PG026/epistola_ad_jovianum", "PG026/epistola_ad_afros",
    "PG031/hom_22_ad_adolescentes", "PG032/epistolae", "PG033/testimonia_veterum",
    "PG038/christus_patiens", "PG064/testimonia_veterum", "PG047/testimonia_de_vita", "PG094/testimonia_veterum",
    "PG069/glaphyra_in_leviticum", "PG069/glaphyra_in_numeros", "PG069/glaphyra_in_deuteronomium",
    "PG071", "PG072/in_zachariam", "PG072/in_malachiam", "PG082/historia_ecclesiastica", "PG082/historia_religiosa",
    "PG086_2/evagrius_historia_ecclesiastica", "PG096/vita_barlaam_et_joasaph", "PG086_2/paulus_silentiarius_descriptio_sophiae",
    "PG086_2/paulus_silentiarius_descriptio_ambonis", "PG088/agathias_historiae", "PG092/tzetzes_exegesis",
} | {f"PG068/de_adoratione_{n:02}" for n in range(1, 18)} | {f"PG069/glaphyra_in_genesim_{n}" for n in range(1, 8)} \
  | {f"PG069/glaphyra_in_exodum_{n}" for n in range(1, 4)} | {f"PG036/oratio_{n}" for n in range(27, 32)}


def greek_author(title, default):
    m = re.match(r"([^,:]+?)(?:, |: )(.+)", title)
    if m and m[1] in GREEK_NAMES:
        author = GREEK_NAMES[m[1]] or default
        rest = m[2]
        if m[1] == "Appendix":
            inner = greek_author(rest, default)
            return inner if inner[0] != default else (f"{default} (attributed)", rest[:1].upper() + rest[1:])
        return author, rest[:1].upper() + rest[1:]
    return default, title
