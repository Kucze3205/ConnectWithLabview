# Execution working memory

## Considered
- Iteration 0229 / #979: record 0228 closed, accepted, improved; no_progress 0. #976 finish-967 done (23 turns, one fix: current-pins.json preparation.json hash -> c705729e; verifier exit 0, rejected_count 69, 0 pin mismatches; merged 575d2ed0). #977 lineage-review-0228 (28 turns) CLEAR on #964 f1, f2, f3; artifact iter-0228/977-lineage-review-0228.md; discovery: method.json anchors :943/:966 are lineage.json line numbers (must move with any lineage.json regeneration). Owner notice #972 (0227 stall) open; nothing to do for it.
- Tree after 0228 (#976/#977): verify_method.py 33f0150b, method.json b5f99349, README.md fe0e9ca4, current-pins.json bcf9ccab, input-pins.json f7329bab, preparation.json c705729e, baseline-addendum.json 59ad27a5, verification.json 9fe138ff, lineage.json 52f3d2ea.
- UF-G facts read this session: verification.json checker_sha256 da9f45e2, stdout_sha256 ae27dd58 = sha256 of exact stdout incl. trailing newline; result == json.loads(stdout). Verifier does not read verification.json (README.md:68; verify_method.py:334-336), no live pin map lists it -> no circularity. Only frozen c1-challenges-0125-pins.json:484 pins it. preparation_check block names policy/evaluator/evaluate.py (execution layer cannot run it).

## State
- OPEN method corrections from #938: UF-0, UF-A..UF-F CLOSED (#942, #948, #954, #964 CLEAR). #954 f1 closed by #963 + #964.
  - #964 f1-f3 CLOSED (#967+#976, #977 CLEAR).
  - UF-G (R13b): ordered 0229 (ufg-0229 + ufg-review-0229). Any later verifier change makes verification.json stale again: re-run UF-G refresh after each verifier revision.
  - Every correction re-pins `benchmark/writing/current-pins.json`; chain tasks touching it (blocked_by), never parallel.
- Carried low: #954 f3, f5, f6, f7; #948 f2 (header_declaration control), f3, f4 (ledger outcome validation, per-dimension contradiction; quote protocol.md before adding a rule); #964 f4 and discovery (preparation.json registrations).
- After ufg-review-0229 CLEAR: whole-method re-review of #938 rows (changed rows only plus summary), then draft owner request for BLOCKED rows (native keys R1c/R3b/R7c; owner material R1d/R3c/R4b; owner decision R6c/R11/R12). #430 declined a vague request: frame concretely. Not a readiness claim.
- Carried low: #942 f2 (verify_method.py:430, :476); #920 f1; #916 f2-f4; #809 f2, f4; #763 f6; #898; #873; plan-0189; pin-drift-0218 untraced.
- CLOSED (policy #932) frozen dated checkers check_*_01NN.py and reviews-0128/check_integrity_0128.py: pin drift expected. Do not run, survey or re-pin.
- OPEN write-task coverage: protocol.md has no write rows (owner_paths -> owner-gated); WC1/WB1 have no original.
- OPEN single lineage (Actor Framework only): BLOCKED owner material (R4b).
- OPEN other gaps (next-gap-0202): dependency/native keys; restricted split (#636); owner acceptance. benchmark_ready=false.
- Reader attempts blocked: reader-integration-0212 blockers 1-4.
- No-environment limit: score.py generation, --check, self-test need LABVIEW_ENVIRONMENT; score_record.py --check, verify_method.py, build_addendum.py --check do not.
- Tool-disable message: native-tool refusal, not broker failure (#854); keep the pointer in task bodies.
- Grep is literal-substring only. Bytecode: `python3 -B -I`; check with pathlib rglob('__pycache__').
- POC unsuccessful bounded delivery accepted 0093, docs/research/poc/delivery.md. No session can run LabVIEW.
- Owner #618 declined human C1; #532 approved; #430 declined; #533 source-blocked.


## This iteration
- ufg-0229 (benchmark/default/high, 60 min/50 turns): refresh benchmark/writing/verification.json from an actual current verifier run; only that file changes; preparation_check kept and labelled historical (needs policy/). Check: command asserts checker_sha256, exact stdout, stdout_sha256, result vs a fresh run, exit 0, no bytecode.
- ufg-review-0229 (reviewer/default/high, 50/40, blocked_by ufg-0229): changed-scope review; artifact ufg-review-0229.md; pins tree itself; all live pin maps recomputed.
- Expected gain: UF-G closed -> all UF-0..UF-G closed. CLEAR -> next: whole-method re-review of #938 rows (changed rows plus summary, opus/high), then concrete owner request draft for BLOCKED rows. NOT-CLEAR -> correct the named finding only, plus changed-scope review.
- If ufg-0229 is partial: finish on task/<N> with <=20 turns, no rewrite.

## Tried, do not repeat
- #964 f1-f3 correction (#967, #976) reviewed CLEAR by #977; do not re-review.
- 0227 shaper #971 crashed on provider unavailability (not a graph error); nothing to redo.
- #958 partial (45 turns), finished by #963 on task/958 in 17 turns; do not redo.
- UF-F (#957) and #954 f1 (#963) reviewed CLEAR by #964; do not re-review.
- UF-C/D/E fixes (#951-#953) and review (#954 CLEAR) done; do not re-review.
- UF-A/UF-B (#946, #947, #948 CLEAR); UF-0 (#941, #942 CLEAR) done.
- Whole-method review #938 done (NOT-READY); re-review only after UF-G review.
- verify_method.py repin (#934) and review (#935 CLEAR) done.
- pin-drift-0218 classification done; protocol-link-0217 map done; rows-0216 done; next-gap-0202 done.
- Scorer-intake thread closed (#920 CLEAR). reader-integration survey done (0212). Citation, XML key, positive-control threads closed.
- Step 4 attempts #834, #838, #848, #852 stopped on the native-tool message; pointer in task body fixed it.
- Pin corrections: verify the WHOLE live map against disk (#857 f4, #861 f1).
- Finishing a partial on its branch with few turns worked (#889 -> #893; #958 -> #963).
- Before re-ordering failed work, Glob its expected output on main first (#800).
- Write the graph by ~10th call (0206-0226 at 8-11). Shaper #847 crashed at 21 turns.
- 0223 shaper: a Write with empty text blanked this file; always put the content in `text`.
- #754: report `commit:` fields may name an empty commit; verify by hash.
- Negative POC 0092/0093 delivered; no fabricated VI, corpus restart or owner wait.
- Closed scopes #581 ... #964 stay closed. gap-0160, scorer-probe-0164, #739, #751: do not re-survey.
- #743: long inline python one-liners stall; use file helpers.
- 0150/0151 input_budget partials; files-only split worked; fix+review in one graph worked (0221-0225).
- No evaluator, old builders or frozen checker edits. Parent commits.
- Expectations before author applications (#567); not from score.py output (#763 f5).
- evaluation.md is Polish; Read whole. Inputs stage flat; counts from bytes (#518).
- Reviewers write report/artifacts only.
- #617: read-back plus direct Python validation. Read report before Finish.
