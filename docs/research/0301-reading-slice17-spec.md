# Reading slice 17: the type of a heap TypeID row (spec, part 2, task #1345)

Repository `76d9d500`. Measurements: `docs/research/0301-reading-slice17-measurements.md`, cited as **M§Section** (it is pinned by hash in the tests). Slice 16 (`read-type-list`, spec 0298, reviewed CLEAR) is the join this slice reuses. No LabVIEW was run for this spec; no product code is written by it. Values marked **[C]** come from one check script (`.session/artifacts/check17.py`: its own u2p2 parse of VCTP/DTHP, `zlib`, and the rows of the existing `read-heap-values`; it does not call `typelist`), run on the two files below; they are the only values in this spec that M does not hold.

## Scope

One option on an existing command: `read-heap-values --types`. With it, every row of the page gains a `type` field. For a decoded `OF__typeDesc` row `type` is the descriptor that the TypeID joins to by the rule of slice 16 (DTHP count and index shift, then the VCTP top list); for every other row `type` is `null`. This is choice (a) of the slice 16 gaps: one call instead of `read-heap-values` plus one `read-type-list --typeid` per row (M§Choice). A new command is not needed: the heap tree, ordering, paging and `ref` numbers are those of slice 12 (M§Slice choice).

Out of scope: any decoding of a descriptor payload or of flags (slice 16 keeps both raw); typing rows other than `OF__typeDesc` (including `OF__ConstValue`, `## Gaps`); both heaps in one call; a type name in LabVIEW's sense. A `type` states a parser rule that was checked against the file, not what LabVIEW means by the TypeID; the label is pylabview's `TD_FULL_TYPE` name.

## Interface

`PYTHONPATH=src python3 -B -m lvagent read-heap-values FILE --heap {BDHb,FPHb} --expect-sha256 H [--tag NAME] [--offset N] [--limit N] [--types]`

`--types` is a flag without a value, default off. **Without it the output is byte-identical to slice 12 to 15**: no `type` key in any row, no `types` key in `heap_values`, `limits` = `heapvalues.LIMITS`, and the code path of `values` does not touch VCTP or DTHP (so a file with a broken VCTP still reads, exit 0). Everything below applies only with the flag. The envelope, the 17 result fields, the `--expect-sha256` requirement, paging (`--offset`, `--limit` 1..1000, default 200) and exit codes are those of slice 12; the usage-error path (`cli.py` `main`, `_new_read_result`) keeps the base `limits` text, whatever the argument list.

### Row field `type`

Appended after `enclosing` (row key order: the 12 keys of slice 12, then `type`). A row is *typed* when `kind == "typeid"` and `state == "decoded"` (body length 1..8, big-endian signed integer in `value.typeid`; M§Coverage: 0 rows of 31,962 outside 1..8). Otherwise `"type": null` (all other kinds, and `raw` typeid rows).

For a typed row `type` is an object with exactly these keys, in this order:

| key | content |
|---|---|
| `requested` | `value.typeid` |
| `resolved` | bool |
| `unresolved_reason` | `null`, `"typeid-out-of-range"` or `"top-index-out-of-range"` |
| `top_index` | `index_shift + typeid - 1` counted from 1; `null` if `typeid-out-of-range` |
| `flat_index` | `top[top_index - 1]`, 0-based; `null` unless resolved |
| `type_code` | descriptor type code (u8); `null` unless resolved |
| `type_label` | pylabview `TD_FULL_TYPE` name (`typenames.label`), `null` if it has none or unresolved |
| `size` | stored descriptor size including its header (u2p2); `null` unless resolved |
| `flags` | descriptor flags u8, an undecoded integer; `null` unless resolved |

The first five keys are `typelist.resolve_typeid(typeid, count, index_shift, top)` unchanged (`typelist.py:175`): `typeid < 1 or typeid > count` is `typeid-out-of-range`; `top_index` outside `1..len(top)` is `top-index-out-of-range`. These are row fields, never refusals. M§Coverage: 31,962 of 31,962 rows resolve, 0 unresolved either way. The last four keys come from `TypeList.row(flat_index)` (`typelist.py:96`): `size`, `flags`, `type_code`, `type_label`; the payload is not repeated (`read-type-list --offset` gives it).

*Which node is typed.* The row is a leaf, and the node it types is its parent, `enclosing[-1]` of the same row (this spec's label, not pylabview's statement: `HeapNodeTDDataFill.findAndStoreTD`, `LVheap.py:1969-1979`, applies the parent's typeDesc child to the DataFill node; M§Sources, M§Layout). In the corpus every typed node has exactly one typeDesc child (31,962 nodes with one, 0 with two or more; M§Layout). The command does not name the node; the field `enclosing` does, as before. The note in M§Layout stands: a type of an `OF__ConstValue` is the typeDesc row of the same parent, not of a nested `ddo` (the 0300 note is corrected there); this command does not pair them.

### Object `heap_values.types`

Present with the flag, after `values`: keys `vctp_block`, `dthp_block` (`{type, id, offset, length}` as slice 16), `heap_slice` (`{count, index_shift}`; `index_shift` is `null` when `count` is 0, as `typelist.parse_dthp` returns it), `flat_count`, `top_count`, `notes`. It is present for any `--tag` (other tags give `type: null` on all rows) and on every page of a paged read, with equal content.

`notes` (list of strings, in this order): the typeid rule line of slice 16 (`typelist.NOTES`, the entry that begins `typeid rule:`); `"type is null for rows that are not decoded typeid rows"`; `"flags and descriptor payloads are not decoded"`; `"type_label is pylabview's TD_FULL_TYPE name for type_code, null if it has none"`.

### `limits` with the flag

The result `limits` is `heapvalues.LIMITS` + one space + `TYPES_LIMITS`, a new constant stating: a `type` is the parser's join rule (DTHP count and index shift, then the top list) checked against the file; the label is pylabview's `TD_FULL_TYPE` name and not a LabVIEW type name; the node a row types (its parent) and the meaning of a TypeID are not claimed; descriptor flags and payloads are not decoded. `LIMITS` itself is unchanged. Refusal results of a read made with the flag carry the same longer text (the flag is known when `read_heap_values` builds its result).

### Order of work

`read_heap_values(command, path, heap, tag, expect_sha256, offset=0, limit=DEFAULT_LIMIT, types=False)` (new keyword, last; existing callers unchanged). Checks as slice 12 up to `values`. In `values(..., types=False)`: parse the file, select and decompress the heap, walk it and collect the page with `collect` (**unchanged**), then, only with `types`, a new `attach_types(raw, blocks, rows)` selects `VCTP` and `DTHP` (`heapread.select_block`), decompresses VCTP (`heapread.decompress`; `Stop` becomes `Refusal(stop.reason, stop.text)` as `typelist.type_list` :204-207), parses with `typelist.parse_vctp` and `typelist.parse_dthp` (`Malformed` becomes `Refusal("type-list-malformed", str(exc))`), joins each typed row of the page with a per-call memo of `TypeList.row(flat_index)`, sets `row["type"]` on every row of the page, and returns the `types` object. A heap refusal therefore always wins over a type-list refusal. The VCTP/DTHP blocks are read even if the page has no typed row (so the result does not depend on the page).

## Refusals

No new reason, no changed reason (M§Slice choice). With `--types`, a file whose heap reads can additionally be refused by exactly these existing reasons, on the VCTP and DTHP blocks, with the message of slice 16 and the same exit code the slice 16 command gives:

| reason | when (as in slice 16) |
|---|---|
| `heap-block-missing` | no `VCTP` or no `DTHP` block |
| `heap-block-ambiguous` | more than one block of that type |
| `heap-decompression`, `heap-too-large` | VCTP zlib failure, declared size beyond the heap bound |
| `type-list-malformed` | VCTP or DTHP structure rules of slice 16 |

A file with `OF__typeDesc` rows but no `DTHP`/`VCTP` is refused this way; not measured (0 of 442 files refused for any reason; M§Coverage). Join failures are `type` fields (above). The slice 12 refusals (`path-not-regular-file`, `file-too-large`, `unsupported-family`, `original-hash`, the heap reasons, `usage`) and the checks before `values` are unchanged.

## Cost bound

Per call with the flag: VCTP decompress and parse once (O(VCTP), bounded by the slice 16 bound), DTHP once, then O(1) per typed row of the page plus one `TypeList.row` per distinct `flat_index` met (at most `flat_count`; 58 and 174 in the measured files). Measured in-process (M§Coverage): page of all typeDesc rows 0.005 s (Actor Core, 114 rows), 0.025 s (660 rows, `Add Actor.vi` BDHb); VCTP + DTHP parse 0.0002 s and 0.0005 s. The cost of `TypeList.row` per row (one sha256 of a payload of a few dozen bytes) is **not measured**; it is bounded by the memo, and no test times it.

Size: the existing page is about 630 bytes per row (72,365 B for 114 rows, 412,183 B for 660; M§Coverage). A `type` object is 153 bytes in M (compact form); a page at limit 1000 grows by at most 153 KB, about 0.8 MB in total. Bounds of slice 12 are unchanged: `--limit` 1000, 16 MiB file, 16 MiB declared heap, 2,000,000 entries. The printed JSON is indented (`cli.py` `_emit`), so the printed growth is larger than 153 B per row; it is not measured (`## Gaps`).

## Tests

All new tests are in three new files. [env] = skips as a whole without `LABVIEW_ENVIRONMENT` (`setUpClass` raises `unittest.SkipTest` if it is unset or has no `actor-framework/`, as `tests/test_read_type_list_cases.py` :230-232, :357-359); [fix] never skips. Expected values are from M or from a test-side second method (pylabview's own parse in a `-I -B` subprocess with `PIL` stubbed there only, the pattern of `tests/test_read_type_list_cases.py` :186-215), or **[C]**; never from the output of the command under test. Fixture `docs/research/poc/pair/fixtures/constant-2-separate.vi` is in the repository, so it serves [fix] tests (sha256 prefix `e5844746`, M§Sources; the test pins the full hash).

Rows used (M§Layout; `size`/`flags` **[C]**; heap, row offset: typeid, top, flat, code label, enclosing[-1] name/class_name/uid/index):

| file, heap, offset | typeid | top | flat | code, label | size | flags | enclosing[-1] |
|---|---:|---:|---:|---|---:|---:|---|
| constant-2 BDHb 210 | 3 | 5 | 4 | 3 NumInt32 | 5 | 0 | `OF__dco` `SL__bDConstDCO` 118, 34 |
| constant-2 BDHb 536 | 4 | 6 | 4 | 3 NumInt32 | 5 | 0 | `OF__ddo` `SL__stdNum` 125, 37 |
| constant-2 FPHb 448 | 1 | 3 | 3 | 3 NumInt32 | 13 | 64 | `SL__arrayElement` `SL__fPDCO` 68, 83 |
| constant-2 FPHb 1140 | 2 | 4 | 3 | 3 NumInt32 | 13 | 64 | `OF__ddo` `SL__stdNum` 53, 86 |
| Actor Core BDHb 121 | 15 | 20 | 4 | 0 Void | 4 | 0 | `OF__dco` `SL__iUseDCO` 143, 18 |
| Actor Core BDHb 13945 | 134 | 139 | 35 | 0x21 Boolean | 4 | 0 | `OF__loopTestDCO` `SL__lTst` 83, 2566 |
| Actor Core FPHb 470 | 1 | 6 | 5 | 112 Refnum | 56 | 64 | `SL__arrayElement` `SL__fPDCO` 519, 86 |
| Actor Core FPHb 8254 | 14 | 19 | 0 | 0x21 Boolean | 12 | 64 | `SL__arrayElement` `SL__stdBool` 299, 1156 |

`constant-2-separate.vi`: DTHP count 4, shift 3, flat_count 5, top_count 6, 2 rows per heap. `Actor Core.vi` (`actor-framework/Core/ActorFramework/Actor/Actor Core.vi`, sha256 `135d50e6…063c`): count 134, shift 6, flat 58, top 139; BDHb 114 rows (typeids 15..134), FPHb 14 (1..14) (M§Layout; the 8254 and 13945 rows and their typeids **[C]**).

**`tests/test_read_heap_types_cli.py`** ([fix] unless noted; calls through `cli.main` in process and `rs.run_cli` for subprocess):

- **U1 default unchanged.** On the fixture, both heaps: the result without `--types` has the keys of `hs.VALUES_FIELDS`, rows with keys `hs.VALUES_ROW_KEYS`, no `types` key, `limits == hs.VALUES_LIMITS`. The result with `--types`, after deleting every row's `type`, `heap_values.types` and replacing `limits` by the base text, equals the result without it (test-side identity).
- **U2 fixture rows.** With `--types`, the four fixture rows equal the table above in every `type` key and `enclosing[-1]` fields; `heap_values.types` has the keys and the counts above, `dthp_block`/`vctp_block` keys `type, id, offset, length`, `notes` as the list above; the typed-row key order is the table order.
- **U3 other rows null.** On the fixture and with `--tag OF__bounds`, `--tag OF__text`, `--tag OF__ConstValue`: every row `type` is `null` and `heap_values.types` is present. With `--tag OF__typeDesc` the rows equal the typeDesc rows of the unfiltered call matched by `index` (or `offset`), compared without `ref`, because `--tag` renumbers `ref` (`heapvalues.py:130-131,145`; review #1346: unfiltered refs 2 and 7, filtered 0 and 1).
- **U4 paging.** Fixture, and a built file (U6 builder) with 7 typeDesc rows: pages of `--limit 1`, `--limit 3` concatenated equal one page of 1000, `type` included; `heap_values.types` equals on every page.
- **U5 flag form.** `--help` lists `--types` besides `--heap --tag --expect-sha256 --offset --limit`, and still contains `all nine`; none of the absent flags of `test_t14` appears. `--types=1` is the `usage` refusal (exit code as for another unknown value).
- **U6 join failures and raw rows (built files).** Built from the fixture by replacing the typeDesc body and/or the DTHP block with the helper style of `tests/heap_support.py` :919 (a new local helper in the new file; `heap_support.py` is not edited): typeid 0, typeid -1 and typeid 5 with count 4 give `typeid-out-of-range`, `top_index` null; a DTHP shift of 100 with typeid 1 gives `top-index-out-of-range` with `top_index` 100; a 9-byte typeDesc body is `state: raw` and `type: null`. Expected values by the rule in `## Interface`, computed by hand in the test.
- **U7 limits text.** With `--types` `limits` starts with `hs.VALUES_LIMITS`, then the words `join rule`, `TD_FULL_TYPE`, `not claimed`, `flags` and `payloads`; a refusal of a read with the flag (wrong `--expect-sha256`) carries the same text; a usage error does not.
- **U8 docs.** `docs/product/cli.md` contains the heading `## Reading slice 17: types on heap values` once, as the last `## ` section, and names `--types`, `read-heap-values`, `type`, `heap_values.types`, `typeid-out-of-range`, `top-index-out-of-range`, `type-list-malformed`, `No LabVIEW was run`, `TD_FULL_TYPE`, `enclosing`.
- **U9 pins.** sha256 of this spec and of the measurements file equal the pinned values (the pattern of `test_read_type_list_cases.py` :220-223).
- **U10 no pylabview.** A `python3 -I -B` subprocess imports `lvagent.cli`, runs the fixture with `--types` through `cli.main`, and `sys.modules` has no `pylabview`.
- **U11 full suite without the environment.** A subprocess runs `python3 -I -B -m unittest discover -s tests` with `LABVIEW_ENVIRONMENT` removed and `LVAGENT_SUITE_CHILD=1` set; the test returns at once if that variable is already set (no recursion). Expects return code 0, last line `OK (skipped=K)`, with `K == 71 + s` where `s` is the number of test classes in `tests/test_read_heap_types_cases.py` whose `setUpClass` raises SkipTest without the environment (a class skip counts once and its tests are not in `Ran`), and `Ran N` with `N >= 846 + f` where `f` is the number of new tests that do not skip (the [fix] tests); measured base without the environment: `Ran 846`, `OK (skipped=71)` (review #1346). It runs once, in the default (env-set or not) invocation.

**`tests/test_read_heap_types_refusals.py`** ([fix]): **U12** built files, one per case: no VCTP block, two VCTP blocks, no DTHP, two DTHP, VCTP with a bad zlib stream, VCTP flat count whose descriptors do not fit, DTHP shorter than its fields. With `--types` the result is a refusal with the reason of the `## Refusals` table and the exit code that `read-type-list` returns for the same file (second method, a reviewed command, plus the reason literal in the test); without `--types` the same file reads with exit 0 and the rows of slice 12. A file whose heap block is broken and whose VCTP is also broken is refused with the heap reason (order of work).

**`tests/test_read_heap_types_cases.py`** ([env]; the module skips as a whole):

- **E1 Actor Core.** Both heaps with `--types --limit 1000 --tag OF__typeDesc`: 114 and 14 rows, all resolved, `heap_slice` 134/6, `flat_count` 58, `top_count` 139; the four Actor Core rows of the table equal in every key.
- **E2 corpus.** Every file under `actor-framework/` and `pylavi/` with extension `.vi`, `.ctl` or `.vim` (442: 432 `.vi`, 9 `.ctl`, 1 `.vim`; `rsrc.cache_vi_files()` `["actor-framework"] + ["pylavi"]` as `test_read_type_list_cases.py` :360-361, with its `rs.cache_root()` skip :358), both heaps, pages of 1000: 429 files with rows, 31,962 rows (BDHb 26,037, FPHb 5,925), every row `resolved` true, 0 `typeid-out-of-range`, 0 `top-index-out-of-range`, 0 files refused, and the nine top type-code row counts of M§Coverage (0 Void 6,320; 0x50 5,514; 0x70 5,450; 0x30 3,675; 0x21 3,182; 0x32 2,245; 0x03 1,853; 0x40 1,495; 0xF1 841). `resolved` count == row count.
- **E3 second method.** Every 10th file with rows (files with rows sorted by relative path, indexes 0, 10, 20, ...) plus `Actor Core.vi`: the multiset (heap, typeid, type code, typed-node tag) of the command equals pylabview's (`dthp.getHeapTD(value)`, `td.otype`, tag of the node holding the typeDesc child). M§Second method: 0 disagreements at all 31,962 rows; the file count and row count of the sample are reported by the test, not pinned (M's step-10 sample was 47 files, 2,997 rows).
- **E4 one typeDesc per node.** Over the E2 rows, no two typeDesc rows of one heap share `enclosing[-1].index` (M§Layout: 0 nodes with two).
- **E5 size.** `Add Actor.vi` BDHb (660 rows, M§Coverage), limit 1000, `--tag OF__typeDesc` used: compare only `heap_values.values.rows`, each list serialized with `json.dumps(..., separators=(",",":"))`; size with `--types` minus without is at most 660 x 160 = 105,600 bytes (review #1346 measured about 103,174 B with the tag, margin about 2,400 B; 62,078 B without it; the rows-only difference is at most the whole-page figure); rows equal pairwise after deleting `type`.

## Files

Closed list; nothing else changes (in particular `src/lvagent/typelist.py`, `heapread.py`, `typenames.py`, `tests/heap_support.py`, `benchmark/protocol.md`, `docs/research/0298-*`).

| file | change |
|---|---|
| `src/lvagent/heapvalues.py` | add `TYPES_LIMITS`, `attach_types`, keyword `types=False` on `values` (:161) and `read_heap_values` (:186), `new_values_result(command, path=None, types=False)` (:54) choosing the longer limits; `import typelist`, `typenames`; `collect` (:82) and `LIMITS` (:26) unchanged |
| `src/lvagent/cli.py` | `read-heap-values` parser (:487-503) gains `--types` (`store_true`); dispatch (:607-610) passes `types=args.types`; `_new_read_result` (:553) unchanged |
| `docs/product/cli.md` | new last section `## Reading slice 17: types on heap values` after `## Reading slice 16: type list` (:652) |
| `tests/test_read_type_list_cli.py` | **edit :222** to end the section at the next `\n## ` (`text[text.index(marker):].split("\n## ", 1)[0]`) and **rename :224** `test_the_section_exists_and_is_the_last_one` to `test_the_section_exists_once` (the body :225-226 stays); needed because slice 16's test asserts that its section is the last of `cli.md` |
| `tests/test_read_heap_types_cli.py` | new: U1-U11 |
| `tests/test_read_heap_types_refusals.py` | new: U12 |
| `tests/test_read_heap_types_cases.py` | new [env]: E1-E5 |
| `docs/research/0301-reading-slice17-spec.md`, `docs/research/0301-reading-slice17-measurements.md` | this spec and M, pinned by hash |

Existing tests checked and unchanged: `tests/test_read_heap_values_cli.py` :125-135 (`--help` asserts that listed flags and `all nine` are present, none of the absent flags; `--types` is not in that list), :292-301 (slice 12 section split at the next `\n## `), :44 and `test_read_heap_values_refusals.py` :31 (`limits == hs.VALUES_LIMITS`, true without the flag), `test_read_heap_values_cases.py` :135, :501 and `test_read_heap_values_cli.py` :71 (`list(row) == hs.VALUES_ROW_KEYS`, true without the flag), `tests/test_compare_heap_cli.py` :143, `test_read_heap_refs_cli.py` :130, `test_read_refs_cases.py` :350 (command lists, no options). Existing commands, fields, refusals and exit codes are unchanged except the option, row field, `heap_values.types` and `limits` text named above. Product commands import no pylabview (U10).

## Gaps

- No LabVIEW run: every `type` is pylabview's rule applied to bytes; agreement with pylabview (M§Second method, 31,962 of 31,962) is agreement of two parsers, not LabVIEW's semantics.
- A `type_label` is pylabview's `TD_FULL_TYPE` name, not a LabVIEW type name; `flags` and payloads are undecoded; the TypeID's meaning and what the typed node is for are not claimed. Rows of other kinds get no type.
- Not measured: `TypeList.row` cost per row (analytic bound only); the printed (indented) page size with `--types`; a file with typeDesc rows and no DTHP/VCTP (0 of 442 corpus files; synthetic tests only); the 13 files without rows: review #1346 measured that all 442 files have one VCTP and one DTHP that parse, and the 13 have count 0.
- M§Layout corrects the 0300 note: a ConstValue's type is the typeDesc of its own `dco` parent, not of a nested `ddo`. This slice does not pair a ConstValue with that sibling; a consumer pairs them by `enclosing[-1]`.
- Next candidate: (b) payload decoding of cluster, array and named descriptors (the first slice that reads descriptor payloads), with a smaller alternative of typing `OF__ConstValue` rows by their parent's typeDesc (M§Layout, 1,197 `bDConstDCO` nodes, each with a ConstValue after the typeDesc). Not slices: both heaps in one call, wire decoding (research task), G5 primitive names (needs a name source).
