"""Books of the Hebrew Bible and the Septuagint's extra books, and how each source names them."""

# (USFM id, English name, Hebrew name, section, Sefaria name, Peshitta file name)
TANAKH = [
    ("GEN", "Genesis", "בְּרֵאשִׁית", "Torah", "Genesis", "Genesis"),
    ("EXO", "Exodus", "שְׁמוֹת", "Torah", "Exodus", "Exodus"),
    ("LEV", "Leviticus", "וַיִּקְרָא", "Torah", "Leviticus", "Leviticus"),
    ("NUM", "Numbers", "בְּמִדְבַּר", "Torah", "Numbers", "Numbers"),
    ("DEU", "Deuteronomy", "דְּבָרִים", "Torah", "Deuteronomy", "Deuteronomy"),
    ("JOS", "Joshua", "יְהוֹשֻׁעַ", "Prophets", "Joshua", "Joshua"),
    ("JDG", "Judges", "שֹׁפְטִים", "Prophets", "Judges", "Judges"),
    ("1SA", "1 Samuel", "שְׁמוּאֵל א", "Prophets", "I Samuel", "Samuel_1"),
    ("2SA", "2 Samuel", "שְׁמוּאֵל ב", "Prophets", "II Samuel", "Samuel_2"),
    ("1KI", "1 Kings", "מְלָכִים א", "Prophets", "I Kings", "Kings_1"),
    ("2KI", "2 Kings", "מְלָכִים ב", "Prophets", "II Kings", "Kings_2"),
    ("ISA", "Isaiah", "יְשַׁעְיָהוּ", "Prophets", "Isaiah", "Isaiah"),
    ("JER", "Jeremiah", "יִרְמְיָהוּ", "Prophets", "Jeremiah", "Jeremiah"),
    ("EZK", "Ezekiel", "יְחֶזְקֵאל", "Prophets", "Ezekiel", "Ezekiel"),
    ("HOS", "Hosea", "הוֹשֵׁעַ", "Prophets", "Hosea", "Hosea"),
    ("JOL", "Joel", "יוֹאֵל", "Prophets", "Joel", "Joel"),
    ("AMO", "Amos", "עָמוֹס", "Prophets", "Amos", "Amos"),
    ("OBA", "Obadiah", "עֹבַדְיָה", "Prophets", "Obadiah", "Obadiah"),
    ("JON", "Jonah", "יוֹנָה", "Prophets", "Jonah", "Jonah"),
    ("MIC", "Micah", "מִיכָה", "Prophets", "Micah", "Micah"),
    ("NAM", "Nahum", "נַחוּם", "Prophets", "Nahum", "Nahum"),
    ("HAB", "Habakkuk", "חֲבַקּוּק", "Prophets", "Habakkuk", "Habakkuk"),
    ("ZEP", "Zephaniah", "צְפַנְיָה", "Prophets", "Zephaniah", "Zephaniah"),
    ("HAG", "Haggai", "חַגַּי", "Prophets", "Haggai", "Haggai"),
    ("ZEC", "Zechariah", "זְכַרְיָה", "Prophets", "Zechariah", "Zechariah"),
    ("MAL", "Malachi", "מַלְאָכִי", "Prophets", "Malachi", "Malachi"),
    ("PSA", "Psalms", "תְּהִלִּים", "Writings", "Psalms", "Psalms"),
    ("PRO", "Proverbs", "מִשְׁלֵי", "Writings", "Proverbs", "Proverbs"),
    ("JOB", "Job", "אִיּוֹב", "Writings", "Job", "Job"),
    ("SNG", "Song of Songs", "שִׁיר הַשִּׁירִים", "Writings", "Song of Songs", "Song_of_Songs"),
    ("RUT", "Ruth", "רוּת", "Writings", "Ruth", "Ruth"),
    ("LAM", "Lamentations", "אֵיכָה", "Writings", "Lamentations", "Lamentations"),
    ("ECC", "Ecclesiastes", "קֹהֶלֶת", "Writings", "Ecclesiastes", "Ecclesiastes"),
    ("EST", "Esther", "אֶסְתֵּר", "Writings", "Esther", "Esther"),
    ("DAN", "Daniel", "דָּנִיֵּאל", "Writings", "Daniel", "Daniel"),
    ("EZR", "Ezra", "עֶזְרָא", "Writings", "Ezra", "Ezra"),
    ("NEH", "Nehemiah", "נְחֶמְיָה", "Writings", "Nehemiah", "Nehemia"),
    ("1CH", "1 Chronicles", "דִּבְרֵי הַיָּמִים א", "Writings", "I Chronicles", "Chronicles_1"),
    ("2CH", "2 Chronicles", "דִּבְרֵי הַיָּמִים ב", "Writings", "II Chronicles", "Chronicles_2"),
]

# Books found only in the Septuagint / Vulgate / Peshitta. (USFM id, English name, Peshitta file name)
DEUTEROCANON = [
    ("TOB", "Tobit", "Tobit_A"),
    ("JDT", "Judith", "Judith"),
    ("ESG", "Esther (Greek)", None),
    ("WIS", "Wisdom of Solomon", "Wisdom_of_Solomon"),
    ("SIR", "Sirach", "Sirach"),
    ("BAR", "Baruch", "Baruch"),
    ("LJE", "Letter of Jeremiah", "Letter_of_Jeremiah"),
    ("S3Y", "Prayer of Azariah", None),
    ("SUS", "Susanna", "Susanna"),
    ("BEL", "Bel and the Dragon", "Bel_and_the_Dragon"),
    ("DAG", "Daniel (Greek)", None),
    ("1MA", "1 Maccabees", "Maccabees_1_A"),
    ("2MA", "2 Maccabees", "Maccabees_2"),
    ("3MA", "3 Maccabees", "Maccabees_3"),
    ("4MA", "4 Maccabees", "Maccabees_4"),
    ("1ES", "1 Esdras", "Esdras_3"),
    ("2ES", "2 Esdras", "Esdras_4"),
    ("MAN", "Prayer of Manasseh", "Prayer_of_Manasseh_A"),
    ("PS2", "Psalm 151", None),
    ("ODA", "Odes", "Odes"),
    ("PSS", "Psalms of Solomon", "Psalms_of_Solomon"),
    ("ENO", "1 Enoch", None),
    ("JUB", "Jubilees", None),
    ("2BA", "2 Baruch", "Apocalypse_of_Baruch"),
]

TANAKH_IDS = {b[0] for b in TANAKH}
NAMES = {b[0]: b[1] for b in TANAKH} | {b[0]: b[1] for b in DEUTEROCANON}
SEFARIA_TO_ID = {b[4]: b[0] for b in TANAKH}
PESHITTA_TO_ID = {b[5]: b[0] for b in TANAKH} | {b[2]: b[0] for b in DEUTEROCANON if b[2]}

SECTION_NATIVE = {"Torah": "תּוֹרָה", "Prophets": "נְבִיאִים", "Writings": "כְּתוּבִים"}
GROUP = "Hebrew Bible"
DC_GROUP = "Deuterocanon"


def work_key(book_id: str) -> str:
    return f"bible.{book_id}"


def group_path(book_id: str) -> tuple[str, ...]:
    for b in TANAKH:
        if b[0] == book_id:
            return (GROUP, b[3])
    return (GROUP, DC_GROUP)


# Septuagint/Vulgate Psalm numbering -> Hebrew (Masoretic) chapter and verse.
# Verse offsets are approximate where a psalm is split or joined.
def psalm_lxx_to_mt(ch: int, v: int) -> tuple[int, int]:
    if ch <= 8 or ch >= 148:
        return ch, v
    if ch == 9:
        return (9, v) if v <= 21 else (10, v - 21)
    if 10 <= ch <= 112:
        return ch + 1, v
    if ch == 113:
        return (114, v) if v <= 8 else (115, v - 8)
    if ch == 114:
        return 116, v
    if ch == 115:
        return 116, v + 9
    if 116 <= ch <= 145:
        return ch + 1, v
    if ch == 146:
        return 147, v
    if ch == 147:
        return 147, v + 11
    return ch, v
