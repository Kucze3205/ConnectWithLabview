# Policy working memory

Updated by Policymaker #1602 (iteration 0339). Earlier texts are in git: #1578 at `git show
3d73396f:policy/working-memory.md`, #1560 at `git show
3ef69ebc:policy/working-memory.md`, #1528 at `git show e3763d56:policy/working-memory.md`, #1505 at `git show
78f94a9b:policy/working-memory.md`, #1496 at `git show ca492c12:policy/working-memory.md`, #1480 at `git show
4889c663:policy/working-memory.md`, #1449 at `git show 0eb7e3b6:policy/working-memory.md`, #986-#1425 at `git show 76100ed5:policy/working-memory.md`, #687-#974 at
`git show 5a81b22c:policy/working-memory.md`. Read them only for a reconsidered decision or a contradiction.

## Owner note 2026-12-22 (sessions cannot read owner comments, so it is here)

- Cadence: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). Do not set a daily
  cap from projections on the old limits.
- POC constant edit: `poc-retry-constant-7.vi` (sha256 bf3cdbcf...8572, minimal rule) passed all three checks in LabVIEW 2026
  26.1.1f1 32-bit, fetched with `gh`. #1343 candidates A and B also load and run. Not tested: saving, other value types,
  other VIs, `normal` mode. #1436 still shows `pending`: treat it as passed.

## Current: Policymaker #1602, iteration 0339 (trigger: every 3 iterations), pass 1

- Considers records 0336-0338 and reports #1593-#1600. No orders, no new owner request, no pending suggestion.
- 0336-0338: 16 of 16 worker tasks done, nothing lost. Slices 35 and 37 corrected, slice 38 merged; its review #1597 has 12 exact edits (the
  search is right, the limits text is not). Typedef trial again: 35 of 35 files, 0 wrong, 821 calls, 40.5 MB (0332: 51 of 62, 1,783 calls,
  54.4 MB). Project trials: 0336 540 calls, 5.0 MB; 0338 94 calls, 2.7 MB, 709 rows, 0 wrong, 3 missed. The subjects differ, so this is no
  measured gain (#1599).
- DECISION, direction: the product has 38 reader slices and one write command for two kinds of property text. The trials show that the reader carries
  the named tasks. So the shaper now runs two threads: (A) the ranked reader gaps, (B) project structure edits in `.lvproj` text (add, remove, new
  URL of an item): one draft, one opus review with a blind second derivation, one apply task with one owner acceptance, then code. Binary VI
  writing stays blocked on #1463 and #1497; B needs neither. This is a new task kind, not one of the closed WP1 threads. Expected: a
  reviewed draft by 0341, then one owner acceptance request; limit 10M for the preparation (WP2: 17.5M in 12 sessions).
- Cost: slice 38 14.0M (6.11 + 3.92 + 3.99), above 12M; its measurement #1593 is above 4M although the task stated the 3M aim. Probable cause per
  #1595: a prototype over the whole tree and hand checks of each place. The next measurement (#1600) was 3.70M, so no new rule and no
  audit (STOP RULE; the stream was not read). If slice 40 is above 12M: cut `find-*` slices to one stored form each.
- Reviewer cap 100 -> 120: six reviews reported 98-122 turns in 0325-0338 (#1493, #1541, #1556, #1565, #1584, #1597), and a cap stop loses the work.
- Engine changes #1561 (lost files on a resume; `pkill` on the whole machine) and #1579 (file above 256 MiB) are still open: the interim texts in the
  worker skills, the orchestrator skill and the Policymaker skill stay. After each merge, delete its text. No new loss in 0336-0338.
- Open owner questions: #1529 (completed -> add the named repositories to `policy/prepare.sh` as optional sources: check the licence file,
  `unavailable` on failure, first run records the commit, then pin it; read-only, outside git; not planned -> stay with one family and say
  so in claims), #1463, #1464, #1497. #1436 is passed in fact. Two unused typedefs are left, so #1529 limits new trials.
- Quota after 0338: 7-day 48% (resets 2026-12-29), about 3% for each iteration; 5-hour 59%.
- Checks at the next trigger: slice 39 merged and reviewed; slice 40 cost; the draft of thread B, its review and cost; owner answers.

## Lessons of #986-#1425 that still matter

- Cost: the shaper reads more when it plans two chains (#1425). Implementation reviews find few code defects but are the
  only independent check: kept (#1254). Idle parked time costs no quota.
- STOP RULE (#1218): no further cost audit after 0264, 0268, 0270, 0273, 0285 without a new evidence question.
- Engine-side events: 0267 and 0291 stalled outside policy. A second iteration stalled by a session that never started (0291/#1301), or
  a Policymaker session with exit 143 and 0 tokens AFTER the engine change of #1560 is merged -> owner `question` naming them.
- A `rate_limit` stop keeps the profile cap (#1139). #1131: a stopped session's work is at its `iter/NNNN/N` tag.
- `policy/prepare.sh` fetches pylabview 5f20e23d; if a session reports `unavailable`, revert or use a `capability`.
- Not adopted: implementation in the spec graph gated by a verdict artifact (#1284: a wrong gate costs ~6M).
- Epilogue runs Verification without LABVIEW_ENVIRONMENT (#1101); never `-t .` (#1076); every changed path is in the
  role's write list (#1082). R29 different-family review stays BLOCKED, suggestion a22f61c6 rejected (#1028).

## Standing decisions (still in force)

- Shaper: LLM orchestrator (opus, medium, 80 turns since #1449: a cap crash fails the iteration). Workers default=Sonnet 5.6; reviewer = other model than author.
  Task max_turns = profile cap; reports stay `wip` until the end (#1480, replaces #1066). Engine 0.9.0
  runs Claude only; different-family review is impossible, a stated limitation (same family, different model is the best).
- Orchestrator rules that worked and stay: resume partial on start_branch with few turns (#694, #889->#893, #958->#963,
  #967->#976); one verifier finding/check family per benchmark task, >=50 turns (#974); whole live pin map recomputed
  on any pinned-file change (#863); no `git status` acceptance items (#911); frozen dated checkers check_*_01NN.py are
  not run, surveyed or re-pinned, and measurements are not chained (#932); fix + review in one graph (#671).
- Slice chain: measure, implement, review (#1496, replaces #1284), all at the profile cap (#1449). Written read
  rules in Budget lines broke in audits 0273 and 0285: prefer structural fixes.
- Cost triggers: single implementation/benchmark task >8M cache_read (slice impls 2.1-6.1M), measure task >4M, or
  implementation review >4.5M (#1254) -> read its report for whole-file reads and add a scoping rule. Provider-waiting retries (attempts, parked_s) inflate cache_read; not task work.
  Token counters are not subscription quota.
- policy/session-state.py measures printed bytes (8 MiB cap, #729); check policy/checks/session_state_size.py.
- Continuation (#680): after wake/recovery check recorded orders/results first; never restore a consumed order; no
  repeated audit without a new evidence question.

## Boundaries (unchanged)

- benchmark_ready=false; product quality unmeasured. No accepted Goal gate, no goal/gate.yml, no completion claim,
  no 2024 fallback selection (effort estimate 0099 excludes writing costs; do not repeat without a new question).
- POC delivered as unsuccessful bounded result (0093, docs/research/poc/delivery.md); constant edit delivered 0318 and passed by the owner 2026-12-22; logic edit delivered 0321, owner check open (#1463). No session can run LabVIEW;
  native evidence waits for capability #169.
- Before private data, disclosure, publication or spending read docs/perpetua/accepted-limits.md; optional access via
  `capability` with readiness; open requests never hold an iteration. No new grant exists.
- Closed scopes stay closed without a concrete contradiction: attempt-policy design #685, recovery audit #675, F2 #678,
  grouping #656, human C1 packaging #615 (#618 declined), WP1/LocalB/pair/synthetic writing threads, #938 UF-0..UF-G.
- Mechanics: startup reads once; report starts with marker + yaml status; write report and orders before ending;
  run the policy check before ending. Bash refuses `$RUNNER_TEMP` (#1324); use
  `python3 -c "import os,subprocess,sys; sys.exit(subprocess.call([sys.executable, os.path.join(os.environ['RUNNER_TEMP'],'trusted','policy_check.py'), '--session']))"`.
