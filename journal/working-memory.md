# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0314 / #1403: record 0313 closed accepted (1.81M). Fix #1400 done (34 turns, 0.64M <= 1M met), merged 0fbd7f5b;
  spec d825f590...e0c2 17,284 B, M unchanged. Review #1401 opus (27 turns, 0.61M <= 1.2M met) VERDICT NOT-CLEAR:
  medium f1 spec:46 bound double-counts (printed = 7,915/4,315/2,795 B, ~8 KB, not ~15 KB), T9 16 KB too loose
  (object ~7,040 B -> 8 KB); low f2 compact 6,608-6,616 not 6,674. All other changed lines checked correct.
- 0313 / #1399: record 0312 closed accepted (5.40M). Write redo #1396 done (35/45 turns, 0.95M <= 1.8M met; measure+write
  3.21M <= 5M met), merged 6ae0eac9; spec c15a709b...efd 16,481 B. Review #1397 opus (73 turns, 3.79M > 3M missed)
  VERDICT NOT-CLEAR: medium f1 CONST_LIMITS copies missing in ## Files, f2 cost bound ~8 KB not 3 KB; low f3-f7; state split 48/24.
- 0312 / #1395: record 0311 closed accepted (4.22M). Measure #1390 done (60/60 turns, 2.26M <= 3M met), merged b2b9b1cf;
  measurements 9,612 B sha256 8d2e0870...f153, 7 headings, `## Design facts` last. Write #1391 CRASHED at 31/30
  (1.18M, no branch, nothing saved). Review #1392 blocked (producer crashed). Policymaker #1394 raised write cap to 45.
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 45) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-19 (slice 19 String/Path readings: spec 3044bd6d, impl #1386 eeae55c6, review #1387 CLEAR,
  947 tests, 0310). Carried low #1387 f1 (heapvalues.py:241 `components.append(item)`), f3 (S7 pre-slice reference).
- WAITING owner check of the binary edit (question request from #1342, 0301). Re-check #1340 `partial`: unexplained
  LVSR/RTSG/HIST. Follow-up = owner opens candidates A/B in LabVIEW (only LabVIEW can decide). No further offline
  measurement of LVSR/RTSG/HIST (do not chain measurements) unless the owner answer shows they are checked. Answer
  loads unbroken with 2 -> tell the Policymaker (POC logic edit retry); fails -> source question for those fields.
- OPEN slice 20: TypeDef 0xF1 (107 rows, 72 files) under --types via the TypeDef payload (pylabview TDObjectTypeDef
  :1829-1884). Files docs/research/0311-reading-slice20-{measurements,spec}.md; M 8d2e0870 (unchanged), spec d825f590
  NOT-CLEAR (#1401, cost bound only). Bound fix + changed-scope review ordered 0314. Next: CLEAR -> one impl (Sonnet, cap 150) + opus
  review, citing the new spec sha256, #1086 and the CLEAR review; fold #1387 f1 if heapvalues.py changes; #1397 notes:
  E4 (constants_cases.py:269, 850 B/row) unchecked on the largest page, M:23/M:58 wording errata (spec-side, no action).
  NOT-CLEAR again -> correct only named lines. After slice 20: Refnum 128, Array 37, Cluster 23, Variant 6, or a
  direction study / wire-decoding research task.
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
0314: slice 20 spec bound fix + changed-scope review (bodies modelled on 0313 #1400/#1401).
- spec-boundfix-slice20 (researcher Sonnet medium, cap 30): #1401 f1 (spec:46 ~8 KB, T9 printed 8 KB) + f2; M unchanged.
- spec-boundfix-review-slice20 (reviewer opus high, cap 30, blocked_by fix): changed lines only, pins both sha256.
- Owner question #1343 still pending; not waited on (poc-retry suggestion when it leaves owner_requests.open).
- Check next: fix done <= 0.6M; review <= 0.8M with VERDICT. CLEAR -> order the slice 20 impl + opus review.
  NOT-CLEAR a third time on the cost bound -> let the impl task own the T9 threshold (fold the finding into its acceptance).

## Tried, do not repeat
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
