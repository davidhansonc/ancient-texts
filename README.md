# Ancient Texts

One reader app (Android, and Mac via Compose for Desktop) for ancient and sacred texts in their original
languages, the ancient translations and open English translations, with AI translation into English
(literal or readable) or first-century Koine Greek (your own Anthropic API key), saved translations (several per
passage if you like), bookmarks, highlights, AI chat and search,
Go to, and open lexicons.

It joins three earlier apps: ANE Reader (`davidhansonc/ane-reader`, whose code this repository continues),
World Religion Reader (`davidhansonc/world-religion-reader`) and Greek Reader (`davidhansonc/greek-reader`).

## Library packs

The texts come in packs, each downloaded on its own from Settings (`app/.../data/Packs.kt`):

| pack | database | published by |
|---|---|---|
| Ancient Near East | `ane.db` | `ane-reader`, release `library` |
| Greek | `greek-pack.db` | this repo, release `pack-greek` (from Greek Reader's `greek.db` + `english.db`) |
| Latin | `latin-pack.db` | this repo, release `pack-latin` (Perseus canonical-latinLit) |
| Church Fathers | `fathers-pack.db` | this repo, release `pack-fathers` (`pipeline/fathers`) |
| Thomas Aquinas | `aquinas-pack.db` | this repo, release `pack-aquinas` (`pipeline/aquinas`) |
| Christian writers | `writers-pack.db` | this repo, release `pack-writers` (`pipeline/christian`) |
| Preachers | `preachers-pack.db` | this repo, release `pack-preachers` (`pipeline/christian`) |
| Orthodox | `orthodox-pack.db` | this repo, release `pack-orthodox` (`pipeline/christian`) |
| Medieval | `medieval-pack.db` | this repo, release `pack-medieval` (`pipeline/christian`) |
| Puritans | `puritans-pack.db` | this repo, release `pack-puritans` (`pipeline/christian`) |
| Evangelists | `evangelists-pack.db` | this repo, release `pack-evangelists` (`pipeline/christian`) |
| Reformers | `reformers-pack.db` | this repo, release `pack-reformers` (`pipeline/christian`) |
| World religions | `wrr.db` | `world-religion-reader`, release `library` |

Lexicons are separate downloads too: the ANE lexicon database (Hebrew, Aramaic, Syriac, Greek, Latin, Coptic,
cuneiform) and the world-religion one (Arabic, Sanskrit, Pali, Chinese), from those repositories' `library` releases.

All packs share one schema (groups / works / versions / books / passages / meta, see `pipeline/packs/convert_cts.py`).
The app opens every installed pack and joins them in `data/CombinedLibrary.kt` (`Library`): ids carry the pack's
index in bits 40+, lookups by work key ask every pack. Saved translations, bookmarks and reading positions are
keyed by work key + refs, so they survive pack updates and match across apps.

Word search has two indexes in a pack: `passage_fts` (the English) and `orig_fts` (the Greek, Latin, Hebrew and Aramaic, and
the French, German and Dutch of the Christian writers, without accents and points; `pipeline/packs/index_originals.py`, run on the finished pack). The app folds queries the same
way in `data/OriginalText.kt` and takes a word's other forms from the parsing download.

`.github/workflows/build-packs.yml` builds the Greek and Latin packs (push to `pipeline/packs/**`, monthly, or by hand).
Text that the manuscripts have and an editor marked as a later addition (TEI `<del>`) is kept in [square brackets]. Footnotes
come from `pipeline/packs/notes/*.tsv` (columns: `read_notes` in `convert_cts.py`): manuscript readings, shown behind a `[v]`,
and ancient quotations and versions of a section.
The ANE and world-religion pipelines stay in their own repositories.

`.github/workflows/build-fathers.yml` builds the Church Fathers pack (push to `pipeline/fathers/**`, or by hand) from
sources at fixed commits (`fetch.sh`): Irenaeus' *Against Heresies* in the old Latin (`data/irenaeus-lat.tsv`, cut out of
page transcriptions of Migne by `irenaeus.py`) with the Greek that others quote as footnotes (`data/irenaeus-grc.tsv`),
Nestorius in Syriac, Greek and Latin (`nestorius.py`), the Vienna edition (CSEL), Migne's Latin Fathers from Corpus Corporum,
the Patristic Text Archive, Migne's Greek Fathers (OCR) and the ANF/NPNF English. `catalogue.py` says which source is
used where two have the same work, `english_map.py` which translation belongs to which work, and which works are borrowed
from the Greek and Latin packs to stand beside their English. `data/greek-corrections.tsv.xz` mends the Greek OCR and
`data/missing-volumes.txt.xz` holds works from volumes that set lacks; both were made from other scans on archive.org by
the scripts in `pipeline/fathers/scans`.

`.github/workflows/build-christian.yml` builds the Christian writers pack (the packs named in `pipeline/christian/packs.txt`, when that file changes, or by hand):
Schaff, Simpson, Murray, Guyon, Penn-Lewis, Austin-Sparks, Hudson Taylor and M. E. Barber. `catalogue.py` lists every book
with its source; `fetch.py` downloads them. CCEL's XML is read by `thml.py` (footnotes included), e-books and Project
Gutenberg by `texts.py`, archive.org's scans by `scan.py`, with the chapter openings kept by hand in `data/chapters`.
Where the archive's own reading is poor (Fraktur, the long s), `pipeline/scans/ocr.py` reads a scan anew with Tesseract:
by hand, results in `data/ocr`, or for the books in `pipeline/scans/rereads.tsv` on GitHub (`reread-scans.yml`, results in
the `scans` release). `repair.py` mends misread words. T. Austin-Sparks is not in the public domain: his texts must stay
unchanged and free, with the statement in `catalogue.py`.

The manuscript readings of Josephus (`pipeline/packs/notes/josephus.tsv`) come from scans of Niese's edition:
`pipeline/josephus/read_scan.py` reads the pages on GitHub, `readings.py` ties each reading to its words in the Greek text.

Footnotes are an optional table of a pack, `notes` (book, section, language, source, text). The reader puts a mark such as
[Gr], or [n] for an author's own notes, after the section, and a tap opens the note (`ui/NotesUi.kt`). Packs without the table work as before.
In split screen the other half has a tab for them, beside those of the other versions, and they follow the text.

## Highlights

Selected words can be highlighted in eight colors and put in groups (topics), as in the Greek Bible app. A tap on a highlight, or
the link in the card of a tapped word, opens it at the bottom of the reader; Highlights… in the ⋮ menu shows or hides each group
and lists what is in it. In e-ink mode each color is a line of its own kind (`ui/HighlightsUi.kt`).

A highlight belongs to one version of a text and is kept by passage and place of the word in it, with the word itself, so it stays
where it is when Hebrew points are hidden or the layout changes, and finds its words again if a pack update changes the text.
They are in `highlights.db` (`data/HighlightStore.kt`): a row for each, with its id, the time of its last change and its JSON; a
removed one stays as a mark, so that two copies can be merged.

## Manuscript readings

Notes whose language is `var-` and the text's language list the other readings of a section, one on each line
("words of the text] reading WITNESSES"). `pipeline/packs/readings.sh` puts them into a finished pack, as the last step but
one of the Greek, Latin, Fathers, Ancient Near East, world, Aquinas, medieval, Reformers, writers and Puritans builds, and fetches its sources
itself:

* `apparatus.py`: the critical notes of the editions in Perseus, First1KGreek, CSEL and the Patristic Text Archive. A note
  is placed by the words around it, not by section numbers, which differ between file and pack. Swete's notes stand
  beside the Septuagint in the Ancient Near East pack. Josephus has his own, in `pipeline/packs/notes`.
* `nt_readings.py`: early manuscripts, the Byzantine text and the Textus Receptus against Westcott and Hort (CNTR).
* `hebrew_readings.py`: ketiv and qere, the Samaritan Pentateuch, and the other manuscripts of Sumerian texts.
* `world_readings.py`: SuttaCentral's variants (Pali, Chinese), the other readings of the Qur'an, and the 1829 manuscript
  and 1830 edition of the Book of Mormon.
* `targum_readings.py`: the variants of Targum Onkelos, and beside it the verse in the other Targums (ETCBC/targum).
* `peshitta_readings.py`: the second Syriac text of Tobit, 1 Maccabees and the Prayer of Manasseh.
* `epic_readings.py`: the Mahabharata's lines that only some manuscripts have, the Gita and Ramayana against the critical
  editions, and the other recensions of the Atharvaveda and Yajurveda (GRETIL).
* `load_readings.py`: readings in `pipeline/packs/data`, taken from scans by scripts that are run by hand: the Vulgate
  (`made_vulgate.py`), Aquinas (`made_leonine.py`), Luther, Wyclif and Bonaventure (`made_later.py`), and Anselm,
  Melanchthon, Calvin, Kempis, Fénelon and Pascal (`made_writers.py`). If those packs'
  sections change, run these again; each says at its top what it needs.
* `own_notes.py`: the footnotes of Teresa, John of the Cross, Catherine and Melanchthon that speak of manuscripts or printings; they are in
  the pack already, and only become readings.
* `letter_key.py`: last, the line "Manuscripts: A Alexandrinus; ..." for the editions whose own list of letters was checked.

Many of the editions were read by machine, so some readings are garbled, and for most editions the letters of the manuscripts
are still unexplained. No free source was found for variants of the Sikh scriptures, the Rigveda or the rest of the Peshitta,
nor for the other later Christian writers. `readings.sh` fails if a reading has no passage to stand at, or if there are fewer than 1,000
(100 for the writers and Puritans packs).

## Early texts of the Book of Mormon

`pipeline/world/sources/mormon_early.py` puts the first edition (1830) and the printer's manuscript (1829-30) beside the
current text in the world-religions pack. Neither has verses, so they are lined up with it word by word during the build;
`notes.lds_early` in `build_report.json` says how much matched and which verses a text lacks. The original manuscript is
not included: its only transcripts are under the terms of the Joseph Smith Papers site and in books under copyright.

## Dead Sea Scrolls beside the Hebrew Bible

`app/src/main/assets/scrolls.db` comes with the app, so it works offline: every verse of the Hebrew Bible that survives
in a scroll, lined up word by word with the Masoretic text. It drives the marks beside the verses, the comparison sheet,
the scroll cards, the chapter overview and reading a single scroll (`data/Scrolls.kt`, `ui/ScrollsUi.kt`).
`pipeline/scrolls/build_scrolls.py` builds it (by hand, about half a minute; see its docstring) from
[ETCBC/dss](https://github.com/ETCBC/dss) (Martin Abegg's transcriptions, CC BY-NC 4.0) and
[openscriptures/morphhb](https://github.com/openscriptures/morphhb) (CC BY 4.0). The background facts are in
`pipeline/scrolls/scroll_info.tsv`: dates mostly after Wikipedia's
[List of the Dead Sea Scrolls](https://en.wikipedia.org/wiki/List_of_the_Dead_Sea_Scrolls) (CC BY-SA), links to the
photographs of the Leon Levy Dead Sea Scrolls Digital Library, and short notes written for the app.

## Sync between devices

Settings → "Sync between devices" keeps bookmarks, highlights and saved translations the same on every device through a **private**
GitHub repository of your own (`ancient-texts-sync`; the app refuses a public one) and a fine-grained token with
Contents: Read and write on that repository only. `data/SyncTable.kt` merges one SQL table with its files by comparing
both with the last state they shared, kept in the same database; `data/Sync.kt` runs it and `data/GitHubRepo.kt` talks to
GitHub. To sync another table, give it keys that are the same on every device, describe it as a `SyncTable` and add it to
`LibraryViewModel.sync`. The API key, the token and the settings are never synced.

## Moving over from the older apps

Settings → "From the older reader apps" → Import a file: the older apps' exports of saved translations and
bookmarks, Greek Reader's `bookmarks.json`, and keys backup files.

## Builds

* `android.yml`: debug APK on every push, published as `ancient-texts.apk` on the `app` release.
* `mac.yml`: Mac app (`ancient-texts-mac.dmg`, Apple Silicon, ad-hoc signed) on the `app` release.

Shared code is in `app/src/main/java` (no `android.*` imports); Android-only code in `app/src/androidMain/java`;
desktop in `desktop/src/main/kotlin`. The Kotlin package is still `app.anereader`, so changes from `ane-reader`
merge cleanly; the application id is `app.ancienttexts` and links are `ancienttexts://open?w=&b=&r=`
(`anereader://` and `religionreader://` links open here too).
