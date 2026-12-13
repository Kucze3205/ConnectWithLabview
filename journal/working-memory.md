# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0279 / #1242: record 0278 closed, not improved (5h 100%, 7d 67% at end). #1238 slice 10 impl `partial`, cause rate_limit,
  commit 4f75741a (tag iter/0278/1238): `git diff --stat main...4f75741a` = cli.py, heapcompare.py (+516), heapread.py,
  xmlread.py, tests/heap_support.py (+77), tests/test_read_refs_cases.py (2 lines). Missing: 3 test files, cli.md, T18,
  suite runs. #1239 review never started (blocked). Policymaker #1241: finish + review in one graph, profile cap.
- 0278 / #1237: record 0277 accepted. #1234 correction merged 9a934199; #1235 review CLEAR at 21463dda.
  Spec 0274-reading-slice10-spec.md 24,773 B sha256 59c79819739b3167cc7cf1f3846d9e6cc4860892d238117e8d2813e1682962bf;
  measurements 32,260 B sha256 317b5d69eb8e33807a04dad7dbd3e1066df289a2e62f6feaadc9d93975e5063e. Spec chain CLOSED.
- 0277 / #1233: #1230 correction + #1231 review NOT-CLEAR (A MED T14 size_spec -> "size_spec 6 on both sides").

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec (researcher,
  <= 25 KB) -> opus spec review -> ONE impl (no A/B split, #1218) + opus review in one graph. benchmark_ready false.
- OPEN reader slice 10 `compare-heap-tree` (for "explain a diagram difference"; slice 9 G9): impl partial on task/1238,
  finishing ordered 0279. Next: review CLEAR -> slice 10 CLOSED, choose slice 11 by goal task (spec G5 :132: pairs from
  two commits of one VI in corpus checkouts, then uid references + selected body decoding -> "explain computation").
  NOT-CLEAR -> correct named findings on main + changed-scope review in one graph. Finisher partial again -> inspect
  branch with git diff --stat, order finishing only the missing pieces.
- CLOSED reader slices 1-9 (last: slice 9 `read-heap-tree`, review #1222 CLEAR, 551 tests, 0274). Pins and history at c73a86c8.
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
- Owner: #618 declined human C1; #532 approved; #430 declined. No open requests at 0279.

## This iteration
0279: two tasks, one chain (graph by .session/scratch/mkgraph.py, not committed). Nothing else ready (shared files).
- finish-reader-slice10 (implementation/default/high, 150 turns, start_branch task/1238; exports reports 1226, 1235,
  1238): names what is done, writes the 3 test files T1-T18, cli.md section, T18 time/memory, env/no-env runs; targeted
  Edits only. Verification: both spec pins + `python3 -B -m unittest discover -s tests`.
- review-reader-slice10 (reviewer/opus/high, 100 turns, blocked_by; same exports): tree pins, rules + T1-T18 vs code,
  4 own probes (owner pairs 2/21 rows by own difflib, hash refusal 0 parses, limit/paging, slice 1-9 byte identity),
  both suite runs. VERDICT line. Same Verification.
- Check next: finisher status + test counts, cache_read <= 8M combined with #1238; review VERDICT, <= 3.5M.

## Tried, do not repeat
- #1238 wrote slice 10 product code (4f75741a): do not re-implement; finish on task/1238 only.
- Slice 10 spec chain CLOSED by #1235 (spec 59c79819): do not re-correct, re-measure or re-review the spec.
- Slice 9 impl A/B split cost 12.04M vs 8.03M single (#1214/#1215 vs #1196): do not split impl (#1218).
- Slices 1-9 specs, impls and reviews CLEAR: do not re-implement or re-review; no direction study for chosen slices.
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
