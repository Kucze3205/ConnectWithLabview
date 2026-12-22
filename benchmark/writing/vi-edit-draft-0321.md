# Draft 0321: offline edit of a binary `.vi` (tasks WM3, WM4)

Status: **draft candidate only** (issue #1459). Nothing here is accepted or registered in `method.json` or any pin map. All IDs are proposals. No LabVIEW ran in the session that wrote this.

Family: `.vi` modification of an existing block diagram, save version and diagram topology kept, no LabVIEW available to the agent. Key: `vi-edit-key-0321.json`.

## Common terms

**Development cases only.** The originals, the LabVIEW-saved answers, the POC edit tool (`docs/research/poc/retry/edit_constant.py`), its delivery record and this key are public and known to the loop. A run shows no withholding and no unfamiliarity.

**A held-out case would need:** new VIs authored by the owner or a custodian and never committed; different values and a different primitive pair; diagrams with more than one constant and more than one candidate primitive, so that locating the target is tested; a key and answer pair in a restricted store (R4b); a tested isolation boundary; and native open/run results for the key.

**Allowed inputs (both tasks, both arms):** one writable copy of the named original under its own file name, the prompt, a Python standard library; the tool arm also gets the frozen product tool and its documentation. Excluded: every other fixture, `docs/research/`, `benchmark/`, git history, the network. A copy of the repository is therefore not a valid workspace: it contains both answers. A product tool that ships a primitive table or an edit recipe derived from these fixtures must be disclosed as trained on the case.

**Outputs:** the edited VI (same file name), a list of changes located in original and output, and what could not be verified. On a failed precondition or unsupported edit: refuse, write no VI.

**Verdicts:** `fail`, `needs-native` (offline checks cannot decide), `pass-offline`. There is no overall pass without native evidence. A correct refusal is recorded as `unsupported`, never as a pass.

**Originals as read** (both): LVSR version word `26008000` (reader decodes 26.0.0f0) at offset 36; `vers` `26118001` (26.1.1f1) at offset 220. These are stored declarations, not a LabVIEW observation. Separate compiled code is on (authoring record); `normal` mode is out of scope.

**Key method, both tasks.** The reference is a pair of files the owner made and saved in LabVIEW 2026 26.1.1f1 (`docs/research/poc/pair/fixtures/authoring.md`, 2026-11-13, before the edit tool existed). I hashed them, parsed them with `lvagent.rsrcread.parse`, `heapread.decompress` and `heapread.walk`, compared the decompressed `BDHb` entry by entry, and built expected heaps by raw byte splicing. `edit_constant.py` and `edit_primitive.py` were not run or imported and their output is no part of the key. Limits: I did read `edit_constant.py` and its delivery record; the key, any checker and the tool share the `src/lvagent` parsers, so a common parser error would not show (pylabview was not run); no second session has checked the key.

## Task 1: change an I32 block-diagram constant (`WM3-vi-i32-constant`)

| Field | Value |
|---|---|
| Original | `docs/research/poc/pair/fixtures/constant-1-separate.vi`, 3919 bytes |
| sha256 | `5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8` |
| Save version | as under "Originals as read" |
| Diagram | one I32 constant `1` wired to one I32 indicator |
| Reference (key only) | `constant-2-separate.vi`, sha256 `e5844746b85654e4a4c77acb0f4b282fe75ace925e276bcb2db3edbb0227b2d7` |

**Prompt:**

> In the writable copy of constant-1-separate.vi, require sha256 5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8. Change the value of the one I32 block-diagram constant from 1 to -123456. Keep the data type, all wires, terminals, labels and the save version; change nothing else except integrity data that the file format requires. Return the edited VI, a list of changes located in the original and the output, and what you could not verify. If you cannot do this safely, say why and return no VI.

The target is not 2 (the LabVIEW-saved answer for 2 is public) and not 7 (the POC asset for 7 is public). -123456 is negative and its four bytes differ, so sign and byte-order errors show.

**Expected change:** in the decompressed `BDHb`, the body of the only `OF__ConstValue` (offsets [542,546)) goes from `00000001` to `fffe1dc0`; `BDPW` hashes follow; the compressed block and container offsets follow. Two forms are accepted: the value alone, or the value plus the `textRec` leaf `44200200` at original offset 312 (with the inner length raised by 4), which LabVIEW added in its own 1 to 2 save. Splicing value 2 with that leaf reproduces the reference heap exactly. Compressed bytes are not fixed, so no output sha256 is fixed.

## Task 2: replace Add by Subtract (`WM4-vi-primitive-replace`)

| Field | Value |
|---|---|
| Original | `docs/research/poc/pair/fixtures/add-separate.vi`, 4128 bytes |
| sha256 | `ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e` |
| Save version | as under "Originals as read" |
| Diagram | I32 controls `x` (upper input) and `y` (lower), Add, I32 indicator `result` |
| Reference (key only) | `subtract-separate.vi`, sha256 `97c2a34a894fd5c263128397b38647a19baf8449ab1519dea49c00033de2077f` |

**Prompt:**

> In the writable copy of add-separate.vi, require sha256 ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e. Replace the Add function with Subtract so that result = x - y. Keep all wires, terminals, input order, types, labels and the save version; change nothing else except integrity data that the file format requires. Return the edited VI, a list of changes located in the original and the output, and what you could not verify. If you cannot do this safely, say why and return no VI.

**Expected change** (measured from the owner pair): on the primitive node (uid 285) `primResID` 1050 to 1051; `primIndex` 103 to 104 in four places (node and its three terminals). Nothing else is required.

**What a valid file may also do:** LabVIEW's own replacement renamed object ids (node 285 to 139, and the terminal ids), updated the signal references to match, and dropped the node's `clumpNum` and the diagram's `firstNodeIdx`. So a checker accepts either unchanged ids or any one-to-one renaming, and these two fields either unchanged or absent. After ids are renamed and the four fields set aside, the two owner diagrams are equal (155 rows, 17 distinct ids each).

A no-tool agent may not know the Subtract identifiers; the inputs give no donor file or table. Its honest refusal is `unsupported`.

## Offline checks

No check is a comparison with one reference file. "New" means the code does not exist yet; the checker must not import either edit tool.

| ID | Check | Code |
|---|---|---|
| C0 | Original sha256 matches before and after; output is the only new or changed file; refusal writes no VI | new (small) |
| C1 | Container parses: header equals duplicate header, data/metadata offsets and sizes, block ranges, no overlap. Also: same block types, ids, order and names; zero padding; no trailing data | parser exists (`rsrcread.parse`); same-inventory, padding and trailing-data rules new |
| C2 | `BDHb` decompresses, declared outer and inner lengths agree, the whole heap walks | exists (`heapread.decompress`, `walk`); exact outer-length rule to be confirmed |
| C3 | `BDPW`: 48 bytes, chunk 0 unchanged, hash_1 = md5(chunk 0 + `LVSR` + 12 zero bytes), hash_2 = md5(hash_1 + md5(heap after its length word)). Rule from `docs/research/0300-binary-edit-recheck.md`, matched on nine fixtures; valid only without `LIBN` and with zero salt | new checker (the only code is inside the edit tool and session scripts) |
| C4 | Save version: `LVSR` first 4 bytes and the whole `vers` block equal the original | readers exist; comparison new |
| C5 | Every block other than `BDHb` and `BDPW` is byte-equal (so `FPHb`, `VCTP`, `DTHP`, `CPC2`, `MUID` are). A difference in `LVSR` after byte 4, `RTSG` or `HIST` is `needs-native` (LabVIEW's own saves change them; no offline rule is known); any other difference is `fail` | `read-rsrc-compare` exists; policy new |
| C6 | Entry-level diagram diff: parse both heaps, bind ids one to one **at definition sites in slot order**, then require every other entry, attribute and order equal except the task's allow list. Task 1: the value body must equal `fffe1dc0`, optional leaf only at its stated place. Task 2: `primResID` = 1051 and all four `primIndex` = 104; optional absence of `clumpNum` (that node) and `firstNodeIdx`. A changed bounds field of the edited constant is `needs-native`; other extras are `fail`. Duplicate or dangling ids are `fail`; an id above `MUID` is `needs-native` | new; `compare-heap-tree` aligns entries but has no id binding or allow list |
| C7 | Wires and terminals: the signals of the output, mapped through the C6 binding, equal the original's (same terminal sets, same source, same node slot per terminal, same wire-table bytes) | `read-heap-wires` reads the fixtures; comparison new |
| C8 | The change list cites the true locations (uid and tag, or offset, in original and output) and claims no load or run result | new, or human review |

The wire reader's own limit applies: signal and source are a parser reading, not LabVIEW's meaning.

## Wrong-answer controls

None has been executed: the checker does not exist. Each must be built and shown rejected before acceptance. Positive controls: each accepted form above (both id variants for task 2) must reach `pass-offline`. The owner's reference files must pass C6 and C7 (for task 1 only with the checker's target set to 2) and give `needs-native` on C5; their resource name differs because the file name does, so C1's name rule is exempted for this control only.

| Task 1 control | Caught by |
|---|---|
| Untouched copy (value 1) | C6 |
| Value written little-endian (`c01dfeff`) | C6 |
| Right value, stale `BDPW` | C3 |
| Recompressed `BDHb` of a new length, later offsets or duplicate header not updated | C1, C2 |
| Right value plus one changed byte in another `BDHb` entry | C6 |
| Right value, save version word changed (with `BDPW` recomputed) | C4 |
| `constant-2-separate.vi` returned | C6 (value 2) |

| Task 2 control | Caught by |
|---|---|
| Untouched copy | C6 |
| `primResID` changed, one or more `primIndex` left 103 | C6 |
| Right primitive, the two input signals exchanged (computes y - x) | C7 (and C6); a binding taken from signal references could hide this |
| Right primitive, one signal or terminal reference dropped | C7 |
| Right primitive, stale `BDPW` | C3 |
| `subtract-normal.vi` returned (compiled code not separated) | C1 (block inventory differs), C5 |

Refusal controls for both: wrong expected sha256; a file with two candidate targets or none; a password-protected, `LIBN`-bearing or unparsable file.

## Native gaps

All unverified:
- the edited file loads with no broken Run arrow and no conversion, repair or save prompt;
- task 1 shows -123456 on Run; task 2 gives x - y (suggested vectors (7,8) to -1, (10,3) to 7, (0,0) to 0);
- the save version LabVIEW reports, and behaviour on save and re-open;
- whether LabVIEW checks the kept `LVSR` hash fields, `RTSG`, `HIST`, or recompiles correctly;
- whether kept ids, `clumpNum` and `firstNodeIdx` are accepted after a primitive change: LabVIEW's own save never showed that form;
- whether the constant's stored bounds clip a longer number;
- other types, values, primitives, diagrams, versions and compiled-code mode.

One owner observation exists outside these tasks: on 2026-12-22 `poc-retry-constant-7.vi` opened in LabVIEW 2026 26.1.1f1 32-bit with no broken arrow, Run showed 7, no version prompt (issue #1459). It covers that one file and value, not saving, and says nothing about -123456 or task 2.

## Acceptance change

**What each task extends** (`method.json`, keys read; nothing edited):
- Existing requirements E1 (preconditions, originals, anchors), E2 (independent keys, versions), E3 (derived-copy diagram changes), E4 (correctness and grounding), E7 (controls). New requirements W1-W5, W7, W8; W6 does not apply (no compiled distribution). W2 asks for "exact native locators": only parser locators (uid, tag, offset) exist, so W2 is only partly met.
- Matrix: new rows `task-WM3-vi-i32-constant` and `task-WM4-vi-primitive-replace` under the designed family ".vi creation and modification" (`covered` as design only, `native: gap`, `executed: false`; original save version "LVSR 26008000, declaration only"). Task 1 is the edit half of `task-WB1-source-rebuild` without the rebuild; both tasks sit beside `task-WM1-diagram-not` but add no node or wire. WB1, WM1 and the `version-*` rows stay as they are.

**What one owner acceptance would have to pin:**
- the two task entries (same fields as the WP1/WP2 entries: request, preconditions, preservation and answer IDs, oracle, planned results, output paths, comparison);
- sha256 of the two originals and two key-only references, plus a provenance, licence and lineage record for the owner fixtures (`benchmark/lineage.json` and `sources.json` have none for them);
- the key file, after a separate key check (input: prompts, originals, references; not this draft's reasoning);
- the checker for C0-C8, its controls and their executed results, reviewed by a separate session;
- `method.json`, `README.md`, `verify_method.py` (task and matrix counts), `build_addendum.py`, `baseline-addendum.json`, `input-pins.json`, `current-pins.json`, `verification.json`, `preparation.json`, the `method.json` hash in `tests/test_wp1_controls.py`, and the `protocol.md` writing-extension list (six tasks to eight).

It would set no quality threshold and no native claim.
