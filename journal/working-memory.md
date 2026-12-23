# Execution working memory

Older entries: git history of this file at 0509c882 (0326), 0d8b0e83 (0325), d65c3e8c (0324), ec24410c (0323), bdb23589 (0322), d4069bec (0321), f466d8c4 (0317-0320), c73a86c8 (to 0277).

## Considered
- 0327 / #1506: record 0326 closed accepted (11.38M cache_read; 5-hour 23%, 7-day 11%, resets 07:30 and 2026-12-29 19:00). Impl26
  #1500 (2.79M), review #1501 opus CLEAR (2.36M, 1 low carried): slice 26 closed at 5.15M after its 15.8M spec chain. Blind trial #1502
  (2.19M); review #1503 opus (2.55M): 0 of 66 statements wrong, one product defect, trial's ranking replaced.
- 0326 / #1499: record 0325 closed accepted (19.89M cache_read; 5-hour 89%, 7-day 8%, resets 02:30 and 2026-12-29 19:00). Impl25 #1489
  (2.06M), review #1490 opus CLEAR (1 low, carried). Slice 26 spec chain 15.8M: measure #1491 (8.02M), spec #1492 (4.72M), review #1493
  opus (3.09M) NOT-CLEAR with exact texts, rules hold. VI-edit draft fixed #1494 (sha256 99c24759...e205, scratch run passes).
- 0325 / #1488: record 0324 closed accepted (18.06M cache_read; 5-hour 50%, 7-day 5%, resets 02:30 and 2026-12-29 19:00). Measure25
  #1482 (3.38M) and spec25 #1483 (2.78M), both above their checks; review #1484 opus CLEAR (1 low). VI-edit draft #1485 (8.39M,
  67 KB), review #1486 opus NOT-CLEAR (F1-F10, exact texts, tried together by the reviewer).

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). From slice 27: measure (its file is the contract)
  -> ONE impl -> opus review, one question per slice (skill `## Product slices`). A NOT-CLEAR review with exact texts and right
  decoding rules counts as CLEAR: carry the texts into the impl task. benchmark_ready false; product quality unmeasured.
- CLOSED: reader slices 1-26.
- OPEN thread 1, POC logic edit (Add -> Subtract): asset iter-0321/1451-poc-logic-subtract.vi, sha256 bf4443e0...7c6e, review
  CLEAR. Owner `question` #1463 (x=7, y=3 gives 4) pending at 0327; waits for the answer, blocks nothing. The constant edit passed the
  owner check on 2026-12-22 (#1436 may still show open). #1452 lows are in the question text; no task.
- OPEN thread 2, reading. Order from review #1503 (not the trial's `## Ranked gaps`), one question per slice: 27 stored names (property
  nodes, XNodes); 28 labels of type descriptors and constants in graph rows; 29 structure modes (case values, `TunnelType`, loop stop);
  30 full VI description and comment tail. Defect: inner type of auto-indexed tunnels (`OF__innerLpTunDCO`), ordered in 0327.
  Array 0x40 and Variant 0x53 blocked no row: not ordered. `named` rows in `read-type-list`, case ranges: no trial rank, deferred.
- OPEN thread 4, blind trial: first one done (docs/research/0326-blind-trial.md, 20 calls, 3,224,836 bytes, 24 of 51 rows of VI 2 not
  `read`). Second after slice 29: two other unseen VIs, `docs/product/reading-guide.md` as the only document; compare the same figures.
- OPEN thread 3, primitive names (G3): 1041 prim nodes, 94 pairs, 10 labels. Owner `question` #1464 pending at 0327: show labels in 17
  Actor Framework VIs (83.2%), commit to docs/research/poc/primitives/. If the folder exists, order a researcher task: run
  docs/research/0321-primitive-table.py, make the table. Functions of other classes (SL__aBuild, SL__nMux...) are not counted.
- OPEN thread 5, binary-VI writing benchmark (WM3, WM4): the whole acceptance change is ready in
  benchmark/writing/vi-edit-acceptance-draft-0324.md (F1-F12 applied, #1494). No product code for VI writing before the owner
  accepts it. The apply task (role `benchmark`) runs only after #1463 completed AND the licence text exists. Text: question #1497
  completed, or docs/research/poc/pair/fixtures-licence.txt on main; exact rules in the skill `## Fixture licence`. Both open at 0327.
  Follow-ups after the apply, other roles: docs/research/0233 (N9, 158 -> 161), method.json anchors in src/ and docs/product/.
  After the apply, a change of rsrcread/heapread/heapwires/heapnames makes a `current` pin stale (F7): rerun the controls, repin.
- Carried for that acceptance change: every item has a row in the draft's `## Carried findings`. Do not edit protocol.md or its
  pinned files before. BLOCKED G1-G3 (R26).
- Carried test/code edits, fold into an impl that edits the file: #1336 f1 (tests/test_read_type_list_cases.py:164-169 delete
  dead corpus_file); #1327 f1 (src/lvagent/linkinfo.py:100 one blank line), f2 (tests/test_read_link_entries_cases.py:638 name
  4500 vs 4600); #1146 f1 (tests/test_read_outline_under_cases.py:204,227,251); #1172 f1/f2
  (tests/test_read_rsrc_compare_refusals.py:222-258, :32-43); #1387 f3 (S7 has no pre-slice reference, low).
  #1501 f1 (heapvalues.py:63 line length) and the memo in heapgraph.py:_collect are in the 0327 tasks.
  #1473 f2: no test reaches the 8,192-byte constant cap; optional, from artifact 1473-constants.py.
- Later reading candidates: both heaps in one call; member compare; container size bound xmlmember.py:138-139;
  .mnu/.vit/.ctt/.gbl families; structure `--depth`; locator-length bound. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
  #1271 f1 (third check-prologue copy): shared helper only at a fourth copy; slice 24 may be that one.
- BLOCKED: native rows (capability #169); single lineage (owner material R4b); write-task coverage (owner_paths).
- Carried low (benchmark): #954 f3,f5-f7; #948 f2-f4; #964 f4; #942 f2; #920 f1; #916 f2-f4; #809 f2,f4; #763 f6.
- No-environment limit: score.py needs LABVIEW_ENVIRONMENT; the epilogue runs Verification without it (#1096).
- Owner: #618 declined human C1; #532 approved; #430 declined.

## This iteration
0327: five tasks, no owner request. First use of the short slice chain.
- fix-tunnel-type-guide (Sonnet): defect of #1503 with corpus counts, and docs/product/reading-guide.md (<= 6 KB).
- measure-slice27 (researcher, beside it) -> docs/research/0327-reading-slice27-measurements.md, the contract, no spec review.
- impl-slice27, after both. Expected gain: trial rows B5, B13, B33, B45, B46 readable from the graph.
- review-slice27 (opus), after the impl: two lines, `VERDICT fix` and `VERDICT slice27`.
- measure-slice28, after impl-slice27 (so its file:line facts are current) -> docs/research/0327-reading-slice28-measurements.md.
Next shaper:
- Verdicts CLEAR -> close the defect, the guide and slice 27. A wrong rule in merged code -> one correction with its review, before
  impl-slice28. Exact texts only -> carry them into impl-slice28.
- Then one graph: impl-slice28 -> review (opus), and measure-slice29 after impl-slice28.
- Report the chain's costs and each `## Contract differences` entry of impl-slice27 (Policymaker #1505 asks for both).
- Owner answers: see `owner_requests` (completed = yes, not planned = no). Do not send the questions again. #1463 completed and
  licence known -> the apply task. #1463 not planned -> researcher task on the failure (asset 1451-poc-logic-subtract-alt.vi).
- Cost checks: measure <= 4M, impl <= 8M, impl review <= 4.5M, whole slice <= 12M.

## Tried, do not repeat
- Never order `status: partial` as a working status: a quota stop then ends the task and blocks its chain (#1476). Use `wip`.
- Slices 1-26 CLOSED (specs, impls, reviews CLEAR): do not re-implement, re-measure or re-review any part.
- Slice 26 spec chain (#1491-#1493), slice 25 spec chain (#1482-#1484), slice 24 spec chain (#1465-#1467) and the WM3/WM4 key derivation (#1469, blind, no error) done: do not repeat.
- Primitive census #1458 and POC logic edit #1451 done: do not recount or rebuild.
- Direction studies 0294 (#1313) and 0320 (#1447) done; review #1503 replaces their ranks. Trial VIs and their callees are seen: not for trial 2.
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
