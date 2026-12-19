# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0295 / #1315: record 0294 accepted, improved (3.52M incl. shaper; 7d quota 21%). Study #1313 wrote
  docs/research/0294-reading-direction.md (10,360 B): pylabview ready (5f20e23d); rank 1 linker ident labels
  (`First:` line 40), rank 2 G2 TypeID VCTP list + join, rank 3 both heaps; G5 not ranked (no name source); wires
  (OF__compressedWireTable) undecodable from pinned source -> research task after rank 2. Dev corpus has no VI pair.
- 0294 / #1312: record 0293 accepted (6.59M). Impl #1308 2e7985bd, review #1309 opus CLEAR, low f1-f4.
- 0293 / #1307: record 0292 closed (1.15M). Review #1305 opus 0.65M CLEAR on spec 78281c30… / meas 149d6c29….
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-14 (slice 14 `read-link-entries`: #1308 2e7985bd, review #1309 CLEAR, 755 tests, 0293).
- OPEN slice 15 linker ident labels (study 0294 rank 1): spec chain ordered 0295 (measure, write, opus review).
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
0295: three tasks, built by .session/scratch/mkgraph0295.py (bodies modelled on #1294-#1296; digest 2,990 B).
- spec-measure-slice15 (researcher, high, cap 60): only docs/research/0295-reading-slice15-measurements.md (<= 12 KB,
  `## Design facts`): ident -> class table from LVlinkinfo.py newLinkObject, conditional idents, corpus coverage.
- spec-write-slice15 (researcher, cap 30, after measure): docs/research/0295-reading-slice15-spec.md (<= 25 KB).
- review-spec-slice15 (reviewer opus, cap 100, after write): pins both sha256, VERDICT.
- Check next: measure <= 3M, write <= 1.8M, sum <= 5M, both done; review <= 3M. partial -> finisher from task/N.
  If readiness `unavailable` -> measure reports blocked; then order rank 3 or reconsider.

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
