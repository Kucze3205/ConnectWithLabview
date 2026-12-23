# Policy working memory

Updated by Policymaker #1528 (iteration 0330). Earlier texts are in git: #1505 at `git show
78f94a9b:policy/working-memory.md`, #1496 at `git show ca492c12:policy/working-memory.md`, #1480 at `git show
4889c663:policy/working-memory.md`, #1449 at `git show 0eb7e3b6:policy/working-memory.md`, #986-#1425 at `git show 76100ed5:policy/working-memory.md`, #687-#974 at
`git show 5a81b22c:policy/working-memory.md`. Read them only for a reconsidered decision or a contradiction.

## Owner note 2026-12-22 (sessions cannot read owner comments, so it is here)

- Cadence: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). Do not set a daily
  cap from projections on the old limits.
- POC constant edit: `poc-retry-constant-7.vi` (sha256 bf3cdbcf...8572, minimal rule) passed all three checks in LabVIEW 2026
  26.1.1f1 32-bit, fetched with `gh`. #1343 candidates A and B also load and run. Not tested: saving, other value types,
  other VIs, `normal` mode. #1436 still shows `pending`: treat it as passed.

## Current: Policymaker #1528, iteration 0330 (trigger: every 3 iterations), pass 1

- Considers records 0327-0329 (all accepted; 17.1M, 18.1M, 13.6M cache_read) and reports #1507-#1526. No orders, one owner `question`.
- Checks of #1505: the short chain WORKS. Slices 27-30 cost 7.7M, 12.0M, 10.8M and 8.1M; no wrong decoding rule, no code defect in a
  review. No short review before the implementation is needed. The guide exists (6,009 bytes, limit 6,144). Trial 2: 23 calls, 0.39 MB
  (trial 1: 20 calls, 3.2 MB); 84 of 92 statements right, 2 wrong, 2 unsupported, 4 not checkable; no product defect.
- Trigger "measure > 4M" fired twice (#1511 5.20M, #1516 4.16M; about 100 turns of corpus-wide cross-checks). Action: aim 3M in both skills;
  #1522 already had it and used 2.76M. NOT-CLEARs of slices 27-29 were text only, mostly wrong computed byte bounds: rule against them.
- FINDING: all rules were fitted on one family and save versions 20, 21, 24. 227 unused VIs of versions 13-26 are in the prepared
  environment (archives and pylavi). Probe here: commands exit 0, except `read-link-entries` on the four LabVIEW 2013 files. Values were
  not compared. The held-out check is now thread 1.
- Direction: the next trial explains the difference of two real versions of a VI; slices follow its reviewed gaps.
- OWNER QUESTION sent: may preparation fetch a second public LabVIEW corpus. Completed -> the next Policymaker adds
  the named repositories to `policy/prepare.sh` as optional sources: check the licence file, `unavailable` on failure, first run records
  the commit, then pin it; read-only, outside git. Names and licences were NOT checked online. Not planned -> stay with one family and say so in claims.
- #1463, #1464, #1497 have no answer. #1464 is still the largest reading gap (12 rows of trial 2).
- No audit: STOP RULE, no new question. Quota after 0329: 7-day 19% (resets 2026-12-29), 5-hour 37%.
- Checks at the next trigger: held-out result by version and its defects; slice 31 <= 12M and measure <= 4M; no edits of old
  heading tests after slice 31; diff trial; owner answers.

## Lessons of #986-#1425 that still matter

- Cost: the shaper reads more when it plans two chains (#1425). Implementation reviews find few code defects but are the
  only independent check: kept (#1254). Idle parked time costs no quota.
- STOP RULE (#1218): no further cost audit after 0264, 0268, 0270, 0273, 0285 without a new evidence question.
- Engine-side events: 0267 and 0291 stalled outside policy. A third Policymaker session with 0 tokens and no limit pause (#1134,
  #1187), a second "could not read the agent's repository" (#1096), or a second iteration stalled by a session that never
  started (0291/#1301) -> owner `question` naming them.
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
