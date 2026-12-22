# Execution working memory

Older entries: git history of this file at ec24410c (0323), bdb23589 (0322), d4069bec (0321), f466d8c4 (Considered 0317-0320) and c73a86c8 (to 0277).

## Considered
- 0324 / #1481: record 0323 closed accepted (7.18M cache_read; 5-hour 5%, 7-day 1%, resets 02:30 and 2026-12-29 19:00). Impl24 #1472
  ccc1261d, review #1473 opus CLEAR. G1-G3 #1474, review #1475 opus NOT-CLEAR (H1, H2, both low, exact texts, H1 tested). Measure25
  #1476 stopped by the quota with headings only; #1477 and #1478 did not start.
- 0323 / #1471: record 0322 closed accepted (20.22M cache_read; 5-hour 74%, 7-day 86%, resets 21:30 and 19:00). Measure24 #1465
  (7.00M, above the 3M check), spec24 #1466 (4.80M, above 1.8M) 5ec3a423, review #1467 opus (2.32M) NOT-CLEAR with exact texts
  for all 5 findings, join rules hold. VI-edit checker #1468 9c366a48, review #1469 opus NOT-CLEAR (G1-G3, exact texts; key right).
- 0322 / #1462: record 0321 closed accepted (10.24M cache_read, 7-day 82%, reset 2026-12-22 19:00). POC logic #1451 f323e03e,
  #1452 opus CLEAR. Impl23 #1453 895b9342, #1454 opus CLEAR. Census #1458 0e49eaa8. VI-edit draft #1459 de1e3eaa, #1460
  opus: F1 (id rule) and F2 must be corrected. Measure24 #1455 stopped by the 5-hour quota; #1456, #1457 did not start.

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: measure -> write ->
  opus spec review -> ONE impl + opus review. A NOT-CLEAR review whose findings all have exact texts and whose decoding rules
  hold counts as CLEAR: paste the texts into the impl task. benchmark_ready false; product quality unmeasured.
- CLOSED: reader slices 1-24.
- OPEN thread 1, POC logic edit (Add -> Subtract): asset iter-0321/1451-poc-logic-subtract.vi, sha256 bf4443e0...7c6e, review
  CLEAR. Owner `question` #1463 (x=7, y=3 gives 4) pending at 0324; waits for the answer, blocks nothing. The constant edit passed the
  owner check on 2026-12-22 (#1436 may still show open). #1452 lows are in the question text; no task.
- OPEN thread 2, reading: slice 25 = rank 2 `read-connector-pane` (G4), spec chain ordered again in 0324. Then its impl, then rank 3
  type names (G5, G6), then the blind trial (thread 4). Array 0x40, Variant 0x53 and frame case ranges wait for the trial.
- OPEN thread 4, blind trial: after rank 3 is merged. Two corpus VIs no study used, product commands only, opus check against bytes;
  compare with 0320 (Actor Core.vi: 11 calls, 2.95 MB). Its gaps rank the next slices. Skill `## Current priority` item 4.
- OPEN thread 3, primitive names (G3): 1041 prim nodes, 94 pairs, 10 labels. Owner `question` #1464 pending at 0324: show labels in 17
  Actor Framework VIs (83.2%), commit to docs/research/poc/primitives/. If the folder exists, order a researcher task: run
  docs/research/0321-primitive-table.py, make the table. Functions of other classes (SL__aBuild, SL__nMux...) are not counted.
- OPEN thread 5, binary-VI writing benchmark (WM3, WM4): draft, key, checker and controls exist. 0324 applies H1/H2 and drafts the whole
  acceptance change in benchmark/writing/vi-edit-acceptance-draft-0324.md (owner blank: fixture licence). No product code for VI
  writing before the owner accepts it. Its apply task runs only after #1463 completed; the merge asks the owner once.
- Carried for that acceptance change, all given to the 0324 draft: #1085 f1-f4, #1050 F2, spec N9, lineage f1 (looks settled:
  protocol.md:175 against :196), wp2-entry :91,112 `-t .`, #984 f5, #981 n2. R2, N1 and the WP2 bundle were applied by #1084: dropped.
  Do not edit protocol.md or its pinned files before. BLOCKED G1-G3 (R26).
- Carried test/code edits, fold into an impl that edits the file: #1336 f1 (tests/test_read_type_list_cases.py:164-169 delete
  dead corpus_file); #1327 f1 (src/lvagent/linkinfo.py:100 one blank line), f2 (tests/test_read_link_entries_cases.py:638 name
  4500 vs 4600); #1146 f1 (tests/test_read_outline_under_cases.py:204,227,251); #1172 f1/f2
  (tests/test_read_rsrc_compare_refusals.py:222-258, :32-43); #1387 f3 (S7 has no pre-slice reference, low).
  #1473 f1 (tests/test_read_diagram_graph_cli.py:323-324, exact text in its report): goes into impl25 through the slice 25 spec.
  #1473 f2: no test reaches the 8,192-byte constant cap; optional, from artifact 1473-constants.py.
- Later reading candidates: both heaps in one call; member compare; container size bound xmlmember.py:138-139;
  .mnu/.vit/.ctt/.gbl families; structure `--depth`; locator-length bound. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
  #1271 f1 (third check-prologue copy): shared helper only at a fourth copy; slice 24 may be that one.
- BLOCKED: native rows (capability #169); single lineage (owner material R4b); write-task coverage (owner_paths).
- Carried low (benchmark): #954 f3,f5-f7; #948 f2-f4; #964 f4; #942 f2; #920 f1; #916 f2-f4; #809 f2,f4; #763 f6.
- No-environment limit: score.py needs LABVIEW_ENVIRONMENT; the epilogue runs Verification without it (#1096).
- Owner: #618 declined human C1; #532 approved; #430 declined.

## This iteration
0324: five tasks in two chains with no shared files (graph from .session/sh/mkgraph.py), no owner request.
- 3: spec-measure-slice25 -> spec-write-slice25 -> review-spec-slice25 (opus), docs/research/0324-reading-slice25-*.md. Expected gain: a
  spec the review clears. Limits 16 KB and 32 KB, first report `wip`.
- 2: vi-edit-package -> review-vi-edit-package (opus; applies the draft to a scratch copy). Expected gain: an acceptance change that
  can be applied without a design decision; controls stay 87, 0 differ.
Next shaper:
- Slice 25 review CLEAR (or exact texts and the slot rule holds) -> one impl + opus review, with the #1473 f1 text in the acceptance;
  rank 3 spec chain `blocked_by` the impl.
- Package review CLEAR and #1463 completed -> the small apply task (role benchmark; check each path against its write list; N9 is
  in docs/research/). #1463 still open -> hold it. The licence blank must reach the owner in the text of that acceptance.
- Owner answers: see `owner_requests` in loop-state (completed = yes, not planned = no). Do not send the questions again.
  #1463 not planned -> researcher task on the failure (alternate asset exists: 1451-poc-logic-subtract-alt.vi).
- Cost checks: measure <= 3M, write <= 1.8M, spec review <= 4.5M (0322 was 2-3 times above for the first two).

## Tried, do not repeat
- Never order `status: partial` as a working status: a quota stop then ends the task and blocks its chain (#1476). Use `wip`.
- Slices 1-24 CLOSED (specs, impls, reviews CLEAR): do not re-implement, re-measure or re-review any part.
- Slice 24 spec chain (#1465-#1467) and the WM3/WM4 key derivation (#1469, blind, no error) done: do not repeat.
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
