# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0320 / #1443: record 0319 closed accepted (12.18M, 7-day 77%, reset 2026-12-22 19:00). Impl22 #1437
  (95 turns, 6.13M) 6ad03eef, 987 / 923 skipped 80; review #1438 opus (57 turns, 1.06M) CLEAR. Measure23 #1439 crashed
  (61/60 turns, 3.57M): no file written, only artifacts refnum-rows.jsonl + pylabview-refnum.json; #1440, #1441 blocked
  by it, never started. Owner switched the models to sonnet-5-6 / opus-5-6 (a6d3155d); #1438 already ran on opus-5-6.
- 0319 / #1435: record 0318 closed accepted (14.77M, 7-day 75% at end). All 6 done. POC #1427 (90/90 turns, 3.92M)
  merged ab6206a8: asset poc-retry-constant-7.vi bf3cdbcf...8572 (+ -flags variant 3bccc1f0...); review #1428 opus
  (1.06M) CLEAR, lows f1-f6 (scores high, delivery wording). Impl21 #1429 (67 turns, 4.19M) ea658262, 974/914+79;
  review #1430 opus (2.85M) CLEAR, lows f2/f3 tests, info f6 cli.md. Spec22 fix #1431 (0.57M) ed441897; #1432 CLEAR.
- 0318 / #1426: record 0317 closed accepted (15.68M). Finish review #1419 opus (49 turns, 2.93M) NOT-CLEAR 3 major +
  2 files-omission; correction #1420 (41 turns, 0.54M) merged 025099b2; rereview #1421 opus (41 turns, 1.10M) CLEAR,
  carries 4-7, 11-14. Spec22 #1422 one session (96 turns, 5.40M) merged cce0d346; review #1423 opus (70 turns, 4.49M)
  NOT-CLEAR (f1 T6 stdout bound 6.57-6.69 MB > 5.8 MB, f2 heading edits after slice 21; f3-f7 minor). Owner #1343 closed approved.
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 45) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-22 (slice 22 read-heap-wires: impl #1437 6ad03eef, review #1438 CLEAR).
  Carried test edits, fold into an impl that edits the file: #1438 f1 tests/test_read_heap_wires_cli.py:230-237 (add class
  22 on tag -5, expect unresolved, class_name null), f2 same file :395,398 (uids 2000001000+i, 2000005000+i); #1430 f2
  tests/test_read_heap_cluster_cli.py:284-285 (row cap case has 261 objects, not 257), f3
  tests/test_read_heap_cluster_cases.py:204 (compare (form, value) pairs). #1387 f3 carried.
- POC RETRY: delivered 0318 (#1427, review #1428 CLEAR). 0319 sent ONE owner `question` #1436, pending at 0320 (asset
  iter-0318/1427-poc-retry-constant-7.vi, steps 1-3, "completed only if all three checks pass"). Do not wait.
  Completed -> next POC step: logic edit beyond a constant (e.g. add -> subtract), researcher + opus review; fold
  #1428 lows f1 (description.md:67,71,79 scores), f3-f5 (delivery.md:28,41,45), f6 (edit_constant.py refuses -normal).
  Not planned -> read the owner comment; the -flags variant is the fallback.
- OPEN slice 23: Refnum 0x70 (128 rows). 0320 redoes the chain: measure from the #1439 artifacts -> write -> opus review.
- OPEN direction: 0320 orders a second study (slices 15-22 answered the 0294 ranks; each constant type now adds little).
  It picks slice 24 among Array 0x40 (37 rows), Variant 0x53 (6), the joined node graph and other gaps, and names one
  writing family to propose. It also says if the slice 23 impl goes first.
- Carried from #1355 (nit/info, no action unless the slice 19 impl changes these files): f1 :203-204 typelist._block,
  f3 tests/test_read_heap_types_cli.py:222,225 hard-coded usage exit 1.
- Both heaps in one call (0294 rank 3): low value, deferred.
  G5 needs a name source (capability). #1271 f1 (third check-prologue copy): shared helper only at a fourth. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
- Carried small findings (fold into an impl task only if it already changes the file): #1336 f1
  (tests/test_read_type_list_cases.py:164-169 delete dead corpus_file); #1327 f1
  (src/lvagent/linkinfo.py:100 add one blank line), f2 (tests/test_read_link_entries_cases.py:638 name 4500 vs 4600);
  #1146 f1 (tests/test_read_outline_under_cases.py:204,227,251); #1172 f1/f2 (tests/test_read_rsrc_compare_refusals.py:
  222-258, :32-43). #1222 f1 and #1309 f2 spec-side wording, no action.
- Later reading candidates: member compare (slice 7 decision 6); container size bound xmlmember.py:138-139;
  .mnu/.vit/.ctt/.gbl RSRC families; structure `--depth`; locator-length bound. .llb: none in corpus.
- OPEN writing product: WP1 slices merged; widening beyond WP1/WP2 needs a new accepted benchmark task (method.json
  matrix) -> protocol.md acceptance change. Binary-VI edits stay out (docs/research/poc/edit-readiness.md).
- Accepted pins: do not edit benchmark/protocol.md or its pinned files without a new owner acceptance. Carried for one
  later protocol.md acceptance change: #1085 f1-f4, #1050 F2, spec N9, lineage f1, wp2-entry :91,112 `-t .`, N1, R2,
  f5 values, #981 n2, WP2 bundle. Real records BLOCKED G1-G3 (R26).
- BLOCKED: native rows (capability #169); single lineage (owner material R4b); write-task coverage (owner_paths).
- Carried low (benchmark): #954 f3,f5-f7; #948 f2-f4; #964 f4; #942 f2; #920 f1; #916 f2-f4; #809 f2,f4; #763 f6.
- No-environment limit: score.py needs LABVIEW_ENVIRONMENT; the epilogue runs Verification without it (#1096).
- Owner: #618 declined human C1; #532 approved; #430 declined. 0301: question to open the #1340 candidates.
- docs/**/__pycache__: none at 0294 (one-time cleanup of #1019 no longer needed).

## This iteration
0320: two independent chains, no shared files (graph from .session/sh/mkgraph.py by json.dump).
- A: spec-measure-slice23 (hard cap 80, stop at 50; skeleton file first; #1439 artifacts as inputs) -> spec-write-slice23
  (cap 45) -> review-spec-slice23 (opus, cap 100, <= 4.5M). Files docs/research/0320-reading-slice23-{measurements,spec}.md.
- B: reading-direction-2 (researcher, cap 90, target 50) -> docs/research/0320-reading-direction.md.
Next shaper: review CLEAR (or only files-omission findings) -> compare with B's first choice, then order one impl + opus
review; NOT-CLEAR -> correction + changed-scope review. Read B `## Ranked next slices` for slice 24. Check #1436.
If the measure task fails a second time, stop the two-session spec for this slice: drop Refnum or use one session.

## Tried, do not repeat
- Slice 22 CLOSED (impl #1437, review #1438 CLEAR; 6 untested rules are correct in the product, f3): do not redo.
- Measure #1439 ignored its "file by turn 15" checkpoint and lost 3.57M: demand the skeleton file as the first action.
- POC retry 0318 (#1427, #1428 CLEAR): blind description, edit tool, constant-7 asset done; do not redo (a)-(c).
- Slice 21 CLOSED (impl #1429, review #1430 CLEAR): do not redo.
- Slice 22 spec #1422 values reproduced by #1423 (W1-W3, T1, corpus 9,302/19,478): do not re-measure.
- Wire study #1416 (0316) done: layout, linking, corpus counts measured; do not re-run the study or its sweeps.
- Slice 21 measurements #1413 and spec #1414 done; review #1415 checks done are in its artifacts: do not redo them.
- Slice 20 CLOSED (impl #1409, review #1410 CLEAR): do not redo or re-review any part.
- Slice 20 spec chain CLOSED (#1390, #1396, #1397, #1400, #1401, #1404, #1405 CLEAR): do not re-review or re-fix the spec.
- Slice 20 cost figures reproduced by #1401 (cap_check.out): printed object 7,915 B max; do not re-measure.
- Slice 20 rules, counts and test values reproduced by #1397 (analyse_f1.out): correct wording only, no re-measuring.
- Slice 20 measurements (#1390, b2b9b1cf) done: do not re-measure 0xF1 layout, coverage or second method.
- Spec write at cap 30 crashed with nothing saved (#1391): use cap 45 + checkpoints (Policymaker #1394).
- Slice 19 CLOSED (spec chain, impl #1386, review #1387 CLEAR): do not redo or re-review any part.
- Slice 19 counts, bounds and pylabview agreement reproduced by #1376 and #1378: do not re-measure String/Path rows.
- Slice 18 CLOSED (spec chain, impl #1368 + finisher #1372, review #1373 CLEAR): do not redo or re-review.
- Slice 18 corpus counts reproduced by #1360 and #1373: do not re-measure scalar readings.
- Slice 17 CLOSED (spec #1344/#1345, #1346, fix #1349, #1350 CLEAR, impl #1354, review #1355 CLEAR): do not redo.
- Binary edit re-check #1340 (0300): BDPW table and typeid probe settled for the 9 fixtures; do not rerun them.
- Slice 16 CLOSED (spec #1330/#1331 + #1332 CLEAR, impl #1335, review #1336 CLEAR): do not redo any part.
- Direction study 0294 done (#1313); its ranks 1-2 are built. The 0320 study replaces it.
- Slice 15 CLOSED (spec #1316/#1321 + #1322 CLEAR, impl #1326, review #1327 CLEAR): do not redo any part.
- Slice 14 CLOSED (spec #1305 CLEAR, impl #1308, review #1309 CLEAR): do not re-implement, re-measure or re-review.
- Slice 13 CLOSED (spec #1287 CLEAR, impl #1290, review #1291 CLEAR): do not re-implement, re-measure or re-review.
- Measure task with a 45-turn hard cap and no save checkpoint lost all work (#1275): keep checkpoints + cap headroom.
- Slice 11/12 CLOSED (#1251/#1252, #1270/#1271 CLEAR): do not re-implement or re-review.
- Slice 10 CLOSED (spec #1235, impl #1238/#1243, review #1244 CLEAR): do not re-implement, re-measure or re-review.
- Slice 9 impl A/B split cost 12.04M vs 8.03M single (#1214/#1215 vs #1196): do not split impl (#1218).
- Slices 1-10 specs, impls and reviews CLEAR: do not re-implement or re-review.
- A partial report's "left" list can understate the commit: check `git diff --stat main...<commit>` (#1131, #1256).
- rate_limit stop keeps the profile cap; input_budget stop -> finishing task <= 20 turns, no rewrites.
- Verification in graph JSON: build with json.dumps; no backticks, `>`, `|`, `$` in commands; `-s tests`, never `-t .`.
- Do not check outputs with git status (worker dir not a repo); check by hash/read. Use `python3 -B`.
- Frozen dated checkers (check_*_01NN.py): pin drift expected; do not run, survey or re-pin (#932).
- Pin corrections verify the whole live map against disk (#857 f4, #861 f1).
- Reviewers write report/artifacts only; stage required reports via exports.
- Write the graph by ~10th call; Write with empty text blanks this file (0223).
- #754: report `commit:` fields may name an empty commit; verify by hash.
- POC delivered unsuccessful bounded 0093; no fabricated VI, corpus restart or owner wait. No session runs LabVIEW.
