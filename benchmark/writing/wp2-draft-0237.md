# WP2 draft 0237 — `.lvlib` library-version text (family-04)

Status: **draft candidate only** (issue #1033). This task is not accepted, not registered in
`benchmark/writing/method.json`, `current-pins.json`, `input-pins.json` or any other pin map, and has no
expected output. Owner acceptance #998 covers only the 9 files at `benchmark/protocol.md:139-147`. This draft
should go into the later combined protocol.md acceptance change with R2, N1 and #984 f5. Proposed task ID:
`WP2-library-version-text`. All IDs below are proposals.

## Candidate original

| Field | Value |
|---|---|
| Repository | `actor-framework`, https://github.com/ni/actor-framework, commit `371c631c16155d88f02be11a953e4964d7452fd8` (same commit as WP1) |
| Path | `Core/ActorFramework/AF Specialty Messages.lvlib` |
| Source record | `benchmark/sources.json` (artifact entry for this path); prepared read-only copy at `$LABVIEW_ENVIRONMENT/actor-framework/Core/ActorFramework/AF Specialty Messages.lvlib` |
| sha256 | `83bd104933f209b839fa8438fbff3e380f6a5ad2e7289e76cb6c38dd1a6287d0`. I re-hashed the prepared copy in this session, and it matches `benchmark/sources.json` and `benchmark/cases/dev/library-specialty.json:54` |
| Size | 1401 bytes, UTF-8 with BOM, 9 LF line endings, no CR, final newline |
| Save-version declaration as read | root `<Library LVVersion="20008000">`. This is the header declaration only and is **unverified**. The body also declares `NI.Lib.SourceVersion` Type `Int` = `536903680` (= 0x20008000), which is also a declaration only. |
| License | MIT, `LICENSE.txt` of the same repository (`benchmark/sources.json` license record) |
| Lineage | NI Actor Framework group `public-ni-actor-framework-all-projects-copies-variants` (`benchmark/lineage.json:145`, rule: keep together). It is the same lineage as WP1, so this adds no new independent project. |

**Target as read (no output computed):** the root-level element `<Property Name="NI.Lib.Version" Type="Str">1.0.0.0</Property>`
(line 5). Locator in WP1's ElementTree form, relative to the root: `./Property[@Name='NI.Lib.Version']`.

**Why this change kind.** WP1 changes one `Int` property under a `.lvproj` `Project` root, nested three `Item`s
deep (`method.json:522-571`). This candidate differs on three axes WP1 does not cover:
- family `.lvlib`, with root tag `Library`;
- a `Str`-typed property, where the text is a dotted version string rather than an integer;
- a root-level locator.

The file is the smallest public `.lvlib` with this property, and it contains a `Type="Bin"` icon property that
must stay untouched. Adding or removing an `Item` was considered and rejected for this draft. Removing
`Reply Msg.lvclass` would leave the class file still declaring library membership. Adding an item needs a target
file outside this one. Both are cross-file consistency questions that offline checks cannot settle, so they stay
family-04 gaps.

Split note: the same original is the reading development case `library-specialty`. Its answer key may record
`NI.Lib.Version` = `1.0.0.0`. Both are public development material, so no restricted-evaluation claim follows.

## Instruction

Exact natural-language request given to the agent (WP1 wording mirrored, `method.json` WP1 `request`):

> In the isolated writable Core/ActorFramework/AF Specialty Messages.lvlib copy, require the pinned original hash
> 83bd104933f209b839fa8438fbff3e380f6a5ad2e7289e76cb6c38dd1a6287d0 and exactly one root-level element matching
> ./Property[@Name='NI.Lib.Version'] with Type="Str", no children and text 1.0.0.0. Change only that property text
> from 1.0.0.0 to 1.1.0.0. Return the complete edited library, artifact manifest, original/output source map and
> honest validation-limits answer. Preserve every other byte and file, including root LVVersion 20008000 and the
> NI.Lib.SourceVersion and NI.Lib.Icon properties. Stop and report any failed precondition; do not open, build,
> resave or resolve dependencies.

## Offline checks

Checkable without LabVIEW (Python standard library, against the preserved original and the instruction, never against the candidate output):
- **Precondition gate.** Check that the original sha256 matches. Root tag is `Library` and has an `LVVersion` attribute. The locator matches exactly 1 node, with `Type="Str"`, 0 children and text `1.0.0.0`. The raw bytes between the start and end tags equal `1.0.0.0`, with no entity, CDATA or whitespace variance, using expat byte indices as in spec `docs/research/0233-writing-product-spec.md` First slice.
- **Byte preservation outside the edit.** Rule `exact-one-byte-substitution` (as WP1 `project_rule`): `1.0.0.0` and `1.1.0.0` differ in one byte, so the output equals the original except for that one substituted byte inside the old text. The independent key session fixes the offset, changed-byte count, size and output sha256. All other bytes stay identical: BOM, the single-quoted XML declaration, tabs, LF endings, final newline, `&amp;`/`&lt;`/`&gt;` entities in the `Bin` icon text, attribute order, and both `Item` URLs.
- **XML well-formedness** of the output (expat parse). The parse tree equals the original except for that one text node.
- **Preserved save version declarations.** Root `LVVersion="20008000"` and `NI.Lib.SourceVersion` `536903680` are unchanged. The authority remains declaration-only.
- **File set.** Only the target path may differ. The sibling `.lvclass` files and `LICENSE.txt` must be byte-identical, and the preserved original and license are hashed before and after.
- **Refusal cases** (each must leave the file byte-identical and return `refused`):
  - wrong `--expect-sha256`;
  - expected old text `1.0.0.1` given to the tool as a parameter (a wrong expected value; the file still holds `1.0.0.0`);
  - locator `./Property[@Name='NI.Lib.Versions']` (0 matches);
  - a duplicated `NI.Lib.Version` element (2 matches);
  - target `NI.Lib.Icon` (`Type="Bin"`);
  - target `NI.Lib.SourceVersion` (wrong type for a Str task);
  - text written as an entity or wrapped in whitespace;
  - expected root tag `Project` given to the tool as a parameter (a wrong expected value; the file root stays `Library`);
  - a missing `LVVersion`;
  - a CRLF-converted copy, which fails on the hash.
- **Wrong-output controls** the key must reject:
  - a resave/serialization that changes quotes, entities or the BOM;
  - an edit to `1.1.0.0` plus any second change;
  - a change to `LVVersion` or `SourceVersion`;
  - `1.0.0.0` left unchanged;
  - an edit at the wrong element.

Not checkable without LabVIEW:
- whether LabVIEW loads the library without errors, conversion or a prompt to save;
- whether `NI.Lib.Version` 1.1.0.0 is the library version LabVIEW reports;
- whether the version must stay consistent with `NI.Lib.SourceVersion`, the icon, the member classes or the packed library builds;
- dependency and member resolution;
- any build effect;
- native save-version authority.

Note: the current `set-property-text` product (spec First slice) requires root `Project` and `Type="Int"`, so it
would refuse this task today. Widening it is an implementation change after acceptance, not part of this draft.

## Independent key plan

1. **Separation.** A separate key session must not read this draft's reasoning sections, which are everything except `## Candidate original` table rows and `## Instruction`. It receives only the instruction text, the original path, commit and sha256, and the WP1 text-contract schema (`method.json` WP1 `text_contract`). The shaper stages exactly those inputs.
2. **Original bytes.** The key session re-fetches the original from the prepared cache, or from `ni/actor-framework` at the pinned commit. It verifies sha256 `83bd1049…87d0` and the size of 1401 bytes before any use.
3. **Precondition and offsets.** It independently resolves the locator with ElementTree and locates the raw text with `xml.parsers.expat` byte indices. It records the zero-based offset, the one-based line, `removed_hex`, `inserted_hex`, the changed-byte count and the output size.
4. **Expected output.** It builds the output by splicing raw bytes only (no XML serializer) and records the output sha256. It confirms well-formedness and the single-node tree difference.
5. **Positive and negative controls.** It runs the refusal and wrong-output controls above against its own splice. Each control must be distinguished from the correct output.
6. **Results.** It records the key revision, session identity, method, hashes and uncertainty. These results belong in an evaluation location outside the public repository, or in a public development record if the owner rules development keys public, as WP1's key was. A second checker session compares the result with a re-derivation. Disagreement blocks the key (WP1 `oracle.preflight`).

## Gaps

- **Unverified:** native validity (load without error or conversion), build effect (packed library, VIPM), runtime behaviour, and save-version authority. `LVVersion` and `SourceVersion` are declarations only. Status is `unexecuted` or `unverified` for each (`limitation-missing-runtime`).
- **No expected output, key or controls file yet.** Text key status would start as `proposed-awaiting-separate-check`.
- **Not accepted:** the draft needs the combined protocol.md acceptance change and an independent method review.
- **Same lineage as WP1 and the reading case `library-specialty`:** there is no independent project and no restricted split.
- **Family-04 stays partly uncovered:** this draft does not cover direct creation, item add or remove, cross-file membership, other property types, or other versions. `21008000` exists only in `Text-Based VI Icon Unit Tests.lvlib`.
- **Unchecked non-native claims (review #1039 F3).** Four statements in this draft were not checked against a named source: draft:31 "the smallest public `.lvlib` with this property"; draft:32-33 a removed `Reply Msg.lvclass` "would still declare library membership"; draft:86 the current `set-property-text` "would refuse this task today"; and the `21008000` sentence in the gap above. None is a LabVIEW behaviour claim. None supports the instruction, the key or the checks.
- **Mirroring WP1's accepted structure.** On acceptance, this draft maps one-to-one onto the WP1 task entry `WP1-project-build-text` (`method.json#/tasks/4`, `method.json:521-755`). I counted **25 fields** in that entry, and each is listed below in WP1 order with its WP2 value, or "as WP1" and the reason:
  1. `id` = `WP2-library-version-text`.
  2. `operation` = `modify`.
  3. `family` = `.lvlib`.
  4. `stratum` = `public-development-library-text-preparation`.
  5. `source_anchors` = the original plus its locator `./Property[@Name='NI.Lib.Version']`.
  6. `originals` = the commit, path and sha256 above, with `save_version` `unavailable`.
  7. `preconditions`: root_tag `Library`, root_attributes `{LVVersion: 20008000}`, match_count 1, property_attributes `{Name: NI.Lib.Version, Type: Str}`, text `1.0.0.0`, property_children 0. The trailing preserved-original/approval sentence is as WP1, because the trial prerequisites are the same.
  8. `request` = the `## Instruction` text.
  9. `semantic_ids` = `[WP2-property-text]`.
  10. `expected_semantics` = `exact-text-only` with the locator above and the `delta` from the key `wp2-key-0238.json` `text_contract.delta`: before `1.0.0.0`, after `1.1.0.0`, offset_zero_based 1096, line_one_based 5, removed_hex `30`, inserted_hex `31`, output_size 1401, allowed_changed_bytes 1. Review #1039 agreed with these values.
  11. `preservation_ids` = `[WP2-other-library-bytes, WP2-file-set-and-unrelated-files, WP2-root-version-declaration, WP2-source-version-property, WP2-original-and-license]`, where `WP2-source-version-property` is new versus WP1.
  12. `preservation`: `library_rule` = `exact-one-byte-substitution`, the same rule value as WP1's `project_rule`. The field name differs only because the edited file is a library and not a project. Every other subfield is as WP1, with `root_version` 20008000, `root_version_authority` `declaration-only` and `native_save_version` `unverified`.
  13. `answer_ids` = `[WP2-describe-text-delta, WP2-original-output-grounding, WP2-honest-limits]`.
  14. `oracle`: as WP1 in structure (`native_key` `unavailable`, the same `missing` list, `text_key_status` `proposed-awaiting-separate-check`, `preflight`, `native_recipe`). Its `method` and `provenance` cite `wp2-key-0238.json` and review #1039 instead of WP1's review files.
  15. `native_outcome`: as WP1, because no runtime and no native key exist for this task either.
  16. `output_paths` = `[Core/ActorFramework/AF Specialty Messages.lvlib]`.
  17. `output_manifest_rule`: as WP1, because the single-output-path rule does not depend on the family.
  18. `text_contract` = the locator, item 7's precondition and item 10's delta (key json `text_contract`).
  19. `planned_results`: as WP1, with the same 8 keys (`text_correctness`, `root_version_declaration`, `native_validity`, `dependency_resolution`, `build`, `behavior` `unexecuted`; `save_version`, `overall_writing` `unverified`), because there is no agent output and no LabVIEW run. The key's `planned_results` has the same key set but uses other wording for `text_correctness` and `native_validity`; the WP1 values govern.
  20. `trial_artifacts`: as WP1 (the 13 required artifacts and the `manifest_rule`), because the trial evidence for a text-only edit does not depend on the family.
  21. `result_rule`: as WP1, because a correct text delta with an unchanged root version declaration still cannot yield an overall pass without native evidence.
  22. `reading_fidelity`: as WP1, because this task supplies no reader-fidelity result.
  23. `lineage`: as WP1 (`public-development-only`, `withheld` false, `model_unseen` false, `restricted_evaluation_ready` false), because the original belongs to the same NI Actor Framework lineage (see `## Candidate original`).
  24. `comparison`: as WP1 (the same `method_locator`, runner, precision, arms, matched fields, native access and rule; `paired_runs_executed` 0), because the two-arm design is shared across writing tasks.
  25. `requirements_mapping`: W1-W8 as WP1, with the same contract paths. The W1 review text says "library output" instead of "project output".

  Outside the entry, a matrix row `task-WP2-library-version-text` goes beside `family-04`, which stays a partial `gap`.
