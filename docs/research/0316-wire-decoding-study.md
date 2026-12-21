# 0316 Wire decoding study: `OF__compressedWireTable`

No LabVIEW was run. Every statement is a byte rule measured on files, or a parser reading; none is claimed to be LabVIEW's meaning of a wire. Scripts and raw output: `.session/artifacts/` (`scan.json`, `wire_corpus.txt`, `actor_core_signals.txt`, `cli_*.json`); scripts `.session/m/{lib,wire,vitable,stats}.py`.

## Sources

- pylabview readiness `status: ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1` (MIT), read via `os.environ['LABVIEW_ENVIRONMENT']`. `pylabview/LVheap.py` sha256 `379d6645839ade727257387be4529c47dcd6481cb7cf177ae11e782ec996a7f0` (equal to `heapnames.SOURCE_SHA256`), lines cited: `:102` `SL__arrayElement = -6`, `:242` `OF__lastSignalKind = 128`, `:286` `OF__objFlags = 172`, `:360` `OF__state = 246`, `:382` `OF__termList = 268`, `:560` `OF__compressedWireTable = 456`, `:752-754` `SL__term = 21`, `SL__fPTerm = 22`, `SL__signal = 23`, `:760,:778,:780` `SL__sRN`, `SL__prim`, `SL__iUse`. These are tag/class enum lines only: pylabview has no wire decoder (`0294` :25). Attribute labels -2 class, -3 uid, -5 elements: `src/lvagent/heapnames.py:22-29`.
- Product commands (main `d14415e9`, repo root, `PYTHONPATH=src python3 -B -m lvagent`): `read-heap-tree FILE --heap BDHb --expect-sha256 HEX --offset 1118 --limit 1` (Actor Core) and `--offset 4234 --limit 1` (Add Actor); `read-heap-refs FILE --heap BDHb --expect-sha256 HEX --limit 1000` (Actor Core). All exit 0 `read`; raw in `cli_*.json`. The tree command returned the same bytes as my script (below). The study's scan uses `heapread.walk`, `select_block`, `decompress` (`src/lvagent/heapread.py:101,249,224`) directly.
- Corpus: 415 `.vi/.vim/.ctl/.vit/.ctt` files of `actor-framework/` in the environment (read via `LABVIEW_ENVIRONMENT`). Files: `Core/ActorFramework/Actor/Actor Core.vi` sha256 `135d50e6...ec063c` (14,482 bytes; BDHb heap 15,739 bytes); `Providers/AddActor/Support/Add Actor.vi` sha256 `cf26809f...f77307` (40,837 bytes; heap 77,872 bytes). Heap offsets below are offsets in the decompressed heap, as `read-heap-tree` prints them.

## Question

Can `OF__compressedWireTable` bodies (tag 456) be decoded offline so that each `SL__signal` is tied to the `SL__term` entries it connects (source -> sinks)?

## Layout

An entry is a leaf (tag 456) in a signal; body length is 1 to 38 bytes. Measured on all 9,302 corpus entries (`n` = number of terminals in the signal's term list, see Linking):

| Offset | Field | Claim and evidence |
|---|---|---|
| 0 | `b0` | A point count: `b0 >= 2n-2` in 9,291 of 9,291 non-stub entries (a tree with `n` leaves needs `2n-2` points); `b0 == 2n-2` in 5,149 (5,070 form G with `b0`=2, 79 form T). Claim is the byte rule, not "points" in LabVIEW. |
| 1 | `f` | Flag byte over 9,293 bodies of 2+ bytes: 8 (7,993, all n=2), 0 (670, all n>=3), 4 (298), 1 (276), 2 (56). Meaning **not understood**; the 11 `f=1` entries that fit T have `OF__lastSignalKind` `83ff`/`c3ff`. |
| 2.. | form G (n = 2) | `2(b0-2)` varints. Varint: one byte below `0xff`, else `0xff` + big-endian u16 (338 of 12,728 values need it, e.g. `ff 01 2a` = 298). The first varint of every entry with items is 0 (1,912) or 1 (1,628). Values look like distances (0..~500). Pairing and units **not understood**. |
| 2.. | form T (n >= 3) | `b0-1` bytes section A (values 0-10; 0, 3, 5, 6, 8 most common; **not understood**), then `b0-1` varints. |
| - | form S | the one byte `01` (9 entries, all n = 2). |

Worked entries (heap offset of the entry; body offset; `read-heap-tree` gives the same offset and hex):

| File, signal uid | Entry idx, heap off, body off | Body | Reading under the rule |
|---|---|---|---|
| Actor Core, 2008 (n=2) | 1118, 6233, 6236 | `04 08 00 00 4b 13` | G: `b0`=4, `f`=8, varints 0, 0, 75, 19 |
| Actor Core, 2009 (n=2) | 1145, 6364, 6366 | `03 08 00 1e` | G: `b0`=3, `f`=8, varints 0, 30 |
| Actor Core, 664 (n=4) | 2630, 14244, 14247 | `07 00 08 06 06 00 03 03 32 56 3a 10 1e ff 01 21` | T: `b0`=7, `f`=0, A = 8 6 6 0 3 3, varints 50 86 58 16 30 289 |
| Actor Core, 277 (n=3) | 2887, 15509, 15512 | `05 00 08 05 00 03 12 57 0f 4a` | T: `b0`=5, A = 8 5 0 3, varints 18 87 15 74 |
| Add Actor, 5418 (n=4) | 4234, 23582, 23585 | `07 00 08 05 03 05 03 00 3c 7a 37 7a 6f 76` | T: `b0`=7, A = 8 5 3 5 3 0, varints 60 122 55 122 111 118 |
| Add Actor, 4099 (n=2) | 895, 4937, 4940 | `04 08 01 00 50 27` | G: `b0`=4, `f`=8, varints 1, 0, 80, 39 |

Form G versus T is chosen by `n` (T when `n >= 3`), and by exact length when `n = 2` (G first). Nothing in the bytes names a terminal: the table holds point counts and distances, not uids. Not understood: `f`, section A, the meaning of each varint (x/y, segment length, direction), the 11 `f=1` entries that fit T but have `n = 2`.

## Linking

The wire table is **not needed** to find a signal's terminals: the signal itself lists them. Measured rule (`wire.py`, `analyse_heap`):

1. A signal is an open BDHb entry with attribute -2 = 23 (`SL__signal`) holding one open `OF__termList` (attribute -5 = count), a leaf `OF__state`, the leaf `OF__compressedWireTable` and a leaf `OF__lastSignalKind` (4 of 47 in Actor Core also an `OF__objFlags`). All 9,302 corpus wire tables sit in such an entry; every one has exactly one term list.
2. Each child of that list is a leaf with attribute -3 = uid. The uid is the definition of an open entry with attribute -2 = 21 (`SL__term`, 17,900 refs) or 22 (`SL__fPTerm`, 1,578 refs, the front panel terminal as a diagram node). 19,478 of 19,478 refs resolve; none is missing.
3. The node of a `SL__term` is the entry holding the `OF__termList` that defines it (its position in that list is the terminal index); a `SL__fPTerm` is its own node. All 19,478 got a node.
4. Direction: the **first** uid listed is the source and the rest are sinks. Support: the first terminal has no bit of `0xC000` in its `OF__objFlags` (absent field counts as 0) and every later one has at least one, in 9,302 of 9,302 signals. List order and flag bits are separate fields, so their agreement is evidence for the rule; whether LabVIEW calls the first terminal a "source" is not tested.

Actor Core.vi: 47 of 47 signals tied, 0 untied, 28 nodes touched (full list `actor_core_signals.txt`). Labels are pylabview class names (`SL__` dropped), `#uid`, `.tN` = terminal index in that node's list; `[wt]` the wire table hex when longer than `0208`. `read-heap-refs` lists these 97 refs but its `owner` is the term list, `null` class, not the signal (`cli_refs_all.json`), so the signal must be found from `path`.

| signal uid | source (first listed) | sinks | `[wt]` |
|---|---|---|---|
| 2135 | sRN#1158.t2 | sRN#1158.t1 |  |
| 2113 | iUse#1693.t3 | sRN#1167.t3 |  |
| 2037 | iUse#1720.t2 | iUse#1693.t9 |  |
| 2032 | sRN#1167.t1 | aIndx#1667.t2 |  |
| 2008 | sRN#1167.t2 | iUse#1693.t11 | 040800004b13 |
| 2024 | prim#1647.t0 | prim#1659.t1 |  |
| 2017 | prim#1659.t0 | aIndx#1667.t0 |  |
| 2009 | aIndx#1667.t1 | iUse#1693.t7 | 0308001e |
| 1641 | sRN#1167.t0 | iUse#1720.t11 |  |
| 1376 | sRN#1199.t0 | sRN#1199.t1 |  |
| 1339 | sRN#1199.t2 | sRN#1199.t3 | 0308004b |
| 802 | dynIUse#227.t2 | sRN#1205.t4 |  |
| 1249 | sRN#1205.t0 | dynIUse#227.t8 |  |
| 1273 | dynIUse#227.t3 | sRN#1205.t3 | 03080011 |
| 1261 | sRN#1205.t2 | dynIUse#227.t11 | 040801001508 |
| 1237 | dynIUse#227.t0 | sRN#1205.t1 |  |
| 1245 | select#1187.t3 | sRN#574.t6 | 0304002a |
| 1218 | select#1187.t1 | sRN#574.t3 |  |
| 1190 | select#1187.t4 | sRN#574.t4 |  |
| 1177 | dynIUse#85.t2 | select#1187.t2 |  |
| 1123 | dynIUse#85.t0 | select#1187.t0 |  |
| 686 | sRN#574.t5 | dynIUse#85.t6 | 03080117 |
| 620 | sRN#574.t2 | dynIUse#85.t11 |  |
| 607 | sRN#574.t1 | dynIUse#85.t10 |  |
| 782 | sRN#560.t7 | sRN#560.t4 |  |
| 675 | sRN#560.t1 | sRN#560.t6 | 04080000714f |
| 831 | sRN#560.t0 | sRN#560.t3 |  |
| 854 | select#265.t3 | sRN#77.t5 |  |
| 812 | select#265.t4 | sRN#77.t1 |  |
| 762 | select#265.t6 | sRN#77.t3 |  |
| 753 | iUse#472.t0 | select#265.t0 |  |
| 86 | iUse#472.t4 | select#265.t5 | 03040014 |
| 222 | sRN#77.t2 | iUse#472.t11 |  |
| 213 | iUse#472.t2 | select#265.t2 | 040801000c08 |
| 225 | sRN#77.t4 | select#265.t1 | 04080100404f |
| 2094 | commentNode#1120.t1 | whileLoop#43.t4 |  |
| 664 | sRN#596.t2 | nMux#643.t0, whileLoop#43.t2, commentNode#1120.t0 | 070008060600 |
| 834 | whileLoop#43.t3 | sRN#596.t1 |  |
| 718 | whileLoop#43.t1 | sRN#596.t3 |  |
| 480 | nMux#643.t1 | whileLoop#43.t0 |  |
| 756 | sRN#590.t2 | sRN#590.t3 |  |
| 578 | sRN#590.t0 | sRN#590.t1 |  |
| 277 | select#354.t1 | fPTerm#332.t0, iUse#120.t8 | 050008050003 |
| 611 | iUse#120.t3 | fPTerm#521.t3 |  |
| 593 | select#354.t3 | iUse#120.t11 |  |
| 393 | fPTerm#403.t2 | select#354.t2 |  |
| 335 | fPTerm#390.t1 | select#354.t0 |  |

## Corpus check

`wire.py` over the 415 files (3 s; raw `wire_corpus.txt`). Save-version words (`vers` raw hex, first per file): `20008000` (278 files), `20018007`/`20018000` (117), `21008000`/`21018002`/`21018006` (18), `24...` (2). FPHb: no wire table in any file.

| Count | Value |
|---|---|
| Files with a BDHb wire table | 391 of 415 (24 BDHb heaps have none; no framing failure) |
| Wire table entries / signals holding one | 9,302 / 9,302 |
| Parsed exactly by the rule | 9,300 (G 8,610; T n>=3 670; T n=2 11; S 9) |
| Failures | 2, reason "T: length does not fit" (n=3): `Dummy Read Attributes.vi` signal 222 `060203000805000003953b010fff0107`; `Missing VIs or controls on LV project.vi` signal 769 `08010108000100000100580309131b0b0d` |

Parse failures by save version: one in a `20008000` file, one in a `21018006` file, none in the other 7 groups (`ver.py`). The rule was fitted on this same corpus (no held-out set), and exact length is a weak check by itself; the checks below do not use the rule:

- Every terminal in at most one signal of its file: 19,478 refs, 0 terminals in two or more signals.
- 19,478 of 19,478 term uids have exactly one definition entry (class 21 or 22).
- `OF__termList` attribute -5 equals its child count: 17,954 of 17,954 lists (node lists and signal lists).
- Source rule: first listed terminal has `objFlags & 0xC000 == 0` and later ones non-zero: 9,302 of 9,302 (bit 0x8000 alone fits only 4,906 of the 5,070 signals whose terminals are all class 21; sinks with `0x4000` instead account for the rest, `flag2.py`; I chose the mask after seeing this, so it is fitted).
- Wire table `b0 >= 2n-2` against the term list: 9,291 of 9,291.
- Not a check, a caution: 640 signals have two terminals on the same node (Actor Core 2135: `sRN#1158.t2 > sRN#1158.t1`); a loop-back is plausible but unverified.

## Verdict

decodable (for connectivity, not for the table's own fields)
- Source -> sinks and the terminal's node are read from the signal's term list and the terminals' `OF__termList` position: 9,302 of 9,302 signals tied, 0 untied, source rule agrees with `objFlags` in all (fitted mask); 0 terminals in two signals.
- The wire table body adds routing numbers only: its framing parses exactly in 9,300 of 9,302 (rule fitted on the corpus), but `f`, section A and the pairing of varints are not understood, and no terminal uid occurs in it.
- Untested: that "first listed = source" is what LabVIEW means; held-out files (one `.vi` family, 2020-2024 save versions only); `.vim`/`.ctl` have no wire tables here.
- Next question if geometry is wanted: what `f` and section A encode; that needs a LabVIEW-made pair of VIs differing in one wire (not available; no session runs LabVIEW).

## Candidate slice

Command `read-heap-wires FILE --heap BDHb --expect-sha256 HEX [--offset N] [--limit N]` (FPHb: `usage`). Slice 1 object plus `heap_wires`, one pass of `heapread.walk` like `heaprefs.collect`.
- Keys: `rule` (the four Linking steps as words), `summary` {`signals`, `terminal_refs`, `tied`, `untied`, `source_flag_agree`, `wire_forms` {`G`,`T`,`S`,`unparsed`}}, `signals` page of {`index`, `offset`, `uid`, `terminals` [{`uid`, `role` source|sink, `class_name`, `node` {`index`, `uid`, `class_name`}, `term_index`, `obj_flags`, `state` resolved|unresolved}], `wire_table` {`offset`, `length`, `hex`, `form`, `b0`, `f`}}. No varint is given a meaning; the limits text says byte rule, not LabVIEW's.
- Cost: O(entries) time; memory O(term definitions + signals); the slice 9 entry cap; page limit 1 to 1000 signals; hex of at most 64 bytes (maximum seen 38).
- Test values (Actor Core `135d50e6...ec063c`): 47 signals, 97 terminal refs, 0 untied; signal 2008 source `sRN#1167.t2`, sink `iUse#1693.t11`, entry 1118, wire table `040800004b13` form G `b0` 4; signal 664: 4 terminals, form T, entry 2630; signal 277: 3 terminals, entry 2887; signal 2024 flags `0x1000`/`0x5000`. Add Actor.vi entry 4234 form T `b0` 7. Corpus: 391 files, 9,302 signals, 2 `unparsed`.
- Refusals: as slice 11 (`heap-block-missing`, `original-hash`, ...); an unresolved uid is a row state, not a refusal. Open for the spec: whether the 640 same-node signals need a flag.
