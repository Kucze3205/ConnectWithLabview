# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Latest: Policymaker #1267, iteration 0285 (trigger: every 3 iterations), pass 1

- Considers records 0282-0284 and reports #1255-#1265. 0282 closed, verdict none (spec #1256 `partial`, review
  #1257 blocked); 0283 and 0284 closed, accepted/improved. Slice 12 spec chain CLOSED: review #1265 CLEAR at ce14fe27.
- #1254 checks: slice 12 spec <= 7M and `done` NOT MET: #1256 7.56M, 91/90 turns (`max_turns`), 83,072 per turn,
  peak 155,884, attempts 1 (5-hour park 10,777 s). It saved both files before the cap; finisher #1260 0.19M.
  Spec review <= 3M NOT MET: #1261 3.59M (84 turns), NOT-CLEAR with one real medium finding (T13 1,034 vs 1,039).
  Correction #1264 0.36M, review #1265 0.95M. Shaper <= 0.8M MET: 0.67 / 0.63 / 0.59M.
- Rules fired: #1165 (worker > 5M AND > 80k per turn -> streams audit) and the spec review > 3M trigger. The #1218
  stop rule (no fifth cost audit) conflicts. Decision: order one bounded audit anyway (audit-spec-cost-0285, 30
  turns, existing scripts only, streams #1256/#1247/#1261). Reason: a new question (83k vs 50.5k per turn under the
  same Budget lines), the scripts exist, and spec sessions recur once per slice (5.5-10.3M). wake false.
- Changes (orchestrator SKILL): keep spec Turn cap 90, no raise to 110 (finisher 0.19M vs ~1.7M for 20 more turns;
  overrides the 0284 journal note); spec review scope rule (reproduce each rule and test value once, second method
  only on disagreement); "Done" += slice 12 spec chain; "Next" -> slice 12 implementation + opus review, then
  slice 13 spec (slice 12 spec :138 candidates or G2/G5 type and primitive names).
- Expected/check: slice 12 implementation <= 8M and `done`; its review <= 4.5M; next spec review <= 3M; audit 0285
  done <= 1.5M. Next Policymaker (audit trigger) reads `audit/0285.md` and sets a spec Budget rule or records why not.
- Quota at 02:33Z 12-14: 5-hour 44% (resets 06:50Z); 7-day 79% (resets 12-15 19:00Z). 0282-0284 used 76 -> 79%.
  Expect a 7-day stop before reset; the engine parks; no params change.
- No Owner request, profile, params or evaluator change. No suggestion pending.

## Previous: Policymaker #1254, iteration 0282 (trigger: every 3 iterations), pass 1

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
