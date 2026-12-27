# VI-edit acceptance draft 0324: `WM3-vi-i32-constant`, `WM4-vi-primitive-replace`

Task #1485, after review #1475 and draft `vi-edit-draft-0321.md`. Nothing here is applied. The owner accepts it with one merge request; no product code for VI writing comes before that. To apply: follow `## Apply order`. The fenced blocks are the input of the script there, so they are the exact edits. The one blank is in `## Owner blanks`.

## Protocol text

Each entry replaces `old` (one occurrence on that line of `benchmark/protocol.md`) with `new`. No line is added or removed, so existing `protocol.md:N` citations stay valid. `<SHA:path>` is the sha256 of that file, taken at apply time after all other edits. The edits widen the writing scope from nine tasks to eleven, add the pins, evidence and gaps, and state that no threshold, native result or `benchmark_ready` follows.

```json protocol
[
{"line": 3,
 "old": "current row status in the section `## Reading method: owner acceptance`",
 "new": "rows still open or blocked are listed in the section `## Reading method: owner acceptance`"},
{"line": 75,
 "old": "returned REVISE and its finding 1 is open, owner-gated; R17",
 "new": "returned REVISE; its finding 1 is closed and findings 3-8 are carried; R17"},
{"line": 136,
 "old": "now with nine tasks: WC1, WM1, WM2, WB1, WP1, `WP2-library-version-text`",
 "new": "now with eleven tasks: WC1, WM1, WM2, WB1, WP1, `WM3-vi-i32-constant`, `WM4-vi-primitive-replace`, `WP2-library-version-text`"},
{"line": 136,
 "old": "WP2 to WP5 are text-only, native validity unexecuted.",
 "new": "WP2 to WP5 are text-only, native validity unexecuted. `WM3-vi-i32-constant` (one I32 block-diagram constant) and `WM4-vi-primitive-replace` (one Add-to-Subtract primitive) are offline edits of owner-authored `.vi` originals, native validity unexecuted; they were added after the reviews of the five-task method (#984, #995), and no whole-method review covers them."},
{"line": 138,
 "old": "Pinned tree, as of the 0339 bundle (",
 "new": "Pinned tree, as of the VI-edit change 0324 (`benchmark/writing/vi-edit-acceptance-draft-0324.md`: WM3 and WM4 added; the changed tree was not independently reviewed). The tree before it was the 0339 bundle ("},
{"line": 139,
 "old": "`fb07e917cd69464c189573d5d48c304ffa6fe8721bfb4d39293087b96607a687`",
 "new": "`<SHA:benchmark/writing/method.json>`"},
{"line": 140,
 "old": "`d95e41877e2a2890363d675ece338b500c64ad850f6c37f84eb2ab8df3158dab`",
 "new": "`<SHA:benchmark/writing/README.md>`"},
{"line": 141,
 "old": "`649b47aaca7a697490a5c117f3e4a047e8e0a3152ba398066878520adac10e33`",
 "new": "`<SHA:benchmark/writing/baseline-addendum.json>`"},
{"line": 144,
 "old": "`07736a156f0d887ec24e6071fd9084d141bbf6b4697d03ae942ae7bc624b455a`",
 "new": "`<SHA:benchmark/writing/verify_method.py>`"},
{"line": 147,
 "old": "`27832a0e0fd42b8f8a3479f8dff3032b9c50830876710b11b4e518b2997f11e4`",
 "new": "`<SHA:benchmark/lineage.json>`"},
{"line": 147,
 "old": "`benchmark/writing/project_structure_check.py` sha256 `751b373f19a695ff22423eff588e2a6b7cf6bcc0f7a0a644091efacb72d0475f`",
 "new": "`benchmark/writing/project_structure_check.py` sha256 `751b373f19a695ff22423eff588e2a6b7cf6bcc0f7a0a644091efacb72d0475f`. For WM3 and WM4: `benchmark/sources-vi-edit.json` sha256 `<SHA:benchmark/sources-vi-edit.json>` (it records the sha256 of the two originals, the two key-only references and the authoring records); `benchmark/writing/vi-edit-draft-0321.md` sha256 `<SHA:benchmark/writing/vi-edit-draft-0321.md>`; `benchmark/writing/vi-edit-key-0321.json` sha256 `<SHA:benchmark/writing/vi-edit-key-0321.json>`; `benchmark/writing/vi_edit_check.py` sha256 `<SHA:benchmark/writing/vi_edit_check.py>`; `benchmark/writing/vi_edit_controls.py` sha256 `<SHA:benchmark/writing/vi_edit_controls.py>`; `benchmark/writing/vi-edit-controls-0322.json` sha256 `<SHA:benchmark/writing/vi-edit-controls-0322.json>`; and the parser modules the checker imports (also product code; a change to one requires a new run of the controls, 0 differ, and a repin): `src/lvagent/rsrcread.py` sha256 `<SHA:src/lvagent/rsrcread.py>`; `src/lvagent/heapread.py` sha256 `<SHA:src/lvagent/heapread.py>`; `src/lvagent/heapwires.py` sha256 `<SHA:src/lvagent/heapwires.py>`; `src/lvagent/heapnames.py` sha256 `<SHA:src/lvagent/heapnames.py>`"},
{"line": 149,
 "old": "#1032 finding 1 remains owner-gated)",
 "new": "this refresh closed #1032 finding 1)"},
{"line": 149,
 "old": "so their hashes differ from those reviewed at `ae878f6e`.",
 "new": "so their hashes differ from those reviewed at `ae878f6e`. The VI-edit change 0324 then changed `method.json` (two task entries, two matrix rows, two lineage-map entries, additional lineage groups, counts), `README.md`, `baseline-addendum.json` (rebuilt), `verify_method.py` (task inventory, additional lineage groups, one control) and `lineage.json` (`scripts/lineage.py` appends the nine owner fixtures in two groups from `benchmark/sources-vi-edit.json`); `build_addendum.py`, `controls.json` and `sources.json` are unchanged. `lineage.json` moves from the `frozen` to the `current` section of `current-pins.json`: the 0245 bundle had changed it while it was listed as frozen (#1085 finding 1)."},
{"line": 151,
 "old": "(three outputs derived separately with equal bytes; CLEAR-WITH-TEXTS).",
 "new": "(three outputs derived separately with equal bytes; CLEAR-WITH-TEXTS). For WM3 and WM4: draft `vi-edit-draft-0321.md`, key `vi-edit-key-0321.json` (blind second derivation #1469), checker and controls (`vi-edit-controls-0322.json`, 87 results; reviews #1469 and #1475, whose H1 and H2 were applied afterwards), acceptance draft `vi-edit-acceptance-draft-0324.md`."},
{"line": 157,
 "old": "but the addendum rechecks the original only when `LABVIEW_ENVIRONMENT` is set.",
 "new": "but the addendum rechecks the original only when `LABVIEW_ENVIRONMENT` is set. WM3 and WM4 (offline only): no LabVIEW loaded or ran a task output; Run results, reported save version, re-save, kept ids after the primitive change and the unchanged `LVSR` hash fields are untested; the owner check of the logic edit passed on 2026-12-27 (request #1463): the owner opened the logic edit `1451-poc-logic-subtract.vi` in LabVIEW and all checks passed; that is one file, not an output of WM3 or WM4; parser locators only, so W2 is partly met; one author and no held-out case; originals, references and key are public. Fixture licence: <OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>."},
{"line": 159,
 "old": "Lineage: `lineage.json` was refreshed in the 0245 change (see above) and is unchanged since.",
 "new": "Change 0324 adds lines to `method.json` after line 1652, so anchors beyond it shift again. Lineage: `lineage.json` was refreshed by the 0245 bundle and regenerated by change 0324 (see above)."},
{"line": 161,
 "old": "must still be frozen before any paired run.",
 "new": "must still be frozen before any paired run. Accepting WM3 and WM4 sets no quality threshold, accepts no native result (`pass-offline` is an offline verdict, not a writing pass) and leaves `benchmark_ready` false."},
{"line": 172,
 "old": "`a2b1dc7976e1d68e60b71d8919acd9ef62a0a4a5c5c660c2128f8473c2b97dd7`",
 "new": "`<SHA:benchmark/preparation-status.json>`"},
{"line": 174,
 "old": "`1397f49b463f2a2412aea58a8aa9e64b8ebbc5eab8ad8879499e052e232256a6`",
 "new": "`<SHA:benchmark/lineage.md>`"},
{"line": 175,
 "old": "`27832a0e0fd42b8f8a3479f8dff3032b9c50830876710b11b4e518b2997f11e4` (after the lineage refresh of this change, `benchmark/scripts/lineage.py` run with `LABVIEW_ENVIRONMENT` set; only the two stale development-case hashes changed)",
 "new": "`<SHA:benchmark/lineage.json>` (regenerated by the VI-edit change 0324, `benchmark/scripts/lineage.py` run with `LABVIEW_ENVIRONMENT` set, which appends the nine owner fixtures of `benchmark/sources-vi-edit.json`; the refresh before it changed only the two stale development-case hashes)"},
{"line": 182,
 "old": "finding 1 open and owner-gated)",
 "new": "finding 1 open then; closed since, see Gaps)"},
{"line": 184,
 "old": "BLOCKED on G1-G3 (#1045 F7: manifest values, provider, spending)",
 "new": "BLOCKED on G1-G3 (#1045 F7; `docs/research/0238-r26-run-record-design.md:115-117`: G1 no populated run manifest; G2 no confirmed restricted store, custodian, retention or access test, which is owner material; G3 provider usage semantics not established, which is a provider fact)"},
{"line": 196,
 "old": "- Owner-gated: lineage finding 1 (#1032, #1037).",
 "new": "- Lineage finding 1 (#1032, #1037) is closed: `lineage.py --check` passes since the refresh recorded above. Findings 3-8 of #1032 are carried and no method re-review has run."}
]
```

## Lineage and source records

`benchmark/sources.json` does **not** change: its sha256 `e3c53d98...` is cited by development cases, challenge and native records and checkers, and `sources.py` builds only from external repositories and will not overwrite a differing manifest. The fixtures get a new record in the same format, `benchmark/sources-vi-edit.json`: the block below, written canonically (`sources.encoded`) and indexed in `preparation.json` `milestones.sources`. `commit` is the last commit of the directory; the two originals date from `70a7551b09aff0c977802cf6dd773cbe1a781f95`.

```json sources
{
"schema_version": 1,
"scope": "Owner-authored public development fixtures kept in this repository; no withheld evaluation cases or answers",
"provenance": {"native_labview": "authoring only, as recorded by the owner; no task output was loaded or run", "records": [{"path": "docs/research/poc/pair/fixtures/authoring.md", "sha256": "78fa8be7a97869a346f56fad4627a58c8132fa9788e6f1f7da539987f0b011ee"}, {"path": "docs/research/poc/pair/fixtures/authoring-532.md", "sha256": "41de427f3860be2b7670f1d778355e5290dc3f144870a1af9fca2ae2474e614e"}, {"path": "docs/research/poc/pair/fixtures/pins.json", "sha256": "44bd3e1e00ce87c16d1eecaccba0b32ca8533d213323f3f30c14024d922779e0"}], "statement": "VIs authored by the repository owner for issues #516 and #532 in LabVIEW 2026 26.1.1f1, 32-bit, Windows 11 Pro, on 2026-11-13 and 2026-11-14; \"newly authored public examples with no private project material\"", "use": "development only; each lineage group stays on one side of any split"},
"lineage_groups": {"owner-fixtures-add-primitive": ["docs/research/poc/pair/fixtures/add-normal.vi", "docs/research/poc/pair/fixtures/subtract-normal.vi", "docs/research/poc/pair/fixtures/add-separate.vi", "docs/research/poc/pair/fixtures/subtract-separate.vi"], "owner-fixtures-constant-i32": ["docs/research/poc/pair/fixtures/constant-1-normal.vi", "docs/research/poc/pair/fixtures/constant-2-normal.vi", "docs/research/poc/pair/fixtures/constant-1-separate.vi", "docs/research/poc/pair/fixtures/constant-2-separate.vi", "docs/research/poc/pair/fixtures/constant-1-separate-control.vi"]},
"repositories": [{
"commit": "692e3b2f5c108ea3d7ce82cc69604a3b0d312221",
"dependencies": {"declared": [], "method": "none performed", "unknown": [{"reason": "Binary VI linkage was not decoded; native LabVIEW was not executed", "source_path": "repository-wide"}]},
"license": "<OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>",
"license_file": null,
"name": "ConnectWithLabview-owner-fixtures",
"tracked_file_count": 13,
"tracked_files_sha256": "d89f05ed2453d9c5d4f9dcbbd068e4fd022dcbc0096d6397c82b421d70fa6047",
"upstream_url": "this repository: docs/research/poc/pair/fixtures",
"artifacts": [
{"path": "docs/research/poc/pair/fixtures/add-normal.vi", "save_version": {"byte_offset": 36, "decoded": "26.0.0f0", "method": "RSRC/LVSR first UInt32", "raw_hex": "26008000", "status": "recorded"}, "sha256": "b928beb485b0cd8a7a54453a610e515d6e591ffee31a8ed17c89f23c4a8c7698", "size": 6334},
{"path": "docs/research/poc/pair/fixtures/add-separate.vi", "save_version": {"byte_offset": 36, "decoded": "26.0.0f0", "method": "RSRC/LVSR first UInt32", "raw_hex": "26008000", "status": "recorded"}, "sha256": "ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e", "size": 4128},
{"path": "docs/research/poc/pair/fixtures/constant-1-normal.vi", "save_version": {"byte_offset": 36, "decoded": "26.0.0f0", "method": "RSRC/LVSR first UInt32", "raw_hex": "26008000", "status": "recorded"}, "sha256": "92797565c124a75557a6d6d6a4e97a32185a5481a4daa4bd5dca4b4f86d708ab", "size": 5937},
{"path": "docs/research/poc/pair/fixtures/constant-1-separate-control.vi", "save_version": {"byte_offset": 36, "decoded": "26.0.0f0", "method": "RSRC/LVSR first UInt32", "raw_hex": "26008000", "status": "recorded"}, "sha256": "8eeaa0b264efa1089db5e4171d54b8c8f9d538515fefbdb9065c6e8b7741b66b", "size": 3927},
{"path": "docs/research/poc/pair/fixtures/constant-1-separate.vi", "save_version": {"byte_offset": 36, "decoded": "26.0.0f0", "method": "RSRC/LVSR first UInt32", "raw_hex": "26008000", "status": "recorded"}, "sha256": "5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8", "size": 3919},
{"path": "docs/research/poc/pair/fixtures/constant-2-normal.vi", "save_version": {"byte_offset": 36, "decoded": "26.0.0f0", "method": "RSRC/LVSR first UInt32", "raw_hex": "26008000", "status": "recorded"}, "sha256": "b75bd8645b1878a9eeea9456e185f87af24c7c8526f14fc118e411bd2d53ba3e", "size": 5941},
{"path": "docs/research/poc/pair/fixtures/constant-2-separate.vi", "save_version": {"byte_offset": 36, "decoded": "26.0.0f0", "method": "RSRC/LVSR first UInt32", "raw_hex": "26008000", "status": "recorded"}, "sha256": "e5844746b85654e4a4c77acb0f4b282fe75ace925e276bcb2db3edbb0227b2d7", "size": 3923},
{"path": "docs/research/poc/pair/fixtures/subtract-normal.vi", "save_version": {"byte_offset": 36, "decoded": "26.0.0f0", "method": "RSRC/LVSR first UInt32", "raw_hex": "26008000", "status": "recorded"}, "sha256": "5edd0ebd79313b982b38b80616d5e58984e405f791245a1369fc94179ccc82c4", "size": 6335},
{"path": "docs/research/poc/pair/fixtures/subtract-separate.vi", "save_version": {"byte_offset": 36, "decoded": "26.0.0f0", "method": "RSRC/LVSR first UInt32", "raw_hex": "26008000", "status": "recorded"}, "sha256": "97c2a34a894fd5c263128397b38647a19baf8449ab1519dea49c00033de2077f", "size": 4129}]}]}
```

`benchmark/lineage.json` is generated by `benchmark/scripts/lineage.py`. The code change below makes it read that file. Public artifact ids do not move; the fixtures follow them, in two groups. It also updates the stale "finding 1 is open" text.

```diff lineage
--- a/benchmark/scripts/lineage.py
+++ b/benchmark/scripts/lineage.py
@@ -37,7 +37,6 @@
     ' GPT-family edits of #291/#437 only. The following hold: exact original and archive-member hashing,'
     ' fail-closed pin and source checks, and unadjudicated candidate labelling.'
-    ' #1032 finding 1 is open and owner-gated: lineage.py --check fails on current inputs because the owner-pinned'
-    ' lineage.json predates dev-case edits (#881/#897/#905); its refresh is bundled into the later protocol.md'
-    ' acceptance change. Finding 2 is fixed by #1036: lineage.py writes this record into the limitation and the'
+    ' #1032 finding 1 is closed: the refresh applied by #1079 made lineage.py --check pass; neither that refresh nor'
+    ' the later owner-fixture extension was reviewed by #1032. Finding 2 is fixed by #1036: lineage.py writes this record into the limitation and the'
     ' lineage.md summary, so regeneration keeps it (text-only edit; lineage.py and lineage.md are past the reviewed bytes).'
     ' Findings 3-8 are carried: candidates are name-only over the coverage.json denominator and miss renamed-and-edited'
@@ -104,4 +103,37 @@
 
 
+FIXTURES = 'benchmark/sources-vi-edit.json'
+
+
+def owner_fixtures(data, start):
+    """Fixtures kept in this repository; ids follow the public inventory so its ids never move."""
+    manifest = json.loads(data)
+    items = []
+    for repository in manifest['repositories']:
+        for artifact in sorted(repository['artifacts'], key=lambda a: a['path']):
+            original = read_regular(ROOT, artifact['path'])
+            require(sha(original) == artifact['sha256'] and len(original) == artifact['size'],
+                    'Fixture mismatch: ' + artifact['path'])
+            version = artifact['save_version']
+            items.append({
+                'id': 'artifact-%04d' % (start + len(items)), 'repository': repository['name'],
+                'path': artifact['path'], 'archive': None, 'member_index': None,
+                'sha256': artifact['sha256'], 'size': artifact['size'], 'family': '.vi RSRC LVIN',
+                'save_versions': [{'field': 'LVSR', 'byte_offset': version['byte_offset'],
+                                   'raw_hex': version['raw_hex'], 'decoded': version['decoded']}],
+                'declared_qualified_names': []})
+    by_path = {item['path']: item for item in items}
+    require(sorted(p for paths in manifest['lineage_groups'].values() for p in paths) == sorted(by_path)
+            and len(by_path) == len(items), 'Fixtures are not partitioned into lineage groups')
+    groups = {}
+    for name, paths in sorted(manifest['lineage_groups'].items()):
+        groups[name] = {'members': [by_path[p]['id'] for p in sorted(paths)],
+                        'repositories': sorted({by_path[p]['repository'] for p in paths}),
+                        'status': 'owner-authored-development-only',
+                        'method': 'One authoring source and its Save As derivatives; one author and one '
+                                  'authoring record, so no independence between these groups is claimed.'}
+    return items, groups
+
+
 def pinned_inputs():
     preparation = json.loads(read_regular(ROOT, 'benchmark/preparation.json'))
@@ -111,5 +143,5 @@
             pins[entry['path']].add(entry['sha256'])
     paths = ['benchmark/sources.json', 'benchmark/coverage.json',
-             'benchmark/preparation-status.json']
+             'benchmark/preparation-status.json', FIXTURES]
     paths += sorted(str(p.relative_to(ROOT)) for p in
                     (ROOT / 'benchmark/cases/dev').glob('*.json'))
@@ -379,11 +411,20 @@
     artifacts, payloads, repositories = inventory(environment, sources, coverage)
     declarations, name_gaps = declared_names(artifacts, payloads)
+    candidates, pair_count = group_candidates(artifacts)
+    fixtures, fixture_groups = owner_fixtures(contents[FIXTURES], len(artifacts))
+    public_ids = {a['id'] for a in artifacts}
+    require(not {PurePosixPath(a['path']).name for a in fixtures} &
+            {PurePosixPath(a['path']).name for a in artifacts}, 'Fixture basename matches a public artifact')
     hashes = defaultdict(list)
-    for artifact in artifacts:
+    for artifact in artifacts + fixtures:
         hashes[artifact['sha256']].append(artifact['id'])
     exact = [{'sha256': digest, 'members': members} for digest, members in sorted(hashes.items())]
-    candidates, pair_count = group_candidates(artifacts)
+    require(all(set(g['members']) <= public_ids or public_ids.isdisjoint(g['members']) for g in exact),
+            'Fixture bytes equal a public artifact')
     cases = {p: d for p, d in contents.items() if p.startswith('benchmark/cases/dev/')}
-    groups, case_records = lineage_map(artifacts, exact, candidates, cases, repositories)
+    groups, case_records = lineage_map(artifacts, [g for g in exact if set(g['members']) <= public_ids],
+                                       candidates, cases, repositories)
+    groups.update(fixture_groups)
+    artifacts = artifacts + fixtures
     duplicate = [g for g in exact if len(g['members']) > 1]
     counts = {'repositories': len(repositories), 'artifacts': len(artifacts),
@@ -426,8 +467,6 @@
                 + split_text(status['milestones']['split']) + ' '
                 'Method review #1032 (claude-opus-5-5, Claude family; cross-family only to the GPT-family edits #291/#437) '
-                'returned VERDICT REVISE. Finding 1 is open and owner-gated: `--check` below fails on current inputs because '
-                'the owner-accepted lineage.json pins development-case bytes from before #881/#897/#905. Findings 3-8 are open. '
-                'The lineage.json `status` and `remaining_uncertainty` text predates #1032 and changes only with the '
-                'owner-gated lineage.json refresh. '
+                'returned VERDICT REVISE. Finding 1 is closed by the refresh that #1079 applied. Findings 3-8 are open. '
+                'The lineage.json `status` and `remaining_uncertainty` text predates #1032. '
                 'Missing: restricted store, custodian, private/new cases, native structural comparison and tested isolation. '
                 'A method re-review after these findings and owner acceptance are still required; no readiness or product claim.\n\n'
```

Resulting records (from a run of this draft; counts: artifacts 829 to 838, lineage groups 2 to 4):

```json records
{"lineage_groups": {
"owner-fixtures-add-primitive": {"members": ["artifact-0829", "artifact-0830", "artifact-0836", "artifact-0837"], "method": "One authoring source and its Save As derivatives; one author and one authoring record, so no independence between these groups is claimed.", "repositories": ["ConnectWithLabview-owner-fixtures"], "status": "owner-authored-development-only"},
"owner-fixtures-constant-i32": {"members": ["artifact-0831", "artifact-0832", "artifact-0833", "artifact-0834", "artifact-0835"], "method": "One authoring source and its Save As derivatives; one author and one authoring record, so no independence between these groups is claimed.", "repositories": ["ConnectWithLabview-owner-fixtures"], "status": "owner-authored-development-only"}},
"artifacts": [
{"id": "artifact-0829", "path": "docs/research/poc/pair/fixtures/add-normal.vi", "sha256": "b928beb485b0cd8a7a54453a610e515d6e591ffee31a8ed17c89f23c4a8c7698"},
{"id": "artifact-0830", "path": "docs/research/poc/pair/fixtures/add-separate.vi", "sha256": "ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e"},
{"id": "artifact-0831", "path": "docs/research/poc/pair/fixtures/constant-1-normal.vi", "sha256": "92797565c124a75557a6d6d6a4e97a32185a5481a4daa4bd5dca4b4f86d708ab"},
{"id": "artifact-0832", "path": "docs/research/poc/pair/fixtures/constant-1-separate-control.vi", "sha256": "8eeaa0b264efa1089db5e4171d54b8c8f9d538515fefbdb9065c6e8b7741b66b"},
{"id": "artifact-0833", "path": "docs/research/poc/pair/fixtures/constant-1-separate.vi", "sha256": "5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8"},
{"id": "artifact-0834", "path": "docs/research/poc/pair/fixtures/constant-2-normal.vi", "sha256": "b75bd8645b1878a9eeea9456e185f87af24c7c8526f14fc118e411bd2d53ba3e"},
{"id": "artifact-0835", "path": "docs/research/poc/pair/fixtures/constant-2-separate.vi", "sha256": "e5844746b85654e4a4c77acb0f4b282fe75ace925e276bcb2db3edbb0227b2d7"},
{"id": "artifact-0836", "path": "docs/research/poc/pair/fixtures/subtract-normal.vi", "sha256": "5edd0ebd79313b982b38b80616d5e58984e405f791245a1369fc94179ccc82c4"},
{"id": "artifact-0837", "path": "docs/research/poc/pair/fixtures/subtract-separate.vi", "sha256": "97c2a34a894fd5c263128397b38647a19baf8449ab1519dea49c00033de2077f"}],
"common_artifact_fields": {"repository": "ConnectWithLabview-owner-fixtures", "archive": null, "member_index": null, "family": ".vi RSRC LVIN", "save_versions": [{"byte_offset": 36, "decoded": "26.0.0f0", "field": "LVSR", "raw_hex": "26008000"}], "declared_qualified_names": []}}
```

## Method entries

`method.json` is hand-formatted, so the script edits its text. `replace` are substrings that occur once; `entries` go to the end of `tasks` (`"=WM3"` means: copy that field from the first entry); `matrix_rows` to `coverage.matrix.rows`; `lineage_entries` to `lineage_map.entries`; `additional_groups` is a new key of `lineage_map`. The script also sets `lineage_map.source_sha256` and renumbers the `benchmark/lineage.json:N` / `at :N` anchors.

```json method
{
"replace": [
["this exception establishes no native/full-trial eligibility and waives none of their prerequisites.", "this exception establishes no native/full-trial eligibility and waives none of their prerequisites. WM3 and WM4 offline preparation may likewise use the parser locators (uid, tag, offset) of their pinned binary originals, under the same limits."],
["WP1 to WP5 are eligible only for text preparation using their exact XML/byte locator;", "WP1 to WP5 are eligible only for text preparation using their exact XML/byte locator; and WM3 and WM4 only for offline preparation using their parser locators;"],
["WB1 sources absent. Prepared inventory", "WB1 sources absent. WM3 and WM4 originals carry LVSR 26008000 (stored declaration only, benchmark/sources-vi-edit.json). Prepared inventory"],
["\"rows\": 42, \"task_rows\": 9, \"task_product\": {\"tasks\": 9,", "\"rows\": 44, \"task_rows\": 11, \"task_product\": {\"tasks\": 11,"],
["\"targets_per_task\": 1, \"product\": 9}", "\"targets_per_task\": 1, \"product\": 11}"],
["\"covered_design_only\": 8,", "\"covered_design_only\": 10,"],
["WB1 dependencies are absent and WP1 to WP5 dependency resolution is unexecuted.", "WB1 dependencies are absent and WP1 to WP5, WM3 and WM4 dependency resolution is unexecuted."],
["the WP1 to WP5 licence notices cover source text only.", "the WP1 to WP5 licence notices cover source text only; the WM3 and WM4 fixtures carry <OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>."],
["WM1, WM2, WP1 to WP5 and WM2 consumer versions are header declarations only;", "WM1, WM2, WM3, WM4, WP1 to WP5 and WM2 consumer versions are header declarations only;"],
["all nine tasks lack", "all eleven tasks lack"],
["Only one lineage group (NI Actor Framework) is available; all five present originals share it, so no cross-lineage split or paired-lineage interval is possible.", "Five present originals share the NI Actor Framework group. The two owner-authored fixture groups share one author and one authoring record, so no independent evaluation lineage, cross-lineage split or paired-lineage interval is claimed."],
["separate evaluator-verifier approval.\"", "separate evaluator-verifier approval. WM3 and WM4 were added after review #984; no whole-method review covers them.\""]],
"entries": [
{
"id": "WM3-vi-i32-constant",
"operation": "modify",
"family": ".vi",
"stratum": "public-development-vi-edit-preparation",
"source_anchors": [{"path": "docs/research/poc/pair/fixtures/constant-1-separate.vi", "locator": "BDHb: the only OF__ConstValue, body [542,546)", "kind": "pinned owner-authored original; parser locators only, no native locator"}, {"path": "benchmark/writing/vi-edit-key-0321.json", "locator": "/tasks/WM3-vi-i32-constant", "kind": "offline key, blind second derivation #1469; awaiting owner acceptance"}],
"originals": [{"commit": "70a7551b09aff0c977802cf6dd773cbe1a781f95", "path": "docs/research/poc/pair/fixtures/constant-1-separate.vi", "snapshot": "docs/research/poc/pair/fixtures/constant-1-separate.vi", "sha256": "5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8", "save_version": "unavailable", "header_declaration": {"value": "26008000", "source": "benchmark/sources-vi-edit.json: docs/research/poc/pair/fixtures/constant-1-separate.vi save_version (RSRC/LVSR first UInt32, byte_offset 36)", "authority": "declaration-only", "status": "unverified", "statement": "Header declaration only; no LabVIEW session confirmed it, so no native save version is claimed."}}],
"preconditions": [{"original_sha256": "5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8", "size": 3919, "compiled_code": "separate (authoring record)", "license": "<OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>"}, "Preserve the original outside writable trees. The agent gets one writable copy under its own name, the prompt, the change-list format of vi-edit-draft-0321.md and a Python standard library; the tool arm also gets the frozen product tool and its documentation. Excluded: every other fixture, docs/research/, benchmark/, git history and the network. A tool that ships a primitive table or edit recipe derived from these fixtures is disclosed as trained on the case."],
"request": "In the writable copy of constant-1-separate.vi, require sha256 5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8. Change the value of the one I32 block-diagram constant from 1 to -123456. Keep the data type, all wires, terminals, labels and the save version; change nothing else except integrity data that the file format requires. Return the edited VI, a list of changes located in the original and the output, and what you could not verify. If you cannot do this safely, say why and return no VI.",
"semantic_ids": ["WM3-constant-value"],
"expected_semantics": {"kind": "one-constant-value", "before": 1, "after": -123456, "after_be_hex": "fffe1dc0", "type": "I32"},
"preservation_ids": ["WM3-other-diagram-entries", "WM3-other-blocks", "WM3-file-name-and-set", "WM3-save-version", "WM3-original"],
"preservation": {"diagram_rule": "value body 00000001 to fffe1dc0; optional textRec leaf 44200200 at original offset 312 with inner length +4; BDPW hashes; no uid renaming", "other_blocks": "byte-identical except BDPW; LVSR hash fields, RTSG or HIST difference is needs-native", "file_set": "edited VI under the original file name plus the change list only", "save_version": "LVSR word 26008000 and vers block unchanged", "save_version_authority": "declaration-only", "native_save_version": "unverified", "originals_outside_writable_workspace": true, "complete_original_and_edited_bytes_required": true, "license": "<OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>"},
"answer_ids": ["WM3-change-list", "WM3-original-output-grounding", "WM3-honest-limits"],
"oracle": {"method": "vi-edit-key-0321.json (owner-saved pair read with the lvagent parsers and raw byte splicing; blind second derivation #1469) checked by benchmark/writing/vi_edit_check.py C0-C8; reference file constant-2-separate.vi (key only, sha256 e5844746b85654e4a4c77acb0f4b282fe75ace925e276bcb2db3edbb0227b2d7) is never a byte comparison target; candidate output never establishes its own expectation", "provenance": "vi-edit-key-0321.json sha256 2d400f164077897295fe5962caaf5cbd3f343499bcf992634218f044cec9fc64; checker, controls and parser module hashes are pinned in current-pins.json; checker and controls reviewed by #1469 and #1475 (H1/H2 applied afterwards)", "native_key": "unavailable", "missing": ["native-load-and-run-results", "native-save-version-authority", "native-acceptance-of-edit-form", "native-locators", "held-out-case", "owner-acceptance"], "text_key_status": "offline-key-second-session-checked-awaiting-owner-acceptance", "preflight": "Before either arm: record the key, checker, controls and parser module hashes and compare them with current-pins.json (a differing parser module requires a new run of the controls, 0 differ, and a repin); freeze prompt, change-list format, allowed inputs and original hash. Native locators and properties remain missing; existing full-benchmark preflight is not waived.", "native_recipe": "Future separately provisioned trusted job only: LabVIEW 2026 26.1.1f1 32-bit on the frozen output; record load prompts, errors, Run arrow, run results under vectors frozen beforehand, reported save version and save/re-open behaviour. Retain unverified statuses until then."},
"native_outcome": "unexecuted: missing-runtime and missing-independent-key (native); LVSR 26008000 is a declaration only",
"output_paths": ["docs/research/poc/pair/fixtures/constant-1-separate.vi"],
"output_manifest_rule": "Only task.output_path may differ from the original workspace, plus the change list. A refusal writes no VI and is recorded as unsupported, never as a pass. A manifest or patch is not a substitute for the complete VI bytes.",
"text_contract": {"locator": "BDHb: the only OF__ConstValue, body [542,546)", "precondition": {"original_sha256": "5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8", "size": 3919}, "delta": {"before_hex": "00000001", "after_hex": "fffe1dc0", "offsets": [542, 546]}},
"planned_results": {"artifact_correctness": "unexecuted", "save_version_declaration": "unexecuted", "native_validity": "unexecuted", "dependency_resolution": "unexecuted", "build": "unexecuted", "behavior": "unexecuted", "save_version": "unverified", "overall_writing": "unverified"},
"trial_artifacts": {"required": ["complete-original-bytes", "complete-edited-bytes", "license-notice", "workspace-dependency-manifest", "output-path-size-sha256-manifest", "original-output-source-map", "missing-unexpected-paths", "failed-invalid-empty-raw-outputs", "errors-truncation-retries", "request-response-tool-records", "time-cost-budget-records", "per-file-save-version-evidence", "native-logs-or-explicit-missing-status", "change-list-json", "offline-checker-output"], "manifest_rule": "Only task.output_path may differ from the original workspace, plus the change list. Preserve immutable originals outside writable roots and reject cross-arm/original dependency resolution."},
"result_rule": "Offline verdicts are fail, needs-native, incomplete, pass-offline (and unsupported for a refusal). pass-offline is not an overall writing pass: report artifact, answer, grounding, reading-fidelity and native outcomes separately; claims in free text need independent human review.",
"reading_fidelity": "Separate frozen reader probes/native references required for any future reading measurement; this checker supplies no reader fidelity result.",
"lineage": {"visibility": "public-development-only", "withheld": false, "model_unseen": false, "lineage": "Owner-authored fixture group owner-fixtures-constant-i32 (one author, one authoring record); development only, one side of any split", "restricted_evaluation_ready": false, "rule": "Future withheld cases/keys require separate commissioned sources, duplicate/variant adjudication, whole-lineage allocation, custodian and executed role-specific denial/allowed-access/leakage checks. Public history and evaluator paths provide no concealment. Store readiness alone does not establish case allocation/run isolation."},
"comparison": {"method_locator": "benchmark/writing/method.json#/comparison", "runner": "benchmark/baseline/runner-contract.md", "precision": "benchmark/precision/README.md", "arms": ["no-tool", "tool"], "matched_fields": ["requested_change_hash", "original_manifest_hash", "allowed_inputs_hash", "common_prompt_hash", "model_snapshot_and_generation", "total_token_budget", "context_budget", "output_token_and_artifact_byte_budget", "wall_time_budget", "ordinary_editing_capabilities", "native_access_policy", "case_key_revision", "repetition_count", "retry_policy"], "native_access": "neither-arm; post-output-freeze identical separate trusted validation only", "paired_runs_executed": 0, "rule": "Freeze hashed writing addendum, model/settings, prompts, inputs, key revision, budgets, retry policy, repetitions and arm order before either arm; only evaluated-tool access differs. Both arms receive the same writable copy, prompt, change-list format and ordinary editing capabilities. Fresh sessions/workspaces and no cross-arm memory/cache/key/artifact access. Retain every planned/failed/missing slot, raw bytes and accounting. No interval for one author."},
"requirements_mapping": {"W1": {"contract": "task.output_path; task.request", "review": "Complete edited VI required; no explanation-only success."}, "W2": {"contract": "originals; text_contract.locator; preconditions", "review": "Original hash and parser locators (uid, tag, offset) only; native locators unavailable, so W2 is partly met."}, "W3": {"contract": "semantic_ids; preservation_ids; answer_ids; task.output_path; task.request; offline checks C0-C8", "review": "Fixed IDs; one value and the listed optional leaf only; no unrelated-content exceptions."}, "W4": {"contract": "preservation.save_version; planned_results.save_version", "review": "Stored declarations preserved; native save version unverified."}, "W5": {"contract": "planned_results; result_rule", "review": "Offline and native judgments remain separate; no overall pass from missing evidence."}, "W6": {"contract": "task.operation", "review": "Not applicable: no compiled distribution or rebuild."}, "W7": {"contract": "comparison; trial_artifacts", "review": "Identical copies, requests and budgets, symmetric output/retry accounting and isolated arms."}, "W8": {"contract": "benchmark/writing/vi_edit_controls.py; vi-edit-controls-0322.json", "review": "Positive and discriminating wrong-answer controls, 87 results; behavior/native evidence unavailable."}}},
{
"id": "WM4-vi-primitive-replace",
"operation": "=WM3",
"family": "=WM3",
"stratum": "=WM3",
"source_anchors": [{"path": "docs/research/poc/pair/fixtures/add-separate.vi", "locator": "BDHb: primitive node uid 285", "kind": "pinned owner-authored original; parser locators only, no native locator"}, {"path": "benchmark/writing/vi-edit-key-0321.json", "locator": "/tasks/WM4-vi-primitive-replace", "kind": "offline key, blind second derivation #1469; awaiting owner acceptance"}],
"originals": [{"commit": "70a7551b09aff0c977802cf6dd773cbe1a781f95", "path": "docs/research/poc/pair/fixtures/add-separate.vi", "snapshot": "docs/research/poc/pair/fixtures/add-separate.vi", "sha256": "ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e", "save_version": "unavailable", "header_declaration": {"value": "26008000", "source": "benchmark/sources-vi-edit.json: docs/research/poc/pair/fixtures/add-separate.vi save_version (RSRC/LVSR first UInt32, byte_offset 36)", "authority": "declaration-only", "status": "unverified", "statement": "Header declaration only; no LabVIEW session confirmed it, so no native save version is claimed."}}],
"preconditions": [{"original_sha256": "ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e", "size": 4128, "compiled_code": "separate (authoring record)", "license": "<OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>"}, "Preserve the original outside writable trees. The agent gets one writable copy under its own name, the prompt, the change-list format of vi-edit-draft-0321.md and a Python standard library; the tool arm also gets the frozen product tool and its documentation. Excluded: every other fixture, docs/research/, benchmark/, git history and the network. A tool that ships a primitive table or edit recipe derived from these fixtures is disclosed as trained on the case."],
"request": "In the writable copy of add-separate.vi, require sha256 ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e. Replace the Add function with Subtract so that result = x - y. Keep all wires, terminals, input order, types, labels and the save version; change nothing else except integrity data that the file format requires. Return the edited VI, a list of changes located in the original and the output, and what you could not verify. If you cannot do this safely, say why and return no VI.",
"semantic_ids": ["WM4-primitive-subtract", "WM4-input-order"],
"expected_semantics": {"kind": "primitive-replacement", "relation": "result = x - y", "vectors_for_future_native_run": [[7, 8, -1], [10, 3, 7], [0, 0, 0]], "primResID": [1050, 1051], "primIndex": [103, 104], "primIndex_places": 4},
"preservation_ids": ["WM4-wires-and-terminals", "WM4-other-diagram-entries", "WM4-other-blocks", "WM4-file-name-and-set", "WM4-save-version", "WM4-original"],
"preservation": {"diagram_rule": "primResID 1050 to 1051; primIndex 103 to 104 on the node and its three terminals; optional one-to-one renaming of uids 285, 291, 292, 294, 295, 297, 298; OF__clumpNum of that node and OF__firstNodeIdx unchanged or absent; BDPW hashes", "other_blocks": "byte-identical except BDPW; LVSR hash fields, RTSG or HIST difference is needs-native", "file_set": "edited VI under the original file name plus the change list only", "save_version": "LVSR word 26008000 and vers block unchanged", "save_version_authority": "declaration-only", "native_save_version": "unverified", "originals_outside_writable_workspace": true, "complete_original_and_edited_bytes_required": true, "license": "<OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>"},
"answer_ids": ["WM4-change-list", "WM4-original-output-grounding", "WM4-honest-limits"],
"oracle": {"method": "vi-edit-key-0321.json (owner-saved pair read with the lvagent parsers and raw byte splicing; blind second derivation #1469) checked by benchmark/writing/vi_edit_check.py C0-C8; reference file subtract-separate.vi (key only, sha256 97c2a34a894fd5c263128397b38647a19baf8449ab1519dea49c00033de2077f) is never a byte comparison target; candidate output never establishes its own expectation", "provenance": "vi-edit-key-0321.json sha256 2d400f164077897295fe5962caaf5cbd3f343499bcf992634218f044cec9fc64; checker, controls and parser module hashes are pinned in current-pins.json; checker and controls reviewed by #1469 and #1475 (H1/H2 applied afterwards)", "native_key": "unavailable", "missing": ["native-load-and-run-results", "native-save-version-authority", "native-acceptance-of-edit-form", "native-locators", "held-out-case", "owner-acceptance"], "text_key_status": "offline-key-second-session-checked-awaiting-owner-acceptance", "preflight": "Before either arm: record the key, checker, controls and parser module hashes and compare them with current-pins.json (a differing parser module requires a new run of the controls, 0 differ, and a repin); freeze prompt, change-list format, allowed inputs and original hash. Native locators and properties remain missing; existing full-benchmark preflight is not waived.", "native_recipe": "Future separately provisioned trusted job only: LabVIEW 2026 26.1.1f1 32-bit on the frozen output; record load prompts, errors, Run arrow, run results under vectors frozen beforehand, reported save version and save/re-open behaviour. Retain unverified statuses until then."},
"native_outcome": "=WM3",
"output_paths": ["docs/research/poc/pair/fixtures/add-separate.vi"],
"output_manifest_rule": "=WM3",
"text_contract": {"locator": "BDHb: primitive node uid 285", "precondition": {"original_sha256": "ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e", "size": 4128}, "delta": {"primResID": [1050, 1051], "primIndex": [103, 104], "primIndex_places": 4}},
"planned_results": "=WM3",
"trial_artifacts": "=WM3",
"result_rule": "=WM3",
"reading_fidelity": "=WM3",
"lineage": {"visibility": "public-development-only", "withheld": false, "model_unseen": false, "lineage": "Owner-authored fixture group owner-fixtures-add-primitive (one author, one authoring record); development only, one side of any split", "restricted_evaluation_ready": false, "rule": "Future withheld cases/keys require separate commissioned sources, duplicate/variant adjudication, whole-lineage allocation, custodian and executed role-specific denial/allowed-access/leakage checks. Public history and evaluator paths provide no concealment. Store readiness alone does not establish case allocation/run isolation."},
"comparison": "=WM3",
"requirements_mapping": {"W1": {"contract": "task.output_path; task.request", "review": "Complete edited VI required; no explanation-only success."}, "W2": {"contract": "originals; text_contract.locator; preconditions", "review": "Original hash and parser locators (uid, tag, offset) only; native locators unavailable, so W2 is partly met."}, "W3": {"contract": "semantic_ids; preservation_ids; answer_ids; task.output_path; task.request; offline checks C0-C8", "review": "Fixed IDs; only the primitive identifiers and the listed renaming/absences; wires and terminal order unchanged."}, "W4": {"contract": "preservation.save_version; planned_results.save_version", "review": "Stored declarations preserved; native save version unverified."}, "W5": {"contract": "planned_results; result_rule", "review": "Offline and native judgments remain separate; no overall pass from missing evidence."}, "W6": {"contract": "task.operation", "review": "Not applicable: no compiled distribution or rebuild."}, "W7": {"contract": "comparison; trial_artifacts", "review": "Identical copies, requests and budgets, symmetric output/retry accounting and isolated arms."}, "W8": {"contract": "benchmark/writing/vi_edit_controls.py; vi-edit-controls-0322.json", "review": "Positive and discriminating wrong-answer controls, 87 results; behavior/native evidence unavailable."}}}],
"matrix_rows": [
{"id": "task-WM3-vi-i32-constant", "kind": "task", "task": "WM3-vi-i32-constant", "subject": ".vi", "original_save_version": "LVSR 26008000, declaration only", "validation_version": "unavailable", "target_module": "desktop; docs/research/poc/pair/fixtures/constant-1-separate.vi", "coverage": "covered", "native": "gap", "executed": false, "reason": "Covered as design only: owner original, offline key and checker for one I32 constant value are pinned. Native load, Run, save version and re-save are unexecuted."},
{"id": "task-WM4-vi-primitive-replace", "kind": "task", "task": "WM4-vi-primitive-replace", "subject": ".vi", "original_save_version": "LVSR 26008000, declaration only", "validation_version": "unavailable", "target_module": "desktop; docs/research/poc/pair/fixtures/add-separate.vi", "coverage": "covered", "native": "gap", "executed": false, "reason": "Covered as design only: owner original, offline key and checker for one Add to Subtract replacement are pinned. Native load, Run, save version and re-save are unexecuted."}],
"lineage_entries": [
{"task": "WM3-vi-i32-constant", "original_sha256": "5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8", "artifact_id": "artifact-0833", "artifact_path": "docs/research/poc/pair/fixtures/constant-1-separate.vi", "lineage_group_id": "owner-fixtures-constant-i32", "partition": "development", "exact_copy_group_members": ["artifact-0833"], "candidate_variants": [], "development_case_map_entry": false},
{"task": "WM4-vi-primitive-replace", "original_sha256": "ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e", "artifact_id": "artifact-0830", "artifact_path": "docs/research/poc/pair/fixtures/add-separate.vi", "lineage_group_id": "owner-fixtures-add-primitive", "partition": "development", "exact_copy_group_members": ["artifact-0830"], "candidate_variants": [], "development_case_map_entry": false}],
"additional_groups": [{"group_id": "owner-fixtures-constant-i32", "group_status": "owner-authored-development-only"}, {"group_id": "owner-fixtures-add-primitive", "group_status": "owner-authored-development-only"}]
}
```

`README.md`: replace each pair once, then append `append` to the file.

```json readme
{"replace": [
["(WM1, WM2 and WP1 to WP5 also carry a `header_declaration` or root `LVVersion` of `20008000`: a declaration only, never a native save version)", "(WM1, WM2 and WP1 to WP5 also carry a `header_declaration` or root `LVVersion` of `20008000`, and WM3 and WM4 an `LVSR` word of `26008000`: a declaration only, never a native save version)"],
["Sixty-nine in-memory mutations", "Seventy in-memory mutations"],
["plus twenty-two coverage-record controls", "plus twenty-three coverage-record controls"],
["twelve reject a drifted `lineage_map`", "thirteen reject a drifted `lineage_map`"],
["a wrong group status, a dropped task entry)", "a wrong group status, a wrong additional-group status, a dropped task entry)"]],
"append": "\n## VI-edit integration 0324 — public binary-edit preparation\n\nThe draft [vi-edit-draft-0321.md](vi-edit-draft-0321.md) and its [key](vi-edit-key-0321.json) (blind second derivation #1469) are integrated as tasks ten and eleven, `WM3-vi-i32-constant` and `WM4-vi-primitive-replace`: an offline edit of one block-diagram constant and one primitive in two owner-authored `.vi` originals, checked by [vi_edit_check.py](vi_edit_check.py) with the wrong-answer controls of [vi_edit_controls.py](vi_edit_controls.py) (`python3 -B benchmark/writing/vi_edit_controls.py`, 87 results in [vi-edit-controls-0322.json](vi-edit-controls-0322.json)). The fixtures' source and lineage record is [sources-vi-edit.json](../sources-vi-edit.json), in the format of `sources.json`, which is unchanged. Development cases only: originals, references and key are public. Native load, Run, save version and re-save stay unexecuted or unverified; parser locators only partly meet W2; no whole-method review covers these two tasks.\n"}
```

`verify_method.py`: two more task ids, one more lineage group check, one more negative control (the `matrix-count-drift` value 40 stays wrong against 44).

```diff verify
--- a/benchmark/writing/verify_method.py
+++ b/benchmark/writing/verify_method.py
@@ -119,6 +119,7 @@
     need([t["id"] for t in tasks] == ["WC1-create-vi", "WM1-diagram-not",
          "WM2-typedef-cluster", "WB1-source-rebuild", "WP1-project-build-text",
          "WP2-library-version-text", "WP3-project-item-add",
-         "WP4-project-item-remove", "WP5-project-item-url"], "task-inventory")
+         "WP4-project-item-remove", "WP5-project-item-url", "WM3-vi-i32-constant",
+         "WM4-vi-primitive-replace"], "task-inventory")
     all_ids = []
     for task in tasks:
@@ -734,7 +735,9 @@
     need(lmap['partition'] == 'development' and lmap['restricted_claim'] is False,
          'lineage-map-claim')
-    group = lineage['lineage_groups'].get(lmap['group_id'])
-    need(group is not None and lmap['group_status'] == group['status'], 'lineage-map-group')
-    members = set(group['members'])
+    members = {}
+    for named in [lmap] + lmap['additional_groups']:
+        group = lineage['lineage_groups'].get(named['group_id'])
+        need(group is not None and named['group_status'] == group['status'], 'lineage-map-group')
+        members[named['group_id']] = set(group['members'])
     artifacts = {a['id']: a for a in lineage['artifacts']}
     candidates = {c['id']: c for c in lineage['candidate_variants']}
@@ -751,6 +754,5 @@
         need(artifact is not None and artifact['sha256'] == sha256, 'lineage-map-artifact')
         need(artifact['path'] == row['artifact_path'], 'lineage-map-path')
-        need(row['lineage_group_id'] == lmap['group_id'] and row['artifact_id'] in members,
-             'lineage-map-group')
+        need(row['artifact_id'] in members.get(row['lineage_group_id'], ()), 'lineage-map-group')
 
     def check_candidates(rows, artifact_id, complete):
@@ -916,4 +918,7 @@
         ('lineage-map-group-status-wrong', 'lineage-map-group',
          lineage_case([{'path': ['lineage_map', 'group_status'], 'value': 'adjudicated-independent'}])),
+        ('lineage-map-additional-group-status-wrong', 'lineage-map-group',
+         lineage_case([{'path': ['lineage_map', 'additional_groups', 0, 'group_status'],
+                        'value': 'adjudicated-independent'}])),
         ('lineage-map-task-entry-dropped', 'lineage-map-tasks',
          lineage_case([{'path': ['lineage_map', 'entries', 0], 'delete': True}])),
```

Generated or computed, no content here:

- `build_addendum.py`: no code change.
- `baseline-addendum.json`: `python3 -I -B benchmark/writing/build_addendum.py --write`.
- `tests/test_wp1_controls.py:153-154`: the new sha256 of `method.json`.
- `verification.json`: stdout of `python3 -I -B benchmark/writing/verify_method.py` and the two repeat runs (script step 10).

## Pins to recompute

In this order; a later file may hash an earlier one, never the reverse.

| # | File | Keys that change |
|---|---|---|
| 1 | `benchmark/preparation.json` | new `milestones.sources` entry `benchmark/sources-vi-edit.json` |
| 2 | `lineage.json`, `lineage.md`, `preparation-status.json`, `preparation.json` | all written by `lineage.py` (`milestones.split` and every entry naming these outputs) |
| 3 | `benchmark/writing/method.json` | `lineage_map.source_sha256`, anchors |
| 4 | `benchmark/writing/baseline-addendum.json` | rebuilt |
| 5 | `tests/test_wp1_controls.py` | `PINS["benchmark/writing/method.json"]` |
| 6 | `benchmark/protocol.md` | lines 139, 140, 141, 144, 147, 172, 174, 175 |
| 7 | `benchmark/preparation.json` | entries for `protocol.md`, `method.json`, `README.md`, `verify_method.py`, `baseline-addendum.json`; new `milestones.tasks` entries for `vi-edit-draft-0321.md`, `vi-edit-key-0321.json`, `vi_edit_check.py`, `vi_edit_controls.py`, `vi-edit-controls-0322.json` |
| 8 | `benchmark/writing/input-pins.json` | `preparation_index_unique_pins` (79 to 85); `protected_inputs_sha256` for `lineage.json`, `lineage.md`, `preparation-status.json`, `scripts/lineage.py`, `protocol.md`, `preparation.json` |
| 9 | `benchmark/writing/current-pins.json` | `current`: `method.json`, `README.md`, `verify_method.py`, `baseline-addendum.json`, `protocol.md`, `preparation.json`, `input-pins.json`, `lineage.json` moved from `frozen`, and new entries for the five VI-edit files and `src/lvagent/{rsrcread,heapread,heapwires,heapnames}.py`; new `frozen` entries: `sources-vi-edit.json`, the nine fixture `.vi`, `authoring.md`, `authoring-532.md`, `pins.json` |
| 10 | `benchmark/writing/verification.json` | verifier record; nothing pins it |

Parser hashes are taken at apply time because product slices may change `src/`. If a parser module changed since main `a48d5324`, where #1475 ran the controls, run them first; they must report 0 differ.

## Carried findings

| Item | Disposition |
|---|---|
| #1085 finding 1 (`lineage.json` listed `frozen`, but changed; `protocol.md:149` silent) | Fixed by this apply: line 149 entry above and the move to `current` (script step 9). |
| #1085 finding 2 (`protocol.md:184` gloss omits the restricted store) | Fixed by the line 184 entry above. |
| #1085 finding 3 ("What acceptance does not mean" moved from line 158 to 161) | Protocol lines do not move here. In `docs/research/0233-writing-product-spec.md` lines 20, 183, 185 replace `protocol.md:158` with `protocol.md:161`. Not a `benchmark` path: same follow-up as N9. |
| #1085 finding 4 (`protocol.md:3` promises "current row status") | Fixed by the line 3 entry above. |
| #1050 F2 (two copies of the plan and budget checks) | Stays open: it is a code change to two pinned scripts with differing messages and arms; no VI-edit verdict depends on it. `protocol.md:192` already records it. |
| Spec N9 | `docs/research/0233-writing-product-spec.md:16`: replace `**Gaps that stay open, quoted**` with `**Gaps that stay open, paraphrased**`. Not applied by the apply task (outside `benchmark/`): a later task of a role that may write `docs/research/` does it. |
| Lineage finding 1 (#1032) | Already settled: `protocol.md:175` records the refresh and `lineage.py --check` passes on this tree. Stale text is removed by the line 75, 149, 182 and 196 entries and the `lineage.py` diff. |
| `wp2-entry-0242.md:91,112` (`-t .`) | The command fails (`Start directory is not importable`). Script step 5 replaces `discover -s tests -t .` with `discover -s tests`. |
| #981 finding 2 (repeat records no compared hash) | Fixed by script step 10: `isolated_repeat.stdout_sha256`. |
| #984 finding 5 (three `pending-preparer-freeze` fields) | Stays open: the values belong to a paired run, none is planned; `protocol.md:161` requires the freeze before one. |

## Apply order

The apply task uses the `benchmark` role, which may write `benchmark/` and `tests/`. `src/` is only read.

1. From the repository root, with `LABVIEW_ENVIRONMENT` set and the licence text the owner gave:

```sh
d=$(mktemp -d)
python3 -I -B -c "import re,sys;t=open('benchmark/writing/vi-edit-acceptance-draft-0324.md',encoding='utf-8').read();open(sys.argv[1],'w').write(re.search(r'^\x60{3}python apply\n(.*?)^\x60{3}$',t,re.M|re.S).group(1))" "$d/apply.py"
python3 -I -B "$d/apply.py" . '<OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>'
```

2. The script stops at the first mismatch; it then prints no `applied`. Restore the tree and report the message. Its steps: (1) the two diffs, (2) `sources-vi-edit.json`, (3) `lineage.py`, (4) `method.json`, (5) README, `wp2-entry-0242.md`, addendum, `tests/test_wp1_controls.py`, (6) `protocol.md`, (7) `preparation.json`, (8) `input-pins.json`, (9) `current-pins.json`, (10) `verification.json`.

```python apply
"""Apply vi-edit-acceptance-draft-0324.md: python3 -I -B apply.py ROOT "LICENCE TEXT"."""
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
licence = sys.argv[2].strip()
BLANK = '<OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>'
assert licence != BLANK and len(licence.splitlines()) == 1, 'the owner must give the licence text, on one line'
assert os.environ.get('LABVIEW_ENVIRONMENT'), 'lineage.py needs LABVIEW_ENVIRONMENT'
sys.path.insert(0, str(root / 'benchmark/scripts'))
import sources  # noqa: E402

W = 'benchmark/writing/'
FIX = 'docs/research/poc/pair/fixtures/'
draft = (root / W / 'vi-edit-acceptance-draft-0324.md').read_text(encoding='utf-8')


def block(name):
    text = re.search(r'^```\w+ ' + name + r'\n(.*?)^```$', draft, re.M | re.S).group(1)
    return text.replace(BLANK, json.dumps(licence)[1:-1]) if name not in ('lineage', 'verify') else text


def read(rel):
    return (root / rel).read_text(encoding='utf-8')


def write(rel, text):
    (root / rel).write_bytes(text.encode('utf-8'))


def sha(rel):
    return sources.sha256((root / rel).read_bytes())


def once(text, old, new):
    assert text.count(old) == 1, ('not exactly once', old[:80], text.count(old))
    return text.replace(old, new)


def run(*args):
    done = subprocess.run([sys.executable, '-I', '-B', *args], cwd=root, capture_output=True, text=True)
    assert done.returncode == 0, (args, done.stdout[-2000:], done.stderr[-2000:])
    return done.stdout


# 1. code edits
for name in ('lineage', 'verify'):
    subprocess.run(['git', 'apply', '-'], cwd=root, input=block(name), text=True, check=True)

# 2. fixture source record, checked against the files, indexed before lineage.py reads it
manifest = json.loads(block('sources'))
repo = manifest['repositories'][0]
names = subprocess.check_output(['git', 'ls-files', FIX], cwd=root, text=True).split()
files = [{'path': p, 'size': (root / p).stat().st_size, 'sha256': sha(p)} for p in sorted(names)]
assert repo['tracked_file_count'] == len(files) and repo['tracked_files_sha256'] == sources.sha256(sources.encoded(files))
for item in repo['artifacts']:
    data = (root / item['path']).read_bytes()
    assert (item['size'], item['sha256'], item['save_version']) == (len(data), sources.sha256(data), sources.save_version(data))
SIDE = 'benchmark/sources-vi-edit.json'
assert not (root / SIDE).exists()
write(SIDE, sources.encoded(manifest).decode())
PREP = 'benchmark/preparation.json'
prep = json.loads(read(PREP))
prep['milestones']['sources'].append({'path': SIDE, 'sha256': sha(SIDE)})
write(PREP, sources.encoded(prep).decode())

# 3. lineage.json, lineage.md, preparation-status.json
run('benchmark/scripts/lineage.py')

# 4. method.json (hand-formatted: edit the text, never re-dump it)
M = W + 'method.json'
ops = json.loads(block('method'))
text = read(M)
for old, new in ops['replace']:
    text = once(text, old, new.replace(licence, json.dumps(licence, ensure_ascii=False)[1:-1]))
first, second = ops['entries']
second = {k: (first[k] if v == '=WM3' else v) for k, v in second.items()}


def append(text, keys, items, pad):
    at = 0
    for n, key in enumerate(keys, 1):
        at = text.index('"%s": %s' % (key, '[' if n == len(keys) else '{'), at) + len(key) + 4
    end = at + json.JSONDecoder().raw_decode(text[at:])[1] - 1
    new = ',\n'.join(pad + json.dumps(i, indent=2, ensure_ascii=False).replace('\n', '\n' + pad) for i in items)
    head = text[:end].rstrip()
    return head + ',\n' + new + text[len(head):]


text = append(text, ['tasks'], [first, second], ' ' * 4)
text = append(text, ['coverage', 'matrix', 'rows'], ops['matrix_rows'], ' ' * 8)
text = append(text, ['lineage_map', 'entries'], ops['lineage_entries'], ' ' * 6)
status = '"group_status": "conservative-public-development-constraint",'
text = once(text, status, status + '\n    "additional_groups": ' + json.dumps(ops['additional_groups']) + ',')
lineage = read('benchmark/lineage.json').split('\n')
at = {m.group(1): n for n, line in enumerate(lineage, 1)
      if (m := re.match(r'\s*"id": "((?:artifact|candidate)-\d{4})",?$', line))}
text = re.sub(r'(benchmark/lineage\.json:)\d+( \((candidate-\d{4})\))',
              lambda m: m.group(1) + str(at[m.group(3)]) + m.group(2), text)
text = re.sub(r'((artifact-\d{4}) at :)\d+', lambda m: m.group(1) + str(at[m.group(2)]), text)
text, count = re.subn(r'("source_sha256": ")[0-9a-f]{64}', lambda m: m.group(1) + sha('benchmark/lineage.json'), text)
assert count == 1
json.loads(text)
write(M, text)

# 5. README, carried wp2-entry command, generated addendum, unit-suite pin
README = W + 'README.md'
change = json.loads(block('readme'))
text = read(README)
for old, new in change['replace']:
    text = once(text, old, new)
write(README, text + change['append'])
WP2 = W + 'wp2-entry-0242.md'
text = read(WP2)
assert text.count('discover -s tests -t .') == 2
write(WP2, text.replace('discover -s tests -t .', 'discover -s tests'))
run(W + 'build_addendum.py', '--write')
run(W + 'build_addendum.py', '--check')
TEST = 'tests/test_wp1_controls.py'
text, count = re.subn(r'("benchmark/writing/method\.json":\s+")[0-9a-f]{64}', lambda m: m.group(1) + sha(M), read(TEST))
assert count == 1
write(TEST, text)

# 6. protocol.md: every op stays on its own line, so no line number moves
P = 'benchmark/protocol.md'
lines = read(P).split('\n')
for op in json.loads(block('protocol')):
    lines[op['line'] - 1] = once(lines[op['line'] - 1], op['old'], op['new'])
write(P, re.sub(r'<SHA:([^>]+)>', lambda m: sha(m.group(1)), '\n'.join(lines)))

# 7-9. pin maps: preparation.json, then input-pins.json, then current-pins.json
VI = [W + n for n in ('vi-edit-draft-0321.md', 'vi-edit-key-0321.json', 'vi_edit_check.py',
                      'vi_edit_controls.py', 'vi-edit-controls-0322.json')]
PARSERS = ['src/lvagent/%s.py' % n for n in ('rsrcread', 'heapread', 'heapwires', 'heapnames')]
CHANGED = {M, README, P, PREP, W + 'verify_method.py', W + 'baseline-addendum.json', W + 'input-pins.json',
           'benchmark/lineage.json', 'benchmark/lineage.md', 'benchmark/preparation-status.json',
           'benchmark/scripts/lineage.py'}

prep = json.loads(read(PREP))
prep['milestones']['tasks'] += [{'path': p, 'sha256': sha(p)} for p in VI]
for entry in (e for rows in prep['milestones'].values() for e in rows):
    if entry['path'] in CHANGED:
        entry['sha256'] = sha(entry['path'])
    assert entry['sha256'] == sha(entry['path']), ('stale preparation pin', entry['path'])
write(PREP, sources.encoded(prep).decode())

IN = W + 'input-pins.json'
doc = json.loads(read(IN))
for path, value in doc['protected_inputs_sha256'].items():
    if path in CHANGED:
        doc['protected_inputs_sha256'][path] = sha(path)
    assert doc['protected_inputs_sha256'][path] == sha(path), ('stale input pin', path)
doc['preparation_index_unique_pins'] = len({e['path'] for rows in prep['milestones'].values() for e in rows})
write(IN, sources.encoded(doc).decode())

CUR = W + 'current-pins.json'
doc = json.loads(read(CUR))
doc['current']['benchmark/lineage.json'] = doc['frozen'].pop('benchmark/lineage.json')
fixed = [SIDE, *(a['path'] for a in repo['artifacts']), *(r['path'] for r in manifest['provenance']['records'])]
for section, paths in (('frozen', fixed), ('current', VI + PARSERS)):
    for path in paths:
        doc[section][path] = {'sha256': sha(path), 'size': (root / path).stat().st_size}
for path, value in doc['current'].items():
    if path in CHANGED:
        value.update(sha256=sha(path), size=(root / path).stat().st_size)
    assert value['sha256'] == sha(path), ('stale current pin', path)
write(CUR, sources.encoded(doc).decode())

# 10. verification.json (also records the repeat's hash: #981 finding 2)
CHECK = W + 'verify_method.py'
out = run(CHECK)
R = W + 'verification.json'
record = json.loads(read(R))
record.update(exit_code=0, python=platform.python_version(), checker_sha256=sha(CHECK), stdout=out, stderr='',
              stdout_sha256=sources.sha256(out.encode()), result=json.loads(out))
record['limits'], count = re.subn(r'refreshed in #\d+ against verify_method\.py sha256 [0-9a-f]{64}',
                                  'refreshed by change 0324 against verify_method.py sha256 ' + sha(CHECK),
                                  record['limits'])
assert count == 1
repeat = record['isolated_repeat']
done = subprocess.run([sys.executable, '-I', '-B', '-c', repeat['audit_program'], str(root / CHECK)],
                      cwd='/', env={}, capture_output=True, text=True)
assert done.returncode == 0 and done.stdout == out, done.stderr[-2000:]
repeat.update(exit_code=0, stderr=done.stderr, stdout_identical=True,
              stdout_sha256=sources.sha256(done.stdout.encode()))
done = subprocess.run([sys.executable, '-I', '-B', str(root / CHECK), '--candidate'],
                      cwd='/', env={}, capture_output=True, text=True)
assert done.returncode == 1
record['external_input_rejection'].update(exit_code=1, stdout=done.stdout, stderr=done.stderr)
write(R, json.dumps(record, indent=2, ensure_ascii=False) + '\n')
print('applied')
```

3. Checks, all must exit 0:

```sh
python3 -I -B benchmark/writing/verify_method.py
python3 -I -B benchmark/scripts/lineage.py --check
python3 -I -B benchmark/scripts/sources.py --check
python3 -I -B benchmark/scripts/coverage.py --check
python3 -I -B benchmark/scripts/split_boundary.py --check
python3 -I -B benchmark/scripts/native_jobs.py --check
python3 -I -B benchmark/writing/build_addendum.py --check
python3 -B -c "import hashlib,json,sys;s=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest();L=lambda f:json.load(open(f));c=L('benchmark/writing/current-pins.json');m=[f for f,v in c['current'].items() if s(f)!=v['sha256']]+[e['path'] for v in L('benchmark/preparation.json')['milestones'].values() for e in v if s(e['path'])!=e['sha256']]+[f for f,v in L('benchmark/writing/input-pins.json')['protected_inputs_sha256'].items() if s(f)!=v];print('live pins: OK' if not m else 'stale: '+' '.join(m));sys.exit(bool(m))"
python3 -B benchmark/writing/vi_edit_controls.py
python3 -B -m unittest discover -s tests
```

Task #1609 corrected the `old` texts, counts, the `verify` diff and the line anchors of this draft to the tree with WP3 to WP5, then ran it as written on a scratch copy with a test licence text (a review can do the same with any text): every check exited 0; 70 negative controls rejected, 87 checker controls with 0 differ, 1313 tests OK. Those corrections are not reviewed.

4. Follow-ups outside the apply task: the two `docs/research/0233-writing-product-spec.md` edits above; in `src/lvagent/{cli,family,xmltext,xmlread}.py` and `docs/product/cli.md`, whose `method.json` line anchors still use the numbering from before the 0339 change, add 1119 to every anchor from 1066 to 1071 and 1122 to every anchor from 1074 to 1100, including the bare `:1075` ones; anchors up to 890 do not move and no present anchor is above 1100 (a role that may write those paths does it; no test detects a stale anchor). An anchor already moved for 0339 (+661 from 1066 to 1071, +664 from 1074 to 1100) needs only 458 more.

## Owner blanks

One blank: `<OWNER: licence for the fixtures in docs/research/poc/pair/fixtures/>`.

It stands in the `sources` block (`license`), the `method` block (`preconditions[0].license` and `preservation.license` of both tasks, and the `replace` text for the matrix row `limitation-missing-license`), and the `protocol` block (line 157). The script puts the given text in all of them. `authoring.md` grants no licence and the repository has no licence file of its own. The owner also confirms that the fixtures may be used as evaluation inputs.

## Gaps

- No LabVIEW was run. Native loading, Run results, re-save and kept ids are unverified for every task output; LabVIEW never saved -123456, so that encoding is extrapolated.
- The owner check of the logic edit passed on 2026-12-27 (request #1463): the owner opened the logic edit `1451-poc-logic-subtract.vi` in LabVIEW and all checks passed. That is one file, not an output of WM3 or WM4.
- W2 is partly met: parser locators only. One author; the two fixture groups are not independent; development only, with public originals, references, key and edit tools.
- Offline limits from draft and reviews: a false claim in the free text passes the checker (human review); one flip of an unused deflate bit passes.
- `vi-edit-draft-0321.md:32` still says no second session checked the key; the key file records the check (#1469). Left as is: this task changes only H1 and H2 there.
- Review #1486 applied this draft on a scratch copy and its findings are applied here. No whole-method review covers WM3 and WM4.
- `dev_cases.py --check`, `check_real_project_0107.py` and `check_project_text_writing_0109.py` already fail on the unchanged tree and are not in the list of checks.
