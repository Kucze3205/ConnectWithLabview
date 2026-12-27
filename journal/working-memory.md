# Execution working memory

Older entries: `git log -- journal/working-memory.md`, one version for each iteration (0340 is #1611, 0339 is #1603).

## Considered
- 0341 / #1625: record 0340 closed accepted, all six tasks done (14.1M cache_read; 7-day 55%, resets 12-29 19:00; 70 hours were the wait for the owner merge). Slice 39 restored #1612, review #1613.
  Slice 40: impl #1614 (4.94M), review #1615 opus (1.57M): row search right, NOT-CLEAR with 12 exact edits (F1: `already_broken` lists paths that work). Slice 41 measured #1616 (2.55M): it closes
  none of the 3 missed rows (they are in `VITS` and `HLPP`). WP3-WP5 accepted: #1617, #1618. Policymaker #1621: the owner answered all open questions, writing goes first.
- 0340 / #1611: record 0339 closed accepted, 14.5M. Two finished sessions lost their commit (#1604, #1609; engine defect #1561) and were restored from artifacts.
- 0339 / #1603: record 0338 closed accepted (18.48M). Project trial 2 (#1598, #1599): 709 closure rows, 0 wrong, 3 missed; 94 calls, 2.7 MB.

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). From slice 27: measure (its file is the contract)
  -> ONE impl -> opus review, one question per slice (skill `## Product slices`). A NOT-CLEAR review with exact texts and right
  decoding rules counts as CLEAR: carry the texts into the impl task. benchmark_ready false; product quality unmeasured.
- CLOSED: reader slices 1-39 (40: last edits are in impl-project-edits, 0341), difference trial (#1539, #1541), typedef impact trials (#1546, #1556; #1583, #1584), project trials
  (#1585, #1586; #1598, #1599), held-out check with its fix (#1531-#1534), inner type of auto-indexed tunnels (#1507). Thread 1, the POC: both offline-edited VIs passed the owner's checks
  (#1436, #1463, 2026-12-27). That is two VIs in one LabVIEW, not a quality result or an acceptance of code.
- OPEN thread 2, reading. The rules hold on save versions 13-16, 20, 21, 23, 26 (docs/research/0330-heldout-check.md). Not tested there:
  loops, tunnels, string selectors, property nodes (the files hold none); 17-19 and below 13 have no file. Gap order (skill `## Current priority`):
  slice 41, embedded VIs in `VINS` (docs/research/0340-reading-slice41-measurements.md), together with `VITS` and `HLPP` paths in `find-needed-files` (to measure first; they close the 3 missed
  rows; same command). It waits for the writing trial. Then only gaps that block a trial row: owner name in a link record, friend `URL`s, paths in class private data
  (#1615: 108 of 108 lead from `X.lvclass/X.ctl`), 7 rows of undecided paths, installation files not opened, copies used only by subVI terminals.
  Ring items (`OF__buf`): no reader.
  `HIST`, `LIbd` flags, `CPC2`, `BDPW`, resolved types and owner uid in compare output,
  `oMId`, `clumpNum`, `firstNodeIdx`: only when a trial names a row that the field blocks. Also open: output tunnels unwired in a frame (`objFlags` 0x300000, 155 of 155, none of 488
  others). Open, low: stop polarity (#1516), `TunnelType` 2, range types 1 and 3,
  B30 (`OF__partID` 84). Array 0x40 and Variant 0x53 blocked no row: not ordered. `named` rows, case ranges: deferred.
- OPEN thread 4, trials: two "describe a VI" trials (0326, 0329) and the difference trial (0331: 65 calls, 5,568,955 bytes; the compare
  commands alone need 122,528) and the typedef impact trial (0332: 1,783 calls, 54.44 MB, 51 of 62 files) done; again in 0336 (35 of 35); two project trials (0336, 0338) done.
  Next: a writing trial (one WP and one WM request in plain words, product commands only, both checkers judge). Reading trials wait for the second corpus (#1529 approved; the Policymaker adds
  it): order nothing from it before the loop state or the skill says that it is there. `.ctl` files left: `Dequeue Priority.ctl` (2 users), `What To Make.ctl` (3).
- OPEN thread 3, primitive names (G3): six labelled VIs are in docs/research/poc/primitives/ (note.md: 26 pairs, 754 of 1025 nodes). Table, code and review ordered in 0341. A pair without a label
  stays a number. Functions of other classes (SL__aBuild, SL__nMux...) are not counted.
- OPEN thread 6, writing of project structure: WP3 add, WP4 remove, WP5 new URL accepted (#1618). Code and review ordered in 0341; the line anchors of `method.json` in src/lvagent/ and
  docs/product/cli.md become task ID plus key name there. `.lvlib`/`.lvclass` membership is left out: a member VI also stores its owner.
- OPEN thread 5, writing of binary VIs (WM3, WM4): licence sentence confirmed (#1497), exact text in the skill `## Current priority`. The apply is ordered in 0341; its merge asks the owner once;
  code and review wait for that merge in the same graph.
  Follow-up after the apply, role researcher: docs/research/0233-writing-product-spec.md (N9, 158 -> 161; exact edits in vi-edit-acceptance-draft-0324.md).
  After the apply, a change of rsrcread/heapread/heapwires/heapnames makes a `current` pin stale (F7): rerun the controls, repin.
- Carried for that acceptance change: every item has a row in the draft's `## Carried findings`. BLOCKED G1-G3 (R26).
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
0341: eight tasks, one owner request (the merge of apply-vi-edit). apply-vi-edit, impl-project-edits and primitive-names start at once.
- impl-project-edits (`slice40-carry.md`, then WP3-WP5 commands, anchors) -> review-project-edits (opus; `VERDICT slice40-fix`, `VERDICT project-edits`; project-edits-carry.md)
- primitive-names (researcher) -> docs/research/0341-primitive-names.md. Both -> impl-names -> review-names (opus; `VERDICT project-edits-fix`, `VERDICT names`; names-carry.md)
- apply-vi-edit (benchmark; WM3, WM4 in method.json) and review-names -> impl-vi-edits -> review-vi-edits (opus; `VERDICT names-fix`, `VERDICT vi-edits`; vi-edits-carry.md)
- Gain to check: commands for WP3-WP5 and WM3/WM4 on main, names in the diagram commands, no `method.json:<line>` left in src/lvagent/ and docs/product/cli.md.
Next shaper:
- `vi-edits-carry.md` goes into the next impl task. A wrong edit or a changed file after a refusal is corrected first.
- Then the writing trial with its review; beside it measure the `VITS` and `HLPP` paths, then one impl together with slice 41.
- Owner refused the apply merge -> read why, change the draft; the two VI edit tasks then do not run.
- `crashed` with "nothing was kept": the work is in the artifacts of the task (each impl task packs a tar.gz). Order a restore task as in 0340, not the work again.
- Open request #1623 (engine fixes) is for the Policymaker: no task from it.
- Cost checks: measure <= 4M, impl <= 8M, impl review <= 4.5M, whole slice <= 12M.

## Tried, do not repeat
- Typedef trial 0336 and project trials 0336, 0338 with their reviews done: do not repeat.
- Never order `status: partial` as a working status: a quota stop then ends the task and blocks its chain (#1476). Use `wip`.
- The apply of WP3-WP5 is merged (#1617) and slice 41 is measured (#1616): do not repeat.
- Slices 1-40 (code) and the held-out check done: do not re-implement, re-measure or re-review any part.
- Slice 26 spec chain (#1491-#1493), slice 25 spec chain (#1482-#1484), slice 24 spec chain (#1465-#1467) and the WM3/WM4 key derivation (#1469, blind, no error) done: do not repeat.
- Primitive census #1458 and POC logic edit #1451 done: do not recount or rebuild.
- VIs of trials 1, 2 and the three pairs of 0331 are seen,
  the three typedefs of 0332, `Time-Delay Override Options.ctl` (#1576) and the
  subjects of 0336, `Add Actor.lvlib` (#1592) and the subjects of 0338: not for another trial.
- Wire study #1416 done: layout, linking, corpus counts; do not re-run its sweeps.
- POC retry (#1427, #1428 CLEAR, owner passed): blind description, edit_constant.py, constant-7 asset; do not redo.
- POC 0093 delivered without success; no fabricated VI. No session runs LabVIEW.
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
