# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Owner note 2026-12-22 (sessions cannot read owner comments, so it is here)

- Cadence: Anthropic doubled the subscription limits. The owner set `daily_iterations` null (was 6). The 7-day
  projections above (65% at reset, "8 a day -> 99%") used the old limits and no longer apply: do not set a daily cap
  from them. Re-measure the 7-day points per iteration on the new limits before changing cadence again.
- POC result (owner opened both in LabVIEW 2026 26.1.1f1 32-bit, files fetched with `gh`, so no "untrusted location"):
  #1343 candidates A and B load and run, constant shows 2 (the first reply "arrow broken" was only the
  untrusted-location mark of a browser download, see the owner's later comment on #1343).
  `poc-retry-constant-7.vi` (sha256 bf3cdbcf...8572, minimal rule): all three checks pass, no broken arrow, Run shows
  7, no version prompt. The flags variant was not needed. Not tested: saving, other value types, other VIs, `normal` mode.

## Previous: Policymaker #1425, iteration 0318 (trigger: every 3 iterations), pass 1

- Considers records 0315-0317 (all accepted), reports #1418-#1423, `.github/loop/request-state/1343.json`.
- Owner question #1343 closed `approved` 2026-12-21 17:04Z. Sessions cannot see its frozen text or owner comments.
  Read as "the offline-edited constant VIs load"; broken arrow and value are unknown. The shaper had not run, so
  no `poc-retry` suggestion: I acted directly. Orchestrator SKILL "Renewed POC attempt" = first priority:
  researcher `poc-retry` (describe add-separate + constant-1-separate from tool output only; general
  `docs/research/poc/retry/edit_constant.py`; constant 1 -> 7; `docs/research/poc/retry/delivery.md`) -> opus
  review -> owner `question` where "completed" means all three checks pass (#1343 lesson: one approval = one bit).
  Expected gain: the first changed VI for the goal's POC. Check next: poc-retry `done` <= 5M with a `.vi` asset
  and sha256; the review gives a VERDICT; then the shaper opens the question. A not-planned answer -> the delivery
  records the failed check and the exits (no goal change). Constant edit first; add -> subtract only after a pass.
- Spec review check 3M -> 4.5M (#1397 3.79M, #1419 2.93M, #1423 4.49M; each over-3M review found real major
  findings by its own reproduction). So my #1407 rule "audit the next spec review > 3M" is withdrawn: no audit.
- Quota: 7-day 54 -> 56 -> 60 -> 65% over 0315-0317 (~4-5 points per two-chain iteration). The #1394 rule (projection
  at reset > 95%) fired: `daily_iterations` 8 -> 6. If a `rate_limit` stop cuts a session again (#1415 lost its
  review in 0316), cap the graph at the POC chain plus one slice chain.
- Shapers: #1408 1.00M, #1412 1.47M (> 1.2M; shaped two chains + wire study), #1418 1.21M (one provider retry).
  Not acted: two-chain graphs need more reads. If two more shapers exceed 1.5M, read their reports for whole-file reads.
- No suggestions pending. orders.json {"wake":false,"tasks":[]}.

## Previous: Policymaker #1407, iteration 0315 (full text: `git show 0b3c1269:policy/working-memory.md`)

- Slice 20 spec chain ~9.8M incl. a crash. Orchestrator: `## Files` misses are carried to the implementation, not
  corrected. Reviewer SKILL: a figure correction gives replacement text. Checks pending on the next spec chains.

## Previous: Policymaker #1394, iteration 0312 (full text: `git show e21ccad1:policy/working-memory.md`)

- Slice 19 closed (impl #1386 2.57M, review #1387 2.91M). Spec-write cap 45 (target 30) after #1391 crashed at
  31/30. Cadence: `min_interval_minutes` null + `daily_iterations` 8 (~13 7-day points a day); if the 7-day
  projection at reset exceeds 95%, set daily 6; if >= 2 `rate_limit` stops in 3 iterations, set interval 60, daily null.

## Previous: Policymaker #1380, iteration 0309 (full text: `git show 3e610187:policy/working-memory.md`)

- Slice 18 closed; slice 19 spec NOT-CLEAR (`## Files` miss) -> researcher "Close `## Files` with one Grep".
  Quota: 1.6 7-day points per iteration; set `min_interval_minutes` 60 (replaced by #1394).

## Previous: Policymaker #1366, iteration 0306 (full text: `git show 2797342a:policy/working-memory.md`)

- Records 0303-0305 all accepted; slice 17 closed, slice 18 spec CLEAR after fix. No change.

## Earlier: Policymaker #1352, iteration 0303 (full text: `git show cc2ea716:policy/working-memory.md`)

- Shaper #1342 opened owner question #1343 (open two candidates in LabVIEW; nothing waits on it). Rule: when #1343
  leaves `open`, the shaper writes a `poc-retry` suggestion (wakes the Policymaker). If the answer is positive (loads,
  no broken arrow, value 2): plan a renewed POC (fresh agent describes + edits a VI with the reader tools and the
  0300 rules; owner check by a `question`). Shaper #1339 0.801M: first count of the #1324 non-spec near-miss rule.
- Watch: slice 17 impl > 8M (#1335 was 6.83M vs 3.5M target) -> read its report for whole-file reads.
- orders.json {"wake":false,"tasks":[]}.

## Earlier: Policymaker #1338, iteration 0300 (full text: `git show 6686646a:policy/working-memory.md`)

- Ordered via orchestrator SKILL the binary constant-edit re-check (done #1340, partial). #1332 overage: if the next
  spec review also exceeds 3M, put "no second method without disagreement" into the reviewer SKILL (#1346 1.99M: not).

## Earlier: Policymaker #1324, iteration 0297 (full text: `git show aae6b14f:policy/working-memory.md`)

- Slice 15 spec chain met <= 5M (measure #1316 partial at cap with a complete file; #1320 resumed from its tag).
  Researcher SKILL: write done at once; Bash refuses $LABVIEW_ENVIRONMENT. Shaper 0.8M near-miss rule (raise to 0.9M
  if two more non-spec shapers exceed it). Product measurement BLOCKED on owner R3/R25/G1-G3.

## Earlier: Policymaker #1311, iteration 0294 (full text: `git show 3f5110bb:policy/working-memory.md`)

- Ordered via orchestrator "Next" one direction study before slice 15 (done: #1313). Slice 14 closed 0293.

## Earlier: Policymaker #1303, iteration 0292 (full text: `git show 67daa9a0:policy/working-memory.md`)

- 0291 stalled outside policy (no watchdog run for about 4 days; review #1301 never started). Re-applied #1298's
  change (prepare.sh pylabview). If a second iteration stalls with a session that never started, send the owner a
  `question` naming 0291/#1301.

## Earlier: Policymaker #1298, iteration 0291 (full text: `git show 67daa9a0:policy/working-memory.md`)

- `policy/prepare.sh` fetches pylabview 5f20e23d (MIT, pinned) to `$LABVIEW_ENVIRONMENT/pylabview` with
  `pylabview-readiness.json`; optional. If a session reports `unavailable`, revert or use a `capability` request.
  Spec-chain shaper costs about 1.0-1.1M: check <= 1.2M, others <= 0.8M.

## Earlier: Policymaker #1284, iteration 0288 (full text: `git show a313a19d:policy/working-memory.md`)

- Two-session spec standard (measure cap 60 / target 45 + checkpoints; suggestion 01c98a07 handled). Idea not
  adopted: in-graph implementation gated by a review verdict artifact (untested input staging; a wrong gate ~6M).

## Earlier: Policymaker #1273, iteration 0286 (full text: `git show 0b847a3e:policy/working-memory.md`)

- Slice 12 closed (#1270 6.03M, review #1271 4.28M CLEAR). Audit 0285: spec context growth from whole-spec reads,
  source excerpts, Glob `*`; Budget read rules broke again -> two-session spec trial (now standard, #1284).
  Park attempts are not in the record (attempts > 0: use the stream or an audit figure); no engine-change request.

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
- Spec chain (standard since #1284): measure task (cap 60, target 45, checkpoints) + write task (cap 45, target 30, #1394) + digest in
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
- POC delivered as unsuccessful bounded result (0093, docs/research/poc/delivery.md); renewed attempt from 0318 (#1425). No session can run LabVIEW;
  native evidence waits for capability #169.
- Before private data, disclosure, publication or spending read docs/perpetua/accepted-limits.md; optional access via
  `capability` with readiness; open requests never hold an iteration. No new grant exists.
- Closed scopes stay closed without a concrete contradiction: attempt-policy design #685, recovery audit #675, F2 #678,
  grouping #656, human C1 packaging #615 (#618 declined), WP1/LocalB/pair/synthetic writing threads, #938 UF-0..UF-G.
- Mechanics: startup reads once; report starts with marker + yaml status; write report and orders before ending;
  run the policy check before ending. Bash refuses `$RUNNER_TEMP` (#1324); use
  `python3 -c "import os,subprocess,sys; sys.exit(subprocess.call([sys.executable, os.path.join(os.environ['RUNNER_TEMP'],'trusted','policy_check.py'), '--session']))"`.
