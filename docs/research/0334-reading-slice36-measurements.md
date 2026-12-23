# Reader slice 36: the connector-pane copies in `.lvclass` files (measurements and contract)

Task: issue #1566. Corpus: actor-framework `371c631c16155d88f02be11a953e4964d7452fd8`. Product code at
`9df7d0f8`. No LabVIEW was run: every statement about what LabVIEW does with these bytes is unverified.
"Observed" means read from the stored bytes; names taken from pylabview `5f20e23d` are a parser's, not NI's.
Scripts were throwaway (`.session/m/`); their counts are quoted here.

## Layout rule

The property is `<Property Name="NI.ClassItem.ConnectorPane" Type="Bin">` of an `Item` in a `.lvclass`.

**Text to bytes** is that of slice 32 (`classdata.decode`, observed on 209 of 209): each character 0x21-0x60
is a 6-bit value `code - 0x21`, most significant first (base64 with another alphabet); a length of 1 mod 4 and
non-zero unused bits are invalid. Use the parsed XML text (`&amp;` etc. resolved): 112-1,007 characters.

**Bytes** (big-endian; `classdata.inner_file` checks all but the first field):

| offset | width | meaning |
|---|---|---|
| 0 | 4 | variant version, `20008000` in all 209 |
| 4 | 25 | fixed: the variant of a U8 array (`classdata.HEADER`) |
| 29 | 4 | `L`, length of the inner bytes |
| 33 | `L` | inner type list, the format of decompressed VCTP |
| 33+L | 4 | zero |

The total length is exactly `37 + L`.

**Inner type list** (`typelist.parse_vctp` reads all 209 unchanged): `u32 n`; `n` descriptors
`[u2p2 size][u8 flags][u8 code][payload, label when flags & 0x40]`; `u2p2` top count (1 in all 209); `u2p2` flat
index of the top descriptor. The type list is consumed exactly.

**Top descriptor.** For 206 values it has code `0xF0` (function: the pane). For 3 values, all members with a
`.ctl` URL, it is the control's data type (codes `0x16`, `0xF1`, `0xF1`) and there are no slots.

**Function payload** (order as pylabview `TDObjectFunction`, `LVdatatype.py:1610-1661`; consumed exactly in
206 of 206):

| order | width | meaning |
|---|---|---|
| 1 | u2p2 | `N`, slot count (12: 203 values, 8: 2, 2: 1) |
| 2 | N x u2p2 | flat index of the descriptor of slot 0 to N-1 |
| 3 | u16 | function flags, `0x0200` or `0x0300`; meaning not supported by a second source |
| 4 | u16 | pattern word: `(con_id - 4800) * 8` of the VI's pane in 206 of 206 |
| 5 | N x u32 | terminal flags; bit `0x100` set = indicator (output) |
| 6 | u16 | `0` or `0x000d` |
| 7 | when 6 is not 0: N lists | bytes ending in `00` per slot (pylabview "thrall sources"); unsupported |

- A slot is unused when its descriptor has code `0x00` (Void); its flags were 0 in all 1,592.
- **Terminal name** is the label of the slot's descriptor (all ASCII here).
- **Typedef**: code `0xF1`, payload `[u32 flag][u32 count]`, `count` parts `[u8 length][bytes]`, then the
  nested descriptor (`heapvalues._typedef`). The parts are the typedef's qualified name; the last one is the
  file name as stored (20 of 21 end in `.ctl`; one `.ctl` copy says `Control 1`). Typedefs also sit below the
  terminals (cluster members), so walk **every** descriptor of the list.
- **Class names** of a class refnum terminal: code `0x70`, reference type `0x1E` (`heapvalues._class_names`).

**Truncated or longer value**: refuse the value, do not read a part of it. That covers a wrong header, a total
length other than `37 + L`, a non-zero tail, a type list or function payload not consumed exactly, a slot index
not under `n`. Function flags with bit `0x8000` or `0x0800` (extra fields in pylabview, not seen) and a label
on the function descriptor itself (not seen) are refused too.

### Second source

Each member's `URL`, resolved from the `.lvclass` file path (`../X.vi` is beside it), found a VI for 209 of
209. Compared with `heappane.pane` (= `read-connector-pane`: FPHb and the VI's VCTP) and, for the subtrees, with
the function descriptor that the VI's `CONP` names. `CONP` has the same writer format, so it confirms agreement
of the copy, not the meaning of a field.

| field (206 function copies) | agree | disagree | source |
|---|---|---|---|
| slot count | 206 | 0 | pane |
| set of connected slots | 206 | 0 | pane |
| terminal name (862 slots) | 862 | 0 | pane |
| type code (862) | 862 | 0 | pane |
| bit `0x100` = indicator (862) | 862 | 0 | pane direction |
| pattern word = `(con_id-4800)*8` | 206 | 0 | pane `con_id` |
| typedef parts, whole type subtree (862) | 862 | 0 | CONP only |
| whole 32-bit terminal flags (862) | 859 | 3 | CONP only |

Only bit `0x100` of the terminal flags has support. Required/recommended/optional, function flags and the
thrall lists have **no second source**. The 3 flag differences: `Actor.vi` slot 4 (copy `00020800`, VI
`00010a00`), `Send Stop Nested Actors.vi` slot 3 (`00000d0b`, `00000900`), `Handle Last Ack Core.vi` slot 7
(`00009200`, `00009000`).

The 3 `.ctl` copies **all differ** from the VI's CONP type: `DVR Contents.ctl` names the typedef
`Priority Queue.lvclass, DVR Contents.ctl` where the VI says `Actor Framework.lvlib, Message Priority
Queue.lvclass, ...`; `Message Priority.ctl` holds an enum `Queue Priority` without a typedef where the VI has
the typedef `Message Priority`; `Dequeue Priority.ctl` ends in `Control 1`. So a copy can be out of date, and
the type-copy kind has no second source for its values.

## Coverage

- 209 of 209 values decode (48 `.lvclass` files; 179 on top-level items, 30 one folder down; every holder is an
  `Item Type="VI"`, `.ctl` members included): 206 panes, 3 types. None refused.
- Typedefs: 19 values hold 21 typedef descriptors (`Message Priority.ctl` 14, `DVR Contents.ctl` 2,
  `Data.ctl` 2, `Dequeue Priority.ctl` 1, `This Actor.ctl` 1, `Control 1` 1). The 16 pairs of `Message
  Priority.ctl` or `DVR Contents.ctl` and member in the review's list (`1556-cold.md`) are exactly the 16 found.
- Versions: variant `20008000`; the 209 member VIs declare LVSR 20.0.0f0. **Gap**: every other save version.
  Before 10.0 pylabview reads the terminal flags as u16; this rule would refuse such a value.
- No value with zero connected terminals exists here; the smallest pane has 2 slots.
- Not measured: the property in `.lvlib`, `.lvproj` or XControl files.

## Choice

**New command** `read-class-member-panes FILE --expect-sha256 HEX [--offset N] [--limit N]`.
`read-class-private-data` reads another property and its result has a fixed shape.

The copy can be older than the VI itself, so read the VI (`read-connector-pane`) to know its current pane.

Envelope as `read-class-private-data`, with `member_panes` in place of `private_data`. Keys in order:

- `member_panes`: `total`, `decoded`, `refused`, `offset`, `limit`, `returned`, `next_offset`, `rows`
  (`total`/`decoded`/`refused` count all values, not the page).
- row: `locator`, `member`, `url`, `state`, `reason`, `text_length`, `text_utf8_sha256`, `decoded_length`,
  `variant_version`, `type_count`, `kind`, `top`, `slot_count`, `pattern`, `typedefs`, `terminals`, `truncated`.
- `state` is `decoded` or `refused`; `kind` is `pane` or `type`; `top` is `{flat_index, name, type_code}`.
  `kind: type` has `slot_count` and `pattern` null and `terminals` `[]`.
- `typedefs`: `{flat_index, parts}` for every `0xF1` descriptor, in index order; `parts` as
  `_typedef` returns them (`{length, text}`, plus `hex` when not ASCII), null when the layout does not fit.
- `terminals` (connected slots only, slot order): `slot`, `flat_index`, `name`, `type_code`, `type_label`,
  `typedef`, `class_names`, `direction` (`control`/`indicator`), `flags` (8 hex digits, only `0x100` read).
  `name`, `typedef` and `class_names` are null when absent; `type_code` is the code inside a typedef.
- A refused row keeps `locator` to `text_utf8_sha256`; the rest is null (not `[]`).

**Member locator**: `/LVClass/Item[i]/Property[m]/text()`, one `Item[..]` per folder level, 1-based among
siblings of the same tag (the `read-xml-outline` form). Rows are in document order. `member` is `Item@Name`,
`url` is `Item@URL` as stored. A second property of the name on one item gets its own row.

**Paging and caps**: `--offset` 0, `--limit` default 20, max 200. At most 64 `typedefs` and 64 `terminals` per
row (`truncated: true` when cut). Property text at most `classdata.MAX_TEXT`; file at most `MAX_SIZE`.

**Refusals.** Per row, status stays `read`, exit 0: `member-pane-not-bin`, `member-pane-too-large`,
`member-pane-encoding`, `member-pane-layout` (header, length, tail), `member-pane-type-list` (`Malformed`, top
count not 1, index out of range), `member-pane-function-layout`. Whole command: those of
`read-class-private-data` for path, size, family, hash and XML. A file without the property: `total` 0.

**Left out**: comparison with the VI, default values, wiring requirement, function flags, thrall lists, enum
items, refnum element types, cluster members of a terminal, resolving `url`.

`LIMITS` text: "No LabVIEW was run. Each row is a copy of a member's connector pane (for a .ctl member, of the
control's type) stored in the .lvclass file; it can be older than the VI itself, so read the VI to know its
current pane. Decoded by a byte rule measured on save version 20.0. Names are stored strings. Only the output
bit of a terminal's flags is interpreted. Default values, wiring requirements, enum items and appearance are
not read."

## Cost

Stdout of a prototype that builds the result above (`json.dumps(indent=2)`, absolute corpus path; not the
product):

- normal file, `Ping Msg.lvclass`, 3 rows: 11,334 bytes (median of 48 files: 10,653);
- largest, `Message Scripter.lvclass`, 36 rows: 43,431 bytes for the default page of 20, 83,303 bytes for all.

## Test values

`AF` = `Core/ActorFramework/`. Flags are hex. `ME` = `['Actor Framework.lvlib', 'Message Enqueuer.lvclass']`.
`text_utf8_sha256` is given as a 16-digit prefix.

**1. Missed file** `AF Inspection API/Ping msg/Ping Msg.lvclass`, sha256
`b7f1dbb1aae9974c424193a1f8020d30567bcd4172c1795455d341a1d7762432`, total 3. Member `Send Ping.vi`,
`/LVClass/Item[3]/Property[1]/text()`: text 838 (`ad2f3e4a791f36be`), decoded 628, type_count 14, `pane`,
top 13, slot_count 12, pattern 120; typedefs `[(9, ME + ['Message Priority.ctl'])]`.

| slot | flat | name | code | direction | flags | typedef / class_names |
|---|---|---|---|---|---|---|
| 0 | 3 | error out | 80 | indicator | 00000d08 | |
| 1 | 4 | delay in seconds | 10 | indicator | 00000900 | |
| 2 | 5 | timed out? | 33 | indicator | 00000900 | |
| 3 | 6 | Message Enqueuer out | 112 | indicator | 00000d0b | class ME |
| 4 | 7 | actor quit before receiving ping? | 33 | indicator | 00000900 | |
| 7 | 9 | Message Priority (Normal) | 22 | control | 00000800 | typedef ME + `Message Priority.ctl` |
| 8 | 10 | error in (no error) | 80 | control | 00000a00 | |
| 9 | 11 | timeout in ms (5000) | 3 | control | 00000800 | |
| 11 | 12 | Message Enqueuer | 112 | control | 00001000 | class ME |

**2. Missed file, `.ctl` member** `AF Message Priority Queue/Message Priority Queue.lvclass`, sha256
`b1461a85587554284a3224eec5baf8e76a8f5799fe4eadc32cd2ab275e349a3b`, total 7. `DVR Contents.ctl`,
`/LVClass/Item[2]/Property[1]/text()`: text 438 (`103e6f00d3dad6ad`), decoded 328, type_count 8, `type`, top
`{7, 'Priority Queue Internals', 80}`; typedefs `0: [Priority Queue.lvclass, Data.ctl]`, `3: [Data.ctl]`,
`7: [Priority Queue.lvclass, DVR Contents.ctl]`; terminals `[]`.

**3. No typedef** `AF Actor/Actor.lvclass`, sha256
`65e9c455596c6d028bf0f9320fd2416b4e0fadad27af17f3520e584e4ab5ec0e`, total 25. `Count Actors.vi`,
`/LVClass/Item[5]/Property[1]/text()`: text 199 (`e683c77d7a684728`), decoded 149, type_count 3, `pane`, top 2,
slots 12, pattern 120, typedefs `[]`, one terminal: slot 10, flat 1, `Increment?`, 33, control, 00001000.

**4. Out-of-date copy** `AF Message Enqueuer/Message Enqueuer.lvclass`, sha256
`e4f792df4694156191e80b07f7582bb145c922a89a80bbc750d9894a69e1e7c3`, total 5. `Message Priority.ctl`,
`/LVClass/Item[5]/Property[1]/text()`: text 112 (`4639e5d44bfe56c9`), decoded 84, type_count 1, `type`, top
`{0, 'Queue Priority', 22}`, typedefs `[]`.

**5. Smallest pane** `AF LastAck/Last Ack.lvclass`, sha256
`91b74a2aee9846b39a109b48d0044bd4b7ff3b24889e83458cf7f6dc8e565e87`, total 5. `Read Error Report.vi`,
`/LVClass/Item[7]/Property[1]/text()`: text 259 (`9722702f312a7f85`), decoded 194, type_count 6, `pane`, top 5,
slots 2, pattern 8, typedefs `[]`; slot 0, flat 3, `error report`, 80, indicator, 00000900; slot 1, flat 4,
`Last Ack`, 112, control, 00001000, class `[Actor Framework.lvlib, Last Ack.lvclass]`.

**6. Built values** (decoded bytes, hex; encode with `encode` of the slice 32 test):

- *empty pane* (73 bytes; slots 2, pattern 8, type_count 2, top 1, typedefs `[]`, terminals `[]`):
  `20008000000000020005000500000c00400001ffffffff000000010001000000240000000200040000001800f000020000000002000008000000000000000000000001000100000000`
- *typedef terminal* (107 bytes; slots 2, type_count 3, top 2; typedefs `[(1, [L.lvlib, T.ctl])]`; one
  terminal: slot 0, flat 1, name null, code 22, indicator, 00000900):
  `20008000000000020005000500000c00400001ffffffff000000010001000000460000000300040000002200f10000000000000002074c2e6c766c696205542e63746c000c401600000000001800f000020001000002000008000009000000000000000001000200000000`
- *short*: the empty pane without its last byte, `member-pane-layout`.
- *extra byte*: the empty pane plus `00`, `member-pane-layout`.
- *bad character*: the empty pane's text with its first character replaced by `a`, `member-pane-encoding`.
- *wrong property type*: `Type="String"`, `member-pane-not-bin`.

The prototype decoded the two built panes to these values; `classdata.decode`/`inner_file` refused the short,
extra and bad-character values (under their slice 32 reason names).

## Design facts

Reuse (`src/lvagent/`):

- `classdata.py:45` `decode`, `:56` `inner_file` (catch `rsrcread.Refusal` and give the row reason of this
  slice; their reasons say `private-data-*`), `:25-26` `HEADER`/`INNER_OFFSET`, `:66` `_describe` (name,
  inner code, typedef parts, class kind), `:204` `read_class_private_data` (the path, size, family, hash and
  XML steps to copy or share), `:38` `new_class_result`.
- `typelist.py:228` `parse_vctp`, `:79` `_u2p2`. `heapvalues.py:396` `_descriptor`, `:349` `_typedef`,
  `:411` `_nested_payload`, `:553` `_class_names`, `:252` `_text_item`. `typenames.py:76` `label`.
- `xmlread.py:305` `parse_xml_bytes`, `:52` `new_result`, `:149` `_finish`.
- `cli.py:37` `CLASS_DATA_COMMANDS`, `:609` parser, `:653` and `:719` dispatch.
- New code: the function-payload reader (no product reader of code `0xF0` was found in `typelist.py` or
  `heapvalues.py`) and the walk over `Item` elements.

Constants in force: `rsrcread.MAX_SIZE` 16 MiB (`rsrcread.py:18`), `classdata.MAX_TEXT` 4 MiB characters,
`typelist.TYPEDEF_MAX_PARTS` 16, `heapvalues.TYPEDEF_MAX_NAME_BYTES` 1024.

Refusal reasons in force: `path-not-regular-file`, `file-too-large`, `unsupported-family`, `original-hash`,
`encoding-unsupported`, `not-well-formed`, `unknown-save-version`.

Fixture builders: `tests/test_read_class_private_data_cli.py` `encode:35`, `container:45`, `prop:50` (takes
`name`, `kind`), `lvclass:55`, `lab:60`, `typedef:92`; `tests/test_read_type_list_cases.py` `desc:95`,
`vctp_data:101`; `tests/test_read_heap_typedef_cli.py:45` `typedef(parts)`. A function descriptor is
`desc(0xF0, payload=u2p2(N) + indexes + [u16 flags, u16 pattern] + N x u32 + u16 0)`.

## Files

- `src/lvagent/classpanes.py` (new), `src/lvagent/cli.py`.
- `tests/test_read_class_member_panes_cli.py` (new; built values always, corpus cases 1-5 with
  `LABVIEW_ENVIRONMENT`).
- `docs/product/cli.md`: new section "reading slice 36" after the `read-class-private-data` section (command
  line at `:1057`); `docs/product/reading-guide.md`: one line near `:86`.
