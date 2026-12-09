# WP2 method.json entry and Apply list (0242, issue #1060)

Status: **prepared edits, not applied, not run.** Nothing in this file or in `wp2-entry-0242.json` has been executed against `verify_method.py` or `build_addendum.py` (no dry run, by the task). No accepted file, pin map or `protocol.md` was changed. The checks below come from reading the verifier source, not from running it. No LabVIEW was run and no LabVIEW behaviour is claimed.

Data: `wp2-entry-0242.json` has `task_entry` (25 fields, WP1 order, asserted equal to the key order of `method.json:522-755`), `matrix_row`, `counts`, `controls` (null, see Apply 6) and one extra key `lineage_map_entry` (required, found by reading `verify_method.py:727-795`; see Apply 3).

Base hashes (all line numbers below refer to these): method.json `47f1c183`, verify_method.py `33f0150b`, README.md `bc66c763`, baseline-addendum.json `d0782486`, build_addendum.py `bcd82f53`, controls.json `f477bcd1`.

## Apply

One owner-gated change applies items 1 to 4 (items 5 and 6 need no edit), then the addendum rebuild (7), then the pin cascade (8) listed in `docs/research/0240-acceptance-bundle-plan.md:27-38`. Apply the `method.json` edits **bottom-up** (largest line first) so the line numbers stay valid. "JSON" means `json.dumps(value, indent=2, ensure_ascii=False)` of the named key of `wp2-entry-0242.json`, with every continuation line indented by the stated number of spaces. Compact one-line values use `json.dumps(value, ensure_ascii=False)` (default separators, as the neighbouring lines).

### 1. `benchmark/writing/method.json` (7 edits, bottom-up)

| # | Lines | Old text | New text |
|---|---|---|---|
| 1a | 1017 | `all three present originals share it` | `all four present originals share it` (WM1, WM2 `.ctl`, WP1, WP2) |
| 1b | 1013 | `      }` (closes the `WP1-project-build-text` lineage entry, 1001-1013) | `      },` and then, at 6 spaces, the JSON of `lineage_map_entry` (insert before `    ],` at 1014; it must stay last: `verify_method.py:768` requires entries in task order) |
| 1c | 866 | `Gap: all five tasks lack an independently established and separately checked native key.` | `Gap: all six tasks lack an independently established and separately checked native key.` |
| 1d | 838 | `WP1 covers one XML property text only, not direct creation or modification.` | `WP1 and WP2 each cover one XML property text only, not direct creation or modification.` (family-04 stays `coverage: gap`) |
| 1e | after 834 (end of the `task-WP1-project-build-text` row, before `family-01` at 835) | (insert; the WP1 row already ends with a comma) | one new line at 8 spaces: the compact JSON of `matrix_row`, followed by a comma. The verifier takes task rows in `rows` order and needs `[r['task'] ...] == [t['id'] ...]` (`verify_method.py:826-829`), so it sits after WP1, not next to `family-04` |
| 1f | 828 | `"counts": {"rows": 38, "task_rows": 5, "task_product": {"tasks": 5, "families_per_task": 1, "original_save_versions_per_task": 1, "validation_versions": 1, "targets_per_task": 1, "product": 5}, "uncovered_family_rows": 18, "version_rows": 6, "limitation_rows": 9, "covered_design_only": 4, "gap": 34, "native_covered": 0, "executed": 0},` | `"counts": {"rows": 39, "task_rows": 6, "task_product": {"tasks": 6, "families_per_task": 1, "original_save_versions_per_task": 1, "validation_versions": 1, "targets_per_task": 1, "product": 6}, "uncovered_family_rows": 18, "version_rows": 6, "limitation_rows": 9, "covered_design_only": 5, "gap": 34, "native_covered": 0, "executed": 0},` (= `counts` of the JSON; `gap` stays 34 because WP2 is `covered`, not a gap; the plan's "gap 34 changes" is not needed) |
| 1g | 755 | `    }` (closes WP1, the last element of `tasks`; 756 is `  ],`) | `    },` and then, at 4 spaces, the JSON of `task_entry` |

The table is already in descending line order (1017 down to 755): apply 1a first and 1g last.

Check by arithmetic from the matrix verifier (`verify_method.py:815-846`): rows 39 = 6 task + 18 family + 6 version + 9 limitation; covered 5 + gap 34 = 39; `task_product.product` 6 = 6 x 1 x 1 x 1 x 1.

### 2. `benchmark/writing/verify_method.py` (2 edits)

| # | Lines | Old text | New text |
|---|---|---|---|
| 2a | 119-120 | `    need([t["id"] for t in tasks] == ["WC1-create-vi", "WM1-diagram-not",` / `         "WM2-typedef-cluster", "WB1-source-rebuild", "WP1-project-build-text"], "task-inventory")` | line 119 unchanged; line 120 becomes `         "WM2-typedef-cluster", "WB1-source-rebuild", "WP1-project-build-text",` plus a new line `         "WP2-library-version-text"], "task-inventory")` |
| 2b | 930 | `         matrix_case([{'path': ['coverage', 'matrix', 'counts', 'rows'], 'value': 39}])),` | same with `'value': 40`. Reason: control `matrix-count-drift` (929) must stay a wrong count and must be rejected as `matrix-counts`. After 1f the true count is 39, so 39 would be accepted and the verifier would raise `negative-control-accepted:matrix-count-drift`. This edit is **not** in the plan or the draft; it was found by reading `verify_method.py:929-930` |

No other count or task-list check was found: `grep` for `five`, `== 5`, `[4]`, `[:4]`, `range(5)`, `39`, `len(method` found only: `:569` and `:878` use `tasks[4]` (WP1, index unchanged because WP2 is appended), `:600` uses `tasks[:4]` (the synthetic four, unchanged), `:815-846` recompute counts from the rows (so 1e and 1f must agree).

### 3. `lineage_map_entry` (inside edit 1b; why it is needed)

`verify_method.py:768` requires `[e['task'] for e in lineage_map.entries] == [t['id'] for t in tasks]`. Without the entry the verifier fails with `lineage-map-tasks`. The entry's values were read from `benchmark/lineage.json` (not edited): `artifact-0026` at `:592-603` (path, sha256 `83bd1049...`); exact-copy group with the single member `artifact-0026` (`:38750-38755`); both candidate rows containing it (`candidate-0004` same-basename, `candidate-0195` same-declared-qualified-name, members `artifact-0026` and `artifact-0525`; the verifier requires the complete set, `verify_method.py:757-765`); and `development_case_map` entry `library-specialty.json` sha256 `36cb28e9...` (`:36162-36167`, duplicate map `:41046`). The WP1 entry has no `source` line anchors (only consumers need them), and neither does this one.

### 4. `benchmark/writing/README.md` (3 edits)

| # | Lines | Old text | New text |
|---|---|---|---|
| 4a | 20 | `(WM1, WM2 and WP1 also carry a` | `(WM1, WM2, WP1 and WP2 also carry a` |
| 4b | 20 | `WP1 text-only preparation uses the exact pinned XML/byte locator` | `WP1 and WP2 text-only preparation use the exact pinned XML/byte locator` |
| 4c | after 68 (end of file) | (append; a blank line, then) | `## WP2 integration 0242 — public library-text preparation` / blank / `The unaccepted draft [wp2-draft-0237.md](wp2-draft-0237.md) and the independently derived [key](wp2-key-0238.json), checked by #1039 and corrected under #1044, are integrated as a sixth task, `WP2-library-version-text`: one exact byte substitution of the `NI.Lib.Version` text `1.0.0.0` to `1.1.0.0` in `Core/ActorFramework/AF Specialty Messages.lvlib`. `NI.Lib.SourceVersion` and root `LVVersion` 20008000 are preserved declarations only. Text, native validity, dependencies, build and behavior stay `unexecuted`; native save version and overall writing stay `unverified`. The family-04 row stays a gap: direct creation, item add or remove and other versions are uncovered. This tree awaits an independent review and owner acceptance.` |

The README was read only at lines 20, 52-54, 66 and the tail; it states "fifth task" at `:54` for WP1, which stays true.

### 5. `benchmark/writing/controls.json`: no edit

The verifier does not iterate tasks in controls: `verify_method.py:958-1000` fixes `examples` to 3 synthetic ids, `strata` to `{synthetic, project_text}` and the project controls to `WP1-project-build-text` (`:677-709`). A WP2 control set would need new verifier code and a new stratum, which is outside this task. `controls` in the JSON is therefore `null`. The key's own refusal controls (4) and wrong outputs (6) stay in `wp2-key-0238.json` and no repository script re-executes them (see Gaps).

### 6. `benchmark/writing/build_addendum.py`: no edit

Its `PENDING` and `DERIVED` tables are task-independent (`build_addendum.py:27-42`) and it builds one `tasks` row per `method.json` task. The three `pending-preparer-freeze` values (#984 f5: `allowed_inputs_hash`, `common_prompt_hash`, `ordinary_editing_capabilities`) stay pending because that file is not edited.

### 7. Rebuild `benchmark/writing/baseline-addendum.json` (after edits 1 to 4)

From the repository root, with `LABVIEW_ENVIRONMENT` unset or set to the prepared environment:

```
python3 -I -B benchmark/writing/build_addendum.py --write
python3 -I -B benchmark/writing/build_addendum.py --check
```

Argument parsing (`build_addendum.py:177-181`): exactly one argument, `--write` or `--check`. `--write` writes `baseline-addendum.json` from `method.json` and then runs the check; `--check` alone recomputes and compares. Expected change, from reading `build()` (not run): a sixth `tasks` row for `WP2-library-version-text` (`method_locator` `/tasks/5`, `originals` row with `location: environment` and `read_path` `actor-framework/Core/ActorFramework/AF Specialty Messages.lvlib`), `id_lists.count` up by 9 (1 semantic + 5 preservation + 3 answer IDs), new `requested_change_hash`, `original_manifest_hash`, `id_lists.sha256` and `method.sha256`. The three `pending-preparer-freeze` entries and nine owner-pending entries keep value null. The addendum's `__pycache__` risk: always `-B`.

### 8. After the content edits (outside this task)

Cascade in the order of `docs/research/0240-acceptance-bundle-plan.md:29-36`: `preparation.json` entries, `input-pins.json`, `current-pins.json`, `verification.json` (re-run `python3 -I -B benchmark/writing/verify_method.py` and store stdout), then `protocol.md` including its hash table at `:139-147`. A new independent review of the method.json edit must precede the owner request (plan `:38`; #1044 reviewed the draft and key only).

## Findings carried

| Finding | Resolution in the entry |
|---|---|
| #1044 N1 (no preservation slot for SourceVersion) | **Resolved.** `preservation` gets `source_version_property` `NI.Lib.SourceVersion`, `source_version` `"536903680"` (string, as `root_version`) and `source_version_authority` `declaration-only`; `preservation_ids` keeps `WP2-source-version-property`. The value 536903680 comes from draft:18 and the key's `byte_identical_elements`. These three fields are not read by `verify_method.py` (it checks only WP1's `preservation`), so only the later review can judge them. |
| #1044 N2 (key pins the draft by whole-file hash `cd1ba12a`) | **Resolved inside the entry:** `oracle.provenance` pins the draft by scope (lines 1-51: Candidate original, Instruction) and pins the key by its sha256 `12a845f6...`. **Stays a gap outside it:** `wp2-key-0238.json:40` and `wp2-key-0238.md:10` still name the old hash; they are not edited here, and a later pin map must pin the scope. |
| #1044 N3 (`text_span_*` not in WP1's delta format) | **Resolved by dropping them.** `expected_semantics.delta` and `text_contract.delta` carry only WP1's 8 delta fields (values from the key: offset 1096, line 5, `30`/`31`, size 1401, 1 byte). The precondition keeps WP1's 7 fields and omits the key's extra `original_size`, `match_count_anywhere_in_tree` and `raw_text_hex`. The span values stay available at the key's `/text_contract`, which the second `source_anchors` row names. |
| #1039 F3 (four unchecked non-native claims) | **Stays a gap.** The claims (draft:31, 32-33, 86, 104) were not checked in this session. The entry uses none of them: no field says "smallest public `.lvlib`", "would still declare membership" or "would refuse today", and the `21008000` sentence is not carried. Checking them needs a separate session. |

Other choices made while mapping the 25 fields (each differs from or adds to the draft's wording):
- `originals[0].path` and `source_anchors[0].path` carry the `actor-framework/` prefix, as WM1 and WM2 do, because `build_addendum.py:62-69` reads environment originals as `LABVIEW_ENVIRONMENT/<path>`. The draft (draft:112) gives the path without the prefix. `output_paths` and `lineage_map` `artifact_path` keep the repository-relative path (draft:122, `lineage.json:594`).
- `request` is the key's `task_prompt` verbatim (the draft's block quote is the same text wrapped over lines).
- `oracle.native_recipe` replaces "project/property views" by "library/property views"; everything else in `oracle`, `native_outcome`, `planned_results`, `trial_artifacts`, `result_rule`, `reading_fidelity`, `lineage`, `comparison` and `output_manifest_rule` is copied from WP1; `requirements_mapping` differs only in W1 ("library output").
- Preservation field `library_rule` replaces `project_rule` (draft:118); `preservation.details` names the Bin icon entities, both Item URLs and `NI.Lib.Icon` instead of `Bld_autoIncrement`.

## Gaps

- **Nothing was run.** `verify_method.py` and `build_addendum.py` were read, not executed; a failure that only execution shows is possible. The first step of the later session is the dry run on a scratch copy.
- **Edit 2b is new** (not in the plan or draft) and `lineage_map_entry` (edit 1b) is new; the plan's item 1 list is incomplete without them. Other places that may count tasks were not searched outside `benchmark/writing/` (for example `docs/product/cli.md`, `docs/research/0233-writing-product-spec.md` and `0133-writing-estimate-handoff.md` mention `WP1-project-build-text`); `protocol.md` was not read.
- **Lineage pin drift.** `development_case_map_entry.sha256` `36cb28e9...` is the value in `lineage.json`; plan item 2 says the live `library-specialty.json` differs (`82e0f1e6...`, not re-checked here). If `lineage.json` is regenerated in the same owner change, `lineage_map.source_sha256` and this entry's case hash must follow it.
- **No repository snapshot of the original.** WP1 has `benchmark/real-project-0107/original.lvproj`, WP2 has none, so the addendum's original hash for WP2 is rechecked only when `LABVIEW_ENVIRONMENT` is set; `verify_method.py:check_addendum` runs without it, so the verifier does not recheck it. Adding a 1401-byte snapshot would add a `snapshot` field and a repository hash check; that is a decision for the later task.
- **No WP2 controls or checker.** `controls` is null; no repository script reproduces the key (`derive_wp2_key_0238.py`, `wp2-derivation-0238.json` and `wp2-output-0238.lvlib` are release assets named by the key, not hashed here); WP1 has `check_wp1_key_*.py` and WP2 has no equivalent.
- **#1039 F3** stays open (above). **Family-04** stays a gap: direct creation, item add or remove, cross-file membership, other property types and other versions are uncovered.
- **Unverified native behaviour** (no LabVIEW was run): whether LabVIEW loads the edited library without conversion, whether `NI.Lib.Version` 1.1.0.0 is what LabVIEW reports, consistency with `NI.Lib.SourceVersion`, the icon or member classes, dependency resolution, build effect, and the authority of `LVVersion` 20008000 and `SourceVersion` 536903680 as save versions. All are `unexecuted` or `unverified` in the entry.
- **Not accepted.** The key's status stays `proposed-awaiting-separate-check`; `text_key_status` in the entry is the same. Complete trial key approval, an independent review of the method.json change and owner acceptance remain.
