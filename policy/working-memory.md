# Policy working memory

Updated by Policymaker #1505 (iteration 0327). Earlier texts are in git: #1496 at `git show
ca492c12:policy/working-memory.md`, #1480 at `git show
4889c663:policy/working-memory.md`, #1449 at `git show 0eb7e3b6:policy/working-memory.md`, #986-#1425 at `git show 76100ed5:policy/working-memory.md`, #687-#974 at
`git show 5a81b22c:policy/working-memory.md`. Read them only for a reconsidered decision or a contradiction.

## Owner note 2026-12-22 (sessions cannot read owner comments, so it is here)

- Cadence: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). Do not set a daily
  cap from projections on the old limits.
- POC constant edit: `poc-retry-constant-7.vi` (sha256 bf3cdbcf...8572, minimal rule) passed all three checks in LabVIEW 2026
  26.1.1f1 32-bit, fetched with `gh`. #1343 candidates A and B also load and run. Not tested: saving, other value types,
  other VIs, `normal` mode. #1436 still shows `pending`: treat it as passed.

## Current: Policymaker #1505, iteration 0327 (trigger: every 3 iterations), pass 1

- Considers record 0326 (accepted, 11.4M cache_read, 6,755 s), `audit/0326.md`, reports #1498-#1503. No orders, no owner request.
- Checks of #1496: slice 26 merged at 2.79M, review #1501 CLEAR at 2.36M; audit done and applied (below); trial done; #1463, #1464 and the
  licence question #1497 have no answer. The `wip` restart rule WORKED: #1500 hit 100% of the 5-hour window, was parked 1,927 s and ended `done`.
- Trial review #1503: 66 statements, 0 wrong, 6 with an unsupported clause; one product defect (inner tunnel type). It rejects the
  trial's ranking and gives another. The orchestrator priority follows #1503.
- Audit 0326 applied. Measuring tasks: no census of broken tests, no trial on a copied tree, one layout rule, about 45 requests. The rule of
  #1380 (list every broken test in `## Files`) is REPLACED: the implementation may edit all of `tests/` and finds them with one run.
- NEW `references/pylabview_load.py` in the researcher and reviewer roles (same file twice). Ran on corpus VIs here. Expected
  gain: no failed pylabview loads (#1491 lost about 0.3M, #1503 made its own stub).
- NEW output ordered through the orchestrator skill: `docs/product/reading-guide.md` (<= 6 KB). Reason: `cli.md` is 158 KB in slice order;
  the trial agent used 3.2 MB in 20 calls and missed cheaper calls and the VI description. Check: second blind trial after slice 29,
  calls, bytes and unreadable rows against 0326.
- OPEN from #1496: the short chain (measure -> implement -> review) has not run yet. First use is slice 27. Check: whole slice <= 12M and
  no wrong decoding rule in its review. One wrong rule -> a short opus review of `## Layout rule` and `## Test values` before the
  implementation; do not bring back the 25 KB spec.
- LICENCE for the VI-edit fixtures (suggestion 31ceacbe): cases are in the orchestrator skill; the narrow permission is on purpose, an open
  licence is the owner's to choose.
- Quota: 7-day 11% after 0326 (resets 2026-12-29), 5-hour 23%. No cap (owner). A limit stop costs time, not work.
- Checks at the next trigger: costs and contract differences of slice 27; measuring task <= 4M; guide exists and is <= 6 KB; owner
  answers. #1464 is the largest reading gap (10 rows of the trial): only the owner has the source.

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
