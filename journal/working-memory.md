# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0284 / #1263: record 0283 accepted, improved (5h 34%, 7d 78%). Finisher #1260 done, no edits, merged a2c08b51
  (13 turns, 0.19M). Review #1261 opus NOT-CLEAR (84 turns, 3.59M): medium T13 :107/:75 (method gives 1,034, not
  1,039); low :97-100 [env]->[fix], :79 margin 6,000 vs est. 6,010, :36/:66 `ref`, :114 Files entry. Artifacts 03-findings.md, t13*.txt.
- 0283 / #1259: record 0282 closed, not improved. Spec #1256 partial at turn cap (91/90, 7.56M cache_read); report
  says spec unwritten, but commit f3d500a8 holds spec (23,584 B, sha 7dacf33e…94ce, all headings, T1-T14, G1-G10,
  cmd `read-heap-values`) + measurements (10,420 B, M§1-M§10). Review #1257 blocked (producer partial).
- 0282 / #1255: record 0281 accepted, improved (5h 89%, 7d 74%). #1251 impl 7d159e3c + #1252 opus review VERDICT CLEAR
  (623 tests; no-env 61 skipped). f1 low spec-side: tests/test_compare_heap_cli.py:143 command list not in spec ## Files;
  f2/f3 info. Policymaker #1254: slice 12 = G5 body decoding (slice 11 spec :132, :135).

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec (researcher,
  <= 25 KB) -> opus spec review -> ONE impl (no A/B split, #1218) + opus review in one graph. benchmark_ready false.
- OPEN reader slice 12 `read-heap-values` (8 body kinds: bounds, termBounds, typeDesc, parmIndex, primIndex,
  primResID, ddoUID, ConstValue; slice 11 G5). Files docs/research/0282-reading-slice12-{spec,measurements}.md on
  main (a2c08b51). Review #1261 NOT-CLEAR; correction + changed-scope review ordered 0284. Next: CLEAR -> one impl
  (spec ## Files, cite spec sha) + opus review; NOT-CLEAR again -> correct only the named finding.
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
0284: two tasks, one chain (graph by .session/scratch/mkgraph.py, not committed). Impl files untouched.
- fix-spec-slice12 (researcher/default/medium, 40 turns, inputs 1261 03-findings.md, t13.txt, t13-all.txt,
  00-integrity.md; exports report 1261): targeted Edits for the 1 medium + 4 low findings; Verification sizes+headings.
- review-fix-slice12 (reviewer/opus/high, 40, blocked_by): pins, `git diff a2c08b51` of spec, rerun only T13 probe,
  check :79/T10 bounds, VERDICT.
- Check next: correction done <= 1.5M cache_read, merged; review VERDICT <= 2.5M. Policymaker #1228 note: next new
  spec task uses Turn cap 110 (slice 12 spec ended partial at 90).

## Tried, do not repeat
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
- Write the graph by ~10th call; Write with empty text blanks this file (0223).
- #754: report `commit:` fields may name an empty commit; verify by hash.
- POC delivered unsuccessful bounded 0093; no fabricated VI, corpus restart or owner wait. No session runs LabVIEW.
