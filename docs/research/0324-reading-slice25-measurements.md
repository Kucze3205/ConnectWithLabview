# Reader slice 25 measurements: connector pane

## Slot rule

Corpus: the 415 `actor-framework/` files of `tests/test_read_heap_wires_cases.py` (`rsrc.cache_vi_files()["actor-framework"]`). Evidence is a parser reading of stored bytes (`heapread.walk`), not LabVIEW behaviour.

- Path in `FPHb` (415 of 415, one per file): `SL__rootObject` > `OF__root` > `OF__conPane` (class 127). Its children are `OF__conId` (signed integer, the pattern id) and `OF__cons`, whose attribute **-5** is the slot count.
- Each stored child of `OF__cons` is `SL__arrayElement`, class 500 `SL__ConpaneConnection`, with exactly one child `OF__ConnectionDCO`; the DCO is that child's **uid** (attribute -3). Slot = attribute **-6** if present, else previous + 1; the first is 0. Empty slots have no element.
- The DCO uid resolves to exactly one `SL__fPDCO` in the same `FPHb` (1,564 of 1,564). On it: `OF__typeDesc` (typeid, resolved by `heapvalues.attach_types`), `OF__objFlags`, `OF__conNum`, `OF__ddo` (the control). The label is the `SL__label` in the ddo's `OF__partsList` whose `OF__partID` is **16** (`NAME_LABEL`, pylabview `LVparts.py:38`). Part 82 is `CAPTION` (`:104`); it comes **first** in 18 controls, so "first label child" (heapgraph's `label class`) is the wrong rule here.
- Direction: bit 0 of the fPDCO's `OF__objFlags` set = indicator (output), clear = control (input). pylabview sets it that way (`modRSRC.py:1418-1420`, its construction logic, not a spec); callers agree 1,617 of 1,617 (below).

Check against `OF__conNum`: stored and equal to the slot 1,318 times, **different 0 times**, absent 246 times, **all 246 at slot 0** (absent reads as 0; pylabview says the same, `modRSRC.py:730-731`). The 159 `SL__fPDCO` not listed in a pane all store -1. So there are no exceptions among 1,564 slots. Also 0 cases of: -6 stored but equal to previous + 1, -6 not increasing, slot >= -5, one DCO in two slots.

**Unverified (no LabVIEW was run):** that slot numbers, `conId`, the direction bit and `slot_count` mean what LabVIEW's connector pane shows; behaviour outside this corpus family and these save versions.

## Coverage

| item | count |
|---|---|
| files / with a pane / with >= 1 connected slot | 415 / 415 / 380 |
| patterns (`conId`: slot count: files) | 4815: 12: 412; 4812: 8: 2; 4801: 2: 1 |
| slots / connected / empty | 4,962 / 1,564 / 3,398 |
| connected slots with a control, a `NAME_LABEL`, a type label | 1,564, 1,564, 1,564 |
| files with two slots of equal label (label is not a key) | 7 |
| stored save versions (`LVSR`): 20.0 / 21.0 / 24.0 | 395 / 18 / 2 files |

Nothing inside a pane stays unjoined. Labels are all ASCII, none over 128 bytes.

Caller join: every `BDHb` call node (`SL__iUse` 760, `dynIUse` 73, `polyIUse` 37, `callParentDynIUse` 14 = 884, in 253 callers). Terminals from `heapgraph.graph` (`slot` is `term_index`). Callee file = the `.vi/.vim` path in the caller's `LIbd` link entries (`linkinfo.read_link_entries`, relative path resolved: each leading `""` goes one level up) whose file name equals the node's label.

| calls | count |
|---|---|
| joined to a corpus file (all `SL__iUse`) | 423 |
| callee outside the corpus: `<vilib>` / `<resource>` / `<userlib>` / missing relative file | 289 / 51 / 24 / 1 |
| label names no linked file: `dynIUse` 73, `callParentDynIUse` 14 (no path entry for the method), `iUse` 5 | 92 |
| two linked files share the name | 4 |

Joined calls: node terminal count equals the callee slot count 423 of 423. Of 5,066 terminals, 3,159 are on empty callee slots, **all `Void` and unwired**; 1,907 have a callee slot (1,617 wired). Type label agrees on 1,904. The **3 disagreements** have one cause: an unwired caller terminal stores `Void` where the callee slot 7 (`App Inst`) is `Refnum` (three callers of `Resolve Symbolic Paths.vi`, slot 7). No wired terminal disagrees or lacks a callee slot. Direction: wired `sink` with bit clear 984, wired `source` with bit set 633, any other combination 0.

Not measured: dynamic-dispatch calls (the caller must pick the class), `vi.lib` callees (absent, stay unnamed).

## Choice

**Command.** `read-connector-pane FILE --expect-sha256 HEX [--offset N] [--limit N]` (limit 1 to 1000, default 200). No `--heap`: the pane is only in `FPHb`; this departs from the digest's `read-X FILE --heap H` form.

**Callee lookup is the caller's job.** The command takes the callee file. The agent finds it with `read-link-entries` on the caller (the path whose file name is the node label) and joins `rows[].slot` to the node's terminal `slot` from `read-diagram-graph`. Doing it inside the command would mean reading other files; `vi.lib` and dynamic-dispatch calls cannot be resolved that way (Coverage).

**Result key** `connector_pane`: `selected` (`FPHb`), block/version/compression/framing keys as `diagram_graph`, `rule`, `summary` `{connected}`, `con_id` and `slot_count` (raw, or null), and the page `slots` `{total_rows, offset, limit, returned, next_offset, text_limit, rows}`.

**Row**, one per stored (connected) slot, in stored order: `slot`, `dco` (uid), `ddo_class`, `label`, `label_hex`, `label_truncated`, `type` (type label), `flat_index` (for `read-type-list`), `direction` (`"control"` / `"indicator"` from bit 0, null without the flags), `obj_flags` (raw integer).

**Empty slots** have no element and get no row: they are the numbers below `slot_count` not listed. Rows for them would make the output size follow an untrusted integer. The pattern id is only the raw `con_id`; no geometry.

**Odd content** is null or a row, never a refusal: no `OF__conPane` gives null `con_id`/`slot_count` and no rows; a DCO uid with no `SL__fPDCO` gives a row with `slot` and `dco` only; repeated uid or second pane: the first wins; repeated or out-of-range slot: the row as computed.

**Left out:** default value (`read-heap-values`), `CAPTION`, controls not on the pane, description, the required/recommended/optional wiring flag (no byte identified), type detail beyond the label.

**Collection:** two walks. Walk 1 reads the pane, counts all elements and keeps only the page's `(slot, dco)`; walk 2 reads only the `SL__fPDCO` records with those uids. Memory follows the page, not the heap.

## Cost

Prototype (session artifact `proto.py`, matches the corpus scan on 415 of 415 files), synthetic `FPHb` inside `Actor Core.vi` (real `VCTP`/`DTHP`), exactly 2,000,000 entries, page of 1,000 rows, this runner, one run each.

| heap | heap bytes | time | peak RSS | row JSON (`indent=2`) |
|---|---|---|---|---|
| 1,000 controls, each a 257-byte label of control bytes, rest filler | 4,295,018 | 2.89 s | 40 MB | 1,801,930 bytes |
| 661,997 pane elements, labels of non-ASCII bytes | 9,582,998 | 5.36 s | 51 MB | 777,932 bytes |

The worst page is the first kind: a 256-byte ASCII control-character label escapes to 1,536 characters. The product nests deeper and adds an envelope, so a test can bound that page's stdout at **2,200,000 bytes** (estimate with margin, to confirm in the test). A 16 MiB heap with fewer, larger entries was not timed; the corpus (415 files) scans in about 1 s.

Callees of `Actor Core.vi` (6 distinct; `Stop`, `Actor Registry`, `Read Self Enqueuer`, `Priority Dequeue` by link path; `Handle Error`, `Receive Message` are `dynIUse`, taken from the same folder by hand): 2 to 11 rows each, row JSON 755 to 3,668 bytes, **11,657 bytes together**. With an envelope near `read-diagram-graph`'s empty one (5,809 bytes, an estimate for the new command) the six outputs are about 47 KB.

## Test values

Paths under `actor-framework/`; all `con_id`/`slot_count` raw. Row notation: `slot label | type | I(ndicator) or C(ontrol) | ddo class | dco | obj_flags | flat_index`.

1. Callee of the worked call (`Actor Core.vi` node 24, sha256 `135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c`, wired slots 0 source, 2 source, 4 source, 11 sink): `Core/ActorFramework/Message Priority Queue/Priority Dequeue.vi`, sha256 `b78e96ec61989e41bbfceb4e30e67c79b388fb86e6f5540bb719adc316a77173`, 4815, 12 slots, 8 rows:
   - `0 error out | Cluster | I | SL__stdClust | 1229 | 66049 | 3`
   - `1 timed out? | Boolean | I | SL__stdBool | 1990 | 66049 | 4`
   - `2 element | Refnum | I | SL__udClassDDO | 847 | 66049 | 5`
   - `3 Priority Queue out | Refnum | I | SL__udClassDDO | 698 | 66049 | 6`
   - `4 priority | NumInt32 | I | SL__stdNum | 737 | 66049 | 7`
   - `8 error in (no error) | Cluster | C | SL__stdClust | 1173 | 66048 | 9`
   - `9 timeout in ms (-1) | NumInt32 | C | SL__stdNum | 466 | 66048 | 10`
   - `11 Priority Queue in | Refnum | C | SL__udClassDDO | 589 | 65664 | 11`
2. Caption before name label (empty caption; `label` must be the name): `Providers/ActorMessageMaker/Support/Abstract Message Name Dialog.vi`, sha256 `377610a77d0bcbd6ed09dd23651192cf0c2fcd13f9bdfe99ee1cb7f3dfd53180`, 4815, 12, 5 rows: `(0, Path out, Path, I)`, `(1, Cancelled?, Boolean, I)`, `(2, Name, String, I)`, `(3, Use Reference Method out, Boolean, I)`, `(8, Start Path, Path, C)`.
3. Other pattern, gaps in -6: `Core/ActorFramework/Actor/Handle Last Ack Core.vi`, sha256 `76488862cf3f78d1f03dcccb5eecad7abfbf83e210470c4ac8260f0b29f332d2`, 4812, 8, 5 rows: `(0, error out, Cluster, I)`, `(3, Actor out, Refnum, I)`, `(4, error in (no error), Cluster, C)`, `(6, Last Ack, Refnum, C)`, `(7, Actor in, Refnum, C)`.
4. Empty pane: `Tooling/Run all tests.vi`, sha256 `2837e001b12bfdfb03a759ab54d8d5c94b36340cadcf83142145b48386e033a3`, 4815, 12, 0 rows.

Corpus totals for an [env] test: 415 files read; 1,564 rows = 655 indicators + 909 controls; `slot_count` sum 4,962; slot equals `OF__conNum` (absent = 0) on every row, by a separate parse.

## Design facts

**Reuse** (`src/lvagent/`):
- `heapread.py:101` `walk(h, cap=None)` yields `(index, start, end, depth, scope, tag, form, name, size, pairs, body)`
- `heapread.py:249` `select_block(raw, blocks, heap)`; `:224` `decompress(payload, heap) -> (h, declared)`; `:36` `Stop`
- `rsrcread.py:40` `parse(raw)`; `:122` `save_versions(raw, blocks)`; `:34` `Refusal`
- `heapnames.py:1327` `class_name(carrier_tag, value)`
- `heapvalues.py:532` `attach_types(raw, blocks, rows)`; row `{"kind":"typeid","state":"decoded","value":{"typeid":n}}` gets `row["type"]["type_label"|"flat_index"]`
- `heapgraph.py:273` `graph`, `:423` `read_diagram_graph`: template for heap errors and check order; `:195` `_text` shape of the three label keys, `TEXT_LIMIT` 256 (`:22`); `xmlread.py:139` `_finish`

**Traps:** name label = `OF__partID` 16, direct `SL__label` child of ddo `OF__partsList` (parts have inner text such as `OFF`); `OF__text` resolves only under a textRec of class 1; `OF__conNum` is not the rule, the pane list is.

**Files** (closed):
1. `src/lvagent/heappane.py` new.
2. `src/lvagent/cli.py`: import (`:17`), `PANE_COMMANDS` last in `READ_COMMANDS` (`:35-39`), parser placed after `:570-586`, new-result branch (`:606`), dispatch (`:661`).
3. `src/lvagent/xmlread.py:52` `new_result`: flag `connector_pane`, new last key.
4. `docs/product/cli.md`: new last section after `## Reading slice 24: diagram graph` (`:834`).
5. `tests/heap_support.py`; new `tests/test_read_connector_pane_cli.py` [fix], `tests/test_read_connector_pane_cases.py` [env].
6. `headings[-N]` becomes N+1: `test_read_diagram_graph_cli.py:336-337`, `test_read_heap_refnum_cli.py:188`, `_wires_cli.py:463`, `_cluster_cli.py:357`, `_typedef_cli.py:282`, `_strings_cli.py:300`, `_constants_cli.py:449`, `_types_cli.py:298`.
7. `READ_COMMANDS[-N]` becomes N+1: `test_read_link_entries_cli.py:106`, `test_read_type_list_cli.py:155-156`.
8. Unknown-command message gains `, read-connector-pane`: `test_read_link_entries_cli.py:110`, `_type_list_cli.py:160`, `_compare_heap_cli.py:145`, `_read_heap_refs_cli.py:132`, `_read_heap_values_cli.py:141`, `_read_refs_cases.py:351`. Unaffected: `_read_heap_wires_cli.py:451` (inner substring).
9. C11 `test_read_heap_constants_cli.py:525-530`: add the two new files to `s` and `f`.

**Refusals** (no new reason; as `read_diagram_graph`): `path-not-regular-file` and usage exit 1; `unsupported-family` 3; `file-too-large`, `original-hash`, container, `heap-*` (`FPHb`), type-list reasons 2; read 0. No partial list.
