# Reader slice 26 measurements: type names (G5 refnum classes, G6 enum items)

Task #1491. Report only; no product change. Native LabVIEW was not run.

## Layout rule

Bytes are the descriptor payload after `[u2p2 size][u8 flags][u8 code]`; integers big-endian. `label` = `[u8 L][L bytes]`, padded to even, present when flag 0x40.

- Typedef 0xF1: `[u32][u32 n][n x pstr][u2p2 S][u8 flags][u8 code][payload]`, `S-4` = bytes left (`heapvalues._typedef`). Apply the rules below to the inner flags/code/payload.
- Enum (code 0x15/0x16/0x17): `[u16 count][count x (u8 L, L bytes)]`, one zero pad if the items block (length bytes included) is odd, `[u8]` (pylabview `prop1`, versions >= 8.0.0.1), label.
- Refnum (code 0x70): `[u16 subtype][body][label]`.
  - 0x1E class instance: `[u16 0][u8 T][T bytes]`, one zero pad if `1+T` is odd, label. The block ends in 0 and is pstrings up to a zero length (library, then class). A block not ending in 0 is one name (pylabview rule, not seen). Below 8.6.1 pylabview reads an extra u32 first (not seen: corpus is 20.0-24.0).
  - 0x08 control refnum: `[u16 n][n x u2p2][u16 flags][u16 hasitem]`, then if hasitem `[4][u32 k][k x pstr]`. All 1143 have hasitem 0: **no name stored**.
- **Unread** (no class name in the bytes read by pylabview, payload is element client indexes or event list): 0x01 DataLog, 0x02 ByteStream, 0x11 Notifier, 0x12 Queue, 0x17 EventReg, 0x19 UserEvent, 0x20 DataValueRef. Not in the corpus, not read: 0x0B Imaq, 0x0E VISA, 0x0F IVI, 0x14 UsrDefined, 0x15 UsrDefndTag, 0x1B Callback, 0x1D TagFlt (these store an ident string), 0x18 DotNet (assembly/type name), 0x07 AutoRef (GUIDs), 0x03-05, 0x09, 0x0D, 0x10, 0x13, 0x1F, 0x21, 0x22.

Second method: pylabview 5f20e23d `VCTP` parse (`LVdatatype.py:1108-1152`, `LVdatatyperef.py:582-610,1126-1163`) over the 415 files: enum item lists equal 352/352 (209 plain, 143 typedef), class name lists 1128/1128, control-refnum lists (all empty) 1143/1143; no difference, no exception.

## Coverage

415 files (versions 20.0: 395, 21.0: 18, 24.0: 2), all flat `VCTP` descriptors, typedefs unwrapped. **0 exceptions** by any cause (file, reader, decoder, pylabview).

| group | descriptors | with a name | without |
|---|---|---|---|
| enum 0x15 / 0x16 / 0x17 (143 of them inside typedef) | 16 / 254 / 82 = 352 | 352 read | 0 unread |
| refnum 0x1E class | 1128 | 1128 (two parts 1021, one part 107) | 0 |
| refnum 0x08 control | 1143 | 0 | 1143 (none stored) |
| refnum 0x01 DataLog (10 typedef) | 281 | - | 281 unread |
| refnum 0x12 / 0x17 / 0x11 / 0x19 / 0x20 / 0x02 | 48 / 21 / 17 / 14 / 7 / 2 | - | 109 unread |

- Enum constants (`read-heap-values --heap BDHb --tag OF__ConstValue --types`, direct enum or typedef of enum): **129** (64 plain, 65 typedef), all with an item name, **0 out of range**. Enum members inside cluster constants are not counted.
- `read-diagram-graph` terminals: class 2249, enum 511, control refnum 3013. Signals by source type: class 955 (all named), enum 205 (115 typedef).
- G5 worked case: `Actor Core.vi` has **21** `Refnum` signals, all class, all two parts under `Actor Framework.lvlib`: `Actor.lvclass` 16, `Message Priority Queue.lvclass` 2, `Message.lvclass` 2, `Message Enqueuer.lvclass` 1.
- G6 worked case: `Actor Core.vi` constant (DCO uid 1779, typeid 70, flat 41, code 0x16) is typedef `Actor Framework.lvlib` / `Registration Mode.ctl`, value 6 -> `Set Actor Core Name`; items `Register Actor`, `Get ID`, `Get Enqueuer`, `Deregister Actor`, `Get Update Event`, `Get All Actors`, `Set Actor Core Name`.

## Label defect

Today `heapgraph.py:136` keeps the first `SL__label` of the `OF__partsList` as `"label class"` and `:258-259` reads it; `heappane.py:30,168` takes the first with `OF__partID` 16 (tag 192). Measured with a patched copy of `heapgraph.graph`, all pages, 415 files:

- `SL__fPTerm` rows: 1655. **10 labels change, in 5 files**, all text to other text. Rows with no part-16 label: **0** (none becomes null).
- Examples (node: old -> new), `Abstract Message Name Dialog.vi`: 10 `Enter a name for the new message.` -> `Name`; 13 `Select a path to the reference method.` -> `Path`; 54 `"\u0000"` -> `Path out`; 55 `"\u0000"` -> `Start Path`. Others: `Add Actor.vi` 80 and `Add Interface Dialog.vi` 63 `Save files to...` -> `Path`; `Get Member Data from Private Data Control.vi` 12 `error out` -> `Traverse Target`; `Reference Method Dialog.vi` 12, 46, 47.
- Reader tests (`test_read_*.py`, patched copy): exactly **2 tests** fail, plus the nested C11 suite run that repeats one of them.
  - `tests/test_read_diagram_graph_cli.py:219` `test_f2_synthetic_graph` (`None != 'x in'`): the fixture label in `s_fp()` (`:91`) has no `OF__partID`; add `s8(192, 16)` to it.
  - `tests/test_read_diagram_graph_cases.py:97` `test_c5_second_method`: the second method `heap_support.second_graph` takes the first label (`tests/heap_support.py:1352`); apply the part-16 choice there.

## Choice

**One spec takes both enum items and class names** (two proven layouts, one decoder, one table). If it passes 25 KB, leave `read-type-list` for the next slice.

A `read-diagram-graph` caller needs, in one call, the class of each refnum wire and the meaning of each enum constant. Names per terminal would repeat (2249 class terminals), so:

- New `heapvalues.named_types(parsed, flats)` -> `{"total", "truncated", "rows": [...]}`; row keys `flat_index`, `kind` (`class`|`enum`), `typedef` (list of text items, or null), `count`, `names` (text items `{"length","text"[,"hex"]}`, `_text_item` form), `truncated`. One row per distinct named `flat_index` on the page, ascending.
- `read-diagram-graph` and `read-heap-values --types`: `types.named_types`; callers join on `flat_index`. `read-connector-pane`: `connector_pane.named_types`.
- Enum constant readings gain `item` (text item, or null when the value is out of range) as the last key of `reading`, set in `attach_types` only; other readings are unchanged.
- `read-type-list`: each row gains `named` (null, or the row above without `flat_index`), so descriptors no terminal uses are reachable.
- Caps: 128 names per row, 64 rows per table, 1024 names and 16,384 name bytes per page, `typedef` parts counted in both, spent in row order. Over a cap: `count` stays true, `names` is cut, `typedef` is null if it does not fit, `truncated` true. Corpus page maxima: 22 rows, 159 names, 2289 bytes; widest enum 67 items.
- Odd bytes (layout check fails): no table row, `named` null, no `item` key; never a refusal.
- **Carried fix**: the part-16 label rule in `heapgraph` (10 labels, 2 tests); if no part-16 label exists the label is null, as in the pane.
- Left out: element types of arrays, clusters, queues, data value refs and events (an array of `Actor` still shows `Array`); enum members inside cluster constants; typedef names of other kinds; control refnum classes (not stored); unread refnum subtypes.

## Cost

Prototype on `Actor Core.vi`, `json.dumps(indent=2)` bytes as the CLI prints (uncommitted scratch scripts, default limit):

| command | stdout now | added |
|---|---|---|
| `read-diagram-graph` | 103,820 | 5,091 (11 rows) |
| `read-connector-pane` | 4,761 | 863 (2 rows) |
| `read-heap-values --types` (BDHb) | 289,539 | 4,755 (9 rows) |
| same, `--tag OF__ConstValue` | 16,673 | 1,165 (1 row) |
| `read-type-list` (58 rows, 15 named) | 31,965 | 8,409 |

`item` adds about 80 bytes per enum constant. Size at the caps (64 rows, 1024 names, 16,384 bytes): the table adds at most 122,519 bytes ASCII, 168,599 non-ASCII, **204,439** all control characters. `read-type-list` with 1000 named rows: at most 304,368 / 350,448 / **386,288** added.

Time: Actor Core graph 0.03 s now; the largest enum a `u16` count allows (65,535 items of 255 bytes, 16,776,963 bytes) decodes in 0.02 s. Decode each distinct `flat_index` once: time stays linear in the input.

## Test values

Paths under `actor-framework/`. Names are shown as text; the output holds text items.

A = `Core/ActorFramework/Actor/Actor Core.vi`, sha256 `135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c`; M = `Providers/ActorMessageMaker/Support/Abstract Message Name Dialog.vi`, `377610a77d0bcbd6ed09dd23651192cf0c2fcd13f9bdfe99ee1cb7f3dfd53180`; N = `Core/ActorFramework/Actor/Count Actors.vi`, `aac561d5d37599302c34778c1f3928ddd86ee6f1ed843a953f948519cde65d27`.

1. G5, `read-diagram-graph A --heap BDHb`: `types.named_types.total` 11, `flat_index` 5, 7, 10, 16, 39, 41, 47, 48, 52, 54, 56; all `class` except 41; 5 = `[Actor Framework.lvlib, Actor.lvclass]`, `count` 2, `typedef` null; 10 = `... Message Priority Queue.lvclass`, 16 = `... Message.lvclass`, 39 = `... Message Enqueuer.lvclass`. Signal 43 source (node 0, uid 120, slot 3, terminal 152) has `flat_index` 5. The 21 class signals: 16/2/2/1 as in Coverage.
2. G6, same output: node 11 (uid 1167), slot 2, terminal 1781: `const.value` = `{form uint16, width 2, body_width 2, value 6, item "Set Actor Core Name"}`; row 41 `enum`, `count` 7, `typedef` `[Actor Framework.lvlib, Registration Mode.ctl]`. `read-heap-values A --heap BDHb --tag OF__ConstValue --types`: row 2 (enclosing DCO uid 1779, `type.requested` 70) has the same `item`.
3. Pane, `read-connector-pane A`: `named_types` rows 5 and 7 (slots 3 `Actor out`, 11 `Actor in`), both `Actor.lvclass`.
4. Enum without typedef and long enum, file M: `read-type-list` row 77 `named` = `enum`, `typedef` null, `count` 3, `[Enabled, Disabled, Disabled and Grayed Out]`; row 58 `count` 67, `typedef` `[lveventtype.ctl]`, names start `Null`, `Timeout`, `Annotation Menu Selection`, end `Value Change`. Constant rows: `read-heap-values` `OF__ConstValue` row 4 (DCO uid 1326, flat 77, value 2) `item` `Disabled and Grayed Out`; row 5 (uid 1488, flat 78, value 0) `Enabled`.
5. No name, file N: `read-type-list` rows 12 (DataLog, payload starts `0001`) and 14 (control refnum, `0008`) have `named` null.
6. Label, `read-diagram-graph M --heap BDHb`: node 54 (uid 617) `label` `Path out`, node 55 (uid 475) `Start Path`; today both are `"\u0000"`.

Synthetic cases for the spec (not measured): value out of range -> `item` null; item list that overruns -> no row; name budget exhausted -> `truncated`.

## Design facts

`src/lvagent/`, current tree:

- `heapvalues.py`: `_text_item(raw)` :228, `_typedef(payload)` :325, `_nested_start(payload)` :356, `_descriptor(parsed, index)` :388 -> `(code, flags, payload)`, `attach_types(raw, blocks, rows)` :532 (add `named_types`, `item`), `values(raw, heap, tag, offset, limit, types=False)` :601; texts :37-65.
- `typelist.py`: `_u2p2(data, pos, what)` :76, `TypeList.row(self, index)` :96 (add `named`; import `heapvalues` inside, it imports `typelist`); LIMITS :31, NOTES :40.
- `heapgraph.py`: LIMITS/RULE :31-52, `_WANTED` :54, label class :136, `_row(ordinal, node, fp_defs)` :247 (label :255-260), `graph(raw, heap, offset, limit)` :273 (calls `attach_types` :373).
- `heappane.py`: `pane(raw, offset, limit)` :204; store the discarded `attach_types` result (:225).

Refusals in force: read 0; usage, `path-not-regular-file` 1; `unsupported-family` 3; rest 2 (`type-list-malformed` from `attach_types`). No new reason.

## Files

Closed list. Edit: the four modules; `docs/product/cli.md` (new slice 26 section; "not decoded" lines :674, :708, :762, :766, :820; slice 24 :836 "Left out"); new `tests/test_read_type_names_cases.py`, `..._cli.py`.

### Carried edits

Names are `tests/test_read_<name>.py`.

- New keys or label (patched copy, failing): `connector_pane_cli`:106; `diagram_graph_cases`:105 and `tests/heap_support.py`:1352; `diagram_graph_cli`:91,219; `heap_constants_cli`:253,427,512 (C11 count); `heap_typedef_cases`:129; `heap_typedef_cli`:94,164,206; `heap_types_cli`:146,169; `type_list_cases`:253,443.
- New cli.md heading shifts `headings[-N]` by one: `diagram_graph_cli`:339; `connector_pane_cli`:236-238; `heap_typedef_cli`:282; `heap_constants_cli`:449; `heap_types_cli`:298; `heap_strings_cli`:300; `heap_cluster_cli`:357; `heap_refnum_cli`:188; `heap_wires_cli`:463.
- Only if that literal text changes: `heap_support.py`:1129,1136,1373,1380; `diagram_graph_cli`:160-342; `type_list_cli`:29; `heap_typedef_cli`:35; `heap_constants_cli`:41-67; `heap_types_cli`:36; `heap_strings_cli`:28-45; `heap_refnum_cli`:174 (`TYPES_NOTES[-1]`, `CONST_LIMITS` ending: edit in place).
- Unaffected: constant-to-itself asserts (`type_list_cases`:665, `heap_typedef_cli`:267); other tests (no `attach_types` or `TypeList.row`); `docs/research/` (history).

Unverified: all LabVIEW behaviour, including what LabVIEW displays for these names.
