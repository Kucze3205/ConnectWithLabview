# 0295 reading slice 15: linker ident labels (spec)

Task #1321 (researcher), part 2 of 2. Writes the spec only; no product code, no new measurement.
Measurements (part 1, #1316, commit fa4c8025): `docs/research/0295-reading-slice15-measurements.md`,
cited below as **M** with the section (`M Sources`, `M Table`, `M Coverage`, `M Second method`,
`M Slice choice`, `M Design facts`). The review in this graph pins the sha256 of both files.
Slice 14 (`docs/research/0290-reading-slice14-spec.md`, sha256 `78281c303716bf5e2e7b5ae4389abd426cf08b0cfce3197535d1e8ded79e40b0`, 755 tests) is the base: every
slice 14 field, check, refusal and exit code is unchanged.
pylabview readiness: `$LABVIEW_ENVIRONMENT/pylabview-readiness.json` could not be read in this session
(the environment path is not reachable from the session's shell or file tools). `M Sources` records
`status: ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1`, MIT, at #1316. This spec needs no
pylabview run: it is written from M. Tests marked [env] re-check the pin (T11, T12).

## Scope

One new command-visible fact per linker entry: `ident_label`, the class name that pylabview's
`newLinkObject` (`pylabview/pylabview/LVlinkinfo.py` :4235-4469, M Sources) gives the stored entry ident.
It answers the stop at unnamed idents of `docs/research/0294-reading-direction.md:34,40` (rank 1).

- **In**: `ident_label` on every row of `link_entries.entries.rows`; `label_source` (one object) and
  `unlabelled_entries` (one integer) in `link_entries`; new `limits` and `notes` text; the generated
  module `src/lvagent/linknames.py`; the three carried #1309 items f1, f3, f4 (`## Files`).
- **Out**: no label on the block summary (decided below); no decoding of what a link means; no wire
  decoding; no command imports pylabview (`docs/product/cli.md:321`); no new refusal; no new command
  or flag; `.2TD` stays invisible (`## Gaps`).
- **Why the block summary has no label** (decision, reason from M Slice choice): the summary's
  `header_ident` is pylabview's `list_ident` (`LVblock.py:2265,2287`, M Sources), which is a dispatch
  *condition*, not a dispatch key. `LVIN` and `LVCC` are keys only as entry idents: `LVIN` as an entry
  ident dispatches to `VIToStdVILink` (M Table, conditional), so naming a block by its header ident
  would state a wrong class. The label of a block is therefore not defined; the row label uses the
  header as the condition.
- A label is pylabview's name for a stored 4-byte pair. It is not a LabVIEW name, not a dependency, not
  a sub-VI call, not a typedef claim, and not evidence that pylabview can parse the entry (M Second
  method: 40 of 135 entries in 20 files are not parsed by pylabview, though their pair has a class).

## Interface

Command, arguments, check order, result object, decoding rules (slice 14 `## Interface`) are unchanged
except as listed here. The result keeps the 17 keys of slice 14 in the same order.

### Row field `ident_label`

| item | rule |
|---|---|
| name | `ident_label` |
| type | string or `null` |
| placement | row key directly after `ident`: `block, block_id, entry, offset, length, ident, ident_label, n, paths_total, paths` (10 keys) |
| value | `"LinkObj"` + `<name>` where `<name>` is the class name of the table below for the pair (`header_ident` of the row's block, `ident` of the row); the string equals pylabview's class name exactly (M Table: label = `LinkObj` + name) |
| `null` | the pair has no class in `newLinkObject`: pylabview raises `unrecognized class` for it (`LVlinkinfo.py:4467`, M Sources). One reason covers an ident absent from the dispatch (corpus: `TCPI`, 82 rows, M Coverage) and a conditional ident whose header is not in its list; there is no second reason field |
| never | never a string for an unmatched pair; never a guess from a similar ident; idents are case-sensitive (`VIFl`/`VIFN`, `C2VI`/`C2vi`, M Sources) |

`header_ident` is the string already in the block summary (4 characters as stored). A row whose block
has a header of 10 bytes always has a valid `header_ident` (`linkinfo-header` refuses otherwise,
unchanged), so the lookup never receives a missing header. No other row key changes.

### Block summary

Unchanged: the 11 keys `block, block_id, offset, length, header_ident, header_count, entries_found,
paths, empty_paths, unparsed_paths, other_path_formats`. No label key (`## Scope`).

### `link_entries` keys

`link_entries` keys, in order: `blocks`, `absent_blocks`, `entries`, `notes`, `label_source`,
`unlabelled_entries` (6 keys; the first four exactly as slice 14).

`unlabelled_entries`: integer, the number of entries over all selected blocks (not only the page) whose
`ident_label` would be `null`. It is a count of lookups, not of "unknown" meanings. Corpus value over
442 files: 82 in total (M Coverage), all `TCPI` under header `BDHP`.

`label_source`: object with these 7 keys in this order, all strings, fixed constants of
`src/lvagent/linknames.py`:

| key | value |
|---|---|
| `source` | `pylabview 5f20e23d` |
| `source_file` | `LVlinkinfo.py` |
| `source_function` | `newLinkObject` |
| `source_lines` | `4235-4469` |
| `source_sha256` | `43afc0286fedf1949e45283ef1d115a8c058c04e4bf2278159952611e44b6615` |
| `source_commit` | `5f20e23de6a386021eb955c825cc43d221f09ff1` |
| `note` | `labels are pylabview class names (LinkObj + name) for (header_ident, ident), not LabVIEW names and not a dependency, sub-VI call or typedef claim; null: newLinkObject has no class for the pair` |

(`source`, `source_file`, `source_sha256`, `note` follow `heapread.py:289` `names`; `SOURCE`,
`SOURCE_FILE`, `SOURCE_SHA256`, `SOURCE_COMMIT` follow `heapnames.py:7-10`; values from M Sources.)
`label_source` is present exactly when `link_entries` is present (success); refusals carry no
`link_entries`, as in slice 14.

### Exact `limits` text

`linkinfo.LIMITS` becomes (one string, no line break; the line breaks below are only for display):

> No LabVIEW was run. The entries are the stored linker records of the LIvi, LIfp and LIbd blocks, found
> by a byte scan: an ident, a number and a stored path, as bytes. A path is not a resolved file, a
> dependency, a class or library membership, a typedef or a behaviour. An ident_label is the class name
> that the parser pylabview gives the stored ident in its newLinkObject function: a label of that
> parser, not a LabVIEW name, dependency, sub-VI call or typedef claim. The meaning of idents and of the
> bytes between them is not decoded, and the list is not known to be complete.

Slice 14's text is the same up to "behaviour; the meaning of idents..."; the change replaces `; the` by
`. An ident_label is ... claim. The` (the sentence order above is the whole text). Refusals use the
same text (`new_link_result` sets it, `linkinfo.py:46`).

### Exact `notes`

`NOTES` = the four slice 14 lines unchanged and in order, then one new fifth line:

1. `idents are 4 bytes as stored`
2. `n is a u32 as stored, not a string count`
3. `a path is the stored PTH0 bytes, not a resolved file`
4. `bytes between n and the path are not decoded`
5. `ident_label is pylabview's class name for (header_ident, ident), null if it has none`

### The copied table (`src/lvagent/linknames.py`, generated)

Source: pylabview commit `5f20e23de6a386021eb955c825cc43d221f09ff1`, `pylabview/pylabview/LVlinkinfo.py`,
sha256 `43afc0286fedf1949e45283ef1d115a8c058c04e4bf2278159952611e44b6615`, function `newLinkObject`
:4235-4469 (M Sources). Module constants: `SOURCE`, `SOURCE_FILE`, `SOURCE_FUNCTION`, `SOURCE_LINES`,
`SOURCE_SHA256`, `SOURCE_COMMIT` (the `label_source` values), `PREFIX = "LinkObj"`, and:

- `UNCONDITIONAL`: dict `ident -> name`, **113 entries**: the 114 unconditional branches of M Table
  without `.2TD` (not matchable by slice 14's marker regex, M Sources). The content is the 114-entry
  list of M `## Table` minus `.2TD=NonVINonHeapToTypedefLink`; the generator copies it from the source,
  the module is not hand-edited. Two idents share a class: `HOPI` and `UDPI` (`HeapToUDClassAPILink`).
- `CONDITIONAL`: tuple of `(ident, list_idents, name)` in the dispatch order of the source, **10
  branches over 9 idents** (`LVCC` has two). The content is the table of M `## Table` "Conditional":

| ident | branches in order: (header in ...) -> name |
|---|---|
| `LVCC` | (`FPHP`) -> TypeDefToCCLink; (`LVCC`,`LVIN`,`BDHP`) -> VIToCCLink |
| `CCCC` | (`LVCC`,`LVIN`,`BDHP`) -> VIToCCLink |
| `LVIN` | (`LVIN`,`BDHP`) -> VIToStdVILink |
| `LVPR` | (`LVIN`) -> VIToProgRetLink |
| `POLY` | (`LVIN`,`BDHP`) -> VIToPolyLink |
| `LVSB` | (`VIDS`,`BDHP`) -> DSToCINLink |
| `XFun` | (`VIDS`,`BDHP`) -> DSToExtFuncLink |
| `SFTB` | (`VIDS`) -> DSToScriptLink |
| `VIDS` | (`VIDS`) -> DSToDSLink |

- `label(header_ident, ident)`: the only logic. If `ident` is in `UNCONDITIONAL`, return
  `PREFIX + UNCONDITIONAL[ident]`; else for each `CONDITIONAL` branch in order with that ident and
  `header_ident in list_idents`, return `PREFIX + name`; else `None`. (No ident is in both sets and no
  ident has two unconditional branches, M Sources; so order only matters between the two `LVCC` branches.)
- `ALL_IDENTS`: 122 reachable idents (113 + 9). The generator header states the source pin and "Names
  are identifiers of that parser's source, not LabVIEW names", as `heapnames.py:2-5`.
- The generator `tests/linknames_gen.py` parses the pinned `LVlinkinfo.py` with `ast` (the module is not
  imported), takes the if/elif chain of `newLinkObject`, and writes the module. It asserts the sha256
  before it reads any branch, and that the chain has 114 branches with 9 conditional-only idents (M
  Sources). Its text must equal the module on disk ([env], T12).

### Result example (one row, not a test value)

`"ident": "IUVI", "ident_label": "LinkObjIUseToVILink", "n": 2`; and a row with
`"ident": "TCPI", "ident_label": null`.

## Refusals

None new; none changed. Reasons, exit codes and check order are those of slice 14: `path-not-regular-file`
(1), `file-too-large` (2), `unsupported-family` (3), `original-hash` (2), `rsrc-*` (2), `linkinfo-header`
(2) and `linkinfo-count-mismatch` (2), usage and internal errors (1). The label lookup cannot refuse: a
missing class gives `null` (`## Interface`), never an exception, so no input byte pattern gains a new
failure path. The only refusal-visible change is the new `limits` text in every result, including
refusals (T7). A block holding a `.2TD` entry is still refused `linkinfo-count-mismatch` by slice 14's
rules (reading of the regex, M Sources; 0 in the corpus); this slice does not change that.

## Cost bound

- Time: one dict lookup per entry (plus at most two tuple tests for the nine conditional idents); the
  `unlabelled_entries` count is one pass over the already decoded entries. Linear in the number of
  entries; no new file read, no new regex. The slice 14 bound (16 MiB input, one page of at most
  `MAX_LIMIT` rows) is unchanged. T9 re-runs the 100,000-entry case.
- Size of a row: `ident_label` adds, at the indentation of a row inside the result (`indent=2`, keys at
  10 spaces), `10 + len('"ident_label": ') + 39 + 2` = 66 B for the longest label
  (`LinkObjDDODefaultDataToUDClassAPILink`, 37 characters, M Slice choice) and 31 B for `null`. Standalone
  (keys at 2 spaces) the bound is 58 B. So the slice 14 row bounds rise by 100 B: the lightest row with
  most paths `4500 -> 4600`, the heaviest row `4500 + 6 * 32640 -> 4600 + 6 * 32640` (200,440 B), both
  measured as stated in T9. A page of 1,000 rows grows by at most 66 KB (estimate; the rise is the
  per-row maximum times 1,000).
- `label_source` is one object of about 450 B and `unlabelled_entries` about 30 B, once per result
  (estimates, unmeasured; T8 asserts the exact bytes of `label_source` only through its values).
- Module load: `linknames.py` holds 113 + 10 short tuples; import cost is negligible (not measured).

## Tests

Notation: [fix] always runs; [env] needs `LABVIEW_ENVIRONMENT` and **skips as a whole** (class-level skip,
no partial skips) without it. Expected values come from M or from the hand-written matrix below, never
from running the command. New file `tests/test_read_link_entries_labels.py`; slice 14's 755 tests keep
passing except the three intentional edits of `## Files`. Synthetic blocks use the slice 14 helpers
(`block`, `entry`, `pth0`, `rsrc.build`).

- **T1 [fix] shape.** One-entry result: result keys 17 and in the slice 14 order; `link_entries` keys
  `blocks, absent_blocks, entries, notes, label_source, unlabelled_entries`; row keys exactly the 10 of
  `## Interface`; block summary keys exactly the 11 of slice 14 (no label key); no key of `FORBIDDEN`
  (`kind, dependency, typedef, resolved, exists`) at any depth.
- **T2 [fix] the module.** `len(UNCONDITIONAL) == 113`, `len(CONDITIONAL) == 10`, 9 distinct conditional
  idents, `len(ALL_IDENTS) == 122`, no ident in both, every ident matches `[A-Za-z0-9]{4}`, `.2TD` absent,
  every name matches `[A-Za-z0-9]+` (counts: M Sources, M Slice choice). Constants equal the
  `label_source` values (T8). Spot values from M Table: `IUVI -> LinkObjIUseToVILink`,
  `HOPI` and `UDPI -> LinkObjHeapToUDClassAPILink`, `VIFl -> LinkObjVIToFileLink`,
  `VIFN -> LinkObjVIToFileNoWarnLink`, `C2VI -> LinkObjUDClassLibToMemberVILink`,
  `C2vi -> LinkObjUDClassLibToVILink`, `DDPI -> LinkObjDDODefaultDataToUDClassAPILink` (37 characters).
- **T3 [fix] conditional matrix.** `label(header, ident)` for the 9 conditional idents and headers
  `LVIN, LVCC, FPHP, BDHP, VIDS` equals this hand-written matrix (`-` = `None`; names without prefix;
  from M Table "Conditional"):

  | ident | LVIN | LVCC | FPHP | BDHP | VIDS |
  |---|---|---|---|---|---|
  | `LVCC` | VIToCCLink | VIToCCLink | TypeDefToCCLink | VIToCCLink | - |
  | `CCCC` | VIToCCLink | VIToCCLink | - | VIToCCLink | - |
  | `LVIN` | VIToStdVILink | - | - | VIToStdVILink | - |
  | `LVPR` | VIToProgRetLink | - | - | - | - |
  | `POLY` | VIToPolyLink | - | - | VIToPolyLink | - |
  | `LVSB` | - | - | - | DSToCINLink | DSToCINLink |
  | `XFun` | - | - | - | DSToExtFuncLink | DSToExtFuncLink |
  | `SFTB` | - | - | - | - | DSToScriptLink |
  | `VIDS` | - | - | - | - | DSToDSLink |

  Also an unconditional ident ignores the header: `IUVI` gives the same label under all five headers
  and under `ZZZZ` (M Table: "the 114 unconditional idents ignore the header").
- **T4 [fix] conditional rule through the command.** Synthetic files, one block each (`LIvi` header
  `LVIN`, `LIfp` header `FPHP`, `LIbd` header `BDHP`; extra `LIvi` with header `LVCC`, `LIbd` with header
  `VIDS` - the header is any `[A-Za-z0-9]{4}`): rows with ident `LVCC` under `FPHP` -> `LinkObjTypeDefToCCLink`;
  `LVCC` under `LVIN` -> `LinkObjVIToCCLink`; `LVIN` under `LVIN` -> `LinkObjVIToStdVILink`;
  `LVPR` under `LVIN` -> `LinkObjVIToProgRetLink`; `LVPR` under `BDHP` -> `null`; `VIDS` under `VIDS` ->
  `LinkObjDSToDSLink`; `VIDS` under `LVIN` -> `null`. Each row's other keys equal slice 14's values for the same
  bytes (offset, length, `n`, paths), so the label changes nothing else.
- **T5 [fix] unmatched and case.** Under `BDHP`: ident `TCPI` -> `null` and the row is still present with
  its paths; `ZZZZ` -> `null`; `iuvi` (lower case) -> `null`; `VIFl` and `VIFN` give different labels;
  `unlabelled_entries` equals the number of `null` rows of the whole result.
- **T6 [fix] paging.** A block with 5 entries (3 matched, 2 unmatched) read with `limit=2` pages: the
  label of each row is the same as in the unpaged read, `unlabelled_entries` is 2 on every page (whole
  result, not the page), and `label_source` is present on every page, byte-identical across pages.
- **T7 [fix] limits and notes.** `result["limits"]` equals the exact text of `## Interface` (the test holds
  the text literally; the cli test `tests/test_read_link_entries_cli.py:18` holds the same text);
  `link_entries["notes"]` equals the five lines; a refusal (`path-not-regular-file`, `original-hash`)
  and the `internal` result carry the new `limits`.
- **T8 [fix] `label_source`.** The 7 keys in order with the exact values of `## Interface`; the `note`
  is compared as the exact string.
- **T9 [fix] bounds, with f1.** The heaviest row (8 paths x 16 components of 255 bytes, ident `DDPI`
  under `FPHP` for the longest label) is within `4600 + 6 * 32640`; the lightest-with-most-paths row
  within `4600`. Both measured **in situ** (f1): `len(json.dumps(result, indent=2)) -
  len(json.dumps(result_with_rows_replaced_by_empty_list, indent=2))`, with the bound plus `8 * lines`
  (rows sit 4 levels deeper than a standalone row: 8 spaces per line) plus 16 B of list punctuation.
  The 100,000-entry one-page-of-1000 case still passes with the label on every row; one run, time printed
  as in slice 14.
- **T10 [fix] no pylabview import.** After a CLI run in a subprocess (`PYTHONPATH=src python3 -B -m
  lvagent read-link-entries ...`) `sys.modules` of the same interpreter (checked by a `-c` wrapper that
  imports `lvagent.cli`, runs the command in-process, then prints the module names) contains no name
  starting `pylabview` or equal to `LVlinkinfo`; and the text of `linkinfo.py` and `linknames.py` has no
  `import` line naming `pylabview`. CLI JSON for the slice 14 sample file (`tests/test_read_link_entries_cli.py:24`)
  has `ident_label` on each row: `VILB -> LinkObjVIToLib`, `IUVI -> LinkObjIUseToVILink`, `H2CC ->
  LinkObjHeapToCCSymbolLink`; exit codes of slice 14 unchanged (its CLI tests keep passing).
- **T11 [env] corpus rows.** Over the 442-file corpus of slice 14 (`docs/research/0290-reading-slice14-measurements.md`
  `## Coverage`; the file list as used by `CorpusTotals`), rows are `811 + 511 + 1,204 = 2,526` and the
  label counts equal M Coverage: matched 811 (LIvi), 511 (LIfp), 1,122 (LIbd), unmatched 0 / 0 / 82; total
  2,444 matched, 82 `null`, sum of `unlabelled_entries` over files = 82; distinct idents 8 / 3 / 11 / 19 and 24
  distinct (header, ident) pairs. Each pair's label equals the listing of M Coverage: the 24 pairs are
  fixed in the test as data, copied from `1316-coverage.tsv` (staged input of this task; the test
  holds the 24 lines, it does not read `.session/`). No row of the corpus has a conditional-only ident.
- **T12 [env] second method and regeneration.** (a) Test-side, **no pylabview import**: parse the pinned
  `LVlinkinfo.py` with `ast`, take the if/elif chain of `newLinkObject`, and for each branch `eval` the
  *condition text* (with `ident` and `list_ident` bound to bytes) in source order, reading the class name
  from `ctor = <name>`; do it for the 123 idents of the source (114 + 9, `.2TD` included, so the test
  also asserts it has no label as unreachable) times headers `LVIN, LVCC, FPHP, BDHP, VIDS, ZZZZ`, and
  assert `label` agrees on all 122 x 6 reachable pairs and that every pair without a branch is `None`.
  This evaluates the source's own conditions; the generator reads them syntactically, so the two differ
  in method. (b) The text from `tests/linknames_gen.py` equals `src/lvagent/linknames.py`. (c) The file
  sha256 equals the pin. Not run in this session (see `## Gaps`).
- **T13 [fix] pins.** sha256 of this spec and of M are the values the review pins (the test holds both,
  as `SpecPins` does for slice 14; filled in after the review).

## Files

Closed list. Nothing else changes; `benchmark/protocol.md`, `src/lvagent/cli.py` (its subparser text
at :518 does not claim a meaning), `src/lvagent/xmlread.py` and every other module are unchanged.

1. `src/lvagent/linknames.py` (new, generated): constants, `UNCONDITIONAL`, `CONDITIONAL`, `label`.
2. `src/lvagent/linkinfo.py`: import `linknames`; `LIMITS` :29 and `NOTES` :35 to the exact text above;
   `_row` :143 gains `header_ident` and the key `ident_label` after `ident`; `link_entries` :150 passes
   `ident` (the header, :156) to `_row`, counts `unlabelled_entries` over `decoded`, and adds
   `label_source` and `unlabelled_entries` after `notes`; **f3** (#1309): `src/lvagent/linkinfo.py:86-88`
   three blank lines between `_path_at` and `_scan_paths` become two (style only, no behaviour).
3. `tests/linknames_gen.py` (new): generator and pin check (T12), `render()` as in `tests/heapnames_gen.py`.
4. `tests/test_read_link_entries_labels.py` (new): T1-T13.
5. `tests/test_read_link_entries_cases.py`: `NOTES` :29-32 (five lines), the row key list (:~607, 10 keys)
   and the link_entries key list (:~600, 6 keys); **f1** (#1309): `:612-628` the T9 bound measured on a
   standalone row becomes the in-situ measure of T9 above, bounds `4600` and `4600 + 6 * 32640`.
6. `tests/test_read_link_entries_refusals.py`: **f4** (#1309): `GOOD_BLOCK` (:167, defined after its first
   use at :66) moves above the first class that uses it; no assertion changes.
7. `tests/test_read_link_entries_cli.py`: `LIMITS` :18 to the new text (a copy, not an import).
8. `docs/product/cli.md`: the section `read-link-entries` (about :620-640): row field `ident_label`,
   `link_entries.label_source` and `unlabelled_entries`, the new `limits` and `notes` text, the label
   disclaimer, the cost line (+100 B per row bound), the spec pointer and its sha256.

## Gaps

- **No LabVIEW run.** `docs/perpetua/accepted-limits.md`: nothing here was run in LabVIEW; all facts are
  bytes read by slice 14 and a parser's dispatch text (M Sources).
- **A label is not LabVIEW's name or meaning.** It is the class name of pylabview commit 5f20e23d for a
  stored pair. It does not say what the entry links to, that the target exists, that it is a sub-VI call or
  a typedef, or that pylabview can parse the entry (M Second method: 40 of 135 entries in 20 files fail in
  pylabview, though their pair has a class).
- **Unmatched idents.** 82 rows (`TCPI`, 62 files, header `BDHP`; absent from all of pylabview, M Coverage)
  get `null`. Other idents of other LabVIEW versions may be absent from this 2014-era table (a pin, not a
  guarantee); the count `unlabelled_entries` makes this visible per file.
- **Conditional rule untested on the corpus.** The 9 conditional idents and the `FPHP`+`LVCC` branch occur
  in no corpus row (M Coverage); only synthetic blocks (T3, T4) and the source-condition evaluation (T12)
  test them. A real file with them is not seen.
- **Generator not run in this session.** The pin is read from M; the environment was not reachable
  (header). T12, the generator and the table content are therefore to be run by the implementer; the
  review should re-derive the 113 + 10 counts from the pinned source.
- **`.2TD` is invisible** to slice 14's marker regex (`[A-Za-z0-9]{4}`); a block holding one would be refused
  `linkinfo-count-mismatch` (a reading of the regex, not run; 0 in the corpus, M Sources).
- **Dispatch is by pair, not by block.** A block-level label does not exist (`## Scope`).
- **Remaining candidates** (`docs/research/0294-reading-direction.md:34-40`): rank 2 G2, TypeID types
  (heap/type descriptors); rank 3 both heaps; wire decoding stays research; G5 needs a name source that
  no prepared input provides. None is started here.
- **Source not vendored.** `LVlinkinfo.py` (130-400 KB) is not copied into the repository (unlike
  `docs/research/poc/LVheap-source.txt`); regeneration needs the prepared environment, so only [env]
  tests regenerate; [fix] tests check the committed module's counts and values.
