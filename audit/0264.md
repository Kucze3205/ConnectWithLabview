# Audit 0264: what fills the context of #1171 and #1167

Script: `audit/metrics/context_growth.py STREAM_DIR...` (reruns every table below; it counts a turn as one distinct
assistant message id). Streams staged: all three; records 0261-0263 staged. Nothing was unavailable.

## 1. Numbers (tool results = bytes returned to the model)

| session | turns (stream) | peak ctx tokens | tool calls | result bytes | Read | Bash | other |
|---|---|---|---|---|---|---|---|
| #1171 impl (0263) | 64 | 227,256 | 83 | 235,457 | 198,535 (84.3%, 13 calls) | 33,859 (14.4%, 54) | Write 2,422, Edit 641 |
| #1167 research (0262) | 66 | 215,633 | 108 | 184,981 | 103,915 (56.2%, 8) | 59,802 (32.3%, 51) | Glob 11,545, Write 4,356, Edit 3,975, Grep 1,388 |
| #1162 impl (0261) | 40 | 156,050 | 50 | 181,002 | 138,421 (76.5%, 12) | 41,143 (22.7%, 30) | Write 1,438 |

Note: the stream shows 64/66/40 distinct API turns, the issue says 84/109/51 (the engine record counts differently); sum of
per-turn context in the stream is 9.83M / 8.01M / 4.24M, matching the issue's cache_read, so the per-turn growth is right.

**Tool results are not the whole context.** Tool-call *inputs* (what the model writes) are also carried by every later turn:

| session | input bytes: Write | Bash | Edit | result bytes | text |
|---|---|---|---|---|---|
| #1171 | 98,894 | 85,044 | 1,935 | 235,457 | 2,427 |
| #1167 | 106,243 | 26,000 | 8,525 | 184,981 | 3,521 |
| #1162 | 82,793 | 24,798 | 0 | 181,002 | 2,119 |

Of #1171's 422,704 bytes of tool traffic: Read results 47%, Write inputs 23%, Bash inputs 20%, Bash results 8%.
Measured density is about 2 bytes/token, not 4 (the 59,483-byte spec Read raised context by 29,825 tokens at turn 3), because Read
adds line numbers and code/spec text tokenizes densely. Savings below use the task's 4 B/token (a lower bound; double it for the
measured density). Base context is 10.7k tokens at turn 1.

Context growth of #1171 (tokens per turn): turn 3 +29.8k (spec), turns 4-10 +58k (7 whole-file Reads of src/tests), turns 30-44
+~50k (Bash heredoc 19k bytes, Write 19k/30k/14k/16k bytes). 227k reached at turn 64.

## 2. Top 15 results, #1171 (full lists for all sessions: run the script)

spec 0262 59,483 (turn 2); test_read_rsrc_cases.py 23,574; read_support.py 22,151; test_read_rsrc_cli.py 15,912; rsrc_support.py 14,336;
cli.py 13,009 (+3,057 re-read); rsrcread.py 11,925; test_read_rsrc_refusals.py 10,626; evaluation.md 7,834; issue.md 7,266; xmlread.py 5,849;
one 5,432-byte grep. Repeated reads of the same target are only 3,057 bytes (1.3%): re-reading is not a cause.

## 3. Top 3 causes in #1171 (share of 235,457 result bytes; "carried" = bytes/4 x later turns)

| # | cause | bytes | share | carried token-turns | #1160 rule |
|---|---|---|---|---|---|
| 1 | Whole-file Read of 5 test/support files (turns 6-8, never trimmed) | 86,599 | 36.8% | 1.23M | **Not covered.** #1160 speaks of "test and scan output" printed by commands, not Read of files. No violation of the text. |
| 2 | Whole-file Read of the 59 KB spec at turn 2 (the task names it, so it is read first and fully) | 59,483 | 25.3% | 0.92M | **Not covered.** Same reason. |
| 3 | Whole-file Read of src files (rsrcread.py, cli.py, xmlread.py) | 33,771 | 14.3% | 0.51M | **Not covered.** |

Together 76.4% of result bytes. Bash output (the thing #1160 targets) is 14.4% and mostly small: rule followed; the largest is a
5.4 KB grep. Beyond results, **cause 4 (not a result)**: Write/Bash-heredoc inputs of 184 KB (Write 98.9 KB = 0.75M token-turns, Bash
heredoc scripts 85 KB = 0.63M): complete test files and rewrite scripts were typed into the context in full. #1160 does not cover it.

#1167 (researcher): spec 0259 Read 53,921 (+8,444 re-read) = 1.09M token-turns; Bash results 59.8 KB = 0.65M; Glob `*` 11 KB;
Write inputs 106 KB = 0.45M. #1162 control shows the same pattern at 40 turns (spec 53.9 KB read whole at turn 2).

## 4. Proposed rule (one, for both skills), with expected saving

The existing #1160 rule is about printed command output; the dominant growth is Read results and Write inputs, which it does not
mention. Proposal: replace/extend it with
"A Read of a file over 150 lines is a cost carried by every later turn. Read the spec (and any file over 8 KB) by section: Grep
for the headings/anchors, then Read with `offset`/`limit` of at most 150 lines; read a test or support file only for the function
you edit. Never Read a whole test file to add a test: Grep `def test_|^class ` and read the neighbouring 40 lines. Write new
large files in parts of at most 6 KB, not one 20-30 KB Write; never retype a file through a Bash heredoc (use Edit)."

Expected saving at 4 B/token, #1171-sized session, assuming 70% of cause-1/2/3 bytes are not read (the sections used are about 30%):
- cause 1: 0.7 x 1.23M = 0.86M; cause 2: 0.7 x 0.92M = 0.65M; cause 3: 0.7 x 0.51M = 0.36M; sum about **1.9M** token-turns.
- Heredoc/Write inputs: halving them (Edit instead of full retype) saves about 0.7M.
- Total about 2.6M at 4 B/token, about **5M at the measured 2 B/token**, i.e. 9.6M -> about 4.6M, the range of #1162 (4.09M).
This is an estimate from carried bytes, not a measurement of a changed session; the 70% share assumption is mine.

## 5. Could not measure

- Nothing was missing from the manifest. Not measured: true tokens per byte per tool (2 B/token inferred from one jump only), the
  engine's turn count (84/109/51 vs 64/66/40 in the stream), thinking tokens (the stream holds none), and any quality effect of
  reading less (out of scope: use of context only).
