# 0266 — Reading slice 8: declared-reference index across XML and RSRC files

Specification only (issue #1185, iteration 0266). No product code, test, benchmark or protocol file is changed. No LabVIEW was run: nothing here says what a declared string means in LabVIEW, and every result of the command keeps `native.*` `unexecuted`/`unverified` and `overall_reading` `unverified`.

**Basis (all pinned by sha256).** The accepted reading-method design (#1086; `benchmark/protocol.md` `## Reading method: owner acceptance`, which accepts **no** reader implementation); reading slice 5 spec `docs/research/0259-reading-slice5-spec.md` sha256 `bce6e9a4eadf5c8876a32b32878af4622a18e4d486611f17394ce895838e79f3` (declared strings, bounded RSRC parse); reading slice 7 spec `docs/research/0264-reading-slice7-spec.md` sha256 `2c5ef1043c52524ef134a3e2fdbfaee89f49225b851d26560d70df38d8692d95` (members, `run_member` spy, `## Gaps` :190-204); the study `docs/research/0258-reading-direction.md` sha256 `4c2a9ee7ea2af338630e0ed67a72a568ad2a0e1c61ad7be78b4eabdf6149449f` (:54 ranked the XML reference inventory second); slice 4 spec `0256` sha256 `649b9e7a3dd606b1efb480d5c3b077b8477e6b2c3f32604dbfc7bc608c13b52c` (locator form). Reviews: #1182 (slice 7, VERDICT CLEAR, findings carried below), #1172 (slice 6).

**Code pinned at spec time** (the verification command compares these): `src/lvagent/xmlread.py` `05c0c041…ec0`, `rsrcread.py` `e5a9f50c…9c9`, `xmlmember.py` `3c614ce8…ac4`, `cli.py` `78fa10cf…f59`, `family.py` `880affe9…681e`, `docs/product/cli.md` `31dc3064…a4bd`, `tests/rsrc_support.py` `aea8b7e7…bcf2` (prefix and suffix only; the full values are in the verification command of #1185). Corpus: Actor Framework commit `371c631c16155d88f02be11a953e4964d7452fd8` (`@environment/readiness.json`), repository fixtures `benchmark/real-project-0107/original.lvproj` (sha256 `1d5e140df788ce1f91c89241bbdb1227c5e4cc6fdf6efbbd820974bbe6082dcf`) and the nine `docs/research/poc/pair/fixtures/*.vi`.

## Scope

**What the slice is.** One read-only command, `find-declared-references NAME --manifest PATH`, answering "which of these files declare a reference to NAME". It serves two named goal tasks (`goal/goal.md`, `## Uzgodnione zasady sukcesu`, third bullet): finding a project's dependencies and the effects of a typedef change need the reverse question that slices 1-7 (one file or member at a time) cannot answer. It lists **declared strings only**: XML `Item` declarations of `.lvproj/.lvlib/.lvclass` (slice 1 parse) and the clear-text strings of `.vi/.vim/.ctl` (slice 5 parse and string rules). A hit is never a resolved dependency, a callee identity, a load order, or a claim that a typedef change breaks a caller.

**Decisions, each with its measured reason** (numbers in `## Measurements`):

| # | Decision | Reason |
|---|---|---|
| D1 | Input is a **manifest** JSON file `{"files": [{"path", "sha256"}, ...]}` (`--manifest PATH`), not `FILE... --expect-sha256 HEX...` | The 480 Actor Framework files as `PATH=HEX` arguments are 97,996 bytes; the manifest is 110,487 bytes. A command line that long exceeds the 32,767-character Windows `CreateProcess` limit (general knowledge, **not measured here**; LabVIEW is a Windows tool). Two parallel positional lists (`FILE...` then `HEX...`) pair by position and a misplaced hash would read as `original-hash`. Slice 1 already has a JSON `--case`. |
| D2 | Match rule: a string **equals** NAME. XML `Item`: `name` (whole `@Name`), `name-segment` (one of the `:`-separated segments of `@Name`, when `@Name` has a `:`), `url-basename` (text after the last `/` of `@URL`). RSRC: a slice 5 string (`pascal-scan` or `u32-text`) equal to NAME. Never a substring, never a path match | A substring rule would count `Message.lvclass` inside `Abstract Message.lvclass`; over 7 names the raw byte search found 92 occurrences inside longer `STRG` description text and, for the one qualified NAME, 2 inside longer `Item` names (`## Measurements`). Segments are needed because a parent link is `Item Name="Message Maker.lvlib:Message Scripter.lvclass"` and a linker string is stored one segment per string. A last-segment-only rule finds 6 XML hits for the library name `Actor Framework.lvlib`; the segment rule finds 35. URL basename splits on `/` only: 0 of 907 `Item` URLs in the corpus contain a backslash (a Windows-written file may; see `## Gaps`) |
| D3 | Case-**sensitive** by default; `--ignore-case` folds ASCII `A-Z` only, on both sides | In the corpus 4 of 950 name groups have two spellings (`Tracing`/`tracing`, `Support`/`support`, `Classes`/`classes`, `Split Text Into Words.vi`/`Split Text into Words.vi`); for the last, case-sensitive finds 4 hits in 1 file and `--ignore-case` 9 hits in 3 files, so a silent default fold or a silent exact match would each mislead. The result echoes `ignore_case`, and every hit carries the stored text, so the caller sees the spelling |
| D4 | Hit envelope: one hit per matching `Item` (fields `rules`, `item_type`, `name`, `url`, `locator`) and one hit per matching RSRC string (`block`, `id`, `offset`, `length`, `rule`, `text`); every hit has `path`, `family`, `file_index` | One hit per `Item` (not per attribute) because 100% of the 11 project URL rows of `0134` match on both `name` and `url-basename` of the same `Item`; the `locator` is the slice 3 outline locator of the `Item`, so `read-xml-outline --under LOCATOR` and `read-xml-values` continue from it |
| D5 | Bounds: 2000 files, 134,217,728 total bytes (128 MiB), 16 MiB per file (`rsrcread.MAX_SIZE`), 4 MiB manifest, NAME 1-128 characters. **No bound on hits**: the list is paged (`--offset`, `--limit` 1-1000, default 200) like slices 3 and 5 | The largest measured run (480 files, 7,873,984 bytes) takes 0.15 s and 28 MiB peak; 16 copies (7,680 files, 125,983,744 bytes) take 1.31 s scan and 156 MiB peak, so time is linear (about 10 ms/MB) and memory is the bytes held (all inputs are held to hash them before any parse). 128 MiB keeps the peak near 160 MiB. Hits are bounded by the string count of the files, counted always, built only for the page |
| D6 | Zip members are **out** (a later slice) | 273 `.vi/.ctl/.vim/.lvlib/.lvclass/.lvproj` members sit in 4 of the 11 zip-like files of the checkout (`.vip` 168, three `.zip` 20+7+78), so there is demand. But a member entry needs four more manifest fields (`container_sha256`, `member_index`, `member_path`, `member_sha256`) and a container bound: one container is 22,852,906 bytes (over the 16 MiB bound) and slice 7 `## Gaps` :197 left the container bound open (`xmlmember.py:138-139`). Deciding both here would grow a slice that already has a new input form |
| D7 | Path existence lookup is **out** | 0134: of 11 project URL rows one had a source candidate and ten were absent from the bounded checkout (LLB members or non-checkout `vilib`). On the Actor Framework itself, 504 of 554 relative URLs exist when resolved against the file path itself and **0** when resolved against the file's directory: the base rule is a LabVIEW convention this slice would have to assume. A lookup also reads paths that no hash pins, breaking the "every input is hashed first" design. The caller can check a URL with `ls` after reading the `url` |
| D8 | Any file that cannot be read **refuses the whole command** (first failure in manifest order wins); no partial index | An index that silently drops a file turns "no hit" into a false claim. Measured: none of the 480 files fails (so the refusal costs nothing on this corpus) |
| D9 | New module `src/lvagent/refindex.py`; slices 1-7 modules (`xmlread`, `rsrcread`, `xmlmember`, `xmloutline`, `rsrccompare`) are not changed | The slice 6 precedent (`rsrccompare.py`); keeps the pins above equal and makes "byte-identical" checkable |

**Non-goals.** No zip members; no path lookup; no `.llb`, `.lvlibp`, `.vit/.ctt/.gbl/.glb`; no heap, diagram or type decoding; no transitive closure; no write; no network; no pylavi, pylabview or `inspect_vi` import in product code.

## Interface

```
PYTHONPATH=src python3 -B -m lvagent find-declared-references NAME --manifest PATH [--ignore-case] [--offset N] [--limit N]
```

- `NAME`: 1 to 128 characters, none of `/`, `\`, or a control character (`U+0000..U+001F`, `U+007F`); otherwise `usage`. A `:` is allowed: a NAME with `:` can only equal a whole `@Name`. A non-ASCII NAME matches XML text only (a binary string is ASCII by the slice 5 rule); the result still says `status` `read`.
- `--manifest PATH`: a regular file (`os.lstat`, symlinks refused), at most 4,194,304 bytes, UTF-8 JSON (a leading BOM is tolerated), exactly `{"files": [ {"path": STR, "sha256": 64 hex} , ... ]}` with 1 to 2000 entries and no other key at either level. `path` is used as given (no resolution, no glob, relative to the working directory; echoed unchanged). Hex case is not significant. Two entries with the same path string, or two paths that are the same file (`os.path.samestat` of the `lstat` results), are `manifest-invalid`.
- `--ignore-case`, `--offset` (integer from 0, default 0), `--limit` (1 to 1000, default 200; paging the **hit list** only).
- `--expect-sha256`, `--case`, `--locator`, `--under`, `--member-*` and any unknown option or extra positional are `usage` (exit 1). Argparse prefix abbreviations are accepted as for every other command (#1172 info 6, unchanged).
- Read-only: every file is opened with `open(path, "rb")`, read once into memory, never written; no temporary file; no network call; the manifest is read once.

**Match rules** (equality of whole strings, after the optional ASCII fold):

| rule | applies to | holds when |
|---|---|---|
| `name` | `Item/@Name` | the whole value equals NAME |
| `name-segment` | `Item/@Name` | the value contains `:` and one of its `:`-separated segments equals NAME |
| `url-basename` | `Item/@URL` | the text after the last `/` equals NAME (the whole value when it has no `/`); `\` is not a separator |
| `pascal-scan` | `LIvi`, `LIbd`, `LIfp`, `LIBN`, `TITL` payloads | a string of `rsrcread.pascal_spans` equals NAME (bytes, after the fold) |
| `u32-text` | `STRG` payload | `rsrcread.u32_text` equals NAME |

Only `<Item>` elements are looked at, at any depth, in document order (pre-order); other elements (`Property` values such as `NI.Lib.ContainingLib`), comments, `Bin` text, `VITS`, `VINS`, heap blocks and strings under 4 characters are **not** searched. One `Item` is one hit with `rules` listing every rule that holds, in the table order.

**Check order** (the first failing check decides; nothing is hashed or parsed after it):
1. Arguments (`usage`), NAME shape.
2. Manifest: `lstat` regular (`path-not-regular-file`), size, read, UTF-8, JSON shape, entry shape, duplicate path strings (`manifest-invalid`); then the count (`too-many-files`).
3. Stat pass, manifest order: `lstat` regular (`path-not-regular-file`), size over 16 MiB (`file-too-large`), same-file duplicates (`manifest-invalid`); then the running total of sizes (`total-too-large`). No file is opened yet.
4. **Hash pass**, manifest order, for each file: read, sha256, family by `family.detect_index` (`unsupported-family`), compare with the manifest hash (`original-hash`). **Every input is read and hashed before any parse** (a spy test: zero calls of `xmlread.parse_xml_bytes` and `rsrcread.parse` when any hash fails).
5. Parse pass, manifest order: XML by `xmlread.parse_xml_bytes` (`encoding-unsupported`, `not-well-formed`, `unknown-save-version`), RSRC by `rsrcread.parse` (the `rsrc-*` reasons); the file is scanned right after its own parse.

**`family.detect_index(path, head)`** (new, `family.py`): extension `.vi/.vim/.ctl` → `rsrc-binary` supported (any bytes; a non-RSRC file is refused later by `rsrc-bad-magic`, like slice 5); `.lvproj/.lvlib/.lvclass` → that family supported unless the bytes start with `RSRC` (then unsupported, as `detect_read`); anything else (`.llb`, `.lvlibp`, `.zip`, `.vit`, `.txt`, no extension) → `unsupported-family` with one new gap text naming the supported extensions and saying zip members and other RSRC extensions are not read. `detect`, `detect_read`, `detect_rsrc_read` and every existing gap text are unchanged.

**Result.** The slice 1 object with a 17th field `references` (a new constructor `refindex.new_index_result(command, path)`: `xmlread.new_result(command, path)` plus `references: None`, `version_declaration.attribute` `null`, `limits` replaced by the index text; `xmlread.py` is not edited). `family`, `sha256`, `size` are `null` and `path` is `null` on success; `values` is `[]`, `case` `null`. On a refusal `path` is the path of the failing file (or of the manifest for a manifest reason), `sha256` and `size` are set when known, the message of a file reason starts `files[<i>]: ` (zero-based manifest position), and `references` is `null`. `limits` states: no LabVIEW was run; a hit is a declared string, not a resolved dependency, callee, class membership, load order or the effect of a change; the search covers `Item` declarations and the five string blocks only; no hit means this scan found no equal string in these files.

`references` has, in order:
- `name`, `ignore_case` (bool), `rules` (`["name","name-segment","url-basename","pascal-scan","u32-text"]`).
- `manifest`: `path`, `sha256` (of the manifest bytes, for provenance), `size`, `files`.
- `summary`: `files`, `bytes`, `by_family` (`lvproj`, `lvlib`, `lvclass`, `rsrc-binary`: file counts, all four keys), `files_with_hits`, `hits`, `xml_hits`, `rsrc_hits`.
- `files`: every file with at least one hit, in manifest order: `file_index`, `path`, `family`, `size`, `sha256`, `hits`. Complete on every page (at most 2000 entries).
- `hits`: `total_entries`, `offset`, `limit`, `returned`, `next_offset` (`null` at the end) and `entries` in manifest order, within a file in document order (XML) or table order and increasing offset (RSRC, the slice 5 order). Entry keys, XML: `file_index`, `path`, `family`, `kind` `"xml-item"`, `locator` (`/Library/Item[5]/Item[1]`), `rules`, `item_type`, `name`, `name_preview`, `name_utf8_sha256`, `url`, `url_preview`, `url_utf8_sha256`; `name`/`url` is the attribute text, `null` when absent, and `null` when over 128 characters with `*_preview` (first 40 characters) and `*_utf8_sha256` set (otherwise those two are `null`). Entry keys, RSRC: `file_index`, `path`, `family` `"rsrc-binary"`, `kind` `"rsrc-string"`, `block`, `id`, `offset` (file offset of the first text byte), `length`, `rule`, `text` (the stored text).
- `note`: fixed text "declared strings, not resolved dependencies".

**Exit codes.** 0 `read`; 1 `error`: `usage`, `path-not-regular-file`, `manifest-invalid`, `internal`; 2 `refused`: `too-many-files`, `total-too-large`, `file-too-large`, `original-hash`, `not-well-formed`, `encoding-unsupported`, `unknown-save-version`, and the eight slice 5 `rsrc-*` reasons; 3 `refused`: `unsupported-family`. `internal`: any exception inside the command gives status `error`, reason `internal`, `path` the manifest path, the 17-field object, no traceback (the `cli.py:481-488` handler extended to the new command).

**Slices 1-7 unchanged.** `READ_COMMANDS` gains the new name; `_new_read_result` returns `refindex.new_index_result` for it; every other branch of `cli.main` is untouched. One output of an existing path changes by design: the `usage` message of an **unknown command** lists the valid commands, and the list gains `find-declared-references` at the end (test R16 states the exact new text). All other existing outputs stay byte-identical (tests R16 and the unchanged existing suite).

**Files the implementation may change** (inside `src/lvagent/`, `tests/`, `docs/product/cli.md` only):
- `src/lvagent/refindex.py` (new), `src/lvagent/cli.py` (subparser, `READ_COMMANDS`, dispatch, `_new_read_result`), `src/lvagent/family.py` (`detect_index` and one gap text).
- `docs/product/cli.md` (a `## Reading slice 8` section after slice 7; carried item C4).
- `tests/refs_support.py` (new: synthetic builders, `run_index` spy), `tests/test_read_refs_cases.py`, `tests/test_read_refs_refusals.py`, `tests/test_read_refs_corpus.py` (new).
- `tests/rsrc_support.py` (carried C1, C2), `tests/test_read_rsrc_member_refusals.py` (C2, C3), `tests/test_read_rsrc_compare_refusals.py` (C5, C6, C7).
No other file; no import of pylavi, pylabview or `inspect_vi` from product code (pylavi only inside tests, from the prepared cache, skipping the whole test when absent).

## Refusals

Reused rows keep the slice 1, 5 and 7 reason, exit code and message wording; a file-scoped message gets the prefix `files[<i>]: `. `Path` is the top-level `path` of the result.

| Reason | Exit | New? | Byte-level trigger | Path |
|---|---|---|---|---|
| `usage` | 1 | reused | NAME empty, 129 characters, containing `/`, `\`, byte `0x00`..`0x1F` or `0x7F`; no `--manifest`; `--limit 0`, `--limit 1001`, `--offset -1`; `--expect-sha256`, `--case`, `--under`, `--member-index` given; an unknown option; two positionals | `null` |
| `path-not-regular-file` | 1 | reused | the manifest or a listed file is missing, a directory or a symlink (`lstat` mode not `S_ISREG`) | that path |
| `manifest-invalid` | 1 | **new** | manifest over 4,194,304 bytes; bytes not UTF-8 (`FF FE`, `80`); not JSON; top level not an object with exactly the key `files`; `files` not an array or `[]`; an entry not an object with exactly `path` and `sha256`; `path` not a string, `""` or containing `\u0000`; `sha256` not `[0-9A-Fa-f]{64}`; the same path string twice; two paths with equal `st_dev`/`st_ino` | the manifest (same-file: the second path) |
| `too-many-files` | 2 | **new** | `len(files) == 2001` (checked after the shape check, before any `lstat` of a listed file) | the manifest |
| `file-too-large` | 2 | reused | a listed file of 16,777,217 bytes (`size` set, `sha256` `null`) | that file |
| `total-too-large` | 2 | **new** | after the stat pass the running sum of sizes exceeds 134,217,728 (nine files of 16,777,216 bytes: the sum reaches 150,994,944 at the ninth, `size` 16,777,216, `sha256` `null`); no file was opened | the file at which the sum first exceeds |
| `unsupported-family` | 3 | reused (new gap text) | extension not in `.vi .vim .ctl .lvproj .lvlib .lvclass`, or an XML-extension file starting `RSRC` | that file; `family` and `gap` set |
| `original-hash` | 2 | reused | the sha256 of the bytes read differs from the manifest value | that file |
| `encoding-unsupported`, `not-well-formed`, `unknown-save-version` | 2 | reused | slice 1 triggers: BOM `FF FE`/`FE FF`/`00 00 FE FF` or a NUL in the first 200 bytes; a declared non-UTF-8 encoding; a parse error; a root without `LVVersion` | that file |
| `rsrc-truncated`, `rsrc-bad-magic`, `rsrc-unknown-version`, `rsrc-bounds`, `rsrc-table`, `rsrc-block-range`, `rsrc-block-limit`, `rsrc-block-overlap` | 2 | reused | slice 5 triggers, unchanged (`rsrcread.parse`) | that file |
| `internal` | 1 | reused | any exception after argument parsing | the manifest |

Not reused (no meaning here): `nested-archive`, `case-invalid`, `case-mismatch`, `locator-invalid`, `container-invalid`, `member-*`, `write-failed`, `file` reasons of slice 6 (`left:`/`right:` prefixes).

## Tests

All tests use `python3 -B`. Synthetic files are built in the test (no environment). Corpus tests call `rs.require_cache(self)` first and skip **as a whole** (`self.skipTest`), never skipping subtests and asserting a total. Every result, usage results included, passes `assert_refs_no_native_claim` (new, built on `assert_rsrc_no_native_claim`: `native.*` unexecuted/unverified, `overall_reading` `unverified`, the words "No LabVIEW was run", "not resolved dependencies" in `limits`, none of the keys `resolved`, `callee`, `correct`, `verdict`, `meaning`). The helper `run_index(test, argv, inputs, watch)` follows `run_member` (`tests/rsrc_support.py:796-826`): empty `TMPDIR` that must stay empty, `OpenSpy` and an `io.open` spy asserting no write-mode open, sha256 of every input unchanged, **and the listing of every directory in `watch` (default: the parents of `inputs` and the manifest) equal before and after** (carried C1).

Synthetic files (`tests/refs_support.py`), exact bytes:
- `lib.lvlib` (634 bytes, sha256 `e55579eb729bbf164fb68a0eb2ca7c4b018d51676350c52d51c8bd6f8eefd455`): UTF-8 BOM, then `<?xml version='1.0' encoding='UTF-8'?>`, `<Library LVVersion="20008000">`, a `Property` `NI.Lib.ContainingLib` with text `Foo.lvclass`, and in this order seven top-level `Item`s: 1 `Name="Foo.lvclass" Type="LVClass" URL="../Foo/Foo.lvclass"`; 2 `Name="Bar.lvlib:Foo.lvclass" Type="Parent" URL="x/Foo.lvclass.bak"`; 3 `Name="Other.vi" Type="VI" URL="..\Win\Foo.lvclass"`; 4 `Name="foo.lvclass" Type="LVClass" URL="foo.lvclass"`; 5 `Name="Folder" Type="Folder"` holding `Item` `Name="Inner" Type="VI" URL="../Foo.lvclass"`; 6 `Name="Foo.lvclass.vi" Type="VI" URL="Foo.lvclass.vi"`; 7 `Name="NoUrl:Foo.lvclass:Zed.vi" Type="VI"` (no URL). One tab per level, `\n` line ends, final `</Library>\n`. Full source in the Appendix (`synth.py`).
- `f.vi` (468 bytes, sha256 `f0bb250d8b744dc736c7b313e2d325dd7b257b7e6394e1dfddab9c4136e35697`), `su.build` of: `LIvi` id 0 = `0B Foo.lvclass`, `00`, `14 Abstract Foo.lvclass`, `09 Bar.lvlib`, `0B Foo.lvclass`; `LIBN` = `0B Foo.lvclass`; `LIfp` = `00 Foo.lvclass` (no length byte); `TITL` = `0B Foo.lvclass`; `STRG` = UInt32 `11` + `Foo.lvclass`; `VITS` = `0B Foo.lvclass`; `LVSR` = 8 zero bytes.

| id | Test | Exact expected values |
|---|---|---|
| R1 | NAME `Foo.lvclass`, manifest `[lib.lvlib, f.vi]` | exit 0, `status` `read`; `summary` `files` 2, `bytes` 1102, `by_family` `{lvproj 0, lvlib 1, lvclass 0, rsrc-binary 1}`, `files_with_hits` 2, `hits` 9, `xml_hits` 4, `rsrc_hits` 5. XML entries in order: `/Library/Item[1]` rules `[name,url-basename]`; `/Library/Item[2]` `[name-segment]`; `/Library/Item[5]/Item[1]` `[url-basename]`; `/Library/Item[7]` `[name-segment]`. RSRC entries (`block`, `id`, `offset`, `length`, `rule`): `LIvi 0 37 11 pascal-scan`, `LIvi 0 81 11 pascal-scan`, `LIBN 0 97 11 pascal-scan`, `TITL 0 129 11 pascal-scan`, `STRG 0 148 11 u32-text`. Not hits (asserted by absence): the `Property` text, `Foo.lvclass.bak`, the backslash URL, `Foo.lvclass.vi`, `foo.lvclass`, `Abstract Foo.lvclass`, the `LIfp` run, `VITS` |
| R2 | NAME `foo.lvclass` without and with `--ignore-case`; `FOO.LVCLASS` with it | without: 1 hit, `/Library/Item[4]` `[name,url-basename]`, 0 RSRC hits. With the flag (either spelling): 5 XML hits (Items 1, 2, 4, 5/1, 7 with the R1 rules and Item 4 `[name,url-basename]`) and the same 5 RSRC hits as R1 (stored text `Foo.lvclass`), `ignore_case` true |
| R3 | segments and qualified names: NAME `Bar.lvlib`; `Zed.vi`; `Bar.lvlib:Foo.lvclass`; `Foo.lvclass:Zed.vi` | `Bar.lvlib`: `/Library/Item[2]` `[name-segment]` and `LIvi 0 71 9`. `Zed.vi`: `/Library/Item[7]` `[name-segment]` only. `Bar.lvlib:Foo.lvclass`: `/Library/Item[2]` `[name]`, 0 RSRC hits. `Foo.lvclass:Zed.vi`: 0 hits (a NAME with `:` equals a whole `@Name` only) |
| R4 | NAME `Nothing.vi` | exit 0, `status` `read`, `hits.total_entries` 0, `entries` `[]`, `next_offset` `null`, `files` `[]`, `files_with_hits` 0 |
| R5 | envelope | 17 keys in the slice 1 order with `references` last; `family`, `sha256`, `size`, `path` `null`; `values` `[]`; `references` keys in the order of `## Interface`; entry key sets exactly as listed for the two kinds; a `url` of 129 characters gives `url` `null`, `url_preview` of 40 characters, `url_utf8_sha256` of the UTF-8 bytes; `name` absent gives `null` and `null` fingerprints |
| R6 | paging on R1: `--limit 3 --offset 2`; `--limit 9`; `--offset 9` | entries 2-4 (`/Library/Item[5]/Item[1]`, `/Library/Item[7]`, `LIvi 0 37`), `returned` 3, `next_offset` 5, `total_entries` 9; `--limit 9`: `returned` 9, `next_offset` `null`; `--offset 9`: `returned` 0, `next_offset` `null`; `files` and `summary` identical on every page |
| R7 | manifest order | manifest `[f.vi, lib.lvlib]` gives the 5 RSRC entries first (`file_index` 0), then the 4 XML entries (`file_index` 1); `files` lists `f.vi` then `lib.lvlib` |
| R8 | check order (spy) | manifest `[lib.lvlib (right hash), f.vi (hash 64 × `0`)]` gives exit 2 `original-hash`, `path` of `f.vi`, message prefix `files[1]: `, and `xmlread.parse_xml_bytes` and `rsrcread.parse` are called **0** times (so the first file was not parsed before the second hash failed). Manifest `[bad hash a, bad hash b]` reports `files[0]`. A `.zip` file listed after a bad hash: the first failure (`original-hash` of index 0) wins; listed before it, `unsupported-family` (exit 3) wins |
| R9 | stat pass before reads | an unreadable-size case: `[good.vi, missing.vi]` gives `path-not-regular-file` for `missing.vi` and `good.vi` is **never opened** (`OpenSpy.touched` false for `good.vi` except `lstat`) |
| R10 | `manifest-invalid` rows | one subtest per trigger listed in the `## Refusals` row, each `exit 1`, `reason` `manifest-invalid`, `references` `null`, `path` as stated; the oversize case is a sparse 4,194,305-byte file |
| R11 | `too-many-files` and `total-too-large` | 2001 entries naming one non-existent path: exit 2 `too-many-files`, no listed path is `lstat`-ed; 2000 entries (distinct copies of one small file) pass the count check and the run proceeds. Nine sparse files of 16,777,216 bytes (`os.truncate`): exit 2 `total-too-large`, `path` the ninth, `size` 16,777,216, no listed file opened; eight such files (exactly 134,217,728 bytes) pass this check (a slow test: the eight files are then read; mark it so). One of 16,777,217 bytes: `file-too-large`, `size` 16,777,217, `sha256` `null` |
| R12 | family and per-file parse refusals | `.zip`, `.llb`, `.lvlibp`, `.txt`: exit 3 `unsupported-family` with `gap` set; `.lvlib` starting `RSRC`: exit 3; `.vi` with bytes `PK\x03\x04…`: exit 2 `rsrc-bad-magic`; `.lvlib` with UTF-16 BOM: `encoding-unsupported`; unclosed tag: `not-well-formed`; root without `LVVersion`: `unknown-save-version`; `su.c8_file()` as `.vi`: `rsrc-block-overlap` in under 5 s; each message starts `files[<i>]: ` and `path` is that file |
| R13 | `usage` | every `usage` trigger of `## Refusals` gives exit 1, `reason` `usage`, `path` `null`, the 17-field object with `references` `null`, and passes `assert_refs_no_native_claim` |
| R14 | `internal` (carried C3 pattern) | with `refindex` scan function patched to raise `RuntimeError("boom")`: exit 1, `reason` `internal`, `status` `error`, `path` the manifest path, 17 fields, message `RuntimeError: boom` |
| R15 | read-only and no temp file | `run_index` on R1, R4 and one refusal: inputs and watched directories unchanged, `TMPDIR` empty, no write-mode open; and `ast`-parsing `refindex.py` finds no import of `pylavi`, `pylabview`, `inspect_vi`, `socket`, `urllib`, `subprocess`, `tempfile` |
| R16 | slices 1-7 unchanged | with working directory the repository root, stdout of these argv (paths exactly as written, relative to the repository root, `base.py` in the Appendix) has exactly this length and sha256 (measured on `main` 97bcb8f3): `read-xml-values original.lvproj --expect-sha256 1d5e140d… --locator /Project/@LVVersion` exit 0, 1373 bytes, `e3d6e341c592eb65596b105fa9527fe78427bbff3691e0b4b3ac97c32e3d3a01`; `read-xml-outline original.lvproj --expect-sha256 … --limit 5` exit 0, 2182, `9f638d29d91f8e7d723be13f5b0aae1746ed2df29094bbdfe5297dc41a121e04`; `read-rsrc-inventory …/add-normal.vi --expect-sha256 …` exit 0, 11004, `061469a6bac3792a849abbec40c02404a688893b5a0fbf7389f478ac3477d55b`; `read-rsrc-compare add-normal.vi add-separate.vi …` exit 0, 27410, `ca09006c08dead8cacaa7533ec87ce7ceab95f48e8a629f7bcd8d1958b5124bf`; `read-rsrc-inventory` alone (usage) exit 1, 1112, `5f9ef3e75f585450b012a23c3cada37e7b71170cd319ba295da36c59f81ab505`; `read-xml-values` with expected hash `0`×64 exit 2, 1264, `250c6439851d94942f78292c718f58274445a1c03d512c021f40d073993ff539`. The unknown command `no-such-command` (exit 1, 1717 bytes before) now has the message `argument command: invalid choice: 'no-such-command' (choose from set-property-text, read-xml-values, read-xml-inventory, read-xml-member-values, read-xml-member-inventory, read-xml-outline, read-xml-member-outline, read-rsrc-inventory, read-rsrc-member-inventory, read-rsrc-compare, find-declared-references)`. The pins of `xmlread.py`, `rsrcread.py`, `xmlmember.py`, `xmloutline.py`, `rsrccompare.py` are unchanged. Existing tests that prove it: `tests/test_read_cli.py`, `test_read_outline_cli.py`, `test_read_rsrc_cli.py`, `test_read_rsrc_member_cli.py`, `test_read_rsrc_compare_cli.py`, `test_read_member_cli.py`, `test_cli.py`, all run unchanged (424 tests; 47 whole-test skips without the environment, per #1182) plus the new tests |
| R17 | determinism | two runs of R1 give identical stdout bytes |
| R18 | repository project vs the independent 0134 inventory (never skips: repo files) | for each of the 11 declarations of `docs/research/0134-project-dependency-bytes.json` (`name`, `url`), NAME = `name` on `benchmark/real-project-0107/original.lvproj` gives exactly 1 hit with `url` equal to the declared `url` and rules `[name,url-basename]`: 11/11. NAME `Actor.lvclass` over the lvproj and the nine fixture VIs: 0 hits; the nine fixture VIs give 0 RSRC hits for any name (they hold 0 declared strings) |
| R19 | corpus, needs the cache; skips as a whole | the 480-file Actor Framework manifest (every `.lvproj/.lvlib/.lvclass/.vi/.vim/.ctl` outside `.git`, sorted by `os.walk` with sorted directory and file names): `files` 480, `bytes` 7,873,984, `by_family` `{lvproj 5, lvlib 12, lvclass 48, rsrc-binary 415}`. Per name (`xml_hits`/`rsrc_hits`/`files_with_hits`, from `## Measurements`): `Actor.lvclass` 6/265/62; `Message.lvclass` 15/167/58; `Actor Framework.lvlib` 35/368/170; `Message Priority.ctl` 1/48/19; `Launch Nested Actor.vi` 1/6/3; `Actor Framework.lvlib:Actor.lvclass` 3/0/3; `Get LV Class Name.vi` 4/26/17; `Error Cluster From Error Code.vi` 4/54/29; `No Such Reference.vi` 0/0/0; `actor.lvclass` 0/0/0, and with `--ignore-case` 6/265/62 |
| R20 | corpus agreement with a test-side second method; skips as a whole | for each R19 name, per file: XML hits equal the multiset of `(name, url, rules)` of a regex scan of `<Item …>` start tags (no ElementTree); RSRC hit count equals the count of NAME occurrences preceded by a byte equal to `len(NAME)` inside the payloads of the five blocks (plus `STRG`) returned by `pylavi.file.Resources.load`; expected `480/480` files agree per name and 0 disagreements; the test also asserts the raw-byte counts of `## Measurements` (e.g. `Actor.lvclass` 296 raw occurrences in the binary files, 265 declared) so a change of the reason classes is visible |
| R21 | cost, needs the cache; skips as a whole | the 480-file run finishes in under 5 s of wall time (measured 0.15 s) and the stdout of the default page is under 400,000 bytes (measured 98,456 bytes for the prototype envelope) |

## Measurements

All run with `python3 -B`; prototype `proto.py` (Python stdlib plus `lvagent.xmlread.parse_xml_bytes`, `rsrcread.parse/pascal_spans/u32_text`) and independent second method `ref.py` (regex over the raw text for XML, pylavi `Resources.load` payloads for RSRC; no ElementTree, no `lvagent` import) are in the Appendix. Names were fixed **before the first run** in `names.txt` (listed in the Appendix). Corpus A: the Actor Framework checkout at commit `371c631c…` (480 files: 5 `.lvproj`, 12 `.lvlib`, 48 `.lvclass`, 405 `.vi`, 1 `.vim`, 9 `.ctl`; 7,873,984 bytes; median file 11,582, largest 187,260). Corpus B: the repository fixtures (1 `.lvproj`, 9 `.vi`; 50,379 bytes).

**Agreement.** 10 names × 2 corpora × 2 case modes = 40 runs; per run every file is compared (A 480, B 10): **9,800 of 9,800 file comparisons agree, 0 disagreements** (`results.json`, `ndis` 0 in all 40). Case-sensitive rows, corpus A (`xml/rsrc` hits; files with hits; agreeing files; raw XML occurrences of NAME as text: in a matching `Item` attribute / in an `Item` attribute that is only a substring / outside any `Item` attribute; raw occurrences in the binary files):

| NAME | xml/rsrc hits | files | agree | raw XML: match / substring / outside | raw RSRC |
|---|---|---|---|---|---|
| `Actor.lvclass` | 6 / 265 | 62 | 480/480 | 10 / 0 / 4 | 296 |
| `Message.lvclass` | 15 / 167 | 58 | 480/480 | 30 / 0 / 2 | 198 |
| `Actor Framework.lvlib` | 35 / 368 | 170 | 480/480 | 41 / 0 / 35 | 594 |
| `Message Priority.ctl` (typedef) | 1 / 48 | 19 | 480/480 | 2 / 0 / 0 | 55 |
| `Launch Nested Actor.vi` | 1 / 6 | 3 | 480/480 | 2 / 0 / 0 | 9 |
| `Actor Framework.lvlib:Actor.lvclass` | 3 / 0 | 3 | 480/480 | 3 / 2 / 0 | 20 |
| `Get LV Class Name.vi` | 4 / 26 | 17 | 480/480 | 8 / 0 / 0 | 26 |
| `Error Cluster From Error Code.vi` | 4 / 54 | 29 | 480/480 | 8 / 0 / 0 | 55 |
| `No Such Reference.vi` (no hit) | 0 / 0 | 0 | 480/480 | 0 / 0 / 0 | 0 |
| `actor.lvclass` (case) | 0 / 0 (ci 6 / 265) | 0 (ci 62) | 480/480 | 0 / 0 / 0 | 0 |

Corpus B (case-sensitive): `Actor Framework.lvlib` 1 hit (the lvproj, `url-basename` and `name`), `Get LV Class Name.vi` 1, `Error Cluster From Error Code.vi` 1, every other name 0; 10/10 agree in every row. Against the **independent 0134 inventory** (`0134-project-dependency-bytes.json`, 11 `Item/@URL` rows, made without this tool): 11 of 11 declarations are found, each once, with its declared `url` and rules `[name,url-basename]`.

**Every disagreement-like difference has a reason** (these are not errors; the agreement above compares declared hits, the raw search is the broader net): (a) XML, `outside` (e.g. 35 for `Actor Framework.lvlib`): the text sits in a `Property` value (`NI.Lib.ContainingLib`, `NI.Lib.ContainingLibPath`) or `Bin`/genealogy text, not an `Item` attribute; (b) XML `substring` (2 for the qualified NAME): `Name="A.lvlib:B.lvclass:C.vi"` contains it but no segment or whole name equals it; (c) RSRC, 7 names (`Actor.lvclass`, `Message.lvclass`, `Actor Framework.lvlib`, `Message Priority.ctl`, `Launch Nested Actor.vi`, `Get LV Class Name.vi`, `Error Cluster From Error Code.vi`): 1,233 raw occurrences, of which **934 are declared** (`LIvi` 223, `LIfp` 267, `LIBN` 127, `LIbd` 317 at a length-byte boundary; equal to the command's 934 hits) and **299 are not**: `VITS` 198 (a block slice 5 does not scan: it holds `_OriginalInstancePath` and similar text), `STRG` inside longer text 92, `VINS` 6, `LIds` 1, outside any payload 2. The `VITS` block is therefore a **known blind spot** of this index (`## Gaps`).

**Case.** 950 name groups (all `Item` names, segments, URL basenames and slice 5 strings of corpus A, folded); 4 have two spellings: `Tracing`/`tracing`, `Support`/`support`, `Classes`/`classes`, `Split Text Into Words.vi`/`Split Text into Words.vi`. `Split Text Into Words.vi`: case-sensitive 4 hits in 1 file, `--ignore-case` 9 hits in 3 files. Maximum lengths: `@Name` 81, `@URL` 151 (so the 128-character rule applies to a real URL), slice 5 string 52.

**Cost.** Largest run measured, corpus A (480 files, 7,873,984 bytes): read 0.011 s, scan 0.08 s, end-to-end in-process 0.098 s, whole process 0.151 s (hit name) and 0.149 s (no hit), peak 28 MiB RSS, default page 98,456 bytes of JSON for `Actor.lvclass` (271 hits, `files` 62 entries, 200 entries returned). Scaled copy (16×, distinct bytes): 7,680 files, 125,983,744 bytes: scan 1.31 s, peak 156 MiB RSS, 4,336 hits; ×8 (3,840 files, 62,991,872 bytes) scan 0.63 s. **Hits per name** (corpus A, case-sensitive, in the order of `names.txt`): 271, 182, 403, 49, 7, 0, 0, 3, 30, 58; at most 21 (`Actor.lvclass`), 10 (`Message.lvclass`), 22 (`Actor Framework.lvlib`) in one file. **A bound is needed** on files, total bytes and manifest size (memory is the bytes held, time is linear): it refuses in `too-many-files` (2001), `total-too-large` (over 134,217,728) and `manifest-invalid` (manifest over 4 MiB). **No bound on hits**: output is paged and only the requested page is built.

**Other measured facts used by the decisions.** The eight most common `Item` types in the corpus (`Type` attribute): `VI` 716, `LVClass` 52, `Class Private Data` 47, `Folder` 40, `Library` 36, `Parent Libraries` 32, `Parent` 32, `Document` 10; every one of the 1,003 `Item`s has `Name` and `Type`, 907 have `URL` (554 relative, 353 starting with `/`), none has `\` in a URL. URLs: 554 relative ones, 504 exist against the file path itself, 0 against its directory (D7). Zip-like files: `.vip` 1, `.zip` 5, `.vsix` 2, `.docx` 2 open as zip; `Actor Framework.lvlibp` is not a zip (`BadZipFile`); readable members 273; largest member 303,104 bytes, largest container 22,852,906 bytes (D6).

## Carried corrections

Implementation items (review #1182 findings and the #1172/#1181/#1182 discoveries). Each is a test or documentation change; no command behaviour changes.

| # | Source | Where | Correction |
|---|---|---|---|
| C1 | #1182 f1 (low, M11) | `tests/rsrc_support.py:796-826` (`run_member`) | Add a `watch` argument (default: the parent directories of `inputs`) and compare `listing(dir)` before and after the command inside `run_member`, so a directory created or renamed by any M1-M9 command is seen; the new `run_index` reuses it. Test: a command patched to `os.mkdir` in a watched directory makes `run_member` fail |
| C2 | #1182 f2 (low, M7/M11) | `tests/test_read_rsrc_member_refusals.py:264` (C8 row, `inputs=[]`) | Pass `inputs=[path]` so the container hash is checked around the C8 command; keep `spy.call_count == 2` by binding the real `hashlib.sha256` at import in `rsrc_support.sha256_bytes` (the helper's own hashing then does not reach the spy installed at `:262`) |
| C3 | #1182 f3 (low, M10) | `tests/test_read_rsrc_member_refusals.py` (new test), path under test `src/lvagent/cli.py:483-488` | Add a test that patches `rsrcread.inventory` to raise and asserts exit 1, `reason` `internal`, `status` `error`, 18 fields, top-level `path` the container |
| C4 | #1182 f5 (info) | `docs/product/cli.md:381` | Replace "A container, a nested archive or an `.llb` is not read: an `.llb` container name is not special (zip bytes under it read like any zip, RSRC bytes under it are `container-invalid`)" by wording that does not contradict itself: "A nested archive is not read; a real LLB (RSRC bytes) is `container-invalid`, and a container named `.llb` is not special (zip bytes under it read like any zip)" |
| C5 | #1172 f1 (low, C11) | `tests/test_read_rsrc_compare_refusals.py:222-258` (C8 tests) | Pass the `result` of both C8 tests (`:230`, `:253`) through `assert_compare_no_native_claim` |
| C6 | #1172 f2 (low, C12) | `tests/test_read_rsrc_compare_refusals.py:32-43` (`call`) and `tests/rsrc_support.py:590-605` (`run_main_checked`) | Check the workspace and fixture listings and the sentinel after every command, via the `watch` argument of C1 |
| C7 | #1181/#1182 discovery | `tests/test_read_rsrc_compare_refusals.py:35,37` | `open(left, "rb").read()` and `open(right, "rb").read()` leave files open (the full run prints `ResourceWarning`): use `pathlib.Path(left).read_bytes()` |

The implementation also adds the `## Reading slice 8` section to `docs/product/cli.md` (exit-code table, reasons, the `limits` words).

## Gaps

- **No LabVIEW was run.** Nothing in this document or the prototype executes, opens or loads a VI, project, library or class in LabVIEW. A hit is a **declared string**: not a resolved dependency, not the identity of a callee, not a load order, not a class or library membership, and not a statement that a typedef change breaks or does not break a caller. "No hit" says only that this scan found no equal string in these files.
- **Corpus bias.** One framework (Actor Framework, MIT, commit `371c631c…`: 480 files; of 907 URLs 554 are relative and 353 start with `/`; no backslash) plus ten repository fixtures (nine of which hold no declared string). Real projects with `vilib`/`user.lib` URLs, LLB members, Windows-written `\` separators, non-ASCII names or very long files are not measured. The 0134 project is the only absolute-URL case.
- **Blind spots by design.** `VITS` (198 raw occurrences of 7 names), `VINS`, the heap (compressed, undecoded), `Property` values and `Bin` text, strings under 4 characters and non-ASCII (`non_ascii_candidates`) are not searched; an `Item` without `Name` or `URL` contributes nothing for the missing attribute. Typedef references that exist only inside type or diagram data are invisible; `.ctl` files are read, but usage of a typedef in another VI appears only if its name is in a linker string.
- **Whole-command refusal.** One file with a bad container, no `LVVersion`, or a non-UTF-8 prolog blocks the whole index (D8). A per-file "unreadable" status would give a usable partial answer but makes absence ambiguous; the choice is open for the reviewer.
- **Backslash and UNC.** `url-basename` splits on `/` only. Measured: 0 backslashes in 907 URLs, but the claim "LabVIEW URLs use `/`" is not verified outside this corpus.
- **Members and containers.** Zip members, `.llb`, `.lvlibp` and the container size bound (`xmlmember.py:138-139`, slice 7 `## Gaps` :197; one container in the checkout is 22,852,906 bytes) are unchanged and out of scope; see D6.
- **Path existence.** Out (D7). The fact that 504 of 554 relative URLs exist only against the file path itself is a measurement on one corpus, not a statement about how LabVIEW resolves a URL.
- **Windows command-line limit.** The 32,767-character limit behind D1 is general knowledge, not measured in this environment.
- **Reference independence.** The second method shares the match **definitions** (spec rules) and the corpus with the prototype; it does not share code. Agreement shows the implementation of the rules is consistent, not that the rules capture every reference. pylavi `Resources.load` supplied the payloads; the 934/1,233 split used the product's block table only for classification.
- **Slice 1-7 defects.** None found that changes this slice. Noted only: the existing `usage` message of an unknown command lists all commands, so the new command changes it by design (R16); the unclosed files at `tests/test_read_rsrc_compare_refusals.py:35,37` are in C7; `audit/metrics/__pycache__/context_growth.cpython-314.pyc` is tracked in git (#1182 discovery, not touched).
- **Acceptance.** The accepted reading-method design accepts **no** reader implementation (`benchmark/protocol.md` `## Reading method: owner acceptance`); the command stays unreviewed product code until the owner decides. A review of this spec and then one `implementation` task come next.

## Appendix: prototype and second method (stdlib only, not product code)

Pre-registered names (`names.txt`, one per line, written before the first run): `Actor.lvclass`, `Message.lvclass`, `Actor Framework.lvlib`, `Message Priority.ctl`, `Launch Nested Actor.vi`, `No Such Reference.vi`, `actor.lvclass`, `Actor Framework.lvlib:Actor.lvclass`, `Get LV Class Name.vi`, `Error Cluster From Error Code.vi`. Run from the repository root with `LABVIEW_ENVIRONMENT` set; the scripts expect the helper files in `.session/m/` (adjust the paths) and `names.txt` as listed. `run.py` prints the agreement table, `more.py` and `more2.py` the case, raw-classification, URL, zip and scaling numbers, `proto_cli.py` and `cost2.py` the cost numbers, `base.py` the slice 1-7 baseline hashes, `synth.py` the synthetic expectations.

### proto.py

```python
"""Prototype of find-declared-references (slice 8 spec). Not product code. Uses slice 1 and 5 parsers."""
import hashlib, os, struct, sys, time, collections
sys.path.insert(0, 'src')
from lvagent import family, rsrcread, xmlread

XML_EXT = {'.lvproj', '.lvlib', '.lvclass'}
RSRC_EXT = {'.vi', '.vim', '.ctl'}


def read_all(paths):
    """Hash pass: every file read once into memory, then hashed (no parse)."""
    data = {}
    for p in paths:
        st = os.lstat(p)
        assert st.st_size <= rsrcread.MAX_SIZE, p
        with open(p, 'rb') as f:
            data[p] = f.read()
    return data


def item_hits(root, name, cf):
    """Pre-order walk; locator of the Item element, rule labels that hold."""
    key = (lambda s: s.casefold()) if cf else (lambda s: s)
    want = key(name)
    out = []
    stack = [(root, '/' + root.tag)]
    while stack:
        el, path = stack.pop()
        if el.tag == 'Item':
            n, u = el.get('Name'), el.get('URL')
            rules = []
            if n is not None and key(n) == want:
                rules.append('name')
            if n is not None and ':' in n and any(key(s) == want for s in n.split(':')):
                rules.append('name-segment')
            if u is not None and key(u.rsplit('/', 1)[-1]) == want:
                rules.append('url-basename')
            if rules:
                out.append((path, rules, el.get('Type'), n, u))
        counts = collections.Counter()
        kids = []
        for ch in el:
            counts[ch.tag] += 1
            kids.append((ch, f'{path}/{ch.tag}[{counts[ch.tag]}]'))
        stack.extend(reversed(kids))
    return out


def rsrc_hits(raw, name, cf):
    try:
        want = name.encode('ascii')
    except UnicodeEncodeError:
        return []
    if cf:
        want = want.lower()
    out = []
    container, blocks = rsrcread.parse(raw)
    for b in blocks:
        payload = raw[b['offset']:b['offset'] + b['length']]
        if b['type'] in rsrcread.PASCAL_BLOCKS:
            for i, n in rsrcread.pascal_spans(payload):
                s = payload[i:i + n]
                if (s.lower() if cf else s) == want:
                    out.append((b['type'], b['id'], b['offset'] + i, n, 'pascal-scan'))
        elif b['type'] == 'STRG':
            t = rsrcread.u32_text(payload)
            if t is not None and (t.casefold() == name.casefold() if cf else t == name):
                out.append((b['type'], b['id'], b['offset'] + 4, len(t), 'u32-text'))
    return out


def run(name, data, cf=False):
    """Parse pass in input order. Returns {path: ('xml'|'rsrc', hits)}."""
    res = {}
    for p, raw in data.items():
        ext = os.path.splitext(p)[1].lower()
        if ext in RSRC_EXT:
            res[p] = ('rsrc', rsrc_hits(raw, name, cf))
        else:
            r = xmlread.new_result('x', p)
            root, ref = xmlread.parse_xml_bytes(r, raw)
            assert root is not None, (p, ref[0]['reason'])
            res[p] = ('xml', item_hits(root, name, cf))
    return res
```

### ref.py

```python
"""Second method for the slice 8 prototype: regex over the raw text for XML, pylavi payloads for RSRC.
Written separately from proto.py: no ElementTree, no lvagent import."""
import collections, html, os, re, sys

ITEM = re.compile(r'<Item((?:\s+[\w:.-]+\s*=\s*"[^"]*")*)\s*/?>')
ATTR = re.compile(r'([\w:.-]+)\s*=\s*"([^"]*)"')
PASCAL = ('LIvi', 'LIbd', 'LIfp', 'LIBN', 'TITL')


def load_pylavi():
    root = os.environ['LABVIEW_ENVIRONMENT'] + '/pylavi'
    sys.path.insert(0, root)
    import pylavi.file
    return pylavi.file


def ref_xml(raw, name, cf):
    """Counter of (name, url, rules) for Items, plus raw-byte classification of NAME occurrences."""
    text = raw.decode('utf-8-sig')
    k = (lambda s: s.casefold()) if cf else (lambda s: s)
    want = k(name)
    hits = collections.Counter()
    spans = []  # (start, end, kind) of Name / URL attribute values of every Item
    for m in ITEM.finditer(text):
        attrs = {}
        base = m.start(1)
        for a in ATTR.finditer(m.group(1)):
            attrs[a.group(1)] = html.unescape(a.group(2))
            spans.append((base + a.start(2), base + a.end(2), a.group(1), html.unescape(a.group(2))))
        n, u = attrs.get('Name'), attrs.get('URL')
        rules = []
        if n is not None and k(n) == want:
            rules.append('name')
        if n is not None and ':' in n and want in [k(s) for s in n.split(':')]:
            rules.append('name-segment')
        if u is not None and k(u.split('/')[-1]) == want:
            rules.append('url-basename')
        if rules:
            hits[(n, u, tuple(rules))] += 1
    # raw search: where does every occurrence of NAME fall
    hay = text.casefold() if cf else text
    needle = want
    cls = collections.Counter()
    pos = hay.find(needle)
    while pos >= 0:
        kind = 'outside-item-attribute'
        for s, e, a, v in spans:
            if s <= pos < e:
                if a == 'Name':
                    ok = k(v) == want or want in [k(x) for x in v.split(':')]
                elif a == 'URL':
                    ok = k(v.split('/')[-1]) == want
                else:
                    ok = None
                kind = 'item-other-attribute' if ok is None else f'item-{a}-' + ('match' if ok else 'substring')
                break
        cls[kind] += 1
        pos = hay.find(needle, pos + 1)
    return hits, cls


def ref_rsrc(path, raw, name, cf, pf):
    """Count of NAME at a pascal boundary in the payloads pylavi returns; raw occurrences in the file."""
    nb = name.encode('latin-1', 'replace')
    k = (lambda b: b.lower()) if cf else (lambda b: b)
    want = k(nb)
    res = pf.Resources.load(path)
    in_blocks = 0
    by_block = collections.Counter()
    for t in res.types():
        tname = t if isinstance(t, str) else t.decode('latin-1')
        for rid, _, payload in res.get_resources(t):
            pk = k(payload)
            if tname in PASCAL:
                p = pk.find(want)
                while p >= 0:
                    if p >= 1 and payload[p - 1] == len(nb) and len(nb) >= 4:
                        in_blocks += 1
                        by_block[tname] += 1
                    p = pk.find(want, p + 1)
            elif tname == 'STRG':
                if len(payload) >= 4 and int.from_bytes(payload[:4], 'big') == len(nb) \
                        and k(payload[4:4 + len(nb)]) == want:
                    in_blocks += 1
                    by_block[tname] += 1
    rk = k(raw)
    raw_total, p = 0, rk.find(want)
    while p >= 0:
        raw_total += 1
        p = rk.find(want, p + 1)
    return in_blocks, raw_total, by_block
```

### run.py

```python
import collections, json, os, sys, time
sys.path.insert(0, '.session/m'); sys.path.insert(0, 'src')
import proto, ref

EXTS = ('.lvproj', '.lvlib', '.lvclass', '.vi', '.vim', '.ctl')
af = os.environ['LABVIEW_ENVIRONMENT'] + '/actor-framework'


def corpus(root, skip=()):
    out = []
    for r, d, f in os.walk(root):
        d[:] = sorted(x for x in d if x != '.git' and not x.startswith('.session'))
        for n in sorted(f):
            if n.lower().endswith(EXTS):
                out.append(os.path.join(r, n))
    return out


names = [l.rstrip('\n') for l in open('.session/m/names.txt')]
pf = ref.load_pylavi()
corpora = {'AF': corpus(af), 'REPO': ['benchmark/real-project-0107/original.lvproj'] +
           sorted(os.path.join('docs/research/poc/pair/fixtures', n)
                  for n in os.listdir('docs/research/poc/pair/fixtures') if n.endswith('.vi'))}
out = {}
for cname, paths in corpora.items():
    t0 = time.perf_counter()
    data = proto.read_all(paths)
    t_read = time.perf_counter() - t0
    total = sum(len(v) for v in data.values())
    fam = collections.Counter(os.path.splitext(p)[1].lower() for p in paths)
    print(f'## {cname}: files={len(paths)} bytes={total} read_s={t_read:.3f} ext={dict(fam)}')
    for cf in (False, True):
        for name in names:
            t0 = time.perf_counter()
            res = proto.run(name, data, cf)
            t_run = time.perf_counter() - t0
            hits = sum(len(h) for _, h in res.values())
            hf = sum(1 for _, h in res.values() if h)
            fx = sum(len(h) for k, h in res.values() if k == 'xml')
            fr = sum(len(h) for k, h in res.values() if k == 'rsrc')
            agree = compared = 0
            dis = []
            rawcls = collections.Counter()
            rsrc_raw = rsrc_blk = 0
            for p, raw in data.items():
                kind, h = res[p]
                compared += 1
                if kind == 'xml':
                    rh, cls = ref.ref_xml(raw, name, cf)
                    rawcls.update(cls)
                    mine = collections.Counter((n, u, tuple(r)) for _, r, _, n, u in h)
                    ok = mine == rh
                    if not ok:
                        dis.append((p, 'xml', sum(mine.values()), sum(rh.values())))
                else:
                    inb, rawt, byb = ref.ref_rsrc(p, raw, name, cf, pf)
                    rsrc_raw += rawt
                    rsrc_blk += inb
                    ok = inb == len(h)
                    if not ok:
                        dis.append((p, 'rsrc', len(h), inb, rawt))
                agree += ok
            key = f'{cname}|{"ci" if cf else "cs"}|{name}'
            out[key] = dict(hits=hits, hit_files=hf, xml_hits=fx, rsrc_hits=fr, agree=agree,
                            compared=compared, run_s=round(t_run, 3), rawcls=dict(rawcls),
                            rsrc_raw=rsrc_raw, rsrc_in_blocks=rsrc_blk, dis=dis[:10], ndis=len(dis))
            print(f'{key:70s} hits={hits:5d} files={hf:3d} xml={fx:4d} rsrc={fr:5d} agree={agree}/{compared} '
                  f'rawcls={dict(rawcls)} rsrc_raw={rsrc_raw} t={t_run:.2f}s')
json.dump(out, open('.session/m/results.json', 'w'), indent=1)
```

### more.py

```python
import collections, json, os, sys, time, zipfile, resource
sys.path.insert(0, '.session/m'); sys.path.insert(0, 'src')
import proto, ref
from lvagent import rsrcread, xmlread
import xml.etree.ElementTree as ET

af = os.environ['LABVIEW_ENVIRONMENT'] + '/actor-framework'
EXTS = ('.lvproj', '.lvlib', '.lvclass', '.vi', '.vim', '.ctl')
paths = []
allfiles = []
for r, d, f in os.walk(af):
    d[:] = sorted(x for x in d if x != '.git')
    for n in sorted(f):
        p = os.path.join(r, n)
        allfiles.append(p)
        if n.lower().endswith(EXTS):
            paths.append(p)
data = proto.read_all(paths)

# 1. case: declared strings that differ only by case
groups = collections.defaultdict(set)
maxlen = collections.Counter()
for p, raw in data.items():
    ext = os.path.splitext(p)[1].lower()
    if ext in proto.RSRC_EXT:
        c, blocks = rsrcread.parse(raw)
        for b in blocks:
            pl = raw[b['offset']:b['offset'] + b['length']]
            if b['type'] in rsrcread.PASCAL_BLOCKS:
                for i, n in rsrcread.pascal_spans(pl):
                    s = pl[i:i + n].decode('ascii'); groups[s.casefold()].add(s); maxlen['rsrc'] = max(maxlen['rsrc'], n)
    else:
        root = ET.fromstring(raw)
        for it in root.iter('Item'):
            for v in (it.get('Name'), (it.get('URL') or '').split('/')[-1]):
                if v:
                    for s in v.split(':'):
                        groups[s.casefold()].add(s)
            maxlen['name'] = max(maxlen['name'], len(it.get('Name') or ''))
            maxlen['url'] = max(maxlen['url'], len(it.get('URL') or ''))
multi = {k: v for k, v in groups.items() if len(v) > 1}
print('case: distinct casefold groups', len(groups), 'groups with >1 spelling', len(multi))
print(' examples', [sorted(v) for v in list(multi.values())[:6]])
print(' max lengths', dict(maxlen))

# 2. raw occurrence classification for RSRC (names from pre-registered list)
names = [l.rstrip('\n') for l in open('.session/m/names.txt')]
cls = collections.Counter()
for name in names[:5] + names[8:10]:
    nb = name.encode()
    for p, raw in data.items():
        if os.path.splitext(p)[1].lower() not in proto.RSRC_EXT:
            continue
        c, blocks = rsrcread.parse(raw)
        k = raw.find(nb)
        while k >= 0:
            where = 'outside-payload'
            for b in blocks:
                if b['offset'] <= k < b['offset'] + b['length']:
                    pl = raw[b['offset']:b['offset'] + b['length']]
                    rel = k - b['offset']
                    if b['type'] in rsrcread.PASCAL_BLOCKS:
                        where = f"{b['type']}-boundary" if rel >= 1 and pl[rel - 1] == len(nb) else f"{b['type']}-inside-longer-string"
                    elif b['type'] == 'STRG':
                        where = 'STRG-' + ('whole' if rel == 4 and int.from_bytes(pl[:4], 'big') == len(nb) else 'inside-text')
                    else:
                        where = 'other-block-' + b['type']
                    break
            cls[where] += 1
            k = raw.find(nb, k + 1)
print('rsrc raw classification (7 names)', dict(cls))

# 3. URL existence relative to file directory (AF xml)
tot = ex = 0
for p, raw in data.items():
    if os.path.splitext(p)[1].lower() in proto.RSRC_EXT:
        continue
    root = ET.fromstring(raw)
    for it in root.iter('Item'):
        u = it.get('URL')
        if u is None or u.startswith('/'):
            continue
        tot += 1
        ex += os.path.exists(os.path.normpath(os.path.join(os.path.dirname(p), u)))
print('relative URLs', tot, 'exist relative to file dir', ex)

# 4. zip containers
zc = collections.Counter(); zm = 0
for p in allfiles:
    if p.lower().endswith(('.zip', '.vip', '.vsix', '.docx', '.lvlibp')):
        try:
            with zipfile.ZipFile(p) as z:
                zc[os.path.splitext(p)[1]] += 1
                for i in z.infolist():
                    if i.filename.lower().endswith(EXTS): zm += 1
        except Exception as e:
            zc['bad-' + os.path.splitext(p)[1]] += 1
print('zip-like containers', dict(zc), 'members with read extensions', zm)

# 5. scaling and memory
for reps in (1, 8):
    t0 = time.perf_counter()
    big = {f'{i}/{p}': v for i in range(reps) for p, v in data.items()}
    t1 = time.perf_counter(); res = proto.run('Actor.lvclass', big, False); t2 = time.perf_counter()
    print(f'scale x{reps}: files={len(big)} bytes={sum(map(len, big.values()))} run_s={t2 - t1:.2f} hits={sum(len(h) for _, h in res.values())}')
print('peak RSS MiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
sizes = sorted(len(v) for v in data.values())
print('largest file bytes', sizes[-1], 'median', sizes[len(sizes) // 2])
```

### more2.py

```python
import collections, os, sys, zipfile
sys.path.insert(0, '.session/m'); sys.path.insert(0, 'src')
import proto
from lvagent import rsrcread
import xml.etree.ElementTree as ET
af = os.environ['LABVIEW_ENVIRONMENT'] + '/actor-framework'
EXTS = ('.lvproj', '.lvlib', '.lvclass', '.vi', '.vim', '.ctl')
tot = ex = 0
paths = []
for r, d, f in os.walk(af):
    d[:] = sorted(x for x in d if x != '.git')
    for n in sorted(f):
        p = os.path.join(r, n)
        if n.lower().endswith(('.lvproj', '.lvlib', '.lvclass')):
            root = ET.parse(p).getroot()
            for it in root.iter('Item'):
                u = it.get('URL')
                if u is None or u.startswith('/'):
                    continue
                tot += 1
                ex += os.path.exists(os.path.normpath(os.path.join(p, u)))
        if n.lower().endswith(('.zip', '.vip', '.vsix', '.docx', '.lvlibp')):
            paths.append(p)
print('relative URLs', tot, 'exist when resolved against the file path itself', ex)
for p in paths:
    try:
        with zipfile.ZipFile(p) as z:
            c = collections.Counter(os.path.splitext(i.filename)[1].lower() for i in z.infolist())
            big = max((i.file_size for i in z.infolist()), default=0)
            print(p[len(af):], os.path.getsize(p), {k: v for k, v in c.items() if k in EXTS}, 'entries', len(z.infolist()), 'max member', big)
    except Exception as e:
        print('bad', p[len(af):], type(e).__name__)
# VITS sample
raw = open(next(os.path.join(r, 'Actor Core.vi') for r, d, f in os.walk(af) if 'Actor Core.vi' in f), 'rb').read()
c, bl = rsrcread.parse(raw)
for b in bl:
    if b['type'] == 'VITS':
        print('VITS', b['id'], b['length'], raw[b['offset']:b['offset'] + 120])
```

### synth.py

```python
"""Synthetic files of the slice 8 tests (the test builds the same bytes) and their expected hits."""
import os, sys, json, hashlib
sys.path.insert(0, '.session/m'); sys.path.insert(0, 'src'); sys.path.insert(0, 'tests')
import proto, ref
import rsrc_support as su

LIB = (b"\xef\xbb\xbf<?xml version='1.0' encoding='UTF-8'?>\n"
       b'<Library LVVersion="20008000">\n'
       b'\t<Property Name="NI.Lib.ContainingLib" Type="Str">Foo.lvclass</Property>\n'
       b'\t<Item Name="Foo.lvclass" Type="LVClass" URL="../Foo/Foo.lvclass"/>\n'
       b'\t<Item Name="Bar.lvlib:Foo.lvclass" Type="Parent" URL="x/Foo.lvclass.bak"/>\n'
       b'\t<Item Name="Other.vi" Type="VI" URL="..\\Win\\Foo.lvclass"/>\n'
       b'\t<Item Name="foo.lvclass" Type="LVClass" URL="foo.lvclass"/>\n'
       b'\t<Item Name="Folder" Type="Folder">\n'
       b'\t\t<Item Name="Inner" Type="VI" URL="../Foo.lvclass"/>\n'
       b'\t</Item>\n'
       b'\t<Item Name="Foo.lvclass.vi" Type="VI" URL="Foo.lvclass.vi"/>\n'
       b'\t<Item Name="NoUrl:Foo.lvclass:Zed.vi" Type="VI"/>\n'
       b'</Library>\n')


def pas(s):
    return bytes([len(s)]) + s.encode()


VI = su.build([
    ('LIvi', 0, pas('Foo.lvclass') + b'\x00' + pas('Abstract Foo.lvclass') + pas('Bar.lvlib') + pas('Foo.lvclass')),
    ('LIBN', 0, pas('Foo.lvclass')),
    ('LIfp', 0, b'\x00Foo.lvclass'),                       # no length byte: not a pascal string
    ('TITL', 0, pas('Foo.lvclass')),
    ('STRG', 0, (11).to_bytes(4, 'big') + b'Foo.lvclass'),
    ('VITS', 0, pas('Foo.lvclass')),                       # not a declared-string block
    ('LVSR', 0, bytes(8)),
])
files = {'lib.lvlib': LIB, 'f.vi': VI}
os.makedirs('.session/m/synth', exist_ok=True)
paths = []
for n, b in files.items():
    p = '.session/m/synth/' + n
    open(p, 'wb').write(b)
    paths.append(p)
data = proto.read_all(paths)
print('sizes', {n: len(b) for n, b in files.items()}, {n: hashlib.sha256(b).hexdigest()[:12] for n, b in files.items()})
pf = ref.load_pylavi()
for name in ('Foo.lvclass', 'Bar.lvlib', 'Zed.vi', 'Nothing.vi'):
    for cf in (False, True):
        res = proto.run(name, data, cf)
        for p, (k, h) in res.items():
            print(name, 'ci' if cf else 'cs', os.path.basename(p), k, len(h), [x[:2] if k == 'xml' else x for x in h])
        rh, cls = ref.ref_xml(files['lib.lvlib'], name, cf)
        inb, rawt, byb = ref.ref_rsrc('.session/m/synth/f.vi', files['f.vi'], name, cf, pf)
        print('   ref xml', sum(rh.values()), dict(cls), 'ref rsrc in_blocks', inb, 'raw', rawt, dict(byb))
```

### base.py

```python
import hashlib, io, contextlib, json, sys
sys.path.insert(0, 'src')
from lvagent import cli
fx = 'docs/research/poc/pair/fixtures/'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
lp = 'benchmark/real-project-0107/original.lvproj'
cmds = {
 'S1 values': ['read-xml-values', lp, '--expect-sha256', sha(lp), '--locator', '/Project/@LVVersion'],
 'S3 outline': ['read-xml-outline', lp, '--expect-sha256', sha(lp), '--limit', '5'],
 'S5 inventory': ['read-rsrc-inventory', fx + 'add-normal.vi', '--expect-sha256', sha(fx + 'add-normal.vi')],
 'S6 compare': ['read-rsrc-compare', fx + 'add-normal.vi', fx + 'add-separate.vi', '--expect-left-sha256', sha(fx + 'add-normal.vi'), '--expect-right-sha256', sha(fx + 'add-separate.vi')],
 'S5 usage': ['read-rsrc-inventory'],
 'bad command': ['no-such-command'],
 'S1 refused': ['read-xml-values', lp, '--expect-sha256', '0' * 64, '--locator', '/Project/@LVVersion'],
}
for k, a in cmds.items():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli.main(a)
    s = out.getvalue()
    r = json.loads(s)
    print(f'{k:14s} exit={code} bytes={len(s)} sha256={hashlib.sha256(s.encode()).hexdigest()} reason={r["reason"]}')
    if k == 'bad command': print(r['message'][:300])
```

### proto_cli.py

```python
"""Throwaway end-to-end prototype: python3 -B proto_cli.py NAME MANIFEST.json  -> JSON envelope on stdout."""
import hashlib, json, os, sys, time
sys.path.insert(0, '.session/m'); sys.path.insert(0, 'src')
import proto

name, manifest = sys.argv[1], sys.argv[2]
limit = 200
t0 = time.perf_counter()
files = json.load(open(manifest))['files']
data = {}
for f in files:                      # hash pass: all hashes before any parse
    raw = open(f['path'], 'rb').read()
    assert hashlib.sha256(raw).hexdigest() == f['sha256'], f['path']
    data[f['path']] = raw
res = proto.run(name, data, False)
entries, per_file = [], []
total = 0
for i, (p, (kind, hits)) in enumerate(res.items()):
    if hits:
        per_file.append({'path': p, 'family': kind, 'size': len(data[p]),
                         'sha256': hashlib.sha256(data[p]).hexdigest(), 'hits': len(hits)})
    for h in hits:
        if total < limit:
            if kind == 'xml':
                entries.append({'path': p, 'family': 'lvlib', 'kind': 'xml-item', 'locator': h[0], 'rules': h[1],
                                'item_type': h[2], 'name': h[3], 'url': h[4]})
            else:
                entries.append({'path': p, 'family': 'rsrc-binary', 'kind': 'rsrc-string', 'block': h[0], 'id': h[1],
                                'offset': h[2], 'length': h[3], 'rule': h[4], 'text': name})
        total += 1
out = {'references': {'name': name, 'summary': {'files': len(files), 'hits': total, 'files_with_hits': len(per_file)},
                      'files': per_file, 'hits': {'total_entries': total, 'limit': limit, 'returned': len(entries), 'entries': entries}}}
s = json.dumps(out, indent=2)
sys.stdout.write(s + '\n')
sys.stderr.write(f'wall_s={time.perf_counter() - t0:.3f} json_bytes={len(s)}\n')
```

### cost2.py

```python
import os, resource, sys, time
sys.path.insert(0, '.session/m'); sys.path.insert(0, 'src')
import proto, json
m = json.load(open('.session/m/af-manifest.json'))
data = proto.read_all([f['path'] for f in m['files']])
big = {}
for i in range(16):
    for p, v in data.items():
        big[f'{i}/{p}'] = bytes(bytearray(v))
tot = sum(map(len, big.values()))
t0 = time.perf_counter(); res = proto.run('Actor.lvclass', big, False); t1 = time.perf_counter()
print('files', len(big), 'bytes', tot, 'run_s %.2f' % (t1 - t0), 'hits', sum(len(h) for _, h in res.values()), 'peak RSS MiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
```
