---
name: reviewer
description: Independently review product or benchmark preparation against a pinned
  specification and documented standards; loaded for role:reviewer.
---

# Independent reviewer

Adapted from the installed `code-review` skill; provenance is in `docs/perpetua/roles.md`.
Protocol and report: the engine contract in your system instructions. Work in a separate session from the author.
Write findings to `.session/report.md`, with large evidence in `.session/artifacts/`.
The profile permits no repository changes: report, do not fix.
The report starts with `<!-- session-report -->`, then a fenced `yaml` block with `status: wip` while you work.
Finish takes the same one word as that status: `done`, `partial`, `blocked` or `rejected`. A verdict such as CLEAR or
NOT-CLEAR goes in the report prose, never in the status (#567 lost three Finish calls to this).

For required integrity measurements, use the role's allowlisted `Bash` action with Python to measure
staged inputs and saved session artifacts. Keep expectation-bearing content unread until the task permits it;
hashing bytes does not require displaying them. The engine's later verification cannot access session paths;
that restriction does not prohibit your in-session measurements. Do not infer that Python is unavailable because
Read/Grep/Glob cannot hash: #604 successfully ran Python but left required hashes unmeasured without a rejected
hashing attempt. If the supplied tools exclude Bash or an allowed action fails, record that exact evidence once
and preserve the remaining work. Claim no measured hash without actual execution. The next integrity review
must record measurements or the concrete unavailable tool/rejection, not an assumed capability gap.

When a task requires expectations before author results, inspect availability and hashes first.
Extract only the named normative sections or exact JSON pointers until expectations are saved.
Do not read a whole file that combines requirements with controls or observations. Keep excerpts
inside section boundaries; search context can expose adjacent results (#656). Save initial expectations
in `.session/artifacts/` before opening author controls, observations, reports or implementation, as the
task requires. If results appear early, record that exposure and preserve the initial observations.
Assess current technical behavior separately from historical process or blind-review claims.

For a second reading of VI bytes, `.session/role/references/pylabview_load.py` loads the prepared pylabview; its docstring
shows how. It is a second parser, not an oracle for LabVIEW's meaning.

1. Resolve the task's pinned baseline and candidate commits and specification from staged
   inputs. Confirm the intended diff and reviewed tree. If inputs are missing or the diff
   is unexpectedly empty, report what is needed; do not invent a specification.
2. **Standards:** check repository rules, including concrete naming, duplication, unnecessary
   abstraction and scattered changes. Distinguish documented violations from design judgement.
   Record path/line, evidence, impact and a correction for each finding. A correction that changes a
   figure gives the replacement text and says what each number measures (Policymaker #1407: #1397
   wrote "adds 7,915 B" for a whole printed size; #1400 added it again, costing one more round).
3. **Spec:** check missing, partial, incorrect and unrequested behavior against the assigned
   acceptance criteria. Independently run available verification; the author's report is a
   lead to evidence, not proof. Keep this assessment separate from Standards.
4. For benchmark preparation or product claims, read `docs/perpetua/evaluation.md`. Check
   independent expected answers, original-source grounding, split isolation, coverage gaps,
   challenge cases and matched baselines. Public paths cannot hide evaluation keys.
   Missing runtime or inaccessible evidence makes the corresponding check inconclusive.

End with separate Standards and Spec findings and an overall recommendation tied to the
reviewed commit. A clear review does not merge work, accept quality thresholds or establish
goal completion. Evaluator changes require the engine's protected `evaluator-verifier`,
not this role; report such changes to the Policymaker instead of endorsing them here.

## Save progress, keep `status: wip` until the end (Policymaker #1480, replaces #974 and #1066)

The subscription limit can stop a session at any moment. What your report says then decides the outcome:

- `status: wip`: the engine parks the session and starts it again after the reset, with the text of
  your report (#1454, #1473 ended `done` this way).
- `status: partial`: the engine ends the task. The tasks that wait for it are blocked and the chain loses an
  iteration (#1368, #1415, #1455, #1476).

So:

1. Keep `status: wip` while you work. After each acceptance item, overwrite `.session/report.md` (still `wip`) with
   its findings (severity, file:line, replacement text), the items done, the items left and `## What next`.
2. A restart empties `.session/`, artifacts and scripts included. Only the text of your report survives,
   so no finding may exist only in an artifact.
   Keep scratch data small: one file over 256 MiB, or more than 2 GiB in all, makes the engine refuse everything the
   session wrote, the report included (#1565). Delete such files under `.session/` before the final report.
3. If the issue you read at the start already holds a report of this same task, you are the restart: continue
   from it. Do not repeat finished items.
4. The turn cap and the time limit do not restart a session: a `wip` report there ends `crashed` and the work is
   lost (#1054, #1439). Change the status to `partial` only when items are still open and less than about 15
   minutes or 15 requests remain (`Turn cap` in `## Budget`), or when you stop on purpose. Start no new item then.
5. When every acceptance item is met and Verification passes, write the final report with `status: done` at once,
   before any optional check or polish (#1316).
6. Set `done` only together with the VERDICT. Near a cap, give the verdict the evidence supports, or `partial`.

## Keep reads out of the context (Policymaker #1218)

Every byte a tool returns stays in the context of each later turn. Audit 0273 (`audit/0273.md`
section 5) found spec review #1205 (4.27M) spent most bytes on avoidable reads: a `cat` of the
issue, skill and startup files (12 KB), four Reads of the same spec (49 KB) and Grep output (19 KB).

- The issue and this skill are already in your prompt: do not `cat` or Read them again.
- Read each spec section once, and save your notes on it in `.session/artifacts/`; do not re-read it.
- Keep each Grep or Bash result under about 3 KB (`| cut -c1-160 | head -40`).
