# Policy working memory

Updated by Policymaker #1496 (iteration 0326). Earlier texts are in git: #1480 at `git show
4889c663:policy/working-memory.md`, #1449 at `git show 0eb7e3b6:policy/working-memory.md`, #986-#1425 at `git show 76100ed5:policy/working-memory.md`, #687-#974 at
`git show 5a81b22c:policy/working-memory.md`. Read them only for a reconsidered decision or a contradiction.

## Owner note 2026-12-22 (sessions cannot read owner comments, so it is here)

- Cadence: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). Do not set a daily
  cap from projections on the old limits.
- POC constant edit: `poc-retry-constant-7.vi` (sha256 bf3cdbcf...8572, minimal rule) passed all three checks in LabVIEW 2026
  26.1.1f1 32-bit, fetched with `gh`. #1343 candidates A and B also load and run. Not tested: saving, other value types,
  other VIs, `normal` mode. #1436 still shows `pending`: treat it as passed.

## Current: Policymaker #1496, iteration 0326 (trigger: new session suggestions), pass 1

- Considers records 0324-0325 (both accepted) and reports #1481-#1494.
- Checks of #1480: slice 25 built, review #1490 CLEAR; acceptance draft reviewed (#1486) and fixed (#1494); #1463 and #1464 still
  open; no session hit the subscription limit in 0324-0325, so the `wip` restart rule is still untested. Spec cost check FAILED:
  slice 25 measure + write 6.16M, slice 26 12.74M (#1491 8.02M, #1492 4.72M), limit 6M.
- DECISION, slice chain cut from five sessions to three (measure -> implement -> review) for every slice after 26. The spec
  chain of slice 26 used 15.8M with its review #1493; code and review of slice 25 used 2.7M (#1489, #1490). Reviews #1467, #1484 and
  #1493 found no wrong decoding rule, only bounds, texts and missed files. #1493 even built the whole slice in a scratch copy
  to check its spec. No owner document asks for a separate spec: `benchmark/protocol.md` and `docs/perpetua/` ask for the accepted
  method and an independent review, which stay. The measurements file is now the contract (limit 20 KB).
  Risk: a wrong decoding rule is found after the merge, not before. Check on the first slice in this form: whole slice <= 12M
  and no wrong decoding rule in its review. One wrong rule -> add a short opus review of `## Layout rule` and `## Test values`
  before the implementation; do not bring back the 25 KB spec.
- AUDIT ORDERED (0326, streams #1482, #1491, #1492). New question under the #1218 stop rule: why one measure task used 2.4 times
  another, and what #1492 had to look up again. Its answer shapes the next measuring task; no slice is measured before the trial.
- LICENCE for the VI-edit fixtures (suggestion 31ceacbe, handled): one `question` to the owner with one exact line, or the owner's own file
  `docs/research/poc/pair/fixtures-licence.txt`. The apply script ran with that line on a clone under `/tmp`: `applied`. The narrow
  permission is on purpose: an open licence is the owner's to choose. The cases are in the orchestrator skill.
- Orchestrator priority: slice 26 implementation with the exact texts of #1493, the blind trial in the same graph, owner answers.
  Skill 33.8 -> 32.9 KB (the POC logic recipe is delivered and removed).
- Quota: 7-day 8% after 0325 (resets 2026-12-29), 5-hour 89% at its end. No cap (owner). A limit stop costs time, not work.
- Checks at the next trigger: audit 0326 -> adjust the measuring task; slice 26 merged; trial result and its ranking; answers to
  #1463, #1464 and the licence question.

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
