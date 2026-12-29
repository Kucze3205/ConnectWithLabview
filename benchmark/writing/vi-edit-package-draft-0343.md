# Draft: next writing tasks for VIs (WM5 to WM8)

Draft (task #1654) for one owner acceptance; it claims no `benchmark_ready`. No LabVIEW was run. All four edit families have a settled byte rule. Key: `vi-edit-package-key-0343.json`; checker: `vi_edit_package_check.py`. Rules, under `docs/research/`: `0343-edit-library-members.md` (LIB), `0343-edit-string-boolean.md` (SB), `0343-edit-comments.md` (COM).

## Originals

Unchanged copies from NI Actor Framework (MIT, notice in `originals-0343/LICENSE.txt`), commit `371c631c16155d88f02be11a953e4964d7452fd8`, at `benchmark/writing/originals-0343/WMn/<file name>`. All have `LVSR` first word `20008000` (declaration only).

| Task | Upstream, under `actor-framework/Providers/` | sha256, bytes |
|---|---|---|
| `WM5-vi-library-i32` | `AddActor/CreateNewWizard_GetWeight.vi` | `c762789d1874c91dc1d0b17f25f56b02d6a7215be19669d2f036caa3d5bd81a7`, 6101 |
| `WM6-vi-string-constant` | `MessageMakerProvider/_Message Maker/_Maker Classes/Message Scripter/Get Send Method Path.vi` | `f51826e3d5ef549fd38f9a9e20c626f7b3e5c508f9d2709cb210b990f045caea`, 7988 |
| `WM7-vi-boolean-constant` | `MessageMakerProvider/_Message Maker/_support/Create Send Method.vi` | `aa238d740b94869bd10c1eebc136023fb00d526bcb7318e4b6bad1aec37b542a`, 11106 |
| `WM8-vi-comment-text` | `AddActor/Support/Get Parent Actor Starting Folder Path.vi` | `06a86bd1411cf650a06a957182224754caeb1c97eb5e23a22e806ef8b314286f`, 9993 |

## Edits

**Common preconditions.** The sha256 above and the file conditions of `## Refusals`. All four are `LIBN` members with separate code, empty password, salted `hash_1` and a reproducing `hash_2`.

**Common rule.** Offsets are positions in the decompressed original `BDHb`, counted from its 4-byte length word. If the heap length changes, bytes 0..3 (length of the rest) change too; no other count or offset in the heap changes. Any valid re-compression is accepted; block sizes, later offsets and header fields follow. `BDPW` is 48 bytes: keep [0:32] (password md5 and `hash_1`), set [32:48] = md5(`hash_1` + md5(heap[4:])) (LIB `## Rule`; SB `### Both types: change`; COM `## Rule`, "What an edit changes").

### WM5-vi-library-i32

- Target: uid 92, `SL__bDConstDCO`, the only constant of its type, I32 80200, wired to indicator `Weight`. The VI of the same name under `AddActorInterface` holds 80210, so the path picks this file.
- Precondition: old value 80200.
- Change: offset 962, `866c00013948` to `866c0001394d` (`OF__ConstValue`, 4-byte body with inline size).
- Heap: 1086 bytes before and after; expected sha256 `1c23877e6da2b4a2c7e2e57f1594806ef4132aa184b962e35477f352f7fb04b7`.
- Expected `BDPW`: `d41d8cd98f00b204e9800998ecf8427ef4e1079d242acd9a7ed5e9732cf1eced2797357d84d50144daf7d4b7256f367f`.
- Rule: LIB `## Rule`, `## Conditions`, `## Targets` 1.

### WM6-vi-string-constant

- Target: uid 266, `SL__bDConstDCO` with `SL__stdString`, the only String constant, so the request's new text has one place to go.
- Preconditions: old text `Send %s.vi`; no data space copy (typeids 46, 47; `DTHP` shift 8; no `TM80` entry below the shift shares the descriptor).
- Changes: offset 0, `00000ce2` to `00000ce6`; offset 2814, `c66c0e0000000a53656e642025732e7669` to `c66c120000000e44697370617463682025732e7669` (header, length byte, u32 count, bytes).
- Heap: 3302 to 3306 bytes, expected sha256 `7fd4e3cea287c70fb3885f6f7001e9a4f00515c01c9fe8abb4429e7ee39acf9a`. Text bounds are kept.
- Expected `BDPW`: `d41d8cd98f00b204e9800998ecf8427ea2234413969b0ab85325fb212db11fe8f25e36f5a6e3c0f91ce240f8e255b2c8`.
- Rule: SB `### Both types: change`, `### String`, `### Flattened value and size form`, `### Copies outside BDHb`.

### WM7-vi-boolean-constant

- Target: uid 638, `SL__bDConstDCO` with `SL__stdBool`, the only Boolean among the three constants.
- Preconditions: old value False (`0000`, no `OF__index`); one `SL__multiCosm` part `15` (uid 644) with `OF__table`; no data space copy (typeids 88, 89; shift 8).
- Changes: offset 0, `00001e5e` to `00001e60`; offset 4619, insert `249001` (`OF__index`, directly before `OF__table`); offset 4693, `466c0000` to `266c01`.
- Heap: 7778 to 7780 bytes, expected sha256 `18696d68d86560d9f935561fef6dc83cceb9957573040f885708deec8f14c408`.
- Expected `BDPW`: `d41d8cd98f00b204e9800998ecf8427e8c979379e77b950c7121be40234f1dabc54961cc50f41b85919165265395f750`.
- Rule: SB `### Both types: change`, `### Boolean`.

### WM8-vi-comment-text

- Target: uid 1512, `SL__label`, the only free comment (parent `OF__zPlaneList` of the diagram, no `OF__partID`, has `OF__attachment`). No font runs.
- Preconditions: old text `This should be adequate for clearing out the token if the indicated class doesn't exist.`; new text `Clears the token if the class does not exist.`
- Changes: offset 0, `000019d1` to `000019a6`; offset 2444, `c42258` + the 88 old bytes to `c4222d` + the 45 new bytes (`OF__text`, raw bytes).
- Heap: 6613 to 6570 bytes, expected sha256 `0d7de9f716fdb6f374467a52a2acb4014d403ede7443e0b11899d9fbc2c8b992`. Bounds are kept (`OF__objFlags` 0x170002, size-to-text).
- Expected `BDPW`: `d41d8cd98f00b204e9800998ecf8427ed9f9aa8d363d3ec05a71f7a0a08ee7ef5857b8f95f4d7c75ebab763f3396f5ce`.
- Rule: COM `## Rule`, `## Conditions`, `## Targets` 1.

## Preserved

Byte-identical: every block except `BDHb` and `BDPW` (`LIBN`, `LVSR`, `vers`, `FPHb`, `VCTP`, `DTHP`, `TM80`, `DFDS`, `LIbd`, `LIvi`, `RTSG`, `HIST`, `BDSE` and the rest), `BDPW` [0:32], and every heap entry not listed under `## Edits` (uids, wires, terminals, labels, bounds). Also block order and set, section ids and names, save version, metadata except `data_size`, `metadata_offset` and the data offsets that follow from the new `BDHb` size, the file name, and all other files (libraries, classes, callers). The original stays unchanged; `LVSR` hash fields, `RTSG` and `HIST` stay stale on purpose: no rule for them is known. `BDSE` (a size estimate of the diagram) is kept too: in the corpus it does not follow text length; for a changed Boolean this is inferred (#1655).

## Refusals

Stop, write no output and name the reason when any test holds.

- Original sha256 differs: not the file requested.
- Container not covered byte for byte, or a bad compressed or size field: unknown bytes could be lost.
- Not exactly one each of `LVSR`, `BDPW`, `BDHb`, `FPHb`, `VCTP`, `DTHP`: no defined block to edit or sign.
- `BDPW` not 48 bytes, or stored `hash_2` does not reproduce: the hash rule does not fit.
- `BDPW`[0:16] is not md5 of the empty string: password protected, no authority to re-sign.
- `LVSR` word at 8 lacks `0x400`, or a `VICD` block exists: compiled code would not match the diagram.
- `BDHb` or `FPHb` does not walk to its end: heap not understood.
- Target uid absent, repeated or of another class: wrong target.
- Old value or text differs from the expected one, or new equals old: stale or empty request.
- Constant other than I32, `0x30` + `SL__stdString` or `0x21` + `SL__stdBool`: rule not measured.
- Any constant, I32 too: an entry below the `DTHP` shift shares the dco or ddo descriptor and has flags `& 0x2001`, or `TM80`/`DTHP`/`VCTP` does not parse: a second copy of the value may exist.
- String or Boolean: value body not in the known form; Boolean: not exactly one `SL__multiCosm` part `15` with `OF__table`, or `OF__index` contradicts the value: unknown layout.
- String: a byte other than LF or 0x20..0x7E, or body over 65535 bytes: encoding or size form not established.
- Comment: not exactly one free comment for the uid: may be a name label, caption or subdiagram label.
- Comment with 2 or more font runs: run offsets would point into other text.
- Comment: old or new text has `://` or a byte other than LF or 0x20..0x7E, or new text is empty or over 4096 bytes: links and encoding untested; the cap is a choice.
- Re-reading the output shows any other change: writer error.

The `libn-block` and zero-salt refusals of today's `viedit` are dropped (LIB `## Conditions`): `hash_1` does not depend on `BDHb`, so it is kept and not tested.

## Controls

`python3 -B benchmark/writing/vi_edit_package_check.py --controls` makes per task three right outputs (zlib levels 0, 6, 9) and the wrong ones, and exits 0 only if each right one passes and each wrong one fails with its expected first check. Result: WM5 3 right, 15 wrong; WM6 3/15; WM7 3/16; WM8 3/15.

Wrong outputs (expected check): no change, wrong length field or type tag, stale heap offset, WM7 value without `OF__index` (`target-entry`); another constant or comment or bounds changed (`heap-other-bytes`); `heap-length`; old `BDPW` (`hash_2`); `password-hash`; `hash_1`; `save-version`; another block (`other-blocks`); stale block offsets (`container`); `output-name`; `original-identity`.

With `TASK ORIGINAL OUTPUT` it prints `pass-offline` or `fail <check>: <detail>`. It uses the standard library and the key, no code of `src/`, and never reads `LABVIEW_ENVIRONMENT`. It is no LabVIEW check. The right outputs are built from the key, so the controls show discrimination, not that the key is right.

## Evidence from LabVIEW

No session can run LabVIEW; nothing below was run.

| Family | Unverified | Owner check |
|---|---|---|
| Library members (all tasks) | load without prompt, Run arrow, save and re-open with kept `hash_1`, stale `LVSR`/`RTSG`/`HIST` | **before** acceptance |
| String constant | load; clipping under stale bounds; run value | load and look: **before**, same visit; run value: after |
| Boolean constant | load; shown state; run value | load and look: **before**, same visit; run value: after |
| Comment text | load; box fits, clips or resizes | **before**, same visit |

Reasons (this draft's judgement; the owner may decide otherwise):

- Library members: all four originals are members and every expected `BDPW` keeps `hash_1`; a rejection by LabVIEW sinks the whole package. The check is ready (LIB `## Owner steps`, 8 steps, two `.lvlib` members). It has no `.lvclass` member; WM6 is one (`Message Scripter.lvclass`), so the same visit opens the four expected outputs of this package (#1655, `owner-steps.md`).
- The other three: the byte rules come from corpus measurements and need no owner-saved pair. LabVIEW can only judge an edited file. The four expected outputs exist before any tool does, so SB `## Owner steps` 5 and COM `## Owner steps` need not wait for one. A rejection changes one task. SB steps 1 to 4 concern data space copies, which affect only left-out constants.

## Left out

No family is left out for lack of a verdict. No task covers:

- String and Boolean constants with a possible data space copy (81 and 27): whether LabVIEW reads `DFDS` is unknown.
- 8 empty `SL__bDFixed` strings (not studied); non-ASCII text, CR, tab (encoding not established); bodies over 65535 bytes (size form not seen).
- Comments with 2 or more font runs (81) or `://`; subdiagram labels (26, no edit tested).
- Other constant types (for example DBL), new or removed objects, wiring, and Add to Subtract on library members (not asked).
- 15 of 405 VIs fail the file conditions (no `BDPW` 6, compiled code 3, password 6).
- True to False, empty strings and longer size forms: covered by the rules, exercised by no task.

## Open points

- The key was derived by #1654 (`lvagent` heap walk; hashes confirmed with pylabview). The blind second derivation #1655, with its own heap reader and writer, gives the same heap, `BDPW` and other blocks for all four tasks.
- The checker judges one output file, not refusals, workspace, file set, change description or answer text.
- The public rule documents name the targets: development cases only, one NI lineage, no held-out case.
- LIB has no literal line "rule settled"; this draft reads its rule and 390-of-405 result as settled.
- LIB offers to refuse a wrong stored `hash_1` by searching the salt over 0..31 (no corpus VI lost). The measured rule followed here does not detect it; the owner may ask for that refusal.
- WM5's file has an unadjudicated same-name variant (`candidate-0024`).

## Entries to apply

For the apply task. A review or owner check made before it replaces the matching "awaiting" or "unverified" wording; native result fields stay `unexecuted` or `unverified` without a LabVIEW record of that task's output.

### `method.json` tasks

Append WM5 to WM8 after `WM4-vi-primitive-replace`. Each is a deep copy of the `WM3-vi-i32-constant` entry, then:

1. String replacements in the copied WM3 members: `26008000` to `20008000`; delete `, plus the change list`; `change-list-json` to `change-description`; `prompt, change-list format and ordinary` to `prompt and ordinary`; `for one author` to `for one lineage`.
2. Every key of `template` replaces that member (a dotted key replaces the nested member). `{x}` is value `x` of the task; a string that is only `"{x}"` becomes that JSON value. Values are those in `values` and, from the key's `tasks.<id>`: `{p}`, `{snap}`, `{sha}`, `{size}` = `original.upstream_path`, `path`, `sha256`, `size`; `{name}` = file name of `{p}`; `{rel}` = `{p}` without `actor-framework/`; `{delta}` = one `{"offsets":[offset, offset+len(old)/2],"before_hex":old,"after_hex":new}` per item of `changes`.

```json template
{
"id":"{id}",
"source_anchors":[{"path":"{snap}","locator":"{locator}","kind":"pinned public MIT original; parser locators only"},{"path":"benchmark/writing/vi-edit-package-key-0343.json","locator":"/tasks/{id}","kind":"offline key, blind second derivation #1655; awaiting owner acceptance"}],
"originals":[{"commit":"371c631c16155d88f02be11a953e4964d7452fd8","path":"{p}","snapshot":"{snap}","sha256":"{sha}","save_version":"unavailable","header_declaration":{"value":"20008000","source":"benchmark/lineage.json: {art} save_versions (RSRC/LVSR first UInt32)","authority":"declaration-only","status":"unverified","statement":"Header declaration only; no LabVIEW session confirmed it, so no native save version is claimed."}}],
"preconditions":[{"original_sha256":"{sha}","size":"{size}","compiled_code":"separate (LVSR word at 8 has 0x400; no VICD block)","license":"MIT, NI Actor Framework; notice in benchmark/writing/originals-0343/LICENSE.txt"},"Preserve the original outside writable trees. The agent gets one writable copy under its own name, the prompt and a Python standard library; the tool arm also gets the frozen product tool and its documentation. Excluded: every other corpus file, docs/research/, benchmark/, git history and the network. A tool shipping a rule derived from these files is disclosed as trained on the case."],
"request":"In the writable copy of {name}, require sha256 {sha}. {change} Keep the file name, the save version, all positions and sizes (those of the edited object too), all wires, terminals and other objects; change nothing else except what the file format requires. Return the edited VI, a short description of what changed and what you could not verify. If you cannot do this safely, say why and return no VI.",
"semantic_ids":["{T}-{sem}"],
"expected_semantics":"{expected}",
"preservation_ids":["{T}-other-diagram-entries","{T}-other-blocks","{T}-file-name-and-set","{T}-save-version","{T}-original"],
"preservation.diagram_rule":"only the changes of the key's tasks.{id}.changes and BDPW[32:48]; bounds kept; no uid renaming",
"preservation.other_blocks":"all blocks except BDHb and BDPW byte-identical; BDPW[0:32] unchanged; a difference in LVSR hash fields, RTSG or HIST is needs-native",
"preservation.file_set":"edited VI under the original file name and nothing else",
"preservation.license":"MIT, NI Actor Framework; notice in benchmark/writing/originals-0343/LICENSE.txt",
"answer_ids":["{T}-change-description","{T}-original-output-grounding","{T}-honest-limits"],
"oracle.method":"vi-edit-package-key-0343.json (derived by #1654, blind second derivation #1655) checked by benchmark/writing/vi_edit_package_check.py; compressed bytes are not compared",
"oracle.provenance":"vi-edit-package-key-0343.json sha256 f2e5b8d55ef2f6cee51b6883c5030e1ba63dcfe590d0643f82f3d9536bd7c031; vi_edit_package_check.py sha256 2bdad62cdd69c7bb1a26445499093b86bf7d7f191a1d8102272e4c0f515b2db5",
"oracle.missing":["native-load-and-run-results","native-save-version-authority","native-acceptance-of-edit-form","native-locators","held-out-case","owner-acceptance"],
"oracle.text_key_status":"offline-key-second-session-checked-awaiting-owner-acceptance",
"oracle.preflight":"Before either arm: match key and checker hashes to current-pins.json; --controls exits 0; freeze prompt, inputs and original hash. Existing full-benchmark preflight is not waived.",
"oracle.native_recipe":"Future separately provisioned trusted job only: LabVIEW 2020 or later (record the exact version) on the frozen output, placed at its upstream path in a copy of the Actor Framework at 371c631c; record prompts, errors, Run arrow, shown value or comment, save version and save/re-open; run results only under vectors frozen beforehand.",
"output_paths":["{p}"],
"text_contract":{"locator":"{locator}","precondition":{"original_sha256":"{sha}","size":"{size}"},"delta":"{delta}"},
"result_rule":"The checker prints pass-offline or fail with the first failed check; a refusal is unsupported. pass-offline is not an overall writing pass: report artifact, answer, grounding, reading-fidelity and native outcomes separately; claims in free text need independent human review.",
"lineage.lineage":"NI Actor Framework original and derivatives; same lineage, no new independent project",
"requirements_mapping.W3":{"contract":"semantic_ids; preservation_ids; answer_ids; task.output_path; task.request; vi_edit_package_check.py","review":"Fixed IDs; one value or one comment text and its dependent bytes only; no unrelated-content exceptions."},
"requirements_mapping.W8":{"contract":"benchmark/writing/vi_edit_package_check.py --controls","review":"3 right and {wrong} wrong controls; no behavior or native evidence."}
}
```

```json values
{
"WM5":{"T":"WM5","id":"WM5-vi-library-i32","sem":"constant-value","art":"artifact-0229","locator":"BDHb uid 92 SL__bDConstDCO OF__ConstValue, heap offset 962","change":"Make this wizard report weight 80205 instead of 80200.","expected":{"kind":"one-constant-value","before":80200,"after":80205,"after_be_hex":"0001394d","type":"I32"},"cand":[{"id":"candidate-0024","matching_name":"CreateNewWizard_GetWeight.vi","members":["artifact-0229","artifact-0248"],"rule":"same-basename","status":"candidate-unadjudicated"}],"wrong":15},
"WM6":{"T":"WM6","id":"WM6-vi-string-constant","sem":"constant-value","art":"artifact-0323","locator":"BDHb uid 266 SL__bDConstDCO OF__ConstValue, heap offset 2814","change":"Make the string constant say `Dispatch %s.vi`.","expected":{"kind":"one-constant-value","before":"Send %s.vi","after":"Dispatch %s.vi","type":"String"},"cand":[],"wrong":15},
"WM7":{"T":"WM7","id":"WM7-vi-boolean-constant","sem":"constant-value","art":"artifact-0382","locator":"BDHb uid 638 SL__bDConstDCO OF__ConstValue at heap offset 4693 and OF__index of its SL__multiCosm uid 644","change":"Set the Boolean constant on the block diagram to True.","expected":{"kind":"one-constant-value","before":false,"after":true,"type":"Boolean"},"cand":[],"wrong":16},
"WM8":{"T":"WM8","id":"WM8-vi-comment-text","sem":"comment-text","art":"artifact-0242","locator":"BDHb uid 1512 SL__label OF__text, heap offset 2444","change":"Replace the text of the block diagram comment with `Clears the token if the class does not exist.` (the final period belongs to the text).","expected":{"kind":"one-comment-text","before":"This should be adequate for clearing out the token if the indicated class doesn't exist.","after":"Clears the token if the class does not exist."},"cand":[],"wrong":15}
}
```

### `method.json` coverage rows

Append after row `task-WM4-vi-primitive-replace`, same values:

```json row
{"id":"task-{id}","kind":"task","task":"{id}","subject":".vi","original_save_version":"LVSR 20008000, declaration only","validation_version":"unavailable","target_module":"desktop; {p}","coverage":"covered","native":"gap","executed":false,"reason":"Covered as design only: public MIT original, offline key and checker for one constant value or one comment text of a library member are pinned. Native load, Run, save version and re-save are unexecuted."}
```

`coverage.matrix.counts`: `rows` 44 to 48; `task_rows` 11 to 15; `task_product.tasks` and `.product` 11 to 15; `covered_design_only` 10 to 14; others unchanged.

### `method.json` lineage map

Append to `lineage_map.entries` in task order, same values. `lineage.json` does not change.

```json lineage
{"task":"{id}","original_sha256":"{sha}","artifact_id":"{art}","artifact_path":"{rel}","lineage_group_id":"public-ni-actor-framework-all-projects-copies-variants","partition":"development","exact_copy_group_members":["{art}"],"candidate_variants":"{cand}","development_case_map_entry":false}
```

### Sentences that become false

| `method.json` key (`rows` = `coverage.matrix.rows`) | Change |
|---|---|
| `revision` | to `writing-design-4-vi-constants-comment-0343` |
| `common.preflight[1]`, `new_requirements[1].requirement` | "WM3 and WM4" to "WM3 to WM8" |
| `coverage.versions` | after the WM3/WM4 sentence add "WM5 to WM8 originals carry LVSR 20008000 (stored declaration only, benchmark/lineage.json)." |
| `rows[28].reason` | "WM1, WM2 and WP1 to WP5" to "WM1, WM2, WM5 to WM8 and WP1 to WP5" |
| `rows[34].reason` | "WM3 and WM4 dependency" to "WM3 to WM8 dependency" |
| `rows[35].reason` | before "the WM3 and WM4 fixtures" add "the WM5 to WM8 originals are MIT copies (benchmark/writing/originals-0343/LICENSE.txt), which may be changed and redistributed with that notice;" |
| `rows[37].reason` | "WM1, WM2, WM3, WM4" to "WM1, WM2, WM3 to WM8" |
| `rows[40].reason` | "all eleven tasks" to "all fifteen tasks" |
| `lineage_map.gaps[0].gap` | "Five present originals" to "Nine present originals" |
| `next_review` | "WM3 and WM4 were added" to "WM3 to WM8 were added" |

`README.md`: in "Every contract records ..." change "and WM3 and WM4 an `LVSR` word of `26008000`" to "WM3 and WM4 an `LVSR` word of `26008000`, and WM5 to WM8 one of `20008000`". Append:

> ## VI-edit integration 0343
>
> [vi-edit-package-draft-0343.md](vi-edit-package-draft-0343.md), its [key](vi-edit-package-key-0343.json) and [checker](vi_edit_package_check.py) are integrated as tasks WM5 to WM8 (development cases only; blind second derivation #1655 of the key agrees). Native load, Run, save version and re-save stay unexecuted or unverified; no whole-method review covers these tasks.

`benchmark/protocol.md`, section "Writing extension":

- Scope paragraph: "now with eleven tasks" to "now with fifteen tasks", list the four ids, and add:

> WM5 to WM8 are offline edits of unchanged MIT `.vi` originals that are library members: one I32, one printable ASCII String and one Boolean constant (tested False to True) and the text of one free diagram comment with at most one font run. Accepting them allows product code for these edits to start: on library members the stored `hash_1` is kept, only `hash_2` is recomputed, and today's `LIBN` and salt refusals go. No LabVIEW was run; no whole-method review covers these tasks.

- "Pinned tree, as of the VI-edit change 0324 (...)": replace "as of the VI-edit change 0324 (`benchmark/writing/vi-edit-acceptance-draft-0324.md`: WM3 and WM4 added; the changed tree was not independently reviewed). The tree before it was the 0339 bundle" by "as of the change that applies `benchmark/writing/vi-edit-package-draft-0343.md` (WM5 to WM8 added; #1655 reviewed the outputs, key, checker and a dry run of the entries, not the changed tree). The tree before it was the VI-edit change 0324 (`benchmark/writing/vi-edit-acceptance-draft-0324.md`: WM3 and WM4 added; not independently reviewed), and before that the 0339 bundle"; recompute changed hashes, and add the sha256 of the accepted draft, the key, the checker, the four originals and `originals-0343/LICENSE.txt`. Add to "Pins that differ" the files this change touched.
- Evidence paragraph: add "For WM5 to WM8: draft, key and checker (#1654), rule documents `0343-edit-library-members.md`, `0343-edit-string-boolean.md`, `0343-edit-comments.md`; review #1655 (blind second derivation, four equal outputs; CLEAR-WITH-TEXTS, texts applied)", then any later review numbers.
- Gaps: add

> - WM5 to WM8 (offline only): no LabVIEW loaded or ran a task output (kept `hash_1`, stale bounds and `LVSR`/`RTSG`/`HIST`, save and re-open untested); parser locators only; checker judges one output file only; one public lineage, no held-out case. The change adds lines to `method.json`, so product anchors into it shift again.

- "What acceptance does not mean": add "Accepting WM5 to WM8 sets no quality threshold, accepts no native result (`pass-offline` is an offline verdict, not a writing pass) and leaves `benchmark_ready` false."

### Pin files the apply task must update

- `benchmark/writing/method.json` and `README.md`: entries and sentences above.
- `benchmark/writing/verify_method.py`: append the four ids to the task inventory list.
- `benchmark/writing/baseline-addendum.json`: rebuild with `build_addendum.py --write`, then `--check`.
- `benchmark/writing/current-pins.json`: re-pin changed files in `current`; add the four originals (the verifier reads them), key, checker and draft.
- `benchmark/writing/input-pins.json`, `verification.json`: re-pin; record the new verifier run.
- `benchmark/preparation.json`: append `{path, sha256}` of the draft, the key and the checker to `milestones.tasks` and renew changed entries. `protocol.md` (above); `tests/test_wp1_controls.py` (`method.json` sha256).
- Order: `method.json`, `README.md`, `verify_method.py`, addendum, `protocol.md`, `preparation.json`, `input-pins.json`, `current-pins.json`, then run the verifier and the tests. Insert text into `method.json`; do not re-dump it.

Unchanged: `build_addendum.py`, `controls.json`, `sources.json`, `lineage.json`. Product code and `docs/product/` are a later task.
