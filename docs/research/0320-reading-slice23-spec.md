# Reader slice 23: Refnum 0x70 constants (spec)

Citations `M§<section>` point to `docs/research/0320-reading-slice23-measurements.md`.

## Scope

`read-heap-values --types` reads Refnum (`0x70`) constants of kinds 8 (control refnum) and 30 (class
constant): direct rows, through a TypeDef (`0xF1`) and as Cluster elements (M§Choice). No new command, flag,
row field, `reading_reason`, refusal or exit code; output without `--types` is byte-identical; a bad constant
is a `reading_reason` value, never a refusal (issue #1445 Context).

Corpus effect (M§Coverage, M§Choice), all `BDHb`: 128 direct rows (64 per kind) and 5 Cluster rows (2 hold
kind 30, 3 hold kind 8) gain a reading; const readings 1010 -> 1143, `type-not-scalar` 171 -> 43,
`element-unread` 16 -> 11 (10 Array, 1 Picture); all 133 new readings are `raw` rows.

Out: other refnum kinds, Array `0x40`, LVVariant `0x53`, Picture, any LabVIEW meaning.

## Interface

### Reading shape (M§Choice)

- kind 8: `{"form": "control-refnum", "width": 4, "body_width": 4|5, "value": u32}`
- kind 30: `{"form": "class-refnum", "width": W, "body_width": W, "value": {"names": [item, ...],
  "version": [0, 0, 0, 0]}}`; `item` is `_text_item(part)`: `{"length", "text"}`, `text` null plus `hex` when
  not ASCII.

A Cluster element keeps `type_code` `0x70` (or `0xF1`), its `typenames.label` and `reading_reason` null.

### Descriptor and bodies (M§Layout)

Descriptor: `[u2p2 size][u8 flags][u8 0x70][u16 BE kind][kind payload][label if flags&0x40]`. Only the kind
(payload bytes 0..2) is read; the rest stays undecoded.

- Kind 8 body: u32 BE.
- Kind 30 body: `[u32 BE n][u8 L][name block, L bytes][zero pad until 1+L is a multiple of 4][4 x u16 BE
  version]`. Name block: parts `[u8 len][len bytes]`, then one `0x00`, all inside L. Size is
  `4 + round4(1+L) + 8`.

### Procedure

Kind 8 (M§Choice, fixed-width rule): body 4 bytes, or five zero bytes (value 0); else `width-mismatch`.

Kind 30 (M§Choice, observed shape only). `body is None` -> `body-too-long`. Otherwise each of these, when
false, gives `layout-mismatch`:

1. `len(body) >= 5` and `len(body) == 4 + round4(1+L) + 8`, `L = body[4]`.
2. `n == 1` (u32 at 0).
3. In the name block: `L >= 1`; from position 0, while `pos < L-1`: `len >= 1` and `pos + 1 + len <= L-1`;
   then the last block byte is `0x00`. At least one part (M§Layout: 1 or 2 observed; rejecting zero parts is
   this spec's reading of "observed shape only", see `## Gaps`).
4. The pad bytes are zero.
5. The 8 version bytes are zero.

There is no five-zero-byte form for kind 30. No part-count cap.

### Reuse and new code, `src/lvagent/heapvalues.py` (M§Design facts)

- `_FORMS` :73 gains `0x7008: ("control-refnum", 4, ">I")` (a pseudo code; descriptor codes are one byte).
  `_reading` :265 and `_piece` :413 then apply the kind-8 rule unchanged.
- New helper beside `_descriptor` :355: `_read_code(code, payload)` returns `0x7008` or `0x701E` when
  `code == 0x70` and `bytes(payload[:2])` is `00 08` or `00 1e`; else `code` (so a short payload or another
  kind keeps `0x70`).
- `_reading` :265: a `0x701E` branch (procedure above) before the `_FORMS` lookup.
- `_piece` :413: a `0x701E` branch: fewer than 5 bytes left -> None; width `4 + round4(1+L) + 8`,
  `L = body[pos+4]`; None when it does not fit (`_walk` then gives `layout-mismatch`).
- Nested payload of a TypeDef: `_nested_start(payload)` :323, `field = typelist._u2p2(payload, start, ..)[1]`,
  nested payload `payload[start+field+2:]` (as :373-374). Use it only after `_typedef` :292 succeeded.
- `_plan_cluster` element branch :397-409: `read_code = _read_code(inner, p)`, `p` the element's payload, or
  the nested payload for a TypeDef; a node is readable when `read_code` is in `_FORMS` or in
  `(0x30, 0x32, 0x701E)`; `type_code` stays the descriptor's code.
- `attach_types` :479, call sites :520-533: direct row `_reading(_read_code(code, payload), short)` with
  `payload` from `_descriptor(parsed, flat)`; TypeDef row the same with `inner` and the nested payload.
  `BODY_KEEP` 256 and `CLUSTER_KEEP` 4096 are unchanged.

### Fixed texts

`CONST_LIMITS` :42 gains, at its end, exactly (leading space included):

```
 Except for the kind, its first 2 bytes, a Refnum descriptor payload (also one nested in a TypeDef or a Cluster) is not decoded; a Refnum constant of kind 8 is read as a 4-byte big-endian number and one of kind 30 as the parser's byte rule of name parts and a version; no LabVIEW meaning of the refnum, the class, the names or the version is claimed, and other kinds are not read.
```

The last `TYPES_NOTES` item :64-67 becomes exactly:

```
reading is null unless the type code is a fixed-width scalar, a String, a Path, a Refnum of kind 8 or 30, or a TypeDef whose inner type is one of these (typedef-layout when the descriptor does not fit) and the body matches its layout; a Cluster, or a TypeDef whose inner type is a Cluster, is read when every element is one of these or a Cluster (element-unread when one is not, cluster-layout when the descriptor does not fit)
```

`docs/product/cli.md`: append `## Reading slice 23: refnum constants` stating the two forms, the procedure and
reasons above, the corpus effect, and containing the words `--types`, `control-refnum`, `class-refnum`,
`layout-mismatch`, `type-not-scalar`, `No LabVIEW`.

## Refusals

No new refusal or exit code. `reading_reason` (M§Design facts, M§Choice):

| reason | status | for refnums |
|---|---|---|
| `type-unresolved` | in force | unchanged |
| `typedef-layout` | in force | a TypeDef of a Refnum that does not fit |
| `cluster-layout` | in force | unchanged |
| `type-not-scalar` | narrower | only other kinds, or payload < 2 bytes |
| `element-unread` | narrower | same, as an element |
| `body-too-long` | in force | kind 30 direct body > 256; a Cluster body > 4096 |
| `width-mismatch` | in force | kind 8 body not 4 or five zero bytes (including > 256) |
| `layout-mismatch` | in force | kind 30 shape; an element that does not fit |
| `boolean-range`, `float-nonfinite` | in force | not applicable |

Precedence, direct: `type-unresolved`, `typedef-layout`, `type-not-scalar` (kind), `body-too-long` (kind 30),
then shape. Cluster: `cluster-layout`/`typedef-layout` of the plan, `element-unread`, `body-too-long`, the
first failing element, then the trailing-bytes `layout-mismatch` (as now in `_cluster_row`).

## Cost bound

One 2-byte look at a descriptor already located and one linear pass over a body <= 256 (direct) or <= 4096
(Cluster). No new cap: a part is at least 2 bytes, so a direct row has at most 127 parts, below the existing
Path worst case (M§Cost). Reading the 83 affected files once took 0.7 s (M§Cost).

## Tests

### `tests/test_read_heap_refnum_cases.py` [env] (M§Test values)

Class-level skip: one `TestCase`, `setUpClass` calls `constants_cases.require_environment()`. `BDHb`,
`--types`, paths under the cache root, rows by `ref`; each file's sha256 is asserted first. `AF` =
`actor-framework/Core/ActorFramework`.

- K1 `actor-framework/Core/AFDebug/Protected Actor Handle/Create.vi`
  (`db36d5bd7bc2bff36abfb0a549bb089d8b97402378518d68f3ca16106cf9ee28`), ref 21 (flat 11): class-refnum,
  width 60, names `AF Debug.lvlib`, `Protected Actor Handle.lvclass` (M§Test values 1).
- K2 `AF/Batch Msg/Send Batch.vi` (`32410a37063b98a97c2f10bf360c524bbc360d0c3a81d373a76fae475e750da8`),
  ref 50 (flat 29): class-refnum, width 32, names `Batch Msg.lvclass` (M§Test values 2).
- K3 `AF/Actor/Launch Actor Core.vi` (`b86ebb66c9c47c1725329e693e611f82e6d6aa08dd445b70525875291894d03d`),
  ref 174 (flat 31): control-refnum, width 4, body_width 5, value 0 (M§Test values 3).
- K4 `AF/tracing/Support/Actor Registry.vi`
  (`d05b27ff3bb9e407b17ea60df98bb456e9118046558ae024a7d3bebdf7dbd3f0`), ref 1159 (page offset 1000, limit
  200; flat 9): TypeDef of Cluster, width 84; element 0 class-refnum, width 64, names
  `Actor Framework.lvlib`, `Message Enqueuer.lvclass`; then 5 empty Strings (M§Test values 4).
- K5 `actor-framework/Providers/MessageMakerProvider/_Message Maker/_support/Clean Up Panel.vi`
  (`0deb784619447fb70b2a72d52cf2c815e80ebe56564817f64cc63aa92fd9919a`), ref 316 (flat 50): cluster width 12,
  body_width 13; control-refnum 0, int32 0, int32 0 (M§Test values 5).
- K6 `AF/Message Priority Queue/Obtain Priority Queue.vi`, ref 378: still `element-unread` (M§Test values;
  no sha256 is given there).
- K7 corpus totals over every `BDHb` const row: 64 direct `control-refnum` and 64 `class-refnum`; 5 Cluster
  rows with a refnum element gain a reading (`Actor Registry.vi` rows 7, 9; `Clean Up Panel.vi` rows 0, 5, 8);
  all 133 are `raw`; every `class-refnum` version is `[0,0,0,0]`; direct names have 2 parts in 58 rows and 1
  in 6 (M§Coverage, M§Layout, M§Choice). The row numbers are the measurement's listing numbers, not `ref`;
  assert the count per file.

### `tests/test_read_heap_refnum_cli.py` [fix] (synthetic; rules from M§Layout, M§Choice)

Descriptors with `base.desc(0x70, payload=...)` (`constants_cli`), Clusters with `cluster()`, TypeDefs with
`typedef(parts, tail=base.desc(0x70, payload=...))`. `K8 = 00 08`, `K30 = 00 1e`.
`P1 = 00000001 03 01 43 00 0000000000000000` (16 bytes, one part `C`).

- F1 kind 8: `00000007` -> value 7, width 4, body_width 4; five zeros -> value 0, body_width 5.
- F2 kind 8 `width-mismatch`: 3 bytes; `0000000001`; 6 zeros; 257 bytes.
- F3 kind 30 accepted: `P1` -> names `[{"length":1,"text":"C"}]`, width 16, body_width 16; pads for part
  lengths 1, 2, 3, 4 (sizes 16, 20, 20, 20); two parts `AB`, `C` (size 20); part `ff` -> `text` null, `hex`.
- F4 kind 30 `layout-mismatch`, one case each: empty body; 4 bytes; five zeros; `n` 0; `n` 2; `L` 0; `L` 1
  (no part); part length 0; part overrun; last block byte not zero; nonzero pad; nonzero version; one extra
  byte; one byte short.
- F5 `body-too-long`: a well-formed kind 30 body of 260 bytes (one part of 245 bytes); 257 zero bytes.
  A 256-byte body (one part of 241 bytes) is read.
- F6 `type-not-scalar`: kind `00 01`; payload empty; payload 1 byte; each also inside a TypeDef.
- F7 TypeDef of kind 8 and of kind 30: the inner reading, `typedef.inner_code` `0x70`.
- F8 Cluster: int32, kind 30, kind 8, TypeDef of kind 8, nested Cluster with a kind 30: all read with no
  padding, `type_code` kept. Failures: other-kind element -> `element-unread`; truncated kind 30 element and
  `n` 2 element -> `layout-mismatch`.
- F9 the last `TYPES_NOTES` item and the new `CONST_LIMITS` sentence equal the exact texts above; the last
  `cli.md` heading is the new one and the section has the listed words; without `--types` no row has `type`.

### C11 suite counts (baseline: issue #1445 Acceptance)

With `k` = test methods in the cases file (one class) and `f` = test methods in the cli file: without the
environment Ran `923 + f`, skipped 81 (80 + the one skipped class, whose `k` methods are not run); with it Ran
`987 + f + k`. The report gives `f`, `k` and both observed totals.

## Files

Closed list (M§Files, checked by Grep of `type-not-scalar`, `element-unread`, `CONST_LIMITS`, `NOTES`,
`LAST_NOTE`, `headings[-` over `tests/`).

Product: `src/lvagent/heapvalues.py`; `docs/product/cli.md`. New: the two test files above.

Existing edits (`tests/test_read_heap_` + name; match by text if a line moved):

- `constants_cases.py`: :215 -> `(1143, 447, 230)`; :217 `type-not-scalar` 171 -> 43; :218 -> 1143; :219 ->
  `(459, 684)`.
- `strings_cases.py`: :26 -> 47; :98 -> 1143; :99-100 add 128 refnum readings; :108 `type-not-scalar` 43.
- `cluster_cases.py`: :161 `{None: 47, "element-unread": 11}`; :163 -> 47; :164 -> 19; :165 -> 28; :171 ->
  `(26, 21)`; :181 `endswith` -> `assertIn`; :206 -> 47; :207 `{0x40: 10, 0x33: 1}`;
  `Vctp.structure`/`walk`/`leaves_of` :73-111 must read kinds 8 and 30 (their own parser, not product code).
- `typedef_cases.py`: :22 cluster count 28; :81 `{None: 100, "element-unread": 7}`; :82 -> 100.
- `cluster_cli.py`: :33 `LAST_NOTE`; :341-342 `endswith(NEW_SENTENCE)` -> `assertIn`; :355 `headings[-2]` ->
  `headings[-3]`.
- `typedef_cli.py`: :27 `LAST_NOTE`; :281 `headings[-3]` -> `[-4]`.
- `strings_cli.py`: :28 `CONST_LIMITS`; :44 `LAST_NOTE`; :295 `headings[-4]` -> `[-5]`.
- `constants_cli.py`: :47 `NOTES` item; :49 `CONST_LIMITS`; :444 `headings[-5]` -> `[-6]`.
- `types_cli.py`: :42 `NOTES` item; :294 `headings[-6]` -> `[-7]`.
- `wires_cli.py`: :462 `headings[-1]` -> `headings[-2]`.

Other Grep hits are unaffected: synthetic `0x70` cases have no kind payload (`constants_cli` :267-269,
`strings_cli` :186-201, `cluster_cli` :219-222, :249-250); `typedef_cli` :109, :134 have inner `0xEE` and
`0xF1`; assertions that compare with the module constants or `base.NOTES` follow the edits above
(`typedef_cli` :264-270, `strings_cli` :254-258, `cluster_cli` :338-345, `cluster_cases` :176, `types_cli`
:153); `cluster_cases` :190, :256 cover rows still unread; doc-word lists (`constants_cli` :447,
`strings_cli` :298, `typedef_cli` :284, `cluster_cli` :357) read their own sections. `constants_cases` E2
(`PYLABVIEW_CODES`) does not compare refnum values (M§Files). No hit outside `test_read_heap_*` for
`headings[-`, `CONST_LIMITS`, `LAST_NOTE`, `element-unread`, `type-not-scalar`; `NOTES` in the type-list and
link-entries tests are other modules' constants.

## Gaps

- No LabVIEW was run; these are byte rules, not LabVIEW meaning.
- Not observed, so untested by either parser: n = 0, n > 1, nonzero version, per-level data, nonzero kind-8
  value (M§Second method). The reader rejects all but the last; a nonzero kind-8 value is given as a number.
- TypeDef of a Refnum: zero corpus rows, synthetic tests only (M§Coverage, M§Choice).
- Rejecting a kind 30 name block with no part is a choice of this spec; M§Choice does not state a minimum.
- `FPHb` and other refnum kinds have no constant rows in the corpus (M§Coverage).
- K7's per-file counts were not re-derived here.
