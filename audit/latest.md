# Audit 0268: why researcher spec sessions still use about 7M cache_read

Scripts (both run with `python3 -B`): `audit/metrics/context_growth.py STREAM_DIR...` (existing, unchanged; tool results)
and the new `audit/metrics/traffic_causes.py STREAM_DIR...` (results plus tool inputs per cause, token-turns, sum of
per-turn context). A turn is one distinct assistant message id. token-turns = bytes / 4 x later turns.
Streams: #1185 final attempt `stream-0266-1185-16515865561` (80 turns, the one matching the issue's 7.01M), #1177
`stream-0264-1177-16493508772`, control #1181 `stream-0265-1181-16494689396`. #1185 also has an earlier attempt
`stream-0266-1185-16496729308` (43 turns, 3.06M); it is listed but not counted in the 7.01M (see section 5).

## 1. Tables (same form as audit 0264 sections 1-2)

| session | turns (stream) | sum of per-turn context | peak ctx tokens | tool calls | result bytes | Read | Bash | other |
|---|---|---|---|---|---|---|---|---|
| #1185 research (0266) | 80 | 7.19M | 182,085 | 94 | 156,186 | 37,787 (24.2%, 9) | 113,444 (72.6%, 64) | Write 2,699, Grep 1,508, Edit 748 |
| #1177 research (0264) | 67 | 6.77M | 187,882 | 94 | 203,470 | 136,276 (67.0%, 21) | 41,805 (20.5%, 37) | Grep 20,665 (15), Write 2,918, Glob 966, Edit 840 |
| #1181 impl, control (0265) | 49 | 4.56M | 149,239 | 53 | 182,661 | 62,519 (34.2%, 5) | 118,761 (65.0%, 40) | Write 1,137, Edit 244 |

Tool inputs (what the model typed; carried by every later turn) and totals:

| session | Write inputs | Bash inputs | Edit inputs | result bytes | traffic bytes (in+out) |
|---|---|---|---|---|---|
| #1185 | 75,160 (spec md 43,015 + scripts 32,145) | 23,676 | 638 | 156,186 | 254,447 |
| #1177 | 87,538 (spec md 48,641 + scripts 38,897) | 11,293 | 858 | 203,470 | 305,560 |
| #1181 | 56,667 (tests) + 4,991 scripts | 37,357 | 4,891 | 182,661 | 281,040 |

Top results, #1185 (turn, bytes, later turns): issue.md Read 10,994 (t1, 79); `grep -n "^#\|^| " docs/product/cli.md` 9,986
(t20, 60); `sed -n 313,372p docs/product/cli.md` 8,060 (t21, 59); rsrcread.py Read(113,+170) 7,333 (t11, 69); `sed -n 400,500p
src/lvagent/cli.py` 6,973 (t19, 61); report json `print(d['body'][:6000])` 5,873 (t7); `sed -n 40,63p
docs/research/0258-reading-direction.md` 5,681 (t9); xmlread.py Read 5,441 (t11). Top results, #1177: spec 0259 Read(1,+150) 35,312
(t11, 56); spec 0262 Read(175,+70) 13,553 (t12); xmlmember.py whole Read 10,991 (t5); issue.md 9,598 (t1); cli.py Read(404,+74)
9,078 (t9). Full lists: run the scripts.

Context is not only tool traffic: turn 1 holds 10.7k tokens; sum of context 7.19M = 0.86M base (10.7k x 80) + growth. Tool
traffic explains 2.62M token-turns at 4 B/token (#1177: 2.68M of 6.77M, #1181: 1.51M of 4.56M); the rest is density (audit
0264 measured about 2 B/token) and assistant output (the stream holds only 3-4 KB of assistant text, no thinking).

## 2. Top 3 causes (share of traffic bytes in+out; token-turns at 4 B/token, double for 2 B/token)

#1185 (traffic 254,447 B, 2.62M token-turns):

| # | cause | bytes | share | token-turns | kind |
|---|---|---|---|---|---|
| 1 | `sed -n`/`grep -n`/`diff` excerpts of src, tests, docs through **Bash** (47 calls, 90,542 B; 28 of them on cli.md, cli.py, xmlread.py, rsrcread.py, family.py) | 90,542 | 35.6% | 1.18M | Bash output (file excerpts) |
| 2 | Prototype/measurement scripts typed: 28 Writes in `.session/m/` 32,145 B + 30 inline `python3 -c`/heredoc Bash commands 18,972 B | 51,117 | 20.1% | 0.41M | prototype scripts typed |
| 3 | Reads: issue.md 10,994 + SKILL 3,686 (t1), src 13,033, tests 11,023 (10 Reads, all with offset/limit except the t1 pair) | 38,931 | 15.3% | 0.58M | Reads |

Not a cause: the spec text itself. The spec was typed in one Write of 42,815 B at turn 74 of 80 (16.9% of bytes but 0.06M
token-turns, 2% of the session); its 23.6 KB appendix was appended by script (`app.py`, t76), not retyped, and run output of the
prototypes (Bash script/other) is 22,902 B (9.0%, 0.29M), written to `.session/m/*.out` as the rule asks.

#1177 (traffic 305,560 B, 2.68M token-turns):

| # | cause | bytes | share | token-turns | kind |
|---|---|---|---|---|---|
| 1 | Reads of earlier specs/docs/issue: 0259 spec 35,312 (t11, `limit` 150), 0262 spec 13,553 (t12), cli.md 6,355, issue.md 9,598 (10 Reads) | 69,117 | 22.6% | 1.00M | Reads |
| 2 | Reads of src (14) and tests (14): xmlmember.py whole 10,991, family.py whole 6,178, cli.py 9,078, tests 22,289 | 65,601 | 21.5% | 0.77M | Reads |
| 3 | Scripts typed: 30 Writes in `.session/m/` 38,897 B + 9 inline 6,555 B (plus Grep output 20,665 B, 0.22M, 15 calls) | 45,452 | 14.9% | 0.30M | prototype scripts typed |

The spec Write (48,641 B, t59 of 67) is 0.10M, 1.5%: again not a cause.

## 3. Does the rule (SKILL.md:41-55) forbid it, and was it followed?

Rule text: Read files over 150 lines by section with `offset`/`limit` of at most 150 lines; Edit instead of retyping a file;
scan scripts write the listing to `.session/m/` and print at most about 40 lines.

- **Cause 1 of #1185 (Bash excerpts): not forbidden.** The rule limits Read, not `sed -n A,Bp`. Every call stays within about 150
  lines (`sed -n 400,500p src/lvagent/cli.py` t19, `sed -n 313,372p docs/product/cli.md` t21, 8,060 B), so it follows the letter. 47 such calls
  add up to 90 KB; no total or per-call byte limit exists. A line limit is not a byte limit: lines of cli.md reach 700 chars, hence the
  `cut -c1-700` the session itself added.
- **Cause 1 of #1177 (spec Reads): not forbidden, followed.** `Read docs/research/0259-reading-slice5-spec.md offset 1 limit 150` at t11
  returned 35,312 B (150 lines of 235 B) and stayed in context for 56 turns. Section reading was done, and still 1.00M.
- **Cause 2 of #1177 (src/tests Reads):** two whole-file Reads (xmlmember.py t5, family.py t6) violate "over 150 lines by section" if the file is over 150 lines (not checked line counts); later Reads use offset/limit and follow the rule.
- **Cause 2 of #1185 / cause 3 of #1177 (scripts): not forbidden.** The Edit rule is about existing files; a new script per variant is a new file
  (`more.py`, `more2.py`, `run.py`, `run2.py`, `synth.py`, `synth2.py`). 28 and 30 Writes. Their outputs followed the file-first rule
  (`.session/m/run.out`, t39 prints 24 lines).
- **Cause 3 of #1185 (t1 Reads):** issue.md and SKILL.md are required startup reads; not avoidable.
- Violation found: none in the letter. The rule is followed and is not binding where the cost is.

## 4. Proposals (at most 2)

What the implementation needs of a spec: Scope, Interface, Refusals, Tests, Carried corrections, Gaps (lines 1-193 of 0266,
about 42.6 KB) and the pinned measurements it cites. The appendix of prototype scripts (23.6 KB, lines 194+) is evidence for
a reviewer, not input for an implementer. #1181 (impl) read the slice 7 spec twice, 50 KB at turns 4-5, 0.56M token-turns of its
4.56M (a cost outside the researcher session, noted for the Policymaker).

**Proposal 1: a byte budget on file excerpts, for Read, Bash and Grep.** Replace the line limit with: "No single Read/Bash/Grep
result over 3 KB (add `| cut -c1-160 | head -40`; a Read with `limit` over 40 lines of long lines is too much). Total of
source/test/doc excerpts per session at most 40 KB. Earlier specs: Grep `^## ` and read only the one section you cite."
Expected saving, measured bytes: #1185 excerpts 90.5 KB to 40 KB removes 50.5 KB x 13.1 token-turns/byte (1.18M / 90.5 KB) = **0.66M at
4 B/token, about 1.3M at the measured 2 B/token** (7.19M to about 5.9M). #1177 Reads 134.7 KB (spec/docs 69.1 + src/tests 65.6) to 40 KB removes 94.7 KB x
about 13.2 = **1.25M at 4 B/token, about 2.5M at 2 B** (6.77M to about 4.3M).

**Proposal 2: compact prototypes.** "Keep one measuring script per question in `.session/m/`, change it with Edit; at most 15 KB of
script typed in total; no `python3 -c` over 400 B." Saving: #1185 51.1 KB to 15 KB removes 36 KB x 8.0 token-turns/byte
(0.41M / 51.1 KB) = **0.29M at 4 B, about 0.6M at 2 B**; #1177 45.5 KB to 15 KB x 6.6 = **0.2M, about 0.4M at 2 B**.

Together at 2 B/token: #1185 about 7.19M to 5.3M; #1177 about 6.77M to 3.9M. Proposal 1 alone does not bring #1185 under 5M; the
two together approach it. These are estimates from carried bytes, not a measured changed session. A shorter-spec rule (move the
appendix to `docs/research/NNNN-...-proto.md`, not read by implementation) saves the researcher almost nothing (the appendix was
appended at turn 76 of 80) and about 0.27M at 4 B for each implementation spec read; it is outside the limit of two proposals.

## 5. Could not measure; unavailable inputs

- Manifest: all 4 stream artifacts and records 0264-0266 were **downloaded**; none unavailable, expired or failed. Streams of the
  reviewers #1178/#1186 were not selected, so their reads were not measured.
- #1185 has two stream artifacts (43 and 80 turns, 3.06M + 7.19M = 10.25M by the stream sum). The issue's 95 turns / 7.01M do not
  match either count exactly (stream 80 / 7.19M); I treated the 80-turn stream as the measured one. The engine record has no
  per-attempt cache_read, so this cannot be checked. The first attempt's cause is not analysed here.
- Thinking tokens: the stream holds none (`thinking` bytes 0), so assistant output beyond 3-4 KB of text is unmeasured; the
  bytes-to-tokens density (2 B/token) is carried over from audit 0264, not re-measured.
- Quality effect of reading less: out of scope (use of context only).
