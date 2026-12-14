# Reading slice 14 spec: `read-link-entries` (linker records LIvi / LIfp / LIbd)

Part 2 of the two-session spec (task #1295). Specification only: no product code, `src/`, `tests/` and `benchmark/protocol.md` unchanged.
`M` = `docs/research/0290-reading-slice14-measurements.md`; `M§Layout` cites its section. The measurements file was not edited (no fact in it is contradicted here).
Envelope and refusals are those of slices 9-13 (digest of task #1295); slice 5's `pascal-scan` (`src/lvagent/rsrcread.py:140`) stays as it is.

## Scope

A new command `read-link-entries` lists the **entries** of the linker blocks `LIvi`, `LIfp` and `LIbd` of a `.vi`, `.vim` or `.ctl` file: per entry the 4-character ident as stored, the u32 `n` as stored, and every `PTH0` path inside the entry (path type and components as stored). Reason: dependency and typedef-change questions (`goal/goal.md:27`) need per-file rows that a printable-string scan cannot give (M§Slice choice).

- Why a new command, not new fields of `read-rsrc-inventory`: slice 5's result and tests are fixed around `pascal-scan` strings, slices 9-13 each added a command, and rows of another kind would change that command's paging bound (M§Slice choice).
- This is the **smaller sound slice** the task names as fallback, and the measurements support it: the entry framing (marker, ident, `n`) is stable in the corpus (1,326 of 1,326 blocks, header count == entry markers; 3,599 paths, 0 orphans, M§Sources, M§Coverage). It is **corpus-only**: no public source documents it (M§Sources). Only `PTH0` is decoded; the fields between `n` and the path are not (M§Layout, last paragraph).
- Everything printed is the parser's reading of stored bytes. The command never says that an ident is a typedef or a sub-VI, never resolves a path against a project, never says a file exists (`## Gaps`). No field is named `kind`, `dependency`, `typedef` or `resolved`.

## Interface

CLI: `PYTHONPATH=src python3 -B -m lvagent read-link-entries <path> --expect-sha256 <hex> [--offset N] [--limit N]`: the arguments, `--offset` >= 0, `--limit` 1..1000 (default 200, `rsrcread.DEFAULT_LIMIT`/`MAX_LIMIT` :23-24) and the one JSON object on stdout are those of `read-rsrc-inventory`. Module function: `linkinfo.read_link_entries(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT)` returning `(result, exit_code)`.

### Check order

Copy `rsrcread.read_rsrc_inventory` (`rsrcread.py:265`): `os.lstat` (`path-not-regular-file`), size > `MAX_SIZE` 16 MiB (`file-too-large`), read and sha256, `family.detect_rsrc_read(path, data[:16])` (`unsupported-family`, extensions `RSRC_VI_EXTENSIONS` `family.py:95`), expected hash (`original-hash`), `rsrcread.parse(raw)` (`rsrc-*`), then block selection and decoding below. The first refusal ends the command; `result["link_entries"]` stays `null` on a refusal.

### Result object

`xmlread.new_result(command, path, linkinfo=True)` (`xmlread.py:52`; the new flag, default false, adds the key `link_entries` = `None` and sets `version_declaration` to `{"attribute": null, "value": null, "authority": "declaration-only"}`, as the `heap_refs`/`heap_values` flags do, `xmlread.py:97-100`, `heaprefs.py:44`: an RSRC file has no XML `LVVersion`) returns slice 1's 16 fields plus `link_entries` (17 keys). `limits` is `linkinfo.LIMITS`, set by `linkinfo.new_link_result(command, path)` (as `heaprefs.new_refs_result`), exact text: "No LabVIEW was run. The entries are the stored linker records of the LIvi, LIfp and LIbd blocks, found by a byte scan: an ident, a number and a stored path, as bytes. A path is not a resolved file, a dependency, a class or library membership, a typedef or a behaviour; the meaning of idents and of the bytes between them is not decoded, and the list is not known to be complete." In `cli.py` add `LINK_COMMANDS = ("read-link-entries",)`, append it last to `READ_COMMANDS` (:31), and add in `_new_read_result` (:520) before the final `xmlread.new_result` line the branch `if command in LINK_COMMANDS: return linkinfo.new_link_result(command, path)`; `native.*` are the seven `unexecuted` keys and `overall_reading` is `unverified`, both from `new_result`. On success `status` is `read` and `message` is `"linker entries listed as stored; see notes"`.

`link_entries` has exactly these keys, in this order:

| key | content |
|---|---|
| `blocks` | list, one summary per block of type `LIvi`, `LIfp`, `LIbd` in block-table order (`rsrcread.parse` order), any block id; not paged |
| `absent_blocks` | list of those three type names with no block in the table, in the order LIvi, LIfp, LIbd (corpus: always `[]`, M§Coverage) |
| `entries` | the paged rows, see below |
| `notes` | fixed list of strings: idents are 4 bytes as stored; `n` is a u32 as stored, not a string count; a path is the stored `PTH0` bytes, not a resolved file; bytes between `n` and the path are not decoded |

Block summary keys: `block` (type name), `block_id`, `offset` (file offset of the payload, `rsrcread` block `offset`), `length`, `header_ident` (4 chars, as stored), `header_count` (u32), `entries_found`, `paths` (decoded `PTH0` paths including empty ones), `empty_paths` (byte_count 0), `unparsed_paths`, `other_path_formats`.

`entries` keys: `total_entries` (rows over all blocks), `offset`, `limit`, `returned`, `next_offset` (`offset + returned` or `null` when at the end, as `rsrcread.inventory`), `max_paths_per_entry` 8, `max_components` 16, `rows`.

Row keys: `block`, `block_id`, `entry` (0-based index within its block), `offset` (offset of the entry's u16 marker from the start of the block payload; the first entry of a block is normally at 10), `length` (marker to next marker, or to block end), `ident` (4 chars as stored), `n` (u32 as stored), `paths_total` (decoded paths in the entry), `paths` (the first 8, in byte order).

Path keys: `offset` (payload offset of the `PTH0` tag), `format` (`"PTH0"`), `type` (0, 1, 2, 3 as stored; `null` for the empty path), `type_name` (`absolute`, `relative`, `not-a-path`, `unc`; `empty` for byte_count 0), `components` (list of strings as stored; `""` is a parent element as stored; `[]` for type 2 and the empty path).

Rows are ordered block by block (summary order), then by entry index. `--offset` and `--limit` select rows; all counts in `blocks` cover the whole file whatever the page.

### Decoding rules (all measured: M§Design facts, M§Layout, M§Coverage)

1. Block header: bytes `00 01`, ident `[A-Za-z0-9]{4}`, u32 big-endian count; 10 bytes. Bytes after the header are not interpreted before the first marker (an empty block is 12 bytes, M§Layout; the two bytes are unexplained, `## Gaps`). `header_ident` is reported as stored, not limited to `LVIN LVCC FPHP BDHP`.
2. Entry marker: the regex `\x00\x02[A-Za-z0-9]{4}\x00\x00\x00[\x00-\xff]` on bytes (`.` would not match `n` = 10, the newline byte, without `re.DOTALL`) searched from byte 10 of the payload (the last byte is `n`; an entry with `n` >= 256 is not recognised, 0 cases in the corpus). Entries are the non-overlapping matches; their number must equal the header count, else `linkinfo-count-mismatch`. An entry spans its marker to the next marker or the block end.
3. Paths: inside each span search `PTH0` with `bytes.find`. A candidate is valid when byte_count (u32 after the tag) is 0 (empty path, 8 bytes), or is >= 4, the u16 type is <= 3, the u16 count is <= 16, the tag, the field and byte_count bytes fit the span, count pascal strings (1-byte length) exactly fill byte_count - 4 (type and count are inside byte_count; pylavi `data_types.py:546-565`), type 2 has count 0 and byte_count 4, and every component decodes as UTF-8. A valid candidate is consumed and the search continues after it. An invalid one adds 1 to `unparsed_paths` and the search continues 4 bytes later; it is never a refusal (M§Design facts). The count cap 16 (measured maximum 10, M§Coverage) is checked before any string is read, so a path over it is counted in `unparsed_paths`.
4. `PTH1` and `PTH2` tags found in a span add 1 each to `other_path_formats` and are not decoded (0 in the corpus; M§Sources). Text such as `PTH ` or `PTH.` (8 cases, all in pylavi `absolute_link_PTH.vi`: 4 in LIvi, 4 in LIbd, M§Coverage) is not counted.
5. A row keeps at most 8 paths (`paths_total` still counts all decoded ones; measured maximum 4).

## Refusals

Reused from slices 5/9, same exit codes: `path-not-regular-file` 1 (symlink, directory, missing), `unsupported-family` 3, `original-hash` 2, `file-too-large` 2, every `rsrc-*` from `rsrcread.parse` 2; usage errors and internal errors exit 1. New, both exit 2, both raised through `rsrcread.Refusal`-style and `xmlread._finish`:

- `linkinfo-header`: a selected block is shorter than 10 bytes, its first u16 is not 1, or its ident is not 4 characters of `[A-Za-z0-9]`.
- `linkinfo-count-mismatch`: the marker count of a selected block differs from its header count (0 cases in the corpus, M§Coverage).

An absent block, a block with 0 entries, an unparsed path and an unsupported path format are results, not refusals. A file with no linker block at all returns `blocks: []`, `absent_blocks` of all three and `total_entries` 0.

## Cost bound

- One `rsrcread.parse` (block count <= `MAX_BLOCKS` 1024), then per selected block one regex pass over its payload (fixed-width pattern, no backtracking) and one `bytes.find("PTH0")` loop over its spans; every failed candidate advances >= 4 bytes and every valid one consumes >= 8 bytes, so the time is linear in the file size (<= 16 MiB). Measured: the whole 442-file corpus, parse included, 0.16 s (M§Coverage).
- Decoding for counts runs over the whole file; row objects are built only for the page. Memory: the file bytes plus one page.
- Output is the CLI's `json.dumps(result, indent=2)` (`cli.py` `_emit` :535); KB = 1,000 B here. Per row (`rowsize.py`, #1296; M§Design facts): measured 440-1,044 B on the corpus (compact JSON 216-436 B), so a default page of 200 rows is at most 209 KB and 1000 rows at most 1.04 MB. Row bound at maximal fields: 283 B without paths, 200 B per path with no component, 18 B per further component, at most 6 B per component byte (`\u00xx`), so a row is at most 4,500 B + 6 x C, C = its component bytes (<= 8 x 16 x 255 = 32,640): 200,340 B (measured 200,325 B), reachable only by an entry of at least 33 KB. Page: `limit` <= 1000 rows, so at most 4.5 MB + 6 x the component bytes it reads (disjoint slices of the payload). Smallest input: 8 paths x 16 empty components is 224 input bytes and 4,476 B of output (4,485 B with maximal numbers), inside the 4,500 B constant. Block summaries are not paged: <= 1024 x 250 B (3 in practice). Largest block in the corpus 6,030 B; 54 paths and 34 entries in one file (M§Coverage).

## Tests

`tests/test_read_link_entries_{cases,refusals,cli}.py`. [env] tests skip as a whole without `LABVIEW_ENVIRONMENT` (class-level skip); [fix] never skip. Expected values come from `M` or a test-side second method (hand-built bytes; pylavi `find_paths`, `pylavi/pylavi/validate.py:302-314`), never from the command output. Synthetic files are built with `tests/rsrc_support.py:124 build([(type, id, payload)])`, imported, not changed. Offsets below are marker offsets: the `@` of M§Layout minus 1.

- **T1 [env]** `Actor Core.vi` (`actor-framework/Core/ActorFramework/Actor/`, sha256 starts `135d50e6`; the test hashes the file itself). LIvi: `header_ident` LVIN, count 2, rows `VILB` n 0 at 10 with one type-1 path `["", "Actor.lvclass"]` and `VICC` n 0 at 51 with `["", "Actor.lvclass", "Actor.ctl"]`; LIfp: FPHP count 2, `FPPI` n 1 at 10 `["", "Actor.lvclass"]`, `DDPI` n 0 at 96 the same path; LIbd: BDHP, length 1,023, count 8, offsets 10, 242, 338, 418, 520, 620, 746, 879; `IUVI` n 2 at 10 with two type-1 paths ending `Priority Dequeue.vi` and `Message Priority Queue.lvclass`; `IUVI` at 242 `Stop.vi` plus an empty path; `H2CC` at 338 one empty path; `DyOM` at 520 ending `Actor.lvclass`; `DyOM` n 1 at 418 with one type-1 path `["", "Actor.lvclass"]`; `IUVI` n 0 at 620 with two paths: type 1 `Read Self Enqueuer.vi` (components ending so) and an empty path (`type` null, `type_name` `empty`, `components` `[]`); `IUVI` at 746 `Actor Registry.vi` plus `Actor Framework.lvlib`; `TDCC` at 879 `Registration Mode.ctl` plus `Actor Framework.lvlib` (M§Layout).
- **T2 [env]** `This Actor.ctl` (`.../tracing/Support/`, sha starts `c4fbf8c2`): LIvi LVCC count 2, `VIPI` n 2 at 10 ending `Message Enqueuer.lvclass`, `VILB` at 138 `Actor Framework.lvlib`; LIfp FPHP count 2, `FPPI` n 2 then `DDPI` (`Message Enqueuer.lvclass`); LIbd count 0, length 12, no rows (M§Layout).
- **T3 [env]** corpus totals: the 442 files (`.vi` 432, `.ctl` 9, `.vim` 1; the test asserts the count), pages of 1000: per block type entries 811 / 511 / 1,204, decoded paths 827 / 597 / 2,175 of which empty 15 / 64 / 524, `unparsed_paths` 0, `other_path_formats` 0, entries with 2+ paths 16 / 86 / 949 (maximum 2 / 2 / 4), blocks with 0 entries 36 / 155 / 150, `entries_found` == `header_count` for 1,326 blocks, no refusal, `absent_blocks` `[]` (M§Coverage). Second method: for each block the list of (type, components) of the non-empty paths equals pylavi `find_paths` on the block bytes, in order.
- **T4 [fix]** owner fixtures `add-normal.vi` (sha `b928beb4...`, `pins.json`), `subtract-separate.vi`, `constant-1-separate-control.vi`: each of the three blocks has length 12, `header_count` 0, `entries_found` 0, no rows, `total_entries` 0 (M§Layout, fixtures paragraph); block bytes cross-checked with `rsrc_support.parse_blocks`.
- **T5 [fix]** synthetic row decoding: a hand-built LIvi block with entries (one with `n` = 10, byte `0a`, expected as a row of `n` 10) covering a type-1 path with a parent element, a type-0 path, a type-3 path, a type-2 path (count 0), an empty path, a two-path entry and an entry with no `PTH0`; expected rows (offsets, `n`, `ident`, `type_name`, `components`, `paths_total`) are written by hand in the test. The same bytes placed in LIfp and LIbd blocks give the same rows with the right `block`.
- **T6 [fix]** invalid candidates: a `PTH0` with byte_count past the span, type 4, count 17, strings not filling byte_count, a type-2 path with count 1, invalid UTF-8: each adds 1 to `unparsed_paths`, no refusal, the following valid path is still decoded. `PTH ` and `PTH.` text add 0. A `PTH1` and a `PTH2` tag add 2 to `other_path_formats`. A 9-path entry: `paths_total` 9, `len(paths)` 8.
- **T7 [fix]** paging and order: a synthetic file with blocks in the table order LIbd, LIvi (expected order from `rsrc_support.parse_blocks`) and 7 rows: `--limit 3` over `--offset` 0, 3, 6 gives 3, 3, 1 rows, `next_offset` 3, 6, `null`; `--offset` beyond the end gives 0 rows and `null`; block summaries and counts are the same on every page; a file with only an LIvi block gives `absent_blocks` `["LIfp", "LIbd"]`; a file with no linker block gives `blocks: []`.
- **T8 [fix]** refusals, one file each: marker count 1 under header count 2 and 2 under 1 (`linkinfo-count-mismatch`, exit 2); block of 9 bytes, first u16 2, ident `"LV N"` (`linkinfo-header`, exit 2); symlink and directory (`path-not-regular-file` 1); `.txt` file (`unsupported-family` 3); wrong `--expect-sha256` (`original-hash` 2); a file of `MAX_SIZE` + 1 bytes (`file-too-large` 2); bad magic (`rsrc-bad-magic` 2). On every refusal `link_entries` is `null` and stdout holds one JSON object.
- **T9 [fix]** reading words and bound: the output of T5 has no key (at any depth) named `kind`, `dependency`, `typedef`, `resolved`, `exists`; `notes` equals the fixed list; a synthetic entry with 8 paths of 16 components of 255 ASCII bytes gives a row whose `indent=2` JSON is at most 200,340 B (4,500 + 6 x 32,640); `--limit 1000` on a block of 100,000 entries (1 MiB) returns 1000 rows with `total_entries` 100,000; a row of 8 paths x 16 empty components (224 input bytes) is at most 4,500 B (measured 4,476 B) in the CLI's `indent=2` form.
- **T10 [fix]** CLI: stdout is one JSON object whose key set is the 16 fields of slice 1 plus `link_entries`; the seven `native.*` keys are `unexecuted`, `overall_reading` is `unverified`; `--offset -1`, `--limit 0` and `--limit 1001` exit 1; success exits 0. The four full `no-such-command` list tests end with `read-link-entries`.
- **T11 [fix]** carried item: `tests/test_read_heap_values_cases.py:542` (its T2 case, nesting under an `OF__ddo`) changes `hs.node(5, ...)` to `hs.node(52, ...)` (review #1291 finding 1); the file's tests still pass. The edit was not run in this session (spec only).

## Files

Closed list; any other change is outside the slice.

- new `src/lvagent/linkinfo.py` (`read_link_entries`, block and path decoders; reuses `rsrcread.parse` :40, `MAX_SIZE` :18, `DEFAULT_LIMIT`/`MAX_LIMIT` :23-24, `Refusal` :34, `family.detect_rsrc_read` `family.py:120`)
- `src/lvagent/xmlread.py` (`new_result` key `link_entries`, flag `linkinfo`)
- `src/lvagent/cli.py` (the `read-link-entries` subparser goes last, after `find-declared-references` :500, so it ends the choices list; `LINK_COMMANDS`, `READ_COMMANDS` :31, `_new_read_result` :520)
- new `tests/test_read_link_entries_cases.py`, `tests/test_read_link_entries_refusals.py`, `tests/test_read_link_entries_cli.py`
- the four full command-list tests, each tail `..., read-heap-values, find-declared-references, read-link-entries)`: `tests/test_read_refs_cases.py` (:340-350, the whole expected message), `tests/test_read_heap_refs_cli.py:129`, `tests/test_compare_heap_cli.py:143`, `tests/test_read_heap_values_cli.py:138-139` (the three `endswith` tails; add `read-link-entries` after `find-declared-references`)
- `tests/test_read_heap_values_cases.py` line 542: `hs.node(5, ...)` becomes `hs.node(52, ...)` (`OF__ddo`, review #1291 finding 1)
- `docs/product/cli.md` (section `read-link-entries`: arguments, fields as in `## Interface`, the notes, the refusals, `## Gaps`)

Unchanged: `benchmark/protocol.md`, `src/lvagent/rsrcread.py`, `tests/rsrc_support.py`, the measurements file.

## Gaps

- **No LabVIEW run.** Nothing here was checked against LabVIEW itself; the entry framing is a corpus regularity (actor-framework `371c631` 405 .vi, 9 .ctl, 1 .vim, pylavi `35d2a03` 27 .vi; M§Sources), not a documented format. Save versions of the corpus files were not measured; other save versions, `PTH1`/`PTH2` and a path in a different encoding are untested (M§Coverage).
- **A path is not a resolved file.** Relative paths are not resolved against a project, nothing says the file exists, and a stored `..` is only the empty component. The suffix patterns (`TDCC` and `VICC` first paths all `.ctl`, `VIVI` `.vi`, `VILB` `.lvlib`/`.lvclass`, M§Coverage) are corpus observations, not shown by the command; which entry is a typedef is not stated.
- **Undecoded:** the meaning of idents (`VILB`, `IUVI`, `TDCC`, `DyOM` ...) and of a second path; `n` (not a string count, M§Layout); the qualifier strings and flag bytes (`02 07 00`) between `n` and the path; the two bytes after the header of an empty block; the link save flags; entries with `n` >= 256 and a marker-like byte pattern inside an entry (both undetected unless the header count disagrees); a `PTH0` text that occurs inside a qualifier string (it would be read as a path).
- **Block table assumptions:** the corpus has exactly one block id 0 of each type (M§Coverage); several blocks of a type are summarised in table order but untested on real files.
- **Test T11 not run:** the edit of `tests/test_read_heap_values_cases.py:542` is carried from review #1291 and unverified here.
- **Remaining candidates** after this slice: G2 TypeID types (blocked: no type-block decoder is prepared and sessions are offline, `docs/research/0286-reading-slice13-measurements.md` `## Sources`), G5 primitive names, both heaps in one call.
