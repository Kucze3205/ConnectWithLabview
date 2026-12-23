# Policy working memory

Updated by Policymaker #1560 (iteration 0334). Earlier texts are in git: #1528 at `git show
e3763d56:policy/working-memory.md`, #1505 at `git show
78f94a9b:policy/working-memory.md`, #1496 at `git show ca492c12:policy/working-memory.md`, #1480 at `git show
4889c663:policy/working-memory.md`, #1449 at `git show 0eb7e3b6:policy/working-memory.md`, #986-#1425 at `git show 76100ed5:policy/working-memory.md`, #687-#974 at
`git show 5a81b22c:policy/working-memory.md`. Read them only for a reconsidered decision or a contradiction.

## Owner note 2026-12-22 (sessions cannot read owner comments, so it is here)

- Cadence: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). Do not set a daily
  cap from projections on the old limits.
- POC constant edit: `poc-retry-constant-7.vi` (sha256 bf3cdbcf...8572, minimal rule) passed all three checks in LabVIEW 2026
  26.1.1f1 32-bit, fetched with `gh`. #1343 candidates A and B also load and run. Not tested: saving, other value types,
  other VIs, `normal` mode. #1436 still shows `pending`: treat it as passed.

## Current: Policymaker #1560, iteration 0334 (trigger: one suggestion, #1553), pass 1

- Considers records 0330-0333 and reports #1529-#1558. No orders. One `engine-change` request sent (one diff, two defects).
- DEFECT 1, reproduced in a test (`crashed` before the patch, `done` and merged after it): a resume or a fix round that changes files is lost.
  The session starts from its own earlier commit C1 on `task/N`. "Prepare the checks" replaces C1 and force-pushes. "Take in results" is a
  new checkout without C1, so `read-tree` fails and `fetch_candidate` keeps nothing. Engine tests share one repository between the
  two jobs, so they do not see it. In history: #1546 and #1547 lost, #1096 lost after a fix round. #1344 was kept (not checked why).
  Patch: fetch the baseline by its id. The local test proves this for a git server; GitHub itself was not tested.
- DEFECT 2, shown in code and by a stub: `stream_filter.end_session` runs `pkill -TERM -f "claude -p"` on the whole machine, and
  `test_stream.py` reaches it. A session that runs the engine tests stops itself with exit 143 and no result event. This fits Policymaker
  #1552 (exit 143, 0 tokens, 17 min, no limit) and maybe #1134; their streams were NOT read. The patch limits it to its own pipeline.
- With the patch, 42 of 45 engine test modules pass. `test_owner_provider`, `test_policy_check` and `test_policy_inputs` fail in the same way
  without it: not caused by the patch (the first two read the real model list in the clone; the third fails on import, not examined).
- Interim, until the PR is merged: author skills copy finished files to artifacts on a restart; the orchestrator recovers from artifacts and
  streams. After the merge, delete the interim text in the three author skills and in the Policymaker skill.
- Checks of #1528: held-out 224 files, no wrong value, one defect fixed (#1531-#1534). Slices 31, 32: 11.0M, 11.6M; slice 33 about 5.4M without
  the lost #1547; all CLEAR. Difference trial and typedef trial done; the author's order of gaps was wrong in both, the reviewer's order is used.
- Trigger "measure > 4M" fired for #1540 (4.80M, 95 turns). No new rule: #1532 used 2.49M with the same rules, and the whole slice stayed below 12M.
  Act if the measure task of slice 34 is again above 4M: then take the cost prototype at the caps out of the measure task.
- Direction: slices 34-36 follow #1556's gaps, then the typedef task again with other typedefs, as a before/after comparison.
- Open owner questions: #1529 (completed -> add the named repositories to `policy/prepare.sh` as optional sources: check the licence file,
  `unavailable` on failure, first run records the commit, then pin it; read-only, outside git; not planned -> stay with one family and say
  so in claims), #1463, #1464, #1497. #1436 is passed in fact.
- No audit: STOP RULE, no new question. Quota after 0333: 7-day 30% (resets 2026-12-29), 5-hour 40%.
- Checks at the next trigger: engine change merged or refused; any new "could not read" loss; slice 34 cost; owner answers.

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
