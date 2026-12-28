"""
Bullinger's Decades in Latin (Sermonum decades quinque, Zurich 1567, archive.org), read by pipeline/scans/ocr.py:
data/bullinger-latin.txt.xz, the first two together as in the English. The notes stand in the outer margin (right of the text on odd leaves, left of it on even ones) and
were often read in one line with the text: they are cut off by the width of the column, which is the same on every page.

    python made/bullinger.py READINGS WORDS.pkl        (READINGS holds the .tsv.xz; WORDS as in bonaventura.py)
"""
import lzma
import pickle
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import latin
import scan

ITEM = "bim_early-english-books-1641-1700_sermonum-decades-quinque_1567"
WIDE = 0.662  # the column, of the width of the leaf
ROMAN = "I II III IV V VI VII VIII IX X".split()
# (leaf, line where the heading starts, lines of heading, title)
SERMONS = {
    1: [(65, 7, 2, "De verbo Dei"), (74, 36, 3, "De verbo Dei, quibus et in quem finem revelatum"), (80, 25, 2, "De sensu et expositione legitima verbi Dei"), (85, 4, 2, "De fide vera"),
        (92, 6, 0, "Una est fides"), (95, 2, 2, "Fide iustificari homines"), (103, 0, 2, "De prioribus fidei Christianae articulis"), (111, 11, 2, "De posterioribus fidei Christianae articulis"),
        (119, 0, 2, "De postremis fidei Christianae articulis"), (129, 20, 1, "De dilectione Dei et proximi")],
    2: [(135, 3, 2, "De legibus naturae et humanis"), (141, 12, 2, "De lege divina ac duobus primis praeceptis"), (152, 34, 1, "De tertio praecepto: de iureiurando"), (159, 20, 2, "De quarto praecepto: de sabbato"),
        (165, 18, 2, "De quinto praecepto: de honorandis parentibus"), (177, 27, 2, "De sexto praecepto; item de magistratu"), (187, 11, 2, "De officio magistratus et de legibus eius"),
        (196, 18, 2, "De iudicio et officio iudicis"), (206, 34, 2, "De bello et de officio subditorum"), (216, 32, 2, "De septimo praecepto: de coniugio")],
    3: [(241, 2, 3, "De octavo praecepto: de proprietate rerum"), (253, 43, 4, "De legitimo usu facultatum terrenarum"), (260, 36, 2, "De patienti tolerantia afflictionum"), (279, 44, 4, "De nono et decimo praecepto"),
        (286, 19, 2, "De legibus Dei caeremonialibus"), (304, 42, 2, "De sacramentis Iudaeorum"), (327, 22, 1, "De legibus Dei iudicialibus"), (335, 12, 3, "De usu, impletione et abrogatione legis divinae"),
        (362, 15, 2, "De libertate Christiana et scandalis"), (386, 38, 2, "De peccato")],
    4: [(418, 5, 3, "De evangelio gratiae Dei"), (442, 29, 2, "De paenitentia"), (471, 3, 2, "De Deo uno et trino"), (492, 20, 2, "De creatione, providentia et praedestinatione"), (501, 30, 2, "De adoratione et invocatione Dei"),
        (520, 50, 2, "De filio Dei Iesu Christo"), (535, 13, 2, "De Christo rege et sacerdote"), (546, 41, 2, "De Spiritu sancto"), (559, 26, 2, "De bonis et malis spiritibus"), (576, 45, 2, "De anima hominis rationali")],
    5: [(605, 2, 3, "De sancta catholica ecclesia"), (626, 38, 4, "Unam esse ecclesiam catholicam"), (647, 36, 2, "De ministerio et ministris verbi Dei"), (662, 36, 3, "De vocatione ad ministerium verbi Dei"),
        (678, 21, 3, "De modo et ratione orandi Deum"), (707, 15, 3, "De signis et sacramentis"), (735, 18, 2, "De virtute sacramentorum"), (761, 0, 4, "De sancto baptismo"), (782, 29, 4, "De sancta Domini cena"),
        (818, 27, 2, "De certis institutis ecclesiae Dei")],
}
# How each sermon begins, read from the page itself, since its big initial breaks up the lines beside it: (where the reading is
# taken up again, what stands there up to and with it)
OPENINGS = {
    1: [("uerbi Dei testimoni", "Omnia dogmata fidei Christianæ, omnis item recte, bene, beateque uiuendi ratio, omnis denique sapientia uera diuinaque semper petita est ex uerbi Dei testimoni"),
        ("certitudo", "Didicit charitas uestra proximo sermone quid sit uerbum Dei, unde profectum, quibus reuelatum authoribus, qui eius progressus, quæ dignitas & certitudo"),
        ("irreligiosos", "Intelligo, fratres dilecti, ex doctrina mea de Verbo Dei, uarias in multorum cordibus cogitationes exoriri, imo à quibusdam seri sermones satis irreligiosos"),
        ("proculdubio", "Docui sermone proximo sanam uerbi Dei expositionem nihil discrepare à regula fidei ueræ, & à dilectione Dei & proximi. Est enim adulterinus scripturæ sensus proculdubio"),
        ("Nescit", "Nescit"),
        ("nostrum", "Dicturus apud charitatem uestram de fide absque operibus iustificante credentes, inuoco patrem qui in cœlis est per filium eius unigenitum dominum nostrum"),
        ("esse quoddam", "Disserui proximis sermonibus duobus de uera fide & uirtutibus eius, ac inter alia commemoraui alicubi, Articulos fidei Christianæ compendium esse quoddam"),
        ("fidei nostr", "Oremus ante omnia Deum nostrum, ut is pro sua bonitate concedat nobis feliciter, expedite, & multo cum fructu procedere in explanandis aliis fidei nostr"),
        ("expositionis", "Inuocemus patrem nostrum in cœlis, per Dominum nostrum Iesum Christum, ut gratiam suam in nos transfundat, quo postremam partem expositionis"),
        ("pollicit", "Restat ut postquam sermonibus aliquot de uera fide disserui, subiungam modo sermonem de dilectione Dei & proximi. Nam sermone quarto pollicit")],
    2: [("peciebus earum", "Summa omnium legum est dilectio Dei & proximi, de qua cum summatim dictum sit proximo sermone, consequens est ut porro disseram sigillatim de Legibus & partibus atque speciebus earum"),
        ("termin", "Lex diuina ab ipso Domino Deo nostro promulgata, quid faciamus aut omittamus præscribit, requirens obedientiam, ac inobsequentibus intermin"),
        ("DIMITTET", "Tertium mandatum primæ tabulæ siue Decalogi ad uerbum sic habet, NON ASSVMES NOMEN DOMINI DEI TVI IN VANVM. QVONIAM NEVTIQVAM IMPVNITVM DIMITTET"),
        ("FACIES OMNIA", "Quartum primæ tabulæ præceptum de uerbo ad uerbum sic habet, MEMENTO VT DIEM SABBATI SANCTIFICES. SEX DIEBVS OPERABERIS ET FACIES OMNIA"),
        ("secunda tradit", "Sequitur tabula legis diuinæ secunda, quam Deo inspirante & iuuante ea exponam breuitate, qua enarraui primam. Et ut prima docuit dilectionem Dei, ita secunda tradit"),
        ("excellent", "Recte subiungitur authoritati & imperio iustitia & innocentia, muniturque hac lege sexta, pax & tranquillitas publica & priuata. Cumque uita hominis excellent"),
        ("quo authore", "Quod primum & maximum est in magistratu, perspicitur in explicatione officiorum eius. Diximus heri quid magistratus, quæ magistratus species, quo authore"),
        ("dicam", "Dixi heri de ordinatione magistratus, restant duo reliqua huius officia, Iudicium & Pœna siue ultio, de quibus, pro gratia à deo concessa, breuitate succincta dicam"),
        ("Vel ho", "Ad ius gladii dati à Deo magistratui pertinet Bellum. Nam sermone proximo docui usum gladii in manibus magistratus esse duplicem. Vel enim sontes punit. Vel ho"),
        ("Dominus enim", "Proximum uitæ & corporibus nostris coniunx est cuiusque hominis. Coniugio enim coniunguntur duo corpora, ut fiant unum corpus. Dominus enim")],
    3: [("nimirum", "Ad uitam familiamque sustentandam alendamque opus est homini facultatibus terrenis. Proxime itaque post mandata de uita conseruanda, & matrimonio sancte colendo, quarto mandato præcipitur de facultatibus siue opibus, nimirum"),
        ("rum, quomodo", "Exposui C. V. sermone proximo, quomodo iuste parentur opes, & quæ sint species furti modique inique consequendi facultates uarii: superest iam ut adiiciam & doceam quis sit uerus usus opum iuste acquisitarum, quomodo"),
        ("de calamitat", "Non inepte mihi uideor facturus, fratres honorandi, si dissertationi de facultatibus hominum, earumque usu & abusu, subiungam modo disputationem de calamitat"),
        ("Sancitur", "Venimus iam ad expositionem duorum ultimorum in Decalogo præceptorum. Nonum huiusmodi est, NE LOQVARIS CONTRA PROXIMVM TVVM FALSVM TESTIMONIVM. Sancitur"),
        ("Deo iuuante", "In partitione legum diuinarum, proxime post legem moralem posuimus legem Ceremonialem: unde morali lege per partes explicata, dicendum erit porro, Deo iuuante"),
        ("consideranda", "Dixi sermone proximo de Personis sacris, ministris inquam diuini cultus, sacerdotibus Leuiticis, item de loco & tempore sacro: restat iam ipsa res consideranda"),
        ("Non inutil", "Sequuntur iam loco postremo in tractatione legum diuinarum leges iudiciales: de quibus dicam quanta possum breuitate, & quantum C. V. ad ædificationem fore existimauero. Non inutil"),
        ("addidisse", "Quanquam uero Legem Dei cum suis partibus qua potui diligentia, & copiosis Sermonibus hucusque enarrauerim, nondum tamen omnia necessaria dixisse & colophonem addidisse"),
        ("existunt", "Disserui diu Sermonibus multis de Lege diuina, quoniam uero ex Legis consideratione tractationeque quædam non contemnenda prætereundaue capita existunt"),
        ("supplices", "Restat ultimum, quod cum lege cohærere diximus, Peccatum. De quo ut legitime, religiose, orthodoxe, & multo cum fructu omnium uestrum disserere queam, oremus supplices")],
    4: [("cuius in", "Post expositionem legis, eorumque capitum quæ cum lege cognata sunt, aut legi utcunque adhærent, transeundum modo uidetur ad tractationem Euangelii, cuius in"),
        ("proferam", "Promisi proximo Sermone habito de Euangelio Iesu Christi, dissertationem de Pœnitentia, quam hodierno Sermone, Deo & uestris precibus adiuuantibus, proferam"),
        ("ac proximi", "Disputaui hactenus per Sermones XXXII. de Verbo Dei, eiusque expositione legitima, de Fide Christiana, de Dilectione Dei ac proximi"),
        ("qua ipse", "Restat, fratres, ut his quæ de deo protulimus, iam coronidis uice quædam non admodum prolixa de ea Dei Creatione subiiciamus hodierno sermone, qua ipse"),
        ("uoluntas", "Dixi de Deo, quis, qualis & quantus sit, non equidem quod debui, sed quod potui: adumbraui item quam bona propensaque sit eius erga hominem uoluntas"),
        ("trinitatis", "Res ipsæ rerumque ordo flagitant, ut postquam in genere dixi de Deo, eiusque unitate & trinitate, porro disseram sigillatim de personis adorandæ trinitatis"),
        ("quis eius", "Demonstraui C. V. Christum Iesum Dominum nostrum uerum esse Deum & hominem, id quod luculentiorem habebit utilitatem, si intelligamus quis eius"),
        ("Nisi autem", "Restat ut post exposita mysteria filii Dei Domini nostri Iesu Christi, consequenter dicamus de Spiritu sancto, eiusque potentia & operatione diuina. Nisi autem"),
        ("De quibus", "Subiungam Sermoni de Spiritu sancto, disputationem de Bonis & malis spiritibus, hoc est, de Angelis Dei sanctis, & diabolis siue cacodæmonibus, eorumque operationibus. De quibus"),
        ("necessariam", "Cognationem cum spiritibus habere animam hominis rationalem fatentur omnes, neque est, opinor, sapientum ullus qui neget saluberrimam & omnibus piis necessariam")],
    5: [("Tanta", "Ordine rerumque cohærentium filo ducente, consequenter ab artifice & authore omnium Deo, progredimur ad ipsius opus excellentissimum, Ecclesiam. Tanta"),
        ("iuxta", "Video adesse uos fratres animis intentis ad expositionem eorum quæ restant dicenda de Ecclesia Dei catholica, quam unam & indiuisam esse asserimus, iuxta"),
        ("Dixi enim", "Expositio de Ecclesia Dei rectius intelligetur, fratres, ex his quæ de Ministerio & ministris Ecclesiæ, ex uerbo Domini, dicenda restant. Dixi enim"),
        ("non iterum", "Sermone præsenti, Deo iuuante, qua possumus breuitate & perspicuitate exponemus C. V. quales & quomodo hodie ministros nobis conueniat ordinare, non iterum"),
        ("fideles", "Post tractationem ministerii uerbi Dei in Ecclesia Christi, commodissime dicturus uideor de Oratione fidelium, ad quam ministri fideles"),
        ("tractatio de", "Superest tractatio de"),
        ("cum re", "Heri C. V. exposui quid sit sacramentum, quo authore sint profecta, & quas ob caussas instituta sacramenta, quibus rebus constent, signo nimirum & re signata: quid item signum sit, quid res significata, & quibus insigniantur nominibus, quomodo consecrentur: quod signum cum re"),
        ("Id quod", "Restat ut sigillatim disseramus de sancto Baptismo, & de sacra Cœna domini. Id quod"),
        ("regenerauit", "Sancto Christi Domini Baptismo coniunctum est sacramentum corporis & sanguinis Dominici, quod appellamus Cœnam Domini. Quos enim Dominus regenerauit"),
        ("quibus hæc", "Restant adhuc quædam & paucula quidem illa explicanda C. V. quæ partim pertinent ad ministerii ecclesiastici institutionem & conseruationem, partim uero sunt peculiaria quædam ecclesiæ instituta, quibus hæc")],
}
BEFORE = {1: (13, 0, 2, "De quatuor universalibus synodis sive conciliis"), 3: (234, 0, 0, "Eduardo Sexto, regi Angliae et Franciae"), 5: (598, 0, 0, "Henrico Grayo, marchioni Dorcestriae")}
ENDS = {(13, 0): (24, 0), (216, 32): (234, 0), (234, 0): (240, 39), (416, 21): (418, 0), (576, 45): (595, 35), (598, 0): (604, 48), (134, 54): (135, 0)}


def cut(text, over, width, first):
    """The words of a margin note taken off one end of a line; the notes are set in smaller letters."""
    n = round(over / (0.0068 * width))
    spaces = [m.start() for m in re.finditer(" ", text)]
    if not spaces:
        return text
    at = min(spaces, key=lambda s: abs((s if first else len(text) - s) - n))
    return text[at:].strip() if first else text[:at].strip()


def body(book):
    """{(leaf, line): (text, whether a paragraph starts, whether the line is full)}"""
    out = {}
    for p in book:
        w = p.width
        long = [(k, x) for k, x in enumerate(p.lines) if x.right - x.left > 0.5 * w]
        if len(long) < 5:
            continue
        top = min(x.top for _, x in long)
        recto = p.leaf % 2 == 1
        edges = [(x.top, x.left if recto else x.right) for _, x in long]
        for k, x in enumerate(p.lines):
            near = [e for _, e in sorted(edges, key=lambda t: abs(t[0] - x.top))[:9]]
            left = statistics.median(near) - (0 if recto else WIDE * w)
            right = left + WIDE * w
            if x.left > right - 0.02 * w or x.right < left + 0.02 * w:
                continue
            letters = re.sub(r"[\W\d]", "", x.text)
            if re.search(r"D.{0,4}[EBC].{0,4}[CG].{0,4}A.{0,12}S ?[EB] ?R ?[MB]", x.text) and len(x.text) < 50:
                continue
            if x.top < top and (sum(c.isupper() for c in letters) > 0.3 * len(letters) or not re.search("[a-z]{4}", x.text)):
                continue
            text, start = x.text, x.left
            if not recto and left - x.left > 0.035 * w:
                text, start = cut(text, left - x.left, w, True), left
            if recto and x.right - right > 0.035 * w:
                text = cut(text, x.right - right, w, False)
            if len(re.sub(r"[\W\d]", "", text)) < 0.5 * len(text.replace(" ", "")) or (x.bottom - x.top > 0.035 * p.height):
                continue
            out[p.leaf, k] = text, 0.01 * w < start - left < 0.05 * w, x.right > right - 0.03 * w
    return out


def known(reader, word):
    return bool(reader.candidates(latin.plain(word), 1.6))


def paragraphs(lines, keys, start, stop, reader):
    out, full = [""], True
    for at in keys:
        if start <= at < stop:
            text, inset, now = lines[at]
            if out[-1] and (not full and inset or not full and re.search(r"[.?!]\W*$", out[-1]) and re.match(r"\W*[A-Z]", text)):
                out.append("")
            last = out[-1]
            if re.search(r"[a-zſ]\s?[-=⸗»«:][^\w]{0,2}$", last) and re.match(r"[a-zſíúóéæœ]", text) and not re.search(r": ?$", last):
                out[-1] = re.sub(r"\s?[-=⸗»«][^\w]*$", "", last) + text
            else:
                a, b = re.search(r"[^\W\d_]+$", last), re.match(r"[^\W\d_]+", text)
                broken = a and b and b[0][0].islower() and known(reader, a[0] + b[0]) and not (known(reader, a[0]) and known(reader, b[0]))
                out[-1] = (last + ("" if broken else " ") + text).strip()
            full = now
    done = []
    for p in out:
        p = re.sub(r"(?<=[a-zſ])(?:[@€©]|[GQ](?=[a-zſ]))", "ct", p.replace("ı", "i"))
        p = re.sub(r"(?<=[a-zſíéúóáæœ])(?:íp|íq|ép|éq|ćp|cp|ćg|cg|cq|cǵ|tp|cğ|cġ)(?=[\s,.;:])", "que", p)
        p = re.sub(r"(?<=[a-z,] )[¥&]?X[Cc]?(?= [a-zſíúæœ])", "&", p)
        p = reader.text(p)
        for a, b in (("neg|necg|neq|necp|ne!", "neque"), ("itaq|itacg|itacp", "itaque"), ("deni|deniq|denicg", "denique"), ("usq|uscg", "usque"), ("quoq|quocg", "quoque"), ("utriusq", "utriusque")):
            p = re.sub(rf"(?<![^\W\d_])(?:{a})(?![^\W\d_])", b, p)
        p = p.replace("å", "à")
        p = re.sub(r"\s+([,.;:?!])", r"\1", p)
        p = re.sub(r"(?<=[a-z])([,;:.?])(?=[A-Za-z])", r"\1 ", p)
        p = re.sub(r"\s{2,}", " ", re.sub(r"[‘’“”»«|\\{}\[\]~^`_*°¢$£¥#=]+", "", p)).strip()
        if len(re.sub(r"\W", "", p)) > 3:
            done.append(p)
    return done


def main(root, words):
    book = scan.reread(Path(root) / f"{ITEM}.tsv.xz")
    reader = latin.Latin(*pickle.loads(Path(words).read_bytes()))
    lines = body(book)
    keys = sorted(lines)
    order = sorted([(*s[:3], d, f"Decas {ROMAN[d - 1]}, Sermo {ROMAN[n]}: {s[3]}") for d, part in SERMONS.items() for n, s in enumerate(part)] + [(*s[:3], d, s[3]) for d, s in BEFORE.items()])
    texts = {}
    for n, (leaf, k, skip, d, label) in enumerate(order):
        stop = ENDS.get((leaf, k)) or (order[n + 1][:2] if n + 1 < len(order) else (839, 60))
        texts.setdefault(1 if d == 2 else d, []).append((label, paragraphs(lines, keys, (leaf, k + skip), stop, reader)))
        if label.startswith("Decas"):
            before, after = OPENINGS[d][ROMAN.index(re.search("Sermo ([IVX]+)", label)[1])]
            part = texts[1 if d == 2 else d][-1][1]
            if before:
                found = next((i for i, p in enumerate(part[:4]) if before in p[:600]), None)
                if found is None:
                    print("no opening:", label, before, "|", part[0][:420])
                else:
                    part[:found + 1] = [after + part[found].partition(before)[2]]
    out = []
    for d, parts in texts.items():
        out.append(f"## decas-{d}\tSermonum decades quinque, Zurich 1567")
        print(d, len(parts), sum(len(p) for _, part in parts for p in part))
        for label, part in parts:
            out += [f"# {label}", *part]
    (HERE.parent / "data/bullinger-latin.txt.xz").write_bytes(lzma.compress("\n".join(out).encode() + b"\n", preset=9))


if __name__ == "__main__":
    main(*sys.argv[1:])
