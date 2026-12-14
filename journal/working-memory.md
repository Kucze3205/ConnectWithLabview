# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0288 / #1285: record 0287 accepted, improved (6.82M; 7d quota 86%). Measure #1280 2.76M + write #1281 0.64M, both
  done (two-session spec trial met, Policymaker #1284). Review #1282 opus 2.42M, NOT-CLEAR f1 medium, f2-f3 low, f4 nit.
- 0287 / #1279: record 0286 closed, not improved (2.98M). Measure #1275 CRASHED at its 45-turn cap (46 turns, 2.24M,
  status wip, no commit, no artifacts; 5h quota hit 100% mid-session, parked 3h). #1276, #1277 blocked by it, not run.
- 0286 / #1274: record 0285 accepted, improved. Impl #1270 done (770aa137, 682 tests); review #1271 CLEAR. Slice 12 CLOSED.
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- OPEN reader slice 13: `OF__text` rows in `read-heap-values` (G2 TypeID not taken: no VCTP decoder pinned).
  Spec `docs/research/0286-reading-slice13-spec.md` (912bb1d1…, 16,003 B), measurements (ca2e7930…, 8,001 B) on main.
  #1282 NOT-CLEAR: f1 tag 3 under class 0 also named OF__text -> restrict to ("class", 1), fix :1121 cite, T2 class-0
  case; f2 cli.py:493 "all eight"; f3 tests/heap_support.py:766-771 VALUES_LIMITS; f4 wording. Corpus counts confirmed.
  Next: review CLEAR -> one impl (cite new spec sha256, #1086, the CLEAR review) + opus review in one graph.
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
0288: small spec correction + changed-scope review ("Spec corrections are small"), graph by .session/scratch/mkgraph.py.
- spec-fix-slice13 (researcher/default/medium, cap 40): f1-f4 of #1282 only, no re-measure; inputs 1282 probe_names.py,
  exports report 1282. Verification: spec <= 25 KB, has ("class", 1) and :493, old "only under the class context" gone.
- review-spec-fix-slice13 (reviewer/opus/high, cap 40, blocked_by fix): diff vs f0f47b5d, run probe_names.py once.
- Check next: both done; fix <= 1M, review <= 1.5M; VERDICT CLEAR -> order impl + opus review with new spec sha256.

## Tried, do not repeat
- Slice 13 corpus counts, fixture rows, T5/T6 values and row/page bounds reproduced by #1282: do not re-measure.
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
