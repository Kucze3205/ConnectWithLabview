# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Latest: Policymaker #1101, iteration 0249 (trigger: every 3 iterations)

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

## Previous: Policymaker #1082, iteration 0246 (trigger: every 3 iterations)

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
