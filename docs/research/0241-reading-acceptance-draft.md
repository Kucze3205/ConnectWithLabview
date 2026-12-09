# Reading acceptance text for `benchmark/protocol.md` (0241)

Draft only. `benchmark/protocol.md`, the nine accepted files and every pin map are unchanged by this task. No LabVIEW was run and no LabVIEW behaviour is claimed. A later single owner-gated task applies this text together with the bundle notes (plan `docs/research/0240-acceptance-bundle-plan.md` ## Order). Inputs: the #990 row review (`reading-method-review-0231.md`, measured at `cad3068d`), the #1050 review of R26 (`r26-impl-review-0240.md`), plan 0240. Current lines were read from `benchmark/protocol.md` (sha256 `dce1d058…`) in this session. Every replacement keeps the line count, so the writing section stays at lines 132-158.

Line numbers: the task text cites the writing section as `protocol.md:136-160`. In the current file it is `## Writing extension: owner acceptance` at lines 132-158 (heading 132, scope 136, pinned list 138-147, hash note 149, gaps 153-156, non-meaning 158). All numbers below are from the current file.


## Replacements

Five single-line replacements. Dropped as done, so not carried as "to fix": R7 (#1021/#1022), R17 (#1036/#1037), R20 (#1001/#1003), R28 (#1015/#1016). The R26 offline validator (#1049/#1050) is named in line 90 as existing, with acceptance of real records still BLOCKED. BLOCKED items (R10, R12, R15, R18, R21, R24, R25, R29, R30) stay in the lines. #990 R2 also named lines 82, 87, 115 and 124; plan 0240 found they are legitimate design text and I left them alone (not re-judged here).


### `benchmark/protocol.md:3`

Current (exact):

```text
Unpinned, unreviewed design for issue #141; no tasks, keys, split, runs or challenge results are established by this document. No benchmark readiness or product quality is claimed.
```

New (exact):

```text
Reading-method design for issue #141, reviewed row by row in #990 (verdict NOT-READY: 7 UNMET-FIXABLE and 9 BLOCKED of 32 rows; current row status in the section `## Reading method: owner acceptance`). The writing extension has its own section, `## Writing extension: owner acceptance`. No tasks, keys, split, runs or challenge results are established by this document. No benchmark readiness or product quality is claimed.
```

### `benchmark/protocol.md:43`

Current (exact):

```text
Deliverable: reviewed development case specifications and a restricted case-schema equivalent, with provenance and coverage mapping. Missing now: native semantic observations, independently checked answers and dedicated cases for uncovered families/versions.
```

New (exact):

```text
Deliverable: reviewed development case specifications and a restricted case-schema equivalent, with provenance and coverage mapping. Missing now: native semantic observations, independently checked native answers and dedicated cases for uncovered families/versions (R10, R12, R15, R21: native capability #169). Change-case specifications exist (`benchmark/change-cases/README.md`). Public XML keys are checked for XML text only (R14).
```

### `benchmark/protocol.md:75`

Current (exact):

```text
Deliverable: restricted lineage/allocation manifest and executed access-boundary evidence, with a redacted public summary. Missing now: a concrete restricted store/runner, custodian, private/new cases, variant analysis and tested isolation. Public sources can support development specifications and duplicate-method preparation now, not withheld evaluation.
```

New (exact):

```text
Deliverable: restricted lineage/allocation manifest and executed access-boundary evidence, with a redacted public summary. Missing now: a concrete restricted store/runner, custodian, private/new cases (R18; the store readiness record is accepted with synthetic sentinels only, #431), a second independent lineage (R24), adjudicated variant analysis (the lineage method review #1032 returned REVISE and its finding 1 is open, owner-gated; R17 is recorded by #1036/#1037) and tested isolation. Public sources can support development specifications and duplicate-method preparation now, not withheld evaluation.
```

### `benchmark/protocol.md:90`

Current (exact):

```text
Deliverable: frozen run manifest, reproducible paired runner/scoring procedure, substantive run evidence and separate uncertainty/cost/time reports. Missing now: accepted cases/keys/split, tested isolation, concrete model/provider quota, repetition/precision plan and an independently reviewed executable scorer. No matched runs have been executed by this draft.
```

New (exact):

```text
Deliverable: frozen run manifest, reproducible paired runner/scoring procedure, substantive run evidence and separate uncertainty/cost/time reports. Missing now: accepted cases/keys/split, tested isolation, concrete model/provider quota (R25), repetition pilots (the repetition/precision plan is designed, not piloted), real-run evidence (the offline validator `benchmark/scripts/real_record.py` exists, #1049/#1050; acceptance of real records is BLOCKED on G1-G3, R26) and an independently reviewed executable scorer (R29, BLOCKED on a non-Claude review, #1030/#1031). No matched runs have been executed by this draft.
```

### `benchmark/protocol.md:128`

Current (exact):

```text
Next Policymaker: order an independent review of this unpinned design, then turn each needed row into a concrete capability proposal with actual resources, materials, providers, least access, publication/deletion terms, revocation and readiness evidence. Optional access requests do not block independent public preparation. Approval alone provisions nothing: wait for manual provisioning and proposal-specific capability-ready confirmation before dependent work.
```

New (exact):

```text
Next Policymaker: the row review is recorded (#990, NOT-READY) and R2, R7, R17, R20 and R28 are corrected or recorded; order a cross-family re-review of the edited reading bytes, then turn each BLOCKED row into a concrete capability proposal with actual resources, materials, providers, least access, publication/deletion terms, revocation and readiness evidence. Optional access requests do not block independent public preparation. Approval alone provisions nothing: wait for manual provisioning and proposal-specific capability-ready confirmation before dependent work.
```

Evidence per line: :3 #990 R2 ("still says Unpinned, unreviewed"). :43 #990 R2 and rows R10, R12, R14, R15, R21. :75 #990 R17, R18, R24 with #1032, #1036, #1037; `lineage.md:15` still says one development lineage id (read today). :90 #990 R25, R26, R29 with #1049/#1050 and #1030/#1031. :128 #990 "Suggested order" step 4. The sentence "Public XML keys are checked for XML text only (R14)" rests on #990 R14 and `benchmark/preparation-status.json` `/independent_review` (re-read today). The wording of all five new lines is mine; #990 gave only a direction.

## Reading acceptance section

Proposed text, appended after line 158 as a new final section, in the form of the writing section: scope, pinned tree, evidence, open gaps, what acceptance does not mean. `<HASH>` is filled at apply time (sha256 of each file's bytes after the content edits in `## Bundle notes`).

````markdown
## Reading method: owner acceptance

The merge of this section opens a merge-acceptance request. The owner's decision on that request is the acceptance or refusal of the reading method design described in the sections above, at the level stated here.

Scope: the reading method (tasks, oracle, split, baseline, challenges, resources) as a design, and the public development evidence indexed in `benchmark/preparation.json`. The writing extension is covered by its own section above. #990 returned NOT-READY (7 UNMET-FIXABLE and 9 BLOCKED rows of 32); the rows corrected or recorded since are listed under Evidence.

Pinned tree (a placeholder list: every file is hashed at apply time, after all content edits; no hash below is known now):
- `benchmark/protocol.md`: its own hash cannot appear inside it; it is recorded in `benchmark/writing/input-pins.json` and the preparation index, as for the writing section
- `benchmark/preparation.json` sha256 `<HASH>`
- `benchmark/preparation-status.json` sha256 `<HASH>`
- `benchmark/coverage.md` sha256 `<HASH>`
- `benchmark/lineage.md` sha256 `<HASH>`
- `benchmark/lineage.json` sha256 `<HASH>` (after the refresh in plan item 2)
- `benchmark/sources.md` sha256 `<HASH>`
- `benchmark/cases/dev/README.md`, `benchmark/change-cases/README.md`, `benchmark/split/README.md`, `benchmark/native/README.md`, `benchmark/precision/README.md`: sha256 `<HASH>` each
- `benchmark/challenges/README.md`, `benchmark/results/challenges.json`: sha256 `<HASH>` each
- `benchmark/challenges/check_xml_keys.py`, `positive-control-key-0191.json`, `positive-control-key-0203.json`, `positive-control-key-0204-icon-tests.json` (in `benchmark/challenges/`): sha256 `<HASH>` each
- `benchmark/scripts/run_record.py`, `runner_contract.py`, `real_record.py`, `score_record.py`, `score.py`: sha256 `<HASH>` each (`real_record.py` was 6fa96c10 at #1050; it changes if F2 or N2 of the bundle notes is applied)

Evidence: #990 (row review, NOT-READY), #400 (acceptance draft), #1021/#1022 (R7: protocol and XML keys indexed), #1036/#1037 (R17: lineage method review recorded as REVISE, finding 1 open and owner-gated), #1001/#1003 (R20), #1015/#1016 (R28), #1030/#1031 (R29 recorded as BLOCKED), #1032 (lineage method review).

R26: the offline validator `benchmark/scripts/real_record.py` (sha256 6fa96c10, #1049, reviewed CLEAR by #1050) exists. It validates records against a manifest and plan offline; it runs no model and no runner. Acceptance of real records is BLOCKED on G1-G3 (#1045 F7: manifest values, provider, spending), and no real record exists. A `mode: real` record cannot be scored `correct` through `score_record.py`.

R29: BLOCKED (provider, #1030/#1031). `independently_reviewed` stays false in `benchmark/results/challenges.json`. It can become true only after a non-Claude review of the scorer and an evaluator-verifier-approved edit.

No reader implementation is accepted by this section: it accepts no reader, tool, model or run result.

Gaps that stay open (the BLOCKED rows of #990, plus R26 and R29 as recorded since):
- Native capability #169: R10, R12, R15, R21 and R30. R12 also needs an owner grant for derived-copy edits.
- Owner material: R18 (custodian, restricted store, private or new cases) and R24 (a second independent lineage). R29 also needs a non-Claude reviewer.
- Owner decision: R3 (acceptance of the method), R25 (model, quota and run ceiling) and acceptance of real records for R26 (G1-G3).
- Owner-gated: lineage finding 1 (#1032, #1037).

What acceptance does not mean: it sets no quality thresholds. `benchmark_ready` stays false and product quality stays unmeasured. It accepts no native reading evidence: no native LabVIEW was executed for any row. It chooses no LabVIEW 2024 fallback. It accepts no reader implementation, run, native key, split or withheld case.
````

## Status table

#990 lists 32 rows, R1-R32 (the task text says R1-R30; R31 and R32 are in the artifact and are included). Re-check column, for rows #990 called MET: "yes" means I compared the cited line or value with the current file today. "yes (unchanged)" means `git diff cad3068d HEAD` shows the cited file or lines unchanged; I did not re-read each cited line. Files that changed since #990: `benchmark/protocol.md` (28 lines appended at 131, nothing above changed), `benchmark/preparation.json`, `benchmark/scripts/` (`challenges.py`, `coverage.py`, `lineage.py`, `real_record.py` (added, A), `score.py`, `score_record.py`), the challenge case JSONs, `benchmark/preparation-status.json`, `benchmark/coverage.md` (line 3 only), `benchmark/writing/` (M: `README.md`, `baseline-addendum.json`, `current-pins.json`, `input-pins.json`, `method.json`, `verification.json`; A: `wp2-draft-0237.md`, `wp2-dryrun-0242.md`, `wp2-entry-0242.json`, `wp2-entry-0242.md`, `wp2-key-0238.json`, `wp2-key-0238.md`), `benchmark/lineage.md`, `benchmark/challenges/README.md`, `benchmark/results/challenges.json`.

| # | #990 verdict | Status now | Evidence issue | Re-checked today (MET rows) |
|---|---|---|---|---|
| R1 | MET | MET | #990 | yes: `protocol.md:3-4` unchanged in intent; `preparation-status.json` `/reading_environment/native_labview` = "not executed" |
| R2 | UNMET-FIXABLE | open: replacement text in this draft, protocol.md not edited | #990 | n/a |
| R3 | BLOCKED (owner decision) | BLOCKED-decision | #400, #990 | n/a |
| R4 | MET | MET | #990 | yes (unchanged): `protocol.md:30-36, 40, 85` |
| R5 | MET | MET | #990 | yes (unchanged): `protocol.md:41, 89, 130` |
| R6 | MET | MET (index count not re-measured) | #990 | no: `evaluate.py --check` not re-run; the index changed since (#1021) |
| R7 | UNMET-FIXABLE | CORRECTED (protocol, XML checker, keys 0191/0203/0204 indexed) | #1021, #1022 | n/a; per plan 0240 item 3b, not re-read in `preparation.json` |
| R8 | MET | MET | #990 | yes: `/independent_review` still says the author does not approve readiness |
| R9 | MET (public scope) | MET | #990 | yes (unchanged): `sources.md` not in the diff |
| R10 | BLOCKED (native) | BLOCKED-native | #169, #990 | n/a; `sources.md:49` still says native LabVIEW is not executed |
| R11 | MET (design) | MET | #990 | yes (unchanged): `protocol.md:12-29`, `change-cases/README.md` |
| R12 | BLOCKED (native, owner grant) | BLOCKED-native | #169, #990 | n/a |
| R13 | MET (design) | MET | #990 | yes (unchanged): `protocol.md:47-62` |
| R14 | MET (XML text scope) | MET | #179, #304, #990 | yes: `/independent_review` cites #179/#304; `challenges/README.md:28` states 10/10 against keys 0191+0203 and 0204 |
| R15 | BLOCKED (native) | BLOCKED-native | #169, #990 | n/a; limitations still say 23 native slots unresolved |
| R16 | MET (design) | MET | #990 | yes (unchanged): `protocol.md:67-75`, `split/README.md` |
| R17 | UNMET-FIXABLE | RECORDED (method review #1032 REVISE, finding 1 open and owner-gated) | #1036, #1037, #1032 | n/a; `lineage.md` carries the review text |
| R18 | BLOCKED (owner material) | BLOCKED-material | #431, #268, #379, #990 | n/a |
| R19 | MET (public inventory) | MET | #990 | yes: the `coverage.md` diff touches line 3 only |
| R20 | UNMET-FIXABLE | CORRECTED (`coverage.md:3` reads "reviewed by #288 …") | #1001, #1003 | n/a; seen in the diff today |
| R21 | BLOCKED (native) | BLOCKED-native | #169, #990 | n/a |
| R22 | MET | MET | #990 | yes (unchanged): `protocol.md:5, 130`, `coverage.md:37` |
| R23 | MET (design) | MET | #990 | yes (unchanged): `protocol.md:79-90`, `precision/README.md` |
| R24 | BLOCKED (owner material) | BLOCKED-material | #990 | n/a; `lineage.md:15` still "development lineage ids: 1" |
| R25 | BLOCKED (owner decision) | BLOCKED-decision | #990 | n/a |
| R26 | UNMET-FIXABLE | open: offline validator exists (`real_record.py` 6fa96c10, CLEAR); real-record acceptance BLOCKED-decision on G1-G3 | #1045, #1049, #1050 | n/a |
| R27 | MET (synthetic design) | MET | #990 | yes: `challenges.json` `/development_only` true, `/quality_measured` false |
| R28 | UNMET-FIXABLE | CORRECTED (`challenges/README.md:8`, `:28` and `challenges.json` `/method` agree: XML text 10/10, native unverified) | #1015, #1016 | n/a; `/method` read today |
| R29 | UNMET-FIXABLE | BLOCKED-material (provider; needs a non-Claude review); recorded | #1030, #1031 | n/a; `/independently_reviewed` false today |
| R30 | BLOCKED (native) | BLOCKED-native | #169, #990 | n/a |
| R31 | MET (design) | MET | #990 | yes (unchanged): `protocol.md:40-42, 62, 86-89`, `cases/dev/README.md` |
| R32 | MET | MET | #990 | yes (unchanged): `protocol.md:111, 125` |

Tally now: MET 16 (R6 count not re-measured); CORRECTED 3 (R7, R20, R28); RECORDED 1 (R17); open 2 (R2 text pending application, R26 acceptance); BLOCKED-native 5 (R10, R12, R15, R21, R30); BLOCKED-material 3 (R18, R24, R29); BLOCKED-decision 2 (R3, R25). Total 32. No MET row failed the checks above; "unchanged" rows rely on the diff.


## Bundle notes

Edits the same owner-gated change must carry, in the plan order (content edits, then the index, then the pin maps). Nothing here was run; code proposals are unexecuted.

1. **#1050 F2: `audit` takes the per-record validator.** `benchmark/scripts/runner_contract.py:166-200` (`audit`) calls `RR.validate` and `RR.bind_manifest` at :171-172 and repeats the duplicate, plan and budget checks that `benchmark/scripts/real_record.py:327-354` (`audit_real`) re-implements. Proposed: `audit(plan, records, manifest_bytes, manifest, validate=None, budget=None)`, with defaults that reproduce today's calls (:171-172 and :190-200); `audit_real` then calls it with `validate_real` and `exceeded`. Differences to settle first, read in both bodies today: `audit` also requires unique `record_id` (:178), rejects an unknown case (:181) and compares `record_id` with the plan (:184-186). `audit_real` instead requires both arms per pair (`real_record.py:344-348`) and compares without `record_id` (:339-343). The budget message differs: five separate ones at `runner_contract.py:191-200` against one `budget exceeded: …` at `real_record.py:353-354`. Self-check reasons are compared exactly (`expect_reject`, `runner_contract.py:203`), so a consolidation must keep each message or update both self-checks. #1050 calls this non-blocking for bundling.
2. **#1050 N2: `score_record.py` mode gate.** `benchmark/scripts/score_record.py:61` (`if record.get('mode') == 'real':`) and `:69` (`if validated and record.get('mode') == 'real':`). Proposed: `'mode' in record` at :69 so that `mode: 'Real'` or any other `mode` value cannot reach `validated=True` unrefused (#1050 N2). At :61 the author decides: with `'mode' in record` a stray mode goes to `real_record`, which refuses it, which is the safer failure. The control at `score_record.py:145-173` needs one case for `mode: 'Real'`.
3. **Register `real_record.py`.** `benchmark/preparation.json` has no entry for it (grep finds none, today). Append one with its sha256, after items 1-2 are decided, since both change bytes. `runner_contract.py` and `score_record.py` entries change if edited. Hashes today: `real_record.py` 6fa96c10, `runner_contract.py` 866e9c44.
4. **Lineage refresh (plan item 2).** `benchmark/lineage.json:36159-36162`, `:36165-36168`, `:41045-41046` (pins `98912c73…` and `36cb28e9…` against live `11a3c090…` and `82e0f1e6…`; values from plan 0240, not re-measured here). Needs `benchmark/scripts/lineage.py` with `LABVIEW_ENVIRONMENT`, which this session lacks. It re-pins `lineage.json` (`protocol.md:147`) and `preparation.json`, and goes in the same owner request as note 5. Lineage finding 1 (#1032/#1037) stays owner-gated.
5. **N1: `protocol.md:145`.** Current: `- `benchmark/preparation.json` sha256 `02c4740ef95b0803393532a46b6a8219697eea77fae79b8d9c0670e44c1bfe1c``. Proposed: the live hash at apply time (today `400b8b8c974f9b2d98f106fd7152addd429bfddd5d1ef011ff0869011100d845`; it changes with every cascade), and one sentence appended to line 149 (current: "Adding this section changes the hash of protocol.md. This change therefore re-pins `benchmark/writing/input-pins.json`, `benchmark/writing/current-pins.json` and `benchmark/writing/verification.json`, so their hashes differ from those reviewed at `ae878f6e`. Only the protocol.md pin and the hashes that follow from it change."): " `benchmark/preparation.json` differs from the tree reviewed at `ae878f6e` because later index entries were appended and re-hashed (#1001, #1002, #1021, #1030, #1036 and this change); the reviewed content is unchanged." The sentence and the issue list are my wording (list from plan 0240 item 4a, not re-derived). Alternative for the owner: keep `02c4740e` and add a note only.
6. **`preparation_index_unique_pins` (plan item 6).** `benchmark/writing/input-pins.json:7` is `56`. Plan 0240 measured 75 unique paths in 93 entries, and #1021 says 75. Set the count of unique paths at apply time (76 if `real_record.py` is the only new path). The verifier does not read this field (plan 0240).
7. **N9: `docs/research/0233-writing-product-spec.md`.** Line 16 says "quoted" for `benchmark/protocol.md:153-156`, but line 17 drops the list dash and lines 18-19 paraphrase `protocol.md:155-156` (the task named 16-18; line 19 has the same fault). Replace lines 16-19 with exactly:

```text
- **Gaps that stay open, quoted** (`benchmark/protocol.md:153-156`):
  > Gaps that stay open (the BLOCKED rows of #984):
  > - Native capability #169: R1c, R3b and R7c.
  > - Owner material: R1d (WB1 source and build originals with the toolchain version), R3c (a human WP1 C1 adjudicator; declined in #618) and R4b (a custodian, a restricted store and at least two independent new cases).
  > - Owner decision: R6c (model, budgets, repetitions and precision targets), R11 and R12 (method acceptance).
```

   Lines 20-24 cite `protocol.md:158` (21-25 after the N9 replacement, which swaps four lines for five); they are separate bullets, not verbatim quotes of the sentence at 158, and I did not edit them. I did not check whether the spec file is indexed in `preparation.json`.
8. **Pin cascade.** After items 1-7: re-hash changed `preparation.json` entries, update `input-pins.json`, `current-pins.json`, `verification.json`, then compute protocol.md's hash last and repeat the cascade (plan Order). Fill the `<HASH>` list of the reading section in the same pass. A new independent review of the edited bytes precedes the owner request (plan ## Order; #990 suggested order step 4).


## Gaps

- No native LabVIEW behaviour was observed or claimed. Every native row (R10, R12, R15, R21, R30) is an unverified gap.
- The wording of the five replacement lines, the N1 sentence and the proposed section is mine. An independent review of the edited bytes is still required.
- R6's index count was not re-run; R7 was not re-verified inside `preparation.json` (out of budget). Rows marked "unchanged" rely on `git diff cad3068d HEAD`, not on re-reading each line.
- The task text says R1-R30; the #990 artifact has R1-R32 and the table covers all 32.
- The writing section lines in the task text (136-160) differ from the file (132-158); I used the file.
- F2 and N2 are proposals, unexecuted; F2's behavioural differences between `audit` and `audit_real` need an author decision.
- Plan item 1 (WP2 task entry) changes five accepted files and would invalidate the "nine pinned files" list. This draft does not cover it; if WP2 joins the same change, the writing section's pinned list needs revising.
- G1-G3 are quoted from the staged #1050 review and plan 0240; #1045 itself was not staged.


## Corrections 0242

Task #1063 corrects the draft for review #1057. Draft line numbers are those of the file after the edits (no line was added or removed above this section; replaced text stays on its line). Source lines were read from the files in this session, not copied from the review. No LabVIEW was run.

| Finding | Draft line | Source line checked | Change |
|---|---|---|---|
| F1 | 172 | `runner_contract.py:166-200` (`def audit` 166, `RR.validate`/`bind_manifest` 171-172, unique `record_id` 178, unknown case 181, plan compare 184-186, budget 190-200); `real_record.py:327-354` (`audit_real`), 339-343 plan compare, 344-348 both arms, 353-354 budget | line references corrected; `expect_reject` at `runner_contract.py:203` was already right |
| F2 | 24 | `benchmark/protocol.md:132` heading `## Writing extension: owner acceptance`; draft:87 appends the reading section after 158 | "at the end" replaced by the section name |
| F3 | 38, 52 | #990 R2 (via the review); text only, no source line | change-case specs and #431 store record added to the new :43 and :75 lines |
| F4 | 117-118 | review F4 (#990 R12 owner grant); `protocol.md:153-156` form | heading reworded; R12 owner grant added |
| F5 | 128 | review F5; file list only | `preparation.json`, `benchmark/scripts/` and challenge case JSONs added |
| F6 | 188 | `0233-writing-product-spec.md:20-24` (heading 20, bullets 21-24) | range corrected by #1069 (the earlier range was one line short); see Corrections 0243 |

F3 and F5 content rests on the review text; F5's script names are the review's list and were not diffed here. `benchmark/protocol.md` was not touched.


## Corrections 0243

Task #1069 closes #1064 F6, N1 and N2. Edits are in place; no line added above this section.

| Finding | Draft line | Source line checked | Change |
|---|---|---|---|
| F6 | 188 | `0233-writing-product-spec.md:20-24` (heading 20, bullets 21-24; 24 is `pending-preparer-freeze`) | the old end line replaced by 24 (range now 20-24); note added that the block is 21-25 after N9 (draft:181-185 is five lines replacing spec 16-19, four lines) |
| N1 | 215 | same lines | bullet range in the F6 row corrected to 21-24 |
| N2 | 128 | `git diff --name-status cad3068d HEAD -- benchmark/writing`: 6 M, 6 A | changed `benchmark/writing/*` files listed; `real_record.py` marked added |
