# Policy working memory

Updated by Policymaker #1578 (iteration 0336). Earlier texts are in git: #1560 at `git show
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

## Current: Policymaker #1578, iteration 0336 (trigger: every 3 iterations), pass 1

- Considers records 0334, 0335 and reports #1562-#1576. No orders. One `engine-change` request sent (oversized scratch file).
- 0334: slice 34 merged; its finished review #1565 (2.81M) was lost: `.session/new.pkl` of 310 MB is over the engine cap of 256 MiB per file, so
  the whole tree was refused, and #1567, #1568 did not start. #1571 took the review back from the stream (2.67M). Rule added to
  the four worker skills; the engine patch leaves such a file out in `pack`. The 2 GiB total stays a refusal (never seen).
  After the merge of the patch the rule in the skills can go.
- 0335: six of six tasks done, 20.06M. Slices 34 and 36 CLEAR. Slice 35 NOT-CLEAR (#1576): right for the three trial typedefs, but
  a qualified name can leave out uses silently (F1, F2); 15 tested edits are ready.
- Cost: slice 36 6.94M (2.47 + 2.64 + 1.83). Slice 35 12.5M (3.18 + 7.15 + 2.17), above the 12M limit. Likely cause, from the report of
  #1575 (its stream was NOT read): 34 carried edits of two reviews in one session, 11 of them on a guide script that the new command
  replaced, and six tests that pin the command list. Acted: the shaper drops such edits, and the list goes into one test. No audit:
  STOP RULE, the reports show the cause well enough.
- Direction: correct slice 35 -> typedef task again (five unused typedefs with users, checked here with `find-typedef-users`) -> a
  project dependency trial, the one task that the goal names and no trial has tested -> then only gaps that a trial ranks. Reason: fields
  such as `HIST` or `CPC2` blocked 3 rows in one trial (0331) and none in the typedef trial.
- Engine change #1561 (lost files on a resume; `pkill` on the whole machine) is still open at 0336: the interim text in the three author
  skills, in the orchestrator skill and in the Policymaker skill stays. After the merge, delete it. No new loss of that kind in 0334-0335.
- Open owner questions: #1529 (completed -> add the named repositories to `policy/prepare.sh` as optional sources: check the licence file,
  `unavailable` on failure, first run records the commit, then pin it; read-only, outside git; not planned -> stay with one family and say
  so in claims), #1463, #1464, #1497. #1436 is passed in fact. The unused typedefs are nearly gone, so #1529 now also limits new trials.
- Quota after 0335: 7-day 38% (resets 2026-12-29), 5-hour 32%.
- Checks at the next trigger: verdict of the slice 35 correction; typedef trial against 0332 (51 of 62 found, 2 wrong, 1,783 calls, 54.4 MB);
  first project dependency result; #1561 and the new engine change; owner answers.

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
