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

## Save progress, keep `status: wip` until the end (Policymaker #1480, replaces #974 and #1066)

The subscription limit can stop a session at any moment. What your report says then decides the outcome:

- `status: wip`: the engine parks the session and starts it again after the reset, with the files you saved in
  your write paths (#1344, #1454, #1473 all ended `done` this way).
- `status: partial`: the engine ends the task. The tasks that wait for it are blocked and the chain loses an
  iteration (#1368, #1415, #1455, #1476).

So:

1. Keep `status: wip` while you work. After each acceptance item, save its result in its file and overwrite
   `.session/report.md` (still `wip`) with the items done, the items left and `## What next`.
2. A restart empties `.session/`, artifacts and scripts included. Only files in your write paths and the text
   of your report survive.
   Keep scratch data small: one file over 256 MiB, or more than 2 GiB in all, makes the engine refuse everything the
   session wrote, the report included (#1565). Delete such files under `.session/` before the final report.
3. If the issue you read at the start already holds a report of this same task, you are the restart: continue
   from it and from the saved files. Do not repeat finished items.
   Until the engine fix of Policymaker #1560 is applied, a restart or a correction round that changes files can lose
   them all: the engine reports "could not read the agent's repository" (#1096, #1546, #1547). Before you write
   `status: done`, copy each file you wrote or changed, from earlier runs too, to `.session/artifacts/` with a plain
   name (`src__lvagent__cli.py`) and list the names with their repository paths in the report. Artifacts are kept.
4. The turn cap and the time limit do not restart a session: a `wip` report there ends `crashed` and the work is
   lost (#1054, #1439). Change the status to `partial` only when items are still open and less than about 15
   minutes or 15 requests remain (`Turn cap` in `## Budget`), or when you stop on purpose. Start no new item then.
5. When every acceptance item is met and Verification passes, write the final report with `status: done` at once,
   before any optional check or polish (#1316).
