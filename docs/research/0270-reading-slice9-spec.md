# 0270 — Reading slice 9: the diagram and front-panel heap tag tree (`BDHb`, `FPHb`)

Specification only (issue #1202, iteration 0270). No product code, test, benchmark or protocol file is changed. No LabVIEW was run: nothing here says what a tag, class, attribute or body means in LabVIEW, and every result of the command keeps `native.*` `unexecuted`/`unverified` and `overall_reading` `unverified`.

**Basis (pinned).** Reading slice 5 spec `docs/research/0259-reading-slice5-spec.md` sha256 `bce6e9a4eadf5c8876a32b32878af4622a18e4d486611f17394ce895838e79f3` (RSRC parse, bounds, paging, refusal table); reading slice 8 spec `docs/research/0266-reading-slice8-spec.md` (format); the study `docs/research/0258-reading-direction.md` sha256 `4c2a9ee7ea2af338630e0ed67a72a568ad2a0e1c61ad7be78b4eabdf6149449f` (:13,16: the goal tasks "explain a VI's computation" and "explain a diagram difference" need diagram content); the heap framing evidence `docs/research/poc/README.md` (:23 header grammar, :29 offset convention, :66-71 four fixtures). Upstream grammar: pylabview commit `5f20e23de6a386021eb955c825cc43d221f09ff1` (`docs/research/poc/LVheap-source.txt` sha256 `379d6645839ade727257387be4529c47dcd6481cb7cf177ae11e782ec996a7f0`, `LVmisc-source.txt` `738773b3356f0902bb83e94ba28f1da0d8b060cafc178b7c1eb046273cb9219a`, MIT). Corpus: Actor Framework commit `371c631c16155d88f02be11a953e4964d7452fd8`, pylavi commit `35d2a0318f71dcb87bb9c431dc00700ee6b9fb75` (`@environment/readiness.json`) and the nine `docs/research/poc/pair/fixtures/*.vi`. Measurement files (session artifacts, not in git): `framing-0270.json` sha256 `0c11f98b89345cd5e54289186156bbf1df6e61d84e475065ec87bb0b50263eb0` (per file and heap), `names-0270.json` sha256 `ee657b460d8c7f8203a6dfbeed8b0dfec0c154cc8898cae95204635500d85546`.

## Scope

**Problem.** Slices 1-8 read XML, the RSRC container, the declared save versions and clear-text names. No slice reads diagram or front-panel content, which the goal tasks need (study :13,16). `docs/research/poc/` framed the heap of four pylavi fixtures (162/23/23/165 entries). This slice measured that framing on the whole prepared corpus against a second method and specifies a product command for it.

**Decision (the acceptance's gate, measured).** Framing succeeds and agrees with the upstream reader on **902 of 902** heaps (451 files × `BDHb`, `FPHb`), far above the half threshold; 0 heaps stop. An interface is therefore specified.

**In scope.** One read-only command, `read-heap-tree FILE --heap {BDHb,FPHb} --expect-sha256 HEX [--offset N] [--limit N]`, for `.vi`, `.vim`, `.ctl`. It decompresses the selected heap block, frames every entry (offset, end, scope, tag id, attributes, raw body bytes and span), checks that the open/close structure balances, and returns a page of entries with labels for tag and class ids taken from the pinned pylabview source and labelled as such.

**Out of scope.** Interpreting any body or attribute (numbers, strings, rectangles, UIDs, `primIndex`, wire tables, compound bodies stay raw bytes); resolving `uid`/reference attributes to objects; a diff of two heaps (`read-heap-tree` is read twice by the caller); `BDHc`, `FPHc` and every other heap-like block; writing or editing a VI (`docs/research/poc/edit-readiness.md`); zip/`.llb` member mode; other RSRC extensions; any claim about LabVIEW behaviour.

**What the measurements say (details in `## Measurements`).**
- 451 files (415 Actor Framework, 27 pylavi, 9 owner fixtures; 0 duplicate sha256) → 902 heaps → 1,137,130 entries (639,958 `BDHb`, 497,172 `FPHb`). All frame and balance; 0 stops. The upstream attribute/body reader (`LVheap.HeapNode.parseRSRCData`, AST-extracted, semantic callback stubbed) gives the same end offset, attribute map and body for **1,137,130 of 1,137,130** entries.
- A supplementary 208 `.vi/.ctl/.vim` members of the checkout's zip files (LVSR 13.0, 14.0, 15.0, 16.0, 20.0): 416/416 heaps frame and agree. The 451-file corpus is LVSR 20.0-26.0 only; 13.0-16.0 comes from the members.
- Extended (6-byte) tag ids occur in **0** corpus entries; reserved scope 3 and `sizeSpec` 5 in **0**. These paths and every refusal below are measured only on synthetic mutations (`## Measurements`, "Refusal controls").
- Names: a lookup written against a table generated from the pinned source agrees with the upstream resolver `tagIdToEnum` on 1,137,130/1,137,130 entries (340 unrecognized, kept numeric). The **research label sidecar** `docs/research/poc/heap-labels.json` does **not**: it disagrees on 2,057 entries (two defects, below), so it must not become the product table.

## Interface

CLI form unchanged: `PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout (`json.dumps(result, indent=2)`), `--help` the only non-JSON output.

```
lvagent read-heap-tree FILE --heap {BDHb,FPHb} --expect-sha256 HEX [--offset N] [--limit N]
```

`--heap` is required, exact (`BDHb` or `FPHb`; any other value, including `bdhb` and `BDHc`, is `usage`). `--offset` (integer ≥ 0, default 0) and `--limit` (integer 1..1000, default 200) page the **entry list only**; every other field is always complete. No `--case`, `--locator`, `--under`, `--member-*` option (each `usage`, exit 1). The file is opened for reading only, read once into memory, never written, no temporary file, no network; the command never imports pylavi, pylabview or `inspect_vi.py`; names come from a table inside `src/lvagent/` (below).

### Check order (first failing check decides)

1. argument parsing: `usage` (1).
2. `os.lstat`: not a regular file (symlinks refused): `path-not-regular-file` (1).
3. `st_size` > 16 MiB: `file-too-large` (2), before any read (slice 5).
4. read the bytes; compute `sha256` and `size`.
5. family: `family.detect_rsrc_read` (slice 5, unchanged); not supported: `unsupported-family` (3).
6. `sha256` differs from `--expect-sha256` (case-insensitive): `original-hash` (2).
7. container parse: the `rsrc-*` reasons of slice 5 (`rsrcread.parse`), in slice 5's order.
8. block selection: no block of the type `--heap`: `heap-block-missing`; more than one: `heap-block-ambiguous`.
9. block payload: under 6 bytes, or zlib failure, or size mismatch: `heap-decompression`; declared size above the bound: `heap-too-large` (checked **before** any decompression).
10. framing, one pass over the decompressed bytes, first failing entry decides: `heap-length-prefix`, `heap-reserved-scope`, `heap-sizespec-5`, `heap-truncated`, `heap-unbalanced`, `heap-entry-limit` (rows of `## Refusals`).
11. the page is built from the already framed entries; it cannot fail.

### Result object

Slice 1's 16 fields plus one field, **`heap`** (17 fields), `null` unless `status` is `read`; the implementation follows the mechanism slices 5-8 use for their extra key (`xmlread.new_result` flags, `refindex.py`). `values` `[]`, `case` `null`, `version_declaration` as slice 5, `native.*` slice 1's seven keys (`unexecuted`; `save_version` `unverified`), `overall_reading` `unverified`, `gap` `null` on success, `limits` = "No LabVIEW was run. The tree lists framed heap entries: offsets, tag ids, attributes and raw body bytes. Names are labels taken from pylabview 5f20e23d, not verified LabVIEW names. No tag, class, attribute or body is interpreted: no primitive, wire, type or behaviour is claimed, and a body is not decoded." (V-tests assert the words `raw body bytes`, `not verified LabVIEW names`, `no primitive`).

`heap` has the keys, in this order:

- **`selected`**: `"BDHb"` or `"FPHb"`.
- **`block`**: `{"type", "id", "offset", "length"}`: the RSRC block (slice 5 `blocks` fields; `offset` is the file offset of the first payload byte after the 4-byte length word).
- **`save_versions`**: slice 5's object (`declarations`, `distinct_raw_hex`, `note`), unchanged, so a reader sees the declarations next to the tree. No field names one as "the" save version.
- **`compression`**: `{"algorithm": "zlib", "declared_size": N, "compressed_length": N}`: the first big-endian UInt32 of the payload, and `block.length − 4`.
- **`framing`**: `heap_bytes` (decompressed size, including the inner 4-byte length prefix), `heap_sha256`, `entries` (total), `end_offset` (equal to `heap_bytes` when complete), `max_depth`, `attribute_pairs`, `extended_tag_entries`, `size_spec_counts` (object `"0"`…`"7"` → count, only non-zero), `balanced` (always `true` in a `read` result), `offset_convention`: `"decimal positions in the decompressed heap including its 4-byte length prefix; first entry at 4"` (`docs/research/poc/README.md:29`).
- **`names`**: `{"source": "pylabview 5f20e23d", "source_file": "LVheap.py", "source_sha256": "379d6645…a7f0", "unnamed_entries": N, "note": "labels as defined in the pinned source; unnamed tags keep a numeric id and name null; not verified LabVIEW names"}`.
- **`entries`**: the paged list with slice 3/5 paging keys: `total_entries`, `offset`, `limit`, `returned`, `next_offset` (`null` after the last page), `value_limit` (128), `preview_length` (40), `entries`.

An **entry** (keys in this order):

| Key | Meaning |
|---|---|
| `index` | 0-based entry number in heap order |
| `offset`, `end` | heap offsets of the first byte of the 2-byte header and one past the last byte of the entry |
| `depth` | number of open entries enclosing it; an `open` and its `close` have the same `depth` |
| `scope` | `open` (0), `leaf` (1), `close` (2) (`NODE_SCOPE`: TagOpen, TagLeaf, TagClose) |
| `tag` | signed tag id: raw 10-bit field − 31, or the signed UInt32 after the header when the raw field is 1023 |
| `tag_form` | `compact` or `extended` |
| `name`, `name_source` | identifier as written in the pinned source (`OF__root`, `SL__rootObject`) and `"pylabview 5f20e23d"`; both `null` when the tag is unnamed in the context |
| `size_spec` | 0..7 as stored (5 never appears: it is a refusal) |
| `attributes` | list in stored order (repeated ids are kept; the upstream reader keeps only the last): `{"id", "value", "name", "value_name"}`; `name` non-null for ids −2..−7 (`SL_SYSTEM_ATTRIB_TAGS`); `value_name` non-null only for id −2 (class), a class identifier of the pinned source, else `null`; `value` is the signed integer as stored |
| `inline_bool` | `false` when `size_spec` is 0, `true` when 7, else `null` (the upstream reader sets content `False`/`True`) |
| `body` | `null` when `size_spec` is 0 or 7; otherwise `{"offset", "length", "hex"}`: lowercase hex of all body bytes when `length ≤ 128`; when `length > 128`: `hex` `null`, plus `preview_hex` (first 40 bytes) and `sha256` of the body |

Bodies are **raw bytes**: no integer, string, rectangle or UID decode, no semantic field. A compound entry (`open`) has no body of its own; its children are the following entries up to the `close` with the same tag, which the page shows as ordinary entries (no nested JSON).

### Heap selection

`--heap BDHb` selects the block diagram heap, `--heap FPHb` the front panel heap. One heap per call. The block of that type must be unique: measured 1 block, id 0, in 451/451 files for each type. Reading `BDHb` says nothing about `FPHb` and the reverse; compiled-code and other blocks are not read.

### Name labelling (decision, measured)

`name` is the identifier of the pinned source, unchanged (`OF__root`, not `root`), so that a reviewer can grep `LVheap-source.txt`. It is **a label from a parser's source, not a LabVIEW fact** (gap G1). Lookup, equal to the upstream `tagIdToEnum` (:2658-2679) and `classIdToEnum` (:2731-2743) **except** two documented differences (G10): upstream's class walk (`parentTopClassEn`, `LVheap-source.txt:2640-2656`) stops after 128 parent levels (this lookup has no limit; the corpus maximum depth is 36, so 0 entries differ); and for a repeated attribute −2 on one entry the class value is the **last** pair, as upstream's dict keeps it (0 repeated ids in the corpus):

1. a tag id in `SL_SYSTEM_TAGS` (−3..−7) → that name;
2. else the **class context**: the value of attribute −2 on the nearest enclosing `open` entry that has one (an entry's own −2 applies to its descendants only), default `SL__oHExt` (126) at top level; the class kind is `SL_MULTI_DIM_CLASS_TAGS` only when the entry carrying the −2 attribute has tag `OF__baseListboxItemStrings` (493) **and** the value is in `SL_MULTI_DIM_CLASS_TAGS`, else `SL_CLASS_TAGS`;
3. `CLASS_EN_TO_TAG_LIST_MAPPING[(kind, class value)]` names a tag list; if the tag id is in it → that name;
4. else `OBJ_FIELD_TAGS` → the **first-defined** name of that value;
5. else unnamed (`name` `null`; upstream's own fallback `OF__Tag%04X` is not used: the id stays numeric).

A `close` entry takes the name of its `open`. The table (system 5, fields 615 distinct values, classes 373 + 1 multi-dim, 32 tag lists, 33 mapping rows, ≈ 32 KB as JSON) is generated from the pinned source by test-side code (`## Files`) and stored in `src/lvagent/heapnames.py` with the source sha256 in its header; a test regenerates it and fails on any difference.

**Two defects of the research sidecar `heap-labels.json`, measured** (it must not be reused): (1) it keys the class map by integer value, so `SL__fontRun` (0) and `SL__multiDimArray` (0, a different enum) collapse into one key `0` (32 rows in the sidecar, 33 in the source): 2,041 entries are mislabelled (`bgColor` for `fontid` 1,528, `bary` for `fontofst` 381, `bindings` for `fontcolor` 132); (2) tag 430 has two names in `OBJ_FIELD_TAGS` (`OF__tagDLLPath`, `OF__recursiveFunc`, an enum alias); the sidecar keeps the last, the source's canonical name is the first: 16 entries. Total 2,057 of 1,137,130 entries; with the table of this spec, 0.

### Bounds and cost (measured; `## Measurements`, "Bounds")

| Bound | Value | Measured maximum | Behaviour |
|---|---:|---:|---|
| file size | 16 MiB (slice 5) | 73,239 bytes (slice 5) | `file-too-large` |
| declared decompressed heap | 16 MiB (16,777,216) | 77,872 (`BDHb`), 27,009 (`FPHb`) | `heap-too-large`, before decompression; decompression is capped at declared + 1 bytes |
| entries | 2,000,000 | 14,591 (`BDHb`), 5,334 (`FPHb`) | `heap-entry-limit` |
| entries returned | `--limit` ≤ 1000 | | |
| nesting | none (iterative; depth ≤ entries) | 36 | |

Memory is O(page + depth): the framing pass keeps the stack of open tags and class values and builds dictionaries only for entries inside `[offset, offset + limit)`. Time: one framing pass, 1.3-1.6 s per million entries in the prototype (which builds every entry); the whole corpus (902 heaps) frames in 3.1 s, the slowest heap 0.043 s. At the entry bound the cost is extrapolated (not measured) at about 3 s. Output size (`json.dumps(indent=2)`, entry fields as above **without** the `name`, `name_source`, `value_name` fields): page of 200 median 69,277 bytes, maximum 70,483 (902 pages); page of 1000 median 342,878, maximum 351,315. **With** the name fields (measured in #1208 with the pinned upstream resolver, any window position, 884 corpus heaps): page of 200 median 97,814, worst 105,231 (`Add Actor.vi` `BDHb`, offset 2427); page of 1000 median 482,438, worst 515,500 (`Actor Registry.vi` `BDHb`, offset 2646), numbers for the entries-only document. The envelope (the other 16 slice-1 fields, `save_versions`, `block`, `compression`, `framing`, `names`, paging keys) is allowed 5,000 bytes (slice 5's non-payload fields measure 1,194 plus 1,003 for `save_versions`; the heap-only objects are not built here). Worst page plus allowance: 110,231 and 520,500. H9 bounds: **150,000** bytes for a default page (headroom 39,769, 36 %) and **650,000** bytes for `--limit 1000` (headroom 129,500, 25 %). The earlier "names add under 100 bytes per entry" was not measured and is withdrawn: names raise the worst 1000-entry page from 351,315 to 515,500.

## Refusals

Slice 1-5 reasons and exit codes are reused where they fit; every refusal creates no file and has `heap: null`. There are **10 new reasons**, all `heap-*` (bold in the table: `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `heap-length-prefix`, `heap-reserved-scope`, `heap-sizespec-5`, `heap-truncated`, `heap-unbalanced`, `heap-entry-limit`). New reasons are not in `ERROR_REASONS` or `UNSUPPORTED_REASONS`, so they exit 2 by the default rule (slice 5). Messages carry the reason class, the heap type and, where it exists, the heap offset of the failing entry (`entry_offset`).

| Reason | Exit | Byte-level trigger (measured by synthetic mutation) |
|---|---:|---|
| `usage`, `internal` | 1 | slice 5 meaning; `usage` also for a missing or invalid `--heap`, `--case`, `--locator`, `--under`, `--member-*`, missing `--expect-sha256`, a bad hash form, bad paging |
| `path-not-regular-file` | 1 | slice 5 |
| `unsupported-family` | 3 | slice 5 (`detect_rsrc_read`) |
| `original-hash`, `file-too-large`, `rsrc-*` | 2 | slice 5 |
| **`heap-block-missing`** | 2 | no block of the selected type (0 of 902 in the corpus) |
| **`heap-block-ambiguous`** | 2 | two or more blocks of the selected type (0 of 902) |
| **`heap-decompression`** | 2 | payload under 6 bytes; declared size < 4; zlib error (one corrupted byte); stream incomplete (truncated), or bytes after the zlib stream end (one appended byte); decompressed length ≠ declared (declared ±1) |
| **`heap-too-large`** | 2 | declared size > 16,777,216 (checked before zlib runs) |
| **`heap-length-prefix`** | 2 | inner UInt32 at heap offset 0 ≠ `heap_bytes − 4`. A heap under 4 bytes never reaches this check: declared size < 4 is `heap-decompression` above (the appendix's `n < 4` guard is a prototype's defence) |
| **`heap-reserved-scope`** | 2 | header bits 11-10 = 3 (entry at offset 4: `entry_offset` 4, 0 entries framed) |
| **`heap-sizespec-5`** | 2 | header bits 15-13 = 5 (the upstream reader warns and continues with an empty body; the refusal is a product decision because later offsets would be a guess) |
| **`heap-truncated`** | 2 | a header, extended tag id, attribute count/pair, body length or body runs past the end; or the attribute count exceeds `(remaining bytes) // 3` (each pair needs ≥ 3 bytes) |
| **`heap-unbalanced`** | 2 | a `close` with no open entry, a `close` whose tag differs from the innermost open tag (`entry_offset` = the offset of that `close`), or open entries left at the end (**unclosed**: `entry_offset` = `heap_bytes`, the offset where the stream ended, one past the last framed entry; the message names the innermost open entry's offset and tag; measured: `add-normal.vi` `BDHb` without its last `close` → 855, open entry at 4, tag −7) |
| **`heap-entry-limit`** | 2 | more than 2,000,000 entries |

First failing entry decides; scope is checked before `sizeSpec` (as the prototype and `inspect_vi.py` do). No refusal for: an unusual save version, an unrecognized tag or class id, a repeated attribute id (kept), an extended tag id, `size_spec` 6 with length 0, trailing container bytes, or `BDHb` and `FPHb` having different entry counts.

## Tests

Run with `python3 -B -m unittest discover -s tests` from the repository root, stdlib only, no network. **[env]** tests need the prepared cache and call `self.skipTest(...)` **as a whole** when `LABVIEW_ENVIRONMENT` is unset or a pinned artifact hash differs from its case (never per subtest, never a partial total). **[fix]** tests use only in-repo files and synthetic bytes and never skip. Expected values come from `## Measurements` and from a test-side second method (the upstream function extracted by AST as in `docs/research/poc/verify_poc.py`, or `struct` unpacking written in the test), never from the command's output. pylavi/pylabview are not imported by `src/`; tests extract functions from `docs/research/poc/LVheap-source.txt` and `LVmisc-source.txt` after checking their sha256 against `source-provenance.json`.

| # | Test | Asserts | Exact expected |
|---|---|---|---|
| H1 | **[fix]** owner fixtures, both heaps (`test_read_heap_cases.py`) | status `read`, exit 0, `framing.entries`, `heap_bytes`, `end_offset`, `heap_sha256`, `balanced`, `max_depth`, `attribute_pairs`, `extended_tag_entries` for the 9 files × 2 heaps; file sha256 from `pins.json` | table "Owner fixtures" in `## Measurements` (entries, bytes, heap sha256 and the `attribute_pairs` column); `extended_tag_entries` 0; `block.id` 0 |
| H2 | **[env]** four pylavi fixtures (same) | `add.vi`, `empty.vi`, `empty_separate_code.vi`, `add_breakpoints.vi` | `BDHb` entries 162/23/23/165, `end_offset` = `heap_bytes` 842/128/128/854, `compressed_length` 473/116/116/474, `declared_size` equal to `heap_bytes`; `FPHb` entries 542/103/103/542, bytes 2768/534/534/2768; `heap_sha256` as the table; the first entry of `add.vi` `BDHb`: `offset` 4, `end` 13, `scope` `open`, `tag` −7, `name` `SL__rootObject` |
| H3 | **[env]** corpus agreement with the upstream reader (same) | for every `.vi/.ctl/.vim` under `actor-framework/` and `pylavi/` (sorted walk, `.git` skipped) and the 9 fixtures, both heaps: the command's entries (all pages, `--limit 1000`) equal the test-side upstream reader driven entry by entry (the test decodes each 2-byte entry header, the extended tag id and `hasAttrList`/`sizeSpec` with its **own** `struct` code, starts `parseRSRCData` after that header and continues from upstream's own end offset; it never takes a header field, start or end offset from the command or from a framer): end offset, attribute map (compared as dict), body bytes (`inline_bool` for sizeSpec 0/7) | files 451, heaps 902, entries 1,137,130 (639,958 + 497,172), attribute pairs 284,352 + 147,698, agree 902/902 and 1,137,130/1,137,130, refused 0; `size_spec_counts` sums: `BDHb` 0: 342,924, 1: 93,976, 2: 77,461, 3: 35,539, 4: 36,915, 6: 53,028, 7: 115; `FPHb` 0: 214,760, 1: 84,501, 2: 71,801, 3: 11,888, 4: 70,293, 6: 43,800, 7: 129; `extended_tag_entries` 0; repeated attribute ids 0; bodies with ≥ 1 byte 579,202, over 40 bytes 2,991, over 128 bytes 2,259; per-LVSR table of `## Measurements` |
| H3b | **[env]** members (same; its own method, so H3 never skips) | the 208 `.vi/.ctl/.vim` members of the zip files of the checkout (`.vip`, `.zip`; read with `zipfile`, written to a test temp directory) | 208 files, 416 heaps, 416/416 framed and agree; LVSR `13008000` 8, `14008000` 41, `15006000` 12, `15008000` 4, `16008000` 1, `20008000` 142 |
| H4 | **[fix]** refusal controls at the heap level (`test_read_heap_refusals.py`) | `tests/heap_support.py` rebuilds `add-normal.vi` with a replaced `BDHb` payload (`rsrc_support` builder, zlib level default) so every mutation reaches the command through a valid container; a **valid control** (unchanged heap) reads | each mutation → reason, exit 2, `status` `refused`, `heap` `null`, `entry_offset` in the message: scope 3 on entry 0 → `heap-reserved-scope` at 4; sizeSpec 5 on entry 0 → `heap-sizespec-5` at 4; last byte removed with the prefix corrected → `heap-truncated` at 855 (162 entries framed); prefix not corrected → `heap-length-prefix` at 0; last byte (close tag low byte) +1 → `heap-unbalanced` (close-mismatch) at 855; last entry (the final `close`) removed with prefix corrected → `heap-unbalanced` (unclosed) at 855 (= `heap_bytes`; the message names the open entry at 4); a close inserted first → `heap-unbalanced` at 4; a synthetic one-entry heap whose attribute count byte is 200 with no data → `heap-truncated` at 4; one zlib byte flipped, a zlib stream cut by 3 bytes, one trailing byte, declared size ±1 → `heap-decompression`; declared size 16,777,217 → `heap-too-large` with `zlib.decompressobj` patched to fail the test if called; `FPHb` selection of the same file reads; a file with the `BDHb` block removed → `heap-block-missing`; two `BDHb` blocks (ids 0 and 1) with **disjoint** payloads → `heap-block-ambiguous` (two blocks that share payload bytes are refused earlier as `rsrc-block-overlap`, `rsrcread.py:96-100`, so the builder gives each block its own bytes) |
| H4b | **[fix]** accepted oddities (same) | extended tag id 1000 as a leaf entry reads with `tag_form` `extended`, `tag` 1000, `offset` 4, `end` 10, `name` `null`; two attribute pairs with the same id 5 both appear in `attributes`; a `size_spec` 6 body of length 0 has `inline_bool` `null` and `body` `{"offset", "length": 0, "hex": ""}`; entry-limit: a heap of an open, 1,999,998 two-byte leaf entries and a close (2,000,000 entries) reads (`returned` ≤ page), 2,000,001 entries → `heap-entry-limit` | as listed |
| H5 | **[fix]** names (`test_read_heap_names.py`) | `tests/heapnames_gen.py` builds the table from the pinned source (stubbed imports, as `names.py` of the measurement) and the test compares it with `src/lvagent/heapnames.py` (table equality and the sha256 header); lookup controls on synthetic heaps | system 5, fields 615, classes 373, multi-dim classes 1, tag lists 32, mapping rows 33; tag 9 under class 0 (`SL__fontRun`) → `OF__fontid`, tag 9 with no class → `OF__bgColor`; tag 430 → `OF__tagDLLPath` (never `OF__recursiveFunc`); an entry with tag 493 and attribute −2 value 0 → children tag 0 → `OF__multiDimArraySizes`, while another tag with −2 value 0 → children tag 1 → `OF__flags` under `SL__fontRun`; tag 9 under a class-0 carrier that is the 128th / 129th enclosing open entry → `OF__fontid` / `OF__fontid` (upstream: `OF__fontid` / `OF__bgColor`, G10); two attribute −2 pairs (0 then 914) on one open entry → its children follow class 914, the last pair as upstream's dict does (tag 1 → `OF__activeDiag`, not `OF__flags`; tag 9 → `OF__bgColor`, not `OF__fontid`), both pairs listed in `attributes`; tag 0 under class 914 → `name` `null`; a `close` has its open's name; attribute −2 `name` `SL__class`, `value_name` the class identifier |
| H6 | **[env]** names against the upstream resolver (`test_read_heap_cases.py`) | every entry of the corpus (as H3) compared with the test-side upstream `tagIdToEnum`/`tagEnToName` (pinned source exec'd with stubbed imports, parent chain built from the entries) | 1,137,130 compared, 0 mismatches, `name` `null` in 340 entries (all `BDHb`, 32 files; tag 0 in 32 files, tag 627 in 4 files), 0 in `FPHb`; the research sidecar differs from upstream on 2,057 entries (1,530 `BDHb`, 527 `FPHb`), recorded in the test as a comment, not asserted |
| H7 | **[fix]** paging (`test_read_heap_cases.py`) | `add-normal.vi` `FPHb` (551 entries): pages 200, 200, 151 with `next_offset` 200, 400, `null`; concatenation equals `--limit 1000`; `--offset 551` and `--offset 9999` give `returned` 0, `next_offset` `null`, exit 0; `framing`, `block`, `save_versions`, `names` identical on every page; the same on `BDHb` (163 entries, one page); an entry whose body is 129 bytes has `hex` `null`, `preview_hex` 80 hex digits and `sha256`, 128 bytes has full `hex` | as listed |
| H8 | **[fix]** pair comparison on read output (same) | `add-normal.vi` vs `subtract-normal.vi`, `BDHb`, compared positionally by the test from the two outputs (a measurement of the reader, not an alignment algorithm) | both 163 entries, all `offset`/`end` equal; 21 entries differ: 11 differ only in attribute id −3 (indexes 4, 7, 8, 21, 23, 30, 32, 123, 128, 138, 147), 10 only in body (indexes 13, 26, 36, 44, 45, 58, 79, 141, 150, 159); index 13: `offset` 92, `tag` 202, `name` `OF__primIndex`, body `67` vs `68`; tags of the 10 body entries 202 ×4, 203, 14 ×2, 456 ×2, 45; `FPHb` of the two files identical (551 entries, 0 differences, same `heap_sha256`); `add-normal.vi` and `add-separate.vi` `BDHb` identical (same `heap_sha256`), their `FPHb` differ (551 vs 550 entries). The test asserts no meaning of any of these |
| H9 | **[fix]** envelope and no native claim (`test_read_heap_cli.py`) | in every result of H1-H8: field set `FIELDS \| {"heap"}` (17), `values` `[]`, `case` `null`, `native.*` `unexecuted` and `save_version` `unverified`, `overall_reading` `unverified`; `limits` has the three words; no key of `heap` named `save_version`, `selected_version`, `meaning`, `type`, `primitive`, `wire`; `names.source` `pylabview 5f20e23d`; no entry has a numeric `name`; output sizes: default page of any fixture and of the largest corpus heap (**[env]**, `Add Actor.vi` `BDHb`, 14,591 entries) under 150,000 bytes, a `--limit 1000` page under 650,000 bytes (bounds from `## Measurements`, "Bounds"; **[env]**: the worst corpus pages, `Add Actor.vi` `BDHb` offset 2427 with `--offset 2427` and the default limit, `Actor Registry.vi` `BDHb` offset 2646 with `--limit 1000`, are among the pages checked) | as listed |
| H10 | **[fix]** read-only, no temp file, no foreign import (same) | sha256 of `FILE`, a sentinel, and the listings of the workspace and `docs/research/poc/pair/fixtures/` unchanged after every command; the command runs inside `tests/rsrc_support.py` `empty_tmpdir()` (:529-546: it resets the `tempfile.tempdir` cache and asserts the directory stays empty) or in a subprocess with `TMPDIR` set to an empty test directory that stays empty; setting `TMPDIR` alone in-process checks nothing (#1168 f2, slice 7 M11); an AST scan of `src/lvagent/` finds no `pylavi`, `pylabview` or `inspect_vi` import in any file, `zlib` imported only by `heapread.py` and the existing `xmlmember.py` (:14, used at :108; unchanged by this slice), so not by `heapnames.py`, and no `compress`/`write` call in `heapread.py` or `heapnames.py` | each path |
| H11 | **[fix]** `usage` (`test_read_heap_cli.py`; compare slice 5 V14) | base `read-heap-tree <fixture> --heap BDHb --expect-sha256 <hash>` plus one extra at a time: `--case X`, `--locator L`, `--under /P`, `--member-index 0`, `--limit 0`, `--limit 1001`, `--limit x`, `--offset -1`, `--bogus`; without `--heap`; `--heap bdhb`, `--heap BDHc`, `--heap ""`; without `--expect-sha256`; bad hash forms; `FILE` removed; `--heap BDHb` with a **missing** `FILE` is `path-not-regular-file`, `--case X` with a missing `FILE` is `usage` | exit 1, `usage`, 17 fields, `heap` `null`, `FILE` not opened (as slice 5 V14); upper-case hex hash is **not** usage |
| H12 | **[fix]** check order (same) | wrong hash on a truncated `.vi` is `original-hash`, right hash `rsrc-truncated`; a `.lvproj` and a `.vit` give `unsupported-family` (3); its `gap` text is slice 5's (`family.py:94-105`), which names `read-rsrc-inventory`, not `read-heap-tree` (as for `rsrccompare`), and is asserted unchanged; a symlink to a valid file `path-not-regular-file` (1); 16,777,217 bytes with a wrong hash `file-too-large`; a container refusal (`rsrc-bad-magic`) comes before `heap-block-missing`; `heap-block-missing` before `heap-decompression` | as listed |
| H13 | **[fix]** earlier slices unchanged | slice 1-8 commands keep their field sets and the full pre-existing suite passes unchanged | 0 failures, 0 new skips |
| H14 | **[fix]** docs | `docs/product/cli.md` has a "reading slice 9" section naming the command, every new reason, this spec file and its sha256, the offset convention and the `limits` words; `--help` names `read-heap-tree` and its options | present |
| R10 | **[fix]** carried correction (`tests/test_read_refs_refusals.py`, subtest) | a manifest with two `"files"` keys, and a manifest entry with a repeated `"path"` or `"sha256"` key, is refused `manifest-invalid` | exit 2, `reason` `manifest-invalid` for each (see `## Carried corrections`) |

H1-H3b show only that the command reproduces what the upstream grammar says about framing and that the tree balances; H5/H6 show only that the names are the pinned source's names. Neither shows what a tag, class, attribute or body means in LabVIEW.

## Measurements

All numbers below are from `.session/m/frame.py`, `neg.py`, `names.py`, `bench.py`, `diff.py` of this session (prototype outside the repository; `framing-0270.json`, `names-0270.json`). The prototype imports `lvagent.rsrcread.parse` read-only for the container and decompresses with `zlib.decompressobj` capped at declared + 1 bytes.

### Method

1. **Own framing** (appendix): iterative, offset-based, written for this session; independent of `inspect_vi.py`'s `parse_heap` code, same header grammar (`docs/research/poc/README.md:23`, `LVheap.py:1599-1610`).
2. **Second method**: `LVheap.HeapNode.parseRSRCData` (:1489-1538) and `LVmisc.readVariableSizeField{U124,S124,S24}` extracted by AST from the pinned source (hashes checked as `verify_poc.py` does), semantic callback stubbed. For each prototype entry the upstream reader is started at the byte after the header and must end at the prototype's `end` (as run, the header fields and entry starts came from the prototype, so this comparison covers attributes, bodies and end offsets only; the product test H3 decodes headers itself and continues from upstream's end offsets, and #1205's independent framer agreed on 902/902 heaps), return the same attribute dict and the same content (`False`/`True` for sizeSpec 0/7, `None` for an empty sizeSpec 6, else bytes). `eprint` calls are recorded: 0 in the corpus.
3. **Name second method**: the whole pinned `LVheap.py` executed with stubbed `pylabview.*` imports; `tagIdToEnum`, `classIdToEnum`, `attributeValueIntToIntOrEn`, `tagEnToName` called with a parent chain built from the entries.

Not covered by a second method: the 2-byte header grammar, the extended-tag rule and the open/close balance — the pinned snapshot has no heap loop (it lives in `LVblock`, not pinned), only the node writer `updateData` (:1566-1610) and the field reader. Header and balance are checked against `updateData` by reading and by the four-fixture evidence of `poc/README.md`, not by running upstream code (gap G5).

### Framing coverage by save version (`LVSR`) and heap

`LVSR` is the first `LVSR` block (exactly one per file in 451/451); no other version field is used. Both heaps have the same counts per row; columns are per heap. "Mismatched" = a file with at least one entry where the upstream reader differs; "stopped" = refused by the framing/decompression rules; the four stop classes are reserved scope 3 / sizeSpec 5 / decompression / other.

| `LVSR` (decoded) | Files | `BDHb` framed | `BDHb` mismatched | `BDHb` stopped (scope 3 / sizeSpec 5 / decompression / other) | `FPHb` framed | `FPHb` mismatched | `FPHb` stopped |
|---|---:|---:|---:|---|---:|---:|---|
| `20008000` (20.0.0f0) | 395 | 395 | 0 | 0 / 0 / 0 / 0 | 395 | 0 | 0 / 0 / 0 / 0 |
| `21000000` (21.0.0 phase 0) | 1 | 1 | 0 | 0 / 0 / 0 / 0 | 1 | 0 | 0 / 0 / 0 / 0 |
| `21002000` (21.0.0d0) | 1 | 1 | 0 | 0 / 0 / 0 / 0 | 1 | 0 | 0 / 0 / 0 / 0 |
| `21004000` (21.0.0a0) | 1 | 1 | 0 | 0 / 0 / 0 / 0 | 1 | 0 | 0 / 0 / 0 / 0 |
| `21006000` (21.0.0b0) | 1 | 1 | 0 | 0 / 0 / 0 / 0 | 1 | 0 | 0 / 0 / 0 / 0 |
| `21008000` (21.0.0f0) | 31 | 31 | 0 | 0 / 0 / 0 / 0 | 31 | 0 | 0 / 0 / 0 / 0 |
| `23008000` (23.0.0f0) | 5 | 5 | 0 | 0 / 0 / 0 / 0 | 5 | 0 | 0 / 0 / 0 / 0 |
| `24008000` (24.0.0f0) | 2 | 2 | 0 | 0 / 0 / 0 / 0 | 2 | 0 | 0 / 0 / 0 / 0 |
| `26008000` (26.0.0f0) | 14 | 14 | 0 | 0 / 0 / 0 / 0 | 14 | 0 | 0 / 0 / 0 / 0 |
| **total** | **451** | **451** | **0** | **0** | **451** | **0** | **0** |
| members (supplementary): `13008000` 8, `14008000` 41, `15006000` 12, `15008000` 4, `16008000` 1, `20008000` 142 | 208 | 208 | 0 | 0 | 208 | 0 | 0 |

The 451 files: 415 Actor Framework (405 `.vi`, 9 `.ctl`, 1 `.vim`), 27 pylavi `.vi`, 9 owner fixtures (4 of the pylavi files are the fixtures of `poc/README.md`; the 9 owner files are the nine of `poc/pair/fixtures/`; no file occurs twice by sha256). The numbering in the slice 5 spec (415 + 27 + 9) is the same set.

### Corpus statistics (902 heaps)

| | `BDHb` | `FPHb` |
|---|---:|---:|
| entries (sum) | 639,958 | 497,172 |
| entries per heap min / median / p95 / max | 20 / 642 / 4,853 / 14,591 | 102 / 1,205 / 2,049 / 5,334 |
| decompressed bytes min / median / p95 / max | 114 / 3,551 / 26,079 / 77,872 | 528 / 7,683 / 12,652 / 27,009 |
| compressed bytes (payload − 4) max | 24,928 | 7,689 |
| max depth max | 36 | 25 |
| attribute pairs (sum); attribute ids seen | 284,352; −2, −3, −5, −6 | 147,698; −2, −3, −5, −6 |
| largest body | 22,168 bytes | 1,723 bytes |
| extended tag entries, repeated attribute ids | 0, 0 | 0, 0 |
| unnamed entries by the table | 340 (32 files) | 0 |
| framing seconds: median / max / sum | 0.0017 / 0.0431 / 1.81 | 0.0032 / 0.0158 / 1.33 |

Attribute pairs over both heaps by id: −2 (`SL__class`) 199,202, −3 (`SL__uid`) 182,818, −5 (`SL__elements`) 49,228, −6 (`SL__index`) 802 (432,050 = 284,352 + 147,698); only these four ids occur in the corpus. Every file has exactly one `BDHb` and one `FPHb` block, id 0.

### Owner fixtures (`poc/pair/fixtures/`, pins in `pins.json`)

| File | `BDHb` entries / bytes | `BDHb` heap sha256 | `FPHb` entries / bytes | `FPHb` heap sha256 | `attribute_pairs` `BDHb` / `FPHb` |
|---|---|---|---|---|---|
| `add-normal.vi` | 163 / 857 | `8fa30b0cdcf821a492b97f27ce3ae331e7aa9d8e099f98839b80dd8d7d7e9a1a` | 551 / 2746 | `502591749f6ebb251619f046990f8264a0386a7a4f6b0b1d9ac3cdb2dc7a21b3` | 65 / 157 |
| `add-separate.vi` | 163 / 857 | same as `add-normal.vi` | 550 / 2743 | `b9b8286147f5a9d206ad3f80d8c7c6a524360f18caff77f77b9b161235960c0b` | 65 / 157 |
| `subtract-normal.vi` | 163 / 857 | `590c529f70453f0bef8e1baa8e1c04aee5b97991ae0052cb1ba4d9317a91920c` | 551 / 2746 | same as `add-normal.vi` | 65 / 157 |
| `subtract-separate.vi` | 161 / 849 | `edd4f2307b5f82c184ac20fcb1f649e433317be9ae1314e6773e4056940ba23b` | 550 / 2743 | same as `add-separate.vi` | 65 / 157 |
| `constant-1-normal.vi`, `constant-1-separate.vi`, `constant-1-separate-control.vi` | 133 / 674 (each) | `87b927c23b82755f91789476d27eb0abe229c84664dc02db36fa9843a570643a` | 252 / 1274 (each) | normal `458153c412c55bb898683089830400fbd08fa4ccc4c110d4f37df20add02a56e`; separate and control `2b9c9f4f8317237462eb92ac1a2e8f0d7bc8dcf86791535d7901eb9f49380188` | 48 / 75 (each) |
| `constant-2-normal.vi`, `constant-2-separate.vi` | 134 / 678 (each) | `b8e21c53d8562fdac2eec9ee62780230059d74356f793947c270dcfc587b39f1` | 252 / 1274 (each) | normal as `constant-1-normal.vi`; separate as `constant-1-separate.vi` | 48 / 75 (each) |

`attribute_pairs` in the alphabetical file order: `BDHb` 65, 65, 48, 48, 48, 48, 48, 65, 65; `FPHb` 157, 157, 75, 75, 75, 75, 75, 157, 157 (first measured by #1205 `1205-probes.txt`, re-run in this session: `.session/artifacts/sizes-0272.txt`, same values).

Compressed payload lengths (`block.length − 4`): `BDHb` 490, 490, 485, 485, 485, 489, 489, 491, 485 and `FPHb` 921, 912, 709, 711, 711, 709, 711, 921, 912 in the order `add-normal`, `add-separate`, `constant-1-normal`, `constant-1-separate-control`, `constant-1-separate`, `constant-2-normal`, `constant-2-separate`, `subtract-normal`, `subtract-separate` for `BDHb` (and `FPHb` in the same file order). Maximum entry body in each fixture: 8 bytes (no fixture exercises the over-128 body rule; H7 uses a synthetic heap). Every `FPHb` frames to the same `max_depth` 11, every `BDHb` to 8 (add/subtract) or 12 (constants).

### pylavi fixtures (`poc/README.md:66-71` re-measured)

| File | `LVSR` | `BDHb` entries / bytes / compressed | `BDHb` heap sha256 | `FPHb` entries / bytes / compressed | `FPHb` heap sha256 |
|---|---|---|---|---|---|
| `add.vi` | `21008000` | 162 / 842 / 473 | `ab61adc40d5072966f901671496ed00fe48b0c9f4b0e6e2a350d56f9afac0a28` | 542 / 2768 / 884 | `94a17243c205e7c14381c6c7c68c4793d5563de8a06c56e8b1655a8310698ee9` |
| `add_breakpoints.vi` | `21008000` | 165 / 854 / 474 | `8a9cf9dc1fc1811a7c64fa277e54a49b7c0b90656b50733067e58218416eefcc` | 542 / 2768 / 884 | `94a17243c205e7c14381c6c7c68c4793d5563de8a06c56e8b1655a8310698ee9` |
| `empty.vi` | `21008000` | 23 / 128 / 116 | `8659eb159788ea99029931bcfbc24a5db3574260d56099f6f2594d106a1bb141` | 103 / 534 / 365 | `5773f416d0fe97be559fdcd8739d74c3b8398aa5eb37a4dd6319b73deb0197a1` |
| `empty_separate_code.vi` | `21008000` | 23 / 128 / 116 | `8659eb159788ea99029931bcfbc24a5db3574260d56099f6f2594d106a1bb141` | 103 / 534 / 366 | `fbb5755e6f3faa70c7a870e3a87cb2d436606ff21c76cc8c544b6bb142c2b28b` |

These agree with `poc/README.md:66-71` (162/23/23/165) and `verify_poc.py` (373 = 162 + 23 + 23 + 165 `BDHb` entries checked there).

### Refusal controls (`neg.py` on `add-normal.vi` `BDHb`, 163 entries, 857 bytes)

Each row is one mutation of the decompressed heap (or of the compressed payload), the prototype's stop and what the upstream reader does.

| Mutation | Prototype | Upstream reader |
|---|---|---|
| baseline | 163 entries, no stop | agrees (163/163) |
| scope bits of entry 0 set to 3 | stop at 4, 0 entries | the field reader accepts and ends at 13, no warning; `scope 3` is outside `NODE_SCOPE` (0-2) |
| sizeSpec of entry 0 set to 5 | stop at 4, 0 entries | warns ("Unexpected value of SizeSpec") and continues with an empty body, ends at 13 |
| last byte removed, prefix corrected | truncated at 855, 162 entries | the field reader does not detect a short read |
| prefix not corrected | length-prefix at 0 | no such check in the pinned code |
| close tag +1 | close mismatch at 855, 162 entries | no balance check in the pinned code |
| close removed, prefix corrected | unclosed at 855 (= heap end; innermost open entry at 4), 162 entries; an earlier draft recorded 852, the start of the last framed leaf (#1205 F4) | same |
| a close inserted first | close without open at 4 | same |
| attribute count byte 200 with no data (synthetic leaf) | attribute-count at 4 | would read past the end silently |
| synthetic leaf with extended tag 1000 | 1 entry, `end` 10 | agrees |
| synthetic leaf with two attribute pairs of id 5 | 1 entry, two pairs | its dict keeps one pair (prototype compares as dict: no mismatch; 0 such entries in the corpus) |
| zlib byte flipped; stream cut by 3 bytes; one appended byte; declared size ±1; declared size above the cap | `decompression` ×5 (declared size above the prototype's 64 MiB cap is out of bounds; the product cap is 16 MiB) | not applicable (the pinned code does not decompress) |

The upstream reader is therefore **more permissive** than the specified command on truncation, scope 3, sizeSpec 5 and balance; the command's refusals are product decisions (a heap with such a header cannot be framed reliably), not upstream behaviour.

### Names (`names.py`)

- Table lookup (no enum objects) vs the pinned `tagIdToEnum` resolver: 1,137,130 entries, 0 mismatches; 340 entries unrecognized by both. Table: system 5, fields 615 (1 alias value, 430), classes 373 (0 aliases), multi-dim classes 1, tag lists 32, mapping rows 33, 31,915 bytes as compact JSON.
- Sidecar `heap-labels.json` vs the pinned resolver: 2,057 mismatching entries (`BDHb` 1,530, `FPHb` 527): pairs (sidecar vs source) `bgColor`/`fontid` 1,528, `bary`/`fontofst` 381, `bindings`/`fontcolor` 132, `recursiveFunc`/`tagDLLPath` 16. Patching only the class-0 key leaves 20 mismatches (the 16 alias entries and 4 multi-dim entries).
- Unnamed: tag 0 under class `914` (`SL__ExpressionInfo`, no tag list in the mapping) in 32 `BDHb` files, tag 627 in 4 of them. Class 914 is defined at `LVheap.py:1091`.

### Bounds

- Pages: see `## Interface`, "Bounds and cost" (`bench.py`). **With names** (#1208, `.session/m/sizes.py` run as `python3 -B .session/m/sizes.py`, output `.session/artifacts/sizes-0272.txt`, 13 s): 442 files outside the nine fixtures, 884 heaps, 1,132,351 entries; entry JSON of the spec's format with names from the pinned `LVheap.py` (`tagIdToEnum`, `attributeValueIntToIntOrEn`, `classEnToName`, exec'd with stubbed imports); each entry sized as nested at `heap.entries.entries[i]` with `json.dumps(indent=2)`, sliding window over every offset. Page of 200: median 97,814, worst 105,231; page of 1000: median 482,438, worst 515,500 (real `json.dumps` sizes of the worst window; the per-entry sum used to find it is 68 bytes lower). Reviewer's #1205 figures (`1205-sizes-raw.txt`: first pages 513,098 max; any window 522,603 including its 4,000 allowance, so 518,603) differ by under 1 %. Envelope allowance 5,000. Bounds 150,000 / 650,000: headroom 36 % / 25 % over worst page plus allowance.
- Synthetic cost: the largest real heap's inner entries repeated 10× and 70× (778,585 and 5,450,005 bytes; 145,892 and 1,021,232 entries) frame in 0.20 s and 1.58 s; 1,000,000 two-byte leaf entries (2,000,008 bytes) in 1.28 s. Prototype builds one dict per entry; the specified streaming pass is cheaper.
- Bodies: 579,202 entries have a body, 2,991 exceed 40 bytes, 2,259 exceed 128.

### Owner pair differences (`diff.py`, positional, a reader measurement only)

`add-normal` vs `subtract-normal` `BDHb`: 163/163 entries, offsets equal, 21 differing positions (11 attribute id −3 only: 285→355, 291→374, 292→372, 294→377, 295→375, 297→380, 298→378 and repeats; 10 body only), `FPHb` identical. `constant-1` vs `constant-2` `BDHb`: 133 vs 134 entries; a positional comparison shows 80 differing positions because one entry is inserted at index 53 (`00884402` shifts): positional comparison is **not** an alignment. `FPHb` identical. `constant-1-separate` vs its control: all heaps identical. `add-separate` vs `subtract-separate` `BDHb`: 163 vs 161 entries, 128 positional differences (misaligned). What these differences mean is not established (G2); `docs/research/poc/pair/findings-0105.md:23-33` records the owner's Add→Subtract and that the `OF__primIndex` byte `67`→`68` is one of them.

## Gaps

Every statement below is an **unverified gap**: no session runs LabVIEW (`docs/perpetua/accepted-limits.md`).

- **G1 — names are a parser's identifiers.** `OF__root`, `SL__rootObject`, `SL__prim`, `OF__primIndex` are names chosen by the pylabview author; whether LabVIEW uses them, and what a tag or class *means* in LabVIEW, is unverified. The command labels them `pylabview 5f20e23d` and claims no more. The same holds for the block labels of this spec: "block diagram heap" for `BDHb`, "front panel heap" for `FPHb` (title, :13, :81) and "compiled-code" for the blocks not read are the pinned parser's naming convention, not a verified LabVIEW fact.
- **G2 — primitive identity, wire direction, behaviour.** What `primIndex` 103/104 or any body value means (Add, Subtract, a constant), what a `term`/`signal`/`wire` entry connects, direction, execution order and run-time behaviour are unverified. The Add→Subtract difference is located (`OF__primIndex` 103→104 plus 20 other positions), not explained.
- **G3 — bodies are raw.** Compound and scalar bodies (rectangles, colours, text, images, UIDs, `compressedWireTable`) are not decoded; the upstream node classes that decode some of them (`HeapNodeRect`, `HeapNodeString`, …) are not run (their callback is stubbed, and parse failures there fall back to hex upstream).
- **G4 — attribute values.** Attribute id −2's class value is named, but id −3 (`uid`), −5 (`elements`), −6 (`index`) values are integers whose use (object identity, counts, ordering) is the parser's reading, unverified; no cross-entry reference is resolved.
- **G5 — header and balance without a second method.** The pinned snapshot has no heap loop; the 2-byte header, the extended-tag rule and the balance check are verified by reading the node writer (`updateData`), by the four fixtures of `poc/README.md` and by the corpus's own consistency (902 streams that balance exactly), not by running upstream code. A stream that frames and balances by accident is not excluded.
- **G6 — version coverage.** The 451-file corpus is `LVSR` 20.0-26.0; 13.0-16.0 appear only in 208 zip members (`.vi` from the checkout's archives). Nothing older than 13.0; every `.ctl` (9 + 7 members) and `.vim` (1 + 1 member) is `LVSR` `20008000`, so older control or malleable-VI saves are unmeasured; no 32-bit-era or non-LVIN file type, no `BDHc`/`FPHc` was measured. `LVSR` may disagree with `vers` (slice 5); neither is verified as the version LabVIEW saved with.
- **G7 — environment.** The corpus is files saved by LabVIEW 2020+ (and owner files 26.1.1f1 by the owner's claim); a 2026 container read of a 2014 VI is not native evidence for the 2024 or any other version.
- **G8 — heaps of locked or password-protected VIs.** `BDPW` and block-diagram removal flags were not examined; whether a heap can be absent, encrypted or differently compressed there is unmeasured (`heap-block-missing`/`heap-decompression` would be the observable outcomes).
- **G9 — no diff, no alignment.** The command reads one heap. The goal task "explain a diagram difference" needs an alignment of two entry lists (UIDs, tag paths); position alone misaligns after one insertion (constant-1 vs constant-2). Left for a later slice.
- **G10 — upstream differences kept visible.** Upstream's repeated-attribute dict collapse, its warning-and-continue on sizeSpec 5 and its silent short reads are not reproduced (see "Refusal controls"). Two differences of the name lookup remain (measured by #1205 F7, not in the corpus: 0 entries): upstream walks at most 128 parent levels for the class context (`LVheap-source.txt:2640-2656`) and this command walks the whole open stack, so for tag 9 under a class-0 carrier that is the 128th enclosing open entry both give `OF__fontid`, and for the 129th or a farther one upstream gives `OF__bgColor` and this command `OF__fontid` (executed upstream functions, `.session/artifacts/depth-0272.txt`); with a repeated −2 on one entry the last pair decides in both (the entry lists keep every pair). A test (H5) states both on synthetic heaps; neither is a LabVIEW fact.
- **G11 — research code defects found, not fixed here.** `docs/research/poc/heap-labels.json` mislabels 2,057 entries (above) and `inspect_vi.annotate` initialises the class context to `None` at top level where upstream defaults to `SL__oHExt` (126). The difference has no effect today because `SL__oHExt` has no row in `CLASS_EN_TO_TAG_LIST_MAPPING` (checked in the source, `LVheap.py:2338-2375`); it would matter if upstream added one. No research or product code was changed.

## Files

Inside `src/lvagent/`, `tests/` and `docs/product/cli.md` only; nothing under `benchmark/`, `docs/research/`, `policy/` or `.github/`.

- `src/lvagent/heapread.py` (new): `read_heap_tree(command, path, heap, expect_sha256, offset, limit)` returning `(result, exit_code)`; stdlib only (`zlib`, `hashlib`, `struct`); block selection through `rsrcread.parse`; streaming framing (appendix); the refusal reasons above.
- `src/lvagent/heapnames.py` (new, **generated**): the name table and a header with the source file name, commit `5f20e23d…` and sha256 `379d6645…a7f0`; no executable logic beyond the lookup function.
- `src/lvagent/xmlread.py`: `new_result` (or the mechanism slices 5-8 use) gains the `heap` key; every existing result unchanged.
- `src/lvagent/cli.py`: the subparser (`--heap` with `choices`, paging as slice 5, **no** `--under`; do not reuse a helper that adds it), `READ_COMMANDS`, dispatch, the `usage` branch building the 17-field object.
- `src/lvagent/xmlmember.py`: no change; it already imports `zlib` (:14, used at :108), which H10 allows.
- `src/lvagent/family.py`: no change (`detect_rsrc_read` is reused).
- `src/lvagent/refindex.py`: only the carried correction S1 (below).
- `tests/test_read_heap_cases.py`, `tests/test_read_heap_refusals.py`, `tests/test_read_heap_names.py`, `tests/test_read_heap_cli.py` (new); `tests/heap_support.py` (new: heap builder, container rebuild with a replaced block payload, the test-side upstream extractors and the second parser); `tests/heapnames_gen.py` (new: generates the table from `docs/research/poc/LVheap-source.txt`; the module a test compares against); `tests/read_support.py` `FIELDS` and `assert_no_native_claim` untouched; `tests/test_read_refs_refusals.py` (carried correction R10).
- `docs/product/cli.md`: a "reading slice 9" section.

## Carried corrections

| # | Source | Where | Correction |
|---|---|---|---|
| S1 | #1197 review S1 (low) | `src/lvagent/refindex.py:174` (`json.loads(data.decode("utf-8-sig"))`) | A manifest with two `"files"` keys exits 0 and indexes only the last list, dropping the files of the first silently (against slice 8 :36 "exactly" and D8). Pass `object_pairs_hook` to `json.loads` that raises on a repeated key at any object level (the top level and each `{"path","sha256"}` entry), caught with the other decode errors and returned as `manifest-invalid` (exit 2) with a message naming the repeated key. Test: subtest R10 of `tests/test_read_refs_refusals.py` — a manifest `{"files": [A], "files": [B]}`, and an entry with a repeated `"path"` key, both `manifest-invalid`; the valid manifest of the existing tests still reads |

The other #1197 findings are information-only (S2 message wording, S3 test input taken from the command's own output, S4 stale spec wording, S5 stdout size); S3 may be fixed in the same session (the STRG offset in `tests/test_read_refs_cases.py:242-243` read by a test-side scan), not required here.

## Implementation split

**Part A — command and local tests** (one session; no environment needed):
1. `heapnames.py` generated by `tests/heapnames_gen.py`; `heapread.py` (decompression bound, streaming framing, refusals, entry builder, paging); `xmlread.py`, `cli.py` wiring.
2. Tests: H1 (fixtures), H4, H4b, H5, H7, H8, H9, H10, H11, H12 (`heap_support.py` builder and the test-side upstream extractors included).
3. Acceptance A: those tests pass; `python3 -B -m unittest discover -s tests` shows no regression; the command output on `add-normal.vi` `BDHb` matches the H1 row and the H8 differences.

**Part B — corpus, carried corrections, docs, full suite** (a second session; may run with the cache):
1. **[env]** tests H2, H3, H3b, H6 and the H9 largest-heap size check, each skipping as a whole test.
2. The carried correction S1 / R10 and, optionally, S3.
3. `docs/product/cli.md` section and H14; H13: the full suite, 0 failures; the spec sha256 recorded in the section.
4. Acceptance B: the corpus numbers of H3/H3b/H6 reproduce exactly; a new measurement differing from `## Measurements` is reported before any test is adjusted.

## Appendix: reference framing (prototype used for the measurements; not product code)

```python
def frame(h):                       # h: decompressed heap incl. 4-byte length prefix
    n, p, stack, ents = len(h), 4, [], []
    def take(k):                    # truncation -> heap-truncated
        nonlocal p
        if p + k > n: raise Stop("truncated")
        v = h[p:p + k]; p += k; return v
    def u124():                     # LVmisc.readVariableSizeFieldU124
        b = take(1)[0]
        return int.from_bytes(take(2), "big") if b == 255 else int.from_bytes(take(4), "big") if b == 254 else b
    def s124():                     # readVariableSizeFieldS124: -128 -> int16, -127 -> int32
        b = take(1)[0]; b = b - 256 if b > 127 else b
        return int.from_bytes(take(2), "big", signed=True) if b == -128 else int.from_bytes(take(4), "big", signed=True) if b == -127 else b
    def s24():                      # readVariableSizeFieldS24: int16, or -0x8000 -> int32
        v = int.from_bytes(take(2), "big", signed=True)
        return int.from_bytes(take(4), "big", signed=True) if v == -0x8000 else v
    if n < 4 or int.from_bytes(h[:4], "big") != n - 4: raise Stop("length-prefix")
    while p < n:
        start = p
        w = int.from_bytes(take(2), "big")
        size_spec, has_attrs, scope, raw = w >> 13, (w >> 12) & 1, (w >> 10) & 3, w & 1023
        tag = int.from_bytes(take(4), "big", signed=True) if raw == 1023 else raw - 31
        if scope == 3: raise Stop("reserved-scope")
        if size_spec == 5: raise Stop("sizespec-5")
        attrs = []
        if has_attrs:
            c = u124()
            if c > (n - p) // 3: raise Stop("truncated")
            attrs = [(s124(), s24()) for _ in range(c)]       # keep every pair, in order
        length = u124() if size_spec == 6 else size_spec if 1 <= size_spec <= 4 else 0
        body_offset, body = p, take(length)
        if scope == 2:
            if not stack or stack[-1] != tag: raise Stop("unbalanced")
            stack.pop()
        ents.append((start, p, scope, tag, size_spec, attrs, body_offset, body, len(stack)))
        if scope == 0: stack.append(tag)
    if stack: raise Stop("unbalanced")
    return ents
```

The comparison with the upstream reader and the name resolver are described in `## Measurements`, "Method"; the product implementation replaces the `ents.append` with counters plus a window of `[offset, offset + limit)` and a stack of `(tag, class)`.
