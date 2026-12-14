# Reading slice 13: measurements (part 1 of the spec)

Task #1280 (retry of #1275). No LabVIEW was run. Facts below are the parser's reading of
bytes; every claim about LabVIEW is an unverified gap. Raw output: `.session/artifacts/`.

## Sources

Finding: **no decoder of the type blocks (`VCTP`, `DTHP`) is pinned or available.** G2 (TypeID
to type) is therefore not taken; the fallback G4 (labels, `OF__text`) is chosen.

- Pinned in the repo: `docs/research/poc/LVheap-source.txt` (pylabview 5f20e23d `LVheap.py`).
  Line 1978 `td = self.vi.getHeapTD(heapTypeId)` calls a method of `LVblock.py`, which is not
  pinned (`LVparts-source.txt`, `LVmisc-source.txt` do not define it). No VCTP/DTHP rule is pinned.
- `LABVIEW_ENVIRONMENT` holds `pylavi` (commit 35d2a031) and `actor-framework` (371c631c).
  `pylavi/pylavi/file.py:166` `TypeInfo` is the resource-type list of the file header, not VCTP;
  `pylavi/docs/resource_types.md:259,805` list DTHP and VCTP by extension only (no layout).
  A Grep of the whole directory for `VCTP|DTHP|getHeapTD` finds only those files and tests of `TypeInfo`.
- `src/lvagent/` has no VCTP/DTHP code. Earlier research (`docs/research/poc/pair/constant-rules-0106.md`
  P3, P8) already recorded: "heap type IDs are not independently resolved".
- Owner fixtures (`authoring.md`) state "I32" but give no type-block layout, so they cannot
  establish an index base or shift rule alone. Inferring the layout from bytes would be an
  unsourced rule: not taken.

Fallback source for G4 (labels): upstream `HeapNodeString` (`LVheap-source.txt:1837-1848`) reads a
string node's content as `content.decode(self.vi.textEncoding)`; `OBJ_TEXT_HAIR_TAGS.OF__text = 3`
(`:1135`; class 0 `OBJ_FONT_RUN_TAGS` `:1121` is named alike but is no row) is in `NODE_STRING_TAGS_LIST` (`:2541-2543`; the row needs the class context `("class", 1)`, dispatch `:2808-2809`); class
`SL__textHair = 1` (`:735`). `textEncoding` is set in `LVblock.py`, not pinned: the code page is a gap.

## Fixtures

Parser reading (`.session/m/ctx.py`, output `.session/artifacts/probe-add-*.txt`): the leaf
`OF__text` (tag 3, name from `heapnames.tag_name`) under `OF__textRec` (class 1) in `FPHb`.
`BDHb` of these fixtures has no `OF__text` row. `ddo` = nearest enclosing `OF__ddo` (index, uid).

| file | heap | entry index | body (ASCII) | `OF__ddo` (index, uid) | authors' statement |
|---|---|---|---|---|---|
| add-normal | FPHb | 28 | `Pane` | none (`OF__paneHierarchy`) | n/a |
| add-normal | FPHb | 401 | `x` | 384, 58 | text equal to name `x` |
| add-normal | FPHb | 254 | `y` | 236, 98 | text equal to name `y` |
| add-normal | FPHb | 106 | `result` | 88, 162 | text equal to name `result` |
| constant-1-normal | FPHb | 26 / 103 | `Pane` / `Numeric` | none / 86, 53 | one I32 indicator (`authoring.md:32`) |

`subtract-normal` has the same four rows at the same indexes. The labels `x`, `y`, `result` agree
with `authoring.md:28` (names only; I32 is not testable here). In all four the path is
`OF__ddo > OF__partsList > SL__arrayElement (class 10, uid 64/104/168) > OF__textRec`, so the
slice 12 `enclosing` list (4 innermost) already holds the `ddo` and its uid. No TypeID row is
resolved (see Sources).

## Coverage

451 files (415 Actor Framework, 27 pylavi, 9 owner; dedupe by sha256), 902 heaps, 1,137,130
entries (`.session/m/corpus.py`, output `.session/artifacts/corpus-out.txt`, rows `text-rows.jsonl`).
Method 1 `heapread.walk` names; method 2 `tests/heap_support.second_parse` (raw tag 3 leaf whose
innermost open raw tag is 270): **equal in every heap**, 0 refused heaps. Every row has parent
`OF__textRec` with class 1.

| heap | `OF__text` rows | method 2 | decoded (ASCII, <= 128 B) | raw: > 128 B | raw: byte >= 0x80 |
|---|---|---|---|---|---|
| BDHb | 3,608 | 3,608 | 3,452 | 156 | 0 |
| FPHb | 5,407 | 5,407 | 5,406 | 1 | 0 |
| total | 9,015 | 9,015 | 8,858 | 157 | 0 |

Content: 790 rows are one NUL byte (135 BD, 655 FP); 128 contain `\n`; the rest printable ASCII.
No body has a byte >= 0x80: the code page is unmeasured. Longest body 714 B.
Owner attribution by the 4 innermost entries: `OF__ddo` within them for 2,946 rows (BD 1,033, FP
1,913); deeper (distance 5-9+) for 3,729; no `OF__ddo` ancestor for 2,340 (BD 1,882, FP 458).
Other parents within 4: BD `OF__label` 1,077, `OF__selString` 364 (names, not types).
Other text-like leaves (not in this slice): `OF__instrStyle` 902, `OF__structColor` 114,
`OF__ParForIndexDistribution` 115, `OF__patternLabel` 2.

## Choice of slice

Slice 13 = **labels**: a ninth rule row `OF__text` (tag 3, kind `text`) in `read-heap-values`.
- Value: `{"text": str}` when length is 1..128 and every byte <= 0x7F (ASCII, includes NUL and `\n`);
  else `state: raw`, `reason: "length"` (157 rows) or new `reason: "encoding"` (0 rows; synthetic test).
- Stays a gap: code page above 0x7F; which object a label belongs to (the row shows the 4
  innermost entries; 6,069 rows have no `ddo` among them, owner linking is a later slice); label vs
  caption vs free label (the part class 10/13/149 is not named); NUL-only rows are read as `"\u0000"`.
- Why not a new command: same pass, paging, hash check, refusals, output object; a new command costs
  a module, subparser, three `no-such-command` list edits and a result key. The extension is one row
  plus a decode branch; `--tag OF__text` already filters (choices come from `RULE_NAMES`).
- Cost (prototype by monkeypatch, `.session/m/proto.py`, product code untouched): `collect` over
  all 902 heaps 1.61 s without the row, 1.78 s with it (+10%); linear, memory O(depth + page) as
  before. At the 2,000,000-entry cap about 3.1 s by scaling (not run at the cap).
- Row size: largest of the 9,015 decoded rows 1,663 B (`json.dumps(indent=2)`, nested as slice 12).
  Worst case computed, not measured: 128 control bytes escape to 768 chars, +640 B, so about 2,303 B:
  the 2,000 B row bound must become 2,400 B (default page 200 x 2,400 + 8,000 = 488,000 B), or text
  with control bytes other than NUL, `\n`, `\r`, `\t` stays raw.
- Why labels first: G2 has no source; these rows give names (`x`, `y`, `result`) that turn the 465
  decoded constants and terms into something the agent can address. G2 returns when
  `LVblock.py`/`LVdatatype.py` (pylabview, same commit 5f20e23d) are pinned in `docs/research/poc/`.

## Design facts

Reuse (`src/lvagent/`): `heapvalues.py:33` `_TABLE` rows `(name, tag, kind, decoded_when, source,
widths)`; `:46` `_BY_TAG`; `:64` `_decode(kind, body)` (add `"text"`); `:75` `collect(h, tag, offset,
limit)` (matches `etag` then `rule[1] != name`; `ok = len(body) in widths`; state/`reason` at
`:123-128`, `reason` is `"length"` or None, add `"encoding"`); `:25` `LIMITS` text (add: ASCII
text is a reading, no code page, no owner claim); `:23` `ENCLOSING_LIMIT = 4`; `heapread.py:101`
`walk(h, cap=None)`; `:83` `_body(h, offset, length)`; `VALUE_LIMIT = 128` (`heapread.py:25`);
`heapnames.py:1333` `tag_name(tag, context)`, `:1327` `class_name`; `cli.py:492` `--tag` choices
(automatic). Summary `by_name` is index-based (`tests/test_read_heap_values_cases.py:364`): append
the row last (slot 8).

`## Files` (no new command, so no `no-such-command` list edit): `src/lvagent/heapvalues.py`;
`tests/test_read_heap_values_cases.py` (rules count 8 to 9, `by_name`, corpus counts at `:470`);
`tests/test_read_heap_values_cli.py`; `tests/heap_support.py:790` (rule table copy, add helper for
text rows); `docs/product/cli.md` (`read-heap-values` section, `:555-599`); the slice 13 spec file.

Tests: [fix] synthetic `OF__text` leaf under a `textRec` with bytes `x`, `\x00`, `a\nb`, 129 B, `\xe9`;
[env] add-normal rows 28/106/254/401 values `Pane`, `result`, `y`, `x`; corpus 3,608 + 5,407, decoded
8,858, raw 157; expected counts come from method 2 above, never from the command.

Refusals in force: slices 5 and 9 reasons and exit codes unchanged; **no new file-level reason**.
New row-level `reason` value `"encoding"` only. Gaps to carry: G2 (TypeID is not a type: no pinned
VCTP/DTHP source), G4 narrowed (labels read, other strings raw), plus code page, owner link,
label kind (above).
