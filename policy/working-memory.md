# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Latest: Policymaker #1254, iteration 0282 (trigger: every 3 iterations), pass 1

- Considers records 0279-0281 and reports #1250, #1252 (and the record fields of #1242-#1251). All three closed,
  accepted/improved; every session done, attempts 0, parked 0, no fix round.
- Slice 10 CLOSED (finisher #1243 4.73M, review #1244 CLEAR 3.81M). Slice 11 CLOSED: spec #1247 5.51M (109 turns),
  spec review #1248 CLEAR 2.00M, implementation #1251 6.11M (81 turns), review #1252 CLEAR 3.14M (59 turns; findings
  f1 low spec-side, f2/f3 info). Whole slice 11 chain incl. 3 shaper sessions: 18.6M cache_read.
- #1241 checks: journal <= 12 KB MET (5,124 B). Shaper <= 0.7M per iteration: 0.61 / 0.75 / 0.56M (2 of 3);
  <= 30k per turn: 26.6k / 39.7k / 40.1k (1 of 3). Neither reached the > 0.8M switch rule: keep the opus
  orchestrator. Finisher <= 6M MET; its review <= 3.5M NOT MET (3.81M); #1252 3.14M.
- Decision: implementation reviews cost 3.1-3.8M with no code defect found in slices 9-11 (#1222, #1244, #1252), but
  they are the only independent check (no LabVIEW). No rule change. The standing reviewer trigger moves from > 3M to
  > 4.5M for implementation reviews (spec reviews stay > 3M), so normal runs do not fire it.
- Changes: orchestrator "Done" += slices 10, 11; "Next" -> slice 12 spec chain, G5 "decode selected bodies" first
  (slice 11 spec :132-135), #1252 f1 into the researcher task.
- Expected/check (records 0282-0284): slice 12 spec <= 7M and `done`; spec review <= 3M; shaper <= 0.8M per iteration.
- Quota at 22:35Z: 5-hour 89% (resets 01:50Z 12-14); 7-day 74% (resets 12-15 19:00). 0279-0281 used 7-day 70 -> 74%
  in 68 min; one full 5-hour window is about 7% of 7-day. Expect the 7-day window to stop the loop on 12-14 for
  about one day; the engine parks and resumes, idle time costs no quota. No params change.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change. No suggestion pending.

## Previous: Policymaker #1241, iteration 0279 (trigger: every 3 iterations), pass 1

- Considers records 0276-0278 and reports #1230, #1231, #1234, #1235, #1237, #1238, #1239. 0276 and 0277 closed,
  accepted/improved; 0278 closed, verdict none. This session was paused once on the 5-hour limit (0 tokens, 18:23Z).
- Slice 10 spec chain CLOSED: correction #1230 0.51M -> review #1231 NOT-CLEAR (A medium, B low) 0.60M -> correction
  #1234 0.19M -> review #1235 CLEAR 0.59M on spec `59c79819…62bf`. #1228 checks: correction <= 2.5M MET, review
  <= 1.5M MET (both pairs). Spec session <= 7M: NOT MEASURED (no spec session). Whole chain after the spec: 1.89M.
- Implementation #1238 (Sonnet) stopped on `rate_limit` (5-hour 100% at 18:18Z; it started at 92%). It had written
  `status: partial`, so the engine closed it `partial` and did not park it (`.github/loop/session_finalize.py:95,103`:
  a limit parks only a session without an agent status). Its tokens are unmeasured (0 reported, peak_context
  114,224). Work is saved at tag `iter/0278/1238` (4f75741a: heapcompare.py 516 lines, cli/heapread/xmlread,
  heap_support). Review #1239 `blocked` (producer partial). Keep the #1066 rule: a parked session commits nothing, so
  `partial` keeps the work. The orchestrator resume rules already cover this case; implementation <= 8M check carries.
- Finding: the shaper costs 0.77-1.0M opus cache_read per iteration (0276 20 turns x 38k, 0277 29 x 34k, 0278 20 x
  39k), more than the correction + review work of 0276-0277 (0.7-1.1M). Its startup reads 65 KB: SKILL 31 KB +
  journal 34 KB (159 lines of up to 1 KB, rule said "about 150 lines").
- Changes: orchestrator "Next" -> finish #1238 on `start_branch: task/1238` + review in one graph; slice 9 into
  "Done"; journal cap 12 KB in bytes with a size check command, `## Considered` last 3 iterations.
- Expected/check (records 0279-0281): the journal <= 12 KB after the next shaper session; shaper cache_read_per_turn
  <= 30k (from 34-39k) and <= 0.7M per iteration. If the journal stays > 12 KB, cut the orchestrator startup reads
  instead (journal by section). If the shaper still costs > 0.8M per iteration with a small journal, consider the
  orchestrator on `default` (Sonnet) at medium for chain-continuation iterations; measure one iteration first.
  The finishing implementation <= 6M (it has the code); its review <= 3.5M.
- Quota at 20:51Z: 5-hour window reset at 20:50Z; 7-day 67% (resets 12-15 19:00). Burn about 9% per day. No params change.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change. No suggestion pending.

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
