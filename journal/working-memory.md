# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0307 / #1371: record 0306 closed, no tokens counted for #1368. Impl #1368 `partial` (rate_limit after 183 s, 5h quota
  100%); saved 16e7d483 (tag iter/0306/1368): heapvalues.py +96, cli.md section, types_cli edits, new constants_cli
  C1-C11 (499 lines). Missing: constants_cases E1-E5, suite runs. Review #1369 `blocked` (producer partial).
- 0306 / #1367: record 0305 accepted (1.71M). Fix #1363 done (33 turns, 0.30M <= 1M met; spec 21,969 B 06a16782...c8adca,
  dc8d51a9). Review #1364 opus done (37 turns, 0.79M <= 1.2M met) VERDICT CLEAR; residual low R1 (:69 page figures not
  a guaranteed max), R2 (:75 u2p2 at :88), R3 (:54 "first" typeDesc vs preceding-only rule). M unchanged 8c9befa8...ed62.
- 0305 / #1362: record 0304 accepted (6.63M). Measure #1358 done (59 turns, 1.94M <= 3M met; M 10,812 B 8c9befa8...ed62).
  Write #1359 done (29 turns, 0.87M <= 1.8M met; spec 20,883 B 82752682...4020); sum 2.81M <= 5M met. Review #1360 opus
  (58 turns, 2.70M <= 3M met) VERDICT NOT-CLEAR: f1-f2 medium (limits self-contradiction spec :54; TYPES_NOTES item 2
  false, :53/:83/:104), f3-f6 low (cli.md:710; 250 B estimate :69; findAndStoreTD gap; citations :22,:75,:92).
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-17 (slice 17 read-heap-values --types: spec 1bc4abdb, #1354 0229a125, review #1355 CLEAR,
  903 tests, 0303).
- WAITING owner check of the binary edit (question request from #1342, 0301). Re-check #1340 `partial`: unexplained
  LVSR/RTSG/HIST. Follow-up = owner opens candidates A/B in LabVIEW (only LabVIEW can decide). No further offline
  measurement of LVSR/RTSG/HIST (do not chain measurements) unless the owner answer shows they are checked. Answer
  loads unbroken with 2 -> tell the Policymaker (POC logic edit retry); fails -> source question for those fields.
- OPEN slice 18 (spec 0304-0305, impl 0306): typing OF__ConstValue rows by their parent's typeDesc (+ typed scalar reading)
  under `read-heap-values --types`; files docs/research/0304-reading-slice18-{measurements,spec}.md. Reason: slice 17
  spec :138 names it the smaller next candidate; constants serve goal task 1 (explain computations). Spec CLOSED:
  #1360 NOT-CLEAR, fix #1363, #1364 CLEAR (spec 06a16782...c8adca). Impl #1368 quota stop 0306 (partial, saved);
  finisher on task/1368 + opus review ordered 0307. Review CLEAR ->
  slice 18 closed; next candidate (b) cluster/array/named payload decoding (spec :120; 0x30 String 376 rows largest).
  NOT-CLEAR -> correction of named findings + changed-scope review in one graph.
- Carried from #1355 (nit/info, no action unless the slice 18 impl changes heapvalues.py): f1 :203-204 typelist._block,
  f3 tests/test_read_heap_types_cli.py:222,225 hard-coded usage exit 1.
- Ranked after slice 16 (0294 study): both heaps (rank 3, low value), wire decoding = research task after rank 2.
  G5 needs a name source (capability). Ranks 1-2 done (slices 15-17): after slice 18 consider a new
  direction study or the wire-decoding research task (serves goal task 1 most; no decoder in pinned source).
  #1271 f1 (third check-prologue copy): shared helper only at a fourth. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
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
0307: resume slice 18 (rate_limit stop keeps the profile cap) + opus review, one graph (.session/mkgraph.py reuses
the 0306 record bodies).
- finish-impl-reader-slice18 (implementation Sonnet high, cap 150, start_branch task/1368): lists the saved files (no
  rewrite); left = tests/test_read_heap_constants_cases.py E1-E5, both suite runs, fixes; exports 1360, 1364, 1368.
- review-impl-slice18 (reviewer opus high, cap 100, blocked_by finisher): unchanged 0306 review body + provenance.
- Owner question #1343 still pending; not waited on (poc-retry suggestion when it leaves owner_requests.open).
- Check next: finisher done, #1368 + finisher <= 5M, with counts (no env: OK skipped=73+S, Ran 865+F); review <= 3M
  with VERDICT. A second quota stop -> resume again from the new tag, do not restart.

## Tried, do not repeat
- Slice 18 corpus counts, rows, readings, C11 counts reproduced by #1360 (aggregate-out.txt): do not re-measure.
- Slice 18 spec CLOSED (#1358/#1359, #1360, fix #1363, #1364 CLEAR): do not re-review or edit the spec.
- Slice 17 CLOSED (spec #1344/#1345, #1346, fix #1349, #1350 CLEAR, impl #1354, review #1355 CLEAR): do not redo.
- Binary edit re-check #1340 (0300): BDPW table and typeid probe settled for the 9 fixtures; do not rerun them.
- Slice 16 CLOSED (spec #1330/#1331 + #1332 CLEAR, impl #1335, review #1336 CLEAR): do not redo any part.
- Direction study 0294 done (#1313): do not repeat before slice 18 without a new question.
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
