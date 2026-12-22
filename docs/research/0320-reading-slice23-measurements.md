# Reader slice 23: Refnum 0x70 constants (measurements)

Source: corpus `BDHb` `OF__ConstValue` rows, #1439 artifacts (`1439-refnum-rows.jsonl`, 135 rows;
`1439-pylabview-refnum.json`, 133 entries), checked in #1444: all 83 file hashes match, and 2 direct rows
re-read with `read-heap-values --types` have identical body hex, flat index and `type-not-scalar`.
pylabview readiness: `ready`, 5f20e23d. No LabVIEW was run; these are byte rules, not LabVIEW meaning.

## Coverage

| refnum kind (u16; pylabview name) | direct | TypeDef (0xF1/0x70) | cluster elements | files (direct) |
|---|---|---|---|---|
| 30 `UDClassInst` (class constant) | 64 | 0 | 2 rows | 48 |
| 8 `LVObjCtl` (control refnum) | 64 | 0 | 3 rows | 39 |

- All 128 direct rows are `type-not-scalar` today. 171 = 128 (0x70) + 37 (Array) + 6 (Variant), so no
  `type-not-scalar` row is a TypeDef of a Refnum: TypeDef coverage in this corpus is zero.
- 7 `element-unread` cluster rows hold a 0x70 element. 5 become readable: `Actor Registry.vi` rows 7, 9
  (kind 30 + 5 String) and `Clean Up Panel.vi` rows 0, 5, 8 (kind 8 + 2 Int32). 2 also hold an Array and stay
  unread: `Obtain Priority Queue.vi` row 2, `Actor Registry.vi` row 0.
- Heaps: `BDHb` only. Other refnum kinds: no constant rows in the corpus.

## Layout

Descriptor at `parsed.offsets[i]`: `[u2p2 size][u8 flags][u8 0x70][u16 BE kind][kind payload][label if
flags&0x40]`. **Only the u16 kind is needed to read a body**; the rest of the payload stays undecoded.
(Kind 30 payload: `u16 0`, u8 length, name parts, pad. Kind 8: u16 client count, clients, u16 control code,
u16 item flag, ...; `LVdatatyperef.py:582`, `:1126`.)

**Kind 8 body** (`LVdatafill.py:1318` `DataFillSimpleRefnum`): u32 BE. All 64 direct bodies are five zero
bytes, i.e. the existing zero form (width 4, body_width 5) of `_reading`. A cluster element is exactly 4 bytes.

**Kind 30 body** (`LVdatafill.py:1573` `DataFillUDClassInst.initWithRSRCParse`):

```
u32 BE n                      observed n = 1 only
u8 L, L name bytes            parts [u8 len][bytes] ..., then one 0x00 terminator, inside L
zero pad                      until 1+L is a multiple of 4
n x 4 x u16 BE version        observed 0.0.0.0 only
(n x [u32 len][bytes])        absent when n == 1 and version is 0.0.0.0 (pylabview; data never observed)
```

Size = `4 + round4(1 + L) + 8`. Parts: 2 (library, class) in 58 direct rows, 1 (class) in 6. Padding 0-3
all occur. Largest direct body 64, so `BODY_KEEP` 256 suffices; cluster bodies are at most 84.

## Second method

pylabview 5f20e23d (#1439 artifact) against a separate strict parser written here (`.session/m/check.py`):

- Kind 30, 64/64 direct: consumed length equals body length; level count, versions, empty data list and name
  bytes agree. No disagreement.
- Kind 8, 64/64 direct: value 0, consumes 4 of 5 bytes (the fifth is the zero form, as for scalars).
- The 5 remaining pylabview entries are the 5 readable cluster rows: it consumes the refnum element only
  (64 bytes of 84; 4 of 12 or 13), equal to the prototype element sizes.
- The pylabview entries carry file basename, not path; 11 ids repeat, so match by id, kind, length and name.
- Untested by either: n = 0, n > 1, nonzero version, per-level data, nonzero kind-8 value.

## Choice

Read **both kinds (8 and 30), direct, through a TypeDef, and as cluster elements**, in one slice (+128 direct,
+5 cluster rows). One spec under 25 KB is enough; no smaller slice is needed.

- TypeDef of a Refnum: same rule through the existing typedef path; zero corpus rows, synthetic tests only.
- Other kinds, or a descriptor payload shorter than 2 bytes: stay `type-not-scalar` (direct) or `element-unread`
  (element). No corpus rows.
- Kind 30 accepts only the observed shape: n = 1, every part length >= 1, parts consume L with one final 0x00,
  zero pad, version 0.0.0.0, no byte left. Anything else (n = 0, n > 1, a version with data, five zero bytes)
  is `layout-mismatch`.
- Kind 8 follows the fixed-width rule: 4 bytes, or five zero bytes; else `width-mismatch`.
- Left: Array `0x40` (37 direct rows; 2 cluster rows also need it), LVVariant `0x53` (6), Picture element (1).

Proposed readings (no new row field or reason):

- kind 8: `{"form": "control-refnum", "width": 4, "body_width": 4|5, "value": u32}`
- kind 30: `{"form": "class-refnum", "width": W, "body_width": W, "value": {"names": [text item, ...],
  "version": [0, 0, 0, 0]}}`, names as `_text_item` (`{"length","text"}`, `hex` when not ASCII).

Corpus after: const readings 1010 -> 1143; `type-not-scalar` 171 -> 43; `element-unread` 16 -> 11 (10 Array,
1 Picture); all 133 new readings are `raw` rows.

## Cost

- One 2-byte look at a descriptor already located; one linear pass over a body <= 256 (direct) or <= 4096
  (cluster). No new cap: a part is at least 2 bytes, so a direct row has at most 127 parts, below the existing
  Path worst case. Reading the 83 affected files once took 0.7 s.
- Product: `heapvalues.py` only (about 40 lines) plus the `cli.md` section. Tests: K cases, F cli file, edits
  listed below.

## Test values

`BDHb`, `--types`; paths under the cache root; `ref` is the row's `ref`.

1. `actor-framework/Core/AFDebug/Protected Actor Handle/Create.vi`
   sha256 `db36d5bd7bc2bff36abfb0a549bb089d8b97402378518d68f3ca16106cf9ee28`, ref 21 (flat 11, 0x70):
   class-refnum, width 60, names `AF Debug.lvlib`, `Protected Actor Handle.lvclass`.
2. `actor-framework/Core/ActorFramework/Batch Msg/Send Batch.vi`
   sha256 `32410a37063b98a97c2f10bf360c524bbc360d0c3a81d373a76fae475e750da8`, ref 50 (flat 29):
   class-refnum, width 32, names `Batch Msg.lvclass`.
3. `actor-framework/Core/ActorFramework/Actor/Launch Actor Core.vi`
   sha256 `b86ebb66c9c47c1725329e693e611f82e6d6aa08dd445b70525875291894d03d`, ref 174 (flat 31):
   control-refnum, width 4, body_width 5, value 0.
4. `actor-framework/Core/ActorFramework/tracing/Support/Actor Registry.vi`
   sha256 `d05b27ff3bb9e407b17ea60df98bb456e9118046558ae024a7d3bebdf7dbd3f0`, ref 1159 (page offset 1000 at
   limit 200; flat 9, TypeDef of Cluster): cluster width 84; element 0 class-refnum `Actor Framework.lvlib`,
   `Message Enqueuer.lvclass` (64 bytes), then 5 empty Strings.
5. `actor-framework/Providers/MessageMakerProvider/_Message Maker/_support/Clean Up Panel.vi`
   sha256 `0deb784619447fb70b2a72d52cf2c815e80ebe56564817f64cc63aa92fd9919a`, ref 316 (flat 50, 0x50):
   cluster width 12, body_width 13; control-refnum 0, int32 0, int32 0.

Unchanged: `.../Message Priority Queue/Obtain Priority Queue.vi` ref 378 stays `element-unread` (Array).

## Design facts

Reuse in `src/lvagent/heapvalues.py` (no other product file):

- `_FORMS` :73 `code -> (form, width, fmt)`. A pseudo code `0x7008: ("control-refnum", 4, ">I")` gives
  `_reading(code, body)` :265 and `_piece(code, body, pos)` :413 the kind-8 rule unchanged. A pseudo code
  `0x701E` needs a branch in both (size `4 + round4(1+L) + 8`, None if it does not fit).
- `_descriptor(parsed, index) -> (code, flags, payload)` :355; kind = `payload[0:2]`.
- TypeDef: `_nested_start(payload)` :323 then `typelist._u2p2(payload, start, ..)`; nested payload is
  `payload[start+field+2:]` (as :373-374). `_typedef(payload) -> (typedef, inner, reason)` :292.
- `_plan_cluster(parsed, index, level, plan)` :363; element branch :397-409 picks `read_code` (keep `type_code` 0x70).
- `attach_types` :479; direct and TypeDef call sites :520-533 pass `_reading(code, short)`, `BODY_KEEP` 256 :82.
- `_text_item(raw)` :221.
- `CONST_LIMITS` :42 gains one sentence (first 2 bytes of the Refnum payload are read; two kinds; no meaning
  claimed). Last `TYPES_NOTES` item :64-67 is replaced.

Reasons in force: `type-unresolved`, `type-not-scalar`, `width-mismatch`, `boolean-range`, `float-nonfinite`,
`typedef-layout`, `layout-mismatch`, `body-too-long`, `cluster-layout`, `element-unread`.

## Files

Product: `src/lvagent/heapvalues.py`; `docs/product/cli.md` (append `## Reading slice 23: refnum constants`).
New: K cases and F cli test files. Existing tests (under `tests/test_read_heap_`):

- `constants_cases.py`: :215 -> (1143, 447, 230); :217 43; :218 1143; :219 (459, 684).
- `strings_cases.py`: :26 47; :98 1143; :99-100 add 128 refnum; :108 43.
- `cluster_cases.py`: :161 {None: 47, element-unread: 11}; :163 47; :164 19; :165 28; :171 (26, 21);
  :181 `endswith` -> `assertIn`; :206 47; :207 {0x40: 10, 0x33: 1}; `Vctp.structure`/`walk`/`leaves_of`
  :73-111 must read kinds 8 and 30.
- `typedef_cases.py`: :22 cluster 28; :81 {None: 100, element-unread: 7}; :82 100.
- `cluster_cli.py`: :33 `LAST_NOTE`; :341-342 `endswith` -> `assertIn`; :355 `headings[-2]` -> -3.
- `typedef_cli.py`: :27 `LAST_NOTE`; :281 -3 -> -4. `strings_cli.py`: :28 `CONST_LIMITS`, :44, :295 -4 -> -5.
- `constants_cli.py`: :47 note, :49 `CONST_LIMITS`, :444 -5 -> -6. `types_cli.py`: :42, :294 -6 -> -7.
- `wires_cli.py`: :462 `headings[-1]` -> -2.
- Unaffected: synthetic 0x70 in `constants_cli`, `strings_cli`, `cluster_cli` :219-222 (empty payload, no kind);
  `constants_cases` E2 (`PYLABVIEW_CODES`; refnum values are not compared).
