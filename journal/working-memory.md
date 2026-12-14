# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0289 / #1289: record 0288 accepted, improved (1.53M; 7d quota 87%). Fix #1286 done (Sonnet 0.53M, 4b1f0936, spec
  b9f4209d…, meas ca400a10…); review #1287 opus 0.48M VERDICT CLEAR (low: spec :194 "as slice 12 for tag 6" analogy wrong).
- 0288 / #1285: record 0287 accepted, improved (6.82M). Measure #1280 2.76M + write #1281 0.64M, both done
  (two-session spec trial met, Policymaker #1284). Review #1282 opus 2.42M, NOT-CLEAR f1 medium, f2-f3 low, f4 nit.
- 0287 / #1279: record 0286 closed, not improved (2.98M). Measure #1275 CRASHED at its 45-turn cap (2.24M lost).
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- OPEN reader slice 13: `OF__text` rows (ninth rule) in `read-heap-values` (G2 TypeID not taken: no VCTP decoder).
  Spec `docs/research/0286-reading-slice13-spec.md` b9f4209db7717ca4…beebc7 (16,764 B), measurements ca400a10…4aad33c
  (8,137 B), spec chain CLOSED by #1287 CLEAR at 47eab01f. Impl + opus review ordered 0289. Class rule: derive context
  from heapvalues open-entry stack (:99-101) via heapnames.class_context (:1320), not slice 12 analogy.
- Later candidates: G2 TypeID types (pin pylabview 5f20e23d LVblock.py, LVdatatype.py under docs/research/poc/ first,
  #1280 Discoveries), G5 primitive names (no pinned table), both heaps in one call, pairs of commits (slice 11 G6).
  #1271 f1 (third check-prologue copy): shared helper only at a fourth.
- CLOSED reader slices 1-12 (slice 12 `read-heap-values`: #1270 770aa137, review #1271 CLEAR, 682 tests, 0285).
- Carried small findings (fold into a task only if it already changes the file): #1146 f1
  (tests/test_read_outline_under_cases.py:204,227,251); #1172 f1/f2 (tests/test_read_rsrc_compare_refusals.py:222-258,
  :32-43). #1172 f3 fixed. #1222 f1 spec-side R10 exit wording, no action.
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
- Owner: #618 declined human C1; #532 approved; #430 declined. No open requests at 0282.

## This iteration
0289: slice 13 impl + review, graph by .session/scratch/mkgraph.py (template: record 0285 impl/review bodies).
- impl-reader-slice13 (implementation/default/high, cap 150): spec T1-T9, Files :186-211 only, class rule from #1287;
  exports reports 1286, 1287. Verification: both spec pins + unittest discover -s tests.
- review-impl-slice13 (reviewer/opus/high, cap 100, blocked_by impl): pins, class rule, T1-T9, 3 probes; input
  1282 probe_names.py; exports report 1287. Same Verification.
- Check next: both done; VERDICT CLEAR -> slice 13 CLOSED, pick next slice (G2 needs pylabview pins first);
  NOT-CLEAR -> correct named findings only + changed-scope review. Impl cost vs slice 12 #1270.

## Tried, do not repeat
- Slice 13 corpus counts, fixture rows, T5/T6 values reproduced by #1282; spec CLEAR #1287: do not re-measure/re-review spec.
- Measure task with a 45-turn hard cap and no save checkpoint lost all work (#1275): keep checkpoints + cap headroom.
- Slice 12 spec decoding rules and T3-T6, T12 values reproduced exactly by #1261: do not re-review them, only changed lines.
- Slice 11 CLOSED (spec #1247/#1248, impl #1251, review #1252 CLEAR): do not re-implement or re-review.
- Slice 10 CLOSED (spec #1235, impl #1238/#1243, review #1244 CLEAR): do not re-implement, re-measure or re-review.
- Slice 9 impl A/B split cost 12.04M vs 8.03M single (#1214/#1215 vs #1196): do not split impl (#1218).
- Slices 1-10 specs, impls and reviews CLEAR: do not re-implement or re-review; no direction study for chosen slices.
- A partial report's "left" list can understate the commit: check `git diff --stat main...<commit>` (#1131, #1256).
- rate_limit stop keeps the profile cap; input_budget stop -> finishing task <= 20 turns, no rewrites.
- Verification in graph JSON: build with json.dumps; no backticks, `>`, `|`, `$` in commands; `-s tests`, never `-t .`.
- Do not check outputs with git status (worker dir not a repo); check by hash/read. Use `python3 -B`.
- Frozen dated checkers (check_*_01NN.py): pin drift expected; do not run, survey or re-pin (#932).
- Pin corrections verify the whole live map against disk (#857 f4, #861 f1).
- Reviewers write report/artifacts only; stage required reports via exports.
- Slice 12 CLOSED (spec #1265 CLEAR, impl #1270, review #1271 CLEAR): do not re-implement or re-review.
- Write the graph by ~10th call; Write with empty text blanks this file (0223).
- #754: report `commit:` fields may name an empty commit; verify by hash.
- POC delivered unsuccessful bounded 0093; no fabricated VI, corpus restart or owner wait. No session runs LabVIEW.
