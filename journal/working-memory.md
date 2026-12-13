# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0281 / #1250: record 0280 accepted, improved (5h 62%, 7d 72%). #1247 spec done, merged dbeab82c (109 turns, 5.51M
  cache_read, Sonnet; <= 7M check met): spec 0280-reading-slice11-spec.md 22,407 B sha256 2627ffd8…d4d6, measurements
  11,767 B sha256 b617a889…c57ec. #1248 spec review (opus, 47 turns, 2.00M) VERDICT CLEAR at 956cbc68; findings 1-9
  low/info, each with one reading (T13 root is the definition; T7 separate heaps; new_refs_result+LIMITS; reuse
  heap_support leaf/node/forest :230-248).
- 0280 / #1246: #1243 finisher + #1244 review CLEAR; slice 10 CLOSED (584 tests).
- 0279 / #1242: #1238 partial (rate_limit) at 4f75741a; finish + review in one graph (Policymaker #1241).

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec (researcher,
  <= 25 KB) -> opus spec review -> ONE impl (no A/B split, #1218) + opus review in one graph. benchmark_ready false.
- OPEN reader slice 11 `read-heap-refs` (uid refs in one heap; goal "explain computation"). Spec CLEAR (#1248).
  Impl + opus review ordered 0281 (#1244 f1/f2 are spec T16/T17). Next: review CLEAR -> close slice 11, pick slice 12;
  NOT-CLEAR -> correction of named findings + changed-scope review in one graph; impl partial -> finisher start_branch.
  Later candidate: pairs from two commits of one VI (slice 10 G5); selected body decoding.
- CLOSED reader slices 1-10 (slice 10 `compare-heap-tree`: #1238+#1243, review #1244 CLEAR, 584 tests, 0279). Pins at c73a86c8.
- Carried small findings (fold into a task only if it already changes the file): #1244 f1/f2 (slice 11 T16/T17); #1146 f1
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
- Owner: #618 declined human C1; #532 approved; #430 declined. No open requests at 0279.

## This iteration
0281: two tasks, one chain (graph by .session/scratch/mkgraph.py, not committed). Nothing else ready: impl files shared.
- impl-reader-slice11 (implementation/default/high, 150 turns): spec ## Files closed list, T1..T17, #1248 readings,
  both suite runs (no-env/env), T13 time+memory. Verification: both spec pins + unittest discover -s tests.
- review-reader-slice11 (reviewer/opus/high, 100, blocked_by): pins, own probes (input 1248-probe_refs.py), VERDICT.
- Check next: impl done <= ~8M cache_read (slice 8 #1196 8.03M); review VERDICT <= 4M.

## Tried, do not repeat
- Slice 11 spec CLOSED (#1247, review #1248 CLEAR): do not re-spec or re-review the spec.
- Slice 10 CLOSED (spec #1235, impl #1238/#1243, review #1244 CLEAR): do not re-implement, re-measure or re-review.
- Slice 9 impl A/B split cost 12.04M vs 8.03M single (#1214/#1215 vs #1196): do not split impl (#1218).
- Slices 1-10 specs, impls and reviews CLEAR: do not re-implement or re-review; no direction study for chosen slices.
- A partial report's "left" list can understate the commit: check `git diff --stat main...<commit>` (#1131).
- rate_limit stop keeps the profile cap; input_budget stop -> finishing task <= 20 turns, no rewrites.
- Verification in graph JSON: build with json.dumps; no backticks, `>`, `|`, `$` in commands; `-s tests`, never `-t .`.
- Do not check outputs with git status (worker dir not a repo); check by hash/read. Use `python3 -B`.
- Frozen dated checkers (check_*_01NN.py): pin drift expected; do not run, survey or re-pin (#932).
- Pin corrections verify the whole live map against disk (#857 f4, #861 f1).
- Reviewers write report/artifacts only; stage required reports via exports.
- Write the graph by ~10th call; Write with empty text blanks this file (0223).
- #754: report `commit:` fields may name an empty commit; verify by hash.
- POC delivered unsuccessful bounded 0093; no fabricated VI, corpus restart or owner wait. No session runs LabVIEW.
