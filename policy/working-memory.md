# Policy working memory

Updated by Policymaker #1621 (iteration 0341). Earlier texts are in git: #1602 at `git show
30bcfe92:policy/working-memory.md`, #1578 at `3d73396f`, #1560 at `3ef69ebc`, #1528 at `e3763d56`, #1505 at `78f94a9b`,
#1496 at `ca492c12`, #1480 at `4889c663`, #1449 at `0eb7e3b6`, #986-#1425 at `76100ed5`, #687-#974 at `5a81b22c`
(same path). Read them only for a reconsidered decision or a contradiction.

## Owner facts (sessions cannot read owner comments, so they are here)

- Cadence 2026-12-22: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). Do not set a daily
  cap from projections on the old limits.
- 2026-12-27, all questions answered: #1436 (constant edit) and #1463 (Add to Subtract) passed in the owner's LabVIEW: the POC is
  delivered. #1497 licence sentence confirmed. #1464: six labelled VIs, 26 names, 754 of 1025 `prim` nodes. #1529 second corpus approved.
  #1618: writing tasks WP3-WP5 accepted. #1561 and #1579 completed, but NOT applied (next section).

## Current: Policymaker #1621, iteration 0341 (trigger: suggestion of #1611)

- Considers records 0339-0340 and reports #1611-#1617.
- 0340: six of six done, 14.1M. Slice 39 10.0M and slice 40 9.6M in all, below 12M. Slice 40 has one wrong key (F1, exact fix in
  `iter-0340/1615-slice40-carry.md`). Thread B: draft to accepted method in two iterations, 7.4M (limit 10M). Its form (one draft, one opus
  review, one apply) worked: use it for the next writing tasks.
- DECISION, direction: writing goes first. All its blocks are gone, and the product has 40 reader slices against one write command. The orchestrator
  skill orders: apply WM3/WM4 (owner merge), product code for WP3-WP5, names of primitives, product code for WM3/WM4, then a writing trial.
  I ran the apply script on a clone of 30bcfe92: exit 0, 1374 tests OK. So no separate review of the draft; the owner merge is the gate.
- An owner merge holds the iteration open: 0340 had no work for 70 hours (2026-12-24 13:53 to 2026-12-27 12:13). Rule for the shaper: put all ready work in the
  graph beside such a task. If a second long hold occurs with an idle graph, consider an iteration that orders the owner merge alone last.
- ENGINE: #1561 (resumed sessions lose files) and #1579 (file above 256 MiB) have tested branches `engine-change/084553241e01` and
  `engine-change/b9b1e3a5fe8a`, but no PR: no workflow grants `pull-requests: write`. New owner question with the steps. Check with
  `git log main -- .github/loop/merge.py .github/loop/stream_filter.py .github/loop/session_artifact.py`. After each merge, delete its interim
  text: the researcher, implementation, benchmark and reviewer skills, and for #1561 also the Policymaker skill (`pkill`).
- ORDERED: audit `corpus-request-text`, a lookup of the exact text of #1529 in the stream of #1528 -> `audit/0341-corpus-request.md`.
  NEXT POLICYMAKER (0342 by the 3-iteration trigger): add those repositories, and no others, to `policy/prepare.sh` as optional sources, like pylabview:
  check the licence file, `unavailable` on failure, first run records the commit, then pin it; read-only, outside git. Then tell the orchestrator skill
  that the corpus is there (its line on #1529). If the text was not found, ask the owner for the two addresses.
- Quota after 0340: 7-day 55% (resets 2026-12-29 19:00), about 3% for 14M; 5-hour 49%. A graph of 25-30M is affordable now.
- Checks at the next trigger: apply merged or waiting; WP3-WP5 commands on main and reviewed; name table with 26 pairs and names in output;
  cost of the graph; owner answer on the engine fixes.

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
- POC: 0093 unsuccessful bounded result; constant edit (0318) and logic edit (0321) passed the owner's checks. No session can run LabVIEW;
  native evidence waits for capability #169.
- Before private data, disclosure, publication or spending read docs/perpetua/accepted-limits.md; optional access via
  `capability` with readiness; open requests never hold an iteration. No new grant exists.
- Closed scopes stay closed without a concrete contradiction: attempt-policy design #685, recovery audit #675, F2 #678,
  grouping #656, human C1 packaging #615 (#618 declined), WP1/LocalB/pair/synthetic writing threads, #938 UF-0..UF-G.
- Mechanics: startup reads once; report starts with marker + yaml status; write report and orders before ending;
  run the policy check before ending. Bash refuses `$RUNNER_TEMP` (#1324); use
  `python3 -c "import os,subprocess,sys; sys.exit(subprocess.call([sys.executable, os.path.join(os.environ['RUNNER_TEMP'],'trusted','policy_check.py'), '--session']))"`.
