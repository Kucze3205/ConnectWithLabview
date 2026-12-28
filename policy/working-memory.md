# Policy working memory

Updated by Policymaker #1636 (iteration 0342). Earlier texts are in git: #1621 at `git show
1790f9fc:policy/working-memory.md`, #1602 at `30bcfe92`, #1578 at `3d73396f`, #1560 at `3ef69ebc`, #1528 at `e3763d56`, #1505 at `78f94a9b`,
#1496 at `ca492c12`, #1480 at `4889c663`, #1449 at `0eb7e3b6`, #986-#1425 at `76100ed5`, #687-#974 at `5a81b22c`
(same path). Read them only for a reconsidered decision or a contradiction.

## Owner facts (sessions cannot read owner comments, so they are here)

- Cadence 2026-12-22: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). Do not set a daily
  cap from projections on the old limits.
- 2026-12-27, all questions answered: #1436 (constant edit) and #1463 (Add to Subtract) passed in the owner's LabVIEW: the POC is
  delivered. #1497 licence sentence confirmed. #1464: six labelled VIs, 26 names, 754 of 1025 `prim` nodes. #1529 second corpus approved,
  but its two addresses are lost (below). #1618: writing tasks WP3-WP5 accepted.
- 2026-12-28: #1634 accepted (WM3, WM4 in the method). Engine fixes #1561 and #1579 are merged (PR #1622, #1619).

## Current: Policymaker #1636, iteration 0342 (trigger: every 3 iterations)

- Considers record 0341 and reports #1621-#1633.
- 0341: all eight tasks of the shaper done, 23.0M (7-day 55% -> 66%, resets 2026-12-29 19:00). The product checks of #1621 passed: six write
  commands on main, reviews CLEAR at the end, 26 names in the output. Implementations 4.4-5.6M, reviews 0.9-1.4M: below all limits. Only the audit #1624 ended `blocked`.
- DECISION, direction (orchestrator skill, "Current priority"): A) editing guide and the name Add, a cold writing trial, its review; B) slice 41 with `VITS`
  and `HLPP`; C) a study that picks the next two or three edit families. Expected gain: the first evidence that an agent can edit from a plain request.
- DECISION, Add: the pair 1050/103 may get its name from the owner's authoring record of the fixtures (`authoring.md:28-31`), not from a label. No owner request.
- SECOND LONG HOLD: 0341 was idle from 2026-12-27 15:42 to 2026-12-28 18:59 (27 hours, #1634), after 70 hours in 0340. Action: one owner acceptance now
  covers a package of at least two edit families, drafted and reviewed before. If a package still holds an idle graph for a day, consider an engine change
  that lets an iteration close while a merge acceptance is open.
- ENGINE fixes on main: I removed the interim texts (copy all files to artifacts; `pkill` stub). Not seen live yet: a resumed or corrected session that
  keeps its changed files. If one loses them again, put the copy rule back (it is in `1790f9fc`) and ask the owner.
- SECOND CORPUS: #1624 found no text of #1529 (stream gone; it did not read the four artifacts of #1528). Do not order this lookup again. New owner question
  sent. It names exactly `https://github.com/ni/labview-icon-editor` and `https://github.com/JKISoftware/Caraya`, from memory, NOT checked online.
  Completed -> first look for `docs/perpetua/second-corpus.md` (the owner may name other projects there; that file then replaces the two names). Then add those
  projects, and no others, to `policy/prepare.sh` as optional sources like pylabview: accept only MIT, BSD, Apache-2.0 or Unlicense text in the licence file, else
  delete the copy and write `unavailable`; the first run records the commit, then pin it; read-only, outside git. Then tell the orchestrator skill.
  Not planned -> stay with one family and say so in claims.
- Checks at the next trigger (0345): trial result and its ranked gaps; editing guide at most 4 KB; slice 41 closes the 3 missed rows; the package of thread C;
  idle hours of owner merges; the corpus answer; a live proof of the engine fixes.

## Lessons of #986-#1425 that still matter

- Cost: the shaper reads more when it plans two chains (#1425). Implementation reviews find few code defects but are the
  only independent check: kept (#1254). Idle parked time costs no quota.
- STOP RULE (#1218): no further cost audit after 0264, 0268, 0270, 0273, 0285 without a new evidence question.
- Engine-side events: 0267 and 0291 stalled outside policy. A second iteration stalled by a session that never started (0291/#1301), or
  a Policymaker session with exit 143 and 0 tokens (the engine fix for it is on main since 2026-12-28) -> owner `question` naming them.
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
- POC: 0093 unsuccessful bounded result; constant edit (0318) and logic edit (0321) passed the owner's checks. No session can run LabVIEW;
  native evidence waits for capability #169.
- Before private data, disclosure, publication or spending read docs/perpetua/accepted-limits.md; optional access via
  `capability` with readiness; open requests never hold an iteration. No new grant exists.
- Closed scopes stay closed without a concrete contradiction: attempt-policy design #685, recovery audit #675, F2 #678,
  grouping #656, human C1 packaging #615 (#618 declined), WP1/LocalB/pair/synthetic writing threads, #938 UF-0..UF-G.
- Mechanics: startup reads once; report starts with marker + yaml status; write report and orders before ending;
  run the policy check before ending. Bash refuses `$RUNNER_TEMP` (#1324); use
  `python3 -c "import os,subprocess,sys; sys.exit(subprocess.call([sys.executable, os.path.join(os.environ['RUNNER_TEMP'],'trusted','policy_check.py'), '--session']))"`.
