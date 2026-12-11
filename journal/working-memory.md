# Execution working memory

## Considered
- Iteration 0263 / #1170: record 0262 closed, accepted, improved; 5h quota 71% (reset 05:50Z), 7d 14% at end. #1167 slice 6 spec done (Sonnet, 109 turns, 7.8M cache_read, merged 9835ee4d): docs/research/0262-reading-slice6-spec.md sha256 57b8c89a…fd59 (322 lines); `read-rsrc-compare LEFT RIGHT --expect-left-sha256 --expect-right-sha256`, result in `rsrc.compare` (17 fields), rows keyed (type,id,occurrence); 788/788 quantities vs 8 pair JSONs; bound = `rsrc-block-overlap` refusal + block count up front + linear scan + page-only strings, 0/451 refused; C2 387.7 s merged vs 0.06 ms; tests C1-C16, V15-V17b; impl items :221-224. #1168 (opus, 55 turns) VERDICT CLEAR (artifacts iter-0262/1168-*): f1 low V17 1724 blocks/366,802 B not 1751; f2 low TMPDIR in-process checks nothing (tempfile caches; subprocess rsrc_support.py:256 or reset tempdir); f3 low V16 1 MiB < 5 s does not separate old (5.16 s) from new; f4 low V17b tracemalloc vs RSS unmeasured; f5 low :184 wording (whole-file hash); f6-f10 info (f7 C9 d values, f9 path on every refusal rsrcread.py:219).
- Iteration 0262 / #1166: record 0261 closed, accepted, improved; 5h quota 27%, 7d 11% at end. #1162 slice 5 impl done (Sonnet, 51 turns, 4.09M cache_read, merged 64ec85e3): rsrcread.py 7954e9bd, family/xmlread/cli, 4 rsrc test files, cli.md; 311 tests, 0 skip env / 38 whole-test skips no-env. #1163 (opus, 43 turns) VERDICT CLEAR at a61ee343 (artifacts iter-0261/1163-*): f1 low block limit after hashing rsrcread.py:79-92 (10,000 entries 24.1 s); f2 low V9 envelope missing on V4-V6/V6b (test_read_rsrc_cases.py:198-210,360-383) and V14 usage fields (test_read_rsrc_cli.py:259-276); f3 low V11 TMPDIR/input-hash only on owner fixtures (rsrc_support.py:268-279, test_read_rsrc_cli.py:152-158); f4 info RSRC_LIMITS xmlread.py:37-42 (no action). Discovery C2: 1 MiB, 64 entries sharing one LIbd payload -> 251 s. Policymaker #1165: choose slice 6; slice 6 spec carries `## Slice 5 corrections`.
- Iteration 0261 / #1161 (resumed after 5h quota pause, reset 00:50Z): record 0260 closed, accepted, improved; 5h quota 96% at end, 7d 8%. #1157 spec correction done (Sonnet, 80 turns, merged 6516ae17): spec sha256 bce6e9a4…79f3 (352 lines), `## Corrections 0260` :337; V14 usage row :144, V8 symlinks :137, V7 +2 mutations (20 total), V3 26 LIbd offsets + STRG hash, V10/V10b split, V6b find_paths cross-check. #1158 (opus) VERDICT CLEAR (artifacts iter-0260/1158-*, all recomputed): #1154 f1-f7 + median CORRECTED; info 1 :258 "18 refusal controls" now 20; info 2 V11 :141 "V1-V10"; info 3 :234 pylavi rejects data_size%4 (AssertionError). Info points not carried (spec :93 forbids impl editing docs/research). Policymaker #1160: slice 5 impl + review.
- Iteration 0260 / #1156: record 0259 closed, accepted, improved; 5h quota 75% (reset 00:50Z), 7d 7% at end. #1153 slice 5 spec done (Sonnet, 90 turns, merged 265d69e5): docs/research/0259-reading-slice5-spec.md sha256 dd308920…356d (327 lines); `read-rsrc-inventory FILE --expect-sha256 HEX [--offset] [--limit]`, 17th field `rsrc`, 8 new refusals (exit 2), V1-V13; prototype = pylavi on 451/451 files, 16,739 blocks, 2,146 LVSR/vers declarations; LVSR != vers 4 in 151/451 (all 8 owner VIs: vers 26118001 vs LVSR 26008000); strings = labelled byte scan (pascal-scan/u32-text), 36 in Actor Core.vi; member mode out. #1154 (opus) VERDICT NOT-CLEAR (artifacts iter-0259/1154-cold-numbers.txt, -recheck.txt, -refusal-controls.txt, -review-evidence.md; all numbers recomputed): f1 MED usage refusal row (:108) untested; f2 low V8 symlink, V7 data_size%4 / names_off>meta_size; f3 low V3 LIbd offsets + STRG hash missing (:200-201); f4 low V12 omits --locator (cli.py:321); f5 low V10 mixes [fix]/[env]; f6 low :71 pylavi validate.py:302-314 find_paths decodes PTH (cross-check); f7 info .mnu vs family.py:12, data_types.py 826 lines, 4 of 12 zips hold the 208 members; median size 11,845 vs 11,849.
- Iteration 0259 / #1152: record 0258 closed, accepted, improved; 5h quota 34%, 7d 3% at end. #1150 direction study done (Sonnet, 46 turns, merged e3d083d6): docs/research/0258-reading-direction.md sha256 4c2a9ee7…449f (63 lines). Probe: inspect_vi parses 415 actor-framework + 27 pylavi RSRC files, 0 failures; LVSR 20/21/24 (AF), 21/23/26 (pylavi); 412/415 have clear-text linker names; no repo decoder of linker records (0002-coverage.md:104,121). Ranking: 1 binary RSRC inventory reader (~4 sessions, pylavi as independent check), 2 XML reference inventory + path lookup (~3, mostly repeats --under), 3 navigation refinement (~2, no task needs it). Discovery: Actor Core.vi LVSR 20008000 vs vers 20018007.
- Iteration 0258 / #1149: record 0257 closed, accepted, improved; 5h quota 17%, 7d 2% at end. #1145 slice 4 impl done (Sonnet, 65 turns, merged 911e2cf7): `--under` on read-xml-outline / read-xml-member-outline, find_element xmlread.py:120-136, parse_prefix xmloutline.py:33-67, reason under-not-found; 266 tests, 0 skip env / 32 whole-test skips no-env. #1146 (opus) CLEAR, 29/29 probes; all #1142 F1/F2/F4 and #1137 F1/F4/F5 CORRECTED; f1 low U13 no-native-claim missing on 3 [env] results (tests/test_read_outline_under_cases.py:204,227,251); f2-f4 info. Policymaker #1148: one direction study before slice 5. docs/**/__pycache__ already absent (cleanup done).
- Iteration 0257 / #1144: record 0256 closed, accepted, improved; 5h quota 75% at end (reset 22:50Z), 7d 67%. #1141 slice 4 spec done (Sonnet, 43 turns, merged 519518ad): docs/research/0256-reading-slice4-spec.md sha256 649b9e7a…b52c (238 lines); A 666 prefixes / 6243/6243 subset equality, resolve round trip 6243/6243; boundary 95/8/447, class-actor Item[1] 14 vs 281; tests U1-U16; new reason under-not-found (exit 2); decision 8 folds #1137 f4; U14/U15 = #1137 f1/f5. #1142 (opus) VERDICT CLEAR (artifacts iter-0256/1142-review-evidence.md, -recheck-measurements.txt, -cold-numbers.txt; every number recomputed): f1 MED STEP accepts 'Item[1]\n' and non-ASCII digits -> fullmatch + 2 U8 rows; f2 low cli.md:287 "No subtree filter or search exists." must change; f3 info "largest" ties by (entries, bytes); f4 info U9 omits .txt + missing path O11 fixtures; f5 info U10 wording, U3 synthetic counts unpinned. All folded into impl, no spec correction.
- preparation-status.json (8f64e982) is generated by lineage.py (needs LABVIEW_ENVIRONMENT) and pinned in input-pins.json:43. lineage.py 1db0eb94, lineage.json 52f3d2ea (owner-accepted), lineage.md f3fc0534.
- preparation-status.json `limitations`: score.py authored/reviewed by codex gpt-6.1-sol (#232/#241/#247, same family) -> a Claude review IS cross-family for R29. Lineage inventory "prepared, unreviewed" (R17).
- Older considered entries (0229-0256): see git history of this file.

## State
- OPEN method corrections from #938: UF-0, UF-A..UF-F CLOSED (#942, #948, #954, #964 CLEAR). #954 f1 closed by #963 + #964.
  - #964 f1-f3 CLOSED (#967+#976, #977 CLEAR).
  - UF-G (R13b) CLOSED (#980, #981 CLEAR). Any later verifier change makes verification.json stale again: re-run UF-G refresh after each verifier revision. #981 n1-n3 carried low unless the re-review calls them blocking.
  - All #938 UF-0..UF-G corrections CLOSED. Whole-method re-review ordered 0230.
  - Every correction re-pins `benchmark/writing/current-pins.json`; chain tasks touching it (blocked_by), never parallel.
- Carried low: #954 f3, f5, f6, f7; #948 f2 (header_declaration control), f3, f4 (ledger outcome validation, per-dimension contradiction; quote protocol.md before adding a rule); #964 f4 and discovery (preparation.json registrations).
- CLOSED owner acceptance of the writing method: #998 completed 2026-12-09. Accepted text = protocol.md final section (scope writing only; pinned tree method.json 47f1c183, README bc66c763, addendum d0782486, build_addendum bcd82f53, controls f477bcd1, verify_method 33f0150b, preparation.json 02c4740e, sources e3c53d98, lineage 52f3d2ea). benchmark_ready false; no thresholds; no fallback. Any later edit of these nine files makes the accepted pins stale: avoid; if unavoidable, a new merge-acceptance is needed.
- OPEN writing product: spec 75db1b16 reviewed CLEAR (#1010). Slice 1 merged (#1013), CLEAR (#1014). F1-F3 CLEAR (#1025); F4/F5 and #1025 N1 carried low. WP2 draft (#1033) + key (#1038) unpinned; key AGREE (#1039); corrected #1043, CLEAR #1044 (N1-N3 low, F3 four claims unchecked). WP2 is ready: bundle WP2 (method.json entry) into the protocol.md acceptance change; product widening to .lvlib Str waits for that acceptance. Widening beyond WP1 needs a new accepted benchmark task first (method.json:830-838) -> a protocol.md acceptance change; do not write code for other families before. N1 (preparation.json accepted pin drift, reading entries) and N9 carried for the later protocol.md acceptance change. Binary-VI edits stay out (docs/research/poc/edit-readiness.md).
- Still open before any paired run: f5 values (common_prompt_hash, allowed_inputs_hash, ordinary_editing_capabilities, `pending-preparer-freeze` in baseline-addendum.json, a pinned file -> new acceptance needed); f6, f8, #981 n2 carried low.
- CLOSED product reader slice 1 (#1103 + #1104 CLEAR) and writing slice 2 (#1105 + #1106 CLEAR), 0249. Findings fix #1109 merged; docs fix #1116 + #1117 CLEAR (0251): chain closed. #1117 M1 folded into reader slice 2 impl; I1/I2 info not carried. #1104 S3 LEFT (Info) and N3 (line length) not carried.
- CLOSED reader slice 2 (archive members): impl #1123 + review #1124 CLEAR (0252). #1124 F1 carried into slice 3 impl.
- CLOSED reader slice 3 (locator discovery, `read-xml-outline`): spec 7cec3e6d (#1127, #1128 CLEAR), impl #1131 + finisher #1136 (merged 8a5f4c49), review #1137 CLEAR (0255). Carried: #1137 f1 (test-only) and f5 (cli.md:287) -> slice 4 impl acceptance; f4 -> slice 4 spec decides.
- CLOSED reader slice 4 (`--under`): spec 649b9e7a (#1141, #1142 CLEAR), impl #1145 merged 911e2cf7, review #1146 CLEAR (0257). Carried: #1146 f1 (test-only, fold into next impl only if it changes tests/test_read_outline_under_cases.py).
- CLOSED direction of slice 5 (Policymaker #1148): study #1150 (0258) ranked the binary RSRC inventory reader first (0258-reading-direction.md:52,58).
- CLOSED reader slice 5 (`read-rsrc-inventory`): spec bce6e9a4 (#1153, #1157, #1158 CLEAR), impl #1162 merged 64ec85e3, review #1163 CLEAR (0261). #1163 f1-f3 + scan bound -> slice 6 spec `## Slice 5 corrections`, fixed by the slice 6 impl.
- OPEN reader slice 6 = resource-level compare of two VIs (`read-rsrc-compare`): serves goal task "meaning of a diagram difference" (goal.md:27). Spec 57b8c89a (#1167, #1168 CLEAR, 0262). Impl + opus review ordered 0263 (#1168 f1-f4 folded as impl acceptance items). Next: CLEAR -> close slice 6, choose slice 7; NOT-CLEAR -> correction of named findings + changed-scope review; partial -> finish on task/N. Remaining candidates: zip/LLB member mode (slice 5 spec :89, version coverage below 20.0; allowed once the 0262 bound is merged), XML reference inventory (study :54, small gain).
- Later reading candidates after slice 4 (from 0253 ## Gaps, 0256 ## Gaps): structure listing `--depth` (choosing a prefix still needs a first full page, #1141), locator-length/file-size bound (P5 25015-char locator), unaddressable-name listing, tag filter (0256 decision 7: cuts little); binary RSRC structure reading only with measurable claims (needs evidence first); reader-model locator-selection probe blocked (no adapter, R26 G1-G3).
- Writing widening beyond WP1/WP2 needs a new accepted benchmark task (method.json matrix) -> protocol.md acceptance change; not ready.
- ACCEPTED reading method design (#1086, 2026-12-10); reader implementation needs a reviewed spec (0247). Carried for the next protocol.md acceptance change: #1085 f1-f4, #1050 F2, spec N9, lineage f1, wp2-entry :91,112 `-t .`. History: #990 NOT-READY. R20 CORRECTED (#1003), R28 CORRECTED (#1016), R7 CORRECTED (#1022). R29 BLOCKED-recorded (#1030, #1031 CLEAR). R17 RECORDED (#1036, #1037 CLEAR): F1 (lineage.json refresh) owner-gated -> bundle into the protocol.md acceptance change; F3-F8 + #1037 I3/L4 carried low. R26: offline validator DONE (#1049 real_record.py 6fa96c10, #1050 CLEAR); real_record.py registration + #1050 F2/N2 go into the bundle. Acceptance of real records stays BLOCKED G1-G3. R2 (protocol.md:3/43/75/90/128 stale) goes into the reading acceptance section with N1/N9. Reading section draft docs/research/0241-reading-acceptance-draft.md (#1056): #1057 F1-F5 CORRECTED by #1063/#1064; F6/N1/N2 CLOSED by #1069 (no separate review: apply task's fact-check review covers it). Reading draft READY for the bundle. WP2 exact entry + Apply list (#1060), dry run APPLIES (#1061/#1073); #1068 F1-F8 closed by #1072-#1074 CLEAR -> bundle apply 0245. #1050 F2 (audit validator param) and spec N9 carried as gaps (N9: spec sha 75db1b16 is cited by implementation; editing it needs a new spec pin). Chain pin-map tasks, never parallel.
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

0263: two tasks (graph by .session/scratch/mkgraph.py, not committed), the slice chain rule.
- impl-reader-slice6 (implementation/default/high, 150 turns, exports reports 1167, 1168): rsrccompare.py + cli.py + rsrcread.py corrections (items 1-4, spec :221-224) + 3 new test files + named slice 5 test additions + cli.md; tests C1-C16, V15-V17b; #1168 f1-f4 as acceptance items (V17 1724 blocks, effective TMPDIR check, V16 >=4 MiB < 5 s, V17b measured tracemalloc threshold); info 7/9 too. Verification: spec pin + full suite.
- review-reader-slice6 (reviewer/opus/high, 100 turns, blocked_by impl, exports 1168): pins, C1-C16/V15-V17b vs code, f1-f4 CORRECTED?, >=4 probes, both env runs, VERDICT line.
- Expected gain: first product support of the diagram-difference task (which resources/bytes differ) and the slice 5 cost bound merged (C8 refusal < 5 s). Next shaper reads impl test counts + VERDICT. Cost ~4-6M impl + ~3M review.
- #1146 f1 not folded (impl does not change tests/test_read_outline_under_cases.py).
- 0262 (done): spec #1167 + review #1168 CLEAR. 0261: impl #1162 + review #1163 CLEAR.

## Tried, do not repeat
- Slice 6 spec #1167 + review #1168 CLEAR (0262; cold step, 989/989 pair checks, 451-file bound, C2 288 s merged): do not re-measure or re-review spec 57b8c89a; f1-f4 are impl test items, f5-f10 wording/info.
- Slice 5 impl #1162 + review #1163 CLEAR (0261, 8 probes, 442-file envelope check, cost probes): do not re-implement or re-review slice 5; only f1-f3 + the scan bound remain (in the slice 6 chain).
- Slice 6 direction chosen by the shaper in 0262 from study 0258 + journal candidates: do not order another direction study.
- Slice 5 spec correction #1157 + changed-scope review #1158 CLEAR (0260, every number recomputed): do not re-review or re-correct spec bce6e9a4; Info 1-3 are not findings to act on.
- Slice 5 spec #1153 + review #1154 (0259, every number recomputed, 451/451 pylavi agreement): do not re-measure or re-review the unchanged spec; only f1-f7 changed scope.
- Direction study #1150 (0258): do not re-study the slice 5 direction or re-probe the 442-file RSRC parse; navigation refinement ranked last.
- Slice 4 impl #1145 + review #1146 CLEAR (0257): do not re-implement or re-review `--under`; only #1146 f1 (test-only) remains.
- Slice 4 spec #1141 + review #1142 CLEAR (0256, every number recomputed): do not re-measure or re-review spec 649b9e7a; #1142 f1-f5 are impl items, not a spec correction.
- Slice 3 impl #1131/#1136 + review #1137 CLEAR (0255): do not re-implement or re-review slice 3; only #1137 f1/f5 remain, folded into slice 4 impl.
- #1131 slice 3 impl wrote code+tests+cli.md (e3800f75) before the 5h rate limit: do not re-implement; finish on task/1131. A partial report's "left" list can understate the commit: check `git diff --stat main...<commit>`.
- Slice 3 spec #1127 + review #1128 CLEAR (0253, all numbers recomputed): do not re-measure or re-review spec 7cec3e6d; M1/L1-L3 are impl wording, not a spec correction.
- Reader slice 2 impl #1123 + review #1124 CLEAR (0252): do not re-implement or re-review; only #1124 F1 (test-only) remains, folded into slice 3 impl.
- #1116 docs fix + #1117 CLEAR, #1118 spec correction + #1119 CLEAR (0251): do not re-review cli.md S2/N1/N2 or spec 1ce21a94.
- #1109 fix (merged 91511767) + #1110 review: code findings CORRECTED; do not re-fix code or re-review the slices; only cli.md S2/N1/N2 remain (0251). #1112 confirmed all slice 2 spec numbers: do not re-measure them.
- Reader slice 1 (#1103/#1104 CLEAR) and writing slice 2 (#1105/#1106 CLEAR), 0249: do not re-implement or re-review the slices; only the findings fix of 0250 changes them.
- #1098 writing spec correction + #1099 CLEAR (0248): do not re-review spec fca763ac; N1/N2/N4 belong to the implementation.
- #1089/#1091 specs + #1090/#1092 reviews done (0247): do not re-review reader spec 19dc367c; writing spec only changed scope after correction.
- #1084 finished and #1086 accepted the bundle (merged 815add88); #1085 fact-checked it post-merge. Do not re-apply, re-finish or re-review the bundle; only the carried minor findings remain.
- #1079 bundle apply done in substance (all checks pass, artifacts bundle-0245.zip/manifest); #1078 prep merged. Do not re-apply WP2, the reading section or the lineage refresh; only finish on task/1079.
- #1072 fix + #1073 dry run + #1074 re-review CLEAR: WP2 Apply list is final (use `-s tests` without `-t .`); do not re-review or re-dry-run WP2.
- #1068 finished the WP2 review (cold step + dry-run reproduction done): do not re-review unchanged parts; only F1-F8 changed scope. #1069 closed reading F6/N1/N2: do not re-correct.
- #1060 WP2 entry + #1061 dry run (APPLIES) done: do not re-author or re-dry-run. #1062 review crashed at 50-turn cap; own-edit list saved: do not redo the cold step. #1064 reviewed #1063's corrections (F1-F5 CORRECTED): do not re-review them.
- #1054 authoring + dry run in one 60-turn session crashed at the cap with nothing saved: split authoring/dry-run, write files early. #1057 reviewed the 0241 reading draft (table/claims sound): do not re-review unchanged sections.
- R26 offline validator #1049 + review #1050 CLEAR; bundle plan #1051. Do not re-review real_record.py or re-inventory the bundle without a change.
- WP2 fix #1043 + review #1044 CLEAR; R26 design review #1045 CLEAR. Do not re-review WP2 or the R26 design without a change.
- R17 record #1036 + review #1037 CLEAR; WP2 key #1038 + check #1039 (AGREE); R26 design #1040. Do not re-derive the WP2 key or re-review R17/lineage without a change.
- R29 record #1030 + review #1031 CLEAR; R17 review #1032 REVISE; WP2 draft #1033. Do not re-review lineage without the 0238 change; do not redraft WP2.
- R7 index #1021 + review #1022 CLEAR; R29 scorer review #1023 done (ACCEPT); slice-1 F1-F3 #1024 + #1025 CLEAR; pycache #1026 done. Do not redo; no more Claude reviews of score.py for R29.
- Slice 1 impl #1013 + review #1014 CLEAR; R28 residual #1015 + review #1016 CLEAR: do not re-review. #1014 F4/F5 carried low.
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
