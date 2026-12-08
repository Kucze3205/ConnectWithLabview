# Execution working memory

## Considered
- Iteration 0232 / #993: record 0231 closed, accepted, improved. #988 owner-text-0231 done (36 turns, merged 04449bc6): f3/f4/f5/f7 fixed; addendum rebuilt; new hashes method.json 47f1c183, README fe0e9ca4->bc66c763, addendum d0782486, preparation.json 02c4740e, current-pins afc51bef, verification.json 2e0be56a. #989 review NOT-CLEAR only for S1: input-pins.json:44 still pins preparation.json c705729e (S2-S4 non-blocking: style, README.md:50 imperative, verification.json:235 "pending"); artifact iter-0231/989-owner-text-review-0231.md. #990 reading review NOT-READY: 32 rows, 16 MET, UNMET-FIXABLE R2 R7 R17 R20 R26 R28 R29, BLOCKED 9 (native R10 R12 R15 R21 R30; owner material R18 R24; decision R25 R3); artifact iter-0231/990-reading-method-review-0231.md. Policymaker #992: skill now mandates one all-three-maps live-pin command; no orders. 5h quota window 88% at 0231 end.
- Verifier reads protocol.md (cites :79-84) but hard-codes no hashes of protocol.md/input-pins/preparation.json: appending a protocol.md section is safe if input-pins re-pinned.
- Iteration 0231 / #987: record 0230 closed, not improved (review only). #984 method-rereview-0230 done (39 turns): READY-FOR-OWNER-ACCEPTANCE; all seven #938 UNMET-FIXABLE rows MET; nine BLOCKED unchanged; artifact iter-0230/984-method-rereview-0230.md. Non-blocking findings f1-f8 (f1-f3 = #981 n1-n3; f4 method.json:816/:832/:863 "unknown" save versions vs headers :296-302/:376-382 and sources.json:1012-1032; f5 README.md:28 calls pending-preparer-freeze fields owner-pending; f6 preparation.json does not index verification/current-pins/input-pins; f7 stale integration-0112 status text method.json:3-4,:1039, README.md:50; f8 verifier does not machine-check header declarations). Policymaker #986 set the owner-acceptance priority in the skill.
- Iteration 0230 / #983: record 0229 closed, accepted, improved; no_progress 0. #980 ufg-0229 done (19 turns): verification.json 9fe138ff -> 0e7d91fa from an actual verifier run (rejected_count 69, exit 0, Python 3.14.4); preparation_check kept, labelled historical; merged ff8cb5c7. #981 ufg-review-0229 (21 turns) CLEAR at 2c96fb40; 186 pin entries, 0 mismatches; artifact iter-0229/981-ufg-review-0229.md. Non-blocking #981 findings: n1 verification.json:221-234 preparation_check no tree identity; n2 :203-212 isolated_repeat no hashes; n3 README.md:46 wording ignores the historical block.
- #938 report and artifact iter-0220/938-method-review-0220.md (25 rows; UNMET-FIXABLE R1b R4a R5a R6b R7b R13a R13b; BLOCKED native R1c R3b R7c, owner material R1d R3c R4b, owner decision R6c R11 R12).
- Tree after 0229: verify_method.py 33f0150b, method.json b5f99349, README.md fe0e9ca4, current-pins.json bcf9ccab, input-pins.json f7329bab, preparation.json c705729e, verification.json 0e7d91fa. Lineage file is benchmark/lineage.json (not under writing/); coverage is method.json:787 block.
- Owner notice #972 (0227 stall) open; nothing to do for it.

## State
- OPEN method corrections from #938: UF-0, UF-A..UF-F CLOSED (#942, #948, #954, #964 CLEAR). #954 f1 closed by #963 + #964.
  - #964 f1-f3 CLOSED (#967+#976, #977 CLEAR).
  - UF-G (R13b) CLOSED (#980, #981 CLEAR). Any later verifier change makes verification.json stale again: re-run UF-G refresh after each verifier revision. #981 n1-n3 carried low unless the re-review calls them blocking.
  - All #938 UF-0..UF-G corrections CLOSED. Whole-method re-review ordered 0230.
  - Every correction re-pins `benchmark/writing/current-pins.json`; chain tasks touching it (blocked_by), never parallel.
- Carried low: #954 f3, f5, f6, f7; #948 f2 (header_declaration control), f3, f4 (ledger outcome validation, per-dimension contradiction; quote protocol.md before adding a rule); #964 f4 and discovery (preparation.json registrations).
- OPEN owner acceptance of the writing method (#984 READY). 0231 correction done, review NOT-CLEAR on S1 only; 0232 chains S1 fix -> review -> acceptance section -> fact-check (see This iteration). Original path (skill, Policymaker #986): (1) 0231 owner-text correction + review; (2) if review CLEAR, one `benchmark` task edits ONLY `benchmark/protocol.md` (owner_paths -> merge-acceptance request): scope, pinned tree (file + sha256 from the CLEAR review), links to #938/#984/review, each BLOCKED row as a visible gap with its supplier, what acceptance does not mean; Verification recomputes listed hashes; plus independent fact-check review in the same graph. No method-acceptance `question` (#430, #618 declined). Not planned = record, do not resend unchanged. If 0231 review NOT-CLEAR: fix its named findings first.
- Still open after f-correction: f5 values (common_prompt_hash, allowed_inputs_hash, ordinary_editing_capabilities) are loop work needed before any paired run, not before acceptance; f6, f8, #981 n2 carried low.
- OPEN reading method: #990 NOT-READY (rows above). Deferred in 0232 because every fixable row touches files in live pin maps (preparation.json, preparation-status.json, challenges/*, coverage.md, run_record.py are in preparation.json and/or input-pins.json) or protocol.md (R2, owner-gated, must wait until the writing acceptance merge request is decided). Next after the acceptance request is open: one row per task, chained (blocked_by), starting with R20/R28 (stale text) and R7 (index protocol + XML keys in preparation.json); R17/R29 need reviews (R29 "cross-family": only Claude available, may be BLOCKED).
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
Linear chain, one graph (graph built by .session/build_graph.py; not committed):
- s1-fix-0232 (benchmark/default/high, 50 turns): re-pin input-pins.json preparation.json value, current-pins input-pins entry, verification.json only if stdout changes. Check: verifier + addendum --check exit 0, verification.json fresh, all three live maps match disk.
- s1-review-0232 (reviewer/opus/high, blocked_by fix): artifact s1-review-0232.md whose FIRST LINE is `VERDICT: CLEAR|NOT-CLEAR` plus full-hash table of 12 files.
- acceptance-0232 (benchmark/opus/high, 60 turns, blocked_by review, input = review artifact): gates on the verdict line (blocked if not CLEAR); appends `## Writing extension: owner acceptance` at END of protocol.md (scope writing only; `path` sha256 lines; links #938/#984/#989; 9 BLOCKED rows with suppliers; what acceptance does not mean); re-pins input-pins/current-pins/verification.json; copies protocol.md to artifact acceptance-protocol-0232.md. Merge opens an owner merge-acceptance request.
- acceptance-check-0232 (reviewer/opus/medium, blocked_by acceptance): fact-checks the staged copy; verdict ACCURATE/NOT-ACCURATE.
- No parallel task: every ready reading correction touches the same pin maps; 5h quota at 88%.
- Next shaper: if acceptance-0232 blocked -> fix the review's findings; if merge-acceptance request open -> start reading row corrections not touching protocol.md, record owner decision when it comes (completed = accepted text; not planned = record, do not resend unchanged). If acceptance-check NOT-ACCURATE, a corrected revision needs a new request.

## Tried, do not repeat
- #988 owner-text correction (f3/f4/f5/f7) reviewed by #989: all four CORRECTED; only S1 left. Reading row review #990 done; do not re-review reading without changed evidence.
- Verification commands in graph JSON: no backticks, `>`, `|`, `$` (bash in double quotes); use chr(96), `0<j`. Checked by .session/check_cmds.py in 0232.
- #964 f1-f3 correction (#967, #976) reviewed CLEAR by #977; do not re-review.
- 0227 shaper #971 crashed on provider unavailability (not a graph error); nothing to redo.
- #958 partial (45 turns), finished by #963 on task/958 in 17 turns; do not redo.
- UF-F (#957) and #954 f1 (#963) reviewed CLEAR by #964; do not re-review.
- UF-C/D/E fixes (#951-#953) and review (#954 CLEAR) done; do not re-review.
- UF-A/UF-B (#946, #947, #948 CLEAR); UF-0 (#941, #942 CLEAR) done.
- Whole-method review #938 done (NOT-READY); re-review #984 done (READY-FOR-OWNER-ACCEPTANCE); do not re-review the whole writing method without changed evidence.
- UF-G refresh (#980) reviewed CLEAR by #981; do not re-review.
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
