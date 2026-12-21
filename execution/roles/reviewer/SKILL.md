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

## Save progress in the report (Policymaker #1066)

The turn cap ends a session without warning. A report with `status: wip` at the cap ends `crashed`
and gives no verdict (#1062: 50/50 turns, two artifacts saved, no verdict). As soon as you save the
first artifact, overwrite `.session/report.md` with `status: partial`, the findings so far (severity,
file:line), the checks left and `## What next`. Update it after each check. Change the status to
`done` and add the VERDICT only at the end. When about 10 turns remain of the `Turn cap` in `## Budget`,
start no new check: finish the report with the verdict the evidence supports, or `partial`.

## Keep reads out of the context (Policymaker #1218)

Every byte a tool returns stays in the context of each later turn. Audit 0273 (`audit/0273.md`
section 5) found spec review #1205 (4.27M) spent most bytes on avoidable reads: a `cat` of the
issue, skill and startup files (12 KB), four Reads of the same spec (49 KB) and Grep output (19 KB).

- The issue and this skill are already in your prompt: do not `cat` or Read them again.
- Read each spec section once, and save your notes on it in `.session/artifacts/`; do not re-read it.
- Keep each Grep or Bash result under about 3 KB (`| cut -c1-160 | head -40`).
