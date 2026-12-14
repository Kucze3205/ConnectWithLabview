# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0283 / #1259: record 0282 closed, not improved. Spec #1256 partial at turn cap (91/90, 7.56M cache_read); report
  says spec unwritten, but commit f3d500a8 holds spec (23,584 B, sha 7dacf33e…94ce, all headings, T1-T14, G1-G10,
  cmd `read-heap-values`) + measurements (10,420 B, M§1-M§10). Review #1257 blocked (producer partial).
- 0282 / #1255: record 0281 accepted, improved (5h 89%, 7d 74%). #1251 impl 7d159e3c + #1252 opus review VERDICT CLEAR
  (623 tests; no-env 61 skipped). f1 low spec-side: tests/test_compare_heap_cli.py:143 command list not in spec ## Files;
  f2/f3 info. Policymaker #1254: slice 12 = G5 body decoding (slice 11 spec :132, :135).
- 0281 / #1250: #1247 spec done dbeab82c (109 turns, 5.51M); #1248 spec review CLEAR.

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec (researcher,
  <= 25 KB) -> opus spec review -> ONE impl (no A/B split, #1218) + opus review in one graph. benchmark_ready false.
- OPEN reader slice 12 `read-heap-values` (8 body kinds: bounds, termBounds, typeDesc, parmIndex, primIndex,
  primResID, ddoUID, ConstValue; slice 11 G5). Files docs/research/0282-reading-slice12-{spec,measurements}.md on
  task/1256; finisher + opus review ordered 0283. Next: CLEAR -> one impl (spec ## Files) + opus review;
  NOT-CLEAR -> correction of named findings + changed-scope review (turn cap 40 each); finisher partial -> inspect branch.
  Later candidates: G4 both heaps in one call; G6 pairs of commits.
- CLOSED reader slices 1-11 (slice 11 `read-heap-refs`: #1251 7d159e3c, review #1252 CLEAR, 623 tests, 0281).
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
0283: two tasks, one chain (graph by .session/scratch/mkgraph.py, not committed). Impl files untouched.
- finish-spec-slice12 (researcher/default/medium, 30 turns, start_branch task/1256, exports report 1256): check T-values
  vs M§n, one Grep for command-list tests, targeted Edits only, no re-measure; Verification sizes+headings.
- review-spec-slice12 (reviewer/opus/high, 100, blocked_by): pins, own decoding of the 8 rules on 2 fixtures, one
  coverage count, VERDICT. #1256 prototype raw output was not saved; review reproduces.
- Check next: finisher done <= 1.5M cache_read and merged; review VERDICT <= 4M. Policymaker #1228 check: spec at 90
  turns ended partial (7.56M) -> next spec task uses Turn cap 110.

## Tried, do not repeat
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
- Write the graph by ~10th call; Write with empty text blanks this file (0223).
- #754: report `commit:` fields may name an empty commit; verify by hash.
- POC delivered unsuccessful bounded 0093; no fabricated VI, corpus restart or owner wait. No session runs LabVIEW.
