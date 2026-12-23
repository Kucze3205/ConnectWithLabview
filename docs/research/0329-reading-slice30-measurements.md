# 0329: reader slice 30, full VI description and long comment text

Contract of `impl-slice30`. Task #1522.

## Layout rule
Corpus `$LABVIEW_ENVIRONMENT/actor-framework`, 415 files (405 `.vi`, 9 `.ctl`, 1 `.vim`). Second method: pylabview 5f20e23d. Integers are big-endian. Paths below start at `actor-framework/`.

**VI description: container block `STRG`** (id 0, not compressed)
- Payload: UInt32 `d`, then `d` text bytes. No terminator. 3 files carry extra zero bytes after the text (8, 17, 8); they are not text.
- Sample `Send Error Report.vi`: payload at file offset 1544, 510 bytes, starts `00 00 01 fa` (506), text at 1548.
- pylabview (`LVblock.py:2132` class `STRG`, "String description"; `size_len` 4) splits lines into chunks; rejoined with its line end it equals the `d` bytes in 114 of 114 files.

**Diagram comment: `BDHb` heap** (UInt32 size + zlib)
- A node of class `SL__label` in a diagram's `OF__zPlaneList` (parent `SL__diag`), then its `SL__textHair` child (`OF__textRec`), then the leaf `OF__text`. The leaf body is the text.
- Leaf: 2-byte tag word, then the length (heap "u124": one byte below 254; `ff` + UInt16; `fe` + UInt32) when size spec is 6; size specs 1-4 are the length itself; no terminator.
- Sample u831: decompressed heap offset 139, `c4 22 ff 01 30` (304).
- pylabview's ordered list of all `BDHb` `OF__text` bodies equals `heapread.walk`'s in 415 of 415 files (3,583 leaves).
- The `read-diagram-graph` rows with `class_name` `SL__label` are exactly these comments (440 of 440 comment rows sit in that position).

**Line ends and encoding** (stored bytes, never converted)
- Descriptions: LF in 62 files, CRLF in 7, a lone CR in 2 (kinds can mix in one text). Comments: LF only (125 texts).
- All 114 descriptions and 440 comments are ASCII. The encoding of a byte above 0x7F is **not established** by this corpus.

## Coverage
| | VI descriptions | diagram comments |
| --- | --- | --- |
| texts | 114 | 440 |
| files with none | 301 | 198 (217 have some) |
| empty (`d` = 0) | 0 | 0 |
| maximum / median bytes | 1,251 / 264.5 | 714 / 94 |
| total bytes | 36,035 | 60,347 |
| over 40 (inventory preview length) | 112 | 368 |
| over 128 (inventory and heap-values value limit) | 85 cut to 40 by `read-rsrc-inventory` | 156 null in `read-heap-values` |
| over 256 (graph `text_limit`) | 60 | 93 cut by `read-diagram-graph` |
| over 1,024 | 1 | 0 |
| over 4,096 (proposed window) | 0 | 0 |
| non-ASCII | 0 | 0 |
| holding a control byte other than TAB, LF, CR | 0 | 15 (each is the single byte `00`) |

- At most 12 comments and 1,396 comment bytes in one file.
- Non-comment `BDHb` texts (3,143): none over 128 bytes.
- Exceptions: container refusals 0, `BDHb`/`FPHb` graph refusals 0, `STRG` with `d` past the payload 0, files with two `STRG` blocks 0, pylabview load or comparison failures 0.

## Choice
One new mode on `read-diagram-graph`:

```
read-diagram-graph FILE --heap BDHb --expect-sha256 H --texts [--text-offset N] [--offset I] [--limit L]
```

- `--texts`: flag. `diagram_graph` holds the texts **instead of** the node listing. Without it, output is byte-for-byte as today (`limits` unchanged too).
- `--text-offset N`: integer >= 0, default 0, parsed like `--offset`. Without `--texts` it is an argument (usage) error.
- `--offset`/`--limit`: page the comments (default 200, 1 to 1000, as for nodes).
- Envelope keys, checks and refusals are those of the plain command up to and including the two heap reads (`BDHb`, `FPHb`). The mode returns before types are read, so it adds no refusal.

`diagram_graph` keys, in order:
1. `selected`, `block`, `compression` (as today)
2. `text_offset`, `text_limit` (4096), `page_text_limit` (16384)
3. `vi_description`: `strg_blocks`, `offset`, `text`, `text_hex`, `text_bytes`, `text_truncated`
4. `comments`: `total_comments`, `offset`, `limit`, `returned`, `next_offset`, `entries`
5. each entry: `node`, `uid`, `diagram`, `text`, `text_hex`, `text_bytes`, `text_truncated`

Rules:
- `entries` are the `SL__label` rows of the plain listing, in the same order; `node`, `uid`, `diagram` equal that row's values.
- Text rule of the graph command: window `W = body[N : N+4096]`. ASCII `W`: `text` = string, `text_hex` null. Otherwise `text` null, `text_hex` = hex of `W`. `text_bytes` = whole stored length. `text_truncated` = `text_bytes > N + 4096`. `N` past the end gives `text` "".
- Page: stop before an entry that would take the sum of window lengths over 16384; the first entry is always returned. `returned` and `next_offset` follow (`next_offset` null at the end). The description does not count and is on every page.
- **Above the cap:** call again with `--text-offset 4096`, `8192`, ... until `text_truncated` is false; for one comment add `--offset I --limit 1`, `I` = its index in `entries` order. `N` applies to every text of the call.
- Description source: the first `STRG` block in table order; `strg_blocks` counts all. `offset` = file offset of the text (payload + 4). No block, a payload under 4 bytes, or `d` > payload - 4: `offset`, `text`, `text_hex`, `text_bytes`, `text_truncated` all null (`strg_blocks` tells "none" from "unusable"). `d` = 0: `text` "". No UTF-8 decode (unlike `rsrcread.u32_text`).
- A comment row without an `OF__text` leaf: the four text keys null. The single byte `00` is returned as stored (`"\u0000"`).

**Left out:** front panel free labels, node, terminal and structure labels, primitive names, tip strips, control documentation, selector strings; no count of them is added. `read-rsrc-inventory`, zip members and the 256-byte row cap are unchanged.

**Rejected alternative:** a `--full-text` flag on `read-rsrc-inventory` for the description. It cannot reach comments (compressed heap), so a second flag and a second call would be needed; its output is 12-22 KB on these samples; and the first trial never called it (`0326-blind-trial.md` names no such call), which is how the description was missed. The help string of `--texts` must say "VI description".

## Cost
Stdout bytes, default paging. "After" is a prototype (`indent=2` as `cli.py:628`), not product code; the product figure may differ by a few bytes.

| file | today: graph + inventory | text obtained today | after: `--texts` | default output |
| --- | --- | --- | --- | --- |
| `Send Error Report.vi` | 37,966 + 22,160 = 60,126 | 40 of 506, 256 of 304 | 3,467, complete | unchanged |
| `Derive Target Method Name.vi` | 186,069 + 16,311 = 202,380 | no description, no comments | 2,450 | unchanged |

At the cap (every byte a control character, 6 bytes in JSON; hex costs only 2 per byte):
- description of 4,096 bytes, no entries: 27,032 bytes of stdout;
- plus a full comment page (4 entries, 16,384 bytes): 126,142;
- each entry adds about 197 bytes besides its text (only relevant to `--limit` 1000).

## Test values
`sha` = sha256 of the text bytes. All real texts are ASCII. First/last are 40 characters, written as Python literals.

**T1** `Core/ActorFramework/Report Error Msg/Send Error Report.vi`, file `ff132a7fadc885c92af5e78352521e42f3b772b4001439d95ff6e11ac9c5c340`
- description: `strg_blocks` 1, `offset` 1548, 506 bytes, sha `946651d9a3abcd148b54e58402065e4c459195c6e7f9e10291e101253fcfaf8b`, first `'This message is <b>DEPRECATED</b>.  Plea'`, last `'ill cause the actor to stop running.</p>'`
- 1 comment: `node` 0, `uid` 831, `diagram` 126, 304 bytes, sha `bc546eb7b8000e655e6e7d54904a5f1f4267cfa51352965dd44e5ada53b81a0b`, first `'NOTE: Modifying this VI will change its '`, last `'n modify without affecting other users.\n'`
- `--text-offset 256` (row A14): comment `text` = `'t you can modify without affecting other users.\n'` (48), `text_bytes` 304, truncated false.

**T2** `Providers/MessageRescripter/Support/Derive Target Method Name.vi`, file `eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f`
- `strg_blocks` 0, other description keys null; `total_comments` 0, `returned` 0, `next_offset` null.

**T3** `Core/ActorFramework/Actor/Count Actors.vi`, file `aac561d5d37599302c34778c1f3928ddd86ee6f1ed843a953f948519cde65d27`
- description (longest): offset 988, 1,251 bytes, sha `6f5bbbc355034898413b3aac55f4ea9acbfc61fc0df402059811598992f8cf12`, first `'This VI compensates for a behavior of th'`, last `'or of the runtime engine will not occur.'`
- comments (node, uid, diagram, bytes): (0, 249, 3, 116, sha `80085e1845115a1d38fffccc82c020a2806d16d411127c0820259e3d21a60f2a`), (1, 778, 3, 217, sha `d9b58d03fdb498e6c0bbe157f686acd9329809b94514633d8508f8563461cea7`)

**T4** CRLF and LF mixed: `Providers/AddActor/CreateNewWizard_Init.vi`, file `dca20ef08d69d015896585b0aeaf97935732c127fdcaa2d5bb593e773a2a506a`
- description: offset 736, 576 bytes, sha `2a002400bd1af1af8f174050c1fd34d1ae19b0f546ba3ff39b772bc79c00d519`, first `'NI Confidential \n\n/**\n@brief This VI is '`, last `'v** VIs, such as mxLvCreateItems.vi.\r\n*/'`
- A lone CR: `.../CreateNewWizard_Interface.vi`, file `76e914e622f35502648256c27893612ea71b805de4c9528a5db33c4a3fc97d22`: offset 760, 539 bytes, sha `b391bc9499becc85118362b9348ec789a3be37dfa8995af6775b3e795d9c81ca`

**T5** long comment: `Providers/MessageMakerProvider/AFPP Shared/Update Target Tag - PPL Path.vi`, file `1464481dd98a1310e2114654e735c6ef2cbcd1a608fe1ad1f86e41a702c9a478`
- `strg_blocks` 0; comments (node, uid, diagram, bytes): (10, 1204, 3, 714), (13, 1889, 444, 6 `'No PPL'`), (16, 1903, 500, 7 `'One PPL'`), (20, 1720, 868, 31 `'More than one PPL is prohibited'`)
- first comment: sha `5a859ef63e14a775363eb077f081b904a9abed6c9d619da270a9ea6bdf756b8a`, first `'Look for PPLs containing "Actor Framewor'`, last `'e wrote for the rest of the AF provider.'`

**T6** `00` comment and padded `STRG`
- `Providers/AddActor/Support/Add Actor Library to Project.vi`, file `fe86b394ca8f0a38db50d7a7e57a3ad4010a3d953c79b1b536d032e64cb0f13a`: comments (4, 984, 816, 98) and (6, 995, 822, 1: `"\u0000"`).
- `Core/ActorFramework/Time-Delayed Send Message/Time-Delayed Send Message.vi`, file `4f489c0ba144e203674e3f8f74646c5affd21339e8f1eb3815105805e410c791`: description offset 404, 111 bytes (17 zero bytes follow, excluded), sha `76823099c1768e59d090cf17271fa7005cf9f8bdeb864a4ec3726b6850662c93`; `total_comments` 5.

**Synthetic** (`STRG` payload hex → `vi_description`)

| payload | expected |
| --- | --- |
| `00000004 6361668e` | `text` null, `text_hex` `6361668e`, bytes 4, false |
| `00000000` | `text` "", bytes 0, false |
| `00000002 6869 00000000` | `text` "hi", bytes 2 |
| `00000009 6162` or `0000` | `strg_blocks` 1, other five keys null |
| `00001001` + `61`×4097 | 4096 × "a", bytes 4097, **true**; `--text-offset 4096`: "a", false; `4097`: "", false |

Synthetic comments (`obj(10, uid, rec(bytes))` in `top(z=...)`): `e974` → `text_hex` `e974`; no `rec` → four nulls; five comments of 4,096 bytes → `returned` 4, `next_offset` 4, then `--offset 4` returns 1.

## Design facts
`src/lvagent/heapgraph.py`:
- `graph(raw, heap, offset, limit)` :421; heap reads and their refusals :423-434; `nodes` sorted :436. Branch here: `SL__label` entries of `nodes` with their ordinals are the comments; `e.uid`, `e.diag`; body = `_body(e.kid("OF__textRec").kid("OF__text"))` (`_body` :242, `_text` :236, both None-safe steps needed).
- `_label_keys` :262 gives the key order `x, x_hex, x_bytes, x_truncated` with a fixed `LABEL_LIMIT`; extend it with limit and start (keep the defaults) and reuse for both texts.
- `_is_node` :216, `_order` :221; `block`/`compression` dicts :556-560; `new_graph_result` :582; `read_diagram_graph` :589 (pass `texts`, `text_offset`).
- Constants: `TEXT_LIMIT` 256 (:23), `LABEL_LIMIT` 128 (:24), `DEFAULT_LIMIT` 200 / `MAX_LIMIT` 1000 (:17-18). New: 4096 and 16384.

Elsewhere:
- `rsrcread.parse(raw)` returns `(container, blocks)`; a block has `type`, `id`, `offset`, `length`. `rsrcread.u32_text` :186 returns None for `d` = 0 and non-UTF-8, so do not reuse it. `MAX_SIZE` 16 MiB (:18), `VALUE_LIMIT` 128 and `PREVIEW_LENGTH` 40 (`xmloutline.py:16-17`).
- `cli.py`: parser :571-585 (`_paging_arg(0)` for `--text-offset`), dispatch :677-680.
- Refusals in force: `path-not-regular-file`, `file-too-large`, `unsupported-family`, `original-hash`; container `rsrc-*`; heap `heap-block-missing`, `-ambiguous`, `-length-prefix`, `-too-large`, `-decompression`, `-truncated`, `-reserved-scope`, `-sizespec-5`, `-unbalanced`, `-entry-limit`.
- Fixtures: `tests/test_read_diagram_graph_cli.py` `obj` :49, `lst` :53, `rec` :65, `top` :77, `s_fp` :99, `built` :104; `tests/heap_support.py` `fixture` :66, `rebuild(raw, replace, drop, extra)` :94 (`("STRG", 0)` payloads; blocks are `(type, id, payload)`), `with_heap` :102; `tests/rsrc_support.py` `build` :124.

**Unverified (needs LabVIEW):** that `STRG` is the text LabVIEW shows as VI Description; that every `SL__label` row is a visible free comment; the encoding of non-ASCII bytes; how LabVIEW renders CR, `00` or `<b>` markup; LabVIEW's own length limits. Evidence is from these saved versions of one corpus, read on Linux.

## Files
- `src/lvagent/heapgraph.py`: the texts branch, the key helper, two constants.
- `src/lvagent/cli.py`: `--texts`, `--text-offset`, help text.
- New: `tests/test_read_diagram_graph_texts.py` (synthetic cases, T1-T6).
- `docs/product/cli.md`: new section "Reading slice 30: VI description and whole comments" after "Reading slice 24: diagram graph" (:834).
