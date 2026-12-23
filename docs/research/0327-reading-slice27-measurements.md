# Reader slice 27: stored names that the block diagram heap prints as hex

Contract for `impl-slice27` (issue #1508). Repository `61aafb5a`; pylabview `5f20e23d` (`ready`); corpus `$LABVIEW_ENVIRONMENT/actor-framework/`, paths below are relative to it. Offsets and indexes are those of the decompressed `BDHb` heap, as `read-heap-tree` counts them. No LabVIEW was run.

## Layout rule

All five fields are direct **leaf** entries. The names are bare bytes: no length prefix, no terminator, no `OF__textRec` wrapper.

| Field (heap tag id) | Parent | Body |
|---|---|---|
| `OF__nodeName` (165) | node: `SL__propNode`, `SL__invokeNode`, `SL__eventRegNode` | the class name, e.g. `Library` |
| `OF__methName` (151) | `SL__invokeNode` | the method name, e.g. `FP.Close` |
| `OF__PropItemName` (530) | `SL__propItemInfo` (272) | one property name |
| `OF__displayName` (318) | `SL__xNode` (261) | the XNode name |
| `OF__StateData` (574) | `SL__xNode` | a blob private to the XNode |

**Item name to terminal slot: the bytes show it by containment.** The path is node > `OF__termList` > `SL__term` (its position is the slot) > `OF__dco` `SL__propItem` (141) > `OF__propList` (206) > `SL__arrayElement` `SL__propItemInfo` > `OF__PropItemName`. No index or uid join is needed. One terminal holds one element, or two for a nested property: all 12 such cases are `Label` then `Text`, in that order.

**Error Ring `OF__StateData`** (big-endian): `u32 n1, n1 bytes; u32 n2, n2 bytes; i32 code; u32 n3, n3 bytes; u32 n4, n4 bytes; rest`. In all 22 blobs the **second string is the text**: it starts with `"<code>: "`. The first string is the same text (7), the code alone (8) or the text cut short with `...` (7). The third is `LabVIEW`, `Custom` or `No Error`. Only the first two strings are needed. This layout is established for `Error Ring` only, the only XNode in the corpus.

**Second method (pylabview).** Over the 133 files that hold these nodes, pylabview's `BDHb` objects give the same multiset of (tag, body, nearest three ancestor uids) as the product's `heapread.walk` for all five tags (456 `nodeName`, 184 `methName`, 335 `PropItemName`, 22 `displayName`, 22 `StateData`): 0 mismatched files. The 457th `nodeName`, on the event registration node (V5), was checked the same way on its own. pylabview keeps `OF__StateData` as raw bytes, so the split into strings has **no second parser**; its support is the 22 self-consistent blobs.

**Undecoded:** `OF__PropItemCode` (4 bytes), `OF__methCode`, the rest of `OF__StateData` (`n3`, `n4` and a tail of varying length that holds type data), the state of any XNode other than `Error Ring`. Invoke parameter names are not in the block diagram DCO: none of the 1034 `SL__invokeItem` DCOs has an `OF__propList`, and the two inspected hold only `objFlags`, `typeDesc`, `termBounds`, `privDataList`.

## Coverage

1501 files walked; 415 read. Refused: `rsrc-bad-magic` 1075, `rsrc-truncated` 6, `heap-block-missing` 5. No exception inside these nodes.

| Class | Nodes (files) | With readable name | Without |
|---|---|---|---|
| `SL__propNode` | 272 (106) | 272 `nodeName`; 323 item terminals, all with a name (335 names) | 0 |
| `SL__invokeNode` | 184 (73) | 184 `nodeName` and `methName` | 0 |
| `SL__xNode` | 22 (19) | 22 `displayName`, `StateData`, all `Error Ring` | 0; none has `nodeName` |
| `SL__eventRegNode` | 1 | `nodeName` `Reg Events` | 0 |

- Item terminals per property node: 1 (228 nodes), 2 (38), 3 (5), 4 (1). Maximum names per terminal 2; per file 21 (`Providers/AddActor/Support/Add Actor.vi`).
- Longest: `nodeName` 15 (`LVClassConstant`), `methName` 34 (`Context.CreateLocalHostAppInstance`), item 25 (`App.VersionYearNumberOnly`), `displayName` 10, `Error Ring` text 217, `StateData` blob 525.
- Non-ASCII bodies: 0 names, 0 `displayName`. One text holds newlines.
- **Invoke nodes use the same class-name field (`OF__nodeName`), so they are in the slice.** Their method name is a different field, `OF__methName`; it is included too.

## Choice

Command `read-diagram-graph` only (`BDHb`); no new command, flag, refusal, `reading_reason` or exit code. Every key is always present.

**Row keys**, inserted after `selector_text_truncated` and before `terminal_count`:

1. `node_name`, `node_name_hex`, `node_name_truncated`: first direct `OF__nodeName`, any node class.
2. `method_name`, `method_name_hex`, `method_name_truncated`: first direct `OF__methName`, any node class.
3. `xnode_name`, `xnode_name_hex`, `xnode_name_truncated`: first direct `OF__displayName`, only when `class_name` is `SL__xNode`.
4. `xnode_text`, `xnode_text_hex`, `xnode_text_truncated`: the second string of `OF__StateData`, only when `class_name` is `SL__xNode`, the whole `displayName` body is `Error Ring`, and both strings with their `u32` lengths lie inside the body. Otherwise all three null. The first string is skipped, the rest is not looked at.
5. `xnode_state_bytes`: body length of the first direct `OF__StateData` of an `SL__xNode`, else null. It tells "state present, not decoded" from "no state".

**Terminal keys**, inserted after `dco_class` and before `type`, from the first direct `OF__propList` of the terminal's DCO definition (`d` in `graph`):

1. `item_name_count`: number of direct `SL__arrayElement` children of the list; null without a list (or without `d`).
2. `item_names`: null without a list, else the first `ITEM_NAME_LIMIT` = 8 elements in file order, each `{name, name_hex, name_truncated}`. An element without `OF__PropItemName`, a leaf element included, gives three nulls.
3. `item_names_truncated`: null without a list, else `item_name_count > 8`.

**Text rule** (that of labels): take the first `TEXT_LIMIT` = 256 bytes; all ASCII gives the string and `_hex` null, otherwise `_hex` and string null; `_truncated` is `len(body) > 256`. Absent field: three nulls. Present with an empty or missing body: `""`, null, false.

**Page rule.** New `PAGE_ITEM_NAME_LIMIT` = 512 listed names (sum of `len(item_names)` over shown terminals). As for constants, the page ends before a node that would exceed it, if the page already has a row. One node holds at most 64 x 8 = 512, so no node is cut by this. `nodes` gains `item_name_limit`, `page_item_name_limit` after `page_constant_limit`.

**Left out:** `OF__PropItemCode`, `OF__methCode`, XNode code and category strings, joining `Label` and `Text` into one string (how LabVIEW displays it is unverified), invoke parameter names, `read-connector-pane`, `compare-heap`, `read-heap-tree` (unchanged).

`LIMITS` (heapgraph.py:30) gains one sentence: names are stored bytes, not what LabVIEW displays; XNode text is read for `Error Ring` only.

## Cost

Prototype: the new keys added to the real result, serialized as the CLI does (`indent=2`). One page each.

| File | Rows / terminals | stdout today | Added |
|---|---|---|---|
| `Core/ActorFramework/Report Error Msg/Send Error Report.vi` (sha256 `ff132a7f...`) | 9 / 21 | 25960 | 6534 |
| `Providers/MessageRescripter/Support/Derive Target Method Name.vi` (`eff88592...`) | 36 / 165 | 117180 | 36507 |
| `Core/ActorFramework/Actor/Actor Core.vi` (`135d50e6...`) | 33 / 154 | 109669 | 32967 |

At the caps (synthetic: 1000 rows, 4000 terminals, all four row texts at 256 non-ASCII bytes in every row, 512 item names of 256 non-ASCII bytes): **3.3 MB added**, `json.dumps` of that object 0.007 s. Reading is one more dictionary lookup per node and terminal in the existing pass, and two bounded slices of the blob.

## Test values

Real cases (M: confirmed from the bytes, names also by pylabview). `entry@offset` locates the name entry. Terminals not listed have the three item keys null.

**V1** `Providers/MessageRescripter/Support/Derive Target Method Name.vi`, sha256 `eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f`

| Node (index@offset) | Row values | Item terminals: slot, uid, dco: names (entry@offset) |
|---|---|---|
| u43 (2979@15557) | `node_name` `Library` (3060@16007) | 4, 75, 76: `Children[]` (3024@15825); 5, 836, 832: `Path` (3041@15919) |
| u136 (2632@13783) | `ProjectItem` (2713@14232) | 4, 150, 151: `Reference` (2676@14047); 5, 156, 157: `Name` (2694@14144) |
| u1432 (1527@8070) | `SubVI` (1589@8412) | 4, 1452, 1453: `VIName` (1571@8327) |
| u743 (436@2244) | `xnode_name` `Error Ring` (832@4338), `xnode_text` `20: LabVIEW: Configuration token not found.`, `xnode_state_bytes` 79 (833@4351), `node_name` null | none |
| u1082 (4@33) | `Error Ring` (433@2179), `0: No Error`, 47 (434@2192) | none |

**V2** `Providers/MessageMakerProvider/_Message Maker/_support/Add Abstract Message Attribute.vi`, sha256 `b276b5f7b43f0574f8999ec682dfd18b86aa6816de6e4fe512bdfb92928a6d7d`: u845 (307@1667), `node_name` `Ctl`; slot 4, uid 864, dco 865: `item_name_count` 2, names `Label`, `Text`, truncated false.

**V3** `Core/ActorFramework/Actor/Count Actors.vi`, sha256 `aac561d5d37599302c34778c1f3928ddd86ee6f1ed843a953f948519cde65d27`: u596 (230@1573), `node_name` `VI` (entry 292), `method_name` `FP.Close` (294); all 6 terminals have `item_names` null; `xnode_*` null.

**V4** `Core/ActorFramework/Testing Support/Test Launch For Nested Actor Without Caller.vi`, sha256 `587f1488be77af0d34abdacfaef1e03202ba8d2ae3c1202305894ef0ac745331`: u494 (1896@10518), `xnode_name` `Error Ring`, `xnode_state_bytes` 525, `xnode_text` (133 bytes, first string differs): `"1639: The test harness actor executed for longer time than the timeout specified. \n<b>Actor Class Name:</b> %s\n<b>Debug Alias:</b> %s"`.

**V5** `Core/ActorFramework/tracing/Support/Actor Registry.vi`, sha256 `d05b27ff3bb9e407b17ea60df98bb456e9118046558ae024a7d3bebdf7dbd3f0`: u2990 (`SL__eventRegNode`, 9006@47747), `node_name` `Reg Events` (9062@48064).

**Synthetic** (bodies in hex; the corpus holds none of these):

| Case | Input | Expected |
|---|---|---|
| S1 non-ASCII name | `OF__nodeName` `4c6962c3a9` | `node_name` null, `_hex` `4c6962c3a9`, false |
| S2 long name | `41` x 257 | `"A"` x 256, null, true |
| S3 length overrun | `Error Ring` (`4572726f722052696e67`), state `0000000130000000ff41` | `xnode_text` triple null, `xnode_state_bytes` 10 |
| S4 short blob | state `000000` | text null, 3 |
| S5 non-ASCII text, empty first string | state `0000000000000001e9` | `xnode_text` null, `_hex` `e9`, false; 9 |
| S6 other XNode | displayName `4f74686572`, state `00000000000000024f4b` | `xnode_name` `Other`, text null, 10 |
| S7 nine items | names `6e30`..`6e38` | count 9, `n0`..`n7`, truncated true |
| S8 empty list | `OF__propList` without children | count 0, `[]`, false |
| S9 unnamed element | element without `OF__PropItemName` | count 1, `[{null, null, null}]`, false |
| S10 wrong class | `OF__displayName` on a non-`SL__xNode` node | `xnode_*` all null |
| S11 page budget | 2 nodes, each 64 terminals with 5 names (320 names each) | page of 1 row, `next_offset` 1 |

## Design facts

`src/lvagent/heapgraph.py` (line numbers at `61aafb5a`; `fix-tunnel-type-guide` moves them, so follow the names):

- Constants: `TERMINAL_LIMIT` 64 (:20), `PEER_LIMIT` 16, `TEXT_LIMIT` 256 (:22), `PAGE_TERMINAL_LIMIT` 4000 (:26), `PAGE_CONSTANT_LIMIT` 64 (:27). `heapread.DEFAULT_LIMIT` 200, `MAX_LIMIT` 1000, `MAX_HEAP` 16 MiB, `MAX_ENTRIES` 2000000 (heapread.py:21-24); `MAX_SIZE` = `rsrcread.MAX_SIZE`.
- `_WANTED` (:57): add `OF__nodeName`, `OF__methName`, `OF__displayName`, `OF__StateData`, `OF__propList`, `OF__PropItemName`. `_Entry.kid` (:68) then returns the first direct child.
- `_collect` (:85): elements of `OF__propList` need their own list. **Trap:** adding the name to `_LISTS` alone is wrong: the leaf skip (:121-127) appends an `int` uid to `items` for a leaf with a uid and drops one without. Record every direct `SL__arrayElement` (a leaf as `None`); `SL__propItemInfo` elements with scope `open` are already `_Entry` objects.
- `_text` (:200) reads `OF__textRec` > `OF__text`; split its body-to-three-keys part into a helper and reuse it for all new texts.
- `_row` (:252): add the row keys between `**selector` and `terminal_count`.
- `graph` (:278): count names before `_row` next to the constant count and page break (:329-334); read the list from `d` (:339) and add the terminal keys in the `out` dict (:360); add the two limits to the `nodes` dict (:412-417).
- `read_diagram_graph` (:428) refusals in force: `path-not-regular-file`, `file-too-large`, `unsupported-family`, `original-hash`, the `rsrc-*` reasons of `rsrcread`, `heap-block-missing`, `heap-block-ambiguous`, the `heap-*` stops of `heapread`. None is added.
- Fixture builders, `tests/heap_support.py`: `with_heap` (:102), `entry` (:133), `heap` (:151), `leaf` (:230), `node` (:239), `fixture` (:66), `fixture_sha` (:70). `second_graph` (:1198) is the test-side second method for rows; it needs the same keys, written from this file, not from the command.

## Files

- `src/lvagent/heapgraph.py`: all product code.
- New `tests/test_read_diagram_graph_names.py` (V1-V5, S1-S11).
- `tests/heap_support.py`: `second_graph` gains the new keys.
- `docs/product/cli.md`: a new section `## Reading slice 27: stored names` after `## Reading slice 26: type names` (:872); key lists under `## Reading slice 24: diagram graph` (:834) if they enumerate row or terminal keys.

**Unverified (no LabVIEW):** that LabVIEW shows these bytes as the node header, property rows, method row or ring value; the meaning of a two-name item; the text encoding of non-ASCII names; the `StateData` layout for other LabVIEW versions or Error Ring versions (all blobs come from this one corpus); that the ring's selected entry is the only one stored.
