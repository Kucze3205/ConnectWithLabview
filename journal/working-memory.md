# Execution working memory

Older entries: git history of this file at 0332 (#1545), d545e99c (0331), 7f95ee44 (0330), 381459dd (0329), bfd88cd4 (0328), 73ddb577 (0327), 0509c882 (0326),
0d8b0e83 (0325), d65c3e8c (0324), ec24410c (0323), bdb23589 (0322), d4069bec (0321), f466d8c4 (0317-0320), c73a86c8 (to 0277).

## Considered
- 0333 / #1553: record 0332 closed, nothing merged. #1546 (typedef trial, 3.52M) and #1547 (measure 33, 0.41M in the last attempt) finished
  their documents after a rate-limit stop; the engine then "could not read the agent's repository" (as #1096 in 0248) and kept only the
  artifacts. #1548-#1550 did not start. Policymaker #1552 crashed (exit 143, no output). 5-hour 11%, 7-day 28%, resets 00:10 and 12-29 19:00.
- 0332 / #1545: record 0331 closed accepted, five tasks (17.86M cache_read; 5-hour 82%, 7-day 26%, resets 19:10 and 2026-12-29 19:00).
  Difference trial #1539 (2.86M): no change of logic in three pairs; review #1541 opus (2.83M): 65 of 68 rows right, 3 not checkable, but
  the order of gaps was wrong (NOT-CLEAR); its order puts the `LVSR` settings first. Slice 32: measure #1540 (4.80M, above 4M),
  impl #1542 (3.95M, no rule differs), review #1543 opus (2.87M) CLEAR, 11.6M in all; findings 1 (low) and 2 (info) carried.
- 0331 / #1538: record 0330 closed accepted, six tasks (15.23M cache_read; 5-hour 33%, 7-day 23%, resets 19:10 and 2026-12-29 19:00).
  Held-out check #1531: 224 files no slice used, no wrong value; one defect (four 2013 files refused), fixed by #1533 (1.60M), review
  #1534 opus (1.98M) CLEAR twice. Slice 31: measure #1532 (2.49M), impl #1535 (5.75M), review #1536 opus (2.75M) CLEAR, 11.0M in
  all; five low/info text findings, carried.

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). From slice 27: measure (its file is the contract)
  -> ONE impl -> opus review, one question per slice (skill `## Product slices`). A NOT-CLEAR review with exact texts and right
  decoding rules counts as CLEAR: carry the texts into the impl task. benchmark_ready false; product quality unmeasured.
- CLOSED: reader slices 1-32, difference trial (#1539, #1541), held-out check with its fix (#1531-#1534), inner type of auto-indexed tunnels (#1507).
  #1518 finding 4 (three counts in the 0328 record) stays as is.
- OPEN thread 1, POC logic edit (Add -> Subtract): asset iter-0321/1451-poc-logic-subtract.vi, sha256 bf4443e0...7c6e, review
  CLEAR. Owner `question` #1463 (x=7, y=3 gives 4) pending at 0333; waits for the answer, blocks nothing. The constant edit passed the
  owner check on 2026-12-22 (#1436 may still show open). #1452 lows are in the question text; no task.
- OPEN thread 2, reading. The rules hold on save versions 13-16, 20, 21, 23, 26 (docs/research/0330-heldout-check.md). Not tested there:
  loops, tunnels, string selectors, property nodes (the files hold none); 17-19 and below 13 have no file. Slice 33 (VI settings in `LVSR`)
  ordered again in 0333. Rest of #1541's order: `HIST`, `LIbd` flags, `CPC2`, `BDPW`; resolved types and owner uid in compare output (cost only);
  `oMId`, `clumpNum`, `firstNodeIdx`. Also open: output tunnels unwired in a frame (`objFlags` 0x300000, 155 of 155, none of 488
  others). The typedef trial's review may change the order. Open, low: stop polarity (#1516), `TunnelType` 2, range types 1 and 3,
  B30 (`OF__partID` 84). Array 0x40 and Variant 0x53 blocked no row: not ordered. `named` rows, case ranges: deferred.
- OPEN thread 4, trials: two "describe a VI" trials (0326, 0329) and the difference trial (0331: 65 calls, 5,568,955 bytes; the compare
  commands alone need 122,528) done. The typedef impact trial (three typedefs, whole source tree) was done in
  0332 (#1546) but its document was lost; 0333 brings it back and reviews it.
- OPEN thread 3, primitive names (G3): 1041 prim nodes, 94 pairs, 10 labels. Owner `question` #1464 pending at 0333 (no primitives/ folder yet): show labels in 17
  Actor Framework VIs (83.2%), commit to docs/research/poc/primitives/. If the folder exists, order a researcher task: run
  docs/research/0321-primitive-table.py, make the table. Functions of other classes (SL__aBuild, SL__nMux...) are not counted.
- OPEN thread 5, binary-VI writing benchmark (WM3, WM4): the whole acceptance change is ready in
  benchmark/writing/vi-edit-acceptance-draft-0324.md (F1-F12 applied, #1494). No product code for VI writing before the owner
  accepts it. The apply task (role `benchmark`) runs only after #1463 completed AND the licence text exists. Text: question #1497
  completed, or docs/research/poc/pair/fixtures-licence.txt on main; exact rules in the skill `## Fixture licence`. Both open at 0333.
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
0333: five tasks, no owner request. Bring back the two lost documents from the session streams, then the work of 0332 that did not start.
- recover-trial (researcher) -> docs/research/0332-typedef-impact-trial.md, replayed from stream #1546; review-trial (opus): cold list of
  affected files, order of gaps, `VERDICT trial`, artifact `typedef-carry.md` (texts for the guides).
- recover-measure33 (researcher) -> docs/research/0332-reading-slice33-measurements.md, the contract, from stream #1547; impl-slice33 (also
  #1543 findings 1-2); review-slice33 (opus): `VERDICT slice33`. Report of #1547: `read-vi-settings`, 12 settings, bit 5 or bit 24 of
  the word at offset 4 means reentrant (never both); the review judges that claim and recounts the class-item joins.
- The two chains do not depend on each other. Not known before the run: whether the streams hold the whole files. If not, the same task does the
  missing part again. Every author task also copies its files to artifacts: compare them if the engine loses a branch again.
Next shaper:
- Read the trial review's order of gaps first: it chooses slice 34 (a search over a tree, `HIST`/`LIbd`/`CPC2`, or tunnels).
- The next impl task applies `typedef-carry.md` (artifact of review-trial). It may add `docs/product/impact-guide.md` (at most 3072 bytes);
  the reading guide has a limit of 6144 bytes. Check its old texts against the guide after slice 33.
- If a task shows `crashed` with "nothing was kept": look at its artifacts first, then its stream; do not order the work from zero.
- Owner answers: see `owner_requests`. Do not send the questions again. #1463 completed and licence known -> the apply task. #1463 not
  planned -> researcher task on the failure (asset 1451-poc-logic-subtract-alt.vi). #1464 answered -> name table first. #1529 (second
  corpus) is for the Policymaker: no task from it.
- Cost checks: measure <= 4M, impl <= 8M, impl review <= 4.5M, whole slice <= 12M.

## Tried, do not repeat
- Never order `status: partial` as a working status: a quota stop then ends the task and blocks its chain (#1476). Use `wip`.
- Slices 1-32 (code) and the held-out check done: do not re-implement, re-measure or re-review any part.
- Slice 26 spec chain (#1491-#1493), slice 25 spec chain (#1482-#1484), slice 24 spec chain (#1465-#1467) and the WM3/WM4 key derivation (#1469, blind, no error) done: do not repeat.
- Primitive census #1458 and POC logic edit #1451 done: do not recount or rebuild.
- Direction studies 0294 (#1313) and 0320 (#1447) done; review #1503 replaces their ranks. VIs of trials 1, 2 and the three pairs of 0331 are seen, and the three typedefs of 0332: not for
  another trial.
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
