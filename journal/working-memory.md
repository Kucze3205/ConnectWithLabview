# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0302 / #1348: record 0301 accepted (4.39M). Measure #1344 done (8 turns after a quota pause; file from the first
  attempt, 74129755). Write #1345 done (50 turns, 1.13M, cd1ab820; spec 21,013 B f2f89161...9005, M 9db00c4c...0898;
  `read-heap-values --types`). Review #1346 opus (54 turns, 1.99M) VERDICT NOT-CLEAR: f1 major U11 skip/Ran counts
  (spec :103), f2 medium U3 matches by ref but --tag renumbers ref (:95), f3 low E5 tag/bytes (:113), f4 low wording
  (:37, M:19). Checks: write <= 1.8M met; review <= 3M met; measure cost unknown (first attempt lost in pause).
- 0301 / #1342: record 0300 accepted (3.38M). Re-check #1340 done (74 turns, 2.58M <= 3M met, 712cc5bd):
  docs/research/0300-binary-edit-recheck.md `Verdict: partial`. BDPW 1/2 match 9/9 (salt 0,0,0, no LIBN); ConstValue
  typeid 4 -> NumInt32 (sibling inference); candidate A differs from constant-2 only in LVSR (byte 26 + 3 md5 regions),
  RTSG GUID, HIST byte 11, name byte; candidate B (LVSR of constant-2) only RTSG/HIST/name. Candidates: release
  iter-0300 assets 1340-candidate-constant-1-separate.vi (77b3730b...), 1340-candidate-b-lvsr2.vi (15c1819d...).
- 0300 / #1339: record 0299 accepted (10.38M). Impl #1335 done (101 turns, 6.83M, f944272c merged; 878 tests env /
  846 run + 71 skip no-env; #1332 f3-f7, f9 folded). Review #1336 opus done (54 turns, 2.79M) VERDICT CLEAR at f565902c;
  f1 low (tests/test_read_type_list_cases.py:164-169 dead helper corpus_file), f2-f3 info. Checks: review <= 3M met;
  impl 6.83M > 3.5M target (missed; 98 new tests, 101 turns). Policymaker #1338: re-check before slice 17.
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-16 (slice 16 read-type-list: spec cf8d7b90, #1335 f944272c, review #1336 CLEAR, 878 tests, 0299).
- WAITING owner check of the binary edit (question request from #1342, 0301). Re-check #1340 `partial`: unexplained
  LVSR/RTSG/HIST. Follow-up = owner opens candidates A/B in LabVIEW (only LabVIEW can decide). No further offline
  measurement of LVSR/RTSG/HIST (do not chain measurements) unless the owner answer shows they are checked. Answer
  loads unbroken with 2 -> tell the Policymaker (POC logic edit retry); fails -> source question for those fields.
- OPEN slice 17 (`read-heap-values --types`, choice (a) join, 31,962/31,962 rows resolve). Spec review #1346
  NOT-CLEAR; correction + changed-scope review ordered 0302. CLEAR -> one impl (cite new spec sha256, #1086, the
  CLEAR review; fold carried findings only if the file is touched) + opus review. NOT-CLEAR again -> same
  small correction of named findings only. Next candidate after 17: (b) payload decoding (spec Gaps).
- Ranked after slice 16 (0294 study): both heaps (rank 3, low value), wire decoding = research task after rank 2.
  G5 needs a name source (capability). Do not repeat the study before slice 18 without a new question.
  #1271 f1 (third check-prologue copy): shared helper only at a fourth. Corpus has 0 .vit/.ctt/.gbl/.llb, 5 .mnu.
- Carried small findings (fold into an impl task only if it already changes the file): #1336 f1
  (tests/test_read_type_list_cases.py:164-169 delete dead corpus_file); #1327 f1
  (src/lvagent/linkinfo.py:100 add one blank line), f2 (tests/test_read_link_entries_cases.py:638 name 4500 vs 4600);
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
- Owner: #618 declined human C1; #532 approved; #430 declined. 0301: question to open the #1340 candidates.
- docs/**/__pycache__: none at 0294 (one-time cleanup of #1019 no longer needed).

## This iteration
0302: correction + changed-scope review of the slice 17 spec, one graph (.session/mkgraph.py, json.dumps).
- spec-fix-slice17 (researcher Sonnet high, cap 40): fix #1346 f1-f4 only, inputs 1346 artifacts, exports report 1346.
  Verification: spec <= 25 KB, no '71 + e', no 'unfiltered call at the same'.
- spec-fix-review-slice17 (opus, cap 40): diff vs f2f89161/9db00c4c, rerun only named probes, pins both sha256.
- Owner question #1343 (open the #1340 candidates in LabVIEW) still pending; not waited on.
- Check next: fix <= 1M and done; review <= 1.2M with VERDICT; CLEAR -> order slice 17 impl + review.

## Tried, do not repeat
- Slice 17 rules/rows/counts/Files verified by #1346 (corpus 442 files, pylabview 2nd method): do not re-measure.
- Binary edit re-check #1340 (0300): BDPW table and typeid probe settled for the 9 fixtures; do not rerun them.
- Slice 16 CLOSED (spec #1330/#1331 + #1332 CLEAR, impl #1335, review #1336 CLEAR): do not redo any part.
- Direction study 0294 done (#1313): do not repeat before slice 18 without a new question.
- Slice 15 CLOSED (spec #1316/#1321 + #1322 CLEAR, impl #1326, review #1327 CLEAR): do not redo any part.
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
