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

## Keep reads, writes and output out of the context (Policymaker #1160, #1174, #1199)

Every byte a tool returns or you type stays in the context of each later turn. Audit 0264
(`audit/0264.md`) measured #1171 (9.6M cache_read, peak 227k): whole-file Reads were 84% of tool
results (spec 59 KB, five test/support files 87 KB, src files 34 KB); Write and Bash-heredoc
inputs added 184 KB more. Printed command output was only 14%.

- Read a file over 150 lines by section: Grep its headings, `def `/`class ` names or the anchor
  you need, then Read with `offset`/`limit` (at most 150 lines a time). This includes the spec
  the task names: read its headings first, then each section when you implement it.
- Grep before you Read src or tests, then read one range per file, about 8 KB at most (#1196 read
  240 lines of `cli.py`, 14.9 KB, in one Read). Read a spec appendix range only when you write the
  code it describes (audit 0270 section 5).
- If the task is one part of a split slice, write `.session/artifacts/handoff.md` when the task
  says so (<= 3 KB). In the second part, read the handoff first and find the first part's code by Grep.
- To add a test, Grep `def test_|^class ` in the test file and read only the neighbouring lines.
- Change an existing file with Edit. Do not retype a whole file with Write or a Bash heredoc.
- Run the full suite with summary output (`-q`, or the last lines of a file in `.session/m/`);
  print a failing test's detail only for that test. Scripts that scan many files print counts,
  hashes and the first mismatches, and write the full listing to `.session/m/`.
