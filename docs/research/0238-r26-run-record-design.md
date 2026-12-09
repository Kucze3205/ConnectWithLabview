# R26 (#990): design for real per-run records in `run_record.py`

Status: **design only**, written for review. No code, template, pin map or accepted file was edited. No model, reader, runner or LabVIEW was run; no session can run LabVIEW. `benchmark_ready=false`, tool quality unmeasured. Everything below that names a value source is a proposal, not an observed behaviour of a runner that does not exist.

**Finding before proposal.** `run_record.py` is a closed synthetic-contract check: every populated field must carry `provenance == 'synthetic'` and a `synthetic:`/`SYNTHETIC` marker, so a real record cannot pass it, and the script's own docstring says so (`benchmark/scripts/run_record.py:1-6`). The rest of this file says what a real-record mode must accept, where each value would come from, and what stays null.

Sources read: `benchmark/scripts/run_record.py` (303 lines), `benchmark/baseline/run-record.template.json`, `benchmark/baseline/run-manifest.template.json`, `docs/perpetua/evaluation.md`, `benchmark/protocol.md` (record/raw passages, lines 26-88), `benchmark/baseline/runner-contract.md`, and by header only `attempt-policy-0148.md`, `attempt-ledger-0150.md`, `matched-comparison-0155.md`, `benchmark/scripts/score_record.py` (docstring), `score.py:54-68`. `python3 -B benchmark/scripts/run_record.py --check` passes today (status `pass`, `runs: 0`).

## Current contract

What `validate(record, manifest)` (`run_record.py:111-202`) does today:

| Rule | Where |
|---|---|
| Record is exactly `{"fields": {...}}`; field set must equal `POPULATED | UNDECIDED` (35 populated names, 8 undecided names) | `run_record.py:112-114`, sets at `:20-29` |
| `UNDECIDED` fields must be `{value: null, reason: non-empty string}`; a non-null value is refused | `:115-119` |
| Populated fields must be `{value, provenance}` with `provenance == 'synthetic'` and non-null value; any other provenance (e.g. `runner`, `provider`) is refused | `:120-123` |
| Every `MANIFEST_LINKS` name must exist in the manifest's `fields` (names only; values, which are all null, are not read) | `:30-59`, `:124-127` |
| `schema_version == 1`; ids (`record_id, case_id, pair_id, repetition_id, model_identity, session_id`) must start with `synthetic:` | `:129-132` |
| `arm` in `no-tool`/`tool`; three prompt/manifest values must be 64 lowercase hex | `:133-135`, `is_hash :75-76` |
| Ten counters are non-negative `int`; `total == input + output`; reader-context and cached tokens `<= input` | `:136-143` |
| `started_at`/`finished_at` parsed as `%Y-%m-%dT%H:%M:%SZ` (second resolution); `elapsed_ms` must equal their difference; `tool_time + queue_time <= elapsed` | `:144-147` |
| `tool_calls` has `tool_call_count` entries with exact keys; payloads must start `SYNTHETIC`; per-call `elapsed_ms` sums to `tool_time_ms` | `:148-157` |
| `outcome`, `answer_status`, `exhausted_budgets` entries come from closed vocabularies | `:159-163` |
| `raw_request`/`raw_response` are `{text, sha256}` with matching hash; `effective_prompt_sha256 == raw_request.sha256`; request text must start `SYNTHETIC` | `:166-171` |
| Claims: exact keys, `source_pointer == '/claims/<index>'`, synthetic ids/answers/conditions, non-empty citations with `artifact_sha256` + `locator.expression` | `:172-188` |
| `input_evidence` non-empty, synthetic kind/identity, hash | `:189-193` |
| `reader_fidelity` is `not_applicable` for `no-tool`, `not_measured` for `tool`; `no-tool` must have zero tool calls/time/reader context | `:194-198` |
| `score_answer` conversion must re-parse equal to `raw_response.text` (strict JSON: duplicate keys and `NaN` refused) | `:79-108`, `:199-201` |

`bind_manifest(record, manifest_bytes)` (`:208-212`) requires `bytes` input and exact lowercase-hex equality of `manifest_sha256` with `sha256(manifest_bytes)`; uppercase hex and `str` input are refused (`:268-274`, `:274`). The self-check runs six validate mutations and four binding controls (`:228-281`) plus the no-tool variant (`:250-255`).

What the templates accept today:

- `run-record.template.json` (215 lines): 35 populated fields, all `provenance: synthetic` (e.g. `model_identity: synthetic:provider/model/snapshot`, `:39-42`), and 8 `UNDECIDED` fields, each `null` with a reason: `restricted_storage`, `provider_usage_mapping`, `provider_cost`, `infrastructure_cost`, `interruption_policy`, `claim_mapping_revision`, `manifest_binding_evidence`, `isolation_evidence` (`:182-213`).
- `run-manifest.template.json` (67 lines): `schema_version: 1` and 62 named fields, every one `{value: null, reason}` (`:4-65`). The record validator reads only their names (`run_record.py:125-127`). `run-manifest.synthetic.json` (runner-contract.md:8) fills 19 synthetic values; no populated real manifest exists.

What is refused today, therefore: any record with `provenance` other than `synthetic`; any id without `synthetic:`; any non-`SYNTHETIC` request or tool payload; any non-null value in an undecided field; sub-second timestamps; multi-request conversations (one `raw_request`); a model response that is not strict JSON equal to the parsed claims.

What is *not* checked even for synthetic data: whether `manifest_sha256` matches anything except when `bind_manifest` is called separately (`validate` never calls it, `:111-202`); the manifest's budget values (the runner-contract audit does that outside this file); the case/arm/pair identity against a plan (`runner_contract.py` audit, `runner-contract.md:15-22`).

Consumers that bound the design: `score_record.py` caps any record not accepted by `run_record.validate` at `unverified` (its docstring: credit gate), so today no real record can earn `correct`; `score.py:54-68` (`raw_record`) re-checks the raw-text hash and JSON equality again at scoring time.

## Real record design

Principle: a real record is a *preserved observation*, not a result. It stores raw bytes, the identities that bind them to a frozen manifest and plan, and the accounting. Correctness, grounding and reader fidelity are computed elsewhere (scorer, probe session), so the record never carries a verdict (`evaluation.md:78-84`: reading fidelity and answer correctness stay separate; protocol.md:85 keeps fidelity in a separate probe session). The no-tool arm is a first-class record, not an absence, so the with/without-tool comparison (`protocol.md:79-81`) has both sides with the same field set.

Provenance vocabulary (replaces the single `synthetic`): `runner` (observed by the runner process), `provider` (copied from a provider response/usage object), `manifest` (copied from the frozen manifest bytes), `derived` (computed by the validator-checkable rule shown), `scorer` is **not** allowed in a run record. Mixed records are refused: a record is either all-`synthetic` (today's mode) or all-real, declared by a top-level `mode` (see Validator changes).

| Field(s) | Source | Note / rule |
|---|---|---|
| `schema_version`, `record_id` | runner (id) / constant | `record_id` = `sha256(manifest_sha256 : plan_hash : pair_id : arm : repetition_id : attempt_order)` so it is recomputable; attempt identity follows the 0150 ledger (`attempt-ledger-0150.md`) |
| `manifest_sha256` | manifest bytes | `sha256` of the exact frozen manifest file; checked by `bind_manifest` |
| `case_id`, `pair_id`, `repetition_id`, `arm` | manifest / plan | must be a planned slot from the deterministic plan (`runner-contract.md:12-13`, `question_input_hashes`, `paired_arm_randomization`, `sampling_order`, `independent_repetitions_per_case_arm`) |
| `common_prompt_sha256`, `effective_prompt_sha256` | manifest / derived | common hash from `common_prompt_and_hash`; effective hash = hash of common prompt + arm-specific instructions (`arm_specific_tool_instructions`). Today `effective_prompt_sha256 == raw_request.sha256` (`:170`); with real tool conversations that equality is wrong (see Gaps G7) |
| `model_identity`, `session_id` | provider / runner | provider-reported model string compared with manifest `exact_model_snapshot`; `session_id` fresh per run (`protocol.md:83`) |
| `started_at`, `finished_at`, `elapsed_ms` | runner | millisecond-resolution UTC; `elapsed_ms` is the runner's monotonic clock reading, and validator checks it against the timestamps within a declared tolerance, not equality |
| `tool_time_ms`, `tool_call_count`, `tool_calls[]` | runner | each call keeps raw request/response bytes, their hashes, timing, errors; empty and failed calls preserved (`protocol.md:39`). Zero for `no-tool` |
| `queue_time_ms`, `retry_count`, `cached_input_tokens`, `input_tokens`, `output_tokens`, `total_tokens` | provider usage objects | `total_tokens` stays derived `input+output` only if the provider mapping (null today, `provider_usage_mapping`) says reasoning/cache tokens are inside those counts; otherwise add the provider's own field names. Unknown stays null with reason, never `0` (`evaluation.md:87`, protocol.md:87) |
| `reader_context_tokens` | runner (tool arm) | reader output counted in the context budget (`protocol.md:81`); `0` for no-tool |
| `truncated`, `exhausted_budgets`, `outcome` | runner | compared with manifest budgets (`matched_*_budget`, `truncation_and_exhaustion_recording`); never reclassified later |
| `raw_request`, `raw_response` | runner | full bytes (base64 when not UTF-8) + `sha256`; every request in a multi-turn exchange, in order, with chain hashes (see Validator changes) |
| `answer_claims`, `answer_status`, `answer_limitations` | derived from `raw_response` by a frozen parser | claim extraction is a *parse*, not a judgment; real model text that is not the requested JSON yields `answer_status: error` plus the raw text, not repaired claims (matches `score.py:54-68`, which records `invalid raw JSON`) |
| `input_evidence` | manifest | original artifact set, permitted documentation, native images and the explicit unavailable-modality records (`question_input_hashes`, `original_artifact_set_and_hashes`, `native_images_and_unavailable_modalities`); same list for both arms of a pair (`protocol.md:79`) |
| `errors` | runner/provider | raw error strings, never dropped |
| `reader_fidelity` | constant by arm | `not_applicable` (no-tool) / `not_measured` (tool). The real value lives in a separate probe record (below), keeping fidelity apart from answer correctness |

Fields that **stay null with a reason** in a real record until the named input exists (extend today's `UNDECIDED` mechanism, `run_record.py:27-29`):

| Field | Stays null until | Reason it cannot be filled now |
|---|---|---|
| `restricted_storage` | a restricted store exists and is tested (capability #268, `runner-contract.md:3`) | no custodian, boundary or retention (`accepted-limits.md`, restricted-store paragraph) |
| `provider_cost`, `infrastructure_cost` | provider chosen + dated price basis, resources inventoried | no provider, no price basis, no spending authority; unknown is not zero |
| `provider_usage_mapping` | provider usage fields verified in a development pilot | needs a real provider response |
| `isolation_evidence` | fresh-session/memory/key isolation executed and reviewed | no executed check |
| `claim_mapping_revision` | independently reviewed mapping pinned in manifest | `claim_mapping_and_adjudication_revision` is null |
| `manifest_binding_evidence` | a populated manifest exists | the manifest is all-null; binding to real values cannot be shown |
| `interruption_policy` | `stopping_rule` and `missing_pair_treatment` frozen | policy exists as design only (`attempt-policy-0148.md`: no automatic retry, design-only) |

Separate record type, not a field: a **probe record** for reader fidelity (`protocol.md:38-39,85`). It preserves the exact probe request, reader/config revision, raw response bytes and hash, timestamps, exit/error and truncation, and links to a *separate* alignment ledger. It belongs to a different session from the paired answer sessions and is excluded from answer-session time and cost. This design only reserves the record kind; its field list is a gap (G5).

What a real record deliberately does **not** contain: keys, expected claims, correctness, grounding, fidelity verdict, a quality score, or any statement that a citation resolves to the original. Those would let a runner (or a reader of a leaked record) bypass the scorer and the key isolation (`protocol.md:84`, `evaluation.md:66`).

## Validator changes

Proposed shape: keep `validate` unchanged for the synthetic fixture; add `validate_real(record, manifest_bytes, plan, ledger=None)` selected by a top-level `"mode": "real"` (absence = today's synthetic mode, so existing `--check` output is stable). Each check below is testable offline with generated synthetic-but-structurally-real fixtures (e.g. a toy manifest and plan built in the test), without any provider or LabVIEW.

1. **Mode separation.** `mode: real` records refuse any `synthetic` provenance and any `synthetic:` id; synthetic records refuse any non-synthetic provenance. Test: flip one provenance each way.
2. **Manifest binding, content not names.** Call `bind_manifest` inside `validate_real` (today `validate` never does, `run_record.py:111-202` vs `:208-212`); then parse the *bytes* and require the manifest values the record copies (model snapshot, prompt hash, budgets, reader commit/schema) to be non-null and equal to the record's. Refuse a record against an all-null manifest (today's templates): a real record is only valid against a populated manifest. Test: template manifest bytes -> refused.
3. **Plan binding.** `(case_id, arm, pair_id, repetition_id)` must be a slot of the supplied plan; duplicate record/repetition ids refused; both arms of a pair present or the pair marked missing under `missing_pair_treatment` (extends the audit already in `runner-contract.md:15-22`). Test: remove one arm, duplicate a repetition.
4. **Hash chains.** (a) `record_id` recomputes from its inputs; (b) each raw request/response pair: `sha256(bytes) == sha256`; (c) a per-record chain `h_i = sha256(h_{i-1} || sha256(event_i))` over the ordered events (requests, responses, tool calls) with the chain head stored in the record, so reordering or deleting a tool call is detected; (d) the chain head is the value the attempt ledger (`attempt-ledger-0150`) would store. Test: delete, reorder or edit one tool call -> head mismatch. This is tamper *evidence* against accidental or later edits, not against a runner that forges the chain from the start (see Gaps G4).
5. **Provenance checks.** Each populated field's provenance must be in the closed set for that field (table above); `manifest`-provenance fields must byte-equal the manifest value; `derived` fields are recomputed and compared; `provider` fields must satisfy accounting rules from `provider_usage_mapping` once that is non-null, and refuse otherwise (so a real record cannot be accepted before the mapping exists). Test: change a `manifest` field, a `derived` field.
6. **Accounting invariants kept, loosened where reality differs.** Keep: non-negative integers, `reader_context <= input`, no-tool has zero reader usage, `tool_time` equals the sum of calls (only if calls are sequential; overlapping calls need an explicit field, G8). Change: millisecond timestamps and a tolerance for `elapsed_ms`; `total_tokens` rule taken from the usage mapping; nulls allowed only for fields in the null table above, with reason.
7. **Budgets and outcome consistency.** Record values compared with manifest `matched_*_budget`: exceeding a budget requires the matching `exhausted_budgets` entry and `outcome != 'complete'` (and vice versa). Test: tokens above budget with `complete` -> refused.
8. **Raw/derived consistency.** `answer_claims` must equal the frozen parser's output on `raw_response` bytes; non-JSON response requires `answer_status: error` and empty claims, with the raw bytes preserved. Retain the strict-JSON rules (`parse`, `:79-92`). Test: prose response with claims -> refused.
9. **Fidelity separation.** Reject any `reader_fidelity` other than the two constants, and any key, verdict or score field in a run record (extra fields already refused by `exact`, `:67-68`, so this is the existing mechanism applied to the new field list).
10. **Refusal cases checklist** (each a mutation with an exact expected reason, like `:228-249`): all-null manifest; mixed provenance; synthetic id in real mode; manifest bytes edited; plan slot unknown; missing arm; tampered chain; budget exceeded but `complete`; non-null value for a field that must stay null; null without reason; no-tool with tool calls; tool arm without manifest `tool_schema`/`reader_commit`; uppercase or short hash; duplicate JSON key.
11. **Scorer coupling stays closed.** `score_record.py` keeps capping real records at `unverified` until the scorer supplies `native_run` and `independent_key`; `validate_real` accepting a record must not change that (test: real-mode fixture scored -> never `correct`).

## Storage and secrecy

- A path in this public repository, its history or public release assets provides **no secrecy** (`accepted-limits.md`, restricted-store paragraph; `evaluation.md:66`). Withheld cases, keys and revealing outputs must never enter the repository (`protocol.md:28`).
- Real run records contain raw requests/responses, tool outputs and possibly artifact content from evaluated (withheld) cases, so they are **restricted by default**. The restricted store (capability #268) does not exist or is not verified in anything I read; `restricted_storage` therefore stays null (`run-record.template.json:182-185`). I make no claim about where it will be, who holds it, or what it protects.
- Proposed split, to be reviewed: (a) *public*: the schema, the validator, synthetic fixtures, and records from **development** cases whose material and keys are already public (`protocol.md:28`: development keys may be public); (b) *restricted*: records of evaluated/withheld cases, probe records, usage logs, and the chain heads' preimages; (c) *public aggregates only after owner approval of the category* (`accepted-limits.md`: new categories of published data need owner approval): counts, outcome tallies, hashes of records. Publishing a record hash of a restricted record is itself a disclosure decision for the owner; this design does not make it.
- Development pilot records contain model output about public material, but they also carry provider/model identity, timings and usage; whether those may be public depends on the provider terms, which are unknown (null `provider`).
- Credentials, session tokens and provider request ids must be redacted before any record leaves the restricted store; whether provider request ids are secret is a provider fact (G3).
- Isolation is claimed only after the actual boundary is tested with representative identities and sentinel material (`protocol.md:73`); until then `isolation_evidence` stays null and no record may be described as isolated from the product-development sessions.

## Gaps

Visible gaps; none is resolved by this document. Nothing here asserts LabVIEW behaviour, native validity, a build effect or any save-version authority; all native-dependent items are **unverified**.

| # | Gap | Needs |
|---|---|---|
| G1 | No populated manifest: provider, model snapshot, prompt, budgets, reader commit/config/schema, scorer/runner versions are all null (`run-manifest.template.json:4-65`); `validate_real` cannot accept any record without it | owner decisions + accepted cases; provider fact for model/snapshot |
| G2 | Restricted store (capability #268) existence, custodian, retention, access test; where real records may live | **owner material**; tested boundary |
| G3 | Provider usage semantics: how reasoning, cache, retry and queue tokens/time appear in the provider's response; price basis; whether request ids are sensitive; whether snapshot pinning is possible | **provider fact**, from a verified development pilot; no spending is authorized |
| G4 | Hash chain is tamper-evidence only; a forging runner defeats it. Trusted admission / external anchoring does not exist (0150: `real_admission: blocked`) | trusted runner job or external timestamp authority; owner review |
| G5 | Probe record kind (fidelity) field list, alignment ledger schema, separate-session isolation | independent preparer's probe suite and native-reference alignment (`protocol.md:38`); **native LabVIEW** evidence not available to any session |
| G6 | Claim mapping/adjudication and parser rules (`claim_mapping_revision`) | independent scorer review; no executable scorer is accepted |
| G7 | `effective_prompt_sha256 == raw_request.sha256` (`:170`) and the single `raw_request` do not fit multi-turn tool conversations or images | design decision: record an ordered request list and define "effective prompt" as the first request, or hash the prompt template separately; review needed |
| G8 | Overlapping tool calls vs `sum(call.elapsed_ms) == tool_time_ms` (`:157`) | runner design; decide whether concurrency is allowed |
| G9 | Native images and unavailable-modality records for `input_evidence` | native LabVIEW captures: unverified, no session can produce them |
| G10 | Isolation evidence (fresh session, no cross-run memory, no key access) | executed and independently reviewed checks; not run |
| G11 | Whether the loop pins this design: `benchmark/preparation.json` and pin maps are untouched and need independent review before any pinning (`runner-contract.md:30`) | next iteration review |

**What blocks closing R26:** G1, G2 and G3 are external (owner material, restricted store, provider fact). A reviewed implementation of `validate_real` against generated toy manifests and plans (checks 1-11) is possible offline today and is the one part of R26 not blocked; it would still not show that any real runner produces such records.

**Suggested next step for the shaper:** (1) review this design; (2) if accepted, open an implementation task limited to `validate_real` plus offline mutation tests over generated fixtures, leaving the templates, pin maps and `score_record.py` credit gate unchanged; (3) in parallel, issue the owner request for G2 and the provider facts for G3 through the capability channel rather than waiting inside a task.
