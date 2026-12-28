# Paths in blocks VITS and HLPP: measurements and contract for `find-needed-files`

Task #1643, repository `b95b0db1`. No LabVIEW was run. Corpus: every file starting `RSRC 0D 0A` under the prepared environment, `tests/` and `benchmark/` (450 files, and the 5 VIs embedded in them). **R** = `actor-framework` @ `371c631c`. **S** = `0340-reading-slice41-measurements.md`. Parsers: `lvagent.rsrcread`/`linkinfo` and a prototype of S plus this change that replaces `neededfiles._binary` in process. pylabview `5f20e23d` (not from NI) `LVblock.py:6906` `VITS` suggested the tag framing; its `HLPP` (`:3077`) has no parser.

## Layout rule

Both blocks are found through the resource table (`rsrcread.parse`), in the host and in the embedded RSRC bytes of S rule 1. All integers are big-endian.

**`HLPP`**: the payload is exactly one flattened path: `PTH0`, u32 length = block length − 8, u16 type, u16 count, count × (u8 n, bytes). This is what `linkinfo._path_at(payload, 0)` reads. Observed 4 of 4 (1 `.mnu`, 3 embedded VIs). Section id is 0 in the VIs and `0xFFFFFFFF` in the `.mnu`; the rule ignores it.

**`VITS`**: u32 tag count, then per tag u32 *n*, *n* name bytes, u32 *m*, *m* value bytes; the last value ends at the block end. Holds for **431 of 431** blocks (save majors 20-26).

Each value is a flattened variant: u32 version (`20008000`…`26008000`), u32 type count, type descriptors (u16 length with itself, u8 flags, u8 code, …), u16 value count, that many u16 type indexes, data, u32 attribute count. A **path tag** is, in all 14 observed: type count 1, descriptor `0008 0032 ffffffff` (code `0x32` = Path), value count 1, index 0, data = one `PTH0`, attributes `00000000`, so `PTH0` is at value byte 20. Its names are only `_OriginalInstancePath` and `_Wizard`; the rule goes by the type code, not the name.

**Unread bytes.** The data of values with any other type (strings `0x30`, Boolean `0x21`, arrays `0x40`). Three `NI_IconEditor` string values hold a non-empty `PTH0` inside the icon editor's own serialized data (data byte 58): `VI/Frameworks/_blank.png` twice, `GPower/Standard.png` once. A bounded byte search would list these three relative paths, whose base and meaning are unknown, and could match any string that merely contains `PTH0`. **Not listed.** That no load needs them is an inference.

**Relative to what.** Every path tag and help path in the corpus is type 0 (absolute): `<vilib>`, `<helpdir>` or a drive letter. **The corpus does not settle** the base of a relative one.

**Not measured:** `VITS` before save version 6.5 (pylabview skips 4 more bytes per tag; here such a block would give `vits-unread`), variant descriptors of versions below 20, a Path inside a cluster, array, typedef or nested variant.

## Coverage

10 of the files have a non-empty `PTH0` in their own `VITS` and 1 in `HLPP` (#1616 confirmed); 5 embedded VIs add `VITS` paths and 3 of them `HLPP`. **Today** `find-needed-files R <that file>` lists none of the paths below. Offsets are of the `PTH0` in the disk file, read from the bytes. `…AF` = `C/justACS/Actor Framework/Core/ActorFramework`.

| File under R | Block, tag @ offset | Path | With S alone / with this |
|---|---|---|---|
| `Core/AFDebug/DETT Format/Generate Trace.vi` | `_OriginalInstancePath` @5181 | `…AF/tracing/AF Trace Format/Generate Trace.vi` | no / `undecided` |
| `Core/ActorFramework/Inspection API/AF Trace Format/Generate Trace.vi` | same @10194 | the same | no / `undecided` |
| `Core/Testing/Test Harness/AF Trace Queue/Generate Trace.vi` | same @4389 | the same | no / `undecided` |
| `…/Actor with Nesteds/Actor with Nesteds/Actor Core.vi` | same @9250 | `…AF/Actor/Actor Core.vi` | no / `undecided` |
| `…/Actor with Nesteds/Actor with Nesteds/Handle Last Ack Core.vi` | same @8842 | `…AF/Actor/Handle Last Ack Core.vi` | no / `undecided` |
| `…/Actor with Nesteds Messages/Stop Nested Actors Msg/Do.vi` | same @8113 | `…AF/Message/Do.vi` | no / `undecided` |
| `Core/ActorFramework/Actor/Casting Utility For Actors.vim` | same @12862 | `<vilib>/ActorFramework/Actor/Casting Utility For Actors.vim` (its own vi.lib name) | no / `LabVIEW` |
| `Tooling/Unit tests/Missing PPLs on LV project.vi` | `NI_IconEditor` @11293 | `VI/Frameworks/_blank.png` | no / **no** |
| `Tooling/Unit tests/Missing VIs or controls on LV project.vi` | `NI_IconEditor` @12953 | the same | no / **no** |
| `Tooling/Unit tests/Text-Based VI Icon/Test Caller.vi` | `NI_IconEditor` @5250 | `GPower/Standard.png` | no / **no** |
| `Providers/AddActor/Support/Select an Actor.vi` (embedded) | `_Wizard` @9401 | `<vilib>/express/express input/FileDialogConfig.llb/Configure File Dialog.vi` | no / `LabVIEW` |
| same | `_OriginalInstancePath` @9542 | `<vilib>/express/express input/FileDialogBlock.llb/File Dialog Source.vi` | no / `LabVIEW` |
| same | `HLPP` @1160 | `<helpdir>/glang.chm` | no / `LabVIEW` |
| `Providers/MessageMakerProvider/Support/Create Concrete Message for Method.vi` (embedded) | `_Wizard` @9441, `_OriginalInstancePath` @9582, `HLPP` @1200 | the same three | no / `LabVIEW` |
| `…/_Message Maker/_templates/Concrete Message Template/Do.vi` (embedded) | `_OriginalInstancePath` @6849 | `<vilib>/…/Casting Utility For Actors.vim` | yes (link record) / yes |
| `…/_templates/Message Template/Do.vi` (embedded) | same @6837 | the same | yes (link record) / yes |
| `Tooling/deployment/Modify_VIPB_Display_Information.vi` (embedded) | same @28005 | `<vilib>/JDP Science/JSONtext/From JSON Text.vim` | yes (link record) / yes |
| same | `HLPP` @2276 | `<helpdir>/JDP Science/JSONtext Help/From JSON Text_VIM.html` | no / `LabVIEW` |
| `Core/Menus/Categories/Data Communication/_actorframework_msgqueuepair.mnu` | `HLPP` @2500 | `<helpdir>/lvcomm.chm` | **no** / **no**: `.mnu` is not read |

The 47 private data controls of the `.lvclass` files (under all corpus roots) all have `VITS` and none holds a non-empty `PTH0`.

**Expected gain:** all 3 missed rows appear for both express hosts, and for `Providers/AFPP 2024 for 2020.lvproj`, which reaches them. The staged material does not name the subject of project trial 2; `Tooling/CI CD.lvproj` and `Core/AFDebug/AF Debug.lvlib` do not reach these hosts.

## Choice

**Read, in every RSRC file the walk reads and in the VI embedded in it: the link records (S), the path tags of `VITS` and the path of `HLPP`.** S rules 1-8 stay. No new command, option, result key, row key, state, cap or refusal. A byte search and the icon editor data are rejected (see the layout rule). Absolute tag paths are listed as `undecided`, as absolute link paths are, rather than hidden; the tag name lets a caller judge them.

**New rules.**
- T1. Every `VITS` block: a block that does not fit the framing gives `not_decoded` kind `vits-unread` and no row from that block.
- T2. A value whose type list has neither code `0x32` nor `0xF1` (typedef) is skipped. One that has either must be a path tag (layout rule; data starts after the descriptor's stated length), else `vits-unread` and the other tags are still read. A value whose type list cannot be walked is `vits-unread` too.
- T3. Every `HLPP` block: not exactly one `PTH0` that `_path_at` accepts gives `help-path-unread`.
- T4. A path with no non-empty component (empty or not-a-path) gives no row and is not counted.
- T5. State: first component a `<…>` token → `LabVIEW`; else type 1 → `undecided`, reason `relative path in a tag or help path`; else `undecided`, reason `absolute path of the saving computer`. Nothing from a tag or help path is resolved or followed, so `files_read` and `bytes_read` do not change. `path` of an `undecided` row and `stored` are the components joined by `/`.
- T6. Kinds from the embedded VI go to the host. A bad `VITS`/`HLPP` inside it does **not** drop its link records (S rule 2 covers only the `VINS` block and the link records).

**Order** (decides `needed_by` of a row with several sources): host link records, host `VITS` (block, then tag order), host `HLPP`, embedded link records, embedded `VITS`, embedded `HLPP`.

**Locator.** `needed_by`, keys in order:
- host tag: `{path, sha256, block: "VITS", tag, byte_offset}`; host help path: `{path, sha256, block: "HLPP", byte_offset}`;
- embedded: `{path, sha256, embedded_vi: {name, offset, length, sha256}, block, tag (VITS only), byte_offset}`;
- link rows: as today, and as S for embedded ones (`embedded_vi`, `entry`).

`byte_offset` is that of `PTH0` in the RSRC bytes that hold the block (disk file, or the embedded bytes; disk offset = `embedded_vi.offset` + `byte_offset`). `tag` is the name decoded UTF-8 with replacement, first 200 characters. No `command`: no command decodes these values. The name `byte_offset` avoids `offset`, which in `needed_by` is an entry index.

**`LIMITS`** of `find-needed-files`, whole text:

> No LabVIEW was run. Only stored references are followed: item URLs, the parent class and containing library of .lvproj, .lvlib and .lvclass files and the link records of .vi, .vim, .vit, .ctl and .ctt files. Of these five kinds, and of a VI embedded in one (block VINS), the paths that are the whole value of a VITS tag and the help path (HLPP) are listed too, never followed; that LabVIEW needs such a file is not verified. The LabVIEW installation behind `LabVIEW` rows is not checked. Not read: a VINS block inside an embedded VI, paths in class private data, paths inside other VITS values (such as icon editor data), links with a name and no path, output paths of build specifications, friends. Each file is read once with no snapshot across files: a later change shows as a hash mismatch in the next command. For what names a file, use find-declared-references.

**`LIMITS`** of `find-paths-broken-by-move`: replace the two sentences from "Only item URLs" to "other kinds." by:

> Only item URLs, the containing library path and link records are resolved. Paths of VITS tags and help paths, and relative paths of embedded VIs, are never resolved (those without a `<...>` token count in `unresolved`). Not searched: paths in class private data, a VINS block inside an embedded VI, paths inside other VITS values, names without a path, absolute paths, build specifications, friends, path constants and files of other kinds.

**Sentences of S replaced by this file** (all else in S stands):

| S section | Sentence (start) |
|---|---|
| Choice | "**Read the link records of embedded VIs, nothing else.**" |
| Choice | "`find-needed-files` reads no `VITS` or `HLPP` path of *any* file today…" and "**Next slice proposed:**…" (this file is it) |
| Choice, Result | "No new key; row keys and their order are unchanged." (true of rows; `needed_by` gains the forms above) |
| Choice, Locator | "For a row first found in an embedded VI, `needed_by` is…" (now link rows only) |
| Choice, Meaning | "`complete: true` = …" and "It does **not** mean that `VITS` or `HLPP` paths are listed…" (now: every link record, path tag and help path read) |
| Choice, Meaning | "In `LIMITS`, replace … only the link records are read; a VINS block inside one is not opened." |
| Test values | cases 1, 2, 3: row counts, totals, hash A, "No row for the `…_VIM.html`", "None of the 3 missed rows" |
| Design facts | "**Slice 40** (… no caller in `src/` at this commit)…" |

## Cost

Default call (`cli.main`, indented JSON), today → prototype of S and this change together. In-process time, best of 3 (move command: one run), no interpreter start.

| Subject under R | stdout bytes | seconds |
|---|---|---|
| Select an Actor.vi | 54435 → 56979 | 0.021 → 0.021 |
| Create Concrete Message for Method.vi | 74559 → 74567 | 0.052 → 0.054 |
| Concrete Message Template/Do.vi | 10747 → 10772 | 0.008 → 0.009 |
| Message Template/Do.vi | 8374 → 8408 | 0.007 → 0.007 |
| Modify_VIPB_Display_Information.vi | 9798 → 12231 | 0.006 → 0.006 |
| Casting Utility For Actors.vim | 2371 → 3011 | 0.005 → 0.005 |
| Tooling/CI CD.lvproj | 41448 → 43881 | 0.010 → 0.011 |
| Core/AFDebug/AF Debug.lvlib | 69232 → 69289 | 0.053 → 0.054 |
| Providers/AFPP 2024 for 2020.lvproj | 68863 → 68995 | 0.087 → 0.091 |
| `find-paths-broken-by-move` (Modify to `Tooling/x/`) | 6669 → 5818 | 0.175 → 0.170 |

Added work is one pass over two blocks already in memory, linear in their length. `MAX_ROWS` 10000 covers the new rows.

## Test values

**[B]** = read from the bytes; **[P]** = output of the prototype (S and this change). Totals are missing/undecided/in tree/LabVIEW, direct in brackets. Paths are under R.

1. **Select an Actor** `Providers/AddActor/Support/Select an Actor.vi`, `b3c206c4f8d4dc7ba1ed1ac4364f25390619b5f00516c32b73e17772d6d17f35` [B]. [P]: 84 → **87** rows, `files_read` 52, totals 0(0), 3(0), 51(5), 33(7), `complete` true. `embedded_vi` = `{name: "0", offset: 300, length: 11762, sha256: "3b6964a3c5473446d8670ca8a2053dbd832fecff38e16d248f90ba4348e31197"}`. [P, offsets B]:
   - `<helpdir>/glang.chm`: `HLPP`, `byte_offset` 860.
   - `…/FileDialogConfig.llb/Configure File Dialog.vi`: `VITS` `_Wizard`, 9101.
   - `…/FileDialogBlock.llb/File Dialog Source.vi`: `VITS` `_OriginalInstancePath`, 9242.
   - `…/FileDialogBlock.llb/subFile Dialog.vi`: `entry` 1 (S).
2. **Create Concrete Message** `Providers/MessageMakerProvider/Support/Create Concrete Message for Method.vi`, `9bd268f5a3954ab799d77c1db1d9f3a0a10d4218dd0f32a386378600a08ec1dd` [B]. [P]: 211 → **214** rows, `files_read` 154, totals 0(0), 0(0), 153(8), 61(4), `complete` false (one other file, `private-data-paths`). `embedded_vi` `{name: "1", offset: 300, length: 11802, sha256: "49c2473c932d6900951284fa2a1e383346c8110d3d924c1d6a09fa970923cba9"}`; same 4 locators with `byte_offset` 900, 9141, 9282 and `entry` 1.
3. **Trial project** `Tooling/CI CD.lvproj`, `8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a` [B]. [P]: 66 → **69** rows (S alone 68, reproduced with its hash A), totals 0(0), 0(0), 13(13), 56(0), `files_read` 14, `complete` true, `not_followed` 0/1/22, hash T unchanged `bbaa00fb21f7952edb5e46ee49feb974dcf859ce4c93ce2caf22a141f9858f9f`, hash A `a7c28d9b18e5869f10bcad3ec2059ff18a08fdd4792b5be077afa7efc2ee1b2b` (hashes as defined in 0337). The `…_VIM.html` row: `distance` 2, `needed_by.path` the Modify VI, `block` `HLPP`, `byte_offset` 1976, `embedded_vi.offset` 300. Modify as subject: 12 → **15** rows, all `LabVIEW`, direct, `complete` true.
4. **Own `VITS` path.** `Core/ActorFramework/Actor/Casting Utility For Actors.vim`, `b9e24bd166805b46c46dcb2723474035bbc1fc62f76d3ae756813fea56efd059` [B]. [P]: 0 → **1** row, `LabVIEW`, its own vi.lib path, `needed_by` `VITS` `_OriginalInstancePath` `byte_offset` 12862 [B]; `complete` true.
5. **Absolute, and icon data.** `…/Actor with Nesteds/Actor with Nesteds/Actor Core.vi` (full path `Core/Testing/Test Harness/…`), `3e9f94f3470814b745567ff97ce46bd053b1c7822893923a5ff1260376f94acc` [B]: [P] 133 → 137 rows, its own tag gives `undecided` `…AF/Actor/Actor Core.vi`, `byte_offset` 9250 [B]. `Tooling/Unit tests/Text-Based VI Icon/Test Caller.vi`, `bcad065f9d6b4b8359528dfed3699b828eaa6021d9d36fe570910232738b4214`: [P] 9 → 9 rows, no `…Standard.png`, `complete` true.
6. **Built files** (subject `h.vi` alone in ROOT, `rsrc.build`, all [P]):
   - `V` = `00000001000000017400000031200080000000000100080032ffffffff00010000505448300000001100000002073c76696c69623e04612e766900000000`
   - `H` = `505448300000001400000002093c68656c706469723e05622e63686d`
   - good, `build([("VITS",0,V), ("HLPP",0,H)])` (252 bytes, `c92f8d98858d94df09ff3771d9c798057be386f4e179f3a52a0163fc5c707e9e`): `LabVIEW` `<helpdir>/b.chm` (`byte_offset` 104), `LabVIEW` `<vilib>/a.vi` (tag `t`, 69); `complete` true.
   - cut, `V[:-1]` and `H[:-1]`: no rows, `complete` false, `["help-path-unread", "vits-unread"]`, exit 0.
   - bad value (tag `bad` has attribute count 1, tag `t` is good): `000000020000000362616400000031200080000000000100080032ffffffff00010000505448300000001100000002073c76696c69623e047a2e766900000001000000017400000031200080000000000100080032ffffffff00010000505448300000001100000002073c76696c69623e04612e766900000000`: one row `<vilib>/a.vi` (129), `["vits-unread"]`.
   - relative and empty: `0000000200000001740000002c200080000000000100080032ffffffff00010000505448300000000c00010002016405722e706e6700000000000000016500000024200080000000000100080032ffffffff0001000050544830000000040000000000000000`: one row `undecided` `d/r.png` (`relative path in a tag or help path`, 69), `complete` true.
   - embedded: `H(build([("VITS",0,V)]))` with S's `H(x)`: one row `<vilib>/a.vi`, `embedded_vi.offset` 344, `length` 188, `VITS` `t`, `byte_offset` 69. S case 4 gives the same rows as in S.

## Design facts

At `b95b0db1`:
- `src/lvagent/neededfiles.py`: `LIMITS` :27, `_is_token` :39, `_link` :69 (not for tags: it reads a type 1 path as a walk step), `_Facts` :82, `_entries` :88, `_binary` :101 (`VINS` test :103), `_private_data` :116 (unchanged), `_facts` :172, `_walk` :255; a `LabVIEW` row naming the file itself is **not** skipped (:302 skips only `in tree`/`missing`); `needed_by` :310 is `{path, sha256, **how()}`.
- `src/lvagent/linkinfo.py`: `_path_at` :69 → `(type, components, size)`, `None` if invalid (non-UTF-8 component, over `MAX_COMPONENTS` 16 (:28), length mismatch); `_save_major` :135, `decode_block` :143. `rsrcread.parse` :40 gives blocks `{type, id, offset, length}`.
- Constants: `rsrcread.MAX_SIZE` 16 MiB, `MAX_BLOCKS` 1024 (:18-19); `MAX_FILES` 2000, `MAX_TOTAL` 128 MiB (`refindex.py:18-19`); `MAX_ENTRIES` 100000, `DEFAULT_LIMIT` 100, `MAX_LIMIT` 200, `MAX_UNDECIDED` 200 (`typedefusers.py:20-25`); `neededfiles.MAX_ROWS` 10000 (:23). Tags and help paths do not count toward `MAX_ENTRIES`; every loop over `VITS` must check bounds, so a huge tag or type count ends at the block end.
- Fixtures: `tests/rsrc_support.py:124` `build`; `tests/test_find_needed_files_cli.py:33` `u32`, `:37` `link`; `tests/test_find_typedef_users_cli.py:76` `links`. No builder for `VITS` values or a bare path exists.
- **`find-paths-broken-by-move`** (`src/lvagent/brokenpaths.py`, calls `_facts` at :104): tags and help paths never yield kind `path`, so no new broken row. Each `undecided` reference adds to `unresolved` (:127-128). With S and this change on R: `absolute path of the saving computer` 58 → 64, `no leading parent step` 8 → 3 (instance links gone), `not_decoded` 20 → 15, `complete` false both times [P]. `vits-unread` and `help-path-unread` can appear in its `not_decoded`.

**Unverified, needs LabVIEW:** what `_OriginalInstancePath`, `_Wizard` and `HLPP` mean at run time; whether a load or edit needs those files (top-level `_OriginalInstancePath` values look like stale origins); where a relative one starts; that the `<vilib>` and `<helpdir>` files exist in an install.

## Files

For slice 41 and this change together:
- `src/lvagent/neededfiles.py`; `src/lvagent/brokenpaths.py` (`LIMITS` only).
- New `tests/test_find_needed_files_embedded.py` (S cases 4-6, case 6 here, corpus cases 1, 2, 4, 5); case 3 in `tests/test_find_needed_files_cases.py:69`.
- `docs/product/cli.md`: "Reading slice 37" (:1240; `embedded-vi` :1259, the `needed_by` forms, the two new kinds) and "Reading slice 40" (:1344; "Not searched" :1364 says `VITS` tags and embedded VIs).
- `docs/product/project-guide.md:29` (S).
