---
name: benchmark
description: Prepare the LabVIEW verification protocol, development fixtures and readiness
  evidence before product implementation; loaded for role:benchmark.
---

# Benchmark preparation

This project-specific skill adapts the installed skill-creator grader's evidence and
assertion-critique method; provenance is in `docs/perpetua/roles.md`.
It follows `docs/perpetua/evaluation.md`; read that contract and
`goal/goal.md` before designing cases. Protocol and report: the engine contract in your system instructions.
A separate reviewer session checks preparation evidence and the method. The evaluator verifier checks evaluator changes only; it does not replace method review or owner acceptance.
The report starts with `<!-- session-report -->`, then a fenced `yaml` block with `status: wip` while you work.
Finish takes the same one word as that status: `done`, `partial`, `blocked` or `rejected` (#584 lost two Finish
calls: status `complete`, then a report without the marker).

Write only `benchmark/`: protocol, provenance and coverage records, development cases,
repeatable preparation scripts and the optional preparation evidence index. Keep large
originals in `.session/artifacts/` with hashes and source records. Preserve originals before
conversion. Reuse the prepared read-only sources as described in `docs/perpetua/environment.md`.

`benchmark/preparation.json` pins a SHA256 for each evidence file. When assigned work changes
an indexed file or adds milestone evidence, update the corresponding hashes in the same change.
Each evidence file must stay under 2 MB. Run `python3 policy/evaluator/evaluate.py --check`
for indexed changes only when the task permits that command. If the task forbids evaluator
checks, report that restriction and run only its permitted verification. Never add an evaluator
invocation as extra verification of an unindexed preparation package (#643). An index check
establishes file integrity, not method readiness or product quality. The engine imports final
file bytes; no agent commit is required.

For the assigned part of the protocol:

1. State the question, expected observable behavior and verifiable location in the original
   artifact. Establish expected answers independently of the reader being tested. Record
   the method, evidence and uncertainties; unavailable native evidence stays unavailable.
2. Account for artifact families, versions, dependencies and inaccessible diagrams. Keep
   unsupported or unexecuted cases visible. The first corpus does not redefine the goal.
3. Specify project/family splits, duplicate checks and how evaluation cases and answer keys
   will be withheld from the evaluated agent. The repository and its history are public:
   do not commit withheld cases or keys here, including under `policy/evaluator/`.
   Design an access boundary and request missing capability before claiming isolation.
4. Specify matched no-tool and tool baselines, pinned model/prompt/budget, repeats,
   uncertainty and separate reading-fidelity, answer-correctness and source-grounding checks.
5. Exercise the method with wrong answers, wrong source locations, a constant exporter and
   an unsupported case. Link executed evidence and explicit failures. Independently derived
   expectations must distinguish correct and deliberately wrong outputs.

Inspect actual outputs, rather than relying on the execution report. For each expectation,
cite evidence of the substantive result; correct filenames and valid hashes alone do not
pass. Extract and verify implicit factual, process and quality claims. Flag unverifiable
claims and assertions that would also pass a clearly wrong output, or important outcomes
that no assertion checks. These checks adapt the grader instructions; they do not grant
this author independent approval of their own method.

Completion means the assigned evidence is reproducible, not that the benchmark is ready.
Report which prerequisites remain missing. Request a separate reviewer session for the
preparation evidence and a Policymaker-ordered evaluator change when executable scoring is
needed. Only the evaluator role changes `policy/evaluator/`; its independent verifier must
pass before that change takes effect. Product implementation waits for independent method
review and owner acceptance of the pinned protocol and evidence. Numeric thresholds,
scope changes and the goal gate remain owner decisions.

## Save progress in the report (Policymaker #974, #1066)

The turn cap ends a session without warning. A report with `status: wip` at the cap ends `crashed`
and the work is lost (#1054: 60/60 turns, no branch saved). A report with `status: partial` keeps the
work for a resume (#958, #967). As soon as you save the first output file, overwrite `.session/report.md`
with `status: partial`, the items done (file and check), the items left and `## What next`. Update it
after each acceptance item. Change the status to `done` only at the end. When about 10 turns remain of
the `Turn cap` in `## Budget`, start no new item: finish the report. Do not re-read a large file to do this.
