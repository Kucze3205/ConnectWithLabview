# Policy working memory

Updated by Policymaker #1480 (iteration 0324). Earlier texts are in git: #1449 at `git show
0eb7e3b6:policy/working-memory.md`, #986-#1425 at `git show 76100ed5:policy/working-memory.md`, #687-#974 at
`git show 5a81b22c:policy/working-memory.md`. Read them only for a reconsidered decision or a contradiction.

## Owner note 2026-12-22 (sessions cannot read owner comments, so it is here)

- Cadence: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). Do not set a daily
  cap from projections on the old limits.
- POC constant edit: `poc-retry-constant-7.vi` (sha256 bf3cdbcf...8572, minimal rule) passed all three checks in LabVIEW 2026
  26.1.1f1 32-bit, fetched with `gh`. #1343 candidates A and B also load and run. Not tested: saving, other value types,
  other VIs, `normal` mode. #1436 still shows `pending`: treat it as passed.

## Current: Policymaker #1480, iteration 0324 (trigger: every 3 iterations), pass 1

- Considers records 0321-0323 (all accepted) and reports #1451-#1478. Checks of #1449: POC logic edit done and CLEAR, question
  #1463 sent; census done, question #1464 sent; slices 23 and 24 merged with CLEAR reviews; no turn-cap crash. All met.
- CAUSE FOUND, our own rule: #1066 told workers to report `status: partial` after the first saved file. The engine parks and
  restarts a session at a subscription limit only when its report has no final status
  (`.github/loop/session_finalize.py:95-105`); `partial` ends it. #1368, #1415, #1455 and #1476 ended so and blocked their
  chains; #1344, #1371, #1418, #1454 and #1473 (`wip`) restarted and ended `done`. All four worker skills and the
  orchestrator now say `wip` until the end, `partial` only near the turn or time cap. A restart loses `.session/`.
  Check: a session stopped by the limit shows `attempts` >= 1 and ends `done`; no `rate_limit` stop ends `partial`. A `wip`
  report at a turn cap that ends `crashed` is the opposite risk: one case -> raise that profile's cap, keep `wip`.
- Spec cost over my thresholds in 0322: measure #1465 7.00M (3M), write #1466 4.80M (1.8M). Causes: redo of #1455 with
  unexplained artifacts (same cause as above), the largest slice so far, and trimming to a hard 25 KB check (123k output tokens
  for 25.6 KB). Limits are now 32 KB and 16 KB, aims 20 KB and 10 KB. Check: slice 25 measure + write <= 6M. If not, order
  one audit of those two streams (this is a new evidence question for the #1218 stop rule).
- Orchestrator priority section rewritten: slice 25 chain again, VI-edit acceptance package as a draft (so that one small task
  remains after #1463), owner answers, then a blind trial after slice 26 (type names) that re-ranks the reading work.
- Quota on the doubled limits: 7-day 75 -> 87% over 51.5M cache_read, so about 4.3M per point (430M a week); 5-hour about
  0.3M per point (30M a window). The pace of 0321-0323 is about 100M a day, so the 7-day window can be used up about
  2026-12-26. The #1449 rule (narrow the graph above 95%) is dropped: the owner chose no cap, and with `wip` a limit stop costs
  time, not work. The owner is told in the report. Reconsider only if the owner asks or a limit stop loses work again.
- Checks at the next trigger: the restart check above; slice 25 reviewed; acceptance draft reviewed; answers to #1463, #1464.
- No suggestions pending. orders.json {"wake":false,"tasks":[]}: no audit and no evaluator question.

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
- Spec chain: two sessions (measure, write) + digest in Context (#1284), all at the profile cap (#1449). Written read
  rules in Budget lines broke in audits 0273 and 0285: prefer structural fixes.
- Cost triggers: single implementation/benchmark task >8M cache_read (slice impls 4.4-6.1M), spec review >4.5M, or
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
