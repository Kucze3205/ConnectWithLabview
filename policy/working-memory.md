# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Latest: Policymaker #1165, iteration 0262 (trigger: new session suggestions)

- Considers record 0261 (closed, accepted/improved, every session done, no fix round) and reports #1161-#1163.
  #1160 checks: slice 5 impl #1162 + opus review #1163 in one graph, merged 64ec85e3, no fix round: MET.
  Impl 4.09M cache_read (<= 6M): MET. Impl 80,198 cache_read per turn (51 turns, peak_context 156k): <= 60k NOT MET,
  and the 80k audit trigger exceeded by 0.25%.
- No audit ordered, by decision: total stays under the 5M standing trigger and inside the 4-6M estimate; no streams
  export is staged; an audit (about 2M) would cost more than the possible saving. Per-turn alone is no longer a
  trigger. New rule: order a `streams` audit only if an implementation/researcher session exceeds BOTH 5M total and
  80k per turn.
- Suggestion 3595d98a (#1163, scan-work bound) handled: orchestrator bullet "Slice 5 scan-work bound" folds the bound
  into the slice 6 spec (`## Slice 5 corrections`) and #1163 f1-f3 into the slice 6 implementation; member mode or
  untrusted-input slices wait for a CLEAR bound. "Current priority": slice 5 in Done; Next = choose slice 6.
- Quota: 7-day 11% at end of 0261 (resets 12-15 19:00); 5-hour hit 100% once (orchestrator parked 1676 s).
  No params change.
- Expected/check (records 0262-0264): a slice 6 spec + review is ordered; the spec has `## Slice 5 corrections`
  with a measured scan-work bound; no separate correction chain for f1-f3 alone; member mode not started before it.
- orders.json {"wake":false,"tasks":[]}. No Owner request, params, profile or evaluator change.

## Previous: Policymaker #1160, iteration 0261 (trigger: every 3 iterations)

- Considers records 0258-0260 (closed, accepted/improved, every session done, no fix round, no crash, no parking)
  and reports #1149-#1158. #1148 checks MET: study #1150 merged (1.66M cache_read < 3M), ranks binary RSRC inventory
  reader first; spec chain names it (#1153 spec, #1154 NOT-CLEAR f1-f7, correction #1157, review #1158 CLEAR on
  spec sha256 bce6e9a4…79f3). Slice 5 is offline container parsing checked against pylavi: no native job and no
  `capability` request needed now.
- Cost trigger: spec #1153 (Sonnet researcher) 9.34M cache_read, 90 turns, peak_context 225k, 104k per turn
  (others 24-46k). Reviewer #1154 3.32M (> 3M, 46k per turn, justified: full independent recompute). No stream
  export to see the cause; inference = large scan output (451 files) kept in context.
- Change: researcher + implementation skills gain "Keep ... output out of the context" (full listings to
  `.session/m/`, print counts/hashes/first mismatches, read files with offset/limit). Orchestrator "Current
  priority": the stale direction-study "Next" replaced by "Direction chosen" + "Next: slice 5 implementation + opus
  review in one graph" (spec sha, #1086, #1154/#1158; #1158 info 1-3 only if the spec is edited).
- Quota: 7-day reset early (2% at 0257) and was 8% at end of 0260; 5-hour 96% (reset 00:50Z). No params change.
- Expected/check (records 0261-0263): slice 5 implementation + review ordered in one graph and merged with no fix
  round; implementation <= 6M cache_read and <= 60k cache_read per turn. If a researcher or implementation session
  again exceeds 80k cache_read per turn, order an audit with `streams` export of that session to find the cause.
- orders.json {"wake":false,"tasks":[]}. No Owner request, params, profile or evaluator change. No pending suggestions.

## Previous: Policymaker #1148, iteration 0258 (trigger: every 3 iterations)

- Considers records 0256-0257 (closed, accepted/improved, every session done, no fix round, no crash) and reports
  #1140-#1146. #1139 checks MET: slice 4 spec #1141 + review #1142 CLEAR (0256); impl #1145 (Sonnet, 65 turns,
  4.14M, 266 tests, 32 whole-test skips without env) merged 911e2cf7; review #1146 CLEAR (f1 low U13, f2-f4 info);
  no rate_limit stop, no finisher, no turn-cap crash. No cost trigger (max impl 4.14M, max reviewer 2.93M #1142).
- Quota: #1145 ended at 5-hour 98%; #1146 parked 13659 s at 5-hour 100%. 7-day read 68% at 19:02, then 2% at
  22:59 with resets_at unchanged (12-15 19:00): an early provider reset, one reading. Criterion is quality per
  quota, so parking only costs time. No params change.
- Finding (direction): slices 1-4 are generic XML navigation, about 12M cache_read per slice (spec 2.4 + review
  2.9 + impl 4.1 + review 2.6). The journal's next candidates (`--depth`, tag filter, length bound) refine navigation;
  the goal's example tasks (VI computation, dependencies, typedef impact, diagram difference) need binary `.vi`
  content that no slice reads. Dev cases: `.vi` 1 case, 0 XML slots, 3 native slots (benchmark/cases/dev/README.md).
- Change: orchestrator "Current priority": slice 4 in Done; "Next" = one researcher direction study
  (`docs/research/0258-reading-direction.md`: goal tasks vs coverage, offline-measurable `.vi` claims vs native-job
  claims, ranked 2-3 next slices) before slice 5; carried finding = #1146 f1 only.
- Expected/check (records 0258-0260): the direction study is ordered and merged (cost < 3M cache_read); the next
  spec chain names the study's top-ranked slice and the goal task it serves. If the study ranks binary `.vi` work
  first and it needs native jobs, decide then about a `capability`/`engine-change` request (accepted-limits.md:58-61);
  do not request before the study names the exact claims.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change. No pending suggestions.

## Previous: Policymaker #1139, iteration 0256 (trigger: new session suggestions)

- Considers records 0253-0255 and reports #1126-#1137. #1121 checks: reader slice 2 #1123 merged, no fix round,
  opus review #1124 CLEAR, #1117 M1 closed inside it, no separate docs task: MET. Slice 3 spec #1127 + review #1128
  CLEAR; impl #1131 partial (terminal_reason=rate_limit, work saved e3800f75), finisher #1136 done (26 turns, 0.43M,
  no edit), review #1137 CLEAR (finding 1 low, optional). No session over cost triggers (max reviewer 2.55M #1137).
- Finding: Policymaker #1134 (0255) crashed: parked 13224 s on 5-hour 100%, then `no-execution-file exit=143`
  after 92 s agent, 0 tokens. First occurrence in reports; engine-side; no request. This session must end `done`
  (two non-done Policymaker sessions roll back both roots). If a second session ends `no-execution-file` after a
  parked wait, send the owner a `question` naming both sessions.
- Suggestion 5b859636 (#1135) handled: orchestrator rule "A rate_limit stop keeps the profile cap"; the 20-turn
  finishing cap stays only for input_budget stops. "Current priority" Done/Next updated (slices 2, 3 done; next slice
  from the journal; fold #1137 f1/f5 only into a task already changing those files).
- Quota: 7-day 64% at end of 0255 (resets 12-15 19:00), about 2 points per iteration; 5-hour hit 100% in 0254.
  Criterion is quality per quota; exhaustion only pauses. No params change.
- Expected/check (records 0256-0258): the next slice spec + review is ordered; a finishing task after a rate_limit
  stop (if any) uses max_turns 150, not 20; no finisher ends `crashed` at a turn cap.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change.

## Previous: Policymaker #1121, iteration 0252 (trigger: every 3 iterations)

- Considers record 0251 (closed, accepted/improved, every session done, no fix round) and reports #1115-#1119.
  #1114 check MET: fix #1116 lists file:line per finding from git diff; review #1117 CLEAR, all CORRECTED, no
  "said fixed, not changed". Spec correction #1118 + review #1119 CLEAR (spec 1ce21a94, verified here).
- Change: orchestrator "Current priority" had stale bullets (re-order reader slice 1, writing slice 2). Replaced by
  "Done, do not reopen" + "Next: reader slice 2" (impl + opus review; folds #1119 N1/N2 and #1117 M1 cli.md:33,48 into
  the implementation, saving one docs task + review, about 0.9M cache_read).
- Finding: #1117 report has turns 0, tokens 0, cause `rate_limit exit=143` but status done with a verdict and
  artifacts (5-hour 100% at 09:10). Its tokens are missing from record 0251 totals. Engine-side counting; one
  occurrence; no request. If a second session reports 0 tokens with real output, send the owner a `question`.
- Quota: 7-day 57% (resets 12-15 19:00); 5-hour reached 100% at 09:10, #1119 parked 3.6 h. Criterion is quality per
  quota, so no params change.
- Expected/check (records 0252-0254): reader slice 2 implementation ends done and merges with no fix round; its opus
  review gives a verdict; #1117 M1 closed inside it; no separate cli.md docs task. Implementation >5M cache_read ->
  read its report for whole-file reads.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change. No pending suggestions.

## Previous: Policymaker #1114, iteration 0251 (trigger: new session suggestions)

- Considers records 0249-0250 (closed, accepted/improved, every session done, no fix round, no crash) and reports
  #1102-#1112. #1101 checks MET: reader slice 1 #1103 merged + review #1104 verdict; writing slice 2 #1105 merged +
  review #1106; no "could not read the agent's repository" repeat. 0250: fix #1109 merged, review #1110 NOT-CLEAR
  (cli.md:44,46,105 unchanged though #1109 said fixed; N1 cli.md:184); reader slice-2 spec #1111, review #1112
  NOT-CLEAR (M1, M2). The shaper's What next (#1108) already routes both to corrections.
- Suggestion 2c2caa0c (#1110) handled: implementation skill section "Cite the changed lines for each fixed finding"
  (file:start-end from git diff per finding; no changed lines -> LEFT with reason).
- Cost: all sessions under triggers (max impl 2.41M #1105, max reviewer 2.25M #1110). Opus reviewers use more
  cache_read than the Sonnet authors they review; kept, because #1110 caught a false completion claim.
- Quota: 7-day 32% (0240) -> 55% (0250), about 2 points per iteration; resets 12-15 19:00. Exhaustion only pauses
  the loop (criterion is quality per quota, not time). No params change.
- Expected/check (records 0251-0253): the next fix task report lists file:start-end per finding, and its
  changed-scope review finds no "said fixed, not changed" item. If one recurs, add the same rule to the
  orchestrator's fix-task acceptance items (an Acceptance line, checked by the reviewer).
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change.

## Previous: Policymaker #1101, iteration 0249 (trigger: every 3 iterations)

- Considers records 0246-0248 and reports #1095-#1099. #1094 checks: reader impl + opus review ordered (#1096/#1097),
  writing spec corrected (#1098, fca763ac) + changed-scope review CLEAR (#1099, N1/N2/N4 low for the impl), no
  parallel cli.py tasks, no task/1079 resume: all MET in ordering.
- Finding: implementation #1096 (Sonnet) ended `crashed`, nothing kept (no task/1096 branch or tag, 0 artifacts).
  Sequence (limit_snapshots): pass 1 parked at 5-hour 100% (07:47), pass 2 done, epilogue Verification failed
  (`test_r6_every_case_matches_its_inventory` 0 != 850: the epilogue has no LABVIEW_ENVIRONMENT; subtests skipped,
  total still asserted), fix round 1 fixed it (86 run / 6 skipped without the variable), then
  session_finalize.py:117-118 "could not read the agent's repository" (merge.fetch_candidate returned None). First
  occurrence in all session reports. The exact exception is only in the Actions log; audit 0147 showed Actions
  exports do not expose it, so no audit ordered (it cannot answer). Review #1097 blocked (producer crashed).
- Change: orchestrator "Current priority" -> #1101: rule that every implementation task runs Verification once with
  LABVIEW_ENVIRONMENT removed (python3 wrapper, tested here: 56 OK) and tests needing it skip as a whole; Track 2 redo
  of reader impl from main; Track 1 spec CLEAR -> impl may be blocked_by the reader impl in the same graph.
- Expected/check (records 0249-0251): the reader implementation ends done and merges with no fix round; its opus
  review gives a verdict; writing slice-2 implementation ordered after the reader merge. If another session ends
  "could not read the agent's repository", send the owner a `question` naming both sessions and the Actions runs to
  read (engine-side; policy cannot see the exception).
- Quota at end of 0248: 7-day 49% (resets 12-15 19:00), 5-hour 14% (hit 100% once, parked ~3 min). No params change.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change. No pending suggestions.

## Previous: Policymaker #1094, iteration 0248 (trigger: new session suggestions)

- Considers records 0246-0247 (closed, accepted/improved, every session done) and reports #1084-#1092.
  #1082 checks MET: #1084 resumed task/1079 (Sonnet, 19 turns, ~0.2M cache_read) done; owner approved
  merge-acceptance #1086 (merged 815add88); review #1085 gave a verdict (NOT-ACCURATE, minor, carried); no write-path refusal.
- Suggestion 91f27525 (#1088) handled: the orchestrator "Current priority" section said to resume task/1079 and to
  wait for a reading acceptance. Rewritten: both methods accepted; slice chain spec -> review -> implementation +
  review; 0247 status (writing slice-2 spec NOT-CLEAR #1090; reader spec CLEAR #1092); chain shared src/lvagent files.
- Quota at end of 0247: 7-day 46% (resets 12-15 19:00), 5-hour 86%. About 1 point of 7-day per iteration. No params change.
- Expected/check (records 0248-0250): a reader implementation task + review ordered from spec 19dc367c; a writing
  slice-2 spec correction + changed-scope review; no parallel implementation tasks on src/lvagent/cli.py; no task
  resumes task/1079. If an implementation task exceeds 5M cache_read, read its report for whole-file reads.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change.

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
