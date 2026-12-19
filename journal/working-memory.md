# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0294 / #1312: record 0293 accepted, improved (6.59M; 7d quota 19%). Impl #1308 2e7985bd (~3.8M), review #1309 opus
  53 turns 2.78M VERDICT CLEAR on 07e2a8b4: 755 tests with env, 744 run/66 skip without. Low f1 (T9 bound measured on
  standalone row, tests/test_read_link_entries_cases.py:612-628), f2 spec-side wording, f3 (linkinfo.py:86-88 blank
  lines), f4 (tests/test_read_link_entries_refusals.py:167 GOOD_BLOCK order). Policymaker #1311: direction study next.
- 0293 / #1307: record 0292 closed (1.15M). Review #1305 opus 0.65M CLEAR on spec 78281c30… / meas 149d6c29….
- 0292 / #1304: record 0291 failed (quiet time; policy rolled back to d76ccffd). Correction #1300 merged 05da118e.
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-14 (slice 14 `read-link-entries`: #1308 2e7985bd, review #1309 CLEAR, 755 tests, 0293).
- OPEN direction: study ordered 0294 (`docs/research/0294-reading-direction.md`) because 0258's ranked list ended at
  slices 5-7 and 8-14 were picked one at a time (Policymaker #1311). Next: spec chain of its `First:` slice.
  Do not repeat the study before slice 18 without a new question.
- Candidates for the study: G2 TypeID types (pylabview at @environment/pylabview/, readiness file
  @environment/pylabview-readiness.json), G5 primitive names (no pinned table), both heaps in one call, slice 14 ident
  names via LVlinkinfo.py, pairs of commits. #1271 f1 (third check-prologue copy): shared helper only at a fourth.
  Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
- Carried small findings (fold into an impl task only if it already changes the file): #1309 f1, f3, f4 (paths above);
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
- Owner: #618 declined human C1; #532 approved; #430 declined. No open requests at 0294.
- docs/**/__pycache__: none at 0294 (one-time cleanup of #1019 no longer needed).

## This iteration
0294: one task, built by .session/scratch/mkgraph0294.py (body modelled on #1150).
- reading-direction-0294 (researcher, Sonnet default, high, cap 60, target <= 2M): writes only
  docs/research/0294-reading-direction.md (<= 15 KB; headings Goal tasks today, Environment, Ranked next slices,
  a `First: ` line); runs merged lvagent commands on dev cases; records pylabview readiness status.
- Check next: done + merged, cache_read <= 2M (#1150 1.66M). Then order the two-session spec chain (measure cap 60,
  write cap 30, digest of slice 14 spec headings in Context) for the `First:` slice. If readiness is `unavailable`,
  rank-1 must not depend on pylabview. partial -> finisher from task/N, cap 30.

## Tried, do not repeat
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
