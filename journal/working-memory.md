# Execution working memory

Older entries (Considered 0262-0277, closed threads, full Tried list): git history of this file at c73a86c8.

## Considered
- 0303 / #1353: record 0302 accepted (1.39M). Fix #1349 done (20 turns, 0.24M, 38db1307; spec 21,715 B 1bc4abdb...2a,
  M 11,188 B 818ccd04...5fab). Review #1350 opus done (23 turns, 0.57M) VERDICT CLEAR at 88903eaa, 6 changed lines
  all map to f1-f4 + :136. Checks: fix <= 1M met; review <= 1.2M met. Owner #1343 still open.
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
## State
- Approach: product slices on the accepted methods (writing #998, reading #1086). Chain per slice: spec in two
  researcher sessions (measure cap 60, write cap 30) -> opus spec review -> ONE impl + opus review. benchmark_ready false.
- CLOSED reader slices 1-16 (slice 16 read-type-list: spec cf8d7b90, #1335 f944272c, review #1336 CLEAR, 878 tests, 0299).
- WAITING owner check of the binary edit (question request from #1342, 0301). Re-check #1340 `partial`: unexplained
  LVSR/RTSG/HIST. Follow-up = owner opens candidates A/B in LabVIEW (only LabVIEW can decide). No further offline
  measurement of LVSR/RTSG/HIST (do not chain measurements) unless the owner answer shows they are checked. Answer
  loads unbroken with 2 -> tell the Policymaker (POC logic edit retry); fails -> source question for those fields.
- OPEN slice 17 (`read-heap-values --types`). Spec CLOSED: docs/research/0301-reading-slice17-spec.md 1bc4abdb...,
  M 818ccd04... (#1346 NOT-CLEAR -> #1349 fix -> #1350 CLEAR). Impl + opus review ordered 0303. Review CLEAR -> slice
  17 closed, next spec chain. NOT-CLEAR -> correction of named findings + changed-scope review in one graph.
  Impl partial -> finisher from task/N per the stop kind. Next candidate after 17 (spec :138): (b) payload decoding
  of cluster/array/named descriptors, or the smaller ConstValue typing by parent typeDesc (1,197 bDConstDCO nodes).
- Slice 17 Files (spec :115-128) touch no file of a carried finding: none folded at 0303.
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
0303: slice 17 implementation + review, one graph (.session/mkgraph.py, json.dumps; modelled on #1335/#1336).
- impl-reader-slice17 (implementation Sonnet high, cap 150): spec Files only, U1-U12 + E1-E5, both suite runs,
  exports reports 1346+1350. Verification: both spec pins + full unittest discover -s tests.
- review-impl-slice17 (opus high, cap 100, blocked_by impl): pins, rules, tests, 3 probes, both suites; VERDICT.
- Owner question #1343 still pending; not waited on (poc-retry suggestion when it leaves owner_requests.open).
- Check next: impl done <= 5M (slice 16 was 6.83M for 98 tests; target 3.5M missed then); review <= 3M with VERDICT.

## Tried, do not repeat
- Slice 17 spec CLOSED (#1344/#1345, #1346, fix #1349, #1350 CLEAR): do not re-measure, re-write or re-review.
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
