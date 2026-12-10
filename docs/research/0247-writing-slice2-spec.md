# 0247 — Product specification: writing slice 2 (WP2 `.lvlib` `NI.Lib.Version` text)

Issue #1089, 2026-12-10. Specification only: no product code, test, benchmark or protocol file is changed. No session ran LabVIEW; nothing below claims LabVIEW behaviour. Every value comes from a cited line read in this session. `docs/research/0233-writing-product-spec.md` (sha256 prefix `75db1b16`) is not edited; its N9 stays open. The original `.lvlib` is not in the repository and was not readable in this session (no copy was found by search), so no claim here was re-derived from its bytes: all byte facts are quoted from the key.

## Accepted basis

- **Decision.** Merge-acceptance #1086 accepted the bundle merged as `815add88`. The section is `## Writing extension: owner acceptance`, `benchmark/protocol.md:132-161`. Its decision text is `:134`; scope `:136` names six tasks including "`WP2-library-version-text` (one exact `NI.Lib.Version` text substitution in `Core/ActorFramework/AF Specialty Messages.lvlib`; text-only, native validity unexecuted)".
- **Pinned tree.** `:138-147` (the bundle moved the old `:158` to `:161`). `:149` lists what differs from the #995 tree; `:151` the WP2 evidence (draft, key #1038/#1039/#1043/#1044, entry `wp2-entry-0242.md`, dry runs, re-review #1074 CLEAR with N1-N3).
- **Hashes recomputed this session** (`sha256sum`):
  - `benchmark/writing/method.json` `1b4b89f38e330c402e43e709e153763430d7572e656ad4464089bc996eef245d` (equals the pin at `benchmark/protocol.md:139`).
  - `benchmark/writing/wp2-key-0238.json` `12a845f6cc39eddaa866d18dd858152d1992f66bd517851cb4ee9e92aad69b95`. Its status is `proposed-awaiting-separate-check`, `benchmark_ready: false`; protocol.md does not pin this file's hash, and `:157` says the WP2 key stays proposed.
- **Gaps that stay open** (`:153-159`): native #169 (R1c, R3b, R7c); owner material R1d, R3c, R4b; owner decisions R6c, R11, R12; the WP2 native gaps (`:157`); #1074 N2/N3 (`:158`); product anchors not updated (`:159`, handled below).
- **What acceptance does not mean** (`:161`): no thresholds, `benchmark_ready` false, quality unmeasured, no 2024 fallback, three `pending-preparer-freeze` values still open.
- **Authorization.** Writing implementation may be ordered inside accepted tasks (0233, "Accepted basis"). WP2 is now one; `.lvlib` other than the WP2 text is not (`:158`, "Read LVLIB as LVLIB other than the WP2 `NI.Lib.Version` text").

## Slice 2

**What changes.** The existing command `python3 -m lvagent set-property-text FILE --locator XPATH --expect-sha256 HEX --expect-text OLD --new-text NEW [--dry-run]` (`src/lvagent/cli.py:235-252`) also accepts `.lvlib` files. No new flag, no new subcommand. Everything else of slice 1 (atomic write, post-write verify, restore, JSON fields, native fields fixed to `unexecuted`/`unverified`, `overall_writing: unverified`) is unchanged.

**Accepted input (the WP2 contract).** Task entry `benchmark/writing/method.json:757`; contract `:864-891`; key `wp2-key-0238.json:63-93`.
- File: `Core/ActorFramework/AF Specialty Messages.lvlib`, original sha256 `83bd104933f209b839fa8438fbff3e380f6a5ad2e7289e76cb6c38dd1a6287d0`, 1401 bytes (`method.json:867`, key `:53-54`).
- Root: tag `Library`, attribute `LVVersion="20008000"` (`method.json:868-871`). The tool needs only the tag `Library` and the presence of `LVVersion`; the value is a declaration and is reported, never validated as a save version.
- Locator: `./Property[@Name='NI.Lib.Version']` (`method.json:865`), exactly 1 root-level match (`:873`); key also records exactly 1 match anywhere in the tree (key `:71`).
- Element: `Property` `Name="NI.Lib.Version"`, `Type="Str"`, no children, text `1.0.0.0` (`method.json:874-880`), raw bytes `312e302e302e30` equal to the text (key `:74`).
- Change: `1.0.0.0` → `1.1.0.0`; one byte, `30`→`31`, at zero-based offset 1096 counted with the 3-byte BOM, line 5 (`method.json:882-889`; key `:83-92`). Text span `[1094,1101)` (key `:81-83`).
- **Expected output:** sha256 `5c2e4f843a861a18cb8c1257ef9f0b59a269f9ee9e0d484dceb6e510f96b6a92`, 1401 bytes, 1 changed byte (key `:55-56`, `:92`; `method.json:889`). The text key is `proposed-awaiting-separate-check` (`method.json:855`): matching it proves offline text fidelity only.

**Design choices (mine, not LabVIEW facts; the review should confirm).**
- D1. For `.lvlib` the tool does not pin the file hash to WP2's (same as slice 1, where `--expect-sha256` is caller-supplied); it requires the **locator to equal exactly** `./Property[@Name='NI.Lib.Version']`. The label `accepted_task: "WP2-library-version-text"` is set only when hash, locator, OLD `1.0.0.0` and NEW `1.1.0.0` all equal the contract and the edit and self-check passed (as slice 1, `cli.py:187-192`). Stricter alternative: refuse every other hash; rejected here because it makes the tool useless for the other 1.x versions with no accepted-scope gain.
- D2. Property type: `.lvlib` target must be `Type="Str"` (`Int` is refused, R3). `.lvproj` keeps `Type="Int"`. The type is a function of the family, never a flag.
- D3. Text shape (offline-only guard, no LabVIEW basis): OLD and NEW must each match `[0-9]+(\.[0-9]+){3}`; NEW must differ from OLD (`no-op`, W3 `method.json:95`). This also refuses markup (`<`, `&`) so no escaping is needed.
- D4. `check_root`, `find_*_property` and the text check take the family's `(root_tag, property_type, text_pattern)` from `family.py`; the byte-splice and `verify` code are unchanged (they use `Document` spans only).

**Refused inputs (all unchanged and exit 2 unless noted).**
| Input | Result |
|---|---|
| `.lvlib`, locator not exactly the WP2 locator (other property, other path, nested `NI.Lib.Version`) | `refused`, new reason `lvlib-scope`, `gap` = `LIBRARY_SCOPE_GAP` below |
| `.lvlib` item add/remove, creation, any other change | not expressible by this command; same gap text |
| `.lvlib` root not `Library` | `root-precondition` |
| root without `LVVersion` | `unknown-save-version`, gap `limitation-unknown-save-version` (now `method.json:1100`) |
| property `Type` not `Str`, children, text ≠ OLD | `property-precondition` |
| 0 or ≥2 matches (R2), or `NI.Lib.Version` also elsewhere in the tree | `locator-count` |
| hash ≠ `--expect-sha256` (also R1 text already 1.1.0.0, R4 LVVersion 21008000 against the pinned hash) | `original-hash` |
| entity, CDATA, comment, empty-element text | `text-encoding-unsupported` |
| OLD/NEW not a four-part number; NEW = OLD | `new-text-invalid` / `no-op` |
| `.lvclass` | exit 3 `unsupported-family`, `CLASS_GAP`, family-03 (now `method.json:1074`) |
| RSRC magic or extensions `.vi/.ctl/...`; `.lvlibp` and other compiled | exit 3 `unsupported-family`, `RSRC_GAP` / `COMPILED_GAP` (W6) |
| unknown extension | exit 3 `unsupported-family`, `UNKNOWN_GAP` |

**Exit codes.** Unchanged: 0 edited or dry-run, 1 usage/internal/write error, 2 refused, 3 unsupported family. `lvlib` moves from 3 to 0/2.

**Gap texts.**
- `LIBRARY_SCOPE_GAP` (new, replaces `LIBRARY_GAP` in `family.py:24-26`): ".lvlib: only the NI.Lib.Version Str text (WP2-library-version-text, benchmark/writing/method.json:757) is an accepted writing task; other .lvlib properties, item changes and direct creation are uncovered family-04 (benchmark/writing/method.json:1075)". It keeps the substring `family-04` so test T7 still finds it.
- On an accepted-shaped edit with a different hash/text: `coverage` = "no accepted check: .lvlib NI.Lib.Version text other than WP2's 1.0.0.0→1.1.0.0 on the pinned original is not covered; self-check only (benchmark/writing/method.json:757, :1075)". Replace the `.lvproj`-only wording of `NO_COVERAGE` by a per-family text.
- `WP2_COVERAGE`: "WP2-library-version-text: accepted offline text contract (benchmark/writing/method.json:864-891); design only, text key proposed-awaiting-separate-check, native outcomes are a gap."
- `limits` keeps `LIMITS` and also names, for `lvlib`, that the effect of `NI.Lib.Version` is not known (see Gaps).

**JSON.** `family: "lvlib"`, `accepted_task` is `WP2-library-version-text` or `none`; `changes` is `[{offset: 1096, line: 5, removed_hex: "30", inserted_hex: "31"}]` for the WP2 case; `before_text: "1.0.0.0"`, `after_text: "1.1.0.0"`; `version_declaration.value: "20008000"`, `preserved: true`, `authority: declaration-only`.

**Files an implementation may touch** (`execution/profiles.yml` list in 0233): `src/lvagent/cli.py`, `family.py`, `xmltext.py`, `docs/product/cli.md`, `tests/test_refusals.py`, new `tests/test_wp2_edit.py`. No `benchmark/` write.

## Acceptance checks

All run with `python3 -B -m unittest discover -s tests` (never `-t .`, #1074). Stdlib only, no network, `src/` on `sys.path` from `__file__`, never write under `benchmark/`. The original is not in git, so there are two fixtures:
- **synthetic** `.lvlib` built in the test setUp (BOM, XML declaration, root `<Library LVVersion="20008000">`, the Icon `Bin`, `NI.Lib.Version`, `NI.Lib.SourceVersion` properties and two `Item`s, LF endings, final newline), always runs;
- **exact original**: bytes read from `tests/fixtures/` or `$LABVIEW_ENVIRONMENT/actor-framework/Core/ActorFramework/AF Specialty Messages.lvlib` (`wp2-key-0238.json:44`), accepted only when sha256 equals `83bd1049…87d0`. If neither exists the test is **skipped with an explicit reason, and the report must say it was skipped; a skip is not a pass**. A committed fixture needs a licence notice (`method.json` `license_notice_required`, #1074 N3); the implementer's session must have the environment to copy it, otherwise decide this with the owner.

| Test | Asserts |
|---|---|
| T10 WP2 exact edit (original) | locator, hash `83bd…`, OLD `1.0.0.0`, NEW `1.1.0.0`: exit 0, output sha256 `5c2e4f84…6a92`, size 1401, one change `{1096, line 5, 30→31}`, `accepted_task` WP2, native fields `unexecuted`/`unverified`. |
| T11 WP2 edit (synthetic) | same logic on the synthetic fixture: exactly one byte differs, BOM, declaration, LF, final newline, root start tag, Icon `Bin`, `SourceVersion`, both Items byte-identical; `accepted_task` is `none`, coverage says no accepted check. Runs always. |
| T12 dry run | `--dry-run` leaves the file unchanged and reports the same change. |
| T13 WP2 refusals | each exit 2 with reason, file byte-identical: R1 text already `1.1.0.0` (`original-hash` with the pinned hash; `property-precondition` on synthetic); R2 duplicate root-level Property (`locator-count`); R3 `Type="Int"` (`property-precondition`); R4 `LVVersion="21008000"` with the pinned hash (`original-hash`); other locator e.g. `./Property[@Name='NI.Lib.SourceVersion']` (`lvlib-scope`); root `Project` (`root-precondition`); no `LVVersion` (`unknown-save-version`); NEW `1.1` or `x` (`new-text-invalid`); NEW = OLD (`no-op`); entity or CDATA in text (`text-encoding-unsupported`). |
| T14 wrong outputs not produced | the tool's output on the original differs from key W1 (ElementTree serialization), W3 (`1.0.0.1`), W4 (CRLF) and W5 (no final newline) by construction: compare against `wp2-key-0238.json:121-126` hashes. |
| T15 slice 1 intact | the existing WP1 tests (`test_wp1_edit.py`, `test_wp1_controls.py`, `test_cli.py`) pass unchanged; an `.lvproj` locator with `Type="Str"` is still refused. |
| T16 no native claim | every result, including `.lvlib`, has native fields `unexecuted`/`unverified`, never `correct` (as T6). |
| T7 changed | `tests/test_refusals.py:159-165` `test_library_and_class` loops over `A.lvlib` and `A.lvclass` expecting exit 3. Change: keep `A.lvclass` (exit 3, `family-03`) in that test; replace `A.lvlib` by T13 (`.lvlib` is no longer family-refused). Add `Core.lvlibp` still exit 3 (existing `test_packed_library`, `:154`). |
| T17 anchor drift | optional: a test that every `method.json:<line>` cited in `src/`, `docs/product/cli.md` falls inside the intended JSON key (`WP1` contract, `W6`, ...) so the stale anchors below cannot recur (`protocol.md:159`: "no test detects them"). |

`python3 -I benchmark/writing/verify_method.py` is not part of this slice and is not required to change.

## Anchor updates

`method.json` was read at its pinned hash `1b4b89f3…245d`. Slice 1 anchors that are **still correct**: `:627-653` (WP1 `text_contract`; `:653` closes it), `:656-657` (`text_correctness`, `root_version_declaration`), `:663`/`:683` (`overall_writing` planned result / `result_rule`, `:683` still the `result_rule` line), `:608`, `:618`, `:118` (W6 `requirement`). Stale (the matrix rows moved with the WP2 insertion and the family/limitation rows sit at `:1064-1104`):

| File:line | Cites | Now cites |
|---|---|---|
| `src/lvagent/cli.py:33` (`NO_COVERAGE`) | `method.json:838` family-04 | `:1075` |
| `src/lvagent/cli.py:37` (`LIMITS`) | `:859` limitation-missing-runtime | `:1096` |
| `src/lvagent/cli.py:154` | `:863` limitation-unknown-save-version | `:1100` |
| `src/lvagent/family.py:16` | `:830-832` (no WC1/WM1/WM2 keys) | `:1066-1068` (rows `task-WC1-create-vi`, `-WM1-`, `-WM2-`) |
| `src/lvagent/family.py:20` | `:833` (WB1) | `:1069` (`task-WB1-source-rebuild`) |
| `src/lvagent/family.py:23` | `:837` family-03 | `:1074` |
| `src/lvagent/family.py:26` | `:838` family-04 | `:1075` (to be replaced by `LIBRARY_SCOPE_GAP`) |
| `src/lvagent/xmltext.py:108` | `:863` | `:1100` |
| `docs/product/cli.md:16` | `method.json:859` | `:1096` |
| `docs/product/cli.md:73` | `method.json:838` | `:1075` |
| `docs/product/cli.md:103` | `method.json:837-838` | `:1074-1075` |

Not stale (checked): `cli.py:19,29` `:627-653`; `family.py:19` `:118`; `docs/product/cli.md:72,79,82,102,106,121` (`:627-653`, `:656-657`, `:683`, `:118`, `:618`, `:608`). The `family.py:16-20` and `:1066-1069` mapping is by row id, not by guess: the rows are in the `rows` array that begins at `:1065`. Every line was read in this session; the family rows' numeric `:1066-1069` should be re-grepped by the implementer (`grep -n '"id": "task-W' benchmark/writing/method.json`) because the file may move again. New WP2 anchors for the code: task `:757`, contract `:864-891`, key status `:855`, planned results `:892-899`, matrix row `:1071`, lineage row `:1252`.

`docs/product/cli.md` also needs text edits beyond line numbers: title/lead (only `.lvproj`, `:3`), `FILE` row (`:29`), family step (`:41`: "Only `.lvproj`"), `accepted_task` row (`:72`), limits (`:100-106`: remove `.lvlib (family-04)` as wholly refused, add WP2 and the new `lvlib-scope` reason and the `Str` type).

## Gaps

- **WP2 native gap (LabVIEW load, version, build).** No session can run LabVIEW (`protocol.md:157`; key unverified_gaps `:138-144`). Unverified: that LabVIEW opens the edited `.lvlib` without error or conversion; what LabVIEW shows or does with `NI.Lib.Version` `1.1.0.0`; the authority of `LVVersion 20008000` and `NI.Lib.SourceVersion 536903680` (declarations only); dependency resolution of member classes (`Batch Msg.lvclass`, `Reply Msg.lvclass`; cross-file consistency "not examined", key `:143`); build effect. All native fields stay `unexecuted`/`unverified` and the tool must never output `correct`.
- **Key status.** `wp2-key-0238.json` stays `proposed-awaiting-separate-check` (`method.json:855`); #1039 F3 (four unchecked draft claims) open; WP2 has no controls and no checker script (`protocol.md:157`), so slice 2 tests T10-T14 are the only offline check, and they are not an independent check of the key (they reuse its values).
- **Original not snapshotted.** The original `.lvlib` is not in git; exact-original tests depend on `LABVIEW_ENVIRONMENT` or a licence-noticed fixture (decision in Acceptance checks). Licence text was not re-read (key `:144`).
- **Open items that do not block slice 2** (`protocol.md:153-159`): native #169 (R1c, R3b, R7c); owner material R1d, R3c, R4b; owner decisions R6c, R11, R12; #1074 N2 (`method.json:1113` and `README.md:66` say LVLIB stays uncovered; read as "other than WP2") and N3 (licence-notice wording); lineage `lineage.json` owner-gated finding 1 (#1032); three `pending-preparer-freeze` values before any paired run; no LabVIEW 2024 fallback; 0233 N9 open.
- **Still uncovered family-04** (`method.json:1075`): other `.lvlib` properties, item add/remove, direct creation, other versions of `NI.Lib.Version` on other files without a benchmark task; `.lvclass` family-03; RSRC (WC1/WM1/WM2) and compiled (WB1) unchanged.
- **Inference not checked:** D3's four-number text pattern and D1's loose hash rule are design choices without LabVIEW evidence.

**Next decision:** an independent review of this spec (D1-D4, the `lvlib-scope` reason and the fixture choice), then one `implementation` task citing this file and its sha256, which also applies the anchor updates above.
