# Reading slice 13: heap text labels (`OF__text`) in `read-heap-values`

Spec, part 2 of the trial of Policymaker #1273. Task #1281. Counts and rules come from
`docs/research/0286-reading-slice13-measurements.md` (cited as **M§name**: M§Sources,
M§Fixtures, M§Coverage, M§Choice, M§Design). No LabVIEW was run; every value below is the
parser's reading of bytes. Slice 12 (`docs/research/0282-reading-slice12-spec.md`, implemented
770aa137, review #1271 CLEAR) is the base: this slice changes its table, not its command.

## Scope

Candidate G2 (TypeID to type) is **not taken**: no decoder of `VCTP`/`DTHP` is pinned or
available (M§Sources: `LVheap-source.txt:1978` calls `getHeapTD` of `LVblock.py`, which is not
pinned; `pylavi` lists the blocks by extension only; the owner fixtures state "I32" but no layout).
Reading a layout from bytes alone would be an unsourced rule. The fallback of the task is
taken: **G4 labels**.

Slice 13 adds a **ninth rule row** to `read-heap-values`: `OF__text` (tag 3, kind `text`). The
command, flags, paging, check order, result envelope and reasons stay slice 12's. Reasons for
no new command (M§Choice): the same pass, hash check, refusals and output object serve; a new
command would cost a module, a subparser, three `no-such-command` list edits and a result key.
`--tag OF__text` already filters because the `--tag` choices come from `RULE_NAMES`.

What the slice gives: the texts `x`, `y`, `result`, equal to the authors' names, as rows (M§Fixtures), each with
the four innermost open entries (slice 12 `enclosing`, which holds the `OF__ddo` index and uid
in the owner fixtures), so an agent can address the 465 decoded constants and the terms by name
(M§Choice, "Why labels first"). It does **not** resolve a TypeID; G2 returns when `LVblock.py` and
`LVdatatype.py` (pylabview 5f20e23d) are pinned in `docs/research/poc/`.

## Interface

Command and result, unchanged from slice 12:

```
PYTHONPATH=src python3 -B -m lvagent read-heap-values FILE --heap {BDHb,FPHb} --expect-sha256 HEX
    [--tag NAME] [--offset N] [--limit N]
```

One JSON object on stdout (`indent=2`); `--help` is the only non-JSON output; `--offset` >= 0,
`--limit` 1..1000, default 200. The result has slice 1's 16 fields plus `heap_values`
(null unless `status` is `read`); `native.*` seven `unexecuted` keys; `overall_reading`
`unverified`. `--tag` accepts the nine names of `RULE_NAMES`.

### Check order

Steps 1-9 of slices 9/11/12 unchanged: `os.lstat`; 16 MiB bound; read and hash;
`family.detect_rsrc_read`; expected hash; `rsrcread.parse`; block selection; `heapread.decompress`.
Step 10: one pass over `heapread.walk(h)`; the first failing entry decides; no partial list. The
text rule runs inside step 10 and **cannot fail a file**: a body that is not read is a `raw` row.

### The reading

A row is a `leaf` entry with a body (`body` not `None`: size specification 0 and 7 give no
row) whose tag id and resolved name (`heapnames.tag_name`) both match the table. The ninth row:

| name | tag | kind | decoded_when | source | widths |
|---|---|---|---|---|---|
| `OF__text` | 3 | `text` | `length 1..128, bytes 0x00..0x7F` | `pylabview` | 1..128 |

`source` `pylabview`: the tag name `OF__text` (`OBJ_TEXT_HAIR_TAGS.OF__text`, `LVheap-source.txt:1135`)
and the string-node dispatch (`:2541-2543`, `:2808-2809`, `HeapNodeString` `:1837-1848`).
The row is tag 3 under the class context `("class", 1)` (`SL__textHair`, `OBJ_TEXT_HAIR_TAGS`). Tag 3 under
class 0 (`OBJ_FONT_RUN_TAGS`, `:1113,1121`) is also named `OF__text` by `heapnames.tag_name` but is no row:
upstream `NODE_STRING_TAGS_LIST` (`:2542`) holds only `OBJ_TEXT_HAIR_TAGS.OF__text`. Under the default
context tag 3 is `OF__activePlot`, no row either (the name must match, as for tag 6 in slice 12).
The row is by name, not by parent: M§Coverage found every one of the 9,015 rows under
`OF__textRec` (tag 270, class 1), a corpus fact the command does not test.

Decoding of a body of length `n`:

1. `n > 128`: `state` `raw`, `reason` `"length"`, `value` `null`.
2. else any byte >= 0x80: `state` `raw`, `reason` `"encoding"`, `value` `null` (0 corpus rows,
   M§Coverage; the code page of the file, `textEncoding` of `LVblock.py`, is not pinned: M§Sources).
3. else `state` `decoded`, `reason` `null`, `value` `{"text": body.decode("ascii")}`.

The check order inside the row is length first, then bytes, so a 129-byte body with a byte
>= 0x80 is `"length"`. ASCII includes NUL, `\n` and every control byte; JSON escapes them
(`\u0000`, `\n`). A NUL-only body (790 corpus rows) is read as `"\u0000"`, not as empty text.
`body` is slice 9's object (`hex` up to 128 bytes, else `hex` `null` with `preview_hex` and
`sha256`). `reason` of every other rule is `null` or `"length"` as before.

### Result object

`heap_values` keys unchanged: `selected`, `block`, `save_versions`, `compression`, `framing`,
`names`, `rules`, `summary`, `values`. Changes:

- `rules`: nine objects (`name`, `tag`, `kind`, `decoded_when`, `source`); the ninth is the table row above.
- `summary.by_name`: nine objects `{"name","kind","decoded","raw"}` in table order; `OF__text` is
  **slot 8, appended last**, so the indexes 0..7 of slice 12 do not move. `rows`, `decoded`, `raw`
  count nine names; an `encoding` row counts in `raw`.
- `values` page and row keys (`ref`, `index`, `offset`, `depth`, `tag`, `name`, `kind`, `state`,
  `reason`, `body`, `value`, `enclosing`) unchanged; `enclosing_limit` 4.
- `LIMITS` (`heapvalues.py:25`) gains one sentence: "A text value is the parser's reading of ASCII
  bytes; the code page of the file is not read, so bytes above 0x7F stay raw. No claim is made of
  which object a text belongs to, or whether it is a label, a caption or a free label." The words
  "No LabVIEW was run" stay first. The module docstring and `docs/product/cli.md` say nine rows.

### Output bound

Row bound **2,800 bytes** (was 2,000). Derivation, computed not measured: slice 12's largest nested
row is 1,846 B (`docs/product/cli.md:593`, the `names` variant, `value` `null`); the worst text
row replaces `null` by a 128-byte control-byte text, 768 escaped characters (`\u00XX` is 6 each),
plus about 64 B of `value` object lines: 1,846 + 768 + 64 = 2,678 B. M§Choice computed 2,303 B from
the largest corpus row (1,663 B, M§Choice "Row size"), which has real enclosing names; the nested
synthetic row is the bound. Default page: 200 x 2,800 + 8,000 = 568,000 B; page of 1000:
1000 x 2,800 + 8,000 = 2,808,000 B. If the largest row measured by T7 exceeds 2,800 B the task
reports it; it does not change the rule silently.

## Refusals

No new file-level reason. Slices 5 and 9 reasons and exit codes unchanged: `usage`, `internal`,
`path-not-regular-file` 1; `unsupported-family` 3; `original-hash`, `file-too-large`, `rsrc-*`,
`heap-*` 2 (message and `entry_offset` as slice 9). The only new value is the **row-level**
`reason` `"encoding"`; it is a field of a `raw` row of a successful read, never an `error` result
(M§Design, "Refusals in force"). A heap refused by `heapread.walk` is refused whole whatever its
text rows; a `--tag OF__text` call refuses like an unfiltered one.

## Cost bound

Unchanged bounds: 16 MiB file, 16 MiB declared heap, 2,000,000 entries, 1000 rows per page;
memory O(depth + page). Prototype (M§Choice "Cost", by monkeypatch, product untouched): `collect`
over all 902 corpus heaps 1.61 s without the row, 1.78 s with it (+10%), linear. At the 2,000,000-entry
cap about 3.1 s by scaling, **not run at the cap**; slice 12's T11 (a 2,000,000-entry heap) is
re-run unchanged and must pass with its bound. The decode costs one `bytes.decode("ascii")` of at
most 128 bytes per matching row; the page keeps at most `--limit` rows.

## Tests

[fix] = in-repo files and synthetic bytes, never skipped; [env] = needs `LABVIEW_ENVIRONMENT`
(corpus), skips as a whole (`rs.require_cache`). Expected values are literals from M§ or a
test-side second method (`heap_support.second_parse`, `scan_values` over `read-heap-tree`
pages); never the command's own output. Synthetic rows use `hs.node(270, hs.leaf(3, body),
attrs=[(-2, 1)])` (class 1 gives the name `OF__text`).

- **T1 [fix] decoding.** Bodies: `x` -> `{"text":"x"}`; `\x00` -> `"\u0000"`; `a\nb`; a 128-byte
  body of `A` (decoded, `body.hex` 256 chars); `\x7f`; 129 bytes of `A` -> `raw`, `"length"`,
  `body.hex` null with `preview_hex`; `\xe9` -> `raw`, `"encoding"`, `value` null; 128 bytes
  with `\x80` last -> `"encoding"`; 129 bytes with `\xe9` -> `"length"` (order). Row keys equal
  `hs.VALUES_ROW_KEYS`; `kind` `text`; `tag` 3.
- **T2 [fix] the name rule.** `hs.leaf(3, b"x")` in the default context is no row; under a node
  with class 0 it is no row (`tag_name(3, ("class", 0))` is `OF__text`, the rule needs class 1); under a node
  with class 1 it is a row, also in the extended tag form (`extended=True`) and under a tag other
  than 270; `hs.leaf(3, b"")` and an open or close entry with tag 3 are no row; the class
  context ends with the open entry that set it (as slice 12's tag 6 test); depth and `enclosing`
  (innermost four, outermost first) of a text row nested under `OF__ddo` equal the built heap.
- **T3 [fix] summary.** A heap of the T1 bodies: `summary` `rows`, `decoded`, `raw` and
  `by_name[8] == {"name":"OF__text","kind":"text","decoded":d,"raw":r}` with `r` counting the
  `"length"` and `"encoding"` rows; `by_name` has nine names equal to the test-side table; slots 0..7
  of a mixed heap equal slice 12's counts (`by_name[7]` is still `OF__ConstValue`).
- **T4 [fix] table and filter.** `rules` equals `hs.VALUES_RULES` (nine rows, test-side typed
  again); `--tag OF__text` lists only text rows, `total_rows`, `offset`/`limit`/`next_offset` count
  filtered rows; `--tag` with a tenth name is `usage`; every other `--tag` name still filters its
  own rows; pages join to the whole list.
- **T5 [fix] owner fixtures, FPHb** (in-repo, M§Fixtures): `add-normal.vi` rows `(index, text)`
  = (28, `Pane`), (106, `result`), (254, `y`), (401, `x`), exactly four rows, `OF__ddo` (index, uid)
  among `enclosing` = (88, 162), (236, 98), (384, 58), none for 28; `subtract-normal.vi` the same
  four at the same indexes; `constant-1-normal.vi` rows 26 `Pane` and 103 `Numeric` (`OF__ddo`
  (86, 53) for 103); `BDHb` of these files has no text row (`rows` 0 for `--tag OF__text`). The
  second method: `second_parse` raw tag 3 leaf under the innermost open raw tag 270, bodies by
  `bytes.decode`.
- **T6 [env] corpus** (451 files, 902 heaps, M§Coverage). Per heap the command's list equals the
  second method (`second_parse`: tag 3 leaf whose innermost open raw tag is 270) and equals
  `scan_values` over `read-heap-tree` pages (extended with kind `text`). Totals: BDHb 3,608 rows
  (3,452 decoded, 156 raw), FPHb 5,407 (5,406, 1), 9,015 (8,858, 157); every raw row is `"length"`,
  0 `"encoding"`, 0 bodies with a byte >= 0x80; 790 one-NUL bodies (135 BD, 655 FP); 128 bodies
  with `\n`; longest body 714 B; every row's last `enclosing` entry is `OF__textRec` class 1.
  The grand total of slice 12's T12 becomes 112,456 + 9,015 = **121,471**; `M3` gains
  `"OF__text": (3452, 156, 5406, 1)`; the other eight rows' totals are unchanged.
- **T7 [fix] output bound.** Slice 12's T10 with `ROW_BOUND = 2800` and stdout bounds 568,000
  (200 rows) and 2,808,000 (1000 rows), plus a variant `text`: `OF__text` leaves of 128 bytes of
  `\x01` (decoded) under the `names` nesting of T10 whose innermost open entry has class 1; print
  the largest row; assert `<= 2800`. The two slice 12 variants (`names`, `wide`) unchanged otherwise.
- **T8 [fix] refusals unchanged.** Slice 12's T8/T9 tests pass without edit; add one: a malformed
  entry after text rows gives no partial list (same reason as before), and a `--tag OF__text`
  call refuses like an unfiltered call. The 51st entry of the 50-entry patch of T9 still refuses.
- **T9 [fix] CLI and documents.** `--help` lists `--tag` with `OF__text`; the real process prints one
  JSON object; `no-such-command` message still ends with `read-heap-tree, compare-heap-tree,
  read-heap-refs, read-heap-values, find-declared-references)` (the three list tests are
  **unchanged**: no command is added); `READ_COMMANDS` unchanged; `heapread`, `heaprefs`, `heapcompare`,
  `heapnames`, `family`, `rsrcread`, `rsrccompare` do not mention `heapvalues` (slice 12 test); the
  `cli.md` section for slice 13 holds the words `OF__text`, `ASCII`, `encoding`, `code page`,
  `2,800 bytes`, `raw`, `No LabVIEW was run`, and the slice 12 section says `2,800 bytes`.

One check script for test values is allowed: `.session/artifacts/check_values.py` (names of tag 3
only); the counts above come from M§Coverage and M§Fixtures, not from a new run.

## Files

Closed list. No new module, no `no-such-command` list edit (no command is added), no change to
`READ_COMMANDS`, `xmlread.py`, `heapread.py`, `heapnames.py`, `benchmark/protocol.md`.

- `src/lvagent/heapvalues.py`: `_TABLE` ninth row `("OF__text", 3, "text", "length 1..128, bytes 0x00..0x7F",
  "pylabview", tuple(range(1, 129)))`; `_decode` branch `"text"`; in `collect` after `ok = len(body) in widths`
  an `encoding` check (`ok and kind == "text" and max(body) > 0x7F` -> raw, `reason` `"encoding"`); `reason`
  expression; the name rule for tag 3 checks the class context `("class", 1)`, as slice 12 does for tag 6; `LIMITS` sentence; docstring (nine rows).
- `src/lvagent/cli.py:493`: help-text-only change, `"(default: all eight)"` -> `"(default: all nine)"`.
- `tests/heap_support.py:766-771` (`VALUES_LIMITS`, must equal the new `LIMITS` sentence; asserted at
  `tests/test_read_heap_values_cli.py:44`, `tests/test_read_heap_values_refusals.py:31`).
- `tests/heap_support.py:786-797` (`VALUES_RULES` ninth dict, `VALUES_WIDTHS["text"]`) and `:838-862`
  (`scan_values`: text decode and the two raw reasons); a helper for text rows.
- `tests/test_read_heap_values_cases.py`: T1-T4 and T5 here; `:364` `by_name[7]` stays; `M3` (`:467`),
  the 112,456 total and T6 (`:476-512`).
- `tests/test_read_heap_values_cli.py`: `ROW_BOUND` (`:174`), stdout bounds (`:214`), T7 variant,
  docs words (`:270-281`), T9 help.
- `tests/test_read_heap_values_refusals.py`: T8 additions.
- `docs/product/cli.md`: the slice 12 section (`:550-606`): bound line `:593` (2,800 bytes; page 568,000 and
  2,808,000), the rule list and the `limits` words; a new `## Reading slice 13: heap text labels` section
  for the ninth row, the two reasons and the gaps.
- `docs/research/0286-reading-slice13-spec.md` (this file).

The `tests/test_read_refs_cases.py`, `tests/test_read_heap_refs_cli.py` and
`tests/test_compare_heap_cli.py` `no-such-command` lists stay as they are: **no command is added**.

## Gaps

- No LabVIEW run: a text is bytes under a fixed rule, not a displayed label.
- **What a resolved text cannot claim.** Not that it is a *label* (the part class 10/13/149 that
  carries it is not named: M§Choice); not which object owns it (6,069 rows have no `OF__ddo` among the
  four innermost entries, M§Coverage; the 2,946 with one are a fact of nesting, not a link); `Pane`
  and `Numeric` are texts of other parts (M§Fixtures); not the code page above 0x7F (0 corpus rows;
  `textEncoding` unpinned); a NUL-only body (790 rows) is a placeholder, read as `"\u0000"`; `x` is
  a text equal to the authors' name, not a claim of control or I32 (authors' types are untestable here).
- **G2 stays open**: a TypeID is not a type; the file's `VCTP`/`DTHP` are not read, so "I32" is never
  output (M§Sources). Reopen when `LVblock.py` and `LVdatatype.py` (5f20e23d) are pinned in
  `docs/research/poc/`.
- Remaining candidates: **G4 strings** (other text-like leaves not in this slice, M§Coverage: `OF__instrStyle`
  902, `OF__structColor` 114, `OF__ParForIndexDistribution` 115, `OF__patternLabel` 2; and
  `OF__label`/`OF__selString` parents, whose bodies are not selected), **G5 primitive names**
  (`primIndex`/`primResID` numbers; no pinned table), **both heaps in one call**, **pairs of commits**
  (a diff of two files' text rows).
- Carried from slice 12: G1 the constant rule is a corpus rule (737 of 1,202 constants raw; a 4-byte body
  may be a float); G3 `parmIndex` input/output is a count, not a fact; G6 rect axes unverified;
  G7 uids are valid inside one heap; G8 corpus LVSR 20.0-26.0; G10 research-code defects not fixed.
- The 2,800 B bound is computed from a synthetic nesting, not met by any corpus row (largest 1,663 B);
  the 2,000,000-entry cost is scaled, not run (M§Choice).
- Differs from M§Choice: row bound 2,800 B (M§ computed 2,400 B from the largest corpus row, not the
  nested synthetic one). The measurements file is not edited.
