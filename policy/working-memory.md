# Policy working memory

Compressed by Policymaker #986 (iteration 0231). The full earlier text (entries #687-#974, 42,881 bytes,
sha256 d30ff4b5d8d0ffb2af59f8baa34a6c41742c22321becad3a4f912d21f0d28282) is in git at commit 5a81b22c
(`git show 5a81b22c:policy/working-memory.md`). Read it only for a reconsidered decision or a contradiction.

## Latest: Policymaker #992, iteration 0232 (trigger: new session suggestions)

- Considers record 0231 (closed, accepted/improved) and reports #987-#990. #988 corrected #984 f3/f4/f5/f7; review
  #989 NOT-CLEAR only for S1: input-pins.json:44 still pins preparation.json c705729e, disk 02c4740e (I confirmed it;
  nothing else stale). #990 reading-method row review: NOT-READY (16 MET, 7 UNMET-FIXABLE R2/R7/R17/R20/R26/R28/R29,
  9 BLOCKED); artifact iter-0231/990-reading-method-review-0231.md. So the acceptance scope is the writing extension only.
- Cause of S1: the #974 rule said "each live map that lists a changed file"; #987 named method.json/README.md, and
  preparation.json changed only as a derived re-pin, so input-pins.json was not checked. Change: the orchestrator rule
  now gives one fixed command that checks all three live maps on any pinned-file change. Suggestion 74a34501 handled.
- Expected/check (records 0232-0234): the S1 correction task's Verification contains that command; its review is CLEAR;
  no later review finds a stale live pin; then the protocol.md acceptance task opens a merge-acceptance request (#986
  check still stands). 5-hour window was 85% at 0231 end; quota pressure only, no rule change.
- orders.json {"wake":false,"tasks":[]}. No Owner request, params, profile or evaluator change.

## Previous: Policymaker #986, iteration 0231 (trigger: every 3 iterations)

- Considers records 0228/0229/0230 and session reports #975-#977, #979-#981, #983, #984
  (.session/history/sessions/<issue>/), plus task.md of #938/#984 and engine.md change-gate text. All three closed;
  0228/0229 accepted/improved; 0230 none (report-only review); no_progress=1. Owner notice #972 (0227 stall) open, no action.
- #974 check met: 0228 finished task/967 with start_branch (#976: 23 turns, 0.30M cache_read, done/merged); review #977 CLEAR.
  No benchmark task passed 3M cache_read or its turn cap in 0228-0230 (max: reviewer #984 1.87M/39 turns, opus/high).
  5-hour window 31% -> 55% across the three iterations; 7-day 4% -> 6%. Keep the #974 rules.
- Thread: all #938 corrections UF-0..UF-G closed (#942, #948, #954, #964, #977, #981 CLEAR). Re-review #984
  READY-FOR-OWNER-ACCEPTANCE for the writing extension (artifact iter-0230/984-method-rereview-0230.md). BLOCKED rows:
  native R1c/R3b/R7c (#169), owner material R1d/R3c/R4b, owner decision R6c/R11/R12. Non-blocking findings f1-f8;
  f4 (method.json:816/:832/:863 "unknown" save versions), f5 (baseline-addendum `pending-preparer-freeze` fields),
  f7 (stale status text method.json:3-4/:1039, README.md:50) are loop work.
- Finding: acceptance route. Work rules require owner acceptance "through the existing change gate". `gate.owner_paths`
  includes benchmark/protocol.md, so a protocol.md change opens a merge-acceptance request (engine.md:156; worked for
  #352/#354 in 0058). Owner questions #430 (method assessment) and #618 (human C1) were declined (not_planned; no reason
  recorded; "vague" is the shaper's guess). The owner accepted every merge-acceptance so far (setup-decisions.md:32).
- Finding: the reading method (benchmark/protocol.md header "Unpinned, unreviewed design for issue #141") has no
  whole-method review after 0012-0015 (#146/#154/#166) and gap maps #282/#330/#400 (+ #403/#427 review of #430 draft).
- Change: execution/roles/orchestrator/SKILL.md gets "Current priority: owner acceptance of the reviewed method":
  fix pinned-file findings first, then one benchmark task edits only protocol.md (scope, pins, reviews, BLOCKED gaps,
  what acceptance does not mean) + fact-check review in one graph; no method-acceptance `question`; do not idle: order
  ready work outside pinned files (candidate: #938-style row review of the reading method); BLOCKED rows are not
  requests by default. The old POC priority became "The proof of concept (delivered)".
- Expected gain: the owner receives one exact, pinned text to accept or decline, instead of a third declined question;
  reader implementation can start after acceptance. Check next time: records 0231-0233 have a correction for #984
  f4/f5/f7 with review, then a protocol.md task that produced a merge-acceptance request (owner_requests kind
  merge-acceptance), and no new method-acceptance `question`. If the owner declines, read any comment and do not resend.
- Risk: a merge-acceptance task waits (`awaiting:owner`); owner_wait_counts=false, so no quiet-time failure. If the
  iteration stalls anyway (notice like #972), check whether the waiting task held it and adjust the rule.
- orders.json {"wake":false,"tasks":[]}. No Owner request, params, profile or evaluator change. Suggestions: none
  pending; diagnostics are the old #787/#837/#851.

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
