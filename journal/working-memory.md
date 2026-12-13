# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0280 / #1246: record 0279 accepted, improved (5h 35%, 7d 70%). #1243 finisher done, merged 73b9b850 (71 turns, 4.73M
  cache_read, Sonnet): 584 tests, 60 skip no-env / 0 skip env; src unchanged. #1244 review (opus, 63 turns, 3.81M)
  VERDICT CLEAR at 96c69aba: f1 low tests/test_compare_heap_cli.py:302 `>= 2400` -> assertEqual 2445; f2 low cli.md:495
  per-side names.unnamed_entries undocumented; f3/f4 info. Slice 10 CLOSED.
- 0279 / #1242: #1238 partial (rate_limit) at 4f75741a; finish + review in one graph (Policymaker #1241).
- 0278 / #1237: #1235 spec review CLEAR; spec 0274-reading-slice10-spec.md sha256 59c79819…62bf.

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec (researcher,
  <= 25 KB) -> opus spec review -> ONE impl (no A/B split, #1218) + opus review in one graph. benchmark_ready false.
- OPEN reader slice 11: uid reference resolution in one heap (goal "explain computation"; slice 9 G4, slice 10 G2/G5).
  Spec + opus review ordered in ONE graph 0280 (paths fixed: docs/research/0280-reading-slice11-{spec,measurements}.md).
  Next: CLEAR -> one impl (default) + opus review in one graph, citing spec sha256 from the review, carrying #1244 f1/f2.
  NOT-CLEAR -> correction of named findings (40 turns) + changed-scope review (40). Spec partial -> resume start_branch.
  Later candidate: pairs from two commits of one VI (slice 10 G5); selected body decoding.
- CLOSED reader slices 1-10 (slice 10 `compare-heap-tree`: #1238+#1243, review #1244 CLEAR, 584 tests, 0279). Pins at c73a86c8.
- Carried small findings (fold into a task only if it already changes the file): #1244 f1/f2 (in slice 11 spec); #1146 f1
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
0280: two tasks, one chain (graph by .session/scratch/mkgraph.py, not committed). Nothing else ready: impl files shared.
- spec-slice11 (researcher/default/high, 90 turns): uid-reference rule from LVheap.py + corpus, checked on owner fixtures
  against authoring.md; interface `read-heap-refs`-like; coverage counts by second method; cost at slice 9 cap; T1..Tn;
  carried #1244 f1/f2. Verification: spec <= 25,600 B, measurements <= 12,800 B, five headings.
- review-spec-slice11 (reviewer/opus/high, 100 turns, blocked_by): own probe on 2 fixtures, pins both sha256 + main
  commit, VERDICT line. Same Verification.
- Check next: spec done, <= 7M cache_read (Policymaker #1228); review VERDICT, <= 3.5M.

## Tried, do not repeat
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
