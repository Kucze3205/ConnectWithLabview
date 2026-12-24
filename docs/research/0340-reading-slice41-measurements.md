# 0340 Reader slice 41: the VIs embedded in other files and what they need

Task #1616. No LabVIEW was run. Corpus: every file starting `RSRC 0D 0A` under the prepared environment, `tests/` and `benchmark/` (450 files; 5 have a `VINS` block, all in `actor-framework` @ `371c631c`, below **R**). Parsers: `lvagent.rsrcread`/`linkinfo`, plus a raw `PTH0` byte scan of the session's own. pylabview `5f20e23d` (not from NI) is used only where named. Prototype: artifact `proto.py` (replaces `neededfiles._binary` in process).

## Layout rule

**Observed in all 5 hosts.** The host's resource table has two `VINS` entries, `(id, name offset 0xFFFFFFFF, 0, rel, 0)` with `(0, rel 0)` and `(1, rel 264)`. The data section starts at file offset 32. A section header is one u32 BE length; the payload follows, zero-padded to 4.

| File offset | Bytes |
|---|---|
| 32 | u32 `00000104` (260), header of section 0 |
| 36..295 | section 0: u32 BE `1`, u8 *n*, *n* bytes of name, zeros up to 260 (4 + one 256-byte Pascal string). **Not** an RSRC file |
| 296 | u32 length *L*, header of section 1 |
| 300..300+*L*-1 | section 1: a **complete RSRC file** from its byte 0; `rsrcread.parse` accepts it, `trailing_bytes` 0 |

| Host under R | host sha256 (first 16) | name in section 0 | *L* | pad |
|---|---|---|---|---|
| `Providers/AddActor/Support/Select an Actor.vi` | `b3c206c4f8d4dc7b` | `0` | 11762 | 2 |
| `Providers/MessageMakerProvider/Support/Create Concrete Message for Method.vi` | `9bd268f5a3954ab7` | `1` | 11802 | 2 |
| `…/_Message Maker/_templates/Concrete Message Template/Do.vi` | `6a2a5d25c7d64ca4` | `34700b1e-4b1b-4205-ab4b-28631ba2a4c6.vi` | 8528 | 0 |
| `…/_Message Maker/_templates/Message Template/Do.vi` | `5b23e9d75732961d` | `9ef47adc-f318-494c-9b8b-6df3216d6863.vi` | 8516 | 0 |
| `Tooling/deployment/Modify_VIPB_Display_Information.vi` | `5b65527fcc68602d` | `4199a0e4-84aa-42fd-b3f5-f9ce2ee7846d.vi` | 30376 | 0 |

No section fails this rule.

**Naming.** The same string is (a) in section 0, (b) the file name in the embedded file's own name area, (c) the one path component of a host `LIbd` entry: `IUVI`, qualified name `Instance`/name, `PTH0` type 1, parts `["<name>"]`. The name need not end in `.vi` (`0`, `1`). The table gives `VINS` sections no name.

**Nesting.** None of the 5 embedded files has a `VINS` block: whether one can hold another is **not settled**. Also not settled: whether the u32 `1` is a count or an index, and the layout of a second instance (pylabview `modRSRC.py:6647` speaks of `VINS` "with multiple entries"). Anything outside the table above is not read.

## Where a relative path of an embedded VI starts

- The host reaches the instance by `["<name>"]`: **no** leading `""`, so no step up from the host file, which gives `host.vi/<name>`.
- Each embedded file has one `LIvi` entry `IVOV` with path `[""]` (bytes `00 02 "IVOV" 00000000 "PTH0" 00000005 0001 0001 00`): one step up. From `host.vi/<name>` that is the host file. pylabview calls `IVOV` `LinkObjInstanceVIToOwnerVI` (`LVlinkinfo.py:4238`), which agrees.
- **No embedded file stores a relative path to any file on disk** (all others are `<vilib>` or `<helpdir>`). The corpus therefore **does not settle** the start folder for such a path: it is `undecided`. The reading `host.vi/<name>` is an inference for the owner link only. (Contract 0337 records a `Tooling/deployment` row of review #1599 from a `..` path of an embedded VI; that is what a start at the host file itself would give.)

## Coverage

Names in the link records (`LIvi`, `LIfp`, `LIbd`) of each embedded file, `IVOV` left out, against `find-needed-files R <host>` today:

| Host | names | new (all `LabVIEW`) | already known | undecided | rows today → prototype |
|---|---|---|---|---|---|
| Select an Actor | 1 | `<vilib>/express/express input/FileDialogBlock.llb/subFile Dialog.vi` | 0 | 0 | 84 → 84 |
| Create Concrete Message | 1 | the same | 0 | 0 | 211 → 211 |
| Concrete Message Template/Do | 2 | `<vilib>/ActorFramework/Actor/Casting Utility For Actors.vim` | 1 | 0 | 12 → 12 |
| Message Template/Do | 2 | the same | 1 | 0 | 9 → 9 |
| Modify_VIPB… | 7 | `<vilib>/JDP Science/JSONtext/` `From JSON Text.vim`, `JSON text to Variant.vi`, `JSONtext.lvlib` | 4 | 0 | 12 → 14 |

Every host also **loses one row**: today its link to its own instance is listed as `undecided` `<name>` ("no leading parent step"). `not_decoded` loses all 5 `embedded-vi` entries; 4 hosts become `complete: true` (Create Concrete Message stays false for another file's `private-data-paths`).

**The 3 missed rows** (file offsets of the `PTH0` in the two express hosts):

| Missed row | Block of the embedded VI | Select an Actor | Create Concrete Message |
|---|---|---|---|
| `<vilib>/express/express input/FileDialogBlock.llb/File Dialog Source.vi` | `VITS` | 9542 | 9582 |
| `<vilib>/express/express input/FileDialogConfig.llb/Configure File Dialog.vi` | `VITS` | 9401 | 9441 |
| `<helpdir>/glang.chm` | `HLPP` | 1160 | 1200 |

**With link records only, all 3 stay open.** So does `<helpdir>/JDP Science/JSONtext Help/From JSON Text_VIM.html` (Modify, `HLPP`, offset 2276).

## Choice

**Read the link records of embedded VIs, nothing else.** `find-needed-files` reads no `VITS` or `HLPP` path of *any* file today: 10 of the 420 RSRC files under R hold a `PTH0` path in their own `VITS` and 1 in `HLPP`. That is a reading gap of all VIs, with a layout not measured here. **Next slice proposed:** `PTH0` paths of `VITS` and `HLPP` in every RSRC file, embedded ones included; it is what closes the 3 rows.

Rules, for every RSRC file the walk reads (the subject included):

1. The `VINS` block fits when its ids are exactly {0, 1} (one each), section 0 is 260 bytes with u32 1, *n* ≥ 1 and zeros after the name, and `rsrcread.parse` accepts section 1. Its link records are then read with the save version of the **embedded** file.
2. If it does not fit, or decoding the embedded file raises anything, the host gets kind `embedded-vi`, keeps all its own references (the instance link stays an `undecided` row) and takes none from the embedded file. The run does not fail.
3. A `VINS` block inside the embedded file is not opened (depth 1); the embedded file's link records are read and the host gets `embedded-vi`.
4. A private data control with `VINS` stays `embedded-vi` (unchanged).
5. In an embedded file, an `IVOV` entry whose only path is `[""]` is skipped: no row, not `link-without-path`, not counted.
6. In the host, a type 1 path equal to `[<name>]` of an instance that was read is skipped.
7. `<…>` tokens give `LabVIEW` rows; absolute paths keep today's reasons; **any other relative path in an embedded file** is `undecided`, reason `relative path in an embedded VI`, `path` = the stored parts joined by `/`.
8. `link-without-path`, `link-path-unparsed` and `links_without_path` of embedded entries count for the host.

**Result.** No new key; row keys and their order are unchanged. Row order, `counts`, paging and `needed_files` envelope are unchanged. An embedded name has `distance` of host + 1 (same as the host's own links) and `needed_by.path` = the host. Host references come before embedded ones, so a name in both keeps the host's locator.

**Locator.** For a row first found in an embedded VI, `needed_by` is `{path, sha256, embedded_vi: {name, offset, length, sha256}, entry}`: **no** `command` or `offset` key, because no command can open it in place. `path`/`sha256` are the host's; bytes `[offset, offset+length)` of the host are a RSRC file with `embedded_vi.sha256`; `entry` is the index in `read-link-entries <saved bytes> --expect-sha256 <embedded_vi.sha256>` (checked for Modify entries 1 and 6).

**Caps and refusals.** No new cap and no new refusal reason. `files_read` and `bytes_read` count disk files only (embedded bytes are already counted). `MAX_ROWS` covers the new rows.

**Meaning.** `embedded-vi` = a `VINS` block whose content was not (fully) read (rules 2-4). `complete: true` = every reference the command reads was read, embedded link records included. It does **not** mean that `VITS` or `HLPP` paths are listed: Select an Actor becomes `complete: true` with the 3 rows absent. In `LIMITS`, replace "the contents of VINS blocks (embedded VIs)," by "help paths (HLPP)," and add "Of an embedded VI (block VINS) only the link records are read; a VINS block inside one is not opened."

**Other commands (not in this slice).** They should not open an embedded VI by an address in the host now. The locator's `offset`, `length` and `sha256` already let a caller save the bytes and use any RSRC reader on them. If a reading trial shows that step costs callers, add one shared address option to the RSRC readers as its own slice, rather than one form per command.

**Unverified, needs LabVIEW:** that it loads an instance from `VINS`; that `host.vi/<name>` is its base for relative paths; what `IVOV`, the `VITS` tags and `HLPP` mean at run time; that the `<vilib>` files exist in an install; whether instances nest or repeat.

## Cost

Default call (`cli.main`, indented JSON), today → prototype. In-process time, without interpreter start.

| Host | stdout bytes | seconds |
|---|---|---|
| Select an Actor | 54435 → 54558 | 0.022 → 0.022 |
| Create Concrete Message | 74559 → 74567 (new row is past the first page) | 0.053 → 0.053 |
| Concrete …/Do | 10747 → 10772 | 0.008 → 0.010 |
| Message …/Do | 8374 → 8408 | 0.006 → 0.006 |
| Modify_VIPB… | 9798 → 11393 | 0.005 → 0.005 |

Added work per host is one parse and decode of bytes already in memory. Count caps as above.

## Test values

Corpus values are prototype output; embedded paths were also read by the raw `PTH0` scan at the offsets given.

1. **Modify** (`Tooling/deployment/Modify_VIPB_Display_Information.vi`, `5b65527fcc68602d1341d2a741dd907196db66bc68152ca707c4f6c66322af4e`). Today 12 rows (1 `undecided`, 11 `LabVIEW`); new **14 rows, all `LabVIEW`, all direct**, `complete` true. New names: the three `JSONtext` paths above (raw: offsets 662, 9332, 9416). `embedded_vi` = `{name: "4199a0e4-84aa-42fd-b3f5-f9ce2ee7846d.vi", offset: 300, length: 30376, sha256: "6a732a4d3a9a66981e41b09ee18d80047c4a954124241b06dfd3ad7a8672519d"}`; `entry` 1 (`From JSON Text.vim`), 6 (`JSON text to Variant.vi`, `JSONtext.lvlib`). No row for the `…_VIM.html`.
2. **Select an Actor** (`b3c206c4f8d4dc7ba1ed1ac4364f25390619b5f00516c32b73e17772d6d17f35`): 84 rows, `files_read` 52. Totals (direct) missing/undecided/in tree/LabVIEW: today 0(0), 4(1), 51(5), 29(3); new 0(0), 3(0), 51(5), 30(4); `complete` false → true. New row `…/subFile Dialog.vi` (raw: offset 7302), `entry` 1, `embedded_vi` = `{name: "0", offset: 300, length: 11762, sha256: "3b6964a3c5473446d8670ca8a2053dbd832fecff38e16d248f90ba4348e31197"}`. None of the 3 missed rows.
3. **Trial project** `Tooling/CI CD.lvproj` (`8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a`): rows 66 → **68**; totals `[0, 0, 13, 55]`, direct `[0, 0, 13, 0]`, `files_read` 14, `complete` true, `not_followed` unchanged (0/1/22). Hash T (0337 definition) unchanged `bbaa00fb21f7952edb5e46ee49feb974dcf859ce4c93ce2caf22a141f9858f9f`; hash A becomes `b3e70d2aaff95ea7b515d611f983c5cb8d41f3f0f9980c31f01df77747368413`.

**Built files** (subject `h.vi`, alone in ROOT). With `link`, `links`, `rsrc.build` of the test modules:

- `S0` = hex `0000000104692e7669` followed by zeros to 260 bytes (name `i.vi`).
- `I` = `build([links(link([b"<vilib>", b"a.vi"]), link([b"", b"b.vi"]), link([b""], ident=b"IVOV"))])`: 220 bytes, sha256 `e52532e6178c560f4c6b0bb26884165cae958b338df84759cc5bf3c9ad86688e`.
- `H(x)` = `build([links(link([b"i.vi"], ident=b"IUVI")), ("VINS", 0, S0), ("VINS", 1, x)])`.

4. **Good**, `H(I)`: `complete` true, `links_without_path` 0, two rows: `undecided` `/b.vi` (`relative path in an embedded VI`, `entry` 1) and `LabVIEW` `<vilib>/a.vi` (`entry` 0); `embedded_vi.offset` 344, `length` 220; no `i.vi` row.
5. **Cut**, `H(I[:32])`, and **not RSRC**, `H(bytes.fromhex("6e6f742061205649"))`: `complete` false, `not_decoded` `h.vi` `["embedded-vi"]`, one row `undecided` `i.vi` (`no leading parent step`, host `offset` 0).
6. **Nested**, `H(build([links(link([b"<vilib>", b"a.vi"])), ("VINS", 0, S0), ("VINS", 1, build([links()]))]))`: one row `LabVIEW` `<vilib>/a.vi` with `embedded_vi.length` 628, no `i.vi` row, `complete` false, `["embedded-vi"]`.

## Design facts

- `src/lvagent/neededfiles.py`: change `_binary(data, facts)` :101 (the `VINS` test :103 and the loop over `_entries` :88); `_link(ptype, parts, how)` :69 is reused; `LIMITS` :27. Unchanged: `_Facts` :82, `_facts` :172, `_Tree.resolve` :210, `_walk` :255 (`needed_by` is `{path, sha256, **how()}`), `_private_data` :116 (its `VINS` test :124). For rule 2, collect the embedded references in a fresh `_Facts` and merge on success.
- `rsrcread.parse` :40 → `(container, blocks)`; a block has `type`, `id`, `offset` (of the payload), `length`; raises `Refusal`. `linkinfo._save_major` :135, `decode_block` :143.
- Constants: `rsrcread.MAX_SIZE` 16 MiB (:18), `MAX_BLOCKS` 1024 (:19); `MAX_FILES` 2000, `MAX_TOTAL` 128 MiB (`refindex.py:18-19`); `MAX_ENTRIES` 100000, `MAX_ROWS` 10000, `DEFAULT_LIMIT` 100, `MAX_LIMIT` 200, `MAX_SHOWN` 200.
- Refusals in force: `usage`, `path-not-directory`, `path-not-regular-file`, `unsupported-family`, the `rsrc-*` reasons of `parse` (subject), `too-many-files`, `total-too-large`, `too-many-entries`, `too-many-rows`, `internal`.
- Fixtures: `tests/rsrc_support.py:124` `build`; `tests/test_find_needed_files_cli.py:33` `u32`, `:37` `link`; `tests/test_find_typedef_users_cli.py:76` `links`. The `("VINS", 0, b"x")` form at `test_find_needed_files_cli.py:238` stays `embedded-vi` under rule 1.
- **Slice 40** (`find-paths-broken-by-move`, reuses `_facts`; no caller in `src/` at this commit): `facts.refs` gains embedded references and loses the instance link; `how()` of an embedded one returns `{embedded_vi, entry}` without `command`/`offset`, so a consumer must not require those keys. Embedded relative paths arrive as `undecided`, never as `path`, so a move cannot be reported as breaking them.

## Files

- Module: `src/lvagent/neededfiles.py` only.
- New test file: `tests/test_find_needed_files_embedded.py` (cases 4-6 and the corpus values 1-2); case 3 belongs in `tests/test_find_needed_files_cases.py:69`.
- `docs/product/cli.md`, section "Reading slice 37" (from :1240): the `embedded-vi` description (:1259) must say rules 2-4; add the `embedded_vi` form of `needed_by` and the skipped links.
- `docs/product/project-guide.md:29` becomes false ("What that instance names is not read", and the instance link no longer appears when read).
- `LIMITS` text as in `## Choice`. `cli.md:421` and `:444` (`find-declared-references` does not search `VINS`) stay true, as does :1267.
