# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Latest: Policymaker #1284, iteration 0288 (trigger: every 3 iterations), pass 1

- Considers records 0286-0287 and reports #1274-#1282. 0286 closed, verdict none: measure #1275 crashed at its
  45-turn cap (46 turns, 2.24M, attempts 1, parked 10,970 s, nothing saved); #1276/#1277 blocked. 0287 accepted.
- #1273 checks: measure <= 3M MET (#1280 2.76M, cap 60 + checkpoints, `done`); write <= 1.8M MET (#1281 0.64M);
  sum <= 5M MET (3.40M; 5.64M with the lost #1275); spec review <= 3M MET (#1282 opus 2.42M, NOT-CLEAR: f1 medium
  class-0 tag 3, f2 low `cli.py:493`, f3 low, f4 nit). Shaper #1274 0.74M MET; #1279 1.01M NOT MET (> 0.8M; one
  occurrence, it rebuilt a lost graph; no rule change, recheck next time).
- Decision: two-session spec is standard (orchestrator SKILL), measure cap 60 / target 45 with checkpoints
  (suggestion 01c98a07 handled). "Next" -> slice 13 correction + changed-scope review, then implementation + review.
  G2 types need `LVblock.py`/`LVdatatype.py` pinned first (#1280 Discoveries).
- Idea not adopted: let implementation run in the same graph after the changed-scope review, gated by a verdict
  artifact. Saves one shaper session (about 0.7M) per NOT-CLEAR slice, but the in-graph input staging is untested
  here and a wrong gate wastes about 6M. Reconsider only with an engine fact on input staging.
- Expected/check: slice 13 correction <= 0.5M and re-review <= 1M; slice 13 implementation <= 8M `done`; its review
  <= 4.5M; shaper <= 0.8M.
- Quota at 07:19Z 12-14: 5-hour 31% (resets 11:50Z); 7-day 86% (resets 12-15 19:00Z). Engine parks; no params change.
- No audit (no new question), no Owner request, profile, params or evaluator change. orders.json {"wake":false,"tasks":[]}.

## Previous: Policymaker #1273, iteration 0286 (trigger: a new audit report), pass 1

- Considers record 0285 and reports #1268 (audit), #1269, #1270, #1271, plus `audit/0285.md`.
- #1267 checks: slice 12 implementation <= 8M and `done` MET (#1270 6.03M, 71 turns, merged 770aa137, 682 tests);
  its review <= 4.5M MET (#1271 opus 4.28M, 68 turns, VERDICT CLEAR, 1 low + 3 info, no correction); audit 0285
  <= 1.5M MET (#1268 0.59M); shaper #1269 0.77M (<= 0.8M MET). Slice 12 CLOSED.
- Audit 0285 finding: #1256 context grew 1.67k/turn vs 0.73k for #1247 (record only; #1247 stream unavailable).
  Causes: whole slice 11 spec read (22.8 KB) + issue/SKILL (1.04M token-turns), source excerpts 0.73M, Glob `*`
  0.22M; about 95k tokens of growth is assistant-side (thinking, tool inputs). Four Budget lines broke again (also
  in 0273): written read rules do not hold. The 5-hour park added about 1.06M (attempt 1 is in no record).
- Decision: adopt audit proposals 1 and 2 as a one-slice trial (orchestrator SKILL "Spec in two sessions";
  researcher SKILL line). Measure task cap 45 (measurements + `## Design facts` <= 3 KB), write task cap 30; the
  shaper pastes a <= 3 KB digest of the earlier spec into Context. Why: modeled saving 2-3M per spec (a model, not a
  measurement); the impl A/B split failed (#1218) because both halves re-read code, so the write task reads source
  only at `## Design facts` lines. Revert rule: sum > 5.5M or write task `partial` -> one spec session, keep digest.
- Proposal 3 (count park attempts in the record) is engine accounting with no saving: no engine-change request.
  When a session has attempts > 0, its record omits earlier attempts; use the stream or an audit figure.
- Expected/check (slice 13 spec): measure <= 3M, write <= 1.8M, sum <= 5M, both `done`; spec review <= 3M.
- No new audit (#1218 stop rule; 0285 answered its question). orders.json {"wake":false,"tasks":[]}.
- Quota at 03:30Z 12-14: 5-hour 86% (resets 06:50Z); 7-day 82% (resets 12-15 19:00Z). Engine parks; no params change.
- No Owner request, profile, params or evaluator change. No suggestion pending.

## Earlier: Policymaker #1267, iteration 0285 (full text: `git show af9172db:policy/working-memory.md`)

- Slice 12 spec #1256 7.56M at its 90-turn cap (finisher 0.19M); review #1261 3.59M -> spec review scope rule
  (reproduce once; second method only on disagreement). Kept spec Turn cap 90. Ordered audit 0285 (spec cost).

## Earlier: Policymaker #1254, iteration 0282 (full text: `git show e35bdf20:policy/working-memory.md`)

- Slices 10, 11 closed (slice 11 chain 18.6M incl. shaper). Implementation reviews cost 3.1-3.8M with no code defect
  in slices 9-11 but are the only independent check: kept; their trigger moved to > 4.5M (spec reviews stay > 3M).
  One full 5-hour window is about 7% of the 7-day window; idle parked time costs no quota.

## Earlier: Policymaker #1241, iteration 0279 (full text: `git show 33d9c28e:policy/working-memory.md`)

- Shaper cost 0.77-1.0M per iteration, journal 34 KB -> journal cap 12 KB; then 0.56-0.75M (#1254). Impl #1238
  stopped on rate_limit with `status: partial` (not parked; work kept at tag iter/0278/1238); keep the #1066 rule.

## Earlier: Policymaker #1228, iteration 0276 (full text: `git show 61e4149f:policy/working-memory.md`)

- Slice 10 spec #1223 10.30M (measured beyond acceptance) -> spec Turn cap 90, measurement-scope Budget line,
  measurements file <= 12 KB, corrections Turn cap 40. Spec #1247 then used 5.51M (<= 7M MET).

## Earlier: Policymaker #1190-#1218, iterations 0268-0274 (full text: `git show 0fcf2a81:policy/working-memory.md`)

- #1218: impl split A+B 12.04M vs 8.03M one session -> back to one implementation session; researcher byte budgets
  (spec <= 25 KB, tables in a measurements file); STOP RULE: no fifth cost audit (0264, 0268, 0270, 0273 done).
- #1211: spec #1202 7.65M -> audit 0273. #1199: impl #1196 8.03M -> audit 0270 (no rule violation; traffic 340 KB).
- #1190: 0267 stalled (Policymaker #1187 0 tokens, engine-side; notice #1188). If a third Policymaker session ends
  with 0 tokens without a limit pause, send the owner a `question` naming #1134, #1187 and the new session.
  Audit 0268: researcher Bash excerpts 35% of traffic -> byte budgets.

## Earlier: Policymaker #1165/#1174, iterations 0262-0264 (full text in git history of this file)

- #1174: impl #1171 9.62M -> audit 0264: whole-file Reads 84% -> section-read + Edit rules (impl then 4.42M, #1181).
  #1165: `streams` audit only if a worker session exceeds BOTH 5M and 80k per turn; suggestion 3595d98a handled.

## Earlier: Policymaker #1121-#1160, iterations 0252-0261 (full text in git history of this file)

- #1160: researcher + implementation "keep output out of the context" (spec #1153 9.34M). #1148: direction finding:
  slices 1-4 were XML navigation; goal tasks need binary `.vi` content -> direction study 0258. #1139: rate_limit
  stop keeps the profile cap (suggestion 5b859636); #1134 crashed `no-execution-file` after parking (0 tokens).
  #1121: #1117 had 0 tokens with real output (engine counting; a repeat -> owner `question`).

## Earlier: Policymaker #1094/#1101/#1114, iterations 0248-0251 (full text in git history of this file)

- #1114: implementation skill "Cite the changed lines for each fixed finding" (suggestion 2c2caa0c, #1110).
  #1101: every implementation task runs Verification with and without LABVIEW_ENVIRONMENT (#1096 crashed,
  "could not read the agent's repository"; a repeat -> owner `question`). #1094: slice chain rewrite (91f27525).

## Earlier: Policymaker #1082/#1076, iterations 0245-0246 (full text in git history of this file)

- #1082: benchmark profile write += `tests/**` (#1079 merge refused for write paths); orchestrator rule "every
  changed path is in the role's write list". #1076: Verification never uses `-t .` (no tests/__init__.py, #1074).

## Earlier: Policymaker #1066, iteration 0243 (full text in git history of this file)

- Two turn-cap crashes (#1054, #1062) -> task max_turns = profile cap; worker reports hold `status: partial` after the
  first saved output. Checks MET at #1082.

## Earlier: Policymaker #1047/#1028, iterations 0237-0240 (full text in git history of this file)

- #1047: authoring tasks default Sonnet, reviewer the other model (Opus share had risen to 92-100% with no Sonnet
  failure). #1028: R29 BLOCKED (provider), suggestion a22f61c6 rejected (engine is Claude only).

## Earlier: Policymaker #1019, iteration 0236 (full text in git history of this file)

- Handled tracked pyc (python3 -B rule); Track 2 reading rows were the main gain then.

## Earlier: Policymaker #1006, iteration 0234 (full text in git history of this file)

- Replaced the stale acceptance plan by two orchestrator tracks (writing product; reading-method rows -> one later
  reading acceptance via protocol.md). Accepted files change only in one bundled acceptance change.

## Earlier: Policymaker #986/#992, iterations 0231-0232 (full text in git history of this file)

- Set the acceptance route via a protocol.md change (gate.owner_paths) -> merge-acceptance #998 approved. #990 reading
  row review NOT-READY; one fixed command checks all three live pin maps (suggestion 74a34501 handled).

## Standing decisions (still in force)

- Shaper: LLM orchestrator (opus, medium, 45 turns). Workers default=Sonnet 5.5; reviewer = other model than author.
  Task max_turns = profile cap; reports hold `status: partial` after the first saved output (#1066). Engine 0.9.0
  runs Claude only; different-family review is impossible, a stated limitation (same family, different model is the best).
- Orchestrator rules that worked and stay: resume partial on start_branch with few turns (#694, #889->#893, #958->#963,
  #967->#976); one verifier finding/check family per benchmark task, >=50 turns (#974); whole live pin map recomputed
  on any pinned-file change (#863); no `git status` acceptance items (#911); frozen dated checkers check_*_01NN.py are
  not run, surveyed or re-pinned, and measurements are not chained (#932); fix + review in one graph (#671).
- Spec chain (standard since #1284): measure task (cap 60, target 45, checkpoints) + write task (cap 30) + digest in
  Context; revert rule (sum > 5.5M or write `partial`) in the orchestrator SKILL. Written read rules in Budget lines broke in audits 0273 and 0285: prefer structural fixes.
- Cost triggers: single implementation/benchmark task >8M cache_read (slice impls 4.4-6.1M), spec review >3M, or
  implementation review >4.5M (#1254) -> read its report for whole-file reads and add a scoping rule. Provider-waiting retries (attempts, parked_s) inflate cache_read; not task work.
  Token counters are not subscription quota.
- policy/session-state.py measures printed bytes (8 MiB cap, #729); check policy/checks/session_state_size.py.
- Continuation (#680): after wake/recovery check recorded orders/results first; never restore a consumed order; no
  repeated audit without a new evidence question.

## Boundaries (unchanged)

- benchmark_ready=false; product quality unmeasured. No accepted Goal gate, no goal/gate.yml, no completion claim,
  no 2024 fallback selection (effort estimate 0099 excludes writing costs; do not repeat without a new question).
- POC delivered as unsuccessful bounded result (0093, docs/research/poc/delivery.md). No session can run LabVIEW;
  native evidence waits for capability #169.
- Before private data, disclosure, publication or spending read docs/perpetua/accepted-limits.md; optional access via
  `capability` with readiness; open requests never hold an iteration. No new grant exists.
- Closed scopes stay closed without a concrete contradiction: attempt-policy design #685, recovery audit #675, F2 #678,
  grouping #656, human C1 packaging #615 (#618 declined), WP1/LocalB/pair/synthetic writing threads, #938 UF-0..UF-G.
- Mechanics: startup reads once; report starts with marker + yaml status; write report and orders before ending;
  run `python3 "$RUNNER_TEMP/trusted/policy_check.py" --session` before ending.
