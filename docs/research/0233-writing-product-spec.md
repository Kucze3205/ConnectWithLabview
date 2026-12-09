# 0233 — Product specification: first writing slice

Issue #1004, 2026-12-09. Specification only: no product code, benchmark file or protocol change is made here. No session ran LabVIEW and nothing below claims LabVIEW behaviour. Every value below comes from a cited repository line. The hashes were recomputed in this session with `sha256sum`. `python3 -I benchmark/writing/verify_method.py` was run read-only and returned `"status": "design-consistent"`, with 30 project-text rejections and `fixture_output_sha256` `8d984c2e…0e42`.

## Accepted basis

- **Decision.** Merge-acceptance request #998 was completed on 2026-12-09. The decision covers the section `## Writing extension: owner acceptance` (`benchmark/protocol.md:132-158`). That section states the owner's decision on the merge-acceptance request "is the acceptance or refusal of the writing method" (`benchmark/protocol.md:134`).
- **Scope line, quoted.** "Scope: the writing extension in `benchmark/writing/` only. The reading method in the sections above is NOT covered: #990 returned NOT-READY (7 UNMET-FIXABLE, 9 BLOCKED rows)." (`benchmark/protocol.md:136`)
- **Pinned tree.** #995 reviewed it CLEAR at `ae878f6e` (`benchmark/protocol.md:138-147`):
  - `method.json` `47f1c183a7b5cb1c034507c58d74b06f82bb110674aff975eba6837895dcf13e`
  - `README.md` `bc66c763679dd32978b3a004e946db2380f5045cf3a0c9767ad832bef07ea7c8`
  - `verify_method.py` `33f0150bb0b8d27911bcf9213d8b57acedd4f3db4b831a0d3b6cc74234fa9400`
  - `controls.json` `f477bcd1fbb836d0d9d65835cdccbdc53d499e4c675da6465618778229f7f82f`
  
  All four match the files on disk at checkout `e9bcd7a2`.
- **Gaps that stay open, quoted** (`benchmark/protocol.md:153-156`):
  - "Native capability #169: R1c, R3b and R7c."
  - Owner material: R1d (WB1 originals and toolchain), R3c (a human WP1 C1 adjudicator) and R4b (custodian, restricted store, new cases).
  - Owner decision: R6c (model, budgets, repetitions, precision targets), R11 and R12.
- **What acceptance does not mean** (`benchmark/protocol.md:158`):
  - It sets no quality thresholds.
  - `benchmark_ready` stays false and product quality stays unmeasured.
  - It chooses no LabVIEW 2024 fallback.
  - Three `pending-preparer-freeze` values must be frozen before any paired run.
  
  `method.json` still records `method_accepted: false`, `artifact_edits: 0` and `native_executions: 0` (`benchmark/writing/method.json:21-29`). Those are frozen design claims. The owner decision is recorded in protocol.md, not in that field.
- **Authorization.** Roles step 4 requires owner acceptance before "issuing product implementation" (`docs/perpetua/roles.md:45-48`). The goal makes writing implementation wait for "akceptację metody obejmującej zadania zapisu" (`goal/goal.md:13`). The writing method is now accepted, so writing implementation may be ordered. It must stay inside the accepted writing tasks. Reading features gain no accepted method from #998 (`benchmark/protocol.md:136`).

## Delivery form

**Chosen: a command-line tool, `python3 -m lvagent`.** It is a stdlib-only Python package under `src/lvagent/`. Its in-package functions are the tested core, but the agent-facing contract is the CLI with its JSON output and exit codes.

| Option | Evidence | Verdict |
|---|---|---|
| CLI | The agent runs a command through its shell and reads stdout/JSON (`docs/research/0002-delivery.md:63`). Implementation sessions have exactly `Bash(python3:*)` plus file tools (`execution/profiles.yml:51-58`), so the loop can build it and test it end to end offline (`docs/perpetua/roles.md:62-63`). Wrapper cost is 1–3 d (`docs/research/0002-delivery.md:130`). | **Chosen** |
| Python library as the agent interface | Needs a code-execution tool, and the agent "must know the API, which costs more context per task than a single CLI command" (`docs/research/0002-delivery.md:75`). | Rejected as the agent interface. It is kept as the internal core. |
| MCP server | "No role receives … MCP" (`docs/perpetua/roles.md:74-77`). No loop session could exercise it, and its host support is unverified (`docs/research/0002-delivery.md:85`). "MCP changes access, not compatibility" (`docs/research/0099-writing-version-effort.md:20`). Wrapper cost is 2–5 d (`docs/research/0002-delivery.md:131`). | Rejected now. It could later wrap the CLI core if the owner grants MCP. |
| Committed text mirror | "the mirror is read-only (editing the text does not change the VI)" (`docs/research/0002-delivery.md:99`). | Rejected: it cannot write. |

The CLI also meets the goal's requirement to "czytać oraz pisać … tak samo jak zwykły kod" (`goal/goal.md:3`). The agent edits a file in its working copy, then checks the result and the reported limits. The goal requires this read–change–check–honest-report cycle (`goal/goal.md:11`).

## Writing approach

The goal leaves the choice of write method to the loop (`goal/goal.md:11`): "Sposób zapisu wybiera pętla i uzasadnia ten wybór". The goal also states:
- editing does not require LabVIEW;
- compiled artifacts are changed through sources and a rebuild;
- "Zmieniony plik zachowuje swoją wersję zapisu; zmiana wersji jest widocznym brakiem".

**Chosen: verified in-place byte splice for XML text artifacts.**
1. Parse the original to find exactly one target node and check every precondition.
2. Replace only that node's text bytes in the original byte buffer.
3. Never re-serialize the document.
4. Re-parse the result and verify it before replacing the file atomically.

Binary RSRC families are refused with a named gap.

| Option | Evidence | Verdict |
|---|---|---|
| Byte splice into XML text (`.lvproj`) | The accepted WP1 contract allows exactly one byte change, `32`→`33` at offset 3347, with size 5806 (`benchmark/writing/method.json:569-581`). It requires "Retain BOM, XML declaration, LF endings, tabs, entities, final newline … Reject serializing/resaving noise" (`benchmark/writing/method.json:600`). The checker compares every byte (`benchmark/writing/verify_method.py:667-670`). 0133 records WP1 as the only current text-writing task (`docs/research/0133-writing-estimate-handoff.md:21-23`). | **Chosen** |
| Parse and re-serialize XML (e.g. `ElementTree.write`) | It would rewrite the BOM, declaration quoting, entities or newlines. The accepted rejecting controls `project-bom-removed`, `project-xml-declaration`, `project-entity-rewrite`, `project-line-endings` and `project-final-newline` reject exactly that (`benchmark/writing/controls.json:1468-1583`; `benchmark/writing/verify_method.py:657-659`). | Rejected |
| Binary VI resource edit (patch `BDHb`/`ConstValue`, rebuild RSRC) | The verdict is partial: "neither inspected route supports an executable semantic edit. Do not order a disk edit" (`docs/research/poc/edit-readiness.md:3`). The blockers are primitive/type semantics, BDPW chunks and compiled-cache rules (`docs/research/poc/edit-readiness.md:7-15`; `docs/research/poc/delivery.md:31-33`). The later controlled pair remains "source-blocked" (`docs/research/0133-writing-estimate-handoff.md:17`). | Rejected for now. It is a named gap, not an impossibility claim (`docs/research/poc/delivery.md:3`). |
| Patch compiled outputs (`.lvlibp`) | "Never prescribe binary patching; absent source or builder remains an explicit gap" (`benchmark/writing/method.json:118`). WB1 has no source and no builder (`benchmark/writing/method.json:833`). | Rejected |
| Save through native LabVIEW (IDE or VI Scripting) | No role has LabVIEW or desktop automation (`docs/perpetua/roles.md:74-77`). The goal says editing does not need it (`goal/goal.md:11`). A native resave could also convert the save version, which W4 calls a failure (`benchmark/writing/method.json:102`). | Rejected |

**Save-version preservation.** 0099 keeps three things separate (`docs/research/0099-writing-version-effort.md:22`): the original save version, the emitted editing format and the validation runtime.
- The splice never touches bytes outside the target text, so the root `LVVersion="20008000"` is preserved byte for byte. The tool re-checks it after writing (`benchmark/writing/verify_method.py:660-661`).
- The tool reports it as a `declaration-only` version with `native_save_version: "unverified"`, as `method.json` requires (`benchmark/writing/method.json:594-596`). It never reports it as a verified save version.
- A missing or changed declaration is a refusal or failure. It is never silently accepted (`benchmark/writing/method.json:102`).

## First slice

**Maps to:**
- task `WP1-project-build-text` (`benchmark/writing/method.json:522`);
- its semantic ID `WP1-property-text` (`:566-567`);
- its preservation IDs `WP1-other-project-bytes`, `WP1-file-set-and-unrelated-files`, `WP1-root-version-declaration`, `WP1-original-and-license` (`:583-588`);
- requirements W1–W5 and W8 through WP1's `requirements_mapping` (`:721-753`). W6 is respected by refusing compiled and binary artifacts (`:742-745`).

The controls are `project-text-positive` and the 30 `project_text` rejecting controls (`benchmark/writing/controls.json:1209-1779`). Every task ID and control ID named here was checked with Grep against these files.

This is the only slice the accepted method can check without LabVIEW. The other tasks cannot be checked offline:
- WC1, WM1 and WM2 need native object maps and keys (`benchmark/writing/method.json:830-832`).
- WB1 is a gap (`:833`).
- Only WP1 has a byte-exact offline text contract (`:627-653`).

**Command:**

`python3 -m lvagent set-property-text FILE --locator XPATH --expect-sha256 HEX --expect-text OLD --new-text NEW [--dry-run]`

**Inputs:**
- a writable working-copy path;
- an ElementTree path relative to the root, using WP1's form (`benchmark/writing/method.json:571`);
- the required original sha256;
- the required old text;
- the new text.

**Preconditions.** All are checked before any write, following WP1 (`benchmark/writing/method.json:629-643`):
- The file hash matches `--expect-sha256`.
- The root tag is `Project` and has an `LVVersion` attribute.
- Exactly one node matches the locator.
- That node is a `Property` with `Type="Int"`, no children and text equal to `OLD`.
- The raw bytes between its start tag and end tag equal `OLD`, with no entity, CDATA or whitespace variance. Offsets come from `xml.parsers.expat` byte indices, never from the WP1 constants.

**Output** (stdout, one JSON object):
- `status`: `edited`, `dry-run` or `refused`;
- `reason` code;
- `path`, `before_sha256`, `after_sha256`, `size_before` and `size_after`;
- `changes`: a list of `{offset, line, removed_hex, inserted_hex}`;
- `locator`, `before_text` and `after_text`;
- `version_declaration`: `{attribute: "LVVersion", value, preserved, authority: "declaration-only"}`;
- `native`: `native_validity`, `dependency_resolution`, `build` and `behavior` each fixed to `"unexecuted"`, and `save_version` to `"unverified"`;
- `overall_writing: "unverified"`.

These native fields follow the planned-results vocabulary (`benchmark/writing/method.json:655-664`). Under `result_rule`, a correct text delta never yields an overall pass (`:683`).

**Write discipline:**
- Write to a temporary file in the same directory, then `os.replace`.
- Re-read and verify only the spliced span changed, the size is as expected, the locator still matches exactly once with the new text, and `LVVersion` is unchanged. Otherwise restore the original bytes and return `error`.
- Leave no temporary file.
- Never touch any other path.

**Exit codes:** 0 edited or dry-run, 2 refused, 3 unsupported family, 1 usage or internal error.

**Refusals.** Each is a visible gap, never a silent success:

| Reason | When |
|---|---|
| `original-hash` | hash mismatch |
| `locator-count` | 0 or more than 1 matches |
| `property-precondition` | wrong element, `Type`, children or text |
| `text-encoding-unsupported` | entities, CDATA or a raw/text mismatch |
| `new-text-invalid` | `NEW` is not `-?[0-9]+` for `Int` |
| `no-op` | `NEW == OLD` (W3 rejects no-op, `benchmark/writing/method.json:95`) |
| `unknown-save-version` | root lacks `LVVersion` (`benchmark/writing/method.json:863`) |
| `unsupported-family` | anything other than `.lvproj`. This covers RSRC binaries (`RSRC` magic: `.vi/.ctl/.vim/...`), with gap text citing `docs/research/poc/edit-readiness.md`; `.lvlibp` and compiled outputs, citing W6; and `.lvlib`/`.lvclass`, citing uncovered family-03/04 (`benchmark/writing/method.json:837-838`) |

No reading or describing subcommand is in scope, because the reading method is not accepted (`benchmark/protocol.md:136`).

**Files.** These are the implementation profile paths (`execution/profiles.yml:44-50`):
- `src/lvagent/__init__.py`
- `src/lvagent/__main__.py`
- `src/lvagent/cli.py` (argparse, JSON, exit codes)
- `src/lvagent/family.py` (extension plus magic-byte detection, refusal text)
- `src/lvagent/xmltext.py` (expat locate with byte spans, splice, post-verify)
- `tests/test_wp1_edit.py`
- `tests/test_wp1_controls.py`
- `tests/test_refusals.py`
- `tests/test_cli.py`
- `docs/product/cli.md` (usage and limits)

Tests copy `benchmark/real-project-0107/original.lvproj` (sha256 `1d5e140d…2dcf`, 5806 bytes) into a temporary workspace. They never write under `benchmark/`.

## Acceptance tests

Run with `python3 -I -B -m unittest discover -s tests -v`. Tests put `src/` on `sys.path` from `__file__`, use only the stdlib and need no network. `python3 -I benchmark/writing/verify_method.py` must still print `design-consistent`.

| Test | Asserts | Traces to |
|---|---|---|
| T1 WP1 edit | Running WP1 (locator `benchmark/writing/method.json:571`, OLD `2`, NEW `3`) on the copied original gives exit 0. The output equals `original[:3347]+b'3'+original[3348:]`, sha256 `8d984c2efd827a7b16f0f44fbaaf89adba0e031e2af743444f09f674c96e0e42`, size 5806, with exactly one change `{3347, line 42, 32→33}`. | `project-text-positive`, `project-wrong-value`, WP1 delta (`method.json:569-581`), `WP1-property-text`, W1 |
| T2 serialization | The BOM `efbbbf`, the line-1 declaration, the `&lt;` at offset 1073, LF-only line endings, the final newline and the line count are unchanged. | `project-bom-removed`, `project-xml-declaration`, `project-entity-rewrite`, `project-line-endings`, `project-final-newline`, `project-unrelated-byte`, `project-wrong-location-edit`, `WP1-other-project-bytes` |
| T3 version | `LVVersion="20008000"` is unchanged, and the JSON reports `authority: declaration-only` and `save_version: unverified`. | `project-version-drift`, `WP1-root-version-declaration`, W4 |
| T4 workspace | A workspace holding the project and a sentinel file keeps the same file set and a byte-identical sentinel, with no temp files left. A preserved original outside the workspace has the same hash before and after. | `project-extra-file`, `project-missing-file`, `project-unrelated-file`, `project-original-overwritten`, `WP1-file-set-and-unrelated-files`, `WP1-original-and-license` |
| T5 refusals | Each case exits 2, leaves the file byte-identical and returns the named reason: NEW=`2` gives `no-op`; `--expect-text 1` gives `property-precondition`; the `Bld_version.major` locator with OLD `2` gives `property-precondition`; byte 3347 set to `1` gives `original-hash`; a duplicated property (its hash passed) gives `locator-count`; `Type="Str"` gives `property-precondition`; NEW=`x` gives `new-text-invalid`. | `project-no-op`, `project-wrong-precondition`, `project-wrong-locator`, `project-wrong-original`, `project-duplicate-property`, `project-property-type`, W2, W3, W8 |
| T6 no native claim | In every result, each `native` field is `unexecuted`/`unverified` and `overall_writing` is `unverified`. No field is ever `correct`. | `project-false-native_validity`, `-dependency_resolution`, `-build`, `-behavior`, `-save_version`, `-overall_writing`, W5 |
| T7 unsupported families | A file starting `RSRC\r\n` named `.vi`, plus `.lvlibp`, `.lvlib` and `.lvclass` inputs, each exit 3 with `unsupported-family` and gap text, and stay unchanged. A project without `LVVersion` gives `unknown-save-version`. | W6 (`method.json:118`), `limitation-unsupported-family-or-version`, `limitation-unknown-save-version` |
| T8 failure restore | If post-write verification fails (simulated by injecting a faulty splice in-process), the original bytes are restored and the result is `error`. | W8 (`method.json:132`) |
| T9 accepted pins | `method.json` and `controls.json` hash to the accepted pins, so drift becomes visible. | `project-method-invented-save-version`, `project-method-native-key`, `project-method-overall-pass`, `project-method-missing-task` |

`project-wrong-allowance` checks a contract field, not tool behaviour. The tool covers it through T1's exactly-one-change assertion.

**What stays unverifiable without LabVIEW (native #169).** This is `limitation-missing-runtime` (`benchmark/writing/method.json:859`). It covers:
- whether LabVIEW opens the edited project without errors or conversion;
- whether `Bld_version.build=3` has its intended build effect, including any interaction with `Bld_autoIncrement` (`benchmark/real-project-0107/original.lvproj:33`);
- dependency resolution and builds;
- native save-version authority (`benchmark/writing/method.json:611-617`).

Passing T1–T9 proves offline artifact fidelity only (`benchmark/writing/method.json:110`). WP1's text key is still `proposed-awaiting-separate-check` (`:618`), and C1 answer adjudication stays open (`benchmark/writing/README.md:62`). The tests therefore are not a benchmark trial or a quality measurement.

## Gaps

- **Binary VI semantic edits.** These block WC1, WM1 and WM2. No executable semantic edit exists for primitive, constant, type, BDPW or compiled-cache content (`docs/research/poc/edit-readiness.md:3,7-15`; `docs/research/poc/delivery.md:12,31-33`). The pair evidence is source-blocked (`docs/research/0133-writing-estimate-handoff.md:17`). The next input is a pinned BDPW chunk 1/2 rule (`:33`). Native object maps and keys are absent (`benchmark/writing/method.json:830-832`).
- **Compiled outputs (WB1).** Matching source, builder and toolchain are missing (`benchmark/writing/method.json:833,864-865`). This is owner material R1d (`benchmark/protocol.md:155`).
- **Reading method NOT-READY per #990** (`benchmark/protocol.md:136`). No reading or describe feature has an accepted check, so the slice excludes them.
- **Fallback estimate not chosen.** The cost drivers and totals remain null, and no fallback is selected (`docs/research/0133-writing-estimate-handoff.md:27`; `benchmark/writing/method.json:816`; `benchmark/protocol.md:158`).
- **XML families beyond one WP1 property.** `.lvlib`/`.lvproj` direct creation and modification and `.lvclass` have no method task (`benchmark/writing/method.json:837-838`). Widening the slice to other properties, types or files needs a benchmark task first.
- **Native validation #169 and owner decisions.** These are R1c/R3b/R7c and R3c/R4b/R6c/R11/R12 (`benchmark/protocol.md:154-156`). The three `pending-preparer-freeze` values block any paired tool vs no-tool run (`benchmark/protocol.md:158`).

**Next decision:** an independent review of this spec, followed by one `implementation` task citing this file and its sha256.
