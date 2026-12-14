# Audit 0285: why spec #1256 used 83k cache_read per turn

Scripts run unchanged with `python3 -B`: `context_growth.py`, `traffic_causes.py`, `budget_check.py` (none failed; no new script). Streams: #1256 attempt 2 `stream-0282-1256-16709104592` (90 turns), #1256 attempt 1 `stream-0282-1256-16701462016` (17 turns), #1261 `stream-0283-1261-16711365607`. **#1247 stream is unavailable** (pruned or never uploaded, `exports/manifest.json`): only its record is used. Turn = distinct assistant message id; token-turns = bytes/4 x later turns (0270 convention, a lower bound).

## 1. Table (form of 0273 section 1)

| session | record turns / cache_read / per turn | stream turns | sum ctx (stream) | peak ctx | tool calls | result bytes | Read | Bash | other |
|---|---|---|---|---|---|---|---|---|---|
| #1256 spec, attempt 2 (0282) | 91 / 7,559,594 / 83,072 | 90 | 7.72M | 155,884 | 123 | 127,439 | 69,985 (54.9%, 31) | 30,278 (23.8%, 43) | Glob 11,308, Grep 10,235, Write 3,417, Edit 2,216 |
| #1256 attempt 1 (in no record) | - | 17 | 0.51M (cache_read 470,916) | 44,506 | 25 | 64,360 | 45,043 (70.0%, 12) | 9,748 (9) | Grep 9,569 |
| #1247 spec (0280) | 109 / 5,505,320 / 50,507 | stream unavailable | - | - | - | - | - | - | - |
| #1261 spec review, opus (0283) | 84 / 3,588,159 / 42,716 | 58 | 3.70M | 107,576 | 83 | 101,574 | 34,731 (34.2%, 2) | 47,520 (46.8%, 42) | Grep 15,035, Write 3,064, Edit 1,224 |

Record vs stream: the #1256 record cache_read equals the attempt-2 stream sum (7,559,594) exactly, so **attempt 1's 470,916 cache_read and 17 turns are in no record**. #1261: record 84 turns vs 58 message ids (same unexplained gap as 0270/0273).
Per-turn arithmetic: context starts at 10.7k and grows. #1256 average context 85.7k = 10.7k + 1.67k/turn x 45. #1247 (record only, linear-growth assumption): 50.5k over 109 turns = 0.73k/turn. So #1256's context grew about 2.3x faster per turn; its turn count (90 vs 109) is not the difference. #1261: 1.0k/turn over 58 turns.

## 2. Top 3 causes of context growth in #1256 (traffic 199,746 B; base 10.7k x 90 = 0.97M of 7.72M)

| # | cause | bytes | token-turns | evidence |
|---|---|---|---|---|
| 1 | Reads of the slice 11 spec, issue, SKILL (34 doc Reads) | 51,953 | 1.04M (13%) | slice 11 spec read whole in 5 chunks t3-t5: 3,388 + 3,738 + 2,823 + 6,422 + 6,468 = 22,839 B (0.49M); issue t1 6,394 and SKILL t1 5,131 (0.25M); `LVheap-source.txt` t15 2,975 |
| 2 | Source excerpts: Bash `sed`/`cut` (26), Read src (18), Read tests (10), Grep out (14) | 20,792 + 17,229 + 4,934 + 10,235 | 0.29M + 0.25M + 0.05M + 0.14M = 0.73M (9%) | t50 sed 4,454; t64 `cli.py` 3,099; t13 Grep `^\s*(def\|class)` 3,079; t23 2,364 |
| 3 | Glob `*` at t12 | 11,266 | 0.22M (3%), the largest single item (78 later turns) | t12 Glob `*` |

Next: typed scripts 21,320 B (0.20M, 34 Writes, m1..m14); the spec Write t82 (23,136 B) costs only 0.05M but is the biggest jump (+10.6k tokens at t83). The three causes sum to 1.99M of 7.72M. The rest is not tool traffic: tool traffic is about 50k tokens while context grew 145k, so about 95k tokens are assistant-side (thinking blocks 160 KB and tool_use inputs 93 KB in the stream JSON; #1261 has 87 KB and 62 KB). I cannot split thinking from signatures. #1256 produced 1.8 KB/turn of assistant content, #1261 1.5 KB/turn.
Differs from #1247: cannot be shown cause by cause (no stream). Causes 1 and 3 are avoidable choices (section 3). #1247 had the same Budget lines and grew 0.73k/turn, so its reads were smaller or fewer; that is inference from the record only.

## 3. #1256 Budget lines (task body in `iterations/0282.json`)

| line | followed? | evidence |
|---|---|---|
| Turn cap 90 | **No, in effect**: 90 + attempt-1 17 = 107 turns; the record counts 91 | attempt 2 stopped at t90, status partial |
| spec <= 25 KB | Yes | Write t82 23,136 B (file 23,584) |
| measurements <= 12 KB, raw output to `.session/artifacts/` | Yes | Write t74 9,540 B (file 10,420) |
| earlier specs by Grep `^## ` then one section | **No** | slice 11 spec read whole by blind offsets t3-t5 (22,839 B); no Grep `^## ` |
| no Glob `*` | **No** | t12, 11,266 B |
| do not cat the issue or SKILL | Partly: Read, not cat | t1 Read 6,394 + 5,131 B |
| source by Grep `def ` then the function | Partly | 18 src Reads with limit 14-48, but the t13 Grep returned 3,079 B |
| LVheap.py by Grep only | **No** | 8 Reads of `LVheap-source.txt` (t15, t17 x2, t27, t38, t39 ...) |
| command output short | **No** | results over 3 KB: t12 11,266; t50 4,454; t13 3,079; t64 3,099 |
| measure only what is needed, no extra sweeps | cannot tell | 14 measuring scripts m1..m14, 18,313 B typed |

## 4. The limit park

Stream `...16701462016` is attempt 1: 17 turns, context 44.5k, cache_read 470,916, last call a Read of `tests/heap_support.py` (t17, no spec written). Parked 10,777 s (about 3 h). Attempt 2 starts again at context 10,737 (same as attempt 1 t1) and repeats attempt 1's reads with the same offsets: SKILL, the 5 spec chunks, `LVheap-source.txt` off 2796, `heapread.py` off 83 (32,976 B repeated, plus the issue 6,394 B). Their token-turns in attempt 2: about 0.59M (spec 0.49M, LVheap 0.06M, heapread 0.04M) that attempt 1 had already paid. Added by the park: 17 turns, 0.47M cache_read outside the record, plus about 0.6M redone, about 1.06M (13% of 8.03M). Two-attempt total 8.03M over 107 turns is 75k per turn. Nothing carried over: the second attempt did not resume the first one's context.

## 5. Proposals (Policymaker decides)

1. **Split a spec task at the measurements file.** One task measures (cap 45, writes the measurements file, <= 12 KB); a second, fresh task writes the spec from it (cap 30). Number: #1256 turns 1-45 summed about 2.4M (per-10-turn average context 24k, 43k, 57k, 71k, 88k); turns 46-90 summed about 5.3M. A fresh 30-turn session starting at 10.7k + about 3k for the measurements file averages about 45k = 1.35M. Expected saving 2-3M cache_read per spec session (a model, assuming the same growth rate), from a 5.5-10.3M session.
2. **Give the spec task a digest instead of the earlier spec.** The "Grep `^## ` then one section" line was broken here and in 0273. Have the shaper paste the needed lines (<= 3 KB) into Context. #1256 read 22,839 B of the slice 11 spec plus Glob `*` 11,266 B: about 0.71M token-turns (0.49M + 0.22M). Expected saving about 0.6M per spec session, and the same again after a park.
3. **Count every attempt in the record** (engine accounting, not a Budget rule): add attempt-1 turns and cache_read to the session total and to the turn cap. Number: 470,916 cache_read and 17 turns missing for #1256 (6% of the record); rule #1165 saw 83k per turn where the two-attempt figure is 75k over 107 turns. No saving; it makes the cap and the per-turn rule check the whole session.

## 6. Not measured

#1247 causes (stream unavailable); thinking tokens apart from signatures; why attempt 1 stopped at t17; the record-vs-stream turn gap (#1261: 84 vs 58). The 2-3M saving in proposal 1 is a model, not a measurement.
