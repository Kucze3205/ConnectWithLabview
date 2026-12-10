# 0247 — Product specification: first reader slice

Issue #1091, 2026-12-10. Specification only: no product code, test, benchmark or protocol file is changed. No session ran LabVIEW and nothing below claims LabVIEW behaviour. Hashes were recomputed in this session with `hashlib` from the prepared cache (`LABVIEW_ENVIRONMENT`, `actor-framework/`) and from the repository. `benchmark/protocol.md` has sha256 `c015ab7a8b9659a22eeb15247e647a745414c3f8c496e0e12941bb67a78161b0` at the checkout this spec was written against.

## Accepted basis

- **Decision.** The owner accepted the reading method design through merge-acceptance #1086 (bundle merged `815add88`). The record is the section `## Reading method: owner acceptance` (`benchmark/protocol.md:163`).
- **Scope, quoted** (`benchmark/protocol.md:167`): "Scope: the reading method (tasks, oracle, split, baseline, challenges, resources) as a design, and the public development evidence indexed in `benchmark/preparation.json`. The writing extension is covered by its own section above. #990 returned NOT-READY (7 UNMET-FIXABLE and 9 BLOCKED rows of 32); the rows corrected or recorded since are listed under Evidence."
- **No implementation, quoted** (`benchmark/protocol.md:188`): "No reader implementation is accepted by this section: it accepts no reader, tool, model or run result."
- **Row status exactly as the section states it.** The section calls **no row MET**. It names these:
  - R26 BLOCKED on G1-G3 for real records; the offline validator `real_record.py` exists, no real record exists (`:184`, `:191`: "not MET").
  - R29 BLOCKED, provider (`:186`, `:191`: "not MET"); `independently_reviewed` is `false` (`benchmark/results/challenges.json:28024`).
  - Native capability #169: R10, R12, R15, R21, R30 (`:193`).
  - Owner material R18, R24; owner decisions R3, R25 and real-record acceptance (`:194-195`).
  Every other row stays open as #990 left it (NOT-READY, 7 UNMET-FIXABLE and 9 BLOCKED of 32, `:167`); this spec calls none of them met.
- **What acceptance does not mean** (`benchmark/protocol.md:198`): no quality thresholds, `benchmark_ready` stays false, product quality unmeasured, no native reading evidence, no LabVIEW 2024 fallback, no accepted "reader, run, native key, split or withheld case".
- **Consequence for this spec.** Acceptance of the design is the precondition roles step 4 sets for ordering implementation (`docs/perpetua/roles.md:45-48`), and the goal allows reading implementation before writing. But the section accepts no reader, so this spec is the reviewable artifact that precedes any implementation task. The slice below is chosen because its offline checks already exist in the accepted tree, not because the section accepts it.

## First slice

**Choice: read declared values out of XML-text artifacts (`.lvproj`, `.lvlib`, `.lvclass`) by positional locator.** Reasons, all measured this session:

- The accepted public development inventories (`benchmark/cases/dev/*.json`) freeze 1053 XML declaration claims over 10 XML cases (`benchmark/cases/dev/README.md`). Each claim has an `xml-positional-path` locator whose leaf is `@attr` (844), `text()` (205) or `text()/utf8-sha256` (4).
- A stdlib resolver for that locator form already exists in `benchmark/challenges/check_xml_keys.py` (sha256 `63f01c0ec6b90222c5587f6569a562d8d4bbcff59ee85dd41ffb8c10a4a63de3`). Using it, plus a sha256 of the UTF-8 text for the `utf8-sha256` leaf, I resolved every cited locator of the 8 non-archive XML cases against the artifact in the prepared cache: **850/850 equal the inventory value**. The two archive cases (203 claims) were not run: their artifacts are zip members, not files in the cache. This is agreement with the author's inventory, which is "author preparation" that "still awaits independent original-source checking" (`benchmark/cases/dev/README.md`).
- Independent XML keys exist for 20 of those claims: `check_xml_keys.py` returned `xml keys: 10/10 OK` for specialty keys 0191+0203 and `10/10 OK` for icon-tests key 0204, each against the artifact and the inventory (run this session).

**Binary VI reading is not in the slice.** `Actor Core.vi` starts with `RSRC\r\n` and its case has an `unavailable` oracle with three null native slots (`benchmark/cases/dev/vi-actor-core-native-gap.json`). The POC parsed eight VIs structurally but "no supported executable semantic edit was established" and diagram description, terminal direction and Add identity stay "unestablished" (`docs/research/poc/delivery.md:3,11-12`; blockers `:30-33`). No independent key or native reference exists for any VI semantics (native #169, `benchmark/protocol.md:193`). The slice therefore refuses RSRC input with a named gap; it does not describe diagrams. Declaring `.vi` out of scope is a decision about checkability, not a claim that VI reading is impossible.

**Maps to** the accepted reading dimensions `answer_correctness`, `source_grounding` and `reading_fidelity` only for their XML declaration slots. The 23 native-required slots (6 `.lvproj`, 6 `.lvclass`, 8 `.lvlib`, 3 `.vi`) are outside the slice and stay "unverified" (`benchmark/cases/dev/README.md`).

### Commands (added to the existing `lvagent` package, `src/lvagent/`)

The CLI form of `docs/product/cli.md` is kept: `PYTHONPATH=src python3 -B -m lvagent <command>` (no `-I`), one JSON object on stdout, `--help` the only non-JSON output. New module `src/lvagent/xmlread.py` reuses `family.py` for family detection. `set-property-text` is unchanged.

1. `lvagent read-xml-values FILE --expect-sha256 HEX --locator LOC [--locator LOC ...]`
2. `lvagent read-xml-inventory FILE --expect-sha256 HEX --case CASE.json`

**Inputs.** `FILE`: a regular file (symlinks and directories refused). `--expect-sha256`: required 64 hex characters. `--locator`: `xml-positional-path` as the case README defines it: `/Root/Child[n]/.../@Attr` or `/.../text()` or `/.../text()/utf8-sha256`; `[n]` is the one-based index among same-tag siblings; `text()` is the XML-parsed text with entities decoded and whitespace preserved; `utf8-sha256` is the lowercase hex sha256 of that text encoded as UTF-8. `--case`: a development case JSON; the command reads only `artifact.sha256`, `artifact.path` and each `reference_inventory[].citations[].locator.expression`. It never reads `atomic_fact.value`, so the output cannot be copied from the key (see Gaps, "locator-fed").

**Output** (stdout, one object, every field always present):
- `status`: `read`, `refused` or `error`; `reason`; `message`; `command`.
- `path`, `family` (`lvproj`, `lvlib`, `lvclass`, `rsrc-binary`, `compiled`, `unknown`), `sha256`, `size`.
- `root`: `{tag, attributes: {LVVersion: ...}}`; `version_declaration`: `{attribute: "LVVersion", value, authority: "declaration-only"}`.
- `values`: a list of `{claim_id (inventory mode only, else null), locator, found: true|false, value, error}`, in request order; a locator that resolves to no node has `found: false` and `error`, never a guessed value. Each `value` is a JSON string, or `null` when absent.
- `native`: `resolved_dependencies`, `class_inheritance`, `effective_scope`, `resolved_membership`, `connector_and_types`, `behavior` each fixed to `"unexecuted"`; `save_version: "unverified"`.
- `overall_reading: "unverified"`. The tool never emits `correct`: correctness is the independent checker's and the scorer's outcome, and this tool is neither.
- `limits`: fixed text that no LabVIEW was run and that encoded genealogy and parent-link payloads are not decoded.

**Exit codes.** 0 `read` (all locators resolved or reported `found: false`; absence is a reported value, not a refusal); 2 `refused`; 3 `refused` with `unsupported-family`; 1 `error`.

**Refusals.**

| Reason | When |
|---|---|
| `original-hash` | file sha256 differs from `--expect-sha256` |
| `unsupported-family` (exit 3) | `RSRC` magic (any extension, e.g. `.vi`, `.ctl`), `.lvlibp`/compiled output, or an extension other than `.lvproj`/`.lvlib`/`.lvclass`; gap text cites `docs/research/poc/delivery.md` for RSRC |
| `not-well-formed` | XML does not parse |
| `encoding-unsupported` | declared encoding other than UTF-8 |
| `locator-invalid` | locator not of the three leaf forms, an index below 1, or root tag not equal to the file's root |
| `case-mismatch` (inventory mode) | `artifact.sha256` of the case differs from `--expect-sha256`, or the case lists an archive member chain (the tool reads files, not zip members) |
| `unknown-save-version` | root has no `LVVersion` attribute (reported as a gap, as the writing slice does) |

A refusal never writes any file: the slice is read-only and opens `FILE` and `--case` for reading only.

**Declared values only.** The tool returns what the XML text says at the locator. It does not resolve dependencies, derive class inheritance, effective scope or dispatch, or decode the encoded genealogy and parent-link payloads (fingerprints only, `benchmark/cases/dev/README.md`).

### Development cases and keys the slice is checked against

Paths are relative to `actor-framework/` in the prepared cache unless marked `repo:`. Sizes and sha256 recomputed this session; each equals the case's `artifact.sha256`.

| Case (`benchmark/cases/dev/`) | Artifact path | Bytes | sha256 | Cited claims |
|---|---|---:|---|---:|
| `project-ppl.json` | `Core/AF PPL Build.lvproj` (also `repo:benchmark/real-project-0107/original.lvproj`, same bytes) | 5806 | `1d5e140df788ce1f91c89241bbdb1227c5e4cc6fdf6efbbd820974bbe6082dcf` | 170 |
| `project-debug-ppl.json` | `Core/AF Debug PPL Build.lvproj` | 6202 | `5df4c94e558a27506fa6b997c0dd5494b36281b0bd2844374f28000deabd54ba` | 182 |
| `library-specialty.json` | `Core/ActorFramework/AF Specialty Messages.lvlib` | 1401 | `83bd104933f209b839fa8438fbff3e380f6a5ad2e7289e76cb6c38dd1a6287d0` | 10 |
| `library-icon-tests.json` | `Tooling/Unit tests/Text-Based VI Icon/Text-Based VI Icon Unit Tests.lvlib` | 39495 | `5f30ea515ef3f530430ba87e4a987dc4019dc7ad4fbf216d9ec93b9be3883130` | 10 |
| `library-debug.json` | `Core/AFDebug/AF Debug.lvlib` | 17022 | `012d7216facfa8f4a8f25644961c70e25c23fc608fb9a1015a26a8c4e4b6486f` | 27 |
| `library-framework.json` | `Core/ActorFramework/Actor Framework.lvlib` | 83103 | `23a5d5ce36078dee8776d3969a6c11ba4f9efe1f80aeccb21eba79fb653f9d98` | 139 |
| `class-stop-msg.json` | `Core/ActorFramework/Stop Msg/Stop Msg.lvclass` | 75305 | `e2d251a1d751481489ae8c20d4485fb941965d2d5051941882903ba980761339` | 48 |
| `class-actor.json` | `Core/ActorFramework/Actor/Actor.lvclass` | 187260 | `65e9c455596c6d028bf0f9320fd2416b4e0fadad27af17f3520e584e4ab5ec0e` | 264 |
| `vi-actor-core-native-gap.json` (refusal only) | `Core/ActorFramework/Actor/Actor Core.vi` | 14482 | `135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c` | 0 |

The two archive cases `project-archive-ppl.json` (member `PPL Test/AF PPL.lvproj`, member sha256 `7ecf560d8a3d43568a02882feb8a9c646a5c3093a9d200dee451974d14628feb`, 176 claims) and `class-archive-another-actor.json` (member `Rescripter Test Harness/Another Actor/Another Actor/Another Actor.lvclass`, member sha256 `376bb88ac91d8d323c4a4ba7cb9051e56941fe41ca805a8b7f616c5f3245c47b`, 27 claims) are **not** in the slice: the tool reads files, and extracting zip members belongs to a later slice (Gaps). The case JSON files and independent keys, sha256 recomputed:

| File | sha256 |
|---|---|
| `benchmark/cases/dev/project-ppl.json` | `280ae39e1424899dda745709d89ceef138931cdb294da545148dfa573fdb6d3e` |
| `benchmark/cases/dev/project-debug-ppl.json` | `85195cd8f74763ea7697d6ae3af20935f9e2951f315bafb068999b290378731e` |
| `benchmark/cases/dev/library-specialty.json` | `82e0f1e64d236ecfb26742792876c3a88dc26d2ce020f1ab378f2c2d1ecf8ad7` |
| `benchmark/cases/dev/library-icon-tests.json` | `11a3c090886b7411c5b0d8cd55dbd6685ecf7d1654ec5a6ebc87b4ece2dcc1aa` |
| `benchmark/cases/dev/library-debug.json` | `3b5cd9361b123b045d80476fd6b38c70e76609c7cf38ae0ffa83077e07ebfe4c` |
| `benchmark/cases/dev/library-framework.json` | `0a7c351543cadc26a3ebcf7193050b45c02ab36495d64af5725c65eb24bc476a` |
| `benchmark/cases/dev/class-stop-msg.json` | `f8f7b7304e34352b62bb7e6469c731931eaef208b95f2573e7477e71d3d1bcd9` |
| `benchmark/cases/dev/class-actor.json` | `ffd54e70836a4cc88362b8eaec89ea443cff6004e48be08ef5dabf76626731b3` |
| `benchmark/cases/dev/vi-actor-core-native-gap.json` | `ac7d2a6498ee0c757d780f2d1f2b7af39b3d6a2a01e2a80571a596e4fa3ad5e2` |
| `benchmark/challenges/positive-control-key-0191.json` | `f9f5e1c4e55d956d4bd4cf9f008f739a09eb76023def57fa225d6553ad66d888` |
| `benchmark/challenges/positive-control-key-0203.json` | `2d141feeec431c0690ead42923d4200d3ba11a5faf0442de6ed74c3200756cbf` |
| `benchmark/challenges/positive-control-key-0204-icon-tests.json` | `35d57c9c40fa219bbd99ffea008c95cbe6cf5ace2d04027f452a00f504c88f14` |

Independent keys cover only `library-specialty` (0191: 2 claims, 0203: 8 claims) and `library-icon-tests` (0204: 10 claims). The other 830 checked claims have only the author's inventory as reference.

**Files an implementation adds:** `src/lvagent/xmlread.py`, additions to `src/lvagent/cli.py` and `family.py` (a `read` dispatch; `lvlib`/`lvclass` are already detected families), `tests/test_read_*.py` below, and a `docs/product/cli.md` section. It must not edit `benchmark/`.

## Acceptance checks

Offline tests an implementation adds under `tests/`, run with `python3 -B -m unittest discover -s tests` from the repository root (never `-t .`). Tests put `src/` on `sys.path` from `__file__`, use only the stdlib and need no network. Tests that need the prepared cache read `LABVIEW_ENVIRONMENT` and call `skipTest` with the reason when it is unset or the artifact hash differs from the case; they never fake a pass. R1, R3, R4, R5 and R7 to R10 use only repository files and never skip (R5 and R10 on the files they use; R10 skips its cache-dependent half).

| # | Test (file) | Asserts | Tied to |
|---|---|---|---|
| R1 | repo project values (`tests/test_read_repo.py`) | On `benchmark/real-project-0107/original.lvproj` (hash `1d5e140d…2dcf`), `read-xml-inventory --case benchmark/cases/dev/project-ppl.json` exits 0; every one of the 170 `values` entries has `found: true` and, compared by the test (not by the tool) to the case `atomic_fact.value`, is equal (`utf8-sha256` leaves by hashing in the test) | `project-ppl.json` |
| R2 | independent keys (`tests/test_read_keys.py`) | Loading keys with the helpers of `check_xml_keys.py` (`load_claims`), `read-xml-values` returns for each key locator the key value: 0191 (2) and 0203 (8) on specialty, 0204 (10) on icon-tests; the artifact hash is checked first; skip without the cache. 20/20 | `positive-control-key-0191.json`, `-0203.json`, `-0204-icon-tests.json` |
| R3 | refusals (`tests/test_read_refusals.py`) | Each exits as stated and leaves `FILE` and the case byte-identical: wrong hash → `original-hash` (2); a copy with `RSRC\r\n` prefix named `.vi` → `unsupported-family` (3) with gap text; `.lvlibp` → 3; `.txt` → 3; malformed XML (hash passed) → `not-well-formed`; declared `encoding="ISO-8859-1"` → `encoding-unsupported`; locator `/Wrong/@LVVersion` or `[0]` → `locator-invalid`; root without `LVVersion` → `unknown-save-version`; case sha256 ≠ file hash → `case-mismatch`; case with an archive chain → `case-mismatch`; a directory or symlink → `error` `path-not-regular-file` (1) | `vi-actor-core-native-gap.json`, `project-ppl.json` |
| R4 | absent node (`tests/test_read_values.py`) | `/Project/Item[999999]/@Name` returns `found: false`, `value: null`, exit 0, and no string is invented; an attribute missing on an existing node likewise | `library-specialty.json` wrong-citation control `/Library/Item[999999]/@Name` (`benchmark/challenges/README.md`) |
| R5 | no native claim (`tests/test_read_values.py`) | In every result of R1-R4, `native.*` is `unexecuted`, `save_version` is `unverified`, `overall_reading` is `unverified`, and no field equals `correct`, `MET` or a score | protocol `:198`, README "no native reading evidence" |
| R6 | full case sweep (`tests/test_read_cases.py`) | For each of the 8 non-archive XML cases above, with the cache: `read-xml-inventory` exits 0 and the test-side comparison to each `atomic_fact.value` gives 850/850 matches (170+182+10+10+27+139+48+264); the per-case counts are asserted, not only the total; skip without the cache | the eight case files above |
| R7 | no key peeking (`tests/test_read_values.py`) | A case JSON copy whose every `atomic_fact.value` is replaced by `"X"` gives byte-identical `values` output to the original: the tool must not read the key | `library-specialty.json` |
| R8 | read-only (`tests/test_read_values.py`) | Before and after each command the sha256 of `FILE`, the case and a sentinel file in the workspace are unchanged and no temp file exists; the original under `benchmark/` is never opened for writing (test copies to a temp workspace) | `project-ppl.json` |
| R9 | CLI contract (`tests/test_read_cli.py`) | `PYTHONPATH=src python3 -B -m lvagent read-xml-values …` spawned from the repo root prints exactly one JSON object with every documented field, `--help` names both commands, and `set-property-text` tests still pass (`tests/test_cli.py` unchanged) | `docs/product/cli.md` |
| R10 | key tool agrees (`tests/test_read_keys.py`) | `python3 -B benchmark/challenges/check_xml_keys.py` on the same keys and artifacts still prints `xml keys: 10/10 OK` twice, so a resolver change cannot silently diverge from the accepted checker | `check_xml_keys.py` (hash `63f01c0e…3de3`) |

Passing R1-R10 proves that the tool reproduces declared XML values at locators supplied to it and refuses what it cannot read. It is not a reading benchmark trial, not a score and not a quality measure.

## Gaps

- **Locator-fed reading.** The slice resolves locators it is given. Choosing which locators to read (finding the claims) is what a reader model does, and is the unmeasured part; R6 equals the author inventory, not an unseen task. No adapter, run or score exists (`benchmark/cases/dev/README.md`: "no runnable reader probe is claimed").
- **Native rows #169.** R10, R12, R15, R21, R30 (`benchmark/protocol.md:193`); R12 also needs an owner grant for derived-copy edits. Native slots (23 of 1076, `benchmark/cases/dev/README.md`) such as resolved dependencies, effective scope, dispatch, connector types and behaviour stay `unexecuted`/`unverified`.
- **R26.** Real records are BLOCKED on G1-G3; no real record exists; a `mode: real` record cannot be scored `correct` (`benchmark/protocol.md:184,191`).
- **R29.** BLOCKED (provider); `independently_reviewed` false at `benchmark/results/challenges.json:28024` until a non-Claude scorer review (`benchmark/protocol.md:186,194`).
- **Absent thresholds.** No quality threshold is set; `benchmark_ready` stays false and product quality is unmeasured (`benchmark/protocol.md:198`; owner decision R25 for model, quota and run ceiling, `:195`).
- **Owner material and decisions.** R18 (custodian, private or new cases), R24 (second independent lineage), R3 (method acceptance of the 32-row set), lineage finding 1 (`benchmark/protocol.md:194-196`).
- **Binary VI reading** (`.vi`, `.ctl`, `.vim`, other RSRC): left out. No executable semantic route, no independent key, native oracle `unavailable` (`docs/research/poc/delivery.md:3,11-12,30-33`; `vi-actor-core-native-gap.json`).
- **Archive members** (zip containers, 203 claims in two cases): left out of the slice; needs hashed member extraction without writing under `benchmark/` (`benchmark/cases/dev/README.md`).
- **830 of 850 resolved claims have no independent key**; only 20 do (keys 0191/0203/0204, `benchmark/challenges/README.md`). R6 therefore says "equals inventory", never "verified". The #831 citation-check limit also remains (`benchmark/challenges/README.md`, Next).
- **Other XML families and save versions.** `.lvlibp`, other XML kinds, unrepresented save versions (the cases cover `14008000`, `15008000`, `20008000`, `21008000` declarations), modules, targets and licences are coverage gaps (`benchmark/cases/dev/README.md`; `benchmark/coverage.md`).
- **Encoded payloads.** Genealogy and parent-link fields are not decoded; only the 4 `utf8-sha256` fingerprint locators are read. Inheritance and effective scope stay unverified (`benchmark/cases/dev/README.md`).
- **Paired-revision diagram difference** has no control and no slice (`benchmark/challenges/README.md`, last table row).
- **Scoring and runs.** The slice computes no `correct`/`incorrect` outcome and does not call `score.py`; a Policymaker-ordered scorer with separate verification and the pending preparer freezes (`benchmark/protocol.md:161`) remain prerequisites.

**Next decision:** an independent review of this spec (cross-family, rechecking the hashes, the 850/850 run and the refusal list), then one `implementation` task for `read-xml-values` and `read-xml-inventory` citing this file and its sha256; adding zip-member reading and a locator-selection (reader-model) probe are separate later specs.
