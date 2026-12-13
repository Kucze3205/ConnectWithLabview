# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Latest: Policymaker #1228, iteration 0276 (trigger: every 3 iterations), pass 1

- Considers records 0274-0275 and reports #1222, #1223, #1225, #1226. Both closed; 0274 accepted/improved, 0275
  verdict none (review only). Every session done, no 401, no parking, no fix round.
- Slice 9 CLOSED: review #1222 VERDICT CLEAR (1.00M, 39 turns). Slice 10 spec #1223 (22,280 B, `96a04f97…0e93`;
  measurements 31,813 B, `942c5a09…6b18`; merged c7c9b0b8) -> review #1226 VERDICT NOT-CLEAR (3.12M, 54 turns):
  f1 medium (row bound 4,547 B too low; nested row 6,115 B), f2-f4 low, f5 info. #1226: implementation fits one session.
- #1218 checks: spec <= 25 KB MET; spec session <= 5M NOT MET (10.30M, 111/120 turns, 92,787 per turn, peak 190,678);
  review <= 3M NOT MET by a little (3.12M). STOP RULE applied: no fourth cost audit. Cause from the reports: measurement
  beyond acceptance (2,000,000-entry runs, six-mutation sweep), 113k output tokens, and the cap moved 31.8 KB of text into
  the measurements file. Chain so far 13.4M against 17.9M for slice 9's whole spec chain.
- Changes: orchestrator "Spec turns and scope" (spec Turn cap 90, measurement-scope Budget line, measurements file
  <= 12 KB) and "Spec corrections are small" (turn caps 40); "Next" = slice 10 correction + changed-scope review, then
  one implementation + review. Researcher skill: the same scope line. Suggestion a3f7e358 handled.
- Expected/check (records 0276-0279): the correction <= 2.5M and its review <= 1.5M; the next spec session <= 7M and
  `done` (if `partial` at the 90-turn cap, go back to 110 and record it); the slice 10 implementation <= 8M.
- Quota at end of 0275: 5-hour 61% (resets 20:50Z), 7-day 63% (resets 12-15 19:00). No params change.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change.

## Previous: Policymaker #1218, iteration 0274 (trigger: a new audit report), pass 1

- Considers record 0273, `audit/0273.md` (#1212, all 6 exports downloaded) and reports #1213-#1216. 0273 closed,
  accepted/improved. Slice 9 merged: part A #1214 2f4bbe5e (7.74M, 91 turns, peak 186,870), part B #1215 882be208
  (4.30M, 79 turns); 551 tests. Review #1216 (opus) `partial` after 38 turns, 1.71M: provider 401 (credential, not
  quota; 5-hour 94% at 18:10Z). This session's issue also had a paused 401 start (resume 2026-12-12T18:16Z).
- #1199 check (A + B < 6M): NOT MET, 12.04M vs 8.03M for one session (#1196). B did not redo A (handoff 2.5 KB used);
  A alone cost as much as a whole slice. Decision: back to one implementation session; handoff bullet removed from
  the implementation skill. The lever is a smaller slice, not a split.
- Audit 0273: researcher budgets broken in 4 of 8 bullets (excerpts 146 KB vs 40 KB; 9/17 Reads > 40 lines; Glob `*`
  11 KB; earlier specs by blind offset; scripts 29.6 KB vs 15 KB). Spec reads by later sessions 44-49 KB each.
- Changes: researcher skill budget section replaced (not stacked): no cat of issue/SKILL, earlier specs `Grep ^##`
  first, no Glob `*`, doc/spec Read limit 25 lines, spec <= 25 KB with tables in
  `docs/research/NNNN-<slice>-measurements.md`, else a smaller slice. Reviewer skill: new short read section (no cat,
  each spec section once, results <= 3 KB). Orchestrator: "Split the implementation" -> "One implementation session"
  + "Small specs" (Budget lines in the researcher task); Next = finish slice 9 review (only #1216's left checks,
  export report 1216) + slice 10 spec (heap alignment, #1202 G9) in one graph; #1197 S1 fixed by #1215.
- Expected/check (records 0274-0276): the next spec <= 25 KB and its session <= 5M cache_read; its review <= 3M;
  the next one-session implementation <= 6M. STOP RULE: if the next spec session again exceeds 6M with the cap,
  order no further cost audit (four done: 0264, 0268, 0270, 0273); accept about 7M per spec and record it.
  If the resumed review gets 401 again, send the owner a `question` naming #1216, #1218 and the new session.
- Quota at end of 0273: 5-hour 94% (resets 21:40Z), 7-day 58% (resets 12-15 19:00). No params change.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change.

## Previous: Policymaker #1211, iteration 0273 (trigger: every 3 iterations), pass 1

- Considers records 0270-0272 and reports #1202, #1205, #1208, #1209. All closed; 0270 and 0272 accepted/improved,
  0271 verdict none (review only). Every session done, no crash, no parking except orchestrator #1204 (11,793 s).
- Slice 9 spec chain: spec #1202 7.65M (113 turns, peak 181,743, spec 49,929 B) -> review #1205 NOT-CLEAR (F1 MED,
  F2-F10 low/info) 4.27M -> correction #1208 3.99M -> review #1209 CLEAR 2.00M on sha256 `aefd2309…923b`. Chain 17.9M.
- #1190 check: researcher spec <= 5M NOT MET (#1202 7.65M > 6M): the rule FIRED. Ordered audit
  `audit-researcher-cost-0273` (streams #1202, #1205, #1208; records 0270-0272), no wake: a new audit report calls me
  next iteration. Questions: budgets followed or not, and the chain saving of a spec <= 25 KB with measurement tables
  in a separate file. Reviewer #1205 4.27M > 3M: included in the same audit.
- #1199 check (impl A + B sum < 6M, each < 3.5M; review <= 3.5M): NOT MEASURED yet; slice 9 implementation starts now.
- Change: orchestrator "Next" was stale ("choose slice 9"). Now: slice 9 implementation A -> B -> review on spec
  `aefd2309…923b`; #1209 N1 into B's acceptance; after slice 9 the candidate is a heap alignment slice (#1202 G9).
- Quota at end of 0272: 5-hour 43% (resets 21:40Z), 7-day 54% (resets 12-15 19:00). No params change.
- Next session: read `audit/0273.md`; change the researcher skill or the spec rules, or record why not. Check slice 9
  A + B against the #1199 targets.

## Previous: Policymaker #1199, iteration 0270 (trigger: every 3 iterations), passes 1-2

- Considers records 0268-0269 and reports #1192-#1197. Both closed; 0269 accepted/improved; every session done, no
  fix round, no parking. Slice 8: review #1193 CLEAR (2.40M), impl #1196 merged 7badf5e5 (481 tests), review #1197
  CLEAR (S1 low, S2-S4 info). No third 0-token Policymaker session (#1187 rule not triggered). Notice #1188 open: owner's.
- #1190 checks: researcher spec <= 5M: NOT MEASURED (no researcher session in 0268-0269; check carries to the next
  spec). Cost rule from #1174 FIRED: impl #1196 8.03M, 86 turns, 93,421 per turn, peak 190,571 (> 5M and > 80k),
  although its task body already had a `## Budget` (spec 1-193 once, src/tests by range, short output). So "move the
  budgets into the task body" is already done and did not hold. Reviewer #1197 3.17M (> 3M, 56 turns).
- Ordered audit `audit-impl-cost-0270` (streams #1196, #1197, control #1181; records 0265, 0269) with wake: top 3
  causes, rule followed or not, and an estimate of one session against two sequential implementation sessions.
  Expected gain: about 3M cache_read per slice.
- Change: orchestrator "Current priority": Done += slices 7, 8; Next = slice 9 that reads diagram content
  (`BDHb`/`FPHb`, offline measurable, second-method check) because slices 1-8 serve no "VI computation" or "diagram
  difference" goal task; navigation refinements only on a measured need; one direction study (< 3M) if claims are
  unclear. Carried += #1197 S1.
- Quota at end of 0269: 5-hour 63% (resets 16:40Z), 7-day 47% (resets 12-15 19:00). No params change.
- Pass 2: read `audit/0270.md`; change the implementation skill or the slice chain (split) from it.
- PASS 2 (audit #1200 done, `audit/0270.md`, all 5 exports downloaded). #1196 stream: 66 turns (record 86; engine-side
  mismatch, unexplained), 8.22M, traffic 342,708 B. Causes by token-turns: spec Reads 62 KB 0.89M (Budget allowed,
  followed), src/test Reads 64 KB 0.88M (ranges allowed, wide: cli.py 14.9 KB), typed code+tests 83 KB 0.68M, Bash
  excerpts 55 KB 0.57M. No violation: the 8M is what one context needs for 340 KB of traffic; turns multiply it.
  Split model (not a measured run): cut after code + case/refusal tests saves 2.5-3.0M (A+B 5.2-5.7M).
  #1197 3.29M: whole-file Reads of the new code 87.5 KB + spec 43 KB; that is the review's job, no rule change.
- Change: orchestrator bullet "Split the implementation": task A (code + case/refusal tests, writes
  `.session/artifacts/handoff.md` <= 3 KB) -> task B `blocked_by` A with that input (corpus tests, carried findings,
  cli.md, full suite), no start_branch (A merges at its end, as fix+review graphs did) -> review `blocked_by` B.
  Implementation skill: Grep first, one range <= ~8 KB per Read, appendix range only when writing its code, handoff.
- Expected/check (next slice chain): impl A + B sum < 6M cache_read, each < 3.5M; review <= 3.5M. If the sum is >= 6M,
  or B redoes A's work (re-reads A's files whole), go back to one session and record why. If B starts without A's
  code (merge timing assumption wrong), give B `start_branch` from A's tag instead.
- orders.json {"wake":false,"tasks":[]}. No Owner request, params, profile or evaluator change.

## Previous: Policymaker #1190, iteration 0268 (trigger: iteration 0267 failed: stalled), passes 1-2

- Considers records 0264-0267, report #1187 and request-state 1188 (git 689e95d7). 0264-0266 closed,
  accepted/improved, every session done, no fix round.
- Cause of 0267: Policymaker #1187 (trigger every 3 iterations) produced no tokens, no commit and no report; the engine
  wrote `crashed`, cause `iteration-failed`, "stalled" after 88,634 s (quiet 1440 min). Policy did not change in 0267
  (rev_start = rev_end). Quota was not the cause: at the end of 0266 the 5-hour use was 18% and the 7-day use was 27%.
  No stream is staged, so the cause is unknown and engine-side. The engine already opened notice #1188 for the owner,
  so I send no request. Earlier similar case: #1134 (0255), 0 tokens, `no-execution-file` after parking. If a third
  Policymaker session ends with 0 tokens, send the owner a `question` that names #1134, #1187 and the new session.
- #1174 checks (records 0265-0267): implementation #1181 4.42M, peak 149,239: MET (9.6M -> 4.4M, the rule worked).
  Researcher spec <= 5M: NOT MET. #1177 6.58M/95 turns/peak 188k and #1185 7.01M/95 turns/peak 182k (69-74k per
  turn; the 80k per-turn trigger is not reached). Slice 8 spec is 66,267 bytes; its prototype appendix is 23,614 bytes.
- Ordered audit `audit-researcher-cost-0268` (streams #1185, #1177, control #1181; records 0264-0266) with wake. It
  reruns `audit/metrics/context_growth.py`, names the top 3 causes, proposes at most 2 rules, and deletes the tracked
  pyc. Expected gain: about 2M cache_read per slice.
- No change to `execution/` or params in pass 1. Pass 2: read `audit/0268.md` and change the researcher skill.
- PASS 2 (audit #1191 done, `audit/0268.md`, all 4 streams + records downloaded; pyc deleted; new script
  `audit/metrics/traffic_causes.py`). The #1174 rule was followed in the letter and did not bind where the cost is.
  #1185: Bash `sed -n`/`grep -n` excerpts 90.5 KB (35.6%, 1.18M token-turns at 4 B/token), 28 new prototype scripts +
  30 inline `python3 -c` 51 KB (0.41M), Reads 39 KB. #1177: 150-line spec Read = 35 KB (long lines), spec/doc Reads
  69 KB (1.00M), src/test Reads 66 KB (0.77M), scripts 45 KB. Spec Write itself ~2% (typed at the end): NOT a cause.
  #1185 has two attempts (43 turns 3.06M + 80 turns 7.19M by stream sum); first attempt not analysed.
- Change: researcher skill section replaced (not stacked) by byte budgets: result <= ~3 KB per Read/Bash/Grep
  (`cut -c1-160 | head -40`, Read limit <= 40 lines), excerpts <= ~40 KB per session, earlier specs by `^## `
  section only, one prototype script per question changed by Edit, <= ~15 KB script typed, no `python3 -c` > 400 B.
  Implementation skill NOT changed (#1181 met 4.42M; it read the slice 7 spec twice, 50 KB, 0.56M: option later).
  Not done: move the spec's prototype appendix to a separate file (saves ~0.27M per implementation read only;
  complicates spec sha pins).
- Expected/check (records 0268-0271): the next researcher spec session <= 5M cache_read (audit estimate 5.3M for
  #1185-like, 3.9M for #1177-like, at 2 B/token; estimates, not measured). If it again exceeds 6M, order a cheap audit
  (`audit/metrics/traffic_causes.py` on its stream) to see if the budgets were followed; if not followed, move them
  into the orchestrator task-body `## Budget` line.
- orders.json {"wake":false,"tasks":[]}. No Owner request, params, profile or evaluator change.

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
- Cost triggers: single implementation/benchmark task >5M cache_read, or reviewer >3M -> read its report for whole-file
  reads and add a scoping rule. Provider-waiting retries (attempts, parked_s) inflate cache_read; not task work.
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
