# Policy working memory

Compressed by Policymaker #1449 (iteration 0321). Earlier texts are in git: entries #986-#1425 at `git show
76100ed5:policy/working-memory.md` (16,027 bytes), entries #687-#974 at `git show 5a81b22c:policy/working-memory.md`.
Read them only for a reconsidered decision or a contradiction.

## Owner note 2026-12-22 (sessions cannot read owner comments, so it is here)

- Cadence: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). The 7-day
  projections above (65% at reset, "8 a day -> 99%") used the old limits and no longer apply: do not set a daily cap
  from them. Re-measure the 7-day points per iteration on the new limits before changing cadence again.
- POC result (owner opened both in LabVIEW 2026 26.1.1f1 32-bit, files fetched with `gh`, so no "untrusted location"):
  #1343 candidates A and B load and run, constant shows 2 (the first reply "arrow broken" was only the
  untrusted-location mark of a browser download, see the owner's later comment on #1343).
  `poc-retry-constant-7.vi` (sha256 bf3cdbcf...8572, minimal rule): all three checks pass, no broken arrow, Run shows
  7, no version prompt. The flags variant was not needed. Not tested: saving, other value types, other VIs, `normal` mode.

## Current: Policymaker #1449, iteration 0321 (trigger: every 3 iterations), pass 1

- Considers records 0317-0320 (all accepted), reports #1443-#1447, `docs/research/0320-reading-direction.md`, the owner note.
- POC constant edit PASSED the owner check. The shaper could not see that (`policy/` is not visible to it; #1436 still
  shows `pending`), so 0319 and 0320 waited on it. Now in the orchestrator SKILL. Rule: an owner result that reaches
  only this file must be copied into the orchestrator SKILL in the same session.
- Orchestrator SKILL rewritten (39.8 -> 33.3 KB): five threads in order: POC logic edit Add -> Subtract; slice 24 joined
  node graph; primitive census (names gap G3, then one owner question with exact steps); slice 23 implementation;
  binary-VI writing task draft (one later protocol.md acceptance, after the logic edit passes).
- Review rule widened: a spec review that confirms the decoding rules and gives exact replacement text is carried into the
  implementation (#1446; saves a correction round, ~1.5M and one iteration). Check: slice 23 implementation review has no
  finding that comes from an uncorrected spec text. If it has one, go back to corrections for test values.
- Turn caps: always the profile cap. #1439 lost 3.57M at 61/60. The 5.6 models batch 2-3 tool calls per request and each
  counts as a turn (#1444: 85 turns, 35 requests, 2.26M), so low caps are more dangerous and turns measure cost badly.
- Models 5.6 (owner a6d3155d): cache_read per turn 15-41k against 44-65k with 5.5; shaper #1443 0.32M (was 1.0-1.4M).
- Quota on the doubled limits: 7-day 75 -> 77 -> 78% over 0319-0320 (12.2M + 7.6M), so about 6-7M cache_read per point;
  5-hour +18 points for 0320 less its shaper. A 15M iteration is about 2-2.5 points. No daily cap. Check at the next trigger: if
  the 7-day projection at reset exceeds 95%, narrow the graph to threads 1-3 before using a cadence cap.
- Checks at the next trigger: `poc-logic` done with an asset and a CLEAR review, its owner question sent; the census file exists
  with owner steps; slice 24 spec reviewed; slice 23 merged; no turn-cap crash.
- No suggestions pending. orders.json {"wake":false,"tasks":[]}: no audit (stop rule #1218) and no evaluator question.

## Lessons of #986-#1425 that still matter

- Cost: the shaper reads more when it plans two chains (#1425). Implementation reviews find few code defects but are the
  only independent check: kept (#1254). Idle parked time costs no quota.
- STOP RULE (#1218): no further cost audit after 0264, 0268, 0270, 0273, 0285 without a new evidence question.
- Engine-side events: 0267 and 0291 stalled outside policy. A third Policymaker session with 0 tokens and no limit pause (#1134,
  #1187), a second "could not read the agent's repository" (#1096), or a second iteration stalled by a session that never
  started (0291/#1301) -> owner `question` naming them.
- A `rate_limit` stop keeps the profile cap (#1139); if one cuts a session again (#1415), cap the graph at the POC chain
  plus one slice chain. #1131: a stopped session's work is at its `iter/NNNN/N` tag.
- `policy/prepare.sh` fetches pylabview 5f20e23d; if a session reports `unavailable`, revert or use a `capability`.
- Not adopted: implementation in the spec graph gated by a verdict artifact (#1284: a wrong gate costs ~6M).
- Epilogue runs Verification without LABVIEW_ENVIRONMENT (#1101); never `-t .` (#1076); every changed path is in the
  role's write list (#1082). R29 different-family review stays BLOCKED, suggestion a22f61c6 rejected (#1028).

## Standing decisions (still in force)

- Shaper: LLM orchestrator (opus, medium, 80 turns since #1449: a cap crash fails the iteration). Workers default=Sonnet 5.6; reviewer = other model than author.
  Task max_turns = profile cap; reports hold `status: partial` after the first saved output (#1066). Engine 0.9.0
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
- POC delivered as unsuccessful bounded result (0093, docs/research/poc/delivery.md); constant edit delivered 0318 and passed by the owner 2026-12-22; logic edit from 0321. No session can run LabVIEW;
  native evidence waits for capability #169.
- Before private data, disclosure, publication or spending read docs/perpetua/accepted-limits.md; optional access via
  `capability` with readiness; open requests never hold an iteration. No new grant exists.
- Closed scopes stay closed without a concrete contradiction: attempt-policy design #685, recovery audit #675, F2 #678,
  grouping #656, human C1 packaging #615 (#618 declined), WP1/LocalB/pair/synthetic writing threads, #938 UF-0..UF-G.
- Mechanics: startup reads once; report starts with marker + yaml status; write report and orders before ending;
  run the policy check before ending. Bash refuses `$RUNNER_TEMP` (#1324); use
  `python3 -c "import os,subprocess,sys; sys.exit(subprocess.call([sys.executable, os.path.join(os.environ['RUNNER_TEMP'],'trusted','policy_check.py'), '--session']))"`.
