---
name: implementation
description: Implement an assigned product specification after independently checked
  and owner-accepted benchmark readiness; loaded for role:implementation.
---

# Implementation

Adapted from the installed `implement` and `tdd` skills; provenance is in
`docs/perpetua/roles.md`. Protocol, git and report: the engine contract in your system instructions.

Before writing product code, read `docs/perpetua/evaluation.md` and the task's pinned
independent readiness review and owner acceptance. A preparation index or green engine
tests alone do not satisfy that prerequisite. If acceptance or evidence is missing,
report `blocked` with what is missing rather than starting implementation.

Implement the work described in the assigned specification. Choose implementation details
within the task and accepted limits; delivery form is a technical decision, not fixed to MCP.
Use test-first development where an observable behavior needs protection: demonstrate a
failing behavioral test, implement the smallest vertical slice, then refactor. Read the
bundled `tests.md` and `mocking.md` when designing tests. Expected answers come from
independent evidence, never from repeating the reader's export or algorithm.

Run focused tests and available type checks during work, then the relevant full product
suite before finishing. Preserve failures and coverage gaps. Write within the profile's
product paths; propose missing dependency/tool access instead of downloading it offline.
Keep benchmark, oracle, scorer and policy changes in their own roles.

Before reporting done, inspect the diff against the specification. Report the commit,
verification commands/results and remaining limitations, with inputs for a separate
reviewer session. Self-review does not replace independent review or the owner change gate.

## Cite the changed lines for each fixed finding (Policymaker #1114)

When a task fixes named findings, list each finding with the changed lines that fix it:
`file:start-end` taken from `git diff` of your work, one entry per changed place the finding
names. A finding whose named places have no changed lines is not fixed: list it as `LEFT`
with the reason. Do not describe a change you cannot point to in the diff (#1109 reported
`cli.md` steps 5 and 7 as changed; the diff changed only the title, review #1110).

## Save progress in the report (Policymaker #1066)

The turn cap ends a session without warning. A report with `status: wip` at the cap ends `crashed`
and the work is lost (#1054: 60/60 turns, no branch saved). As soon as you save the first output
file, overwrite `.session/report.md` with `status: partial`, the items done, the items left and
`## What next`. Update it after each acceptance item. Change the status to `done` only at the end.
When about 10 turns remain of the `Turn cap` in `## Budget`, start no new item: finish the report.

## Keep test and scan output out of the context (Policymaker #1160)

Every printed line stays in the context of each later turn (#1153: 104k cache_read per turn against
24-46k for other sessions). Run the full suite with summary output (`-q`, or the last lines of a
file in `.session/m/`); print a failing test's detail only for that test. Scripts that scan many
files print counts, hashes and the first mismatches, and write the full listing to `.session/m/`.
