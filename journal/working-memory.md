# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0318 / #1426: record 0317 closed accepted (15.68M). Finish review #1419 opus (49 turns, 2.93M) NOT-CLEAR 3 major +
  2 files-omission; correction #1420 (41 turns, 0.54M) merged 025099b2; rereview #1421 opus (41 turns, 1.10M) CLEAR,
  carries 4-7, 11-14. Spec22 #1422 one session (96 turns, 5.40M) merged cce0d346; review #1423 opus (70 turns, 4.49M)
  NOT-CLEAR (f1 T6 stdout bound 6.57-6.69 MB > 5.8 MB, f2 heading edits after slice 21; f3-f7 minor). Owner #1343 closed approved.
- 0317 / #1418: record 0316 closed accepted (13.54M). Measure #1413 done (73 turns, 3.68M > 3M target), write #1414
  done (46/45 turns, 2.37M > 1.8M); sum 6.05M > 5.5M check (wire study ran beside, no conflict). Review #1415 opus
  stopped at the quota (rate_limit, partial, no verdict; findings so far: cost bound, depth K4, typedef_cli:128-129,
  2 files-omissions). Wire study #1416 done (110 turns, 6.02M > 3.5M): verdict decodable (connectivity), 67aaa4d5.
- 0316 / #1412: record 0315 closed accepted (6.80M). Impl #1409 done (88/150 turns, 3.46M <= 8M met), merged 6b99e84e;
  Ran 961 OK / 905 OK (skipped=78). Review #1410 opus (52 turns, 2.34M <= 3M met) VERDICT CLEAR; low f2 T4 form from
  command output (typedef_cases.py:146-147), low f3 T11 no slice-12 reference (typedef_cli.py:228-244), info f1, f4.
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 45) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-20 (slice 20 TypeDef 0xF1: spec c88db8e0, impl #1409 6b99e84e, review #1410 CLEAR, 961 tests,
  0315). #1387 f1 fixed in #1409. Carried low #1387 f3, #1410 f2 (tests/test_read_heap_typedef_cases.py:146-147 derive
  width/sign from walked inner), #1410 f3 (tests/test_read_heap_typedef_cli.py:228-244): fold into slice 21 impl if it edits them.
- POC RETRY (first priority, Policymaker #1425): #1343 approved = #1340 candidates load. 0318 orders poc-retry ->
  poc-retry-review. After CLEAR: ONE `question` request naming asset poc-retry-constant-7.vi + sha256, "Close as
  completed only if all three checks pass. Else close as not planned." Do not wait. NOT-CLEAR -> fix named findings.
- OPEN slice 21: Cluster 0x50. Spec 4826341f...b518b (23,633 B), M 64100b9f...dc28d (11,129 B), CLEAR #1421.
  0318 orders ONE impl (cap 150; carries #1410 f2/f3, #1421 f13) + opus review. Targets Ran 974 OK / 914 skipped 79.
- OPEN slice 22: read-heap-wires, spec 8de58555 / M 956dd35c (#1422), review #1423 NOT-CLEAR. 0318 orders correction
  (cap 40) + changed-scope rereview (cap 40). Impl only AFTER slice 21 impl CLEAR (shared cli.md/tests).
- After slices 21-22: Refnum 0x70 128, Array 0x40 37, Variant 0x53 6.
- Carried from #1355 (nit/info, no action unless the slice 19 impl changes these files): f1 :203-204 typelist._block,
  f3 tests/test_read_heap_types_cli.py:222,225 hard-coded usage exit 1.
- Ranked after slice 16 (0294 study): both heaps (rank 3, low value); wire decoding study ordered 0316.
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
0318: three chains in parallel (no shared files; graph built by json.dump from .session/mkgraph.py).
- A: poc-retry (researcher Sonnet, cap 90, writes docs/research/poc/retry/**, asset poc-retry-constant-7.vi) ->
  poc-retry-review (opus, cap 60, asset as input). Check: delivery.md <= 8 KB, review VERDICT, POC <= 6M.
- B: impl-reader-slice21 (cap 150, <= 8M) -> review-impl-slice21 (opus, cap 100, <= 3M).
- C: correct-spec-slice22 (cap 40, <= 1M) -> rereview-spec-slice22 (opus, cap 40, <= 1.2M).
- Quota at 0317 end: 7-day 65% (reset 2026-12-22 19:00). If the next record shows rate_limit stops, run one chain.

## Tried, do not repeat
- Slice 21 spec chain CLOSED (#1413, #1414, #1415, #1419, #1420, #1421 CLEAR): do not re-review or re-measure.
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
