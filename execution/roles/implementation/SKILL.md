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
- To add a test, Grep `def test_|^class ` in the test file and read only the neighbouring lines.
- Change an existing file with Edit. Do not retype a whole file with Write or a Bash heredoc.
- Run the full suite with summary output (`-q`, or the last lines of a file in `.session/m/`);
  print a failing test's detail only for that test. Scripts that scan many files print counts,
  hashes and the first mismatches, and write the full listing to `.session/m/`.
