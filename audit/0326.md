# Audit 0326: why measuring #1491 used 8.0M cache_read

Scripts run unchanged with `python3 -B`: `context_growth.py`, `traffic_causes.py`, `budget_check.py` (none failed, no new script file). Per-turn and per-phase sums came from inline `python3 -B -c` queries importing the first two. Turn = distinct assistant message id; token-turns = bytes/4 x later turns.

**Answer.** #1491 took 87 turns against 45, at 92k average context against 78k. About 3.3M of the 4.5M stream difference is the extra turns, 1.25M the fuller context. It answered more: a label defect (2.54M, #1482 had nothing like it) and a list of every test the change breaks (1.73M). Context reached 168k and was auto-compacted after turn 83.

## 1. Table (form of 0285 section 1)

| session | record turns / cache_read / per turn | stream turns | sum ctx | peak ctx | tool calls | result bytes | Read | Bash | other |
|---|---|---|---|---|---|---|---|---|---|
| #1482 measure 25 | 110 / 3,377,537 / 30,704 | 45 | 3.51M | 129,433 | 109 | 101,666 | 45,036 (44%, 22) | 34,532 (34%, 39) | Grep 16,077, Write 3,613, Edit 2,408 |
| #1491 measure 26 | 142 / 8,021,696 / 56,490 | 87 | 8.03M | 165,858 | 140 | 156,452 | 56,759 (36%, 25) | 74,465 (48%, 68) | Grep 21,171, Write 2,877, Edit 1,180 |
| #1492 spec 26 | 95 / 4,721,197 / 49,696 | 52 | 4.86M | 158,913 | 94 | 118,809 | 39,978 (34%, 15) | 60,588 (51%, 50) | Grep 15,055, Edit 1,913, Write 1,275 |

## 2. #1491 by acceptance item

"Own" = context summed over the item's turns (adds to 8.03M). "Tool tt" = token-turns of its tool inputs and results.

| item | turns | own | tool bytes | tool tt |
|---|---|---|---|---|
| setup | t1-3 | 0.07M | 16,849 | 0.36M |
| layout (source, pylabview check, section) | t4-26, t37 | 1.28M | 87,324 | 1.57M |
| coverage | t27-36 | 0.83M | 16,988 | 0.24M |
| label defect: count / patched-copy tests / fixtures and tag | t38-43 / t44-51 / t52-61 | 0.58 / 0.84 / 1.12 = 2.54M | 33,999 | 0.34M |
| choice (part of t69 is under cost) | t62-63 | 0.24M | 4,082 | 0.03M |
| cost | t64-70 | 0.89M | 16,981 | 0.09M |
| test values | t71-72 | 0.28M | 7,361 | 0.03M |
| design facts, carried test edits | t73-83 | 1.73M | 34,684 | 0.09M |
| after compaction, wrap-up | t84-87 | 0.16M | 16,959 | 0.01M |

## 3. Top 3 causes of the difference from #1482

The two measures rank differently: early reads cost by being carried (tool tt), late work costs by running at 90-165k (own).

| cause | #1491 | #1482 | difference |
|---|---|---|---|
| A. Label defect, a second question (t38-61, 24 turns) | own 2.54M, 34.0 KB | none | **+2.5M own** (+0.34M tool tt) |
| B. Layout reading of two descriptor types, carried to the end (t4-26, t37) | tool tt 1.57M, 87 KB | t4-23: 0.68M, 83 KB | **+0.9M tool tt** (own +0.2M) |
| C. Broken-test census and limit texts (t73-83) | own 1.73M, 34.7 KB | t36-41: 0.68M, 20.6 KB | **+1.0M own** |

- A: the reader change was tried on a copied tree and tests run (t44-51), then fixtures and the partID tag were traced (t52-60).
- B: largest results are t8 5,053 and 3,324 B, t14 4,291 B (pylabview parsers), t27 3,594 B and t15 3,557 B (`src`). Loading pylabview failed repeatedly at t17-21 (script shadowing a module, PIL, image creation).
- C: a second patched copy with the new keys (t74-76, `fails.py` output 3,408 B), then greps for doc and limit texts (t77-83).

## 4. What #1492 looked up again

#1492 read the measurements file once (t3, 12,940 B). No corpus file bytes were looked up.

| what | turns | result bytes | own | could the measurements file have given it? |
|---|---|---|---|---|
| `heapvalues.py`, `typelist.py`, `heapgraph.py` at Design facts lines | t4-6 | 24,416 | 0.12M | No: line numbers were given; the code must be read |
| `heapgraph.py` part/label, size constants, `rsrcread.py` limits | t7, t21, t28 | 5,153 | 0.21M | Yes: the constants and their values |
| Exact text of carried test lines: `test_read_` connector_pane, diagram_graph, heap_constants, heap_typedef, heap_types, type_list files | t8-11, t13-17, t25, t31, t33-34 | 27,551 | 0.94M | Partly: only `file:line` was given, not the text |
| Fixture builders and second method: `heap_support.py`, `def` lists of test files, own `check.py` (enum/class payload builders and decoder) | t12, t18-20, t29, t37-38, t42-43 | 14,452 | 0.91M | Yes for builder names and synthetic payloads |
| `docs/product/cli.md` lines and grep for limit/"not decoded" texts | t22-24, t32, t35, t40, t45-47 | 13,742 | 1.04M | Line numbers were given; texts were not |
| Full suite with and without LabVIEW env | t26-27 | 73 | 0.17M | Yes: counts (the implementation runs it anyway) |

"Own" includes spec writing done in those turns. An implementation session needs the source, edits the test and doc lines, and builds the fixtures. It needs the old test texts only for tests that fail.

## 5. Proposals for the measuring task (Policymaker decides)

1. **No broken-test census and no patched-copy test run in measuring.** `## Design facts` gives functions to reuse or change (file:line), modules and new test files, plus the fixture builder names; implementation finds broken tests with one suite run. Number: t73-83 1.73M (t44-51, another 0.84M, is inside proposal 2's figure). Saving: up to 1.7M per slice in measuring; the implementation pays some back (not measured).
2. **Bound one task: one layout rule, no second defect, about 45 stream turns and 130k context** (#1482: 45, 129k, 3.4M). A defect found on the way is named in the report for a later slice. "One question per slice" is already in the orchestrator skill; this adds the defect case and a size. Number: label 2.54M, 32% of the session's 8.03M. Saving: 2.5M on a slice that would carry a defect, 0 otherwise.
3. **Put the pylabview recipe in the task's Context** and ask only for the one parse method, results under 2 KB: stub PIL, mock image creation, do not name a scratch script after a module. Number: t17-21 failed loads (about 0.3M own) and B's 0.9M carried reading. Saving: an estimated 0.3-0.6M per slice.

What the file must contain for implementation: the current seven sections, with `## Files` limited as in 1, and in `## Test values` the synthetic payloads (hex) for the edge cases.

## 6. Not measured

- Record turns (142, 110, 95) exceed stream message ids (87, 45, 52); the cause is unknown.
- Thinking versus other assistant output (output tokens 86,887 vs 56,321) cannot be split.
- Token-turns ignore the compaction after t83, so earlier items are slightly overstated (4 turns).
- The turn-to-item assignment is my reading of tool descriptions; mixed turns (t37, t69) went to one item.
- The savings are estimates. No slice has yet run measure then implement, so the implementation cost is unknown.
