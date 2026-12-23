# Reader slice 31: the class of a refnum terminal

Task measure-slice31 (#1532), contract of `impl-slice31`; closes gap 2 of review #1524. Corpus: the 415 loose `actor-framework/` files (`.vi .vit .ctl .ctt .vim`; all read, none refused). Parser: product `src/lvagent`; second method pylabview 5f20e23d. Scripts were session files under `.session/m/`.

## Layout rule

A control refnum type is a VCTP descriptor of type code `0x70` whose payload (the bytes after the 4-byte descriptor header) starts with kind `0x0008`, direct or inside one TypeDef (`0xF1`):

```
u16 kind = 0x0008 | u2p2 n | n x u2p2 client type index | u16 class code | u16 has-item | label
```

- The class code is the u16 (big-endian) right after the client list: payload offset 4 when `n` = 0, 6 when `n` = 1 with a 2-byte index. It is not at a fixed offset.
- Observed: 1,138 descriptors with `n` = 0, 5 with `n` = 1; has-item is `0000` in all 1,143; no TypeDef-wrapped one and no 4-byte index (those two rules are from code, not the corpus).
- Second method: pylabview `RefnumLVObjCtl.parseRSRCData` (`pylabview/LVdatatyperef.py:582-610`) reads the same field and calls it `ctlflags`. It agrees on 1,143 of 1,143, 0 differ, and it finds no control refnum that the rule misses. "Class code" is our reading of that field.
- Class name: a property node (`SL__propNode`) stores it as `OF__nodeName`; its reference in and out are terminal slots 0 and 1. Invoke nodes (`SL__invokeNode`) are the same. In every property and invoke node of the corpus, slot 0 is a control refnum and slots 0 and 1 do not differ in code.
- A strict reference (name `Bool (strict)`, `Core/ActorFramework/Actor/Count Actors.vi`) has `n` = 1 and the code of `Bool`, `0x8`.

## Coverage

Each row: nodes / files whose slot 0 has the code, then all block diagram terminals of that code / files.

| code | class name | property nodes | invoke nodes | terminals |
|---|---|---|---|---|
| 0x1 | App | 34 / 27 | 36 / 28 | 402 / 97 |
| 0x2 | VI | 32 / 27 | 56 / 30 | 613 / 69 |
| 0x5 | Txt | 0 / 0 | 4 / 4 | 12 / 4 |
| 0x6 | Ctl | 25 / 12 | 6 / 6 | 189 / 18 |
| 0x8 | Bool | 14 / 5 | 0 / 0 | 37 / 7 |
| 0xb | Path | 6 / 4 | 0 / 0 | 16 / 4 |
| 0x1b | Str | 5 / 4 | 0 / 0 | 16 / 5 |
| 0x1d | CmbBox | 6 / 1 | 0 / 0 | 19 / 1 |
| 0x1e | Clust | 8 / 8 | 0 / 0 | 44 / 8 |
| 0x1f | Pnl | 7 / 7 | 0 / 0 | 26 / 7 |
| 0x24 | GObj | 1 / 1 | 7 / 7 | 136 / 25 |
| 0x38 | ConPane | 3 / 3 | 2 / 1 | 29 / 4 |
| 0x41 | SubPanel | 0 / 0 | 4 / 1 | 8 / 1 |
| 0x49 | Project | 9 / 9 | 4 / 4 | 66 / 12 |
| 0x4a | ProjectItem | 38 / 28 | 10 / 7 | 419 / 59 |
| 0x4b | Pane | 3 / 2 | 0 / 0 | 11 / 2 |
| 0x4d | BuildSpec | 0 / 0 | 4 / 1 | 13 / 1 |
| 0x50 | Library | 16 / 15 | 10 / 7 | 221 / 33 |
| 0x55 | LVClassLibrary | 18 / 17 | 7 / 7 | 140 / 26 |
| 0x5b | LVTarget | 0 / 0 | 1 / 1 | 7 / 1 |
| 0x5f | TargetItem | 9 / 9 | 9 / 8 | 288 / 54 |
| 0x66 | LVClassControl | 5 / 5 | 1 / 1 | 32 / 6 |
| 0x4000 | Diag | 3 / 2 | 0 / 0 | 11 / 2 |
| 0x4001 | Term | 9 / 7 | 5 / 5 | 69 / 8 |
| 0x400b | CtrlTerm | 1 / 1 | 1 / 1 | 20 / 3 |
| 0x400e | Lcl | 1 / 1 | 0 / 0 | 5 / 1 |
| 0x4011 | SubVI | 8 / 8 | 2 / 2 | 50 / 9 |
| 0x4018 | CaseSel | 3 / 2 | 3 / 2 | 41 / 3 |
| 0x402a | Tun | 1 / 1 | 0 / 0 | 4 / 1 |
| 0x4037 | Wire | 2 / 2 | 3 / 2 | 22 / 3 |
| 0x4039 | InrTerm | 0 / 0 | 1 / 1 | 6 / 1 |
| 0x405c | Bundler | 1 / 1 | 3 / 2 | 27 / 2 |
| 0x405d | Unbundler | 2 / 2 | 4 / 2 | 24 / 2 |
| 0x405e | NmdUnbndl | 0 / 0 | 1 / 1 | 12 / 1 |
| 0x4075 | LVClassConstant | 2 / 2 | 0 / 0 | 10 / 2 |

- 35 codes have a name: 29 from property nodes, 6 more from invoke nodes only (0x5, 0x41, 0x4d, 0x5b, 0x4039, 0x405e). The 18 codes that both node kinds show agree on the name. Review #1524 counted 27 property codes; the difference was not investigated.
- One code has two names: `0x8` is `Bool` (13 property nodes) and `Bool (strict)` (1). The table takes `Bool`.
- Codes on terminals with no name: `0x3` 39 terminals / 21 files (seen with label `owner`), `0x11` 3 / 1, `0x4017` 1 / 1 (label `seqrefnum`).
- Control refnum terminals: **3,045 of 3,088 get a name** (2,987 with property nodes alone).
- All refnum terminals: 5,851. Class refnums (kind `0x1E`, 2,259) are already named by `named_types`. The other 504 (kinds `0x01 0x02 0x11 0x12 0x17 0x19 0x20`) have no class code and stay as they are.
- The issue's examples are control refnums: on property and invoke nodes, terminals labelled `target` are `0x5f` (21, on `TargetItem` and `ProjectItem` nodes) and terminals labelled `actor` are `0x55` (2, on `LVClassLibrary` nodes).

## Choice

Add one object, `types.refnum_classes`, after `named_types` in the dict that `attach_types` returns. It then appears in `read-diagram-graph` (`diagram_graph.types`) and in `read-heap-values --types` (`heap_values.types`). No new command or flag. A terminal joins to it by `flat_index`, as for `named_types`.

```
"refnum_classes": {"total": 2, "truncated": false, "rows": [
    {"flat_index": 21, "class_code": 102, "class_name": "LVClassControl"},
    {"flat_index": 34, "class_code": 3, "class_name": null}]}
```

- Rows: each distinct `flat_index` among the page's typed rows (terminals and constants, the same input as `named_types`) whose descriptor matches the layout rule. Ascending `flat_index`.
- Caps: 64 rows. `total` counts all, `truncated` is `total > 64`. A corpus `read-diagram-graph` page has at most 25.
- `class_code`: integer. `class_name`: from a fixed table of the 35 pairs above (code to name; no counts in the product), else `null`. An unknown code therefore shows as its number only.
- Odd content: a payload of kind `0x0008` too short for its client list or code gives a row with `class_code` null and `class_name` null. A TypeDef that does not fit `_typedef` gives no row. No new refusal.
- Note added to `types.notes` (not as the last item, which tests compare): `class_name is the node_name that property and invoke nodes of one measured corpus store beside this class_code; not a list from LabVIEW`. The sentences that say which descriptor payload parts are read (`heapvalues.py:41`, `:62`, `:70`) add the class code.
- Left out: strictness and its client type; TypeDef names; control refnums that are only array or cluster elements; `read-connector-pane` (`heappane.py:243` copies `named_types` only); other refnum kinds.
- Against: class rows inside `named_types`. They would share its 64-row cap in `flat_index` order (corpus page maxima 25 control refnum types and 21 named rows), so they could push enum rows out; and its `names` are bytes stored in the descriptor, while this name comes from a table. A key on each terminal would repeat up to 4,000 times a page.

## Cost

stdout bytes, measured by adding the object and the note to the parsed result and serializing as `cli.py:635` does. The wording edits of the older notes are not included.

| `Check if Message Exists.vi`, `BDHb`, default page | before | after |
|---|---|---|
| `read-diagram-graph` | 204,881 | 205,763 (+882, 5 rows) |
| `read-heap-values --tag OF__typeDesc --types` | 235,346 | 236,228 (+882) |
| `read-diagram-graph` page built at the cap (64 rows, `flat_index` near 65535, code 16478, 15-character name, `total` 65) | 204,881 | 213,778 (+8,897) |

## Test values

`read-diagram-graph FILE --expect-sha256 SHA --heap BDHb`, plus `--offset N --limit 1` where N is given. Rows are `(flat_index, class_code, class_name)` and are the whole `refnum_classes.rows`; `truncated` is false, `total` is the row count. Paths are under `actor-framework/`; `S` = `Providers/MessageMakerProvider/_Message Maker/_support`.

1. `S/Check if Message Exists.vi`, sha256 `dab376bc4dc45cdeb970ae32753577880e2e1dc4bc25c470b2f24f7a09e7ed18`, default page: `(7,95,TargetItem) (10,80,Library) (24,74,ProjectItem) (25,85,LVClassLibrary) (60,85,LVClassLibrary)`. Property node uid 676 (`ProjectItem`) terminals uid 682, 685 are flat 24; node uid 121 (`LVClassLibrary`) terminals 123, 126 are flat 25.
2. Code 0x50: `Providers/ActorMessageMaker/Support/Create Message Classes for Actor.vi`, sha256 `12f19d3f0b1ef78fffa8c5e67091845c723641a458f27aaf6133fe87ca0094c3`, N = 13 (invoke node uid 369), slot 0 uid 384, flat 20: `(20,80,Library)`.
3. Code 0x5f: `Providers/ActorMessageMaker/Item_OnPopupMenu.vi`, sha256 `6e0894d6b1f984077f0783f0dfcfe73fabeedef4e3402239b5bdebc65ecb50da`, N = 12 (node uid 918), slot 2 uid 1144, flat 54, label `Target`: `(54,95,TargetItem)`. Payload `00080000005f00000654617267657400`.
4. Unknown code: `S/Add Abstract Message Attribute.vi`, sha256 `b276b5f7b43f0574f8999ec682dfd18b86aa6816de6e4fe512bdfb92928a6d7d`, N = 0 (invoke node uid 1563), slot 8 uid 2435, flat 34, label `owner`: `(21,102,LVClassControl) (34,3,null)`.
5. One client type: `Core/ActorFramework/Actor/Count Actors.vi`, sha256 `aac561d5d37599302c34778c1f3928ddd86ee6f1ed843a953f948519cde65d27`, N = 19 (property node uid 648, `Bool (strict)`), slot 0 uid 663, flat 16: `(16,8,Bool)`. Payload `00080001000f00080000`.

Synthetic payloads (descriptor payload hex; the result from a prototype of the rule):

| payload | `class_code` | `class_name` |
|---|---|---|
| `00080000004a0000` (also inside a TypeDef) | 74 | `ProjectItem` |
| `000800018000000f004a0000` (4-byte client index) | 74 | `ProjectItem` |
| `00080000ffff0000` | 65535 | null |
| `00080000` | null | null |
| `00080002000f` (list runs past the end) | null | null |
| `0008000000` (one byte of the code) | null | null |
| `001e0000004a0000` (not kind 8) | no row | |

## Design facts

- Change: `attach_types`, `src/lvagent/heapvalues.py:615` (return dict at `:684-692`; flats as at `:691`). New constants beside `NAMED_MAX_ROWS = 64` (`:82`): the row cap (64) and the code-to-name table. `TYPES_NOTES` at `:67`.
- Reuse: `_descriptor` (`heapvalues.py:381`), `_typedef` (`:334`) and `_nested_payload` (`:396`) as `_named` (`:557`) uses them; `typelist._after_list` (`typelist.py:113`), `typelist._u16` (`:107`); both raise `typelist.Malformed`, which gives the null row. `_name_table` (`:575`) is the model for `total`/`truncated`.
- Size constants in force: `heapgraph.py:17-30` (`DEFAULT_LIMIT` = `heapread.DEFAULT_LIMIT` 200, `MAX_LIMIT` 1000, `TERMINAL_LIMIT` 64, `PAGE_TERMINAL_LIMIT` 4000).
- Refusals in force for this path, unchanged: the `heapread.select_block`/`decompress` reasons (`heap-block-missing`, `heap-decompression`, `heap-too-large`) and `type-list-malformed` (`heapvalues.py:619-629`).
- Fixture builders: `refnum(payload)` and `typedef_refnum(payload)` in `tests/test_read_heap_refnum_cli.py:33,37`; `desc`, `vctp_data`, `vctp_block`, `dthp` in `tests/test_read_heap_constants_cli.py:98-115`; `rebuild`, `with_heap`, `heap` in `tests/heap_support.py:94,102,151`; `page_heap(nodes, each)` in `tests/test_read_diagram_graph_cli.py:119`.
- `docs/research/0329-reading-slice30-measurements.md:30` is corrected (review #1526, finding 1). New sha256 `1b5877f8f1f040958421d5f250c9016c1769824c253c5d6633d6d664bcfb6530`; put it in `docs/product/cli.md:856`.
- Unverified, no LabVIEW run: the meaning of the field and of the names, that LabVIEW shows these class names, what strictness is, and that a code means the same class in other save versions or files outside this corpus.

## Files

- `src/lvagent/heapvalues.py` (table, rows, notes).
- New `tests/test_read_refnum_classes_cli.py`.
- `docs/product/cli.md`: `heap_values.types` (line 704), section "Reading slice 24: diagram graph" (from line 834), the sha256 at line 856.
- `docs/product/reading-guide.md:87`: the class of a control refnum terminal can be read by `flat_index` in `types.refnum_classes`; a `null` name stays unread.
