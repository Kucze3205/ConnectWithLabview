# Reading slice 37: which files a project, library, class or VI needs

Measured 2026-12-24 by a prototype over the product decoders (`deps.py`, session artifact) on `$LABVIEW_ENVIRONMENT/actor-framework` (called R). No LabVIEW was run. Contract of `impl-slice37`.

## Layout rule

Every stored path is walked from the **storing file** itself, part by part: an up step (`..` in XML, an empty part in a link) removes one part, the first one removing the file name. A path is a reference only if its first part is an up step, is `<…>`, or is absolute.

| reference | product function | stored form | base, result | case (file under R: bytes → target or state) |
|---|---|---|---|---|
| item `URL`, `.lvproj` | `xmlread.parse_xml_bytes`, every `Item` at any depth | string split at `/` | the `.lvproj` path | `Tooling/CI CD.lvproj`: `URL="../deployment/ApplyVIPC.vi"` → `Tooling/deployment/ApplyVIPC.vi` |
| item `URL`, `.lvlib` | same | same | the `.lvlib` path | `Core/AFDebug/AF Debug.lvlib`: `../DETT Format/DETT Format.lvclass` → `Core/AFDebug/DETT Format/DETT Format.lvclass` |
| item `URL`, `.lvclass` | same | same | the `.lvclass` path | `Core/AFDebug/Protected Actor Handle/Protected Actor Handle.lvclass`: `../Create.vi` → `…/Protected Actor Handle/Create.vi` |
| containing library | same: root `Property Name="NI.Lib.ContainingLibPath"` text | string | the file path | same class: `../../AF Debug.lvlib` → `Core/AFDebug/AF Debug.lvlib` |
| parent class | same: `Item Type="Parent"` `URL` (32 of 47 class files have one) | string | the file path | `Providers/AddActor/Classes/INI Store/INI Store.lvclass`: `URL="../../Actor Store/Actor Store.lvclass"` |
| link record, `.vi .vim .vit .ctl .ctt` | `linkinfo.decode_block` on `LIvi`, `LIfp`, `LIbd`; **every** path of every entry (the second is the owning library of the target) | `PTH0`, u32 size, u16 type, u16 count, Pascal parts | the storing file path | `Core/AFDebug/DETT Format/Generate Trace.vi` (sha `a6adcd48…`) `LIvi` offset 0 `VILB`, file@312 `50544830 00000019 0001 0002 00 13"DETT Format.lvclass"` → `['', 'DETT Format.lvclass']`, same folder |
| names in class private data | `classdata.stored_control` (names only, no path) | RSRC file inside property `NI.LVClass.FlattenedPrivateDataCTL` | none: not followed | `…/Protected Actor Handle.lvclass`: inner `LIvi` @388 holds `////ActorFramework/Inspection API/…/Protected Actor Handle.lvclass` (blind spot below) |

Forms without a plain base:

| form | state, `reason` | case |
|---|---|---|
| first part `<vilib>`, `<userlib>`, `<resource>`, `<helpdir>` or any `<…>` (XML writes `/<vilib>/…`) | `LabVIEW`; the install is not looked at | `…/DETT Format/Generate Trace.vi` `LIbd` offset 5 `IUVI` @3402, type 0, `<vilib>/Utility/SystemLogging/Write to System Log.vi` |
| absolute: link type 0 or 3 without `<…>`; XML leading `/` or `X:` | `undecided`, `absolute path of the saving computer` | `Core/AFDebug/Register Actor Msg/Send Register Actor.vi` (`d11a9f55…`) `LIvi` 3 @811, type 0, `C/justACS/Actor Framework/…/Message.lvclass` |
| relative, no up step first | `undecided`, `no leading parent step` (8 in R: embedded instance VI names, `0`, `1`, a bare DLL name) | `Providers/AddActor/Support/Select an Actor.vi` `LIbd` 2 @18020 `50544830 00000006 0001 0001 01 "0"`; `Core/AF Debug PPL Build.lvproj` `URL="systemLogging.dll"` |
| into a class file (`X.lvclass/X.ctl`; also a `.lvlib`, `.ctl` or VI file with parts left) | the file itself is the row (82 such links in R, all into classes) | `…/Protected Actor Handle/Create.vi` `LIvi` 1 `VICC` @412, `/Protected Actor Handle.lvclass/Protected Actor Handle.ctl` |
| into any other file (`.llb`, `.lvlibp`, `.zip`) below the root | `undecided`, `inside an archive` | none in R |
| `Item Type="Class Private Data"` with no `/` in `URL` | the file's own control: no row | `URL="Protected Actor Handle.ctl"` |
| link entry with no non-empty path | no row. Idents `H2CC`, `V2CC` (all 40 in R, names like `RUN_TIME_ENGINE`; inferred conditional symbols) are counted in `not_followed.links_without_path`; any other ident gives `not_decoded` `link-without-path` | `Tooling/PrepareIESource.vi` `LIvi` 0 `V2CC` @292 `50544830 00000000` |

The owner library of a VI is also stored by name only (block `LIBN`). Not used: all 367 VI and control files of R with `LIBN` also reach the last name by a path.

**States.** `in tree`: the resolved path is a regular file under ROOT. `LabVIEW`: `<…>`. `missing`: under ROOT and not there (R: 2 links, e.g. `Tooling/Force Icon Editor to Unload.vi` `LIvi` 1 @404 `['', 'resource', 'plugins', …, 'Get Icon Editor Context.vi']`, which leads to `Tooling/resource/…`). `undecided`: always with `reason`; also `outside the root` (never stat'ed), `symbolic link`, `unreadable folder`, `a folder, not a file`, `several names differ only in case`, link type 2 `not a path`.

**Same names** stay apart because a row is one resolved path (`LabVIEW` and `undecided`: one stored path). **Case:** exact name first; otherwise, part by part, the one name equal under `refindex.fold` gives `in tree` with the disk spelling and `case_differs: true`; two or more give `undecided`. `LabVIEW` rows merge under `fold`, keeping the bytewise smallest spelling. R has no case difference. That Windows LabVIEW loads such a file is unverified.

**Not dependencies.** `Item Type="Friended …"`: skipped, counted in `not_followed.friends`. `Item Type="Build"`: whole subtree skipped, counted in `build_specifications`; output paths are `Property Type="Path"` and are never read. `Item Type="Folder"` without `URL` is virtual: its items are walked. With `URL` (none in R) its contents are unknown: `not_decoded` `folder-url`. None of the three is listed as a row. Items under `Type="Dependencies"` are followed (stored by LabVIEW; may be stale).

## Coverage

P = `Tooling/CI CD.lvproj`, L = `Core/AFDebug/AF Debug.lvlib`. Review list: `1586-cold.json` (issue #1586); trial list: `1585-closure.json` (#1585).

| subject, state | review | found | trial | found |
|---|---|---|---|---|
| P in tree / LabVIEW / undecided / embedded | 13 / 56 / 0 / 2 = 71 | 13 / 52 / 1 / 0 = 66 | 13 / 52 / 1 = 66 | 66, 0 extra, 0 missed |
| L in tree / LabVIEW / undecided / embedded | 130 / 8 / 5 / 11 = 154 | 130 / 8 / 4 / 0 = 142 | 130 / 8 / 4 = 142 | 142, 0 extra, 0 missed |

No `missing` row for either subject. No file found by both has another state.

Differences from the review list:

- P, 4 `LabVIEW` missed (`<vilib>/JDP Science/JSONtext/{From JSON Text.vim, JSON text to Variant.vi, JSONtext.lvlib}`, `<helpdir>/…/From JSON Text_VIM.html`): stored only inside `Tooling/deployment/Modify_VIPB_Display_Information.vi` (`5b65527f…`) block `VINS` section 1 (file offset 300, 30376 bytes), which is a complete RSRC file (`RSRC\r\n` at 0, `JSONtext.lvlib` at 329). Blind spot 1.
- P, 2 `embedded` missed and 1 `undecided` extra: the review's `…Information.vi/4199a0e4-….vi` is this list's `4199a0e4-84aa-42fd-b3f5-f9ce2ee7846d.vi` (the stored path; `VINS` section 0 holds the name). Its other row `Tooling/deployment` is a `..` path of the embedded VI.
- L, 11 `embedded` missed: private data controls `X.lvclass/X.ctl`. Here the class file is the row, and all 11 classes are in the list.
- L, 4 `undecided` extra and 4 missed: the same four `C/justACS/…` files; the review prefixes the label `type 0 `.
- L, 1 `undecided` missed: an absolute `C/justACS/…/AF Trace Format/Generate Trace.vi` stored only in the tag block `VITS` of `Core/AFDebug/DETT Format/Generate Trace.vi` (`PTH0` @5181), with no link record. Not read by design (every VI, typedef and `.vim` of R has `VITS`, 415 files).

Blind spots, each named in `not_decoded` and making `complete: false`:

| kind | test on a needed file (or the subject) | files in R | in P / L closure |
|---|---|---|---|
| `embedded-vi` | RSRC file has a block of type `VINS` | 5 VIs | 1 / 0 |
| `private-data-paths` | `.lvclass`: in the RSRC file of `classdata.stored_control(root)[3]`, a `linkinfo.decode_block` entry has a path with a non-empty part (the single empty part, the control's own self path, does not count) | 15 of 47 classes with private data | 0 / 11 |
| `link-path-unparsed` | `decode_block` returns `unparsed > 0` | 0 | 0 / 0 |

(Searching for the bytes `PTH0` is no test: it hits all 47.)

## Choice

One new read-only command: `lvagent find-needed-files ROOT SUBJECT [--offset N] [--limit N]`. SUBJECT is a `/`-separated path relative to ROOT ending `.lvproj .lvlib .lvclass .vi .vim .vit .ctl .ctt` (any case). `limit` 1..200, default 100. JSON on stdout in the `find-typedef-users` envelope (`new_users_result`), with `needed_files` in place of `typedef_users`.

`needed_files` keys, in order:

1. `subject` `{path, sha256}`
2. `complete`: true when `not_decoded.total` and `not_read.total` are both 0. `undecided` and `missing` rows do not change it.
3. `files_read` (subject included), `bytes_read`
4. `counts`: `missing`, `undecided`, `in tree`, `LabVIEW`, each `{total, direct}` (direct = distance 1)
5. `total_rows`, `offset`, `limit`, `returned`, `next_offset` (null at the end; an offset past the end gives no rows)
6. `rows`
7. `not_decoded` `{total, returned, rows: [{path, kinds}]}`, at most 200, by path
8. `not_read` `{total, returned, rows: [{path, reason}]}`, at most 200, by path
9. `not_followed` `{friends, build_specifications, links_without_path}` (occurrences)

Row keys: `path`, `state`, `reason` (null unless `undecided`), `distance`, `sha256`, `needed_by` `{path, sha256, command, offset | locator}`, `needed_by_total` (distinct needing files), `stored` (the needing reference joined with `/`), `case_differs`.

- **Order:** state (`missing`, `undecided`, `in tree`, `LabVIEW`), then `distance`, then path bytes. So the problems are on page one however many `LabVIEW` files there are, and direct needs lead each group (`distance` 1, `counts.*.direct`).
- **Walk:** breadth first from the subject, each level in path byte order; each file is read once. `distance` is the shortest one; `needed_by` is the first needing file in walk order and its first such reference. `command` is `read-link-entries` with `offset` (its `--offset` index, counted over `LIvi`, `LIfp`, `LIbd` as `_links` does) or `read-xml-values` with `locator` (`/Library/Item[3]/@URL`, `…/Property[n]/text()`); `needed_by.sha256` is their `--expect-sha256`.
- **sha256:** on every `in tree` row whose bytes were read, from the same bytes that were parsed; null for other states and for suffixes not read. `in tree` `.vi .vim .vit .ctl .ctt .lvclass .lvlib .lvproj` rows are read and followed; `.xctl .xnode .lvlibp .llb` rows are also named in `not_decoded` `type-not-read` (not exercised by R's subjects); other suffixes (`.dll`, documents) are leaves.
- **Cycles:** a reference to a file already seen only adds to `needed_by_total`. The subject is never a row.
- **Outside ROOT:** `undecided`, `outside the root`, `path` = stored string; nothing outside ROOT is opened or listed.
- **Symbolic links:** never followed. In a stored path: `undecided`, `symbolic link`. ROOT or a SUBJECT component that is a link: refused (strip ROOT's trailing `/` first, as `find-typedef-users` does).
- **Folders:** no tree walk; only folders on a stored path are listed, once each. So hidden folders are not skipped, and there is no folder depth cap.
- **Unreadable or broken needed file:** the row stays `in tree`, the file is in `not_read` with the refusal reason (`unreadable`, `file-too-large`, `rsrc-truncated`, `not-well-formed`, `unknown-save-version`, `linkinfo-header`, …); none of its references are used; exit 0.
- **Changes during the run:** each file is opened once (`O_NOFOLLOW`, `typedefusers._read`). There is no snapshot across files; a file gone before its read is `unreadable`; a later change shows as a hash mismatch in the next command. Say so in `limits`.
- **Caps:** 2000 files read, 128 MiB read, 16 MiB per file, 100000 directory entries listed, 10000 rows (new). Over a cap, except the per-file one, refuses the whole run; no partial list. Depth needs no cap (iterative; bounded by the file cap).

| case | exit | reason |
|---|---|---|
| read, with or without `missing`, `undecided`, `not_read` | 0 | |
| ROOT not a directory | 1 | `path-not-directory` |
| SUBJECT absolute or with `..`; bad paging | 1 | `usage` |
| SUBJECT absent, not a regular file, or through a link | 1 | `path-not-regular-file` |
| other suffix | 3 | `unsupported-family` |
| SUBJECT unreadable, too large or not parseable | 2 | that reason |
| a run cap | 2 | `too-many-files`, `total-too-large`, `too-many-entries`, `too-many-rows` |

`limits` text must say: no LabVIEW was run; only stored references; the install behind `LabVIEW` rows is not checked; not read: `VINS` contents, paths in private data, `VITS` tags, names without a path, project output paths, friends; "what names this file" is `find-declared-references`.

## Cost

Prototype `deps.py`, one process per run, warm file cache, this runner. Stdout is the `needed_files` object printed with `indent=2` as `cli.py` does, `--limit 100`, without the envelope and `limits` text.

| subject | files read | bytes read | rows | wall | stdout |
|---|---|---|---|---|---|
| P | 14 | 258,081 | 66 | 0.06 s | 40,041 B |
| L | 131 | 2,269,564 | 142 (100 shown) | 0.09 s | 67,846 B |
| `Core/Actor Framework Core.lvproj` (largest `.lvproj`, 27,123 B) | 179 | 3,256,221 | 358 (100 shown) | 0.10 s | 70,036 B |

The largest has `in tree` 178 (19 direct), `LabVIEW` 171 (149 direct), `undecided` 9 (1 direct), `missing` 0. Against the trial's 171 calls and 1.74 MB: P is one call, L two at the default limit.

## Test values

Corpus ROOT = R. Hashes: **T** = sha256 of the `in tree` paths, byte-sorted, each followed by `\n`; **A** = sha256 of lines `state\tpath\n` of all rows, sorted by (state string, path bytes).

1. P, sha256 `8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a`: missing 0, undecided 1 (0 direct), in tree 13 (13), LabVIEW 52 (0); 66 rows; `files_read` 14; `complete` false; `not_decoded` = `Tooling/deployment/Modify_VIPB_Display_Information.vi` `embedded-vi`; `not_followed` 0 / 1 / 22.
   T `bbaa00fb21f7952edb5e46ee49feb974dcf859ce4c93ce2caf22a141f9858f9f`, A `ea4affaec88b54cffad72eb323c8907c57870a648240f4720ab2486b94c1014d`. First row: `4199a0e4-84aa-42fd-b3f5-f9ce2ee7846d.vi`, distance 2.
2. L, sha256 `012d7216facfa8f4a8f25644961c70e25c23fc608fb9a1015a26a8c4e4b6486f`: missing 0, undecided 4 (0), in tree 130 (6), LabVIEW 8 (0); 142 rows; `files_read` 131; `not_decoded` 11 × `private-data-paths`; `not_followed` 6 / 0 / 14.
   T `e7c9083f9498c10f059290e1cfe0002443ed2bee8c624aee5ed3428f9651e05b`, A `ea32555d045c5edb21443e19e08e1d1dc1e5091ccf04e1197f2c14360db70aa7`.

Other subject kinds (same rules): `Core/ActorFramework/Actor/Actor.lvclass` (`65e9c455596c6d028bf0f9320fd2416b4e0fadad27af17f3520e584e4ab5ec0e`): in tree 113, LabVIEW 6, undecided 3, `not_decoded` 9, T `c9a74399981ba455b76aa06db58046026204d2c40d1cab778e73e51d38091c2e`. `Tooling/PrepareIESource.vi` (`e920b0e23ded90d0e58c7c876232e7dd4f0b0ea0d7e439d7ff67255cca839e36`): LabVIEW 12 only.

Built trees. XML is `<Project|Library LVVersion="20008000">` with `<Item Name="iN" Type="T" URL="U"/>` children (`<vilib>` escaped). "VI()" = `rsrc.build([links()])`; `links`, `entry` from `tests/test_find_typedef_users_cli.py`.

3. Missing and cut: `p.lvproj` with VI items `../c.vi`, `../a.vi`, `/<vilib>/b.vi`; `a.vi` = VI(); no `c.vi`. Rows: `missing c.vi`, `in tree a.vi`, `LabVIEW <vilib>/b.vi`, all distance 1, `needed_by.locator` `/Project/Item[1|2|3]/@URL`. With `--limit 1`: `returned` 1, `next_offset` 1, `total_rows` 3, `counts` unchanged.
4. Cycle: `a.lvlib` Library item `../b.lvlib`, `b.lvlib` Library item `../a.lvlib`; subject `a.lvlib`. One row `b.lvlib` (distance 1, `needed_by_total` 1); `files_read` 2; `complete` true.
5. Two names: `p.lvproj` items `../one/X.vi`, `../two/X.vi`; each `X.vi` = VI(`entry(None, [b'', b'Y.vi'])`), entry bytes `00025444434300000001505448300000000a000100020004592e7669`; only `one/Y.vi` = VI() exists. Rows: `missing two/Y.vi` (2; `needed_by` `two/X.vi`, offset 0), `in tree one/X.vi` (1), `two/X.vi` (1), `one/Y.vi` (2; `one/X.vi`, offset 0).
6. Unreadable: `p.lvproj` item `../bad.vi`; `bad.vi` = bytes `6e6f742061205649` (`not a VI`). Row `in tree bad.vi` with its sha256; `not_read` `bad.vi` `rsrc-truncated`; `complete` false; exit 0.

Extra forms for the same test file: `l.lvlib` with items `../../out.vi`, `/<vilib>/v.vi`, `/C/x.vi`, `../Sub/A.VI` (disk: `sub/a.vi` = VI()), `Type="Friended VI"` `../friend.vi`. Rows: `undecided ../../out.vi` (`outside the root`), `undecided /C/x.vi` (absolute), `in tree sub/a.vi` (`case_differs` true), `LabVIEW <vilib>/v.vi`; `not_followed.friends` 1.

## Design facts

Names are the anchor; line numbers are at `83207e50` and `apply-carry` may move those in `typedefusers.py`.

| reuse | where (`src/lvagent/`) | note |
|---|---|---|
| `_read` | `typedefusers.py:154` | `O_NOFOLLOW` read; raises `unreadable`, `file-too-large` |
| `new_users_result`, `_finish`, `find_typedef_users` | `typedefusers.py:44, 467, 473` | envelope, ROOT check, exit codes; rename the result key |
| `parse` | `rsrcread.py:40` | blocks `type`, `offset`, `length` (`VINS` test) |
| `decode_block`, `_save_major`, `BLOCKS`, `PATH_TYPES` | `linkinfo.py:143, 135, 23, 29` | entries `(offset, length, ident, n, paths)`, path `(offset, type, parts)`; type None for an empty one |
| `parse_xml_bytes`, `new_result` | `xmlread.py:305, 52` | refusal is `refused[0]["reason"]`; needs a save version |
| `stored_control` | `classdata.py:192` | `[3]` is the control's RSRC bytes |
| `fold` | `refindex.py:64` | ASCII case folding |

Not suited: `refindex.scan_xml` (matches one name), `typedefusers._walk` (walks the whole tree and keeps only LabVIEW suffixes), `typedefusers._link` (first path only).

Constants in force: `refindex.MAX_FILES` 2000, `MAX_TOTAL` 128 MiB (`refindex.py:18-19`), `rsrcread.MAX_SIZE` 16 MiB (`rsrcread.py:18`), `typedefusers.MAX_ENTRIES` 100000, `DEFAULT_LIMIT, MAX_LIMIT` 100, 200, `MAX_UNDECIDED` 200 (`typedefusers.py:20-25`), `linkinfo.MAX_COMPONENTS` 16.

Refusal reasons in force: `usage`, `path-not-directory`, `path-not-regular-file`, `unsupported-family`, `too-many-files`, `total-too-large`, `too-many-entries`, `file-too-large`, `unreadable`, plus the parser reasons. New: `too-many-rows`.

`cli.py`: command tuple near line 28 (`TYPEDEF_USER_COMMANDS`), subparser near 651, envelope 681, dispatch 729, `json.dumps(..., indent=2)` 700.

Fixture builders: `tests/rsrc_support.py:124` `build`; `tests/test_find_typedef_users_cli.py:66` `entry`, `:76` `links`, `:83` `run_read_only`; `tests/test_read_class_private_data_cli.py:45` `container` (private data property).

Unverified, needs LabVIEW: that it resolves paths as above (the rule fits the files of R, it is not observed loading); case-insensitive load on Windows; that `<…>` files exist in an install; that `Dependencies` items are current; that a class without a `Type="Parent"` item has no stored parent outside its binary properties; what `H2CC`/`V2CC` entries are; whether LabVIEW loads private-data or `VINS` paths.

## Files

- `src/lvagent/neededfiles.py` (new: walk, resolve, result), `src/lvagent/cli.py` (register `find-needed-files`).
- `tests/test_find_needed_files_cli.py` (cases 3-6 and the forms), `tests/test_find_needed_files_cases.py` (cases 1-2 and the two other subjects on R).
- `docs/product/cli.md`: new section `## Reading slice 37: which files a subject needs`; `docs/product/reading-guide.md`: one short entry.
- Next slice, not this one: decode `VINS` sections and private-data paths (base seen for the latter: the control's path inside the class file).
