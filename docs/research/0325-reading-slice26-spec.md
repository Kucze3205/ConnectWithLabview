# Reader slice 26: type names

Source of every count, rule and value: `docs/research/0325-reading-slice26-measurements.md` (cited `M§<section>`). Native LabVIEW was not run; a reading is a byte rule, not LabVIEW's meaning (#1086).

## Scope

- Stored names of two descriptor kinds: enum items (codes 0x15, 0x16, 0x17) and class names of class refnums (code 0x70, subtype 0x1E), direct or inside one TypeDef (0xF1). Corpus: 352 enums and 1128 class refnums, all named, 0 exceptions (M§Coverage).
- Shown in `read-diagram-graph`, `read-connector-pane`, and `read-heap-values --types`. Enum constants also get the chosen `item` (129 in the corpus, none out of range, M§Coverage).
- Correction of the front panel terminal label in `read-diagram-graph`: 10 labels in 5 files change (M§Label defect).
- Both name kinds are in this slice; `read-type-list` is left for the next one (the spec passed 25 KB, M§Choice). No new command, flag, refusal reason or exit code. Everything else is in `## Gaps`.

## Interface

### Name layout

Input: the flat VCTP descriptor `flat_index` as `(code, flags, payload)` (`heapvalues._descriptor`). Integers are big-endian. A `pstr` is `[u8 n][n bytes]`. The result is "named" `(kind, typedef, names)`, `names` a list of raw byte strings, or "not named" (M§Layout rule).

1. **TypeDef.** If `code` is 0xF1: `_typedef(payload)` must give `reason` None, else not named. `code` becomes its inner code, `payload` becomes `_nested_payload(payload)`, and `typedef` is its `name` list (text items). Only one level: an inner code 0xF1 is not named. Otherwise `typedef` is null.
2. **Enum**, `code` 0x15, 0x16 or 0x17: the payload holds at least 2 bytes; `count` = u16 at 0; then `count` pstr, each wholly inside the payload, else not named. `count` 0 is named with no names. `kind` `enum`, `names` = the items in stored order. The bytes after the last item (pad, one u8, label) are not read or checked.
3. **Class**, `code` 0x70: the payload holds at least 5 bytes; bytes 0-1 are `00 1E` (subtype); bytes 2-3 are `00 00`; `T` = byte 4, `T` >= 1 and `5 + T` <= payload length; `block` = the next `T` bytes; bytes after it (pad, label) are not read.
   - If the last byte of `block` is 0: read pstr from the start of `block` until a length byte 0. Not named when a pstr overruns `block`, when `block` ends before a length byte 0, or when there is no part. Bytes after that 0 are ignored. `names` = the parts (library, then class).
   - Else `names` = `[block]` (pylabview's rule, not seen in the corpus).
   - `kind` `class`.
4. Every other code or subtype is not named.

Not named is never a refusal: no table row, no `item` key (M§Choice).

A **text item** is what `_text_item` returns: `{"length", "text"}` for ASCII, else `{"length", "text": null, "hex"}` (keys in the order `length, text, hex`).

### Caps and the named row

Constants in `heapvalues`: 128 names per row, 64 rows per table, 1024 names and 16,384 name bytes per page (M§Choice). Bytes are the stored lengths. A table row has the keys, in order: `flat_index`, `kind`, `typedef`, `count`, `names`, `truncated`.

The two page budgets (names, bytes) start full for each table and are spent in row order. Per row:

1. `typedef`: if all its parts fit in both remaining budgets, keep the list and spend one name and its length per part. Else `typedef` is null, nothing is spent for it, and `truncated` is true.
2. `names`: take names in stored order while the row holds fewer than 128, at least one page name remains and the name's length fits the remaining bytes. Stop at the first that does not. Spend each one taken.
3. `count` is the true number of names (enum items or class parts). `truncated` is true if `names` is shorter than `count` or the typedef did not fit.

`typedef` parts do not count toward the 128 of a row.

### Functions

- `heapvalues.named_types(parsed, flats)` -> `{"total", "truncated", "rows"}`. `flats` is any iterable of flat indexes, None and repeats allowed. `rows`: one per distinct named index, ascending, at most 64. `total` is the number of distinct named indexes before the 64-row cap. `truncated` is true if `total` > `len(rows)` or any row is truncated. A dropped row spends nothing.
- `attach_types(raw, blocks, rows)`: the returned `types` object gets `named_types` as its last key (after `notes`), over the joined `flat_index` of **every** row passed in (all `typeid` and `const` rows of the page).
- `attach_types`, `item`: for a `const` row whose `reading` is not null and whose descriptor (direct or through 0xF1) is a named enum, add `item` as the **last** key of `reading`: the text item of the item at index `value` if `0 <= value < count`, else null. It is read from the full item list, not the capped one, and spends no budget. Cluster readings and their elements get no `item`. Every other reading is unchanged.
- `heappane.pane`: keep the `types` object that `attach_types` returns (today discarded) and add `connector_pane.named_types = types["named_types"]` as the last key, after `slots`.
- `heapgraph.graph`: no change for names; its `types` object is that of `attach_types`, and `const.value` carries `item`. An `item` cannot push a constant over `CONST_JSON_LIMIT` (8192): it adds at most 255 name bytes.

Result keys that change, in order:

| command | object | keys |
|---|---|---|
| `read-diagram-graph`, `read-heap-values --types` | `types` | `vctp_block, dthp_block, heap_slice, flat_count, top_count, notes, named_types` |
| `read-connector-pane` | `connector_pane` | `selected, block, save_versions, compression, framing, rule, summary, con_id, slot_count, slots, named_types` |
| enum constant | `reading` | `form, width, body_width, value, item` |

A caller joins `terminals[].flat_index` or `slots.rows[].flat_index` with `named_types.rows[].flat_index`. Without `--types`, `read-heap-values` output is byte-identical to today's.

### Label correction (M§Label defect)

Today `read-diagram-graph` takes the first `SL__label` of the `OF__partsList` of a front panel terminal (`SL__fPTerm`). Rule: take the first `SL__label` in that `OF__partsList` whose `OF__partID` (its first such child, a signed big-endian integer of 1 to 4 bytes) is 16; `label`, `label_hex`, `label_truncated` come from its `OF__textRec`. **Without such a label the label is null** (as with no label today), as in `read-connector-pane`. Other node classes are unchanged. `OF__partID` must join `_WANTED`, and the choice must be made after the label's children are read, not when the label opens.

### Fixed texts

`heapgraph.RULE["label"]` (the other entries and `heapgraph.LIMITS` are unchanged):

> stored text, ASCII as a string, otherwise hex; the first 256 bytes; of a front panel terminal the first SL__label with OF__partID 16 in the OF__partsList of the DCO's OF__ddo, null without one

`heappane.LIMITS`, `heappane.RULE` and `heapvalues.LIMITS` are unchanged: none says that a name is undecoded.

`heapvalues.TYPES_LIMITS` (the words `join rule`, `TD_FULL_TYPE`, `not claimed`, `flags`, `payloads` must keep this order; `test_read_heap_types_cli.py` checks it):

> With --types a type is the parser's join rule (DTHP count and index shift, then the top list) checked against the file; the label is pylabview's TD_FULL_TYPE name and not a LabVIEW type name. The node a row types (its parent) and the meaning of a TypeID are not claimed. Descriptor flags are not decoded, and of descriptor payloads only what named_types, item and the sentences on constants below state is read. named_types gives the item names of an enum, the class name of a class refnum and the name parts of the TypeDef around one of these, and item gives the item of an enum constant: the parser's byte rule on stored bytes, not LabVIEW's meaning; no class, library or file is claimed to exist.

`heapvalues.CONST_LIMITS`: two substring replacements, nothing else:

| old | new |
|---|---|
| `the typedef flag and the nested descriptor payload are not decoded.` | `the typedef flag is not decoded.` |
| `its first 2 bytes, a Refnum` | `its first 2 bytes, and the class name that named_types gives, a Refnum` |

`heapvalues.TYPES_NOTES`: replace the item `flags and descriptor payloads are not decoded` with `flags are not decoded; of a descriptor payload only what limits states is read`. No item is added or moved.

## Refusals

Unchanged (M§Design facts): a read is 0; `usage` and `path-not-regular-file` 1; `unsupported-family` 3; the rest 2 (`type-list-malformed` from `attach_types`). No new reason. A descriptor that fails the name layout is never a refusal. Out of range value: `item` null. Over a cap: `truncated` true with the true `count`.

## Cost bound

- Time is linear in the input: decode each distinct `flat_index` once per command (memo), keep raw slices, make text items only for what is printed and for the one chosen `item`. The largest enum a u16 count allows (65,535 items of 255 bytes, 16,776,963 bytes) decodes in 0.02 s (M§Cost). Do not decode a descriptor again for each constant that uses it.
- Added stdout on `Actor Core.vi` at the default limit (M§Cost): graph 5,091 bytes (11 rows), pane 863 (2), `read-heap-values --types` 4,755 (9), with `--tag OF__ConstValue` 1,165 (1). Page maxima in the corpus: 22 rows, 159 names, 2,289 bytes; widest enum 67 items.
- At the caps (M§Cost): the table adds at most 204,439 bytes (all control characters; 122,519 ASCII). `item` adds about 80 bytes per enum constant.
- The named worst page is a `read-heap-values --types` page with a table at all three caps; `test_f8` asserts that the table adds at most **204,439** bytes.

## Tests

The second method is a separate parse written in the test, never the product's decoder. Do not take expected values from command output.

### [env] `tests/test_read_type_names_cases.py`

One class `Corpus(unittest.TestCase)`; its `setUpClass` raises `unittest.SkipTest` when `rs.cache_root() is None` (as `test_read_diagram_graph_cases.py`). Files are under `rs.cache_root() / "actor-framework"`, sha256 asserted first (M§Test values):

| id | path | sha256 |
|---|---|---|
| A | `Core/ActorFramework/Actor/Actor Core.vi` | `135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c` |
| M | `Providers/ActorMessageMaker/Support/Abstract Message Name Dialog.vi` | `377610a77d0bcbd6ed09dd23651192cf0c2fcd13f9bdfe99ee1cb7f3dfd53180` |
| N | `Core/ActorFramework/Actor/Count Actors.vi` | `aac561d5d37599302c34778c1f3928ddd86ee6f1ed843a953f948519cde65d27` |

`parsed(path)` is `typelist.parse_vctp` of the decompressed `VCTP` block, obtained as `attach_types` does. Below, names are shown as strings; assert the text items (`{"length", "text"}`). `AF` = `Actor Framework.lvlib`.

1. `test_e1_class_names` (M§Test values 1, M§Coverage): `read-diagram-graph A --heap BDHb`: `types.named_types` has `total` 11, `truncated` false, `flat_index` 5, 7, 10, 16, 39, 41, 47, 48, 52, 54, 56; `kind` `class` except 41 (`enum`). Row 5: `typedef` null, `count` 2, `names` [AF, `Actor.lvclass`]; rows 10, 16, 39: [AF, `Message Priority Queue.lvclass`], [AF, `Message.lvclass`], [AF, `Message Enqueuer.lvclass`]. The terminal with `signal` 43 and `role` `source` (node 0, uid 120, slot 3, terminal uid 152) has `flat_index` 5. Over the terminals with `role` `source` whose row is `class` (21 signals), the last name counts: `Actor.lvclass` 16, `Message Priority Queue.lvclass` 2, `Message.lvclass` 2, `Message Enqueuer.lvclass` 1.
2. `test_e2_enum_constant` (M§Test values 2): same output, node 11 (uid 1167), slot 2, terminal uid 1781: `const.value` == `{"form": "uint16", "width": 2, "body_width": 2, "value": 6, "item": {"length": 19, "text": "Set Actor Core Name"}}`. Row 41: `count` 7, `typedef` [AF, `Registration Mode.ctl`], `names` `Register Actor`, `Get ID`, `Get Enqueuer`, `Deregister Actor`, `Get Update Event`, `Get All Actors`, `Set Actor Core Name`. `read-heap-values A --heap BDHb --tag OF__ConstValue --types`: the row with `type.flat_index` 41 and `reading.value` 6 (DCO uid 1779, `type.requested` 70) has the same `item`.
3. `test_e3_pane` (M§Test values 3): `read-connector-pane A`: `named_types.total` 2, rows `flat_index` 5 and 7, both ending `Actor.lvclass`; they are the `flat_index` of slots 3 (`Actor out`) and 11 (`Actor in`).
4. `test_e4_enum_items` (M§Test values 4): `heapvalues.named_types(parsed(M), [77, 58])`: rows 58 then 77. Row 77: `kind` `enum`, `typedef` null, `count` 3, `names` [`Enabled`, `Disabled`, `Disabled and Grayed Out`]. Row 58: `count` 67, `typedef` [`lveventtype.ctl`], `names` start `Null`, `Timeout`, `Annotation Menu Selection`, end `Value Change`. `read-heap-values M --heap BDHb --tag OF__ConstValue --types`: the row with `type.flat_index` 77 (DCO uid 1326, value 2) has `item` `Disabled and Grayed Out`; 78 (uid 1488, value 0) `Enabled`.
5. `test_e5_no_name` (M§Test values 5): `named_types(parsed(N), [12, 14])` (12 is a DataLog, payload starts `0001`; 14 a control refnum, `0008`): `total` 0, `rows` [].
6. `test_e6_labels` (M§Test values 6, M§Label defect): `read-diagram-graph M --heap BDHb --limit 1000`: the `SL__fPTerm` row uid 617 has `label` `Path out`, uid 475 `Start Path` (both `"\u0000"` today).
7. `test_e7_second_method` (M§Layout rule): for A, M, N, a test-side decoder written from `## Interface` over the decompressed VCTP agrees, for every flat index `i` of `parsed`, with `named_types(parsed, [i])`: not named <-> `rows` []; else same `kind`, `typedef`, `count`, and `names` equal or, when `truncated`, a prefix.

### [fix] `tests/test_read_type_names_cli.py`

Expected values follow from `## Interface` on hand-built bytes (M§Layout rule; caps M§Choice; `item` M§Choice; label M§Label defect). Builders (import `test_read_heap_constants_cli as base`, `test_read_heap_typedef_cli as tdc`, `test_read_diagram_graph_cli as dg`, `test_read_connector_pane_cli as cp`):

```python
def pstr(s): return bytes([len(s)]) + s
def label(s=b"e"): return pstr(s) + bytes((1 + len(s)) & 1)
def enum_payload(items, count=None):
    block = b"".join(map(pstr, items))
    return struct.pack(">H", len(items) if count is None else count) + block + bytes(len(block) & 1) + b"\x00" + label()
def class_payload(block):   # block: e.g. pstr(lib) + pstr(cls) + b"\x00"
    return b"\x00\x1e\x00\x00" + pstr(block) + bytes((1 + len(block)) & 1) + label()
def enum(items, code=0x16):   # base.desc needs wide=True from 0x8000 bytes
    p = enum_payload(items)
    return base.desc(code, 0x40, p, len(p) + 4 >= 0x8000)
def klass(*parts): return base.desc(0x70, 0x40, class_payload(b"".join(map(pstr, parts)) + b"\x00"))
def tenum(parts, items): return tdc.typedef(parts, tail=tdc.nested(0x16, enum_payload(items)))
```

`read-heap-values` files: a subclass of `tdc.Typedefs`, `self.built_cases([(descriptor, body), ...])` (case i is flat i); run with `self.read(path, "BDHb", "--types", "--tag", "OF__ConstValue")`; the table is `result["heap_values"]["types"]["named_types"]`.

1. `test_f1_item`: `enum([b"A", b"Bb"])` with bodies `00 01` -> `item` {2, `Bb`}, keys `form, width, body_width, value, item`; `00 05` -> `item` null; `02` -> `reading` null (`width-mismatch`), so no `item`. `tenum([b"L.lvlib", b"E.ctl"], [b"A", b"Bb"])` with `00 00` -> `item` {1, `A`}, and its table row has `typedef` [`L.lvlib`, `E.ctl`]. `enum([b"A\xe9"])` with `00 00` -> `{"length": 2, "text": null, "hex": "41e9"}`.
2. `test_f2_table`: cases `klass(b"L.lvlib", b"C.lvclass")`, `enum([b"A"], 0x15)`, `tenum([b"E.ctl"], [b"B"])`, `base.desc(0x03)`, `base.desc(0x70, 0, b"\x00\x08" + bytes(6))`, `base.desc(0x70, 0, b"\x00\x01")`, each with body `00 00`. `total` 3, `truncated` false, rows for flats 0, 1, 2 asserted as whole dicts with key order.
3. `test_f3_layout`: not named (no table row, no `item`, exit 0): `base.desc(0x16)` (empty); `base.desc(0x16, 0, enum_payload([b"A"], count=9)[:4])`; class blocks with payload `00 1E 00 00 00` (`T` 0), `class_payload(b"\x05ab\x00")` (overrun), `class_payload(b"\x01\x00")` (the pstr takes the final 0), `class_payload(b"\x00")` (no part), bytes 2-3 `00 01`. Named: `class_payload(b"name")` -> one name `name`; `enum([])` with `00 00` -> `count` 0, `item` null.
4. `test_f4_caps`: an enum of 129 items `b"x"` -> `count` 129, 128 names, row and table `truncated`; body `00 80` (index 128) still has its `item` (all other f4 bodies are `00 00`). Nine `enum([b"x"] * 128)` -> rows 0-7 have 128 names, row 8 `names` [] with `count` 128, `truncated` true. Two `enum([b"x" * 255] * 128)` -> row 0 has 64 names (16,320 bytes), row 1 none; a third case `tenum([b"T" * 200], [b"A"])` -> `typedef` null, `names` [`A`], `truncated` true (64 bytes remain). 65 descriptors `enum([b"A"])` -> `total` 65, 64 rows, `truncated` true.
5. `test_f5_pane`: a copy of `cp.built(h)` with `vctp_data([klass(b"C.lvclass")], [0])`, `dthp(1, 1)`; one `cp.elem` slot whose `cp.fpdco` has `typeid` 1: `list(connector_pane)` == `cp.PANE_KEYS` (which ends `named_types`), `named_types.rows[0]["flat_index"]` == the slot row's `flat_index` == 0.
6. `test_f6_graph`: a copy of `dg.built(dg.s_bd(), dg.s_fp())` with descriptors `[klass(b"C.lvclass"), enum([b"A", b"B"])]`: `named_types` flats == the sorted distinct non-null `flat_index` of all page terminals, kinds `class` for 0 and `enum` for 1; `list(types)[-1]` == `named_types`.
7. `test_f7_label` (M§Label defect): `fp = hs.forest(dg.obj(18, 71, dg.s8(283, 2), ddo))` with `ddo = dg.obj(80, 72, dg.lst(194, A, B), tag=52)`, `A = dg.obj(10, 74, dg.s8(192, 1), dg.rec(b"caption"))`, `B = dg.obj(10, 73, dg.s8(192, 16), dg.rec(b"x in"))`; read `dg.built(dg.s_bd(), fp)`: the `SL__fPTerm` row has `label` `x in`. With only `A`: `label` null.
8. `test_f8_worst_page` (M§Cost): 64 cases `(enum([b"\x01" * 16] * 16), b"\x00\x00")` (64 rows, 1024 names, 16,384 name bytes). `stripped` = a copy of the result with `named_types.rows` set to []: `len(json.dumps(result, indent=2)) - len(json.dumps(stripped, indent=2)) <= 204439`; 64 rows, none `truncated`.
9. `test_f9_texts_docs`: a `--types` result carries the texts of `### Fixed texts`; the last `## ` heading of `docs/product/cli.md` is `## Reading slice 26: type names`.

### C11 suite counts

C11 is in `tests/test_read_heap_constants_cli.py`. Today it expects `865 + f` tests and `73 + s` skips; the two added lines (`### Carried edits`) add `s` 1 (class `Corpus`) and `f` 9.

Today's totals were run on the current tree for this spec (`python3 -B -m unittest discover -s tests`); they equal slice 25's expected totals.

| run | today | after slice 26 |
|---|---|---|
| with `LABVIEW_ENVIRONMENT` | `Ran 1037`, OK | `Ran 1053` (1037 + 9 + 7) |
| without | `Ran 951`, skipped 85 | `Ran 960` (951 + 9), skipped 86 |

## Files

Closed list (M§Files).

| file | change |
|---|---|
| `src/lvagent/heapvalues.py` | name layout, caps, `named_types`, `item`, `TYPES_LIMITS`, `CONST_LIMITS`, `TYPES_NOTES` |
| `src/lvagent/heapgraph.py` | part-16 label, `RULE["label"]` |
| `src/lvagent/heappane.py` | `named_types` |
| `docs/product/cli.md` | as below |
| `tests/test_read_type_names_cases.py`, `tests/test_read_type_names_cli.py` | new |
| the test files of `### Carried edits` | as below |

`docs/product/cli.md`:

- New last section `## Reading slice 26: type names`: the three commands, the keys, caps, `item`, the label correction, `M§Coverage` counts, and `## Gaps` as "Left out"; no LabVIEW was run.
- `**Limits text.** With the flag`: `descriptor flags and payloads are not decoded` -> `descriptor flags are not decoded, and of descriptor payloads only what named_types, item and the constant sentences state is read`.
- `**`heap_values.types` and `limits`.**`: `the typedef flag and the nested descriptor payload are not decoded.` -> `the typedef flag is not decoded.`
- `**Not verified.** No LabVIEW run. The `flag``: after `numbers with no LabVIEW meaning` add `(slice 26 gives an enum's stored item name in item)`.
- Slice 23, `the rest of the payload is not decoded.` -> `of the rest, only the class name that slice 26 gives is decoded.`
- Slice 24, `flags and enum item names.` -> `flags; enum item names are given since slice 26.`; add that a front panel label is the part-16 one.

### Carried edits

Files are `tests/test_read_<name>.py`; `heap_support.py` is `tests/heap_support.py`. Line numbers are today's (M§Files; lines re-read for this spec).

New keys and `item`:

| file:line | old | new |
|---|---|---|
| `connector_pane_cli`:25 (`PANE_KEYS`) | `"con_id", "slot_count", "slots"]` | `"con_id", "slot_count", "slots", "named_types"]` |
| `heap_constants_cli`:36, `heap_types_cli`:30 (`TYPES_KEYS`) | `"top_count", "notes"]` | `"top_count", "notes", "named_types"]` |
| `heap_typedef_cases`:129 | `self.assertEqual(kind["reading"], {` | `self.assertEqual({k: v for k, v in kind["reading"].items() if k != "item"}, {` |
| `heap_typedef_cli`:94, 173, 206 | `(uint16(2), None))` | `(dict(uint16(2), item=None), None))` |
| `heap_typedef_cli`:95 | `list(first["reading"]), READING_KEYS)` | `list(first["reading"]), READING_KEYS + ["item"])` |
| `heap_typedef_cli`:96 | `(uint16(0, 3), None))` | `(dict(uint16(0, 3), item=None), None))` |

(`tdc.nested`'s default 4 zero bytes are an enum with `count` 0, hence `item` null.) `heap_constants_cli`:253 is **unaffected**: its enum descriptors have an empty payload, so they are not named (M§Files lists it from a laxer prototype).

Label:

| file:line | old | new |
|---|---|---|
| `diagram_graph_cli`:91 | `obj(10, 73, rec(b"x in"))` | `obj(10, 73, s8(192, 16), rec(b"x in"))` |
| `heap_support.py`:1149 | `the first 256 bytes",` | `the first 256 bytes; of a front panel terminal the first SL__label with OF__partID 16 in the OF__partsList of the DCO's OF__ddo, null without one",` |

`heap_support.py`:1352 (`second_graph`), replace `label = text(of_class(child(child(d, 52), 194), 10), "label")` with:

```python
            parts = child(child(d, 52), 194)
            label = text(next((k for k in (parts["kids"] if parts else []) if k["cls"] == 10
                               and child(k, 192) is not None
                               and int.from_bytes(child(k, 192)["body"], "big", signed=True) == 16), None), "label")
```

Texts:

| file:line | old | new |
|---|---|---|
| `heap_constants_cli`:41, `heap_types_cli`:36 | `flags and descriptor payloads are not decoded` | `flags are not decoded; of a descriptor payload only what limits states is read` |
| `heap_constants_cli`:59-60, `heap_strings_cli`:37-38 (two string literals) | `the typedef flag and the nested "` / `"descriptor payload are not decoded."` | `the typedef flag is not "` / `"decoded."` |
| `heap_typedef_cli`:34-35 | `the typedef "` / `"flag and the nested descriptor payload are not decoded.")` | `the typedef "` / `"flag is not decoded.")` |
| `heap_constants_cli`:66, `heap_strings_cli`:44, `heap_refnum_cli`:21 | `its first 2 bytes, a Refnum` | `its first 2 bytes, and the class name that named_types gives, a Refnum` |

Heading indexes (the new section is last):

| file:line | old | new |
|---|---|---|
| `connector_pane_cli`:236, 237, 238 | `headings[-1]`, `headings[-2]`, `headings[-1]` | `headings[-2]`, `headings[-3]`, `headings[-2]` |
| `diagram_graph_cli`:339, 340 | `headings[-2]` | `headings[-3]` |
| `heap_refnum_cli`:188 | `headings[-3]` | `headings[-4]` |
| `heap_wires_cli`:463 | `headings[-4]` | `headings[-5]` |
| `heap_cluster_cli`:357 | `headings[-5]` | `headings[-6]` |
| `heap_typedef_cli`:282 | `headings[-6]` | `headings[-7]` |
| `heap_strings_cli`:300 | `headings[-7]` | `headings[-8]` |
| `heap_constants_cli`:449 | `headings[-8]` | `headings[-9]` |
| `heap_types_cli`:298 | `headings[-9]` | `headings[-10]` |

C11, `heap_constants_cli`: after the line `f += _count(REPO / "tests" / "test_read_connector_pane_cli.py")` add:

```python
        s += _count(REPO / "tests" / "test_read_type_names_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_type_names_cli.py")
```

Unaffected: `typelist.py` and `test_read_type_list_*.py` (`read-type-list` is unchanged); constant-to-itself asserts (`heap_typedef_cli`:267-271, `heap_refnum_cli`:174-181); `test_read_diagram_graph_cases.py` `test_c5_second_method` passes with the `heap_support.py` edit (it drops `const`); no other test calls `attach_types` or `TypeList.row` (M§Files); `docs/research/` is history.

## Gaps

Not in this slice (M§Choice, M§Layout rule):

- **Next slice:** `named` on each `read-type-list` row (same decoder and page budgets, no 64-row cap; 8,409 bytes added on `Actor Core.vi`, at most 386,288 with 1000 named rows, M§Cost). It changes `typelist.LIMITS` and `NOTES` (true until then) and `ROW_KEYS` in `test_read_type_list_cases.py`:79. Until it, descriptors that no terminal, slot or constant uses are not reachable.
- Element types of arrays, clusters, queues, data value refs and events: an array of `Actor` still shows `Array`.
- Enum members inside cluster constants; typedef names of kinds other than enum and class.
- Control refnum classes: not stored (all 1143 have `hasitem` 0, M§Coverage).
- Unread refnum subtypes, in the corpus: DataLog 281, Queue, EventReg, Notifier, UserEvent, DataValueRef, ByteStream (109 together). Not in the corpus: Imaq, VISA, IVI, DotNet, AutoRef and the rest of M§Layout rule.
- Not seen in the corpus (20.0-24.0): a class block not ending in 0; the extra u32 that pylabview reads below 8.6.1 (such a class would be not named or wrong).

Unverified (no LabVIEW was run): all LabVIEW behaviour; what LabVIEW displays for these names or items; that a named class, library or typedef file exists; that a class name is the wire's type in LabVIEW's sense; that the part-16 label is the label LabVIEW shows.
