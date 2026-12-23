# 0334 Reader slice 34: the file name of a typedef (measurements and contract)

Corpus: `actor-framework/` from the prepared environment. Second parser: pylabview 5f20e23d (its names are not from NI).
Nothing here was checked in LabVIEW. Code lines are at commit c8e0ead7. Paths below are under
`Core/ActorFramework/`; `AF` = `Actor Framework.lvlib`.

## Layout rule

**TypeDef (0xF1).** The VCTP descriptor payload is
`[u32 flag][u32 n][n x (u8 length, bytes)][nested descriptor: u2p2 S, u8 flags, u8 code, rest]`, with `S - 4` = the bytes from `S` to the end.
The `n` parts are the qualified name; the last part is the file name. `heapvalues._typedef` reads this; pylabview's
`readQualifiedName` gave the same parts for all 485 descriptors.

Where the name is lost today:

| Place | Why |
|---|---|
| terminal of `read-diagram-graph`, `read-connector-pane` | the row has `flat_index`, but `_named` gives a `named_types` row only for an inner enum or class refnum; a cluster has none |
| `read-type-list` row | `preview_hex` is 40 bytes; in 278 of 485 descriptors the name ends after byte 40 |
| `read-class-private-data` refnum field | `_describe` gives a refnum no children, so its referenced type has no row |

**Refnum (0x70), referenced type.** Payload `[u16 kind][u2p2 count][count x u2p2 flat index][kind bytes][label if flags 0x40]`.
The index is into the same VCTP list; every one observed is lower than the refnum's own index; count is 0 or 1.

| kind (pylabview name) | descriptors | rule agrees with pylabview | target is / holds a TypeDef |
|---|---|---|---|
| 1 DataLog | 281 | 281 | 47 hold |
| 8 control refnum | 1149 | 5 with a target; pylabview reports none for the other 1144 (count bytes 0) | 0 |
| 17 Notifier | 17 | 17 | 17 are |
| 18 Queue | 61 | 61 | 0 |
| 25 UserEvent | 14 | 14 | 0 |
| 32 DataValueRef | 10 | 10 | 9 are |
| 23 EventReg | 21 | **0** (15 differ, 6 no client) | left out |
| 30 class instance, 2 byte stream | 1169, 2 | no referenced type | - |

The bytes settle kinds 1, 8, 17, 18, 25, 32. Every other kind is left out, 23 included (another layout, not measured).

## Coverage

| Count | Value |
|---|---|
| type lists read | 461: 405 `.vi`, 9 `.ctl`, 47 `.lvclass` private data (1 of 48 has none) |
| `TypeDef` descriptors | 485 |
| name does not parse / differs from pylabview | 0 / 0 |
| name parts 1 / 2 / 3 | 181 / 139 / 165 |
| longest name (sum of part bytes) / longest part | 90 / 47 |
| non-ASCII names | 0 |
| inner code 0x50 / 0x16 / 0x17 / 0x08 / 0x07 / 0x70 / 0x06 / 0x03 | 262 / 129 / 16 / 46 / 12 / 10 / 7 / 3 |
| most stored name bytes in one file | 319 |
| most `named_types` rows on a default page, today / with the change | 21 / 22 (cap 64) |
| most class field rows, today / following refnums | 15 / 15 (cap 2000); deepest 5 (cap 8) |

## Choice

No new command or flag. Names go on the existing outputs.

**1. `read-type-list`.** Every descriptor row, `typeid.descriptor` included, gets two keys after `payload`: `typedef`, `typedef_reason`.
Key order: `index, offset, size, header_bytes, flags, type_code, type_label, top_refs, payload, typedef, typedef_reason`.
- Not a TypeDef: both `null`.
- TypeDef: `typedef` = the object `read-heap-values --types` already gives, `{flag, name, inner_code, inner_label}`; `name` is a list of `{length, text}` (non-ASCII: `text: null` plus `hex`).
- Payload that `_typedef` refuses: `typedef: null`, `typedef_reason: "typedef-layout"`. The command does not refuse.
- Budget: `NAMED_PAGE_BYTES` (16384) stored name bytes per page of rows, in row order. A row whose name does not fit has `typedef: null`, `typedef_reason: "name-budget"`; a later smaller one may still fit. `typeid.descriptor` has its own budget.
- A name is shown whole or not at all.

**2. `named_types`** (graph, pane, `read-heap-values --types`, class private data).
- Every 0xF1 descriptor among the page's flat indexes gets a row.
- Inner enum or class with readable names: the row as today. Otherwise `kind: "typedef"`, `count: 0`, `names: []`, `truncated: false` unless the name was cut.
- New key on **every** row, after `typedef`: `typedef_reason`. Order: `flat_index, kind, typedef, typedef_reason, count, names, truncated`.
- `typedef_reason`: `null` (name shown, or not a typedef), `"typedef-layout"` (row with `kind: "typedef"`, `typedef: null`), `"name-budget"` (today's cut; `truncated: true`).
- Caps unchanged: 64 rows, 1024 names, 16384 name bytes. The new rows count toward `total` and can push later rows past 64; `truncated` then says so.

**3. `read-class-private-data`.** A refnum row of kind 1, 8, 17, 18, 25 or 32 has its referenced type as a child:
`child_count` 0 or 1, the child in the next row at `depth + 1`, existing keys, so `typedef_name` shows where the target is or holds a typedef.
- Not followed (`child_count: null`): another kind, or a listed kind whose count is over 1, whose bytes do not fit, or whose index is not lower than the refnum's own. No new refusal; with a listed `refnum_kind`, `null` means the layout did not fit.
- `field_count` is unchanged; `fields.total` grows. `MAX_DEPTH` and `MAX_ROWS` stay; the followed rows count toward both.
- `named_types` and `refnum_classes` cover the new rows' indexes, as for any row.

**Left out.** Referenced types of refnum terminals in graph and pane (for example a queue of a typedef); typedefs that are only members or elements of a terminal's cluster or array; refnum kind 23; `preview_hex` length. A DVR terminal that holds `DVR Contents.ctl` (`Dequeue Timed Out.vi` pane) therefore still has no name there; `read-type-list` on the file does.

## Cost

stdout bytes, default page, today -> with the change (prototype patched in memory; may differ by a few bytes).

| Command | Normal file | Largest measured |
|---|---|---|
| `read-type-list` | `LastAck/Send Last Ack.vi` 20471 -> 23426 | `Providers/AddActor/Support/Add Actor.vi` 83956 -> 96012 (`--limit 1000`: 83957 -> 96013, 174 rows) |
| `read-diagram-graph --heap BDHb` | `Message Priority Queue/Flush.vi` 120882 -> 121532 | `Add Actor.vi` 931369 -> 932384 |
| `read-connector-pane` | `Send Last Ack.vi` 6302 -> 6404 | `tracing/Support/Actor Registry.vi` 8859 -> 9346 |
| `read-class-private-data` | `Message Priority Queue.lvclass` 4090 -> 8873 | `Message Scripter.lvclass` 11591 -> 11718 |

## Test values

Trial rows, all 3-part names unless said. `AE` = `AF` / `Message Enqueuer.lvclass` / `Message Enqueuer.ctl`,
`MP` = `AF` / `Message Enqueuer.lvclass` / `Message Priority.ctl`, `X` = `AF` / `X.lvclass` / `X.ctl`.
`read-type-list`, locator = row `index`:

| Row | File, sha256 | index: expected name |
|---|---|---|
| P25 | `Actor/Stop Autostop Nested Actors.vi` `5e9bcc94c2523e2cfb8263a43f7f2e7f31a622fe74ab97fc3935478b4658a803` | 13: X=Actor; 15: AE; 19: MP |
| P26 | `Actor/Stop Core.vi` `35eafa804963b404a521e32c670de37867c07157523909dd6c44302a4de16a8b` | 9: X=Actor; 11: X=Stop Msg; 13: AE; 26: MP |
| P27 | `LastAck/Send Last Ack.vi` `3f9b7c47ba366ab122e848b783a2f3848054096598c11a0e51097e9713ca8d22` | 10: X=Last Ack; 12: AE. **No MP** |
| P28 | `Stop Msg/Send Emergency Stop.vi` `36e307adcc809888613eef788dc74af4ddf2b11b87ec06ae5aaa24e930580eea` | 9: X=Stop Msg; 11: AE. **No MP** |
| P29 | `Stop Msg/Send Normal or Emergency Stop.vi` `964b84b4f7699fd5c084c8dae1f0e660fd0721246230dcffb2ee0b471b21665b` | 10: X=Stop Msg; 12: AE; 18: MP |
| P30 | `Self-Addressed Msg/Do.vi` `45b85d6c74c961b20c9438e79b119fafee82be129814f7c26ac271f94c0eec08` | 12: MP; 13: 2 parts `Self-Addressed Msg.lvclass` / `Self-Addressed Msg.ctl` |
| P31 | `Specialty Messages/Self-Addressed Msg/Do.vi` `163bd57e549b19b72229816af99742275c379e86d99b6b20e0856dd298100baa` | 12: MP; 13: X=Self-Addressed Msg |

This matches the review (`1556-cold.md`): the 5 VIs whose `Message Priority.ctl` is only in the type table are P25, P26, P29, P30, P31.

D3-D6, expected `DQ` = `AF` / `Message Priority Queue.lvclass` / `DVR Contents.ctl` (inner 0x50). `read-diagram-graph --heap BDHb`,
terminal = node uid `.` position in `terminals` (terminal uid), label `Priority Queue Internals`; `named_types` row of `flat_index`: `kind: "typedef"`, `typedef` DQ.
The `read-type-list` row of the same index gives DQ too. Files under `Message Priority Queue/`:

| Row | File, sha256 | Locator, flat_index |
|---|---|---|
| D3 | `Flush.vi` `4dd4bf593b3d2f1355bf4d8642b24c674389d55f5c64a7ba2c7964b2759caaaf` | 901.1 (1108), 32 |
| D4 | `Priority Dequeue.vi` `b78e96ec61989e41bbfceb4e30e67c79b388fb86e6f5540bb719adc316a77173` | 1302.2 (1314), 31 |
| D5 | `Priority Enqueue.vi` `fba4e174613d28a431f60361ed9c04074ea2e129a84d5bfe3aa8ec85725677a4` | 1374.2 (1483), 28 |
| D6 | `Release Priority Queue.vi` `906630c8a35afc06b5cbc45aa802102589c49f92e0cd5297f75e8f8a3648af36` | 642.0 (648), 34 |

**D7** `Message Priority Queue.lvclass` `b1461a85587554284a3224eec5baf8e76a8f5799fe4eadc32cd2ab275e349a3b`
(inner control sha256 `bc8ef9ace4479d4eb017d0905a0f90a3585e3f4cd277bce275317375b01cb98f`). `read-class-private-data`: `field_count` 1, `fields.total` 10 (today 1):

| depth position | name | flat_index | type, refnum_kind, child_count | typedef_name |
|---|---|---|---|---|
| 0 0 | priority queue | 8 | Refnum, 32, 1 | null |
| 1 0 | Priority Queue Internals | 7 | Cluster, null, 4 | DQ |
| 2 0 | # Waiting | 0 | NumUInt32 | null |
| 2 1 | Buffers | 3 | Array, null, 1 | null |
| 3 0 | queue | 2 | Refnum, 18, 1 | null |
| 4 0 | Message | 1 | Refnum, 30, null | null |
| 2 2 | Wait Msg | 4 | Refnum, 18, 1 | null |
| 3 0 | Message | 1 | Refnum, 30, null | null |
| 2 3 | Wait Prior | 6 | Refnum, 18, 1 | null |
| 3 0 | priority | 5 | NumInt32 | null |

**Cluster typedef on a pane.** `Inspection API/Protected Actor Handle/Create.vi`
`86a67fa19b5bd016abf84a69e716b31dc7b9a720ae7b43fbf7a4fc357f38187b`: slot 10, `This Actor`, `flat_index` 14, `type` `TypeDef`; row 14 is `kind: "typedef"`, name `AF` / `This Actor.ctl`.

**Built payloads** (the 0xF1 payload; nested part `000a40030178` = U32 labelled `x`):

| Case | Hex | Expected |
|---|---|---|
| no name part | `0000000000000000000a40030178` | `name: []`, reason null (nothing is stored) |
| 17 parts | `0000000000000011` + `0161` x 17 + `000a40030178` | `typedef-layout` |
| name past the end | `0000000000000001f0616263000a40030178` | `typedef-layout` |
| non-ASCII | `0000000000000002074c2e6c766c696205e92e63746c000a40030178` | parts `{7, "L.lvlib"}`, `{5, null, hex "e92e63746c"}` |
| 1275 name bytes | 5 parts of 255 | `typedef-layout` (over 1024) |
| page budget | 17 TypeDefs of 4 x 255 name bytes each | first 16 shown, the 17th `name-budget` |

## Design facts

| What | Where |
|---|---|
| name and layout check | `heapvalues._typedef` `src/lvagent/heapvalues.py:349`; returns `(typedef, inner_code, reason)` |
| inner payload | `heapvalues._nested_payload` `:411`; `_descriptor` `:396`; `_text_item` `:252` |
| `named_types` | `_named` `:572` (change), `_name_table` `:590` (change), `named_types` `:625`, `attach_types` `:653` |
| type-list row | `typelist.TypeList.row` `src/lvagent/typelist.py:207`, `type_list` `:311`. `heapvalues` imports `typelist`, so add the keys with a function-level import or move `_typedef`. `attach_types` also calls `row`, but copies only chosen keys |
| label offset walk (unchanged) | `typelist.nested_start` `:91`; it has no 1024-byte limit, `_typedef` does |
| class field walk | `classdata._describe` `src/lvagent/classdata.py:66` (change), `_walk` `:96`, `_rows` `:116` |
| refnum count skip in use | `typelist._after_list` `typelist.py:113`, `_u2p2` `:79` |
| constants | `TYPEDEF_MAX_PARTS` 16 (`typelist.py:30`), `TYPEDEF_MAX_NAME_BYTES` 1024, `NAMED_MAX_ROWS` 64, `NAMED_MAX_NAMES` 128, `NAMED_PAGE_NAMES` 1024, `NAMED_PAGE_BYTES` 16384, `CLASS_MAX_ROWS` 64 (`heapvalues.py:85-90`); `MAX_DEPTH` 8, `MAX_ROWS` 2000 (`classdata.py:20-21`); type-list `MAX_LIMIT` 1000 |
| reasons in force | `typedef-layout` (also a `reading_reason`); refusals `type-list-malformed`, `private-data-too-many-rows` |
| notes text to update | `heapvalues.py:38-84` (`TYPES_NOTES` at 69), `heappane.py:34`, `typelist.py:43` |
| fixture builders | `tests/test_read_heap_typedef_cli.py:45` `typedef(parts, inner, flag, tail, count)`; `tests/test_read_type_list_cases.py:101` `vctp_data`, `:107` `vctp_block`; `tests/test_read_class_private_data_cli.py:55` `lvclass`, `:92` `typedef`; `tests/test_read_refnum_classes_cli.py:30` `refnum`, `:34` `typedef_refnum` |

## Files

- Modules: `src/lvagent/typelist.py`, `src/lvagent/heapvalues.py`, `src/lvagent/classdata.py`, `src/lvagent/heappane.py` (note only).
- New test file: `tests/test_read_typedef_names_cli.py`.
- Docs: `docs/product/cli.md` sections "Reading slice 16: type list" (line 654), "Reading slice 26: type names" (898), "Reading slice 32: class private data" (1052); `docs/product/reading-guide.md:56`.
- Unverified (needs LabVIEW): that the stored qualified name is the file LabVIEW resolves; what LabVIEW calls the refnum kinds.
