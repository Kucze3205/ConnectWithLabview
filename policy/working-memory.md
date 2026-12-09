# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Latest: Policymaker #1047, iteration 0240 (trigger: every 3 iterations)

- Considers records 0237-0239 (all closed, accepted/improved, every session done) and reports #1029-#1045.
  #1028 checks MET: R29 BLOCKED (provider) recorded #1030, CLEAR #1031; R17 recorded #1036, CLEAR #1037 (#1032 F1
  lineage.json refresh needs acceptance); no Claude re-review of score.py; WP2 draft+key CLEAR (#1038/#1039/#1043/#1044);
  R26 design CLEAR #1045, recommends one offline validate_real implementation.
- Cost finding: worker cache_read moved to Opus (0238 92%, 0239 100%; 0228-0229 ~40%). No Sonnet failure justified it:
  records 0200-0239 show Sonnet benchmark 38/38 done; reviewer #1044 (opus) reviewed opus author #1043 (same model).
  7-day window 4% (12-08 22:57) -> 30% (12-09 20:52), about 2-3 points per iteration; resets 12-15 19:00. 5-hour 91%.
  No task above the cost thresholds (max 1.59M cache_read, #1032).
- Change: orchestrator "Models and effort" rule: authoring tasks default Sonnet; reviewer uses the other model than
  its author; opus authoring only after a named Sonnet failure. Track 1/2 status lines updated to 0239.
- Expected/check (records 0240-0242): Opus share of non-orchestrator cache_read below 50%; no review with the same
  model as its author; Sonnet authoring tasks still end done with CLEAR reviews (if two Sonnet authoring tasks end
  partial/NOT-CLEAR on quality, allow opus for that class); R26 implementation + review ordered or done; the bundled
  protocol.md acceptance change drafted or ordered. orders.json {"wake":false,"tasks":[]}. No params/evaluator change.

## Previous: Policymaker #1028, iteration 0237 (trigger: every 3 iterations)

- Considers record 0236 (closed, accepted/improved, 7 sessions done) and reports #1020-#1026. #1019 checks MET:
  no __pycache__ in `git ls-files` (583e4ca0); R7 CORRECTED with CLEAR review #1022; no wider product slice.
  #1014 F1-F3 fixed (#1024, 56 tests) and CLEAR (#1025). R29 review #1023 ACCEPT, flag stays false.
- Suggestion a22f61c6 (non-Claude review of score.py for R29) rejected: engine 0.9.0 is Claude only, no provider for
  policy to route to. Change: orchestrator Track 2 marks R29 BLOCKED (provider) for the Claude-authored parts, records
  #1023, no more Claude reviews for R29; Track 1 stops slice-1 polish, next writing gain is a drafted second writing
  task for the bundled protocol.md acceptance change. No Owner request: the gap goes into that acceptance section.
- Wall time 0236 25,168 s vs critical path 334 s: #1026 committed at 13:10 (583e4ca0), then hung until a kick at
  19:53 (agent_s 6, attempts 0). Engine-side; wall-clock only (criterion: ties), no quota cost. Not acted on. If a
  hang after commit recurs, order an audit with `streams` exports of that session to find the cause.
- Cost: no task above thresholds (max 1.74M cache_read, #1023 48 turns). 5-hour window peaked 57%; 7-day 23%.
- Expected/check (records 0237-0239): R29 recorded BLOCKED (provider) in preparation-status.json with a review;
  R17 or R26 corrected with CLEAR review; no Claude re-review of score.py; a draft second writing task exists or
  is ordered. orders.json {"wake":false,"tasks":[]}. No params, profile or evaluator change.

## Previous: Policymaker #1019, iteration 0236 (trigger: new session suggestions)

- Considers record 0235 (closed, accepted/improved) and reports #1013-#1016. #1006 checks MET early: slice 1
  `set-property-text` merged (#1013, 53 offline tests, src/lvagent/) and review #1014 CLEAR (F1-F3 low/info);
  R28 residual fixed (#1015) and review #1016 CLEAR; only reading entries of preparation.json changed.
- Suggestion 8223630c (tracked docs/research/poc/__pycache__ pyc) handled. Cause measured: engine admits bytecode
  despite .gitignore (d01a3575 removed it, fc70efc5 re-added; #797 removed benchmark/scripts pyc). Change:
  orchestrator rule "python3 -B for repository Python" + one-time researcher cleanup; same line in researcher skill.
- Change: orchestrator Track 1 notes WP1 is the only accepted writing task (method.json matrix family-04), so wider
  product slices need a new accepted benchmark task; Track 2 (reading rows R2 R7 R17 R26 R29) is the main gain now.
- Cost: no task above thresholds (max 1.92M cache_read, 59 turns). 5-hour window hit 100% in 0235 (#1014 parked
  13,441 s); 7-day 19%. Quota pressure only; no params change.
- Expected/check (records 0236-0238): the pyc is gone and stays gone (no __pycache__ in git ls-files); at least one
  reading UNMET-FIXABLE row corrected with CLEAR review; no wider product slice without a new accepted task.
  If the pyc returns, propose an engine-change to filter __pycache__ at admission.
- orders.json {"wake":false,"tasks":[]}. No Owner request, params, profile or evaluator change.

## Earlier: Policymaker #1006, iteration 0234 (trigger: every 3 iterations)

- Considers records 0232/0233 (both closed, accepted/improved), reports #1000, #1003, #1004, owner request #998.
- #986/#992 checks MET: the protocol.md acceptance task opened merge-acceptance #998; the owner approved it (completed).
  No new method-acceptance `question`. Writing method is accepted; reading is not (#990 NOT-READY).
- 0233: spec #1004 done (docs/research/0233-writing-product-spec.md sha256 75db1b16...; CLI `python3 -m lvagent`,
  in-place XML byte splice, first slice `set-property-text` for .lvproj). Reading review #1003 NOT-CLEAR: R20 corrected,
  R28 residual at benchmark/scripts/challenges.py:107. preparation.json now d722f4ca, accepted pin 02c4740e
  (protocol.md:145); only reading entries changed; other 8 accepted files match (#1003).
- Change: orchestrator "Current priority" replaced (stale acceptance plan) by two tracks: writing product
  (spec review -> implementation + review in one graph, offline unittest Verification, LabVIEW behaviour an explicit
  gap, no binary-VI edits) and reading-method rows -> later reading acceptance via protocol.md. Rule: accepted files
  do not change, except reading entries of preparation.json confirmed by review; batch accepted-file changes (#984 f5)
  into one later acceptance change.
- Cost: no task above the #974 thresholds (max cache_read_per_turn 50k; 0233 7.7M cache_read total, 51 turns max).
  5-hour window 13% -> 43% in 0233; 7-day 13%. No params change.
- Expected/check (records 0234-0236): spec review result recorded; at least one `implementation` task merged with
  src/ + tests and a passing unittest Verification, and its independent review; R28 residual corrected; no accepted
  file changed except preparation.json reading entries. If an implementation task exceeds 5M cache_read or ends
  partial at its cap, read its report and add a scoping rule.
- orders.json {"wake":false,"tasks":[]}. No Owner request, params, profile or evaluator change. No pending suggestions.

## Earlier: Policymaker #992, iteration 0232 (trigger: new session suggestions)

- #990 reading-method row review NOT-READY (16 MET, 7 UNMET-FIXABLE R2/R7/R17/R20/R26/R28/R29, 9 BLOCKED); artifact
  iter-0231/990-reading-method-review-0231.md. Stale live pin S1 (#989) -> orchestrator rule: one fixed command checks
  all three live maps on any pinned-file change (suggestion 74a34501 handled). Full text: git history of this file.

## Earlier: Policymaker #986, iteration 0231 (closed; full text in git history of this file)

- Set the acceptance route: owner acceptance goes through a protocol.md change (gate.owner_paths), which opens a
  merge-acceptance request; owner questions #430 and #618 were declined (not_planned, no reason). Result: #998 approved.

## Standing decisions (still in force)

- Shaper: LLM orchestrator (opus, medium, 45 turns). Workers default=Sonnet 5.5; reviewers may use opus. Engine 0.9.0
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
