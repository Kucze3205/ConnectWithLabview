# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0296 / #1320: record 0295 closed (3.30M). Measure #1316 partial at turn cap (61/60, 2.47M, commit fa4c8025, tag
  iter/0295/1316), but the saved measurements file is complete (12,025 B, all six sections incl. `## Design facts`;
  read at the tag); its report "pending" line is stale. #1317/#1318 never ran (blocked by #1316).
  Findings: 123 idents/113 classes in newLinkObject (LVlinkinfo.py:4235-4469), 9 conditional on list_ident=header_ident;
  corpus 2,444/2,526 rows labelled, TCPI (82 rows, BDHP) unknown to pylabview; proposes no block-summary label.
- 0295 / #1315: study #1313 (docs/research/0294-reading-direction.md): rank 1 ident labels, rank 2 G2 TypeID VCTP,
  rank 3 both heaps; pylabview ready (5f20e23d). Ordered slice 15 spec chain (#1316-#1318).
- 0294 / #1312: record 0293 accepted (6.59M). Impl #1308 2e7985bd, review #1309 opus CLEAR, low f1-f4.
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-14 (slice 14 `read-link-entries`: #1308 2e7985bd, review #1309 CLEAR, 755 tests, 0293).
- OPEN slice 15 linker ident labels (study 0294 rank 1): measure done in effect (#1316 file complete); 0296 orders
  write (start_branch task/1316) + opus review.
  Next after it: CLEAR -> one impl + opus review; NOT-CLEAR -> correction + changed-scope review.
- Ranked after slice 15 (0294 study): G2 TypeID VCTP list + join (rank 2, 5-6 sessions; typeid->VCTP index is an
  assumption to measure first), both heaps (rank 3, low value), wire decoding = research task after rank 2.
  G5 needs a name source (capability). Do not repeat the study before slice 18 without a new question.
  #1271 f1 (third check-prologue copy): shared helper only at a fourth. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
- Carried small findings (fold into an impl task only if it already changes the file): #1309 f1, f3, f4 (in the
  slice 15 spec Files by order; tests/test_read_link_entries_cases.py:612-628, linkinfo.py:86-88, _refusals.py:167);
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
0296: two tasks, built by .session/scratch/mkgraph0296.py from the 0295 bodies (#1317, #1318) + resume note.
- spec-write-slice15 (researcher, high, cap 30, start_branch task/1316, inputs 1316 ident_table.json,
  table_compact.txt, coverage.tsv): docs/research/0295-reading-slice15-spec.md (<= 25 KB). No re-measure.
- review-spec-slice15 (reviewer opus, cap 100, after write): pins both sha256, VERDICT.
- Check next: write <= 1.8M and done; measure+write sum (2.47M + write) <= 5M; review <= 3M.
  CLEAR -> one impl + opus review; NOT-CLEAR -> correction + changed-scope review. write partial -> finisher.
- Lesson: measure #1316 ran out of turns at 60 with file saved but no report update; cap held the cost (2.47M).

## Tried, do not repeat
- Direction study 0294 done (#1313): do not repeat before slice 18 without a new question.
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
