# Ancient Texts

One reader app (Android, and Mac via Compose for Desktop) for ancient and sacred texts in their original
languages, the ancient translations and open English translations, with AI translation into English or
first-century Koine Greek (your own Anthropic API key), saved translations, bookmarks, AI chat and search,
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
| World religions | `wrr.db` | `world-religion-reader`, release `library` |

Lexicons are separate downloads too: the ANE lexicon database (Hebrew, Aramaic, Syriac, Greek, Latin, Coptic,
cuneiform) and the world-religion one (Arabic, Sanskrit, Pali, Chinese), from those repositories' `library` releases.

All packs share one schema (groups / works / versions / books / passages / meta, see `pipeline/packs/convert_cts.py`).
The app opens every installed pack and joins them in `data/CombinedLibrary.kt` (`Library`): ids carry the pack's
index in bits 40+, lookups by work key ask every pack. Saved translations, bookmarks and reading positions are
keyed by work key + refs, so they survive pack updates and match across apps.

Word search has two indexes in a pack: `passage_fts` (the English) and `orig_fts` (the Greek, Latin, Hebrew and Aramaic,
without accents and points; `pipeline/packs/index_originals.py`, run on the finished pack). The app folds queries the same
way in `data/OriginalText.kt` and takes a word's other forms from the parsing download.

`.github/workflows/build-packs.yml` builds the Greek and Latin packs (push to `pipeline/packs/**`, monthly, or by hand).
The ANE and world-religion pipelines stay in their own repositories.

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
