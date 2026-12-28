"""
Writes data/bonaventure-latin.txt.xz: works of Bonaventure out of the reading of volumes V and VIII of the Quaracchi edition.

    python3 bonaventura.py SCANS WORDS [KEY]

SCANS: the folder with doctorisseraphic05bona.c.tsv.xz and 08; WORDS: the pickled counts for latin.py. With KEY the one work goes to /tmp.
"""
import lzma
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import latin  # noqa: E402
import quaracchi  # noqa: E402
import scan  # noqa: E402

VITIS = """De proprietatibus vitis|De praecisione vitis|De circumfossione vitis|De ligatura vitis|De similitudine ipsius vitis|De secunda similitudine sive de foliis vitis, et primo in generali|De foliis vitis in speciali
De secundo folio vitis|De tertio folio vitis|De quarto folio vitis sive verbo Christi in cruce|De quinto folio vitis|=Capitulum 13: De septimo folio vitis|=Capitulum 14: De tertia similitudine vitis quoad flores|=Capitulum 15: De flore rosae rubentis
=Capitulum 16: De rosa caritatis|=Capitulum 17: De rosa passionis|=Capitulum 18: De prima effusione sanguinis Iesu Christi|=Capitulum 19: De secunda effusione sanguinis|=Capitulum 20: De tertia effusione sanguinis|=Capitulum 21: De quarta effusione sanguinis
=Capitulum 22: De quinta effusione sanguinis|=Capitulum 23: De sexta et septima effusione sanguinis|=Capitulum 24: Hortatio ad contemplandam passionem et caritatem Christi"""
MAIOR = """De conversatione ipsius in habitu saeculari|De perfecta conversione eius ad Deum et de reparatione trium ecclesiarum|De institutione Religionis et efficacia praedicandi|De profectu Ordinis sub manu ipsius et confirmatione regulae prius approbatae
De austeritate vitae, et quomodo creaturae praebebant ei solatium|De humilitate et obedientia et de condescensionibus divinis sibi factis ad nutum|De amore paupertatis et mira suppletione defectuum|De pietatis affectu, et quomodo ratione carentia videbantur ad ipsum affici
De fervore caritatis et desiderio martyrii|De studio et virtute orationis|De intelligentia Scripturarum et spiritu prophetiae|De efficacia praedicandi et gratia sanitatum|De stigmatibus sacris|De patientia ipsius et transitu mortis|De canonizatione et translatione ipsius"""
MIRACULA = """De virtutibus sacrorum stigmatum|De mortuis suscitatis|De his quos a mortis periculo liberavit|De naufragis liberatis|De ligatis et incarceratis|De liberatis a periculo partus|De caecis illuminatis|De liberatis a variis morbis|De non observantibus festum et inhonorantibus Sanctum
De quibusdam aliis miraculis diversi generis"""
MINOR = "=De conversione ipsius|=De institutione Religionis et efficacia praedicandi|=De praerogativa virtutum|=De studio orationis et spiritu prophetiae|=De obedientia creaturarum et condescensione divina|=De stigmatibus sacris|=De transitu mortis"
PERFECTIO = "De vera sui ipsius cognitione|De vera humilitate|De perfecta paupertate|De silentio et taciturnitate|De studio orationis|De passionis Christi memoria|De perfecta Dei caritate|De finali perseverantia"
ALAE = """Seligendi apti superiores|De prima ala praelatorum, quae est zelus iustitiae|De secunda ala praelatorum, quae est pietas|De tertia praelatorum ala, quae est patientia|De quarta praelatorum ala, quae est exemplaritas vitae|De quinta ala praelatorum, quae est circumspecta discretio
De sexta ala praelatorum, quae est devotio ad Deum"""
FRUCTUS = """Praeclaritas originis|Humilitas conversationis|Celsitudo virtutis|Plenitudo pietatis|Confidentia in periculis|Patientia in iniuriis|Constantia in suppliciis|Victoria in conflictu mortis|Novitas resurrectionis|Sublimitas ascensionis|Aequitas iudicii|Aeternitas regni"""
FESTA = """Quomodo Filius Dei, Christus Iesus, a mente devota spiritualiter concipiatur|Quomodo Filius Dei in mente devota spiritualiter nascatur|Quomodo infans Iesus a devota anima spiritualiter sit nominandus|Quomodo Filius Dei a devota anima cum Magis sit spiritualiter quaerendus et adorandus
Quomodo Filius Dei a devota anima spiritualiter praesentetur in templo"""
SOLILOQUIUM = """De radio contemplationis ad interiora reflectendo|De radio contemplationis ad exteriora convertendo|De radio contemplationis ad inferiora convertendo|De radio contemplationis ad superiora reflectendo"""
BREVILOQUIUM = """De Trinitate Dei|in summa: de septem, de quibus est theologia|Quid tenendum est de trinitate personarum et unitate essentiae|De istius fidei intelligentia sana|De istius fidei expressione catholica|De unitate divinae naturae in multiformitate apparitionum|De unitate divinae naturae in multiplicitate appropriatorum|De omnipotentia Dei|De Dei sapientia, praedestinatione et praescientia|De voluntate Dei et providentia
De creatura mundi|De productione mundi totalis|De natura corporali quantum ad fieri|De natura corporali quantum ad esse|De natura corporali quantum ad operari et influere|De modo describendi praedicta in sacra Scriptura|De productione supernorum spirituum|De apostasia daemonum|De confirmatione bonorum Angelorum|De productione hominis quantum ad spiritum|De productione hominis quantum ad corpus|De productione hominis quantum ad totum coniunctum|De completione et ordinatione totius mundi consummati
De corruptela peccati|De origine mali in communi|De primorum parentum tentatione|De primorum parentum transgressione|De primorum parentum punitione|De originalis peccati corruptione|De originalis peccati transfusione|De originalis peccati curatione|De origine peccatorum actualium|De origine et distinctione capitalium peccatorum|De origine et qualitate peccatorum poenalium|De origine peccatorum finalium, quae sunt peccata in Spiritum sanctum
De incarnatione Verbi|De ratione, qua Verbum Dei debuit incarnari vel decuit|De incarnatione quantum ad unionem naturarum|De incarnatione quantum ad modum|De incarnatione quantum ad plenitudinem temporum|De plenitudine gratiae Christi quantum ad charismata in affectu|De plenitudine sapientiae in intellectu|De perfectione meriti in effectu|De passione Christi quantum ad statum patientis|De passione Christi quantum ad modum patiendi|De passione Christi quantum ad exitum passionis
De gratia Spiritus sancti|De gratia, in quantum est donum divinitus datum|De gratia, in quantum iuvat ad bonum meritorium|De gratia, in quantum est remedium peccati|De ramificatione gratiae in habitus virtutum|De ramificatione gratiae in habitus donorum|De ramificatione gratiae in habitus beatitudinum, et per consequens fructuum et sensuum|De exercitio gratiae respectu credendorum|De exercitio gratiae respectu diligendorum|De exercitio gratiae respectu agendorum, praeceptorum et consiliorum|De exercitio gratiae respectu petendorum et orandorum
De medicina sacramentali|De Sacramentorum origine|De Sacramentorum variatione|De Sacramentorum numero et distinctione|De Sacramentorum institutione|De Sacramentorum dispensatione|De Sacramentorum iteratione|De constitutione et integritate baptismi|De integritate confirmationis|De integritate eucharistiae|De integritate poenitentiae|De integritate unctionis extremae|De integritate ordinis|De integritate matrimonii
De statu finalis iudicii|De iudicio in communi|De antecedentibus iudicium, cuiusmodi est poena purgatoria|De antecedentibus iudicium, cuiusmodi sunt suffragia ecclesiastica|De concomitantibus iudicium, sicut est conflagratio ignium|De concomitantibus iudicium, sicut est resurrectio corporum|De consequentibus iudicium, sicut est poena infernalis|De gloria paradisi"""


def names(t):
    return t.replace("\n", "|").split("|")


def breviloquium(pages, words):
    """The prologue, then every chapter as "Pars · Capitulum"."""
    out = [("Prologus", [p for _, ps in quaracchi.work(pages, range(277, 285), "IN BREVILOQUIUM", "^PROLOGUS", words, only="never") for p in ps])]
    for part, (lines, first, last, start) in enumerate(zip(BREVILOQUIUM.split("\n"), (286, 295, 307, 317, 328, 341, 357), (295, 306, 317, 328, 341, 357, 366), (r"^De Trinitate", "^PARS SEC", "^PARS TER", "^PARS QUART", "^PARS QUINT", "^PARS$", "^PARS SEP")), 1):
        name, *titles = lines.split("|")
        end = {1: "^PARS SEC", 3: "^PARS QUART", 4: "^PARS QUINT", 5: "^PARS$", 6: "^PARS SEP"}.get(part)
        for label, ps in quaracchi.work(pages, range(first, last + 1), start, end, words, titles, numbered=False, only="Capitulum"):
            if label:
                out.append((f"Pars {part}, {name} · {label}", ps))
    return out


WORKS = [  # key, volume, leaves, the line before the work, the line after it, titles, what opens a chapter
    ("triplici-via", 8, (133, 148), "ALIAS INCEN", "ADDITAMENTUM", "De meditatione, qua anima purgatur, illuminatur et perficitur|De oratione, qua deploratur miseria, imploratur misericordia, exhibetur latria|De contemplatione, qua pervenitur ad veram sapientiam", "Capit|Prol"),
    ("soliloquium", 8, (158, 197), "QUATUOR MENT", "^OPUSCULUM III", SOLILOQUIUM, "Capit|Prol"),
    ("lignum-vitae", 8, (198, 218), "VITAE", "ORATIO PRO|EXPLICIT", FRUCTUS, "Fruct|Prol"),
    ("quinque-festivitatibus", 8, (220, 227), "PUERI IESU|PUERI LESU|PUERI", "EXPLICIT", FESTA, "Fest|Prol"),
    ("missam", 8, (231, 238), "PRAEPARATIONE AD", "EXPLICIT", "De praemittenda quadruplici sui ipsius probatione|De contritione et confessione, de praeparatione immediata et de ipsa celebratione", "Capit|Prol"),
    ("perfectione-vitae", 8, (239, 259), "AD SORORES", None, PERFECTIO, "Capit|Prol"),
    ("regimine-animae", 8, (260, 262), "DE REGIMINE", "E[xX]P", "", "never"),
    ("sex-alis", 8, (263, 283), "SEX ALIS", "ADDITAMENTUM", ALAE, "Capit|Prol"),
    ("vitis-mystica", 8, (291, 321), "SOCAIR", "ADDITAMENTUM", VITIS, "Capit|Prol"),
    ("apologia-pauperum", 8, (365, 462), "CONTRA CALUM", "EXPLICIT", "", "Capit|Prol"),
    ("imitatione", 8, (631, 635), "DE IMITATIONE", "EXPLICIT", "", "never"),
    ("legenda-maior", 8, (636, 681), "LEGENDA SANCTI", "EXPLICIT VITA", MAIOR, "Capit|Prol"),
    ("miraculis", 8, (681, 696), "INCIPIUNT QUAEDAM", "EXPLICIUNT MIR", MIRACULA, "§"),
    ("legenda-minor", 8, (697, 711), "INCIPIT MINOR", "E[xX][pP]+L", MINOR, None),
    ("reductione", 5, (395, 401), "REDUCTIONE", "EXPLICIT", "", "never"),
]


def main(root, words, only=None):
    latin_words = latin.Latin(*pickle.loads(Path(words).read_bytes()))
    quaracchi.modern(latin)
    texts = {}
    for v in (5, 8):
        kept = Path(f"/tmp/quaracchi-{v}.pkl")
        if not kept.exists():
            kept.write_bytes(pickle.dumps({p.leaf: quaracchi.text_of(p) if p.lines else [] for p in scan.reread(Path(root) / f"doctorisseraphic0{v}bona.c.tsv.xz")}))
        texts[v] = pickle.loads(kept.read_bytes())
    for n in range(198, 219):
        texts[8][n] = [x for x in texts[8][n] if not (x[0] == "head" and x[1].startswith("DE MYSTERIO"))]
    at = next(i for i, (_, x) in enumerate(texts[8][685]) if x.startswith("1. In confinibus"))
    texts[8][685].insert(at, ("head", "§ III. De his quos a mortis periculo liberavit."))        # the heading was not read
    at = next(i for i, (_, x) in enumerate(texts[5][312]) if x.startswith("De originalis peccati curatione"))
    texts[5][312].insert(at, ("head", "Cap. VII."))
    out = []
    for key, v, (first, last), start, end, titles, opens in WORKS:
        if only in (None, key):
            chapters = quaracchi.work(texts[v], [n for n in range(first, last + 1) if n != 202], start, end, latin_words, names(titles) if titles else (), only=opens, numbered=key != "legenda-minor")
            if key == "miraculis" and not only:
                out[-1][1].extend((f"De miraculis {label}", ps) for label, ps in chapters)
            else:
                out.append((key, chapters))
    if only in (None, "breviloquium"):
        out.append(("breviloquium", breviloquium(texts[5], latin_words)))
    lines = []
    for key, chapters in out:
        lines.append(f"## {key}\ted. Quaracchi (Collegium S. Bonaventurae) 1882-1902")
        print(key, len(chapters), sum(len(p) for _, ps in chapters for p in ps))
        for label, ps in chapters:
            lines += [f"# {label}", *ps]
    (Path(f"/tmp/{only}.xz") if only else HERE.parent / "data/bonaventure-latin.txt.xz").write_bytes(lzma.compress("\n".join(lines).encode() + b"\n", preset=9))


if __name__ == "__main__":
    main(*sys.argv[1:])
