# Execution working memory

Older entries: git history of this file at 0337 (#1588), 0336 (#1580), 0335 (#1570, b39d3a8a), 0334 (#1562, 034631a4), 0333 (#1553, 9b0f0c52), 0332 (#1545), d545e99c (0331), 7f95ee44 (0330), 381459dd
(0329), bfd88cd4 (0328), 73ddb577 (0327), 0509c882 (0326),
0d8b0e83 (0325), d65c3e8c (0324), ec24410c (0323), bdb23589 (0322), d4069bec (0321), f466d8c4 (0317-0320), c73a86c8 (to 0277).

## Considered
- 0338 / #1595: record 0337 closed accepted, all five tasks done (17.30M cache_read; 5-hour 17%, 7-day 44%, resets 10:20 and 12-29 19:00).
  Carry #1589 (0.84M). Slice 37: measure #1590 (3.99M), impl #1591 (3.29M, 4fcfce3e), review #1592 opus (2.68M): slice35-fix CLEAR; slice37
  NOT-CLEAR, three stored forms left out while `complete` is true (none in the corpus), 7 exact edits. Slice 38 measure #1593: 6.11M, over the 4M check.
- 0337 / #1588: record 0336 closed accepted, all six tasks done (14.22M cache_read; 5-hour 77%, 7-day 41%, resets 05:10 and 12-29 19:00).
  Fix of slice 35 #1581 (1.24M); review #1582 opus NOT-CLEAR with 12 exact edits: G1 link-only uses dropped, G2 a same-named class of another
  library shown as certain. Typedef trial #1583, review #1584 CLEAR: 35 of 35 files, 0 wrong, 821 calls, 40.5 MB (0332: 51 of 62, 1,783, 54.4).
  Project trial #1585, review #1586 CLEAR: all 143 in-tree files found; 540 calls, 5.0 MB; missed 4 `LabVIEW` files in an embedded VI and 1 path.
- 0336 / #1580: record 0335 closed accepted, all six tasks done (20.06M cache_read; 5-hour 32%, 7-day 38%, resets 05:10 and 12-29 19:00).
  Slice 34 review finished (#1571); slice 36 impl #1572, review #1573 CLEAR. Slice 35: measure #1574 (3.18M), impl #1575 (7.15M, 1f593935), review
  #1576 opus (2.17M) NOT-CLEAR: a qualified name leaves out uses silently (F1, F2); 15 exact edits in `iter-0335/1576-slice35-carry.md`.

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). From slice 27: measure (its file is the contract)
  -> ONE impl -> opus review, one question per slice (skill `## Product slices`). A NOT-CLEAR review with exact texts and right
  decoding rules counts as CLEAR: carry the texts into the impl task. benchmark_ready false; product quality unmeasured.
- CLOSED: reader slices 1-36 (37: last edits ordered in 0338), difference trial (#1539, #1541),
  typedef impact trials (#1546, #1556; #1583, #1584), project trial (#1585, #1586), held-out check
  with its fix (#1531-#1534), inner type of auto-indexed tunnels (#1507).
  #1518 finding 4 (three counts in the 0328 record) stays as is.
- OPEN thread 1, POC logic edit (Add -> Subtract): asset iter-0321/1451-poc-logic-subtract.vi, sha256 bf4443e0...7c6e, review
  CLEAR. Owner `question` #1463 (x=7, y=3 gives 4) pending at 0338; waits for the answer, blocks nothing. The constant edit passed the
  owner check on 2026-12-22 (#1436 may still show open). #1452 lows are in the question text; no task.
- OPEN thread 2, reading. The rules hold on save versions 13-16, 20, 21, 23, 26 (docs/research/0330-heldout-check.md). Not tested there:
  loops, tunnels, string selectors, property nodes (the files hold none); 17-19 and below 13 have no file. Gap order from the reviews of 0336:
  project: 1 following paths (slice 37, done); 2 guide text (done); 3 embedded VIs in block `VINS` (5 VIs; 4 rows of `CI CD`, 1 of `Add Actor`;
  a section can be a complete RSRC file); 4 paths in class private data (1 row); 5 packages, menus, scripts (0 known); "what names this file" (17 rows).
  typedef: 1 what LabVIEW does after the change (outside source, no slice); 2 unlinked copies over a tree -> slice 38 (impl in 0338);
  3 use -> wired neighbour, constant, case frames (31 rows, 4.3 MB) -> slice 39 (measured in 0338); 4 items and field order of the `.ctl` (32 rows:
  `compared` of slice 38 prints them); 5 copies used only by subVI terminals (2 files, counted in `unplaced`). Ring items (`OF__buf`): no reader.
  `HIST`, `LIbd` flags, `CPC2`, `BDPW`, resolved types and owner uid in compare output,
  `oMId`, `clumpNum`, `firstNodeIdx`: only when a trial names a row that the field blocks. Also open: output tunnels unwired in a frame (`objFlags` 0x300000, 155 of 155, none of 488
  others). Open, low: stop polarity (#1516), `TunnelType` 2, range types 1 and 3,
  B30 (`OF__partID` 84). Array 0x40 and Variant 0x53 blocked no row: not ordered. `named` rows, case ranges: deferred.
- OPEN thread 4, trials: two "describe a VI" trials (0326, 0329) and the difference trial (0331: 65 calls, 5,568,955 bytes; the compare
  commands alone need 122,528) and the typedef impact trial
  (0332: 1,783 calls, 54.44 MB, 51 of 62 files) done; again in 0336 (35 of 35), with the
  first project trial; the second project trial is ordered in 0338. Next typedef trial: after slices 38 and 39.
  `.ctl` files left for a trial: `Dequeue Priority.ctl` (2 users), `What To Make.ctl` (3).
- OPEN thread 3, primitive names (G3): 1041 prim nodes, 94 pairs, 10 labels. Owner `question` #1464 pending at 0338 (no primitives/ folder yet): show labels in 17
  Actor Framework VIs (83.2%), commit to docs/research/poc/primitives/. If the folder exists, order a researcher task: run
  docs/research/0321-primitive-table.py, make the table. Functions of other classes (SL__aBuild, SL__nMux...) are not counted.
- OPEN thread 5, binary-VI writing benchmark (WM3, WM4): the whole acceptance change is ready in
  benchmark/writing/vi-edit-acceptance-draft-0324.md (F1-F12 applied, #1494). No product code for VI writing before the owner
  accepts it. The apply task (role `benchmark`) runs only after #1463 completed AND the licence text exists. Text: question #1497
  completed, or docs/research/poc/pair/fixtures-licence.txt on main; exact rules in the skill `## Fixture licence`. Both open at 0338.
  Follow-ups after the apply, other roles: docs/research/0233 (N9, 158 -> 161), method.json anchors in src/ and docs/product/.
  After the apply, a change of rsrcread/heapread/heapwires/heapnames makes a `current` pin stale (F7): rerun the controls, repin.
- Carried for that acceptance change: every item has a row in the draft's `## Carried findings`. Do not edit protocol.md or its
  pinned files before. BLOCKED G1-G3 (R26).
- Carried test/code edits, fold into an impl that edits the file: #1336 f1 (tests/test_read_type_list_cases.py:164-169 delete
  dead corpus_file); #1327 f1 (src/lvagent/linkinfo.py:100 one blank line), f2 (tests/test_read_link_entries_cases.py:638 name
  4500 vs 4600); #1146 f1 (tests/test_read_outline_under_cases.py:204,227,251); #1172 f1/f2
  (tests/test_read_rsrc_compare_refusals.py:222-258, :32-43); #1387 f3 (S7 has no pre-slice reference, low).
  #1473 f2: no test reaches the 8,192-byte constant cap; optional, from artifact 1473-constants.py.
- Later reading candidates: both heaps in one call; member compare; container size bound xmlmember.py:138-139;
  .mnu/.vit/.ctt/.gbl families; structure `--depth`; locator-length bound. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
  #1271 f1 (third check-prologue copy): shared helper only at a fourth copy; slice 24 may be that one.
- BLOCKED: native rows (capability #169); single lineage (owner material R4b); write-task coverage (owner_paths).
- Carried low (benchmark): #954 f3,f5-f7; #948 f2-f4; #964 f4; #942 f2; #920 f1; #916 f2-f4; #809 f2,f4; #763 f6.
- No-environment limit: score.py needs LABVIEW_ENVIRONMENT; the epilogue runs Verification without it (#1096).
- Owner: #618 declined human C1; #532 approved; #430 declined.

## This iteration
0338: five tasks, no owner request. Three start at once: impl-slice38, trial-project-2, measure-slice39.
- impl-slice38 (implementation): first the 7 edits of `1592-slice37-carry.md`, then `find-typedef-copies` from docs/research/0337-reading-slice38-measurements.md
  -> review-impl-slice38 (opus): `VERDICT slice37-fix`, `VERDICT slice38`, artifact `slice38-carry.md`. One task, because the carry is small.
- trial-project-2 (researcher, blind) -> docs/research/0338-project-dependency-trial.md; subjects `AFPP 2024 for 2020.lvproj`, `Message Rescripter.lvlib`, two
  moves. It need not wait for the 7 edits: no corpus file has the three forms (#1592) -> review-trial-project-2 (opus, cold): `project2-carry.md`.
- measure-slice39 (researcher) -> docs/research/0338-reading-slice39-measurements.md: one node with its neighbours, constants, case frames. Chosen before `VINS`
  because it blocks 31 rows and `VINS` 5.
- Gain to check: unlinked copies in one call (was 796 calls, 38.3 MB); project trial against 540 calls, 5.0 MB; slice 38 total <= 12M (6.11M used).
Next shaper:
- Slice 39: implement and review from its contract; carry `slice38-carry.md` and `project2-carry.md` in the impl task.
- Beside it: measure the gap that the second project trial ranks first (candidates: "what names this file" for moves, `VINS`).
- If a wrong rule is in slice 38, its correction goes first.
- If a task shows `crashed`: look at its artifacts first, then its stream; do not order the work from zero.
- Owner answers: see `owner_requests`. Do not send the questions again. #1463 completed and licence known -> the apply task. #1463 not
  planned -> researcher task on the failure (asset 1451-poc-logic-subtract-alt.vi). #1464 answered -> name table first. #1529 (second
  corpus), #1561 and #1579 (engine fixes) are for the Policymaker: no task from them.
- Cost checks: measure <= 4M, impl <= 8M, impl review <= 4.5M, whole slice <= 12M.

## Tried, do not repeat
- Typedef trial 0336 and project trial 0336 with their reviews done: do not repeat with the same subjects.
- Never order `status: partial` as a working status: a quota stop then ends the task and blocks its chain (#1476). Use `wip`.
- Slices 1-37 (code) and the held-out check done: do not re-implement, re-measure or re-review any part.
- Slice 26 spec chain (#1491-#1493), slice 25 spec chain (#1482-#1484), slice 24 spec chain (#1465-#1467) and the WM3/WM4 key derivation (#1469, blind, no error) done: do not repeat.
- Primitive census #1458 and POC logic edit #1451 done: do not recount or rebuild.
- Direction studies 0294 (#1313) and 0320 (#1447) done; review #1503 replaces their ranks. VIs of trials 1, 2 and the three pairs of 0331 are seen,
  the three typedefs of 0332, `Time-Delay Override Options.ctl` (#1576) and the
  subjects of 0336, `Add Actor.lvlib` (#1592) and the subjects of 0338: not for another trial.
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
