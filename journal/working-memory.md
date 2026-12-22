# Execution working memory

Older entries: git history of this file at f466d8c4 (Considered 0317-0320, per-slice Tried lines) and c73a86c8 (to 0277).

## Considered
- 0321 / #1450: record 0320 closed accepted (7.56M cache_read, 7-day 78%, reset 2026-12-22 19:00). Measure23 #1444 (2.26M)
  a3011368, spec23 #1445 (0.92M) 01e7db72, review #1446 opus (0.94M) NOT-CLEAR with exact texts for findings 1-7; decoding
  rules and corpus totals confirmed. Direction #1447 (3.12M) a83a82b6. Policymaker #1449: owner passed the constant-7 VI.
- 0320 / #1443: record 0319 closed accepted (12.18M). Impl22 #1437 6ad03eef, review #1438 opus CLEAR. Measure23 #1439
  crashed at its 60-turn cap. Models are now sonnet-5-6 / opus-5-6.
- 0319 / #1435: record 0318 closed accepted (14.77M). POC retry #1427 ab6206a8, review #1428 CLEAR; impl21 #1429, review
  #1430 CLEAR; spec22 fix #1431, #1432 CLEAR.

## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: measure -> write ->
  opus spec review -> ONE impl + opus review. A NOT-CLEAR review whose findings all have exact texts and whose decoding rules
  hold counts as CLEAR: paste the texts into the impl task. benchmark_ready false; product quality unmeasured.
- CLOSED: reader slices 1-22.
- OPEN thread 1, POC logic edit (Add -> Subtract): ordered in 0321. The constant edit passed the owner check on 2026-12-22 in
  LabVIEW 2026 26.1.1f1 32-bit (no broken arrow, Run shows 7, no version prompt). #1436 may still show open: treat as passed.
  Not tested: saving, other types, other VIs, normal mode. #1428 lows f1, f3-f6 (wording, tool refusals): no task of their own.
- OPEN thread 2, slice 24 `read-diagram-graph` (rank 1 of docs/research/0320-reading-direction.md): spec chain ordered in
  0321. Then rank 2 connector pane (G4), rank 3 type names (G5, G6). Array 0x40 and Variant 0x53 wait for these three.
- OPEN thread 3, primitive names (G3): census ordered in 0321; its owner steps go out as one `question`.
- OPEN thread 4, slice 23 Refnum 0x70: impl + review ordered in 0321. M:43 has a known wrong figure (64, should be 76); no action.
- OPEN thread 5, binary-VI writing benchmark: draft + review ordered in 0321. No product code for VI writing before the owner
  accepts a protocol.md change. Ask once, after the owner check of thread 1, with the carried acceptance findings below.
- Carried for that one protocol.md acceptance change: #1085 f1-f4, #1050 F2, spec N9, lineage f1, wp2-entry :91,112 `-t .`,
  N1, R2, f5 values, #981 n2, WP2 bundle. Do not edit protocol.md or its pinned files before. BLOCKED G1-G3 (R26).
- Carried test/code edits, fold into an impl that edits the file: #1336 f1 (tests/test_read_type_list_cases.py:164-169 delete
  dead corpus_file); #1327 f1 (src/lvagent/linkinfo.py:100 one blank line), f2 (tests/test_read_link_entries_cases.py:638 name
  4500 vs 4600); #1146 f1 (tests/test_read_outline_under_cases.py:204,227,251); #1172 f1/f2
  (tests/test_read_rsrc_compare_refusals.py:222-258, :32-43); #1387 f3 (S7 has no pre-slice reference, low).
  Given to impl23 (drop when its review confirms): #1438 f1, f2; #1430 f2, f3; #1355 f3.
- Later reading candidates: both heaps in one call; member compare; container size bound xmlmember.py:138-139;
  .mnu/.vit/.ctt/.gbl families; structure `--depth`; locator-length bound. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
  #1271 f1 (third check-prologue copy): shared helper only at a fourth copy; slice 24 may be that one.
- BLOCKED: native rows (capability #169); single lineage (owner material R4b); write-task coverage (owner_paths).
- Carried low (benchmark): #954 f3,f5-f7; #948 f2-f4; #964 f4; #942 f2; #920 f1; #916 f2-f4; #809 f2,f4; #763 f6.
- No-environment limit: score.py needs LABVIEW_ENVIRONMENT; the epilogue runs Verification without it (#1096).
- Owner: #618 declined human C1; #532 approved; #430 declined.

## This iteration
0321: ten tasks, five threads, no shared files between parallel tasks (graph from .session/sh/mkgraph.py by json.dump).
- 1: poc-logic (researcher) -> review-poc-logic (opus). Files docs/research/poc/logic/**, asset poc-logic-subtract.vi.
- 4: impl-reader-slice23 -> review-impl-slice23 (opus). Expected Ran 923+f skipped 81; Ran 987+f+k.
- 2: impl-reader-slice23 -> spec-measure-slice24 -> spec-write-slice24 -> review-spec-slice24 (opus). The measure waits for
  the impl because line numbers, cli.md headings and suite totals change. docs/research/0321-reading-slice24-{measurements,spec}.md.
- 3: primitive-census (researcher) -> docs/research/0321-primitive-census.md, 0321-primitive-table.py.
- 5: vi-edit-draft (benchmark) -> review-vi-edit-draft (opus). benchmark/writing/vi-edit-draft-0321.md.
Next shaper:
- review-poc-logic CLEAR -> one owner `question` (SKILL "The proof of concept" step 3: asset, release, sha256, x=7 y=3 gives 4,
  `gh` download, "completed only if all checks pass"). Do not wait for the answer.
- census done -> read accepted-limits.md, then send its owner steps as one `question`. Check that no name came from memory.
- slice 24 review CLEAR (or exact texts) -> impl + opus review; start the rank 2 spec chain after it.
- slice 23 review CLEAR -> close it. vi-edit draft CLEAR -> hold until the owner check of thread 1.
- If impl23 fails, the slice 24 chain never starts: finish impl23 first, then reorder the chain.

## Tried, do not repeat
- Slices 1-22 CLOSED (specs, impls, reviews CLEAR): do not re-implement, re-measure or re-review any part.
- Slice 23 measured (#1444) and spec values reproduced (#1446): do not re-measure Refnum rows or correct the spec.
- Direction studies 0294 (#1313) and 0320 (#1447) done; the 0320 ranks are in force until rank 3 is built.
- Wire study #1416 done: layout, linking, corpus counts; do not re-run its sweeps.
- POC retry (#1427, #1428 CLEAR, owner passed): blind description, edit_constant.py, constant-7 asset; do not redo.
- Binary edit re-check #1340: BDPW table and typeid probe settled for the 9 fixtures; do not rerun.
- POC 0093 delivered without success; no fabricated VI, corpus restart or owner wait. No session runs LabVIEW.
- Low turn caps lose work (#1275, #1391, #1439): use the role's profile cap; the skeleton file is the first action.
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
