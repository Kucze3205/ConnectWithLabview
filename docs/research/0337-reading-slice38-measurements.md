# Reader slice 38: copies of a typedef's items or fields that have no link to it

## Layout rule

Tree: `$LABVIEW_ENVIRONMENT/actor-framework/`, 480 LabVIEW files, 7,873,984 bytes; 415 type lists of `.vi`/`.ctl` files and 47 of class private data. No LabVIEW was run; everything below is the parser's reading of bytes.

### 1. Content of the typedef (in the `VCTP` type list of the `.ctl`)

- TypeDef descriptor `0xF1`: `[u32 flag][u32 n]`, n name parts (pstr), then the nested descriptor (`heapvalues._typedef`, `typelist.nested_start`). The last part is the `.ctl` file name.
- Enum `0x15`-`0x17`: `[u16 count]`, then the items as pstr, in order (`heapvalues._enum_names`; `named_types` prints them).
- Cluster `0x50`: `[u2p2 count]`, then `count` u2p2 flat indexes of the elements, in order (read as `heapvalues._plan_cluster` does). Each element descriptor holds its own field name (label, flags `0x40`; `TypeList.label`) and type code. So names, types and order are all stored.
- `Validation Mode.ctl`: flat 0 = TypeDef(enum `An Actor Library`, `A Target Tag`). `This Actor.ctl`: flat 7 = TypeDef(cluster `Enqueuer` `0x70`, `ID`, `Alias`, `Actor Core Name` `0x30`, `Details` `0x50` = `Qualified Name`, `Caller ID`). Each file also holds a plain twin (flat 6, flat 21).
- `read-heap-values --heap FPHb --tag OF__text` is **not** usable. On `This Actor.ctl` it prints `Pane, This Actor, Pane, Alias, Actor Core Name, Details, Pane, Qualified Name, Caller ID, ID, Enqueuer`: pane names and labels mixed, not in field order. On `Validation Mode.ctl` it prints `Pane, Validation`: no items.

### 2. Where a copy can be stored

| Stored place | Read by | Stores | Compared |
|---|---|---|---|
| Enum in the type list of a VI or `.ctl` | `heapvalues._enum_names` | items in order | items |
| Cluster in that type list | element refs + `TypeList.label` | names, type codes, order | names; types counted |
| Class private data (inner `.ctl` in a `.lvclass`) | `classdata.stored_control`, then as above | the same | the same |
| Panel control or diagram constant (`FPHb`, `BDHb`) | `heapread.walk`, `OF__typeDesc` → `typelist.resolve_typeid` | which descriptor the object uses | decides whether a descriptor is a place |
| Item table `OF__buf` under `multiLabel` (enum and ring) | no product function | `[u8 length][bytes]` per item; all 769 tables of the tree decode | items; **left out**: 15 equal `Validation Mode`, all inside its typedef instances or its `.ctl` |
| Panel texts `OF__text` | `read-heap-values` | labels and pane names | not used (above) |
| `.lvlib`, `.lvproj` XML | - | no type content | not read |

**A place.** A descriptor that is not a TypeDef, named by `OF__typeDesc` of an object at or under `SL__fPDCO` or `SL__bDConstDCO`, with no `SL__typeDef` object at or above it. The type list alone is not enough: types are consolidated, and a linked instance also leaves a plain twin, used by the object inside its `typeDef` object. All 14 `Validation Mode` twins in VIs are of this kind. The same rule finds an unlinked constant that shares one descriptor with a linked instance (built case `mixed.vi`). A descriptor that only diagram terminals use (`term/iUseDCO`, `term/mxDCO`) is a wire type, not a stored copy.

### 3. When a place counts as a copy

The compared **levels** are every enum or cluster of the typedef's content, at any depth, with 2 or more stored names (`This Actor`: level 0 with 5 names, level 1 = `Details`). A place shares at least 2 names with a level. `match`: `same` (all, same order), `reordered` (same set), `holds` (all of the level and more), `part` (only names of the level, not all), `shares` (some of the level and others). One row per place: most shared names, then this order of `match`, then the upper level.

"True" = a place as above whose shared names have equal type codes.

| Rule | `This Actor` places / true | `Validation Mode` |
|---|---|---|
| `same` | 6 / 6 (level 1) | 0 |
| `reordered` | 0 | 0 |
| `holds` | 2 / 2 (level 1) | 0 |
| `part` | 0 | 0 |
| `shares` | 1 / 1 (level 0, 4 of 5) | 0 |
| left out: 1 shared name | 3 (`Details`, or a like name only) | 0 |
| left out: matching descriptor that is no place | 20, none true (wire types, twins) | 14, none true (twins) |

`part` with a real enum: `Dequeue Priority.ctl` (`Low Normal High Critical`) has 2 `part` places (`Message Priority.ctl`, and a constant in `Send Normal Stop.vi`).

## Coverage

My own reading of the bytes (before the trial inputs were opened). `Validation Mode.ctl`: no unlinked copy; every plain descriptor and item table with its items belongs to a typedef instance or to the `.ctl`. `This Actor.ctl`: 9 places.

| Path | flat | match | stored as |
|---|---|---|---|
| `Core/AFDebug/Register Actor Msg/Register Actor Msg.lvclass` | 4 | same, level 1 | field `Details` of class data |
| `Core/AFDebug/Register Actor Msg/Send Register Actor.vi` | 9 | same, level 1 | panel control `Details` |
| `Core/ActorFramework/tracing/Support/Actor Registry.vi` | 6 | same, level 1 | `Details` |
| `Core/ActorFramework/tracing/Support/TDM Registry.vi` | 2, 9 | same, level 1 | `Details out`, `Details` |
| `Core/ActorFramework/tracing/Trace Generation/Generate Trace for New Time Delayed Message.vi` | 6 | same, level 1 | `Caller Details` |
| `Core/AFDebug/Protected Actor Handle/Read Details.vi` | 5 | holds, level 1 | `Actor Details` (4 names) |
| `Core/ActorFramework/Inspection API/Protected Actor Handle/Read Details.vi` | 5 | holds, level 1 | `Actor Details` (4 names) |
| `Core/ActorFramework/Inspection API/Protected Actor Handle/Protected Actor Handle.lvclass` | 19 | shares 4/5, level 0 | class data, flattened |

**Compared with the trial and its review** (`1584-statements.md`, `1584-cold.md`), read afterwards.

- `Validation Mode.ctl`: expected 0 (statement 40; cold "No untyped copy"), found 0, extra 0, missed 0.
- `This Actor.ctl`: expected = union of the files trial and review name as copies, 10. Found 8 of them (9 places), extra 0, missed 2. Against the trial alone there is one more: `Register Actor Msg.lvclass` (statement 53 has it; class data field `Details`, flat 4).
- Missed: `Time-Delayed Send Message Core.vi` (flat 28) and `Generate Trace for Stopped Time-Delayed Message.vi` (flats 35, 39). Their plain `Details` descriptors are named only by `term/iUseDCO` objects (subVI call terminals): no panel control or constant stores the type. They are in `unplaced`, not listed. The trial's "callers above" are wire types too.
- Cold check's "10 VIs, no link": their type lists do carry the TypeDef descriptor (`find-typedef-users` lists them), so they are not counted as copies.
- The review's six VIs with panel labels (statement 58) match exactly. Statement 57 (`OF__text` prints the field names) holds for the names, not for their order, and pane names are mixed in.

## Choice

A **new command**, `find-typedef-copies FOLDER --definition FILE --expect-sha256 HEX [--offset N] [--limit N]`. Not an addition to `find-typedef-users`: that one takes a name and reads no definition, one name can have several definitions, its rows are files with uses while these are places with a rank, and its envelope keys are pinned by tests.

**Definition.** `FILE` is a regular file inside or outside `FOLDER` (suffix not checked); `--expect-sha256` is its hash. The roots are the TypeDef descriptors whose last name part equals `FILE`'s basename (`refindex.fold`); levels as in Layout rule §3, equal (kind, names) once, depth first. The same file (`st_dev`, `st_ino`) is not searched.

**Search.** Walk and file kinds as `find-typedef-users`. In each type list every non-TypeDef enum or cluster is compared with the levels of its kind (names as exact bytes; `shared` counts distinct names; an unnamed element never matches). Heaps are read only for a file with a matching descriptor or a cluster with an unnamed element; the place rule of §2 then applies (in class data: on the inner resource's heaps).

**Result.** The `find-typedef-users` envelope with `typedef_copies`, keys in this order: `definition` {`path`, `sha256`, `name`}, `compared_total`, `compared` [{`kind`, `level`, `count`, `names`}], `files_read`, `bytes_read`, `skipped`, `matches` {`same`, `reordered`, `holds`, `part`, `shares`} (counted over all rows), `unplaced`, `total_rows`, `offset`, `limit`, `returned`, `next_offset`, `rows`, `uncompared` {`total`, `returned`, `rows` [{`path`, `place`, `flat_index`, `fields`}]}, `undecided` {`total`, `returned`, `rows` [{`path`, `reason`}]}.

**Row keys**, in order: `path`, `sha256`, `place` (`type-list`|`class-data`), `match`, `level`, `shared`, `of` (names of the level), `count` (items or elements of the place), `types_differ` (shared names whose type code differs; 0 for enums), `names` (first 32, `heapvalues._text_item`, null if unnamed), `label` (text item or null), `flat_index`, `heap` (`FPHb`|`BDHb`), `heap_entry` (entry of the first object found, `FPHb` first; both null for class data).

**Order**: `match` as listed, `level`, path bytes, `flat_index`. **Paging**: `--limit` 1..200, default 100; a page also ends before the row that would take its name bytes past 16,384. **Caps**: 32 names per row, 32 `compared` entries, 200 rows in `uncompared` and `undecided`; 100,000 entries, depth 32, 2,000 files, 128 MiB together, 16 MiB per file. An element reference must be lower than its own flat index (as `_plan_cluster`), else the file is `type-list-malformed`.

**Locators.** Type list: `read-type-list FILE --offset FLAT --limit 1` and `read-heap-tree FILE --heap HEAP --offset HEAP_ENTRY --limit 1`, each with `--expect-sha256`. Class data: `read-class-private-data FILE` (its field rows carry `flat_index`; the flattened root, such as flat 19 above, is no field row).

**`uncompared`** = places that are clusters with at least one element without a stored name (they are still compared by the named ones). The tree has 738 type-list clusters with unnamed elements, none of them a place, so the total is 0. **`undecided`** = files not read: unreadable, `file-too-large`, `type-list-malformed`, `typedef-layout`, heap reasons (`heap-block-missing` when a matching file lacks them), `internal`.

**Refusals and exits.** 0 `read` (also with no rows). 1: usage, `path-not-directory`, `path-not-regular-file`. 2 refused: `original-hash`, `file-too-large`, `too-many-entries`, `too-many-files`, `folder-too-deep`, `total-too-large`, resource refusals of `FILE`; new `definition-not-typedef`, `definition-nothing-to-compare` (no level). 3: `unsupported-family`. Exit of each inherited reason: as `cli.py` maps it today.

**The result text must say** that a row is a candidate with equal names, not proof that the place belongs to the typedef, and name these limits: a numeric constant that counts the items cannot be found; wire types (subVI terminals) are counted in `unplaced`, not listed, so a VI reached only so is missing; ring items (only in `OF__buf`) are not compared; one shared name is not reported; a `.ctl` private to a `.lvclass` cannot be `FILE`; names in strings, archives and files outside `FOLDER` are not seen. A common inner cluster (an error cluster, say) would match every like one (inference, not measured). LabVIEW behaviour, including what follows a typedef change, is unverified.

## Cost

Prototype `final.py`, whole process, on the whole tree, JSON with the keys above (a 900-byte stand-in for `limits`):

| Definition | Time | stdout | Rows | `files_read` / `bytes_read` |
|---|---|---|---|---|
| `Validation Mode.ctl` | 1.63 s | 2,495 bytes | 0 | 480 / 7,873,984 |
| `This Actor.ctl` | 1.73 s | 9,993 bytes | 9 | 480 / 7,873,984 |

The type lists hold 2,505 cluster and 359 enum descriptors. The trial spent 38.3 MB of output on this search.

## Test values

Real tree (paths under `actor-framework/`); `uncompared` 0 and `undecided` 0 in all four. Rows in result order.

1. `Core/ActorFramework/tracing/Support/This Actor.ctl`, `c4fbf8c20837a5e5d3be6bf889de85b08aecbaf06886e9c679653de7838b6d82`: `compared_total` 2; `matches` 6, 0, 2, 0, 1; `unplaced` 20. Rows (flat, heap entry): the Coverage table, in the order
   - `same`: Register Actor Msg.lvclass (4, null), Send Register Actor.vi (9, FPHb 198), Actor Registry.vi (6, 3156), TDM Registry.vi (2, 502), TDM Registry.vi (9, 1240), Generate Trace for New Time Delayed Message.vi (6, 85); all 2/2, `count` 2
   - `holds`: AFDebug `Read Details.vi` (5, 83), Inspection API `Read Details.vi` (5, 83); 2/2, `count` 4
   - `shares`: Protected Actor Handle.lvclass (19, null), level 0, 4/5, `count` 6
2. `Providers/MessageMakerProvider/AFPP Shared/Validation Mode.ctl`, `d61b3696f00ce33278a17eda007321f2c7612e0d5f77379d047184c525e56b0c`: no rows, `compared_total` 1, `unplaced` 14.
3. No copies: `Core/ActorFramework/tracing/Support/Registration Mode.ctl` (5 items), `e2f35c5fdf8ae6349c935803a38b394931bf89a66257c9097cbf149ed2a73f4e`: no rows, `unplaced` 11.
4. `Core/ActorFramework/Message Enqueuer/Message Priority.ctl` (`Low Normal High`), `dcde2cfe459fb476e51ed6b39b2bc1bfcdc4592596c70103e7a588a723d4886f`: `same` `Core/ActorFramework/Stop Msg/Send Normal Stop.vi` 29 BDHb 334; `holds` `Core/ActorFramework/Message Dequeuer/Dequeue Priority.ctl` 6 FPHb 83; `unplaced` 23.

**Built trees** (5 and 6; run by the prototype). Each file is `rsrc_support.build` of `VCTP` = `vctp_block(bytes.fromhex(...))`, `DTHP` = `dthp(len(top), 1)`, `FPHb` = `payload_of(forest(...))`. An object is `node(5, child, attrs=[(-2, class)])` (fPDCO 18, bDConstDCO 19, typeDef 100) around the leaf `entry(0, 283, 1, (), bytes([typeid]))`; constants are put in `FPHb` too.

| File | objects, TypeID | `VCTP` data (hex) |
|---|---|---|
| `T.ctl` | fPDCO 1 | `00000001002800f1000000000000000105542e63746c001a00160003034c6f77034d6964044869676800000000010000` |
| `same.vi` | fPDCO 1 | `00000001001600160003034c6f77034d6964044869676800000000010000` |
| `reordered.vi` | bDConstDCO 1 | `000000010016001600030448696768034c6f77034d696400000000010000` |
| `part.vi` | fPDCO 1 | `00000001001200160002034c6f77044869676800000000010000` |
| `mixed.vi` | fPDCO>typeDef 2; bDConstDCO 2 | `00000002002800f1000000000000000105542e63746c001a00160003034c6f77034d69640448696768000000001600160003034c6f77034d69640448696768000000000200000001` |
| `linked.vi` | fPDCO>typeDef 2 | as `mixed.vi` |
| `wire.vi` | none | as `same.vi` |
| `C.ctl` | fPDCO 1 | `00000003000e4030ffffffff044e616d6500000e4030ffffffff045061746800001c00f1000000000000000105432e63746c000e005000020000000100010002` |
| `cluster.vi` | fPDCO 1 | `00000003000e4030ffffffff045061746800000e4030ffffffff044e616d6500000a005000020000000100010002` |
| `nameless.vi` | fPDCO 1 | `0000000300080030ffffffff00080030ffffffff000a005000020000000100010002` |

- 5, definition `T.ctl`: rows `same` mixed.vi (flat 1, entry 6, 3/3), `same` same.vi (0, 1), `reordered` reordered.vi (0, 1), `part` part.vi (0, 1, 2/3); `unplaced` 2 (`linked.vi`, `wire.vi`); `uncompared` nameless.vi flat 2, `fields` 2.
- 6, definition `C.ctl` (plain cluster `Name`, `Path`): row `reordered` cluster.vi (flat 2, entry 1, 2/2); `uncompared` nameless.vi; `unplaced` 0.

## Design facts

Reuse (`src/lvagent/`; line numbers at this task's base, names are what counts):

- `typedefusers.py`: `new_users_result` :44, `_walk` :107, `_read` :154, `_typedefs` :170 (how type lists and class data are reached); `MAX_ENTRIES` = 100000, `MAX_DEPTH` = 32 (:20-21), `DEFAULT_LIMIT, MAX_LIMIT` = 100, 200 (:23), `MAX_NAMES` = 32, `MAX_UNDECIDED` = 200 (:24-25); files 2,000, total 128 MiB, file 16 MiB (from `refindex`).
- `heapvalues.py`: `_text_item` :252, `_typedef` :349, `_descriptor` :396, `_plan_cluster` :418, `_enum_names` :540; `NAMED_PAGE_BYTES` = 16384 :89. `CLUSTER_MAX_DEPTH` = 4 and `CLUSTER_MAX_ELEMENTS` = 64 (:115-116) are not to be applied.
- `typelist.py`: `TypeList.label` :189, `parse_vctp` :231, `parse_dthp` :277, `resolve_typeid` :289. `heapread.py`: `walk` :101, `decompress` :224, `select_block` :249. `heappane._last` :41, `heappane.CLASS` = -2; `heapnames.class_name` :1327; tags `OF__typeDesc` = 283.
- `classdata.stored_control` :192; `rsrcread.parse` :40 returns `(container, blocks)`.
- Refusals in force: `cli.py` exit codes OK 0, ERROR 1, REFUSED 2, UNSUPPORTED 3 (:21), `ERROR_REASONS` (:86-87).

Fixture builders (`tests/`): `rsrc_support.build` :124; `heap_support` `payload_of` :89, `entry` :133, `node` :239, `forest` :246; `test_read_heap_constants_cli` `desc` :99, `vctp_data` :105, `vctp_block` :111, `dthp` :116; `test_read_type_names_cli` `enum` :40; `test_read_heap_cluster_cli.cluster` :53; `test_find_typedef_users_cli` `typedef` :53.

## Files

- New `src/lvagent/typedefcopies.py`; `src/lvagent/cli.py` (parser and dispatch).
- New `tests/test_find_typedef_copies_cli.py` (arguments, refusals, paging, key order) and `tests/test_find_typedef_copies_cases.py` (cases 5 and 6, real-tree values).
- `docs/product/cli.md`: new section `find-typedef-copies`. `docs/product/impact-guide.md` section 3: the command replaces the hand search for enum items and field names. `docs/product/reading-guide.md`: a pointer.
