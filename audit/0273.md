# Audit 0273: why researcher spec #1202 used 7.65M cache_read under the byte budgets

Scripts, run with `python3 -B`, unchanged: `audit/metrics/context_growth.py`, `audit/metrics/traffic_causes.py`. Added:
`audit/metrics/budget_check.py DIR` (per-Read limit/bytes, results > 3 KB, `python -c` > 400 B, typed Write bytes, spec Read bytes; it reads the
stream only). Streams: #1202 `stream-0270-1202-16618436632`, #1205 `stream-0271-1205-16627816474`, #1208 `stream-0272-1208-16627434848`.
A turn is one distinct assistant message id. Token-turns = bytes/4 x later turns (the 0270 convention; see section 6 for why that is a lower bound).

## 1. Tables (same form as audit 0270 section 1)

| session | turns (stream) | sum of per-turn context | peak ctx tokens | tool calls | result bytes | Read | Bash | other |
|---|---|---|---|---|---|---|---|---|
| #1202 researcher spec (0270) | 87 | 7.82M | 181,743 | 112 | 150,646 | 78,558 (52.1%, 19) | 55,160 (36.6%, 62) | Glob 11,266, Edit 2,880, Write 1,993, Grep 789 |
| #1205 reviewer (0271) | 56 | 4.41M | 136,120 | 86 | 140,111 | 88,933 (63.5%, 20) | 28,611 (20.4%, 32) | Grep 19,322, Write 2,345, Edit 759 |
| #1208 correction (0272) | 67 | 4.09M | 103,097 | 99 | 104,468 | 55,718 (53.3%, 13) | 37,837 (36.2%, 38) | Edit 5,473, Grep 4,244, Write 1,196 |

| session | Write inputs | Bash inputs | Edit inputs | result bytes | traffic bytes (in+out) |
|---|---|---|---|---|---|
| #1202 | 81,457 (spec 50,019 + scripts 31,438) | 14,345 | 5,870 | 150,646 | 253,716 |
| #1205 | 38,471 (scripts) | 7,406 | 1,556 | 140,111 | 191,078 |
| #1208 | 13,697 (scripts) | 8,081 | 14,936 | 104,468 | 143,855 |

Record vs stream: the issue gives 113 / 87 / 100 turns; the streams have 87 / 56 / 67 message ids (same unexplained gap as audit 0270). All per-turn figures here are from the streams.

## 2. Top 3 causes of context growth in #1202 (traffic 253,716 B; 7.82M summed context, of which base 10.7k x 87 = 0.93M)

| # | cause | bytes | share of traffic | token-turns | evidence |
|---|---|---|---|---|---|
| 1 | Reads of docs, issue, POC sources and earlier specs (36 Reads) | 74,026 | 29.2% | 1.10M | earlier specs 30,022 B: t49-t50 `0259-reading-slice5-spec.md` (4,778 + 2,675 + 17,921), t51 slice8 (2,026 + 2,622); `poc/README.md` t15 8,140; `inspect_vi.py` t11 5,575; `verify_poc.py` t10 4,101; issue+SKILL t1 9,947 |
| 2 | Bash/Glob output: file excerpts and one directory listing (38 + 1 calls) | 51,355 | 20.2% | 0.71M | Glob `*` t9 11,266 (0.22M, alone the largest item by token-turns, 78 later turns); json dump t20 6,217; sed+grep t34 3,436; `-c` dump t71 5,040 |
| 3 | Typed prototype scripts in `.session/m/` (20 Writes + 8 inline scripts) | 37,000 | 14.6% | 0.41M | `frame.py` t22 10,047 (0.16M); `neg.py` t28 3,913, `bench.py` t61 4,003, `names.py` t37 3,015 |

Not a main cause: the typed spec (Write t81, 49,819 B, 19.7% of traffic but only 6 later turns: 0.08M at 4 B/token). Turn count is the multiplier
(87 turns x average context 90k). Context growth per turn is 2.0k tokens; the single biggest jump is t82 (+25,210 tokens, the 49.8 KB spec just typed).

## 3. Budget bullets of `execution/roles/researcher/SKILL.md:49-55`, checked on #1202

| bullet | followed? | evidence (turn, path/command) |
|---|---|---|
| No single Read/Bash/Grep result over ~3 KB | **No**: 11 results over 3 KB besides startup | t9 Glob `*` 11,266; t50 Read slice5-spec 17,921; t15 Read poc/README.md 8,140; t19 rsrcread.py 6,964; t20 `python3 -I -c` json dump 6,217; t11 inspect_vi.py 5,575; t71 `-c` 5,040; t49 slice5-spec 4,778; t10 verify_poc.py 4,101; t17 LVmisc-source.txt 3,467; t34 sed+grep 3,436 |
| Read `limit` at most 40 lines | **No**: 9 of 17 Reads over 40 | t50 limit 64; t15 75; t11 112; t19 135; t17 70; t10 60; t13 52; t32 50; t49 36 (ok) |
| Source/test/doc excerpts of the session under ~40 KB | **No**: 145,773 B (3.6x), 115,751 non-spec + 30,022 earlier-spec Reads | `budget_check.py` total line |
| Earlier specs: Grep `^## ` first, read only the cited section | **No**: no Grep of `^## ` in 4 Grep calls (t6, t10, t12, t55) | t49-t51 read slice5/slice8 specs by blind offset; t50 alone 17,921 B |
| Read the issue once | Yes | t1 only |
| One measuring script per question, change by Edit, no `run2.py` | Yes | 7 scripts `.session/m/{frame,summ,stats,neg,names,bench,diff}.py`; 9 of 15 Edits are on them (t40-t77) |
| At most ~15 KB of script typed | **No**: 29,645 B (2.0x) | t22 frame.py 10,047 alone; also t24, t26, t28, t37, t61, t65, t86 |
| No `python3 -c` over ~400 B | Barely violated | t71 453 B (one call); t20 under 400 B but returned 6,217 B |

Result: the budgets were not followed in four of eight bullets, so the 7.65M is not what the budgets allow. The two bullets that were followed
(issue once, one script per question) are the cheap ones.

## 4. Spec bytes and chain estimate

- Typed in #1202: 49,819 B (Write t81) plus 6 Edits in t83-t85. The spec on disk after #1208: 56,598 B, 363 lines: lines 1-157 31,585 B, `## Measurements` 158-269 13,819 B, 270-320 8,721 B, appendix 321- 2,473 B.
- Spec Reads: #1205 48,839 B of slice9 spec (t8 14,924; t18 13,465; t19 12,551; t20 7,899) = 0.49M token-turns, plus 1,766 B of slice5 (t46). #1208: 43,851 B (t6 14,710; t39 7,175; t43 4,682; others) = 0.49M. Of these, the Measurements section was 13,273 B (0.12M) in #1205 and 8,116 B (0.06M) in #1208.
- Estimate: moving Measurements out gives a 42.8 KB spec, not 25 KB; a 25 KB cap also needs lines 1-157 and 270-320 cut by 18 KB. Taking the readers' share of the file as measured (86% in #1205, 77% in #1208): spec reads fall from 48.8/43.9 KB to about 21.5/19.4 KB, saving 0.28M + 0.27M = **0.55M at 4 B/token, about 1.1M at the 2 B/token the spec write showed** (section 6). #1202's own typing and later turns save about 0.04-0.08M (25 KB fewer typed bytes, 6 later turns). The 2.00M session of the chain is not staged. Total: about **0.6-1.2M of 17.9M** (3-7%), not enough alone to bring #1202 to 5M.

## 5. #1205 (4.27M, over the 3M reviewer threshold): recompute or avoidable reads?

Mostly avoidable reads: Read/Grep/Bash excerpts were 136 KB (spec 50.6 KB, `cat` of issue+SKILL+startup t1 12,253 B, Grep out 19,322 B; 0.75M + 0.20M + 0.14M token-turns) against 36 KB of recompute scripts typed (`cold.py` 8,141, `probes.py` 8,596, `names.py` 5,000; 0.21M).

## 6. What this audit could not measure

Inputs: all six manifest entries (3 streams, 3 records) were `downloaded`. Not in the manifest, so not measured: the fourth chain session (2.00M; not named in the order or exports), trusted session reports (#1208 reads `.session/exports/reports/1205.json`, not staged here), turns 88-113 of #1202 (the stream has 87 ids; cause of the 26-turn gap unknown), and thinking tokens (the stream shows no thinking blocks; output_tokens sum only 1,984). Token density: summed traffic is 253,716 B = 63k tokens at 4 B/token, but the context grew 171k tokens (10.7k to 181.7k), and the 49.8 KB spec write added 25.2k tokens (2.0 B/token). The ranking by bytes holds; absolute token-turns above are roughly half the real ones for table/hex content. The model of savings is arithmetic on measured bytes, not a rerun.

## 7. Proposals (at most 2)

1. **Researcher skill: make the byte budget checkable and put the earlier-spec rule first.** (a) Read `limit` at most 25 lines of docs/specs, and never Glob `*` (use a path); (b) before any earlier spec, `Grep -n '^## '` and Read only that range; (c) the first Bash may not `cat` issue+SKILL (they are already in the prompt: t1 of #1205 spent 12,253 B x 55 turns = 0.17M). Expected: #1202's excess reads/excerpts of 106 KB to the 40 KB budget saves about 1.4M at 4 B/token (up to ~2.8M at 2 B/token), plus scripts 29.6 to 15 KB about 0.2M: #1202 lands near 5.5-6.0M, close to the 5M target. Measure with `budget_check.py` next time.
2. **Spec size cap with a separate measurements file.** Spec at most 25 KB; tables from `## Measurements` (13.8 KB here) and the appendix go to `docs/research/NNNN-<slice>-measurements.md`, read only by `Grep`/range. Expected 0.6-1.2M across #1202, #1205, #1208 (section 4), and every later reader of the chain (implementation, review of implementation) reads less; the implementation sessions' readings are not measured here.
