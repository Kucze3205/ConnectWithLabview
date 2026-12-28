# Execution working memory

Older entries: `git log -- journal/working-memory.md`, one version for each iteration (0342 is #1638, 0341 is #1625).

## Considered
- 0343 / #1648: record 0342 closed accepted, all eight tasks done, reviews CLEAR (18.8M cache_read; 7-day 70%, resets 12-29 19:00). Slice 41: measure 2.76M, impl 2.55M, review 1.63M.
  Trial gaps (#1642): few VIs editable, operand order not shown, constant to consumer, meaning of `changes`, graph size.
- 0342 / #1638: record 0341 closed accepted, nine tasks (22.99M). WP3-WP5, WM3/WM4 on main as code; Policymaker #1636 gave the order for 0342.
- 0341 / #1625: record 0340 closed accepted, 14.1M; 70 hours were the wait for the owner merge #1618.

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). From slice 27: measure (its file is the contract)
  -> ONE impl -> opus review, one question per slice (skill `## Product slices`). A NOT-CLEAR review with exact texts and right
  decoding rules counts as CLEAR: carry the texts into the impl task. benchmark_ready false; product quality unmeasured.
- CLOSED: reader slices 1-41 (the 3 missed rows are listed, #1645 CLEAR), writing trial 1 (#1641, #1642),
  project edits WP3-WP5 and VI edits WM3/WM4 as code (0341), function names (27 pairs, 763 of 1025 nodes), difference trial (#1539, #1541), typedef impact trials (#1546, #1556; #1583,
  #1584), project trials (#1585, #1586; #1598, #1599), held-out check with its fix (#1531-#1534), inner type of auto-indexed tunnels (#1507). Thread 1, the POC: both offline-edited VIs passed the
  owner's checks (#1436, #1463, 2026-12-27). That is two VIs in one LabVIEW, not a quality result or an acceptance of code.
- OPEN thread 2, reading. The rules hold on save versions 13-16, 20, 21, 23, 26 (docs/research/0330-heldout-check.md). Not tested there:
  loops, tunnels, string selectors, property nodes (the files hold none); 17-19 and below 13 have no file. Gap order (skill `## Current priority`):
  only gaps that block a trial row: owner name in a link record,
  friend `URL`s, paths in class private data
  (#1615: 108 of 108 lead from `X.lvclass/X.ctl`), 7 rows of undecided paths, installation files not opened, copies used only by subVI terminals.
  Ring items (`OF__buf`): no reader.
  `HIST`, `LIbd` flags, `CPC2`, `BDPW`, resolved types and owner uid in compare output,
  `oMId`, `clumpNum`, `firstNodeIdx`: only when a trial names a row that the field blocks. Also open: output tunnels unwired in a frame (`objFlags` 0x300000, 155 of 155, none of 488
  others). Open, low: stop polarity (#1516), `TunnelType` 2, range types 1 and 3,
  B30 (`OF__partID` 84). Array 0x40 and Variant 0x53 blocked no row: not ordered. `named` rows, case ranges: deferred.
- OPEN thread 4, trials: reading trials done (0326, 0329, 0331, 0332, 0336 twice, 0338). Writing trial 0342: 3 of 3 edits right offline (docs/research/0342-writing-trial.md); only request 3 was
  outside the accepted tasks. A second writing trial waits for new edit code; a reading trial waits for the second corpus: owner request #1637 is open. Order nothing from it before the
  loop state or the skill says that it is there. `.ctl` files left: `Dequeue Priority.ctl` (2 users), `What To Make.ctl` (3).
- OPEN thread 3, primitive names: table on main. Operand order of `Subtract` ordered in 0343; other functions and pairs: no evidence, not ordered.
- OPEN thread 5, next edits: six write commands on main, but only 20 of 405 corpus VIs pass the file conditions (358 have `LIBN`). Package of docs/research/0342-writing-direction.md: library
  members (20 -> 390 VIs), string and Boolean constants (590 targets), comments (426). Measured and drafted in 0343; then one owner check, one apply (one owner merge), then code.
  Follow-up, role researcher, not ordered yet: docs/research/0233-writing-product-spec.md (N9, 158 -> 161; exact edits in vi-edit-acceptance-draft-0324.md). A change of
  rsrcread/heapread/heapwires/heapnames makes a `current` pin stale (F7): rerun the controls, repin.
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
0343: seven tasks, no owner request. impl-trial-fixes and the three measurements start at once.
- A: impl-trial-fixes (carries of #1642 and #1645; operand order of `Subtract` in reads and in `replace-vi-primitive`) -> review-trial-fixes (opus; `VERDICT trial-fixes`; trial-fixes-carry.md).
- B: measure-library-members, measure-string-boolean, measure-comments -> docs/research/0343-edit-{library-members,string-boolean,comments}.md (verdict lines, `## Owner steps`)
  -> draft-edit-package (benchmark/writing/vi-edit-package-draft-0343.md, key, vi_edit_package_check.py; WM5-WM8) -> review-edit-package (opus, blind part; `VERDICT edit-package`).
- Gain to check: operand order in one call; the settled families; a draft that an apply task can use.
Next shaper:
- Owner: send ONE request with the artifact owner-steps.md of review-edit-package: the edited library members (artifacts of measure-library-members) and, if a verdict needs it,
  the before/after files of 0342-writing-direction.md. Not sent in 0343, because the measurements decide which files are needed and one LabVIEW visit is cheaper than two.
- Then the apply task (edit-package-carry.md), if at least two families are settled, with other ready work in the same graph; code tasks are `blocked_by` it.
  If LabVIEW rejects an edited library member, family 1 falls and with it most targets of the others.
- `crashed` with "nothing was kept": the work is in the artifacts (each impl task packs a tar.gz). Order a restore task as in 0340, not the work again.
- Cost checks: measure <= 4M, impl <= 8M, impl review <= 4.5M, whole slice <= 12M.

## Tried, do not repeat
- Typedef trial 0336 and project trials 0336, 0338 with their reviews done: do not repeat.
- Never order `status: partial` as a working status: a quota stop then ends the task and blocks its chain (#1476). Use `wip`.
- The applies of WP3-WP5 (#1617) and WM3/WM4 (#1626) are merged, slice 41 is done (#1616, #1643-#1645): do not repeat.
- Slices 1-41 (code) and the held-out check done: do not re-implement, re-measure or re-review any part.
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
