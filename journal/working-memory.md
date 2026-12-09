# Execution working memory

## Considered
- Iteration 0235 / #1012: record 0234 closed, accepted, improved; 5h quota 66% at end. #1008 R28 status fix done (merged 4b8a398f): challenges.py:107 new status; fixtures 3c574bb4/bbd96fcc; results/challenges.json d2030390; preparation.json 5a3dd487 (reading entries only), input-pins 4db71106, current-pins 3695d4ba, verification.json 53808f54. #1009 review NOT-CLEAR (artifact iter-0234/1009-r28-residual-review-0234.md): status fixed, but assessment_basis challenges.py:150 "provisional XML declarations, conditional on their independent confirmation" (icon-tests x29, specialty x4, results x35) and :358 README template "independently check all provisional XML expectations"; minor :338/README:8 "pending independent confirmation", key names per library. #1010 spec review CLEAR (artifact iter-0234/1010-spec-review-0234.md), spec sha 75db1b16 confirmed, T1 hash 8d984c2e confirmed; non-blocking N1 (protocol.md:145 preparation.json accepted pin 02c4740e != disk: allowed reading-entry drift, collect for later acceptance change), N2-N8 (Type="Project", error status/exit code, T5 Str hash, tests for encoding+dry-run, -I invocation, text_correctness/root_version_declaration, non-WP1 labelling), N9 wording. #1008 discovery: challenges.py is stale vs fixtures; never full-regenerate.
- Iteration 0234 / #1007: record 0233 closed, accepted, improved; 5h quota 43% at end. #1001 R20 done (merged 2484842f): coverage.py:255 + coverage.md:3 cite review #288; preparation.json 02c4740e->2b6ce41e (reading entries only). #1002 R28 done (merged 4cc2e9dd): challenges/README.md:8, challenges.py:338, score.py:612, results/challenges.json /method; preparation.json -> d722f4ca, input-pins 6f5704f3, current-pins 628e8d4d, verification.json 3a954caa. #1003 review NOT-CLEAR at 5e9f5f53 (artifact iter-0233/1003-reading-fix-review-0233.md): R20 CORRECTED; R28 NOT-CORRECTED: challenges.py:107 status "independent review pending" still in results/challenges.json (10), library-icon-tests.json (19), library-specialty.json (3). Writing accepted files other than preparation.json match #998 hashes. Discoveries: challenges.py --check fails pre-existing (21 extra files; full regen reverts README:28); protocol.md:145 still pins preparation.json 02c4740e (expected). #1004 spec done (merged ea8399a7): docs/research/0233-writing-product-spec.md sha256 75db1b16; CLI `python3 -m lvagent`, stdlib, src/lvagent/; first slice set-property-text on .lvproj Int properties (WP1-project-build-text); in-place byte splice; T1-T9 tests; expected output sha256 8d984c2e...0e42. src/, tests/, docs/product/ absent.
- Iteration 0233 / #1000: record 0232 closed, accepted, improved. #994 S1 fix done (merged 7b987bb1): input-pins ff1c0548, current-pins d1710c04, verification.json 4c6f436f. #995 review CLEAR at ae878f6e (artifact iter-0232/995-s1-review-0232.md). #996 appended `## Writing extension: owner acceptance` to protocol.md (dce1d058, 41019 B; moved protocol.md from frozen to current in current-pins 34c71c3b; input-pins 1b8b50c4; verification.json 93ec59da). #997 fact-check ACCURATE (one non-blocking: "#618" for R3c not in #984 body). **Owner approved merge-acceptance #998 (completed): writing method ACCEPTED.** #996 discovery: frozen checkers check_real_project_0107.py:28, check_c1_f1_0129.py:39 hard-code old protocol.md hash (expected drift, policy #932).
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
- CLOSED owner acceptance of the writing method: #998 completed 2026-12-09. Accepted text = protocol.md final section (scope writing only; pinned tree method.json 47f1c183, README bc66c763, addendum d0782486, build_addendum bcd82f53, controls f477bcd1, verify_method 33f0150b, preparation.json 02c4740e, sources e3c53d98, lineage 52f3d2ea). benchmark_ready false; no thresholds; no fallback. Any later edit of these nine files makes the accepted pins stale: avoid; if unavoidable, a new merge-acceptance is needed.
- OPEN writing product: spec 75db1b16 reviewed CLEAR (#1010). Slice 1 (WP1 set-property-text, src/lvagent/) ordered 0235 with review. N1 (preparation.json accepted pin drift, reading entries) and N9 carried for the later protocol.md acceptance change. Binary-VI edits stay out (docs/research/poc/edit-readiness.md).
- Still open before any paired run: f5 values (common_prompt_hash, allowed_inputs_hash, ordinary_editing_capabilities, `pending-preparer-freeze` in baseline-addendum.json, a pinned file -> new acceptance needed); f6, f8, #981 n2 carried low.
- OPEN reading method: #990 NOT-READY. R20 MET (#1003). R28: status fixed (#1008); residual 2 (assessment_basis :150, :358) ordered 0235 + review. Remaining: R7 (index protocol + XML keys 0191/0203/0204 + check_xml_keys.py in preparation.json; NOTE preparation.json is in the accepted writing pin set -> editing it stales the acceptance pins; decide whether to index elsewhere or accept a new merge-acceptance), R2 (protocol.md:3/43/75/90/128 stale; owner-gated merge), R17 (lineage detection review), R26 (real run-record design), R29 (scorer cross-family review; only Claude -> may be BLOCKED). One row per task, chained (all touch pin maps).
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
Graph built by .session/build_graph.py (not committed). Two tracks, disjoint files (src/ tests/ docs/product/ vs benchmark/).
- wp1-impl-0235 (implementation/opus/high, 100): first product slice per spec 75db1b16 + #998; handle #1010 N2-N8 in code, list them in docs/product/cli.md `## Deviations from spec`. Verification `python3 -I -B -m unittest discover -s tests -v`.
- wp1-impl-review-0235 (reviewer/opus/high, 60, blocked_by impl): computes T1 hash itself first; artifact wp1-impl-review-0235.md FIRST LINE VERDICT.
- r28-residual2-0235 (benchmark/default/high, 60): challenges.py:150/:358/:338 + library fixtures assessment_basis (targeted edits, no regeneration) + score.py results + re-pin. Check: live pins + phrase absent in 2 fixtures + :358 phrase absent.
- r28-review2-0235 (reviewer/opus/medium, 40, blocked_by r28): greps the meaning (provisional/conditional/pending/until review); artifact r28-residual2-review-0235.md.
- Next shaper: impl CLEAR -> next accepted family named by the spec (spec says widening beyond WP1 needs a benchmark task first: order that benchmark task, not code); NOT-CLEAR -> narrow implementation correction + review. R28 CLEAR -> R20+R28 MET; next reading row R17 or R7. R28 NOT-CLEAR again -> consider closing R28 with remaining hits listed rather than a third round.

## Tried, do not repeat
- Spec review #1010 CLEAR; do not re-review spec 75db1b16. R28 status-string fix #1008 + review #1009 done; residual checks must grep the meaning, not one literal (#1009).
- R20 fixed (#1001) and reviewed CORRECTED (#1003); do not redo. Writing spec #1004 done; do not rewrite before its review.
- Writing method acceptance chain 0231-0232 done (#988/#989/#994/#995/#996/#997; owner #998 completed). Do not re-review or re-request writing acceptance without a change to the pinned tree.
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
