# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0299 / #1334: record 0298 accepted (8.20M). Measure #1330 done (62 turns, 2.95M, 8bc3141b; join decided IN scope,
  DTHP rule top[shift+N-1]). Write #1331 done (46 turns, 1.15M, ebf8551c; spec 24,957 B sha256 cf8d7b90...b588, M
  3039a930...3c13c3). Review #1332 opus (61 turns, 3.17M) VERDICT CLEAR; f1-f6 low, f7-f9 info. Checks: measure <= 3M
  met, write <= 1.8M met, sum 4.10M <= 5M met; review 3.17M > 3M target (missed by 0.17M).
- 0298 / #1329: record 0297 accepted (5.55M). Impl #1326 done (58 turns, 2.32M, ad189d77 merged; 780 tests env /
  765 run + 68 skip no-env; #1322 f1-f5, #1309 f1/f3/f4 applied). Review #1327 opus done (56 turns, 2.62M) VERDICT
  CLEAR at 52c20b43; f1 low (linkinfo.py:100 one blank line short), f2 info (cases.py:638 name says 4500), f3 info.
  Policymaker #1324: no orders. Checks met: impl <= 3.5M, review <= 3M.
- 0297 / #1325: record 0296 accepted (3.53M). Write #1321 done (23 turns, 0.68M, e748ccd7; spec 23,386 B sha256
  41f3c76b...8dd7). Review #1322 opus done (53 turns, 2.06M) VERDICT CLEAR at main 0e45b235; low f1-f5 fold into
  impl, f6-f7 info. Two-session spec sum 2.47M + 0.68M = 3.15M (<= 5M target met; write <= 1.8M met).
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-15 (slice 15 ident labels: spec 41f3c76b, #1326 ad189d77, review #1327 CLEAR, 780 tests, 0297).
- OPEN slice 16 `read-type-list` (G2 TypeID, 0294 rank 2): spec cf8d7b90 + M 3039a930 CLEAR (#1332, join in
  scope). 0299 orders ONE impl + opus review. Next: review CLEAR -> close slice 16, pick slice 17 from spec `## Gaps`
  :132 (heap-row `type` field in read-heap-values, or payload decoding); NOT-CLEAR -> correction + changed-scope
  review (caps 40); impl partial -> resume from its task branch, do not redo.
- Ranked after slice 16 (0294 study): both heaps (rank 3, low value), wire decoding = research task after rank 2.
  G5 needs a name source (capability). Do not repeat the study before slice 18 without a new question.
  #1271 f1 (third check-prologue copy): shared helper only at a fourth. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
- Carried small findings (fold into an impl task only if it already changes the file): #1327 f1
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
- Owner: #618 declined human C1; #532 approved; #430 declined. No open requests at 0295.
- docs/**/__pycache__: none at 0294 (one-time cleanup of #1019 no longer needed).

## This iteration
0299: two chained tasks, bodies adapted from #1326/#1327 (graph built with json.dumps; spec pins re-hashed on disk).
- impl-reader-slice16 (implementation, high, cap 150): the 14 files of spec `## Files` :121-130; T1-T15; #1332 f3-f7,
  f9 folded (f6 = one cli.md line on DTHP version >= 8.0.0.1). Inputs 1330 actor-core-vctp.tsv, td_full_type.json,
  1332 corpus.json; report #1332 exported. Carried #1327 f1/f2 NOT folded (linkinfo.py and cases.py not in Files).
- review-impl-slice16 (reviewer opus, cap 100, after impl): pins, probes Actor Core --typeid 1/134/135, VERDICT.
- Check next: impl <= 3.5M and done with both run counts; review <= 3M with VERDICT.

## Tried, do not repeat
- Slice 16 spec CLOSED (measure #1330, write #1331, review #1332 CLEAR): do not re-measure or re-review the spec.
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
