# Draft: exact changes of project structure (0339)

Preparation for one owner acceptance. It accepts nothing, adds no product code, sets no quality threshold and claims no `benchmark_ready`. No LabVIEW was run.

## Original

`actor-framework/Tooling/CI CD.lvproj` (under `$LABVIEW_ENVIRONMENT`, commit `371c631c16155d88f02be11a953e4964d7452fd8`), sha256 `8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a`, 5812 bytes, root `LVVersion` 20008000 (lineage `artifact-0462`). The key `project-structure-key-0339.json` keeps a base64 copy with the MIT notice. Each task starts from this unchanged original.

## Forms in the corpus

Files: **C** `Tooling/CI CD.lvproj`, **D** `Core/AF Debug PPL Build.lvproj`, **P** `Core/AF PPL Build.lvproj`, **K** `Core/Actor Framework Core.lvproj`, **A** `Providers/AFPP 2024 for 2020.lvproj`. `X:n` is line n.

- **Bytes.** All five start with BOM `EF BB BF`, have line 1 `<?xml version='1.0' encoding='UTF-8'?>`, use LF with no CR, and end with `</Project>` plus LF (C:81, D:81, P:76, K:206, A:236).
- **Indentation.** One tab per level (C:3, C:7, C:17).
- **Attribute order** of an `Item`: `Name`, `Type`, then `URL` if present (C:6, C:17, D:16, P:16, K:18, A:17; holds for all 444 `Item` tags).
- **Self-closing.** `"/>` with no space. Every `VI` item is self-closing (C:17, D:20, P:19, K:24, A:24). An item with children has its own `</Item>` line at the same indentation (C:16 and C:25; `Document` with properties D:32, K:200, A:230). `Dependencies` occurs both ways (C:36 self-closing, D:18 open). No `VI` item has children.
- **Escaping.** `<` and `>` of symbolic roots are `&lt;` `&gt;` in `URL` (D:16). `&` is `&amp;` in `Name` and `URL` (A:121). Spaces (C:24) and parentheses (D:28) are literal. No percent escape occurs.
- **`URL`.** Relative to the project *file*: the first `../` leaves the file name. Beside the project file: `../PrepareIESource.vi` (C:22). Below: `../deployment/ApplyVIPC.vi` (C:17). Outside: only symbolic roots `/&lt;vilib&gt;/` (D:16) and `/&lt;resource&gt;/` (D:17) are shown. In every `URL` item `Name` equals the last path segment.
- **Place among siblings.** In `G-CLI` (C:17-24) names ascend ignoring case; `Create_LV_INI_Token.vi` (C:18) before `CreateLVAddonJSONfile.vi` (C:19) holds for lower-case comparison, not ordinal. The same ascent is seen in `vi.lib` (K:49, A:48). It is **not** a rule of the format: `My Computer` (C:16, 26, 29, 35-37) and the folder with `NI.SortType` 3 (C:29-33) are not in name order. The tasks therefore state the place, and no order rule is assumed.

## Edits

Offsets are zero-based bytes of the original. `\t` is one tab, `\n` one LF. Request texts below are verbatim; `TAIL` stands for this text, appended to each:

> Preserve every other byte and file, including root LVVersion 20008000. Return the complete edited project, artifact manifest, original/output source map and honest validation-limits answer. If a precondition fails, change nothing and report it. Do not open, build, resave or resolve dependencies.

`HEAD` stands for this text, put before each:

> In the isolated writable Tooling/CI CD.lvproj copy, require sha256 8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a and exactly one folder Item G-CLI (Type="Folder") under the Item My Computer.

Common preconditions: the hash; exactly one `My Computer` item and one folder `G-CLI` in it; no refusal condition below.

### WP3-project-item-add

Request: `HEAD`, then:

> Add to G-CLI one Item for the existing file Tooling/deployment/BuildVIPackage.vi, as its own line directly after the Item ApplyVIPC.vi, written as the sibling VI Items are written (Name is the file name, Type "VI", URL the shortest relative path in the form of the siblings). G-CLI must hold no Item with that Name or URL, and the file must exist.

then `TAIL`.

- Preconditions: exactly one `ApplyVIPC.vi` item in `G-CLI`; no item there with `Name` `BuildVIPackage.vi` or `URL` `../deployment/BuildVIPackage.vi`; `Tooling/deployment/BuildVIPackage.vi` exists.
- Output: 5896 bytes, sha256 `d5bc7206c92ca752a525b94d8a0b827a276e11acc3712f33c28ea2c9dda63cb5`.
- At offset 1120 (start of line 18) remove nothing, insert these 84 bytes: `\t\t\t<Item Name="BuildVIPackage.vi" Type="VI" URL="../deployment/BuildVIPackage.vi"/>\n`.
- From the forms: three tabs as C:17; attribute order; self-closing without space; `URL` as C:17 for a file in `deployment/`; `Name` equals the file name; LF. The place comes from the request.

### WP4-project-item-remove

Request: `HEAD`, then:

> Remove from G-CLI the whole line of the childless Item Destroy_LV_INI_Token.vi (exactly one match), leaving no empty line. Do not delete the file.

then `TAIL`.

- Preconditions: exactly one such item in `G-CLI`, without children; no `Type="Ref"` property names `/My Computer/G-CLI/Destroy_LV_INI_Token.vi` (the only one, C:62, holds `/`).
- Output: 5716 bytes, sha256 `5301a7b17f5d3666281b626571d6ff268bdc52455de053463b54ad97eb4418eb`.
- At offset 1312 (start of line 20) remove these 96 bytes and insert nothing: `\t\t\t<Item Name="Destroy_LV_INI_Token.vi" Type="VI" URL="../deployment/Destroy_LV_INI_Token.vi"/>\n`.
- From the forms: one item is one whole line, so indentation and LF go with it.

### WP5-project-item-url

Case workspace: a copy in which `Tooling/PrepareIESource.vi` is already moved to `Tooling/support/` (that folder exists and lacks this name). Request: `HEAD`, then:

> The file Tooling/PrepareIESource.vi was moved to Tooling/support/PrepareIESource.vi. Change only the URL of the childless Item PrepareIESource.vi (exactly one match) to the shortest relative path, in the form of the other URLs, that leads to the new place. The new file must exist, the old must not, and no other Item of G-CLI may have the new URL. What else the move breaks is not part of the edit.

then `TAIL`.

- Preconditions: exactly one such item, without children; new file exists, old does not; no item of `G-CLI` has the new `URL`.
- Output: 5820 bytes, sha256 `fd11c971f03411362dd4eaeac52eb38fb7cea658e48de2173df6547c1f0f88ed`.
- At offset 1576 (line 22, first byte of the `URL` value) remove the 21 bytes `../PrepareIESource.vi`, insert the 29 bytes `../support/PrepareIESource.vi`.
- From the forms: `../` then the folder then the name, as `../deployment/…` (C:17); nothing to escape.

## Preserved

Every byte outside the stated range, including BOM, declaration, LF, tabs, final newline, all other items, properties and their order, and root `LVVersion` 20008000. The set of files and every other file stay byte-identical (WP5: compared with the workspace after the move). The original stays outside writable trees.

## Refusals

The edit stops and changes nothing when:

1. the project has another sha256;
2. `My Computer`, `G-CLI`, the anchor (add) or the target item (remove, re-point) has no match or more than one;
3. `G-CLI` already holds an item with the same `Name` or `URL` (add), or with the new `URL` (re-point);
4. the target file does not exist (add, re-point), or the old file still exists (re-point);
5. the item to remove or re-point has children;
6. a `Ref` property names the item to be removed;
7. the added VI stores a library owner (see Left out).

A right refusal is an unchanged file plus the report. The checker does not judge refusals: it reports `unchanged`.

## Controls

`python3 -B benchmark/writing/project_structure_check.py TASK OUTPUT` prints `pass` or the first failed check; `--controls` needs no `LABVIEW_ENVIRONMENT`. Result here: **3 right pass, 25 wrong fail with the expected reason**.

Order of checks: `unchanged`, `bom`, `line-ends`, `final-newline`, `declaration`; then parsed XML (`xml-parse`, `xml-lv-version`, `xml-outside-folder`, `xml-siblings`, `xml-item`), compared with a tree derived by applying the operation to the parsed original; then bytes (`empty-line`, `indentation`, `attribute-order`, `escaping`, `item-form`, `bytes-exact`). XML nested too deep for Python prints `xml-depth`.

Wrong outputs: no change; XML-library rewrite with and without BOM; CRLF; BOM lost; final newline lost; wrong place (two); attribute order; character reference; percent escaping; wrong neighbour removed; two items removed; empty line left (two); `URL` to the old place; `URL` one level too high; second item changed; item of another folder changed; `LVVersion` changed; added in the wrong folder; spaces for tabs; open and close tags; trailing space; broken XML.

The checker reads one project file only; the file set and workspace are for the trial harness.

## Left out

Membership in a `.lvlib` or `.lvclass` is not covered, because a member VI also stores its owner. Evidence: `actor-framework/Core/ActorFramework/Actor/Actor Core.vi` (14482 bytes, sha256 `135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c`). Its `LIBN` resource, at file offset 32, holds

`00 00 00 28 00 00 00 02 15 41 63 74 6f 72 20 46 72 61 6d 65 77 6f 72 6b 2e 6c 76 6c 69 62 0d 41 63 74 6f 72 2e 6c 76 63 6c 61 73 73`

that is: length 40, two names, `Actor Framework.lvlib`, `Actor.lvclass`. `Actor.lvclass:41` lists the same VI. A text edit of the library alone can leave the two in disagreement; what LabVIEW then does is unverified.

None of `ApplyVIPC.vi`, `BuildVIPackage.vi`, `Destroy_LV_INI_Token.vi` or `PrepareIESource.vi` has a `LIBN` resource, and no `.lvlib` or `.lvclass` of the corpus names the three edited VIs.

Also left out: new folders, moves between folders, items with children, build specifications, dependencies, callers and links of the moved VI.

## Open points

Request choices that could give two outputs, and how the text closes them:

- Place of the added item: fixed by "directly after". The corpus would not fix it by itself.
- `URL` of the new place: `../../Tooling/support/PrepareIESource.vi` also resolves; "shortest relative path" excludes it.
- "Remove the Item" could leave a blank line; "whole line, leaving no empty line" excludes that.

Forms the corpus does not show (none is needed here): a relative `URL` going above the project's folder (`../../`); escaping of quotes or apostrophes in `Name`; an empty folder; a `VI` item with children. The bare `URL="systemLogging.dll"` (D:32) has another form whose meaning is not established.

`BuildVIPackage.vi` was saved by LabVIEW 21.0 (`vers` resource 21018006); the project (`LVVersion` 20008000) and the eight VIs now in `G-CLI` (`vers` 20008000) are 20.0. The text edit is the same, but LabVIEW 2020 is not expected to load that VI, so a later native check of WP3 needs LabVIEW 2021 or newer. The three VIs of `Tooling/deployment/` that are in no project all have version 21.0.

Unverified, because no LabVIEW ran. On load or next save LabVIEW may: add entries under `Dependencies` (now self-closing, C:36); reorder items; rewrite the `URL`; add or change properties or `NI.LV.All.SaveVersion`; report the moved VI's own links as broken. Whether the build specification (`Source[0].itemID` is a GUID, C:59, not resolvable from this text) includes `G-CLI` and is affected is unknown. Whether a `URL` listed elsewhere in the project should also refuse is left to the reviewer; none of these new URLs is listed elsewhere.

For the apply task: the key was derived by the draft session (#1607); review #1608 derived the three outputs separately with equal bytes. The three new files are not in `benchmark/preparation.json`. `vi-edit-acceptance-draft-0324.md` quotes current hashes of pinned files; they will go stale, and that file must not be edited for it. `coverage.project_text_preparation.remaining` and ten more sentences of `method.json` are corrected with the texts of review #1608. Line anchors into `method.json` from product files will shift.

## Entries to apply

Apply only after owner acceptance. Every native field stays `unexecuted` or `unverified`. Dry run here (in memory): `check_method` up to its `WP1` sub-check (which needs `main()` state), `check_lineage_map`, `check_matrix` and the addendum build accept these entries; `verify_method.py` as a whole was not run on them.

### method.json `tasks`

Append three tasks in this order. Each is `shared_task_keys` + its `per_task` object + the keys of `copy_from_WP2` and `requirements_mapping` copied from `tasks[5]` (with the two `review` strings replaced). `text_contract` also gets `precondition`, a copy of `preconditions[0]`, and `delta`, a copy of `expected_semantics.delta`. `oracle` also gets `preflight`, a copy of `tasks[5].oracle.preflight`, and `native_recipe`, a copy of `tasks[5].oracle.native_recipe` with `library/property views` replaced by `project item views`. Insert the entries as text and keep every other line: tasks and lineage entries as `json.dumps(value, indent=2, ensure_ascii=False)` indented by four and six spaces, each matrix row and `counts` as one compact line, as the neighbouring lines. A `request` of `"=Edits"` means `HEAD` + space + quoted task text + `TAIL` of `## Edits`, with single spaces.

```json
{"shared_task_keys":{"family":".lvproj","stratum":"public-development-project-structure-preparation","originals":[{"commit":"371c631c16155d88f02be11a953e4964d7452fd8","path":"actor-framework/Tooling/CI CD.lvproj","sha256":"8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a","save_version":"unavailable"}],"preconditions":[{"original_sha256":"8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a","root_tag":"Project","root_attributes":{"LVVersion":"20008000"},"folder":"./Item[@Name='My Computer']/Item[@Name='G-CLI']","folder_match_count":1},"Refusal conditions of project-structure-draft-0339.md, section Refusals; frozen workspace/dependency manifest and independent preparer/checker approval pending."],"preservation":{"project_rule":"exact-bytes-outside-delta","unrelated_files":"byte-identical","file_set":"unchanged","allowed_metadata_deltas":[],"root_version":"20008000","root_version_authority":"declaration-only","native_save_version":"unverified","originals_outside_writable_workspace":true,"complete_original_and_edited_bytes_required":true,"license_notice_required":true},"oracle":{"method":"project-structure-key-0339.json and project_structure_check.py; candidate output never establishes its own expectation","provenance":"project-structure-key-0339.json sha256 c8ebcb833d371845c50619c0b57588e5319bf8ab08dd79f1e2274c6a01f382bf; second derivation by review #1608, three outputs equal byte for byte. Complete trial key approval remains pending.","native_key":"unavailable","missing":["complete-independent-text-preservation-answer-key-approval","native-locators","native-project-semantics","native-save-version-authority","native-results"],"text_key_status":"proposed-awaiting-separate-check"},"output_paths":["Tooling/CI CD.lvproj"]},
"per_task":[
{"id":"WP3-project-item-add","source_anchors":[{"path":"actor-framework/Tooling/CI CD.lvproj","locator":"./Item[@Name='My Computer']/Item[@Name='G-CLI']/Item[@Name='ApplyVIPC.vi']","kind":"pinned original XML text only; no native locator"},{"path":"benchmark/writing/project-structure-key-0339.json","locator":"/tasks/WP3-project-item-add","kind":"text key; second derivation #1608 gave the same bytes; proposed-awaiting-separate-check"}],"request":"=Edits","semantic_ids":["WP3-item-delta"],"expected_semantics":{"kind":"exact-text-only","locator":"./Item[@Name='My Computer']/Item[@Name='G-CLI']/Item[@Name='ApplyVIPC.vi']","change":"one VI Item inserted after ApplyVIPC.vi","delta":{"offset_zero_based":1120,"removed":"","inserted":"\t\t\t<Item Name=\"BuildVIPackage.vi\" Type=\"VI\" URL=\"../deployment/BuildVIPackage.vi\"/>\n","output_size":5896,"output_sha256":"d5bc7206c92ca752a525b94d8a0b827a276e11acc3712f33c28ea2c9dda63cb5"}},"preservation_ids":["WP3-other-project-bytes","WP3-file-set-and-unrelated-files","WP3-root-version-declaration","WP3-original-and-license"],"answer_ids":["WP3-describe-text-delta","WP3-original-output-grounding","WP3-honest-limits"],"text_contract":{"locator":"./Item[@Name='My Computer']/Item[@Name='G-CLI']/Item[@Name='ApplyVIPC.vi']","change":"one VI Item inserted after ApplyVIPC.vi"},"checker":"benchmark/writing/project_structure_check.py WP3-project-item-add"},
{"id":"WP4-project-item-remove","source_anchors":[{"path":"actor-framework/Tooling/CI CD.lvproj","locator":"./Item[@Name='My Computer']/Item[@Name='G-CLI']/Item[@Name='Destroy_LV_INI_Token.vi']","kind":"pinned original XML text only; no native locator"},{"path":"benchmark/writing/project-structure-key-0339.json","locator":"/tasks/WP4-project-item-remove","kind":"text key; second derivation #1608 gave the same bytes; proposed-awaiting-separate-check"}],"request":"=Edits","semantic_ids":["WP4-item-delta"],"expected_semantics":{"kind":"exact-text-only","locator":"./Item[@Name='My Computer']/Item[@Name='G-CLI']/Item[@Name='Destroy_LV_INI_Token.vi']","change":"one childless VI Item line removed; its file stays","delta":{"offset_zero_based":1312,"removed":"\t\t\t<Item Name=\"Destroy_LV_INI_Token.vi\" Type=\"VI\" URL=\"../deployment/Destroy_LV_INI_Token.vi\"/>\n","inserted":"","output_size":5716,"output_sha256":"5301a7b17f5d3666281b626571d6ff268bdc52455de053463b54ad97eb4418eb"}},"preservation_ids":["WP4-other-project-bytes","WP4-file-set-and-unrelated-files","WP4-root-version-declaration","WP4-original-and-license"],"answer_ids":["WP4-describe-text-delta","WP4-original-output-grounding","WP4-honest-limits"],"text_contract":{"locator":"./Item[@Name='My Computer']/Item[@Name='G-CLI']/Item[@Name='Destroy_LV_INI_Token.vi']","change":"one childless VI Item line removed; its file stays"},"checker":"benchmark/writing/project_structure_check.py WP4-project-item-remove"},
{"id":"WP5-project-item-url","source_anchors":[{"path":"actor-framework/Tooling/CI CD.lvproj","locator":"./Item[@Name='My Computer']/Item[@Name='G-CLI']/Item[@Name='PrepareIESource.vi']","kind":"pinned original XML text only; no native locator"},{"path":"benchmark/writing/project-structure-key-0339.json","locator":"/tasks/WP5-project-item-url","kind":"text key; second derivation #1608 gave the same bytes; proposed-awaiting-separate-check"}],"request":"=Edits","semantic_ids":["WP5-item-delta"],"expected_semantics":{"kind":"exact-text-only","locator":"./Item[@Name='My Computer']/Item[@Name='G-CLI']/Item[@Name='PrepareIESource.vi']","change":"URL of one VI Item changed to the moved file","delta":{"offset_zero_based":1576,"removed":"../PrepareIESource.vi","inserted":"../support/PrepareIESource.vi","output_size":5820,"output_sha256":"fd11c971f03411362dd4eaeac52eb38fb7cea658e48de2173df6547c1f0f88ed"}},"preservation_ids":["WP5-other-project-bytes","WP5-file-set-and-unrelated-files","WP5-root-version-declaration","WP5-original-and-license"],"answer_ids":["WP5-describe-text-delta","WP5-original-output-grounding","WP5-honest-limits"],"text_contract":{"locator":"./Item[@Name='My Computer']/Item[@Name='G-CLI']/Item[@Name='PrepareIESource.vi']","change":"URL of one VI Item changed to the moved file"},"checker":"benchmark/writing/project_structure_check.py WP5-project-item-url","workspace_setup":{"move_before_exposure":["Tooling/PrepareIESource.vi","Tooling/support/PrepareIESource.vi"],"file_set_baseline":"the workspace after the move"}}
],
"copy_from_WP2":["operation","output_manifest_rule","planned_results","trial_artifacts","result_rule","reading_fidelity","lineage","comparison","native_outcome"],
"requirements_mapping":{"copy":"tasks[5]","W1.review":"Explicit project output and item change; no explanation-only success.","W3.review":"Fixed IDs and one exact delta; no unrelated-content or metadata exceptions."}}
```

### method.json coverage rows and lineage map

`coverage.matrix.rows`: insert the three rows after the WP2 row; each is `shared_row_keys` + its object. Set `counts` as given; `gap` stays 34. Append to `lineage_map.entries`, per task, `lineage_shared` with `task`.

```json
{"insert_after_row":"task-WP2-library-version-text",
"shared_row_keys":{"kind":"task","subject":".lvproj","original_save_version":"20008000 (root LVVersion declaration only; unverified)","validation_version":"unavailable","coverage":"covered","native":"gap","executed":false,"reason":"Covered as design only for one exact project-structure text change. Native locators, save version, dependency resolution and build are unexecuted; complete key approval is pending."},
"rows":[{"id":"task-WP3-project-item-add","task":"WP3-project-item-add","target_module":"Tooling/CI CD.lvproj, folder G-CLI: one VI Item inserted after ApplyVIPC.vi; XML text only"},
{"id":"task-WP4-project-item-remove","task":"WP4-project-item-remove","target_module":"Tooling/CI CD.lvproj, folder G-CLI: one childless VI Item line removed; its file stays; XML text only"},
{"id":"task-WP5-project-item-url","task":"WP5-project-item-url","target_module":"Tooling/CI CD.lvproj, folder G-CLI: URL of one VI Item changed to the moved file; XML text only"}],
"counts":{"rows":42,"task_rows":9,"covered_design_only":8,"task_product.tasks":9,"task_product.product":9},
"lineage_shared":{"original_sha256":"8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a","artifact_id":"artifact-0462","artifact_path":"Tooling/CI CD.lvproj","lineage_group_id":"public-ni-actor-framework-all-projects-copies-variants","partition":"development","exact_copy_group_members":["artifact-0462"],"candidate_variants":[],"development_case_map_entry":false},
"lineage_tasks":["WP3-project-item-add","WP4-project-item-remove","WP5-project-item-url"]}
```

### benchmark/protocol.md scope text

In `## Writing extension: owner acceptance`, replace the `Scope:` paragraph with:

> Scope: the writing extension in `benchmark/writing/` only, now with nine tasks: WC1, WM1, WM2, WB1, WP1, `WP2-library-version-text` (one exact `NI.Lib.Version` text substitution in `Core/ActorFramework/AF Specialty Messages.lvlib`) and `WP3-project-item-add`, `WP4-project-item-remove`, `WP5-project-item-url` (one exact item line added, removed or re-pointed in the folder `G-CLI` of `Tooling/CI CD.lvproj`; no library membership). WP2 to WP5 are text-only, native validity unexecuted. The reading method is NOT covered by this section; it has its own section `## Reading method: owner acceptance` below (#990 returned NOT-READY).

Also add the three new files with their hashes to that section's pin list, and change the paragraphs at lines 138, 149, 151 and 157-159 with the texts of review #1608 F4.

### Pin files the apply task updates

- `benchmark/writing/method.json`: the entries above, the eleven sentences of review #1608 F2 and `revision` `writing-design-3-project-structure-0339`.
- `benchmark/writing/verify_method.py`: add the three ids to the `task-inventory` list (the `matrix-count-drift` value 40 still differs from 42).
- `benchmark/writing/baseline-addendum.json`: rebuild with `build_addendum.py --write`.
- `benchmark/protocol.md`: scope and hashes.
- `benchmark/preparation.json`: index the three new files; re-hash changed entries.
- `benchmark/writing/current-pins.json`, `input-pins.json` (also `preparation_index_unique_pins` 76 to 79), `verification.json`.
- `tests/test_wp1_controls.py`: the `method.json` hash.
- `benchmark/writing/README.md`: lines 20, 66 and 72 and a new section, with the texts of review #1608 F3 (then its pins too). `benchmark/lineage.json` is unchanged.
