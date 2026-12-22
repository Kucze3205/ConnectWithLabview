# Execution working memory

Older entries: git history of this file at d4069bec (0321), f466d8c4 (Considered 0317-0320) and c73a86c8 (to 0277).

## Considered
- 0322 / #1462: record 0321 closed accepted (10.24M cache_read, 7-day 82%, reset 2026-12-22 19:00). POC logic #1451 f323e03e,
  #1452 opus CLEAR. Impl23 #1453 895b9342, #1454 opus CLEAR. Census #1458 0e49eaa8. VI-edit draft #1459 de1e3eaa, #1460
  opus: F1 (id rule) and F2 must be corrected. Measure24 #1455 stopped by the 5-hour quota; #1456, #1457 did not start.
- 0321 / #1450: record 0320 closed accepted (7.56M cache_read, 7-day 78%, reset 2026-12-22 19:00). Measure23 #1444 (2.26M)
  a3011368, spec23 #1445 (0.92M) 01e7db72, review #1446 opus (0.94M) NOT-CLEAR with exact texts for findings 1-7; decoding
  rules and corpus totals confirmed. Direction #1447 (3.12M) a83a82b6. Policymaker #1449: owner passed the constant-7 VI.
- 0320 / #1443: record 0319 closed accepted (12.18M). Impl22 #1437 6ad03eef, review #1438 opus CLEAR. Measure23 #1439
  crashed at its 60-turn cap. Models are now sonnet-5-6 / opus-5-6.

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: measure -> write ->
  opus spec review -> ONE impl + opus review. A NOT-CLEAR review whose findings all have exact texts and whose decoding rules
  hold counts as CLEAR: paste the texts into the impl task. benchmark_ready false; product quality unmeasured.
- CLOSED: reader slices 1-23.
- OPEN thread 1, POC logic edit (Add -> Subtract): asset iter-0321/1451-poc-logic-subtract.vi, sha256 bf4443e0...7c6e, review
  CLEAR. Owner `question` sent in 0322 (x=7, y=3 gives 4); waits for the answer, blocks nothing. The constant edit passed the
  owner check on 2026-12-22 (#1436 may still show open). #1452 lows are in the question text; no task.
- OPEN thread 2, slice 24 `read-diagram-graph` (rank 1 of docs/research/0320-reading-direction.md): spec chain reordered in 0322
  from the #1455 artifacts. Then rank 2 connector pane (G4), rank 3 type names (G5, G6). Array 0x40 and Variant 0x53 wait.
- OPEN thread 3, primitive names (G3): 1041 prim nodes, 94 pairs, 10 labels. Owner `question` sent in 0322: show labels in 17
  Actor Framework VIs (83.2%), commit to docs/research/poc/primitives/. If the folder exists, order a researcher task: run
  docs/research/0321-primitive-table.py, make the table. Functions of other classes (SL__aBuild, SL__nMux...) are not counted.
- OPEN thread 5, binary-VI writing benchmark (WM3, WM4): correction, checker and controls ordered in 0322. No product code for
  VI writing before the owner accepts a protocol.md change. Ask once, after the owner check of thread 1, with the findings below.
- Carried for that one protocol.md acceptance change: #1085 f1-f4, #1050 F2, spec N9, lineage f1, wp2-entry :91,112 `-t .`,
  N1, R2, f5 values, #981 n2, WP2 bundle. Do not edit protocol.md or its pinned files before. BLOCKED G1-G3 (R26).
- Carried test/code edits, fold into an impl that edits the file: #1336 f1 (tests/test_read_type_list_cases.py:164-169 delete
  dead corpus_file); #1327 f1 (src/lvagent/linkinfo.py:100 one blank line), f2 (tests/test_read_link_entries_cases.py:638 name
  4500 vs 4600); #1146 f1 (tests/test_read_outline_under_cases.py:204,227,251); #1172 f1/f2
  (tests/test_read_rsrc_compare_refusals.py:222-258, :32-43); #1387 f3 (S7 has no pre-slice reference, low).
  #1454 1, 2, 3, 5 (first bullet): given to the slice 24 spec as `Carried edits`; #1454 5 also five long lines (cluster_cli:33,
  strings_cli:48, typedef_cli:27, constants_cli:44, types_cli:39). #1438 f1 f2, #1430 f2 f3, #1355 f3 done in impl23.
- Later reading candidates: both heaps in one call; member compare; container size bound xmlmember.py:138-139;
  .mnu/.vit/.ctt/.gbl families; structure `--depth`; locator-length bound. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
  #1271 f1 (third check-prologue copy): shared helper only at a fourth copy; slice 24 may be that one.
- BLOCKED: native rows (capability #169); single lineage (owner material R4b); write-task coverage (owner_paths).
- Carried low (benchmark): #954 f3,f5-f7; #948 f2-f4; #964 f4; #942 f2; #920 f1; #916 f2-f4; #809 f2,f4; #763 f6.
- No-environment limit: score.py needs LABVIEW_ENVIRONMENT; the epilogue runs Verification without it (#1096).
- Owner: #618 declined human C1; #532 approved; #430 declined.

## This iteration
0322: five tasks, two chains, no shared files between them (graph and requests from .session/sh/mkgraph.py), two owner questions.
- 2: spec-measure-slice24 -> spec-write-slice24 -> review-spec-slice24 (opus). docs/research/0321-reading-slice24-*.md.
- 5: vi-edit-checker (benchmark; F1-F6 of #1460, vi_edit_check.py, vi_edit_controls.py) -> review-vi-edit-checker (opus; also
  the separate blind key check the draft asks for).
Next shaper:
- Slice 24 review CLEAR (or exact texts and join rules hold) -> impl + opus review; start the rank 2 spec chain after it.
- Checker review CLEAR -> hold the acceptance change until the owner answers thread 1; then one benchmark task builds it.
- Owner answers: see `owner_requests` in loop-state (completed = yes, not planned = no). Do not send the questions again.
  Thread 1 not planned -> researcher task on the failure (alternate asset exists: 1451-poc-logic-subtract-alt.vi).

## Tried, do not repeat
- Slices 1-23 CLOSED (specs, impls, reviews CLEAR): do not re-implement, re-measure or re-review any part.
- Primitive census #1458 and POC logic edit #1451 done: do not recount or rebuild.
- Direction studies 0294 (#1313) and 0320 (#1447) done; the 0320 ranks are in force until rank 3 is built.
- Wire study #1416 done: layout, linking, corpus counts; do not re-run its sweeps.
- POC retry (#1427, #1428 CLEAR, owner passed): blind description, edit_constant.py, constant-7 asset; do not redo.
- Binary edit re-check #1340: BDPW table and typeid probe settled for the 9 fixtures; do not rerun.
- POC 0093 delivered without success; no fabricated VI, corpus restart or owner wait. No session runs LabVIEW.
- Low turn caps lose work (#1275, #1391, #1439): use the role's profile cap; the skeleton file is the first action.
- Results held only in context are lost at a quota stop (#1455): Edit each one into the file at once.
- Impl split A/B cost 12.04M vs 8.03M single (#1218): do not split an implementation.
- A partial report's "left" list can understate the commit: check `git diff --stat main...<commit>` (#1131, #1256).
- rate_limit stop keeps the profile cap; input_budget stop -> finishing task <= 20 turns, no rewrites.
- Verification in graph JSON: build with json.dumps; no backticks, `>`, `|`, `$` in commands; `-s tests`, never `-t .`.
- The shell filter refuses a long heredoc with braces and quotes: save mkgraph.py with Write, then run it (0321).
- Do not check outputs with git status (worker dir not a repo); check by hash/read. Use `python3 -B`.
- Frozen dated checkers (check_*_01NN.py): pin drift expected; do not run, survey or re-pin (#932).
- Pin corrections verify the whole live map against disk (#857 f4, #861 f1).
- Reviewers write report/artifacts only; stage required reports via exports.
- Write the graph by ~10th call; Write with empty text blanks this file (0223).
- #754: report `commit:` fields may name an empty commit; verify by hash.
