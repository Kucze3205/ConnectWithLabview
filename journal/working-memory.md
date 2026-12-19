# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0292 / #1304: record 0291 status failed (quiet time; policy rolled back to d76ccffd). Correction #1300 merged
  05da118e (spec 19,862 B 78281c30…, meas 9,281 B 149d6c29…, checked on main); review #1301 crashed, 0 turns.
- 0291 / #1299: record 0290 accepted, improved (6.74M; 7d quota 92%, resets 2026-12-15T19:00). Slice 14 measure #1294,
  write #1295 done; review #1296 opus 2.45M NOT-CLEAR on spec b5ea6786 / meas d8f82fd9 at 8f631405 (f1 high, f2-f5 med, f6-f8 low).
- 0290 / #1293: record 0289 accepted, improved (5.93M). Impl #1290 done (c87239cf, 691 tests); review #1291 CLEAR.
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- OPEN reader slice 14: linker records (LIvi/LIfp/LIbd entries: ident + PTH0 path) for goal task "project
  dependencies / typedef change effects" (goal.md:27); slices 5/8 only byte-scan strings. Files
  docs/research/0290-reading-slice14-{measurements,spec}.md. Source: pylavi data_types.py Path (PTH0) in env.
  #1296 NOT-CLEAR -> 0291 correction #1300 merged; changed-scope review re-ordered 0292 (#1301 never ran). After CLEAR: ONE impl (Sonnet, cap 150) + opus review;
  carry #1291 f1 and the four no-such-command list tests (incl. tests/test_read_heap_values_cli.py:138-139).
- Later candidates: G2 TypeID types (pylabview now prepared at @environment/pylabview/, check
  @environment/pylabview-readiness.json; LVlinkinfo.py can name slice 14 idents), G5 primitive names (no pinned table), both heaps in one call, pairs of commits.
  #1271 f1 (third check-prologue copy): shared helper only at a fourth. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
- CLOSED reader slices 1-13 (slice 13 `OF__text`: #1290 c87239cf, review #1291 CLEAR, 691 tests, 0289).
- Carried to slice 14 impl: #1291 f1 tests/test_read_heap_values_cases.py:542 use hs.node(52,...) (in spec Files).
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
0292: one task, copy of #1301's body (sessions/1301/task.md) with the #1300 pins; built by .session/scratch/mkgraph.py.
- review-spec-fix-slice14 (reviewer opus high, cap 40; inputs 1296-findings.md, 1296-rowsize.py; exports reports
  1296, 1300; diff vs 8f631405). No impl in this graph: an edge cannot wait on a CLEAR verdict.
- Check next: review done, <= 1M cache_read, last line VERDICT. CLEAR -> one impl (Sonnet, cap 150) + opus review
  in one graph, citing spec 78281c30… and this review. NOT-CLEAR -> correct only the named lines + changed-scope review.

## Tried, do not repeat
- Slice 14 corpus counts and decoding rules reproduced by #1296 (probe.py): do not re-measure or re-review them.
- Slice 13 CLOSED (spec #1287 CLEAR, impl #1290, review #1291 CLEAR): do not re-implement, re-measure or re-review.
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
