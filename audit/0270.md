# Audit 0270: what filled the context of implementation #1196 (8.03M cache_read)

Scripts, run with `python3 -B`, unchanged: `audit/metrics/context_growth.py` (tool results) and
`audit/metrics/traffic_causes.py` (results plus tool inputs, token-turns = bytes/4 x later turns). A turn is one distinct assistant
message id. Rerun both on the three stream dirs to reproduce.
Streams: #1196 `stream-0269-1196-16616538552`, #1197 `stream-0269-1197-16616868786`, control #1181 `stream-0265-1181-16494689396`.

## 1. Tables (same form as audit 0268 section 1)

| session | turns (stream) | sum of per-turn context | peak ctx tokens | tool calls | result bytes | Read | Bash | other |
|---|---|---|---|---|---|---|---|---|
| #1196 impl (0269) | 66 | 8.22M | 190,571 | 85 | 202,760 | 136,076 (67.1%, 19) | 63,231 (31.2%, 46) | Write 1,662, Edit 1,155, Grep 636 |
| #1197 review (0269) | 44 | 3.29M | 131,395 | 55 | 201,994 | 133,045 (65.9%, 8) | 59,175 (29.3%, 30) | Grep 8,137, Write 1,313, Edit 324 |
| #1181 impl, control (0265) | 49 | 4.56M | 149,239 | 53 | 182,661 | 62,519 (34.2%, 5) | 118,761 (65.0%, 40) | Write 1,137, Edit 244 |

| session | Write inputs | Bash inputs | Edit inputs | result bytes | traffic bytes (in+out) |
|---|---|---|---|---|---|
| #1196 | 98,296 (code+tests 83,367 + scripts 14,929) | 35,519 | 4,922 | 202,760 | 342,708 |
| #1197 | 22,933 (13,585 + 9,348) | 7,806 | 256 | 201,994 | 233,921 |
| #1181 | 56,667 (tests 51,676 + scripts 4,991) | 37,357 | 4,891 | 182,661 | 281,040 |

Record vs stream: the record says #1196 had 86 turns at 93,421/turn = 8.03M; the stream has 66 distinct message ids and a summed
context of 8.22M (cache read + creation + input). The exports do not explain the 20-turn difference; this audit uses the stream for
every per-turn figure. Turn 1 holds 10.7k tokens, so 0.71M of the 8.22M is base (10.7k x 66).

## 2. Top causes of context growth in #1196 (traffic 342,708 B = 3.67M token-turns at 4 B/token, 45% of 8.22M)

| # | cause | bytes | share of traffic | token-turns | kind |
|---|---|---|---|---|---|
| 1 | Reads of the spec `0266-reading-slice8-spec.md`: t3 (1-100) 19,331, t4 (101-193) 23,984, t5 (194-343) 6,634, t16 (610-752) 6,995, t43 (343-452) 5,032 | 61,976 | 18.1% | 0.89M | Reads (spec) |
| 2 | Reads of src and tests (24 Reads): cli.py 14,879 (t7, lines 260-499), rsrcread.py 7,157 (t9), xmlread/family/xmloutline (t9-10), tests/rsrc_support.py three ranges about 15.7k (t18) | 63,939 | 18.7% | 0.88M | Reads (src/tests) |
| 3 | Typed Write inputs of new code and tests (10 Writes): refindex.py 14,796 (t13), refs_support.py (t32), test_read_refs_cases.py 21,774 (t35), test_read_refs_refusals.py 25,452 (t40), test_read_refs_corpus.py (t44) | 83,367 | 24.3% | 0.68M | typed Write inputs |
| 4 | Bash file excerpts (26 calls): `cat .session/inputs/1193-findings.md` 6,218 (t5), `grep -n "^def"` listing 6,273 (t8), `sed -n` on cli.md and tests | 54,668 | 16.0% | 0.57M | Bash output |

Ranked by token-turns. Causes 1 and 2 are Reads: 125.9 KB, 36.8% of bytes, 1.77M token-turns. Not causes: test-run output
(Bash script/other 8,563 B in 20 calls, 0.06M; every suite run is piped through `tail -N`) and Edit (6 KB). The two ~85 s suite runs cost
wall time, not context. The turn count acts as the multiplier: the code and test Writes at t13-t44 stay in context for 22-53
later turns, and context grows 2.7k tokens per turn on average (10.7k to 190.6k).
#1196 vs control #1181: +17 turns, +61,668 B traffic (Write inputs +41.6k, Reads +73.6k, Bash excerpts -62k). The control read the spec
once (50 KB, t4-t5) and used `sed` excerpts of tests; #1196 read the spec by range too, and added 64 KB of src/test Reads and 27k more typed tests.

## 3. Does the skill or `## Budget` forbid it, and was it followed?

Budget (`.session/history/sessions/1196/task.md:39-44`): spec lines 1-193 once, appendix by range only when writing the matching code;
src and `tests/rsrc_support.py` by Grep and line ranges; no large test or corpus files whole; short output; write early. Skill
`execution/roles/implementation/SKILL.md:49-63` as cited by the order.

- **Cause 1 (spec): allowed and followed.** Lines 1-193 read once in two Reads (t3 offset 1 limit 100; t4 offset 101 limit 93). The 43,315 B
  are the cost (225 B per line); the Budget permits them. Appendix ranges 194-343 (t5), 610-752 (t16), 343-452 (t43) are by range.
  One near-miss: t5 read the appendix 194-343 (6,634 B, 0.10M) before any code was written, contrary to "only when writing the matching code".
- **Cause 2 (src/tests Reads): allowed (line ranges) and followed**: all Reads carry offset/limit except t1 issue/SKILL. The ranges are wide:
  cli.py 240 lines in one Read (t7), three rsrc_support.py ranges in one turn (t18). "Line range" has no byte cap, and the Budget does not require
  Grep first. The `grep -n "^def"` listing of xmlread/rsrcread/family (t8, 6,273 B) is followed by Reads of the same files (t9-t10).
- **Cause 3 (typed code and tests): not forbidden; the Budget says write early, and the session did** (first Write t13, tests t32-t44). No file was
  typed twice; fixes used Edit or `python3 -` heredocs. 57 tests are about 62 KB typed; no rule removes that.
- **Cause 4 (Bash excerpts): allowed**; `cat .session/inputs/1193-findings.md | head -80` (t5) is the staged input the Budget names.
- Violation found: none in the letter. The 8M is what the Budget allows: a slice with a 193-line spec, 3 new test files and 11 changed files needs about 340 KB of traffic in one context.

## 4. Split estimate: two sequential implementation sessions

Method: per-turn context of #1196 from the stream. Session A = turns 1..N unchanged. Session B = turns N+1..66 with each turn's context
lowered so that B starts at S tokens and keeps the measured per-turn growth. S = 35k means the 10.7k base plus a refreshed issue and spec
section; S = 50k adds a re-read of the new files and about 20 KB of spec. This is a model, not a measured split run.

| split after turn | what A holds | A | B (S=35k / 50k) | A+B | saving vs 8.22M |
|---|---|---|---|---|---|
| 14 | code only | 0.66M | 5.03M / 5.81M | 5.68M / 6.46M | 2.54M / 1.76M |
| 31 | code + member/compare edits + helper | 2.42M | 2.79M / 3.31M | 5.21M / 5.74M | 3.01M / 2.49M |
| 34 | + refs_support.py | 2.80M | 2.42M / 2.90M | 5.22M / 5.70M | 3.00M / 2.52M |
| 42 | code + cases + refusals tests | 3.95M | 1.32M / 1.68M | 5.27M / 5.63M | 2.95M / 2.59M |

Splitting saves more than 1M in every case: 2.5-3.0M when cut after the code and the first tests (turns 31-42). Peak context of part B
falls to 97-119k tokens (A peaks 112-158k); each part is about 2.6-2.8M with the cut at turn 31-34. Costs not in the model: a second
startup, one extra handoff, and handoff quality (unmeasured).

## 5. Proposals (at most 2)

1. **Orchestrator slice chain: two implementation tasks per slice, cut after the code and the first test group.** Task A: code + case/refusal tests
   (turns 1-about 34 here); task B: corpus tests, cli.md and full-suite runs, starting from A's branch with the issue sections and A's report
   as handoff. Expected: 2.5-3.0M less cache_read for a slice like #1196 (8.22M to 5.2-5.7M total).
2. **Implementation skill: Grep or header first, one range per file, at most about 8 KB per Read; no appendix range before the matching code is being written.**
   Measured: cli.py t7 14,879 B to about 5k (0.15M), t5 appendix 6,634 B deferred (0.06M), the t8 listing then t9-t10 Reads of the same files about 6k (0.09M).
   Expected about 0.3M: small; proposal 1 is the lever.

## 6. #1197 (reviewer, stream 3.29M, record 3.17M)

Whole-file Reads caused the extra cost: refindex.py 16,012 B (t11), test_read_refs_cases.py 23,010 (t27), refs_support.py 10,593 (t25),
test_read_refs_refusals.py 17,731 + 9,276 (t29-30), test_read_refs_corpus.py 10,924 (t31) = 87.5 KB of 233,921 B traffic (37%), plus a
43,316 B spec read of lines 1-193. No long output: the largest Bash result is 13,661 B (`git diff` of cli.md, t16).

## 7. Unavailable inputs and what could not be measured

All five exports in `.session/exports/manifest.json` were `downloaded`; none was unavailable. Not measurable: the record/stream turn
mismatch for #1196 (86 vs 66); assistant thinking and text (the streams hold none, so the 55% of context that is not tool traffic
is not split between density and output); the real outcome and quality of a split (section 4 is a model); the full #1196 task body beyond
the `## Budget` read from `.session/history/sessions/1196/task.md`.
