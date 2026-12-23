# 0331 — Reader slice 32: the private data of a class

## Layout rule

Measured at revision `eb71748e` on the files under `@environment/actor-framework/`, with scripts run by `python3 -B`; raw listings are task artifacts (`scan-rows.tsv`, `vctp.txt`, `fields.txt`, `rows.txt`). pylabview is commit `5f20e23d`.

1. Source: the direct child `<Property Name="NI.LVClass.FlattenedPrivateDataCTL" Type="Bin">` of the XML root. 47 files hold it once.
2. Text to bytes: take the text after standard XML unescape (only `&lt;`, `&gt;`, `&amp;` occur). No property text holds a CR, LF or space. Each character is `0x21`..`0x60`; its value is `code - 0x21` (0-63, all 64 occur).
3. Bit order: four values make three bytes, first value highest (`n = a<<18 | b<<12 | c<<6 | d`, big-endian).
4. Tail: length mod 4 is 0 (11 files), 2 (18) or 3 (18). Two extra characters give one byte, three give two; the unused low bits (4 or 2) are zero in all 36 cases. Mod 1 cannot occur. There is no padding character.
5. Container (big-endian), a flattened variant holding a U8 array:

| offset | width | content |
|---|---|---|
| 0 | 4 | version word, `20008000` in 47/47 |
| 4 | 25 | `00000002 0005000500 000c00400001ffffffff0000 00010001` (two type descriptors: U8, 1-D array of it; the data is type 1), identical in 47/47 |
| 29 | 4 | u32 `n`, the length of the inner file |
| 33 | `n` | the inner file: RSRC, `LVCC` at byte 41 of the decoded bytes |
| 33+`n` | 4 | `00000000` (no variant attributes), and the data ends here, 47/47 |

6. Inner control file: `lvagent.rsrcread.parse` reads all 47, and `read-type-list` returns `read` on all 47.
7. Private data cluster: the VCTP descriptor that DTHP TypeID 1 names, the 0-based `top[index_shift - 1]` (call `typelist.resolve_typeid(1, count, shift, top)`, `src/lvagent/typelist.py:286`; its `top_index` counts from 1). In 47/47 it is code `0x50`, stored label `Cluster of class private data`. FPHb agrees: each inner file has one front-panel control (the one `OF__zPlaneList` element) and its `OF__typeDesc` is 1. Its cluster children, in stored order, are the fields; names are the children's stored labels (of the nested descriptor for a TypeDef).
8. The label alone is not a rule: 3 files hold two `0x50` rows with it (`Message Priority Queue`, and both `Self-Addressed Msg` classes); TypeID 1 picks one.

Second method: pylabview loaded all 47 inner files. Its VCTP equals the product parse on descriptor count (47/47), top list (47/47), type code and label (796/796 rows) and cluster children (160/160 clusters). It did not parse the `VITS` block (warnings only). It does not test the text-to-bytes step: that rests on the RSRC files parsing and the exact length and tail.

Unverified: how LabVIEW itself writes or reads the property, other save versions, password-protected classes, and non-English label of the cluster. No LabVIEW was run.

## Coverage

- Files: 48 `.lvclass`; 47 decoded by the rule; no file breaks it. 1 has no property: `Core/ActorFramework/Inspection API/AF Trace Format/AF Trace Format.lvclass`.
- Inner save versions: LVSR `20.0.0f0` in 47; `vers` resources are all `20.0.0f0` in 30 files, a mix of `20.0.0f0` and `20.0.1f7` in 17.
- Fields: 60 top-level. 19 classes have zero; 19 have 1, 6 have 3, one has 4, one 6, one 13.
- With one level of nesting (array element, cluster members): 76 rows, at most 15 in one class, no deeper level.
- Top-level types: Refnum `0x70` 30, String `0x30` 9, Path `0x32` 6, Array `0x40` 5 (all 1-D), Cluster `0x50` 4, Boolean `0x21` 4, TypeDef `0xF1` 2 (both of a UInt16 enum `0x16`).
- All 76 rows by code: `0x70` 34 (kind `001e` class object 23, `0008` control refnum 6, `0012` 4, `0020` 1; the last two are not named by the product), `0x30` 14, `0x21` 7, `0x32` 6, `0x40` 5, `0x50` 4, `0x03` 3, `0x16` 3 (2 through TypeDef).
- Names: all ASCII, no duplicates among top-level fields, longest 37 bytes; 1 nested row has no label.
- Largest: property text 30856 bytes in the file, 26844 characters unescaped; inner file 20096 bytes (both `Launch Nested Actor Msg`); VCTP 1061 bytes, 40 descriptors (`Message Priority Queue`); `.lvclass` 187260 bytes.

## Choice

A new command: `lvagent read-class-private-data FILE --expect-sha256 HEX [--offset N] [--limit N]` (`--limit` 1-200, default 200).

Rejected: letting `read-type-list` take a `.lvclass`. It would need the same decode step, and its rows give a 40-byte payload preview and no cluster children, so an agent would still assemble the field list by hand.

**Result**: the `read-xml-values` fields (`xmlread.new_result`; `values` stays `[]`, own `limits` text) plus one last key, `private_data`, `null` on refusal. Its keys, in order:

1. `present`: the property exists. When `false`: `status` `read`, every other key `null` (never `field_count: 0`).
2. `locator`: `/LVClass/Property[n]/text()`, `n` 1-based among the root's `Property` children.
3. `text_length` (characters after XML unescape), 4. `text_utf8_sha256`.
5. `container`: `variant_version` (8 hex), `decoded_length`, `inner_offset` (33), `inner_length`, `inner_sha256`.
6. `save_versions`: `rsrcread.save_versions` of the inner file.
7. `vctp`: `length`, `sha256` (of the decompressed data), `flat_count`, `typeid` (1), `flat_index` (the cluster).
8. `field_count`: top-level fields, independent of the page.
9. `fields`: `total`, `offset`, `limit`, `returned`, `next_offset`, `rows`.
10. `named_types` (`heapvalues.named_types`) and 11. `refnum_classes` (`heapvalues._class_table`), both over the page's `flat_index` values, existing shapes and caps.

**Locator back to the file**: the inner bytes have no offset in the `.lvclass`, so a field points back by the chain `locator` + `text_utf8_sha256` → rule above → `container.inner_sha256` → `vctp.sha256` → row `flat_index`. Checked on Actor Store: `read-xml-values --locator '/LVClass/Property[8]/text()/utf8-sha256'` returns the same hash.

**Rows**, preorder, children in stored order; keys in order: `depth` (0 = field), `position` (in its parent, from 0), `name` (`heapvalues._text_item`: `length`, `text`, and `hex` with `text` null when not ASCII; `null` without a readable label), `flat_index`, `type_code`, `type_label` (`typenames.label`, `null` if unnamed: the code is the answer), `typedef` (bool), `dims` (arrays, else `null`), `refnum_kind` (u16 for code `0x70`, else `null`; no name is guessed), `child_count` (cluster members, 1 for an array, else `null`), `typedef_name` (name parts or `null`).

- A `0xF1` row that `heapvalues._typedef` accepts has `typedef: true` and the inner `type_code`; one it refuses keeps code 241 and `false`.
- `typedef_name` parts share a budget of `NAMED_PAGE_BYTES` (16384 stored bytes) per page; a row over it has `typedef: true`, `typedef_name: null`.
- Only clusters and arrays are descended (an array has one child, its element).
- Caps: depth 8 (a row at depth 8 keeps `child_count`, its children are not listed); 2000 rows in all, more is a refusal. Both also stop a cluster that lists itself.
- A child index outside the VCTP, or a cluster or array payload that does not fit, is `type-list-malformed`.

**Size before memory**: file over `rsrcread.MAX_SIZE` (16 MiB, by `lstat`, before reading; `read_xml` has no such bound) → `file-too-large`; property text over 4 MiB characters → `private-data-too-large`, before decoding (decoded ≤ 3 MiB); inner VCTP inflation is bounded by `heapread.MAX_HEAP`.

**Refusals**, in check order: `path-not-regular-file`, `file-too-large`, `unsupported-family` (any family but `lvclass`, `.lvlib` and `.lvproj` too), `original-hash`, `encoding-unsupported` / `not-well-formed` / `unknown-save-version`; then new `private-data-ambiguous` (two such properties), `private-data-not-bin` (`Type` not `Bin`), `private-data-too-large`, `private-data-encoding` (character outside `0x21`-`0x60`, length mod 4 = 1, or non-zero unused bits), `private-data-layout` (under 37 bytes, bytes 4-28 differ, wrong length, last four not zero); then the existing `rsrc-*`, `heap-*` and `type-list-malformed` reasons of the inner file; then new `private-data-cluster-missing` (TypeID 1 unresolved, not code `0x50`, or label not `Cluster of class private data`) and `private-data-too-many-rows`. Exit codes by `xmlread._finish`. The version word is reported, not checked.

**Left out**: default values; fields of parent classes (read the parent's file); element types of refnums (for example of a queue) and of codes other than `0x40` and `0x50`; the control's appearance; class history; writing. The label check refuses a cluster stored under another label rather than guess.

## Cost

Scratch prototype of the above (same product helpers, `json.dumps(indent=2)` as `cli.py:634`); it read all 47 and the one without the property, 76 rows in all.

- Most fields, `Message Scripter.lvclass` (13 fields, 15 rows; input 91580 bytes): **11362 bytes** stdout.
- Built input at the caps: **382044 bytes** stdout from a 3826-byte `.lvclass`. Page of 200 of 2000 rows; 100 TypeDef enums (16 parts of 64 bytes, 128 items of 15 bytes), 50 class refnums (two 120-byte names), 50 control refnums, every label 255 non-ASCII bytes. It returned `named_types` 64 of 150 rows (`truncated`), `refnum_classes` 50, `typedef_name` on 16 rows.

## Test values

Real files, under `@environment/actor-framework/`. Rows are `depth/position name code(flat_index)`; `P` = `/LVClass/Property[n]/text()`.

| case | file sha256 | n of P, `text_length`, `text_utf8_sha256` | `inner_length`, `inner_sha256`; cluster `flat_index` / `flat_count` |
|---|---|---|---|
| A | `b879e387d8008948959549ef65125e7b9e2681b9693f4e9bf1173e29df219cec` | 11, 12286, `21cfd8b7d5d91c12c2ad7639af902afaf71536286e14fec69958927c25dd7b5b` | 9177, `09348b0cde04750688fc40da3242b8144dab72f75acab66211ac33e984223a00`; 21 / 24 |
| B | `ad3f32adf2f3ce387421cb99ccda8e631438a617ce50c50cbb62b04b18e8756d` | 8, 5991, `73a982d489a25ad9da838b8c01a922f6f31afca5abb3444f916d92235fc60471` | 4456, `d5f8dd4412d6b81f3cab4d5b6d9cd1b5246c6a569bdad25a5e39ff06e70b2449`; 6 / 7 |
| C | `437ccac0bb302fea25fcb7881af3cb1ed845f1e1569941ff99f482e72d857d16` | no property | - |
| D | `713f16a08b4ca825963f662316069ad8eeff87012cb6284260895f5884155dbf` | 11, 20619, `021a57332e30bf839f97ce638f84db7422e3142987ebd2b63f08e38dc7682bbb` | 15427, `db30daee07e4b59135433c63544f5a0ea56f328cdff0f9fa10f5db5b0ef3cf25`; 26 / 29 |
| E | `65e9c455596c6d028bf0f9320fd2416b4e0fadad27af17f3520e584e4ab5ec0e` | 15, 16276, `77670452a45281bf0f9704030ba799e42df73b07bf1ecf30e317702a4b61ae9d` | 12170, `da62c753ad2a2f03108cb91382cbd56e93e06cbab556b7d03edf9e968cd64471`; 18 / 27 |
| F | `b1461a85587554284a3224eec5baf8e76a8f5799fe4eadc32cd2ab275e349a3b` | 13, 15158, `3e4286245dc0a1413a9ecaf27040625161d90d54ecbf8748097dd9d04f96e9ef` | 11331, `bc8ef9ace4479d4eb017d0905a0f90a3585e3f4cd277bce275317375b01cb98f`; 36 / 40 |

`decoded_length` = `inner_length` + 37; `variant_version` `20008000`.

- **A** (most fields) `Providers/MessageMakerProvider/_Message Maker/_Maker Classes/Message Scripter/Message Scripter.lvclass`: `field_count` 13, `total` 15. Rows: 0/0 `AppInst` 0x70(0) kind 8; 0/1 `Local AppInst` 0x21(1); 0/2 `Method Path` 0x32(2); 0/3 `Class Name` 0x30(3); 0/4 `Destination Path` 0x32(4); 0/5 `Class Path` 0x32(5); 0/6 `Target Actor path` 0x32(6); 0/7 `Controls[]` 0x40(8) dims 1; 1/0 name `null` 0x70(7) kind 8; 0/8 `Wiring Rules` 0x40(10) dims 1; 1/0 `Wire Rule` 0x16(9); 0/9 `Send Builder` 0x70(11) kind 30; 0/10 `Prototyper` 0x70(12) kind 30; 0/11 `Message Icon` 0x70(13) kind 30; 0/12 `Target` 0x70(14) kind 8. `named_types`: 9 enum `Invalid Wire Rule, Required, Recommended, Optional, Dynamic Dispatch`; 11 `Message Maker.lvlib, Send Builder.lvclass`; 12 `Message Maker.lvlib, Prototyper.lvclass`; 13 `Icon.lvclass`. `refnum_classes`: (0, 1, `App`), (7, 6, `Ctl`), (14, 95, `TargetItem`).
- **B** (zero fields) `Providers/AddActor/Classes/Actor Store/Actor Store.lvclass`: `present` true, `field_count` 0, rows `[]`.
- **C** (no property) `Core/ActorFramework/Inspection API/AF Trace Format/AF Trace Format.lvclass`: `status` `read`, `present` false, the rest `null`.
- **D** (TypeDef; two labelled clusters) `Core/ActorFramework/Self-Addressed Msg/Self-Addressed Msg.lvclass`: 0/0 `Message` 0x70(1) kind 30; 0/1 `Destination` 0x70(2) kind 30; 0/2 `Message Priority` 0x16(0), `typedef` true, `typedef_name` `Actor Framework.lvlib, Message Enqueuer.lvclass, Message Priority.ctl`. `named_types`: 0 enum `Low, Normal, High`; 1 `Actor Framework.lvlib, Message.lvclass`; 2 `Actor Framework.lvlib, Message Enqueuer.lvclass`.
- **E** (array of class) `Core/ActorFramework/Actor/Actor.lvclass`: 0/0 `Self-To-Caller Enqueuer` 0x70(0) kind 30; 0/1 `Send-To-Self Enqueuer` 0x70(1) kind 30; 0/2 `Nested Actors` 0x40(3) dims 1, `child_count` 1; 1/0 `Nested Actor Enqueuer` 0x70(2) kind 30.
- **F** (refnum kind without a name) `Core/ActorFramework/Message Priority Queue/Message Priority Queue.lvclass`: one row, `priority queue` 0x70(8), `refnum_kind` 32; no class tables rows.

**Built payloads.** Property text `G` (55 characters; escape `&` in XML) holds version, header, length 4, `RSRC`, four zero bytes. It passes the text and container checks:

```
)!#!!!!!!!)!"1!&!!!-!%!!!@````]!!!!"!!%!!!!%5F.31Q!!!!!
```

| payload | reason |
|---|---|
| `G` | `rsrc-truncated` (reaches the inner file) |
| bad character: `G` with index 8 replaced by `a`, or by a space | `private-data-encoding` |
| cut short: `G[:-1]`, `G[:-4]` | `private-data-layout` |
| cut short: `G[:-2]` | `private-data-encoding` (unused bits set) |
| empty text | `private-data-layout` |
| wrong inner length (5 for 4 bytes), text below | `private-data-layout` |

```
)!#!!!!!!!)!"1!&!!!-!%!!!@````]!!!!"!!%!!!!&5F.31Q!!!!!
```

A positive built class: inner file of `rsrc_support.build` (file type `LVCC`), VCTP = Boolean `ok`, String `name`, Cluster `Cluster of class private data` of both, top `[2]`, DTHP count 1 shift 1 → rows `ok` 0x21, `name` 0x30. A cluster that lists itself → `read`, rows at depth 0-8. A cluster of 2001 members → `private-data-too-many-rows`.

## Design facts

- XML reader: `src/lvagent/xmlread.py` `read_xml` :251 (no size bound; `finish_read` hook), `parse_xml_bytes` :300, `new_result` :52, `_finish` :144. Family: `family.detect_read` `family.py:79` (accepts `.lvproj`, `.lvlib`, `.lvclass`; `READ_EXTENSIONS` :76).
- RSRC: `rsrcread.parse` :40, `save_versions` :122, `Refusal` :34, `MAX_SIZE` :18 = 16 MiB. `heapread.select_block` :249, `decompress` :224 (raises `Stop`, map as `typelist.type_list` does), `MAX_HEAP` :21 = 16 MiB.
- Types: `typelist.parse_vctp` :228, `parse_dthp` :274, `resolve_typeid` :286, `TypeList.label` :186, `_u2p2` :79, `TYPEDEF_MAX_PARTS` :30 = 16; `typenames.label` :76. `heapvalues._descriptor` :396, `_typedef` :349, `_nested_payload` :411, `_text_item` :252, `named_types` :625, `_class_table` :647, `TYPEDEF_MAX_NAME_BYTES` :85 = 1024, `NAMED_*` :86-89 = 128 names, 64 rows, 1024 names, 16384 bytes, `CLASS_MAX_ROWS` :90 = 64.
- CLI: `cli.py` `_new_read_result` :609, dispatch in `main` :638, parser pattern `read-connector-pane` :593, command tuples :22-40.
- Refusal reasons in force: `xmlread.ERROR_REASONS` / `UNSUPPORTED_REASONS` :25-26; new reasons above are plain refusals.
- Fixtures: `tests/rsrc_support.py` `build` :124, `pstr` :180; `tests/test_read_type_list_cases.py` `u2p2` :88, `desc` :95, `vctp_data` :101, `vctp_block` :107, `dthp` :112; `tests/test_read_heap_typedef_cli.py` `nested` :39, `typedef` :45. A label is `pstr` padded to even; an enum payload has one extra byte after its padded items, before the label (`typelist._label_offset`). No builder for the property text exists: encode as the inverse of the rule.
- `docs/research/0330-reading-slice31-measurements.md:83` now says `read-connector-pane`; new sha256 `10a135eab7b5fa84f27c7b555d5667acace2415eea1f51a98a0c8a470ffd14d6` (for `docs/product/cli.md:992`, which holds the old `2d62a8b7…`).

## Files

- New module `src/lvagent/classdata.py` (decode, container, walk, command); `src/lvagent/cli.py` (parser, tuples, result, dispatch).
- New test `tests/test_read_class_private_data_cli.py`.
- `docs/product/cli.md`: a new section `## Reading slice 32: class private data` after slice 31, and the sha256 at :992.
