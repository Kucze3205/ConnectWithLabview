# 0330: merged reading rules on VIs no slice used (task #1531)

**Finding:** on 224 new files, every compared value of `lvagent` equals the second reading. There is one defect:
`read-link-entries` refuses the four LabVIEW 2013 files (rule known, `ready`). Loops, tunnel types and string
selectors do not occur in the new versions, so they were not tested there.

Repo revision `8d2824ee`; pylabview `5f20e23d`; no LabVIEW was run.

## Files

235 VI/CTL entries, 227 unique by sha256; 3 are byte-identical to loose files of `actor-framework/` and left out: 224.
Version from the `LVSR` bytes. Totals per version equal the Policymaker's count (13.0: 4, 14.0: 37, 15.0: 16, 16.0: 1,
20.0: 142, 21.0: 17, 23.0: 5, 26.0: 5); no difference. The five 26.0 files say 26.3 in `vers` and 26.0 in `LVSR`.

| source (under `$LABVIEW_ENVIRONMENT`) | archive sha256 | entries | files by version |
|---|---|---|---|
| `actor-framework/Documentation/Test Plan/Test Harness Master.zip` | `34b7d61d…` | 50 (8 duplicates) | 13.0: 4, 14.0: 37, 16.0: 1 |
| same folder, `AF Debug VAN Test Harness.zip` | `d755a63c…` | 12 | 15.0: 12 |
| same folder, `PPL Test.zip` | `1174da0d…` | 4 | 15.0: 4 |
| `pylavi/` (loose files) | - | 27 | 21.0: 17, 23.0: 5, 26.0: 5 |
| `actor-framework/Builds/actor_framework_2024_for_2020-2.0.0.23.vip` | `73d702c0…` | 142 | 20.0: 139 (131 `.vi`, 7 `.ctl`, 1 `.vim`) + 3 identical |

The 20.0 package files are near copies of loose files. They have their own table and are **not** new evidence.
`Images.zip` holds no VI or CTL.

## Method

- `read-rsrc-inventory`, `read-diagram-graph --heap BDHb` (plain and `--texts`), `read-connector-pane`,
  `read-link-entries`, `read-type-list` and `read-heap-values --tag OF__ConstValue` ran on every file, all pages.
- pylabview parsed `VCTP`, `DTHP`, `BDHb`, `FPHb`, `CONP`, `STRG`, `LIvi`, `LIfp`, `LIbd` from the same bytes.
- **Limit of independence:** for heap fields pylabview gives only the parsed objects. The joins (node set, terminal to
  DCO, DCO `typeDesc` through `DTHP`, signal ends, label part) are the product's rules written again in the script.
  Equality there shows that the two byte parsers agree and the joins resolve, not that the rules mean what LabVIEW means.
  Independent routes: pane slot type and label from the `CONP` function type, the type list, link entries, `STRG`.
- Scripts: artifacts `heldout-*.py` of #1531 (`extract`, `run`, `g_cmp`, `o_cmp`, `link13b`), run with `python3 -I -B`
  from the repo root; raw output `graph.txt`, `other.txt`.

## Results by version

A single number `N` means compared N, equal N, different 0, refused 0, not comparable 0.
Otherwise the cell is `compared/equal/different/refused/not comparable`. `-` means the files hold none.

### New files

| field (unit) | 13.0 | 14.0 | 15.0 | 16.0 | 21.0 | 23.0 | 26.0 |
|---|---|---|---|---|---|---|---|
| files | 4 | 37 | 16 | 1 | 17 | 5 | 5 |
| node set, node class (nodes) | 34 | 355 | 188 | 7 | 31 | 10 | 10 |
| terminal count (nodes) | 34 | 355 | 188 | 7 | 31 | 10 | 10 |
| wires: ends and source | 4 | 287 | 189 | 4 | 7 | 10 | 10 |
| types: type list descriptor | 244 | 1921 | 544 | 14 | 327 | 79 | 25 |
| types: flat and top counts (files) | 4 | 37 | 16 | 1 | 17 | 5 | 5 |
| types: class names | 12 | 121 | 68 | 3 | - | - | - |
| types: enum items | 4 | 5 | 7 | - | - | - | - |
| types: terminal DCO and type | 30 | 705 | 559 | 10 | 40 | 25 | 25 |
| labels: terminal | 30 | 630 | 424 | 10 | 13 | 20 | 20 |
| labels: node | - | 46 | 40 | - | 5 | - | - |
| labels: front panel terminal | 30 | 185 | 68 | 5 | 7 | - | - |
| labels: diagram comment | - | 28 | 16 | - | 1 | - | - |
| constants: decoded value | - | 0/0/0/0/7 | 15/15/0/0/9 | - | - | 10 | 10 |
| constants: stored bytes | - | 7 | 24 | - | - | 10 | 10 |
| case values (case structures) | - | 20 | 10 | - | - | - | - |
| pane: `con_id`, slot count, connected slots (files) | 4 | 37 | 16 | 1 | 17 | 5 | 5 |
| pane: slot DCO, flags, type, label | 30 | 185 | 67 | 5 | - | - | - |
| pane: direction | 0/0/0/0/30 | 0/0/0/0/185 | 0/0/0/0/67 | 0/0/0/0/5 | - | - | - |
| link entries: ident | 0/0/0/33/0 | 277 | 184 | 1/1/0/0/7 | 8 | - | - |
| link entries: paths | 0/0/0/37/0 | 292 | 205 | 1 (rest nc) | 12 | - | - |
| VI description present | 4 | 9 | 8 | - | - | - | - |
| VI description absent in both | - | 28 | 8 | 1 | 17 | 5 | 5 |

### Version 20 package files (near copies, not new evidence)

| field | 20.0 (139 files) |
|---|---|
| node set, node class, terminal count | 1940 |
| wires | 2143 |
| tunnel type | 180 |
| type list descriptor; class names; enum items | 3570; 437; 51 |
| terminal DCO and type; terminal label | 6881; 4868 |
| labels: node; panel terminal; comment | 405; 528; 188 |
| constants: decoded value | 131/131/0/14/42 |
| constants: stored bytes | 184/184/0/0/3 |
| case values; case strings | 88; 3 |
| pane: `con_id`, connected slots (files) | 139 |
| pane: slot count, slot set from the function type (files) | 131/131/0/0/8 |
| pane: slot DCO, flags, type, label; direction | 523; 0/0/0/0/523 |
| link entries: ident | 320/320/0/0/1051 |
| link entries: paths | 463 (rest nc) |
| VI description present; absent in both | 95; 44 |

The 14 refused constants are the product's declared `element-unread` and `type-not-scalar` (value null, not guessed).
`node class` and `labels_unread` show no refusal in any file.

## Defects

| # | field, command | code | status | files, versions |
|---|---|---|---|---|
| D1 | link entries, `read-link-entries` | `src/lvagent/linkinfo.py:129` reads the count at payload offset 6; refusal raised at `:135-137` | **ready** | 4 files (12 blocks), 13.0 |

**D1 `linkinfo-count-mismatch`.** Example: `Test Harness Master.zip`, member
`Test Harness/VI Prototypes/Prototype Send Data Abstract.vi`, sha256
`b4b9ea28a808970b1ac63555a946d0ea2fc05e3a31a5c28ff8c67a49433729d0`, block `LIvi` (payload at file offset 224).

- Given: header count 525365871 (`0x1F50726F`) at payload 6 (file 230); 4 entry markers.
- Expected: count 4 at payload 40 (file 264).
- Bytes: at 224 `00 01 4c 56 49 4e 1f 50 72 6f 74 6f` (u16 1, `LVIN`, **length 31**, `Proto`...);
  around 264 `76 69 00 00 00 00 00 04 00 02 56 49` (end of name, two zero bytes, u32 4, marker `00 02`, `VI`...).
- Parser at fault: `lvagent`. The markers are right; the "count" is the start of a name.

**Rule** (all 12 blocks; same as pylabview `LVblock.py:2267-2272`, used there below version 14.0.0.3):
`u16 1`, 4-byte header ident, Pascal string (the VI's name, qualified when it has an owner) padded so that the next
offset is even, `u16 N`, `2*N` bytes, `u32 count`, then the entries in the layout `lvagent` already reads; the block
ends `00 03`. `N` is 0 in all 12 blocks: refuse `N > 0` (not seen). Choose the layout by save version (major < 14).
In the bytes, byte 6 is non-zero in all 12 blocks of 13.0 and zero in all 660 blocks of the other new and package files.

**Test values** (payload offsets; `count` and marker positions):

| member (under `Test Harness/VI Prototypes/`), sha256 prefix | `LIvi` | `LIfp` | `LIbd` |
|---|---|---|---|
| `Prototype Send Data Abstract.vi` `b4b9ea28a808` | 4 at 40; 44, 209, 395, 573 | 7; 44, 224, 404, 676, 864, 984, 1104 | 0 (46 bytes) |
| `Prototype Send NoData Abstract.vi` `a5f201221673` | 4 at 76; 80, 142, 305, 491 | 5; 80, 260, 440, 712, 864 | 0 (82 bytes) |
| `Prototype Send Operation.vi` `564a04581063` | 2 at 36; 40, 205 | 3; 40, 220, 400 | 0 (42 bytes) |
| `Prototype Send Write Data Set.vi` `222940e10e56` | 3 at 42; 46, 209, 395 | 5; 46, 224, 404, 676, 796 | 0 (48 bytes) |

With this start, `linkinfo._scan_paths` on the entries gives 33 entries and 37 paths, all idents and paths equal to
pylabview, none unparsed (`link13b.py`). Synthetic payload, count 0, name `ab.vi`:
`00 01 4c 56 49 4e 05 61 62 2e 76 69 00 00 00 00 00 00 00 03` (name ends at 12, already even; `N`=0 at 12, count at 14).

## Not comparable

| what | count | reason |
|---|---|---|
| link entries after pylabview's parse stops, 16.0 | 7 (1 file, `375c62f1e311`) | pylabview's fault: `LIvi` "incorrectly ended with 0 after VIPI", parsed 131 of 354 bytes; `LIfp` `FPPI` offset list length exceeds its limit |
| same, 20.0 package | 1051 | pylabview stops in `LIvi` `VIPI`, `LIfp` `FPPI`, some `LIbd` idents. For these and the row above only `header count` = entries found was checked (it holds) |
| decoded constants: cluster, class refnum, path, control refnum | 7 (14.0), 9 (15.0), 42 (20.0) | pylabview gives stored bytes only; the bytes are equal |
| stored bytes of long constants | 3 (20.0) | `lvagent` omits `hex` above its length cap |
| pane slot direction | all slots | pylabview does not interpret `objFlags`; the flags are equal |
| pane checks against the function type | 8 files (20.0) | the `CONP` descriptor is not a function: 7 `.ctl`, 1 `.vi` |

## Limits

- **Not exercised by new files:** loops and loop tunnels (`forLoop`, `whileLoop`, `lpTun`: none in 13.0-16.0 and
  21.0-26.0), so tunnel types are untested there; case string selectors; 13.0 has only 2 node classes, 23.0 and 26.0
  also 2. Versions 13.0-16.0 hold 14 classes; 16.0 is one file.
- **Not compared:** `selector_text`, node, method and XNode names, `item_names`, `frames`, `default_frame`, `chain`,
  `pair`, primitive numbers, direction and source/sink meaning.
- The files are test harnesses, parser test files and a near copy of the fitted corpus: not a sample of LabVIEW code.
- Unverified LabVIEW behaviour: what LabVIEW displays or runs for any field; that the 2013 name string is the VI's
  name in LabVIEW's sense; layouts below 13.0 and between 16.0 and 20.0.
