# Reader slice 40: stored paths that stop leading to their file after one move

Contract for the implementation task. Product code at commit `508c8067`; corpus `actor-framework` commit `371c631c` (`@environment/actor-framework`, 480 LabVIEW files). Prototype: artifact `proto.py` (product readers plus a second, in-memory tree). No file was moved and LabVIEW was not run.

## Layout rule

Only what `neededfiles` reads today is used (`src/lvagent/neededfiles.py`).

| stored path | read by | relative form, else not resolved |
|---|---|---|
| link record of `.vi .vim .vit .ctl .ctt` (owning library, classes, subVIs, typedefs) | `_binary`, `_link` | type 1, first part `""` |
| `Item/@URL` of `.lvproj .lvlib .lvclass` (includes a `Type="Parent"` item) | `_xml`, `_url` | first part `..` |
| `NI.Lib.ContainingLibPath` text (owning library) | same | first part `..` |

Start: the stored path starts at the storing FILE. The first `..` (link: first `""`) removes the file name, each further one a folder (`_Tree.resolve`). A path that continues into a container (`X.lvclass/X.ctl`) leads to the file `X.lvclass`.

**Rule.** OLD moves to NEW. For a file F let F' be NEW when F is OLD, else F. For each relative path s stored in F:

1. `before = resolve(F, s)` on the tree. Unless its state is `in tree`, s is never a row.
2. Let T be `before`'s file, and T' be NEW when T is OLD, else T. Only s with F = OLD (`inside`) or T = OLD (`to_moved`) are examined.
3. `after = resolve(F', s)` on the tree with OLD removed and NEW present. **s is a row unless `after` is `in tree` at exactly T'.**

Cases:

- Installation place (`<vilib>`, `<userlib>`, `<resource>`, any `<...>` first part): does not depend on the file's folder; never a row.
- Absolute path of the saving computer, or no leading parent step: not resolved; counted in `unresolved`, never a row.
- Path to something inside the moved file, or to the moved file itself: T = OLD, so it must lead to NEW. A class's `X.lvclass/X.ctl` link from a member is a `to_moved` row. An empty link path (`[""]`) and a `Class Private Data` `URL` without `/` are already skipped by the reader.
- Led nowhere before: no row. For the moved file its stored text is listed in `already_broken`.
- Different file of the same name where the path leads after: a row, `after.state` `in tree`, `after.path` that file.
- Case: resolution is the reader's (one case-folded match leads there). A path that reaches T' only by folding (rename `s.vi` to `S.vi`) is no row; it is counted in `case_only`. Several folded matches are `undecided`: before, no row; after, a row.

Left out, because the reader does not resolve them: paths in a class's private data control (entries are decoded, `private-data-paths`, but their base folder is not settled), genealogy payloads, embedded VIs (`VINS`), `VITS` tags, links with a name and no path, build specification paths, friends, `.xctl .xnode .lvlibp .llb` contents, path constants, `.mnu`, `.ini`, scripts.

## Coverage

Prototype rows against the trial tables, keyed on (file, stored path) (artifacts `compare.py`, `compare.txt`):

| move (OLD under the tree root, then NEW) | trial | equal | missed | extra |
|---|---|---|---|---|
| T8M1 `Providers/MessageMakerProvider/AFPP Shared/Get Project Item from ID.vi` to `Providers/MessageMakerProvider/Support/` same name | 6 (M1.1-6) | 6 | 0 | 0 |
| T8M2 `Providers/MessageRescripter/Classes/Abstract Message Rescripter/Abstract Message Rescripter.lvclass` to `Providers/MessageRescripter/Classes/` same name | 14 (M2.1-14) | 14 | 0 | 0 |
| T6M1 `Tooling/deployment/VIP_Post-Install Custom Action.vi` to `Tooling/moved/` same name | 1 (M1-1) | 1 | 0 | 0 |
| T6M2 `Core/AFDebug/Protected Actor Handle/Protected Actor Handle.lvclass` to `Core/AFDebug/` same name | 24 (M2-1-24) | 24 | 0 | 0 |

- The T6M1 destination is chosen here: the trial's lines name none. Its one row is the same for any folder that does not put the file back.
- Locators: where the trial lists several link entries for a row, the rows compared by eye carry the same number (T8 all; T6M2 M2-2, M2-3). The notations differ, so this was not compared by script.
- Trial lines that are not rows: M2.15 and M2-26 (private data and genealogy), M1-3 and M2-25 (same-name candidates: LabVIEW's search, not a stored path), M1-2 ("none breaks", also here).
- In the bytes: T6M2's class stores, in its private data control, `////ActorFramework/Inspection API/Protected Actor Handle/Protected Actor Handle.lvclass`. The reader decodes but does not resolve it, so no row; the class is in `not_decoded`. T8M2's class has no non-empty private data link path; its genealogy is not decoded.
- Second reading, no product code (raw `PTH0` scan and `ElementTree`, artifact `indep.py`): the same (file, stored path) sets for all four moves, nothing on one side only.

## Choice

**A new command**, not a flag on `find-needed-files`: that one walks forward from a subject and returns needed files by state and distance; this reads every LabVIEW file under ROOT, looks in reverse and returns stored references.

```
python3 -B -m lvagent find-paths-broken-by-move ROOT OLD NEW [--offset N] [--limit N]
```

OLD and NEW are relative to ROOT. OLD is one regular file (of any suffix but `.xctl .xnode .lvlibp .llb`). Members of a moved library or class stay. A suffix other than a LabVIEW one has no `inside` rows. `--offset` default 0; `--limit` default 100, max 200. Nothing is opened for writing; nothing is moved or written.

Envelope: that of `find-needed-files` with `broken_paths` in place of `needed_files` (null on refusal). Keys of `broken_paths`, in order:

1. `moved`: `from`, `to`, `sha256` (null when OLD is not a LabVIEW suffix)
2. `complete` (no `not_decoded` and no `not_read`), `files_read`, `bytes_read`
3. `counts`: `to_moved`, `inside` (all rows, not the page)
4. `total_rows`, `offset`, `limit`, `returned`, `next_offset`, `rows`
5. `not_decoded`: `{total, returned, rows:[{path, kinds}]}`; `not_read`: `{total, returned, rows:[{path, reason}]}`
6. `already_broken`: `{total, returned, rows:[stored]}` (distinct paths of OLD that led nowhere)
7. `case_only` (int); `unresolved`: `{reason: count}` over all files read, both the reader's `undecided` references and `resolve`'s `undecided` results
8. `not_followed`: `friends`, `build_specifications`, `links_without_path`; `skipped`: `symlinks`, `hidden_folders`

Row keys, in order: `direction` (`to_moved` or `inside`), `file` (as it is now; OLD for `inside`), `sha256` (of `file`), `stored`, `locators`, `locators_total`, `before` (file it led to), `after` `{state, reason, path}`, `url_after`.

- One row per (file, stored). `locators`: distinct `how()` objects, `{"command":"read-link-entries","offset":N}` or `{"command":"read-xml-values","locator":"/..."}`, first 32.
- `after.state`: `missing`, `in tree` (another file) or `undecided` (`reason` set, `path` null); else `reason` null, `path` the place it now leads to.
- Order: `to_moved` before `inside`, then `os.fsencode(file)`, then `os.fsencode(stored)`.
- The sweep is `typedefusers._walk` (suffixes of `neededfiles.SUFFIXES`, symlinks and `.` folders skipped and counted). A file that does not decode goes to `not_read` and the search goes on; when it is OLD, the command is refused with its reason.
- Caps: 2000 LabVIEW files, 128 MiB in all, 16 MiB a file, 100000 directory entries, depth 32, 10000 rows (`too-many-rows`), 200 rows in each of `not_decoded`, `not_read`, `already_broken`.

Refusals, in check order:

| reason | when | exit |
|---|---|---|
| `usage` | OLD or NEW absolute, empty, with `..` or a part starting `.`; NEW equals OLD | 1 |
| `path-not-directory` | ROOT | 1 |
| `path-not-regular-file` | OLD (`_is_regular`) | 1 |
| `unsupported-family` | OLD ends in one of `TYPES_NOT_READ` | 3 |
| `destination-not-free` (new) | NEW exists; a parent of NEW is not a real folder; a part of NEW matches an existing name only by case (OLD's own name excepted, so a case-only rename is accepted) | 1 |
| `too-many-files`, `too-many-entries`, `folder-too-deep`, `total-too-large`, `too-many-rows`, reason of an unreadable OLD | sweep | 2 |

Exit 0 (`status` `read`) also with no rows. Message: `stored paths compared before and after the move; see complete, not_read and limits`. `limits` text: "No file was moved and no LabVIEW was run. A row is a stored relative path that leads to a file now and would not lead to it after the move; what LabVIEW then does, including how it searches, is not checked. Only item URLs, the containing library path and link records are resolved. Not searched: paths in class private data, embedded VIs, VITS tags, names without a path, absolute paths, build specifications, friends, path constants and files of other kinds."

**`url_after`.** For `read-xml-values` rows (XML files), the new attribute or property value: with S = F' and target T', drop the common leading folders of S and T', write one `..` for each remaining part of S (the file name included), then the rest of T'; a tail that went into a container is appended. Corpus: all 539 relative `URL` or containing-library values that lead to a LabVIEW file have exactly this form. In all 907 `URL` attributes, outside `<...>` parts, the characters besides ASCII letters and digits are space, `.`, `-`, `_`, `(`, `)`, `&`, all literal; only XML escaping (`&amp;`, `&lt;`, `&gt;`) and no `%` occurs. So give `url_after` only when the new value uses those characters and `/`; else null (how LabVIEW writes `%`, `#`, non-ASCII and others is not settled). `(`, `)` and `&` are not seen in a path that resolves in the tree. The value is unescaped, like `stored`. It is null for link rows. The command edits nothing; that LabVIEW accepts a hand-edited value is unverified.

## Cost

Prototype, 480 files, 7,873,984 bytes read each time; `json.dumps(indent=2)` as `cli.py` prints.

| move | rows | stdout bytes | of which rows | sweep |
|---|---|---|---|---|
| T8M1 | 6 | 7,533 | 3,794 | 0.12 s |
| T8M2 | 14 | 15,141 | 10,959 | 0.12 s |
| T6M1 | 1 | 4,141 | 629 | 0.11 s |
| T6M2 | 24 | 20,823 | 16,258 | 0.12 s |

The whole process for T6M2 took 0.2 s (three runs). `not_decoded` is 20 files (15 `private-data-paths`, 5 `embedded-vi`), 2,752 bytes; `unresolved` 58 absolute and 8 without a leading step. The prototype's keys differ a little from `## Choice` (no envelope, `locators_total`, `counts` or `not_followed`), so the product's output is somewhat larger. The trials needed 33 calls for T8's 20 rows; the command needs one per move.

## Test values

Corpus cases (rows from the prototype; the (file, stored) sets also from `indep.py`; offsets from the product reader). `L/x` = `/Library/x`, `C/x` = `/LVClass/x`.

**1. T8M1**, `moved.sha256` `2243e8a0e4d4c9f435474b21c6848b39b480652d9624324e61c27a1ed289e211`, counts 5 + 1, every `after.state` `missing`, every `before` OLD except the last. Paths under `Providers/`; `MMP` = `MessageMakerProvider`; `V` = `Get Project Item from ID.vi`.

| file | stored | locator | url_after |
|---|---|---|---|
| AddActor/Support/Add Actor.vi | `///MMP/AFPP Shared/V` | 31 | null |
| AddActor/Support/CreateNewWizard_Invoke Core.vi | same | 19 | null |
| AddActorInterface/CreateNewWizard_Invoke.vi | `//MMP/AFPP Shared/V` | 15 | null |
| AddActorInterface/Support/Add Interface Dialog.vi | `///MMP/AFPP Shared/V` | 15 | null |
| MMP/AFPP Shared/AFPP Shared.lvlib | `../V` | L/Item[4]/@URL | `../../Support/V` |
| inside: OLD (before `MMP/AFPP Shared/AFPP Shared.lvlib`) | `/AFPP Shared.lvlib` | 0 | null |

(`MMP` stands for the full folder name in real stored strings.)

**2. T8M2**, `moved.sha256` `4fa30af5fd0d76b7057794e9bf42a149dce23c7c297d61422038e0f860bccb04`, counts 7 + 7, all `missing`. Paths under `Providers/MessageRescripter/`; `A` = `Abstract Message Rescripter`; `K` = `Classes/A/`.

| file | stored | locators | url_after |
|---|---|---|---|
| K Add to Project.vi | `/A.lvclass` | 0,1 | null |
| K Cleanup.vi | `/A.lvclass` | 0,1,4 | null |
| K Create Class.vi | `/A.lvclass` | 0,1,10,15,17,19 | null |
| K Make.vi | `/A.lvclass` | 0,1,10 | null |
| K Prototype.vi | `/A.lvclass` | 0,1,7 | null |
| Item_OnCommand.vi | `/Classes/A/A.lvclass` | 8,21 | null |
| Message Rescripter.lvlib | `../Classes/A/A.lvclass` | L/Item[1]/Item[1]/@URL | `../Classes/A.lvclass` |
| inside | `../../../../MessageMakerProvider/_Message Maker/_Maker Classes/Abstract Message Scripter/Abstract Message Scripter.lvclass` | C/Item[1]/Item[1]/@URL | the same with one `..` less |
| inside | `../../../Message Rescripter.lvlib` | C/Property[2]/text() | `../../Message Rescripter.lvlib` |
| inside, for N in Add to Project, Cleanup, Create Class, Make, Prototype | `../N.vi` | C/Item[3]/@URL to C/Item[7]/@URL | `../A/N.vi` |

Also corpus: T6M1 (`28e281e518b7d1f69539bf23195b2f5f48b1f4f26158ef32fe65e1dd96923019`, 1 row) and T6M2 (`3f42ad1b3957b5743ed3bdee362e77087443dbb3d78775a4291b09449872b7f6`, counts 16 + 8).

Built trees (artifact `edge.py`). `vi(p...)` = `rsrc.build([links(link([...parts of p]))])`; `lib(u...)` = `items(*u, root="Library")`, locators `/Library/Item[n]/@URL`. One linker entry as `link` builds it: `/t.vi` is `00025444434300000001505448300000000a000100020004742e7669`; `//a/s.vi` is `00025444434300000001505448300000000d000100040000016104732e7669`.

| case | files; move | expected |
|---|---|---|
| 3 namesake | `a/s.vi`=vi(`/t.vi`), `a/t.vi`=vi(), `b/t.vi`=vi(), `p.lvlib`=lib(`../a/s.vi`); `a/s.vi` to `b/s.vi` | `to_moved` p.lvlib `../a/s.vi`: `missing` `a/s.vi`, url_after `../b/s.vi`. `inside` `/t.vi`: before `a/t.vi`, after `in tree` `b/t.vi` |
| 4 already broken | `a/s.vi`=vi(`/gone.vi`), `p.lvlib`=lib(`../b/s.vi`, `../gone.vi`, `../A/s.vi`); same move | one row: `../A/s.vi` (led to `a/s.vi` by case), Item[3], url_after `../b/s.vi`; `already_broken` `["/gone.vi"]`; no row for `../b/s.vi` |
| 5 breaks nothing | `a/s.vi`=vi(`<vilib>/x.vi`), `a/t.vi`=vi(), `p.lvlib`=lib(`../a/t.vi`); same move | `total_rows` 0, exit 0 |
| 6 case only, self path, character | a) `a/s.vi`=vi(), `p.lvlib`=lib(`../a/s.vi`); to `a/S.vi`. b) `a/s.vi`=vi(`//a/s.vi`), same lib; to `b/c/s#.vi` | a) no rows, `case_only` 1. b) lib row with url_after null; `inside` `//a/s.vi`: before `a/s.vi`, `missing` `b/a/s.vi` |

Also test each refusal in `## Choice`, and that the tree is unchanged.

## Design facts

Reuse, all in `src/lvagent/`:

- `neededfiles.py`: `_facts` :172 (gives `refs` as `(kind, steps, stored, how)` and `kinds`, `builds`, `friends`, `no_path`), `_url` :56, `_link` :69, `_Tree` :182 (`listing` :188, `resolve` :210), `_capped` :250, `_is_regular` :358, `SUFFIXES` :15, `TYPES_NOT_READ` :18, `MAX_ROWS` :23 (10000), `MAX_SHOWN` :25 (200). `find_needed_files` :373 shows the argument checks.
- `typedefusers.py`: `_walk` :112, `_read` :159, `_Refused` :38, `new_users_result` :44, `_finish` :479; `DEFAULT_LIMIT, MAX_LIMIT` = 100, 200; `MAX_ENTRIES` 100000, `MAX_DEPTH` 32, `MAX_NAMES` 32.
- `refindex.py`: `fold` :64, `MAX_FILES` 2000, `MAX_TOTAL` 128 MiB, exit codes 0, 1, 2, 3 :17. `rsrcread.MAX_SIZE` 16 MiB.
- `cli.py`: register beside `NEEDED_FILE_COMMANDS` :30, the parser :666, the empty result :712 and the dispatch :765.

The "after" tree is a `_Tree` subclass whose `listing` drops OLD's name from its folder and adds NEW's parts (as `dir`, last as `file`), folders that do not exist yet included; it must not change the cached dictionaries (`proto.py`, class `After`). Change no behaviour of `_Tree`.

Fixture builders: `tests/test_find_needed_files_cli.py` `link` :37, `items` :45, `document` :52, `Built` :64 (`write` :69); `tests/test_find_typedef_users_cli.py` `entry` :66, `links` :76, `run_read_only` :83 (proves read-only), `Tree` :104; `tests/rsrc_support.py` `build`.

## Files

- `src/lvagent/brokenpaths.py` (new), `src/lvagent/cli.py`.
- `tests/test_find_broken_paths_cli.py` (built trees, refusals), `tests/test_find_broken_paths_cases.py` (corpus).
- `docs/product/cli.md`: new section "Reading slice 40".
- `docs/product/project-guide.md`: the command replaces section 3 (manifest script, `find-declared-references` and its three bullets, lines 32-48). Keep from them: members of a moved library or class do not move with it. Keep section 2 and section 4; add to section 4 that build specification paths are not compared.

Unverified (no LabVIEW): what LabVIEW does with a path that no longer leads to its file, its search for moved files, case handling on the saving system, acceptance of `url_after`, the base folder of private data paths.
