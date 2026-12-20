# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0310 / #1385: record 0309 closed accepted (1.36M). Fix #1382 done (19 turns, 0.18M <= 1M met), merged c2aff615; spec
  3044bd6d...58a4 16,768 B, M unchanged 09a09c0d. Review #1383 opus (24 turns, 0.49M <= 1.2M met) VERDICT CLEAR, no findings.
- 0309 / #1381: record 0308 closed accepted (6.04M). Measure #1376 done (67 turns, 2.61M <= 3M met), write #1377 done
  (30 turns, 0.85M <= 1.8M met), sum 3.46M <= 5M met: two-session spec standard holds. Spec 2820563e...afb05 16,299 B,
  M 09a09c0d...fe74. Review #1378 opus (30 turns, 1.36M <= 3M met) NOT-CLEAR: medium f1 `## Files` misses
  tests/test_read_heap_types_cli.py:291 headings[-2]; low f2 :47 248->244 B, f3 :96 parseRSRCContentDirect wording,
  f4 :98 "other src/", f5 :72 G6 bound. All counts reproduced.
- 0308 / #1375: record 0307 accepted (4.21M). Finisher #1372 done (49 turns, 1.47M; #1368+#1372 within 5M met), merged
  3d4d63eb; no env Ran 882 OK skipped=75, env Ran 924 OK. Review #1373 opus (41 turns, 1.68M <= 3M met) VERDICT CLEAR;
  low f1 constants_cli.py:284 dead operand, f2 :296-305 C4 fewer keys, f3 CONST_LIMITS lacks "preceding" (spec-side).
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-18 (slice 18 const readings: spec 06a16782, #1368+#1372 3d4d63eb, review #1373 CLEAR, 924
  tests, 0307; low #1373 f1/f2 folded into slice 19 impl 0310).
- WAITING owner check of the binary edit (question request from #1342, 0301). Re-check #1340 `partial`: unexplained
  LVSR/RTSG/HIST. Follow-up = owner opens candidates A/B in LabVIEW (only LabVIEW can decide). No further offline
  measurement of LVSR/RTSG/HIST (do not chain measurements) unless the owner answer shows they are checked. Answer
  loads unbroken with 2 -> tell the Policymaker (POC logic edit retry); fails -> source question for those fields.
- OPEN slice 19: String 0x30 (376) + Path 0x32 (90) readings under --types (TypeDef excluded = slice 20, inner codes
  measured by #1376); files docs/research/0308-reading-slice19-{measurements,spec}.md. Spec CLOSED (#1378 NOT-CLEAR,
  fix #1382, #1383 CLEAR; spec 3044bd6d). Impl + opus review ordered 0310; suite target Ran 895 skipped 77 (947 env).
  Next after CLEAR: slice 20 TypeDef 0xF1 (spec :107, payload parser, pylabview TDObjectTypeDef) via two-session spec,
  or a direction study / wire-decoding research task. Refnum/Array/Cluster/Variant stay later.
- Carried from #1355 (nit/info, no action unless the slice 19 impl changes these files): f1 :203-204 typelist._block,
  f3 tests/test_read_heap_types_cli.py:222,225 hard-coded usage exit 1.
- Ranked after slice 16 (0294 study): both heaps (rank 3, low value), wire decoding = research task after rank 2.
  G5 needs a name source (capability). Ranks 1-2 done (slices 15-18): after slice 19 consider a new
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
0310: slice 19 implementation + opus review, one graph (bodies modelled on 0306/0307 #1368/#1373).
- impl-reader-slice19 (implementation Sonnet high, cap 150): spec 3044bd6d + M 09a09c0d pinned in Verification;
  S1-S13 + G1-G10; plus #1373 f1/f2 in tests/test_read_heap_constants_cli.py. Exports reports 1373, 1378, 1383.
- review-impl-slice19 (reviewer opus high, cap 100, blocked_by impl): pins, rules, tests, 3 probes, both suite runs.
- Owner question #1343 still pending; not waited on (poc-retry suggestion when it leaves owner_requests.open).
- Check next: impl done with Ran 895 skipped=77 / 947 env, cache_read <= 8M (slice 18 #1368+#1372 within 5M);
  review <= 3M with VERDICT. Partial impl -> finisher from its tag (rate_limit: cap 150; input_budget: cap 20).

## Tried, do not repeat
- Slice 19 spec CLOSED (#1376/#1377, #1378, fix #1382, #1383 CLEAR): do not re-review or re-correct the spec.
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
