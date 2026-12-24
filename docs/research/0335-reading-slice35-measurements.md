# Reading slice 35: the users of one typedef in a source tree

Task #1574, base `561b4770`. Tree: `$LABVIEW_ENVIRONMENT/actor-framework/`; expected rows from
`.session/inputs/1556-cold.md` (#1556). Numbers come from a prototype over the product's decoders (release
artifacts `proto.py`, `cmp.py`, `cost.py`, `built.py`). No LabVIEW was run.

Finding: one command over a folder finds all 62 true rows, with no extra file and no undecided file.

## Layout rule

A typedef is asked for by its **qualified name**, parts joined by `:`. A file is a user when a stored name
in it equals that name. Comparison is per part, ASCII case folded (`refindex.fold`; that LabVIEW ignores case
is not verified).

| kind | stored place | product reader | stored name form | compared | finds of 62 | only it |
|---|---|---|---|---|---|---|
| `type-list` | any `0xF1` descriptor of VCTP (`.vi`, `.ctl`) | `typelist.parse_vctp`, `heapvalues._typedef` | full parts | parts equal | 46 | 5 |
| `class-data` | VCTP of the control file inside `NI.LVClass.FlattenedPrivateDataCTL` | `classdata.decode`, `inner_file` | full parts | parts equal | 3 | 0 |
| `member-pane` | VCTP-like list inside `NI.ClassItem.ConnectorPane` | slice 36 (`0334-reading-slice36-measurements.md`, `## Layout rule`) | full parts | parts equal | 15 | 11 |
| `member` | `Item` of `.lvclass`, `.lvlib`, `.lvproj` | `xmlread.parse_xml_bytes` | `URL` (else `Name`) and the library file | see below | 3 | 1 |
| `pane` | FPHb connected slot | `heappane.pane` | flat index | index is or holds a matching descriptor | 18 | 0 |
| `link` | LIvi, LIfp, LIbd entry | `linkinfo.decode_block` | parts before `PTH0`, and the path | see below | 31 | 0 |
| `constant` | BDHb terminal with a constant | `heapgraph.graph` | flat index | as `pane` | 13 | 0 |
| `terminal` | other BDHb terminal | `heapgraph.graph` | flat index | as `pane` | 41 | 0 |

"Only it" = rows where no other kind hits. Kept although they add no file: `class-data` (the file holds the
type, not only a copy), `pane` (the interface changes), `constant` (to check after a change), `terminal` (the
wiring places), `link` (the only place with a path, so the only sign of another copy).

- `member`: the last `/` part of `URL` equals the last name part. For a name with two or more parts the library
  file's name must also equal the part before it, so a `.lvproj` entry counts only for a one-part name.
- `link`: in an entry, before the first `PTH0`: `u32 k`, then `k` x `[u8 length][bytes]`, ending at `PTH0` or one
  zero byte before it. Take the first `u32` from byte 6 of the entry that fits; `1 <= k <= 16`. A link inside
  one library stores a **short** name (only the file name). A short name (a suffix of the asked one) counts
  only when the file's VCTP has a matching descriptor. It is `link-name` undecided when that VCTP has no
  typedef of that file name at all, and no use when it has one of another owner. A path ending in the file name
  with no readable name is `link-name` too. (Link names: 3 parts 16, 2 parts 6, 1 part 24 entries.)
- **Holds**: a descriptor holds the typedef when a child does, to any depth: cluster, array and followed refnum
  children of `classdata._describe` (through a `0xF1`). Without it the DVR pane terminal of `Dequeue Timed
  Out.vi` has no locator. Function, variant, set and map descriptors are not followed. `match` is `is` or `holds`.
- Heaps and links are read only for files that need them: heaps only when the VCTP matched.

**Left out**: front panel objects off the pane (no file beyond `type-list`, no locator a change needs); text in
string constants (not a type link: `Replace Enqueue if Using PPL.vi`).

**Two owners, one file name.** `Dequeue Priority.ctl` is another file name and never matches. Two owners with
one file name differ in the earlier parts: a full name takes one, a bare file name (one part) takes all and
`names` lists each qualified name with its file count. **Same qualified name, other copy** (P17-P18, the two
`Providers/.../Send Template.vi`): the files match, because a type list stores no path. Their `link` use says
`path: "<vilib>/ActorFramework/Message Enqueuer/Message Priority.ctl"`. The command does not resolve paths
and cannot tell which file is loaded: `limits` says so, and `names[].definitions` counts the `.ctl` files in the
folder with that stored name (0 = defined outside, 2 or more = cannot tell which is used).

A stored copy can carry an old name (`Priority Queue.lvclass:DVR Contents.ctl` in one pane copy): a full
name does not match it, a bare name lists it in `names`.

## Coverage

480 LabVIEW files read (405 `.vi`, 1 `.vim`, 9 `.ctl`, 48 `.lvclass`, 12 `.lvlib`, 5 `.lvproj`; the five
extensions of the task give 479 and the same results), 7,873,984 bytes, 0 symlinks, 7 hidden folders skipped
(no LabVIEW file in them).

| typedef (last part) | expected | found | extra | missed | undecided |
|---|---|---|---|---|---|
| `Message Priority.ctl` | 43 (29 VIs, 14 classes) | 43 | 0 | 0 | 0 |
| `Registration Mode.ctl` | 12 (11 VIs, 1 lvlib) | 12 | 0 | 0 | 0 |
| `DVR Contents.ctl` | 7 (6 VIs, 1 class) | 7 | 0 | 0 | 0 |

No extra or missed file to explain. Rightly absent: `TDM Registration Mode.ctl`, `TDM Registry.vi`, `Generate
Trace for Stopped Time-Delayed Message.vi` (other typedef), `Replace Enqueue if Using PPL.vi` (name as text).
The typedef's own `.ctl` is listed under `definitions`, not as a user.

Against the script of `impact-guide.md` section 1: it finds no file the command misses. It also prints what
the command does not: constant values, node class and label, `dco_class` (read `read-diagram-graph` at `at`)
and private data field names (`read-class-private-data`). It does not decode pane copies.

## Choice

**New command** `find-typedef-users FOLDER --typedef NAME [--offset N] [--limit N]`.

It stands beside `find-declared-references`, not on it: that takes a manifest the caller builds, compares
strings in raw blocks (never decompresses VCTP, so it misses the 5 type-list-only VIs and 11 pane copies) and
refuses the whole run for one bad file. Reuse its bounds, `fold` and envelope.

`NAME` is `A.lvlib:B.lvclass:C.ctl` or `C.ctl`; 1-16 non-empty parts, else `usage`. The full name is in
`definitions` of a bare-name run, or row 0 of `read-type-list` on the `.ctl`.

Envelope as `refindex.new_index_result`, with `typedef_users` in place of `references`. Keys in order:

- `typedef_users`: `typedef` (as given), `files_read`, `bytes_read`, `skipped` `{symlinks, hidden_folders}`,
  `names_total`, `names`, `definitions_total`, `definitions`, `total_files`, `offset`, `limit`, `returned`,
  `next_offset`, `rows`, `undecided`.
- `names`: `{name, files, definitions}`, by name, at most 32. Counts cover user rows of all pages.
- `definitions`: `{path, sha256, names}` of each `.ctl` or `.ctt` with the file name asked (the prototype:
  `.ctl`), whatever its owner; `names` are its own typedef names of that file name. At most 32.
- row: `path` (relative to FOLDER, `/`), `sha256`, `names` (from type lists, copies and members; not links),
  `uses_total`, `uses`.
- `uses`, at most 32, in the order type-list, class-data, member-pane, member, pane, link, constant, terminal
  (a cut drops diagram places first), then by `at`. Keys: `kind`, `at`, then `match, slot` (pane); `match, uid,
  slot` (constant, terminal; one per node, kind and match); `name, path` (link; `path` = components joined by
  `/`, as stored; empty leading components kept); `member` (member-pane: `Item@Name`).
  One `type-list` use per distinct name (first index); one `class-data`/`member-pane` use per property.
- `undecided`: `{total, returned, rows}`, rows `{path, reason}`, at most 200. A file can be both a row and
  undecided. `files_read` counts every listed LabVIEW file, undecided ones too.

A list is cut when its total exceeds its length (`uses_total`, `names_total`, `definitions_total`,
`total_files` with `next_offset`, `undecided.total`).

`at`, each with `--expect-sha256` of the row (all checked on this tree, exit 0):

| kind | command that takes it |
|---|---|
| type-list | `read-type-list FILE --offset AT --limit 1` |
| pane | `read-connector-pane FILE --offset AT --limit 1` |
| constant, terminal | `read-diagram-graph FILE --heap BDHb --offset AT --limit 1` (node `uid` equals) |
| link | `read-link-entries FILE --offset AT --limit 1` |
| member (`.../@URL` or `@Name`), member-pane, class-data (`.../text()`) | `read-xml-values FILE --locator AT` |

**Rows** ordered by the bytes of `path`. **Paging**: `--offset` 0; `--limit` default 100, max 200. Each page
scans the folder again.

**Walk.** FOLDER must be a directory, not a symlink (`path-not-directory`). Symlinks to files or folders are
not followed, and counted. Folders whose name starts with `.` are skipped and counted; hidden files are read.
Extensions, any case: `.vi .vim .vit .ctl .ctt` (RSRC), `.lvclass .lvlib .lvproj` (XML). Each file is opened
once with `O_NOFOLLOW`, checked regular by `fstat`, and hashed and decoded from the same bytes, so `sha256`
names what was read and a later change makes the next command refuse. Files added after the listing are not
seen; one that vanished or cannot be opened is `unreadable`; an unlistable subfolder is an `undecided` row
(`unreadable`), never silent. A folder with no LabVIEW file: status read, exit 0, `files_read` 0.

**Caps**: 2,000 LabVIEW files (`too-many-files`), 128 MiB total (`total-too-large`), 100,000 directory
entries (`too-many-entries`), depth 32 (`folder-too-deep`): the whole run is refused, no partial answer. A file
over 16 MiB is `undecided` `file-too-large`. (This tree: 1,830 entries, depth 8.)

**Undecided reasons**: `unreadable`, `file-too-large`, the reasons of `rsrcread.parse`,
`heapread.select_block`/`decompress` (VCTP), `type-list-malformed`, `typedef-layout`, the two `linkinfo-*`,
`link-name`, `pane:<reason>`, `diagram:<reason>`, those of `parse_xml_bytes`, the `member-pane-*` and
`private-data-*` reasons. A file without FPHb or BDHb is not undecided for that: it has no such locator (old
heaps `BDHc`/`BDHP` are not read; not measured).

**Exit codes**: 0 read (also with undecided files or no user), 1 error (`usage`, `path-not-directory`,
`internal`), 2 refused (the four caps). 3 is not used.

**`limits` text** (one string): "No LabVIEW was run. A use is a stored typedef name in the type list of a
.vi, .vim, .vit, .ctl or .ctt file, a link record, class private data, a member pane copy, or a member entry
of a .lvclass, .lvlib or .lvproj file. Not seen: values that depend on the typedef without a link (a plain
enum or cluster copy, a number such as a queue size), names in string constants or scripts, members of
archives (.llb, .lvlibp, .zip), other file types (such as .xctl) and files outside the folder. Which file on
disk a name loads is not resolved. A stored copy can be older than its VI."

**Not verified (no LabVIEW)**: that LabVIEW recompiles or breaks exactly these files after a typedef change;
name case rules; what an empty path component means; which copy `<vilib>` loads; behaviour on save versions
other than this tree's.

## Cost

Prototype, fresh `python3 -B` process, whole tree, three runs each; stdout is compact JSON without the
envelope (add about 1 KB). Every page holds all rows.

| typedef | files | stdout bytes | seconds |
|---|---|---|---|
| Message Priority | 43 | 22,189 | 0.33-0.34 |
| Registration Mode | 12 | 7,796 | 0.25-0.26 |
| DVR Contents | 7 | 8,543 | 0.24 |

Against 1,769 calls and 54.25 MB in the trial (`0332-typedef-impact-trial.md`). The prototype calls
`heapgraph.graph` per 1,000-node page (it parses the heap again each time).

## Test values

`AF:` below stands for `Actor Framework.lvlib:`. Hash = SHA-256 of the sorted relative paths, each followed by `\n`.

| # | `--typedef` | files | path hash | uses by kind (files) |
|---|---|---|---|---|
| 1 | `AF:Message Enqueuer.lvclass:Message Priority.ctl` | 43 | `f9a6b2e7c66b3face4d987c02d5c9b24c8372249eeb8f6885ec63b3a72479197` | type-list 29, terminal 24, link 18, pane 16, member-pane 14, constant 2, class-data 2, member 1 |
| 2 | `AF:Registration Mode.ctl` | 12 | `e6b155ac4bbe66d366bcce5eab80c0885775eac80cf09dfe5e0c00a8a81e1ffc` | type-list 11, terminal 11, link 11, constant 10, pane 1, member 1 |
| 3 | `AF:Message Priority Queue.lvclass:DVR Contents.ctl` | 7 | `1f73a0b3e9530645db5ac9e1fe7787cec57b255446e2056bf436d024dc324214` | type-list 6, terminal 6, link 2, pane 1, constant 1, class-data 1, member-pane 1, member 1 |

Each has `undecided.total` 0 and one definition:
`Core/ActorFramework/` + `Message Enqueuer/Message Priority.ctl` (sha256 `dcde2cfe459fb476e51ed6b39b2bc1bfcdc4592596c70103e7a588a723d4886f`),
`tracing/Support/Registration Mode.ctl` (`e2f35c5fdf8ae6349c935803a38b394931bf89a66257c9097cbf149ed2a73f4e`),
`Message Priority Queue/DVR Contents.ctl` (`74d5cdf07b858646ac0c0de982eb9fc064862904d047b8190c2f6119298d6c6a`).

One row of case 1, `Providers/MessageMakerProvider/_Message Maker/_templates/Message Template/Send
Template.vi` (sha256 `dd60457003195cbcc3acb353f5ef3336f4ebe60a5658c55f54840ce227bdb294`), `uses_total` 5:
`type-list at 7`; `pane at 2, is, slot 7`; `link at 3`, full name, the `<vilib>` path above; `terminal at 0, is,
uid 144, slot 9`; `terminal at 6, is, uid 157, slot null`.

**4. No user (wrong owner)**: `AF:Message Priority.ctl` on the tree: `total_files` 0, `rows` [],
`definitions_total` 1 with `names` of case 1, `undecided.total` 0, exit 0.

**Built trees.** `V(lib)` = an RSRC file with the one block VCTP 0 = `u32 len` + zlib of D, built with
`tests/rsrc_support.build`. D for `A.lvlib`:
`00000001001e00f1000000000000000207412e6c766c696205542e63746c0008000300010000`; for `B.lvlib` the byte
`41` becomes `42`. `L` = `<?xml version="1.0" encoding="UTF-8"?>\n<Library LVVersion="20008000"><Item
Name="T.ctl" Type="VI" URL="../T.ctl"/></Library>\n`.

**5. Two owners**: `a.vi`=V(A), `b.vi`=V(B), `A.lvlib`=L, `B.lvlib`=L, `link.vi` -> `a.vi`.

- `A.lvlib:T.ctl`: rows `A.lvlib` (member at `/Library/Item[1]/@URL`), `a.vi` (type-list at 0); `files_read` 4,
  `skipped.symlinks` 1.
- `T.ctl`: rows `A.lvlib`, `B.lvlib`, `a.vi`, `b.vi`; `names` `A.lvlib:T.ctl` 2 and `B.lvlib:T.ctl` 2, each
  `definitions` 0.
- **Cut**: `T.ctl --limit 3`: `total_files` 4, `returned` 3, `next_offset` 3; `--offset 3 --limit 3`: `b.vi`,
  `next_offset` null; `names` the same on both.

**6. Unreadable**: `a.vi`=V(A), `bad.vi` = the 4 bytes `RSRC`, `bad.lvlib` = `<Library>`; `A.lvlib:T.ctl`: row
`a.vi`, `undecided` `bad.lvlib` `not-well-formed` (the prototype said `xml-parse`), `bad.vi` `rsrc-truncated`,
exit 0. An empty folder or one with only `readme.txt`: `files_read` 0, exit 0.

## Design facts

- `src/lvagent/rsrcread.py:40` `parse`; `heapread.py:249` `select_block`, `:224` `decompress`;
  `typelist.py:231` `parse_vctp`; `heapvalues.py:396` `_descriptor`, `:349` `_typedef`; `classdata.py:82`
  `_describe` (children), `:48` `decode`, `:59` `inner_file`.
- `heappane.py:201` `pane`; `heapgraph.py:455` `graph` (rows: `uid`, `class_name`, `terminals[].flat_index`,
  `.slot`, `.const`); `linkinfo.py:143` `decode_block`, `:135` `_save_major`, `:190` `link_entries` (the entry
  order that `at` counts).
- `refindex.py:44` `new_index_result`, `:53` `_finish`, `:64` `fold`, `:78` `scan_xml` (locator building);
  `xmlread.py:305` `parse_xml_bytes` (accepts all 65 XML files of the tree).
- Member pane: call the decoder slice 36 adds. Its refusals name the reason; the prototype used
  `classdata.decode` and `typelist.parse_vctp(blob[33:-4])`.
- Constants: `refindex.MAX_FILES` 2000, `MAX_TOTAL` 128 MiB, `rsrcread.MAX_SIZE` 16 MiB, `heapread.MAX_HEAP`
  16 MiB, `heapgraph.TERMINAL_LIMIT` 64 per node (a cut node can lose a locator, not the file).
- Refusals in force for folders: none (no command takes a folder); `path-not-directory`, `too-many-files`,
  `too-many-entries`, `folder-too-deep` are new, `total-too-large` and `file-too-large` exist in `refindex`.
- Fixture builders: `tests/rsrc_support.py:124` `build`, `:81` `parse_blocks`; `tests/heap_support.py:94`
  `rebuild`, `:89` `payload_of`.

## Files

- New `src/lvagent/typedefusers.py` (walk, per-file uses, result).
- `src/lvagent/cli.py`: subcommand `find-typedef-users`.
- New `tests/test_find_typedef_users_cli.py` and `tests/test_find_typedef_users_cases.py`.
- `docs/product/cli.md`: new section "Reading slice 35: users of a typedef";
  `docs/product/impact-guide.md` section 1: the command replaces the script, sections 2-3 keep what it omits.
