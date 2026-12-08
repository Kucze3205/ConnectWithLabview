# Execution working memory

## Considered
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
- OPEN owner acceptance of the writing method (#984 READY). Path (skill, Policymaker #986): (1) 0231 owner-text correction + review; (2) if review CLEAR, one `benchmark` task edits ONLY `benchmark/protocol.md` (owner_paths -> merge-acceptance request): scope, pinned tree (file + sha256 from the CLEAR review), links to #938/#984/review, each BLOCKED row as a visible gap with its supplier, what acceptance does not mean; Verification recomputes listed hashes; plus independent fact-check review in the same graph. No method-acceptance `question` (#430, #618 declined). Not planned = record, do not resend unchanged. If 0231 review NOT-CLEAR: fix its named findings first.
- Still open after f-correction: f5 values (common_prompt_hash, allowed_inputs_hash, ordinary_editing_capabilities) are loop work needed before any paired run, not before acceptance; f6, f8, #981 n2 carried low.
- OPEN reading method (protocol.md:3 "Unpinned, unreviewed design for issue #141"): row review ordered 0231 (reading-method-review-0231). Next: one-finding corrections from its UNMET-FIXABLE rows; note protocol.md is owner-gated and must not change while the writing acceptance request is open (chain them).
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
- owner-text-0231 (benchmark/default/high, 60 turns): fix #984 f3, f4, f5 wording, f7 in method.json + README.md; rebuild addendum only if --check fails; re-pin preparation.json + current-pins.json; refresh verification.json from an actual verifier run. No edit of verify_method.py, build_addendum.py, protocol.md.
- owner-text-review-0231 (reviewer/opus/high, blocked_by the fix): changed-scope review, pins commit + hashes; artifact owner-text-review-0231.md.
- Both checked by one command: verifier + build_addendum --check exit 0, verification.json stdout/checker hashes fresh, every current-pins and preparation.json hash matches disk, no __pycache__.
- reading-method-review-0231 (reviewer/opus/high, parallel, no writes): #938-style row table of reading vs evaluation.md; artifact reading-method-review-0231.md; check: protocol.md 1aeb8322 and evaluation.md d9eb079a unchanged.
- Expected gain: a CLEAR pinned tree for the protocol.md acceptance change next iteration; a reading row table for reading corrections.
- If owner-text-0231 partial: finish on task/N with few turns; do not redo the edits.

## Tried, do not repeat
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
