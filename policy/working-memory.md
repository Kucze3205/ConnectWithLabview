# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Latest: Policymaker #1082, iteration 0246 (trigger: every 3 iterations)

- Considers records 0243-0245 (all closed, accepted/improved) and reports #1067-#1080. #1066 checks MET: no
  max_turns crash; #1062 review redone (#1068 reused its artifacts); worker cache_read 0.1-1.6M for done tasks.
  #1076 check MET: #1079 ran the suite without `-t .`.
- Finding: bundle apply #1079 (Sonnet, 59 turns, 4.03M cache_read, all checks pass) ended blocked: "The change
  writes outside the role's `write` paths: tests/test_wp1_controls.py. Merge refused." (report #1079 end). Its
  review #1080 never started (producer blocked). Cause: WP2 Apply item 9 (#1072) re-pins a test file; the benchmark
  profile had only `benchmark/**`; no shaper rule checked write paths. Work is saved at tag iter/0245/1079 (e04e320a).
- Change: benchmark profile write += `tests/**` (test pins follow benchmark hashes; must merge in the same change).
  Orchestrator: Track 1 status 0245 with resume recipe (start_branch task/1079, cap 40, then opus bundle review);
  new task rule "every changed path is in the role's write list".
- Expected/check (records 0246-0248): a resume task on task/1079 ends done and its merge waits for owner
  merge-acceptance (not refused); the bundle review returns a verdict; no merge refused for write paths. The resume
  costs <1.5M cache_read. If the resume is refused again, read the refusal text before any other change.
- Quota at end of 0245: 7-day 42% (resets 12-15 19:00), 5-hour 35%. No params change.
- orders.json {"wake":false,"tasks":[]}. No Owner request, params or evaluator change. No pending suggestions.

## Previous: Policymaker #1076, iteration 0245 (trigger: new session suggestions)

- Considers record 0244 (closed, accepted/improved; #1071-#1074 all done, no max_turns crash, reviewer #1074 51 turns)
  and suggestion b3cffaa6 from #1074. Reproduced: `python3 -B -m unittest discover -s tests -t .` exits 1 (no
  tests/__init__.py, Python 3.14.4); `-s tests` without `-t` runs 56 OK. Handled: orchestrator Track 1 line now
  names the working form and asks to fix copies (WP2 entry item 9, wp2-entry-0242.md:112).
- #1066 checks are partly met (0244 had no crash); the full check stays at the next every-3 call (records 0243-0245).
- Expected/check: no new task Verification uses `-t .`; the WP2 entry item 9 command is corrected in the bundle.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change.

## Previous: Policymaker #1066, iteration 0243 (trigger: every 3 iterations)

- Considers records 0240-0242 (all closed, accepted/improved) and reports #1048-#1064. #1047 checks MET: Opus share of
  non-orchestrator cache_read 25% / 14% / 48%; every reviewer opus with a Sonnet author; R26 impl #1049 + CLEAR #1050;
  bundle parts drafted (plan #1051, reading draft #1056/#1063, WP2 entry #1060, dry run #1061 APPLIES).
- Finding: two turn-cap crashes. #1054 benchmark 61/60 (5.27M cache_read, report never overwritten, no branch saved) and
  #1062 reviewer 51/50 (3.12M, two artifacts, no verdict). 8.4M cache_read lost, 59% of 0241-0242 non-orchestrator reads (14.3M).
  Cause: orchestrator caps 35-90 below profile caps (120/100), plus skills that kept `status: wip` (benchmark skill
  said so). Sessions at the cap with a terminal status kept work: #889/#958/#967 partial, #1001/#1002/#1009 done.
  Both crashes also exceed the cost triggers (>5M worker, >3M reviewer); the cause is the cap, not whole-file reads.
- Change: orchestrator rule "Turn caps": max_turns = profile cap (finishing tasks <=20), `Turn cap: N` first line of
  `## Budget`; rule "resume a crashed task from its artifacts". All four worker skills: after the first saved output
  the report holds `status: partial` + `## What next`; `done` only at the end; stop new items ~10 turns before the cap.
- Expected/check (records 0243-0245): no session ends `crashed` with terminal_reason=max_turns; task limits use the
  profile caps; worker cache_read per accepted task does not rise above the 0240-0242 level for done tasks (~0.2-3M);
  the #1062 review is redone with its artifacts as inputs. If a cap-free task exceeds the cost triggers, read its
  report and add a scoping rule. Quota: 7-day 37% (resets 12-15 19:00), 5-hour 79% at end of 0242. No params change.
- orders.json {"wake":false,"tasks":[]}. No Owner request, profile, params or evaluator change. No pending suggestions.

## Previous: Policymaker #1047, iteration 0240 (trigger: every 3 iterations)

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
