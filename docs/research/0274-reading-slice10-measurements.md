# Reading slice 10: measurements for the heap alignment spec (iteration 0274, task #1223)

Spec: `docs/research/0274-reading-slice10-spec.md`. Repository HEAD when measured: `8d643358`. No LabVIEW was run; every statement is about bytes and a parser's framing, not LabVIEW behaviour. Scripts: Appendix A (aligner) and the session's prototype files (not committed).

## 1. Pinned inputs

| Input | sha256 |
|---|---|
| `docs/research/poc/pair/fixtures/pins.json` | `44bd3e1e00ce87c16d1eecaccba0b32ca8533d213323f3f30c14024d922779e0` |
| `docs/research/poc/pair/findings-0105.md` | `9c83fadeacb4094ae37de2b309c16d4543f95f533cd1f65508d298e1bec80b45` |
| `src/lvagent/heapread.py` | `ca20e0fa014b3b518f4d8d832cd2e3251ad1385c04304e4fdaf7e9bfb7da3f57` |
| `docs/research/0270-reading-slice9-spec.md` | `aefd2309f7168d0cfeaecfcfc91057ddbae1a0b0252e59550e77fbc96dab923b` |
| `docs/research/0262-reading-slice6-spec.md` | `57b8c89a46fa13fa2a8bbc7eec66973800c9c56480f9de6328f369e6e471fd59` |

The eight owner pairs are the pairs of `findings-0105.md` (four logic pairs, four save-setting pairs). Every file sha256 below equals its `pins.json` entry (checked by the script: `pins ok` below).

pins ok: 8 of 8 file hashes equal `pins.json`.

## 2. Owner pairs: positional and aligned counts

Definitions. *byte positional*: differing byte positions of the two decompressed heaps (shorter heap's tail counted), as `findings-0105.md` counts them; *entry positional*: entries compared by index on (scope, tag, size_spec, attributes, body), length difference added; *rows*: the aligned result of the spec (nodes, not entries); *not equal L/R*: left/right entries that are in a `left_only`/`right_only`/`moved` subtree or are an own entry of a `changed` node that differs from its partner; *difflib L/R*: `difflib.SequenceMatcher(None, keysL, keysR, autojunk=False)` over the entries' (scope, tag, size_spec, attributes, body) tuples, unmatched entries per side. `agree` = aligned not-equal counts equal difflib counts on both sides.

| Pair (left → right) | heap | entries L/R | byte pos. | entry pos. | rows (changed/left_only/right_only/moved) | not equal L/R | difflib L/R | agree |
|---|---|---|---:|---:|---|---|---|---|
| add-normal → add-separate | FPHb | 551/550 | 65 | 15 | 9 (8/1/0/0) | 9/8 | 9/8 | yes |
| add-normal → subtract-normal | BDHb | 163/163 | 30 | 21 | 21 (21/0/0/0) | 21/21 | 21/21 | yes |
| add-separate → subtract-separate | BDHb | 163/161 | 630 | 130 | 18 (16/2/0/0) | 18/16 | 18/16 | yes |
| constant-1-normal → constant-1-separate | FPHb | 252/252 | 3 | 1 | 1 (1/0/0/0) | 1/1 | 1/1 | yes |
| constant-1-normal → constant-2-normal | BDHb | 133/134 | 350 | 81 | 2 (1/0/1/0) | 1/2 | 1/2 | yes |
| constant-1-separate → constant-2-separate | BDHb | 133/134 | 350 | 81 | 2 (1/0/1/0) | 1/2 | 1/2 | yes |
| constant-2-normal → constant-2-separate | FPHb | 252/252 | 3 | 1 | 1 (1/0/0/0) | 1/1 | 1/1 | yes |
| subtract-normal → subtract-separate | BDHb | 163/161 | 627 | 127 | 18 (16/2/0/0) | 18/16 | 18/16 | yes |
| subtract-normal → subtract-separate | FPHb | 551/550 | 65 | 15 | 9 (8/1/0/0) | 9/8 | 9/8 | yes |

9 of 16 heap pairs differ; the other 7 are byte-identical heaps (heap sha256 equal, 0 rows): add-normal → add-separate BDHb, add-normal → subtract-normal FPHb, add-separate → subtract-separate FPHb, constant-1-normal → constant-1-separate BDHb, constant-1-normal → constant-2-normal FPHb, constant-1-separate → constant-2-separate FPHb, constant-2-normal → constant-2-separate BDHb.

Check against the reference: `findings-0105.md` reports BDHb positional bytes 30, 630, 350, 350 for the four logic pairs; this table's byte positional column gives 30, 630, 350, 350 (equal). `subtract-normal → subtract-separate` BDHb is not in that reference table.

### 2.1 Hashes of the differing pairs

| Pair | heap | left file sha256 | right file sha256 | left heap sha256 | right heap sha256 |
|---|---|---|---|---|---|
| add-normal → add-separate | FPHb | `b928beb485b0cd8a7a54453a610e515d6e591ffee31a8ed17c89f23c4a8c7698` | `ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e` | `502591749f6ebb251619f046990f8264a0386a7a4f6b0b1d9ac3cdb2dc7a21b3` | `b9b8286147f5a9d206ad3f80d8c7c6a524360f18caff77f77b9b161235960c0b` |
| add-normal → subtract-normal | BDHb | `b928beb485b0cd8a7a54453a610e515d6e591ffee31a8ed17c89f23c4a8c7698` | `5edd0ebd79313b982b38b80616d5e58984e405f791245a1369fc94179ccc82c4` | `8fa30b0cdcf821a492b97f27ce3ae331e7aa9d8e099f98839b80dd8d7d7e9a1a` | `590c529f70453f0bef8e1baa8e1c04aee5b97991ae0052cb1ba4d9317a91920c` |
| add-separate → subtract-separate | BDHb | `ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e` | `97c2a34a894fd5c263128397b38647a19baf8449ab1519dea49c00033de2077f` | `8fa30b0cdcf821a492b97f27ce3ae331e7aa9d8e099f98839b80dd8d7d7e9a1a` | `edd4f2307b5f82c184ac20fcb1f649e433317be9ae1314e6773e4056940ba23b` |
| constant-1-normal → constant-1-separate | FPHb | `92797565c124a75557a6d6d6a4e97a32185a5481a4daa4bd5dca4b4f86d708ab` | `5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8` | `458153c412c55bb898683089830400fbd08fa4ccc4c110d4f37df20add02a56e` | `2b9c9f4f8317237462eb92ac1a2e8f0d7bc8dcf86791535d7901eb9f49380188` |
| constant-1-normal → constant-2-normal | BDHb | `92797565c124a75557a6d6d6a4e97a32185a5481a4daa4bd5dca4b4f86d708ab` | `b75bd8645b1878a9eeea9456e185f87af24c7c8526f14fc118e411bd2d53ba3e` | `87b927c23b82755f91789476d27eb0abe229c84664dc02db36fa9843a570643a` | `b8e21c53d8562fdac2eec9ee62780230059d74356f793947c270dcfc587b39f1` |
| constant-1-separate → constant-2-separate | BDHb | `5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8` | `e5844746b85654e4a4c77acb0f4b282fe75ace925e276bcb2db3edbb0227b2d7` | `87b927c23b82755f91789476d27eb0abe229c84664dc02db36fa9843a570643a` | `b8e21c53d8562fdac2eec9ee62780230059d74356f793947c270dcfc587b39f1` |
| constant-2-normal → constant-2-separate | FPHb | `b75bd8645b1878a9eeea9456e185f87af24c7c8526f14fc118e411bd2d53ba3e` | `e5844746b85654e4a4c77acb0f4b282fe75ace925e276bcb2db3edbb0227b2d7` | `458153c412c55bb898683089830400fbd08fa4ccc4c110d4f37df20add02a56e` | `2b9c9f4f8317237462eb92ac1a2e8f0d7bc8dcf86791535d7901eb9f49380188` |
| subtract-normal → subtract-separate | BDHb | `5edd0ebd79313b982b38b80616d5e58984e405f791245a1369fc94179ccc82c4` | `97c2a34a894fd5c263128397b38647a19baf8449ab1519dea49c00033de2077f` | `590c529f70453f0bef8e1baa8e1c04aee5b97991ae0052cb1ba4d9317a91920c` | `edd4f2307b5f82c184ac20fcb1f649e433317be9ae1314e6773e4056940ba23b` |
| subtract-normal → subtract-separate | FPHb | `5edd0ebd79313b982b38b80616d5e58984e405f791245a1369fc94179ccc82c4` | `97c2a34a894fd5c263128397b38647a19baf8449ab1519dea49c00033de2077f` | `502591749f6ebb251619f046990f8264a0386a7a4f6b0b1d9ac3cdb2dc7a21b3` | `b9b8286147f5a9d206ad3f80d8c7c6a524360f18caff77f77b9b161235960c0b` |

## 3. Rows of the owner pairs

Row = `state match tag scope L-entry/R-entry fields` (entry = heap entry index of the node's first entry; `tag` signed). `match` `uid` = the (tag, scope, class, uid) key is equal; `ordinal` = paired by tag, scope and class only (uid absent or different).

**add-normal → add-separate FPHb** (9 rows)

`changed ordinal 14 leaf 13/13 body`; `changed ordinal 14 leaf 37/37 body`; `changed ordinal 14 leaf 48/48 body`; `changed ordinal 14 leaf 59/59 body`; `changed ordinal 14 leaf 70/70 body`; `changed ordinal 187 leaf 81/81 body`; `changed ordinal 64 leaf 83/83 body`; `left_only - 293 leaf 543/- -`; `changed ordinal 177 leaf 546/545 body`

**add-normal → subtract-normal BDHb** (21 rows)

`changed ordinal -6 open 4/4 uid`; `changed ordinal -6 open 7/7 uid`; `changed ordinal 48 open 8/8 uid`; `changed ordinal 202 leaf 13/13 body`; `changed ordinal -6 open 21/21 uid`; `changed ordinal 48 open 23/23 uid`; `changed ordinal 202 leaf 26/26 body`; `changed ordinal -6 open 30/30 uid`; `changed ordinal 48 open 32/32 uid`; `changed ordinal 202 leaf 36/36 body`; `changed ordinal 203 leaf 44/44 body`; `changed ordinal 202 leaf 45/45 body`; `changed ordinal 14 leaf 58/58 body`; `changed ordinal 14 leaf 79/79 body`; `changed ordinal -6 leaf 123/123 uid`; `changed ordinal -6 leaf 128/128 uid`; `changed ordinal -6 leaf 138/138 uid`; `changed ordinal 456 leaf 141/141 body`; `changed ordinal -6 leaf 147/147 uid`; `changed ordinal 456 leaf 150/150 body`; `changed ordinal 45 leaf 159/159 body`

**add-separate → subtract-separate BDHb** (18 rows)

`changed ordinal -6 open 4/4 uid`; `changed ordinal -6 open 7/7 uid`; `changed ordinal 48 open 8/8 uid`; `changed ordinal 202 leaf 13/13 body`; `changed ordinal -6 open 21/21 uid`; `changed ordinal 48 open 23/23 uid`; `changed ordinal 202 leaf 26/26 body`; `changed ordinal -6 open 30/30 uid`; `changed ordinal 48 open 32/32 uid`; `changed ordinal 202 leaf 36/36 body`; `left_only - 27 leaf 43/- -`; `changed ordinal 203 leaf 44/43 body`; `changed ordinal 202 leaf 45/44 body`; `changed ordinal -6 leaf 123/122 uid`; `changed ordinal -6 leaf 128/127 uid`; `changed ordinal -6 leaf 138/137 uid`; `changed ordinal -6 leaf 147/146 uid`; `left_only - 83 leaf 155/- -`

**constant-1-normal → constant-1-separate FPHb** (1 rows)

`changed ordinal 177 leaf 247/247 body`

**constant-1-normal → constant-2-normal BDHb** (2 rows)

`right_only - 1 leaf -/53 -`; `changed ordinal 589 leaf 105/106 body`

**constant-1-separate → constant-2-separate BDHb** (2 rows)

`right_only - 1 leaf -/53 -`; `changed ordinal 589 leaf 105/106 body`

**constant-2-normal → constant-2-separate FPHb** (1 rows)

`changed ordinal 177 leaf 247/247 body`

**subtract-normal → subtract-separate BDHb** (18 rows)

`changed ordinal -6 open 4/4 uid`; `changed ordinal -6 open 7/7 uid`; `changed ordinal 48 open 8/8 uid`; `changed ordinal -6 open 21/21 uid`; `changed ordinal 48 open 23/23 uid`; `changed ordinal -6 open 30/30 uid`; `changed ordinal 48 open 32/32 uid`; `left_only - 27 leaf 43/- -`; `changed ordinal 14 leaf 58/57 body`; `changed ordinal 14 leaf 79/78 body`; `changed ordinal -6 leaf 123/122 uid`; `changed ordinal -6 leaf 128/127 uid`; `changed ordinal -6 leaf 138/137 uid`; `changed ordinal 456 leaf 141/140 body`; `changed ordinal -6 leaf 147/146 uid`; `changed ordinal 456 leaf 150/149 body`; `left_only - 83 leaf 155/- -`; `changed ordinal 45 leaf 159/157 body`

**subtract-normal → subtract-separate FPHb** (9 rows)

`changed ordinal 14 leaf 13/13 body`; `changed ordinal 14 leaf 37/37 body`; `changed ordinal 14 leaf 48/48 body`; `changed ordinal 14 leaf 59/59 body`; `changed ordinal 14 leaf 70/70 body`; `changed ordinal 187 leaf 81/81 body`; `changed ordinal 64 leaf 83/83 body`; `left_only - 293 leaf 543/- -`; `changed ordinal 177 leaf 546/545 body`

### 3.1 Row classes over the nine differing heap pairs

| state | match | fields | rows |
|---|---|---|---:|
| changed | ordinal | body | 40 |
| changed | ordinal | uid | 33 |
| left_only | - | - | 6 |
| right_only | - | - | 2 |

### 3.2 Counts and rows the tests use

Per pair: rows, rows by field (a row counts once per field), `uid`-only rows, rows with `match` `ordinal`; then the rows of the one- and two-row pairs (state, match, tag, scope, left/right entry index, fields), then the synthetic structures below.

```
add-normal add-separate FPHb rows 9 by_field {'body': 8} uid_only 0 ordinal 8
add-normal subtract-normal BDHb rows 21 by_field {'uid': 11, 'body': 10} uid_only 11 ordinal 21
add-separate subtract-separate BDHb rows 18 by_field {'uid': 11, 'body': 5} uid_only 11 ordinal 16
constant-1-normal constant-1-separate FPHb rows 1 by_field {'body': 1} uid_only 0 ordinal 1
    changed ordinal tag 177 leaf L 247 R 247 ['body']
constant-1-normal constant-2-normal BDHb rows 2 by_field {'body': 1} uid_only 0 ordinal 1
    right_only None tag 1 leaf L None R 53 None
    changed ordinal tag 589 leaf L 105 R 106 ['body']
constant-1-separate constant-2-separate BDHb rows 2 by_field {'body': 1} uid_only 0 ordinal 1
    right_only None tag 1 leaf L None R 53 None
    changed ordinal tag 589 leaf L 105 R 106 ['body']
constant-2-normal constant-2-separate FPHb rows 1 by_field {'body': 1} uid_only 0 ordinal 1
    changed ordinal tag 177 leaf L 247 R 247 ['body']
subtract-normal subtract-separate BDHb rows 18 by_field {'uid': 11, 'body': 5} uid_only 11 ordinal 16
subtract-normal subtract-separate FPHb rows 9 by_field {'body': 8} uid_only 0 ordinal 8
```

Synthetic structures of tests T6-T9 (`.session/m/synth.py`: `positional` = `positional_entries_differing`; rows = (state, match, left entry index, right entry index)):

```
T6 insert front positional 7 entries 7 8 [('right_only', None, None, 1)]
T7 ABAB positional 1 entries 6 6 [('changed', 'ordinal', 2, 2)]
T8 swap positional 6 entries 14 14 [('moved', 'uid', 1, 5)]
T8 rekey positional 1 entries 5 5 [('changed', 'ordinal', 1, 1)]
T6 delete 3rd leaf positional 4 entries 7 6 [('left_only', None, 3, None)]
T9 order positional 2 entries 5 5 [('right_only', None, None, 2), ('left_only', None, 2, None), ('changed', 'ordinal', 3, 3)]
```

Entry offsets and bodies of the rows named in tests T3-T5 (`index, offset, end, tag, (body length, hex)`):

```
constant-1-normal constant-2-normal right_only L None R (53, 312, 316, 1, (2, '0200'))
constant-1-normal constant-2-normal changed L (105, 540, 546, 589, (4, '00000001')) R (106, 544, 550, 589, (4, '00000002'))
constant-1-normal constant-1-separate changed L (247, 1255, 1261, 177, (4, '01120aa8')) R (247, 1255, 1261, 177, (4, '00920a5b'))
add-normal subtract-normal changed L (13, 92, 95, 202, (1, '67')) R (13, 92, 95, 202, (1, '68'))
add-normal subtract-normal changed L (26, 151, 154, 202, (1, '67')) R (26, 151, 154, 202, (1, '68'))
add-normal subtract-normal changed L (36, 203, 206, 202, (1, '67')) R (36, 203, 206, 202, (1, '68'))
add-normal subtract-normal changed L (44, 234, 238, 203, (2, '041a')) R (44, 234, 238, 203, (2, '041b'))
add-normal subtract-normal changed L (45, 238, 241, 202, (1, '67')) R (45, 238, 241, 202, (1, '68'))
add-normal subtract-normal changed L (159, 835, 846, 45, (8, '0039ff1c028f037e')) R (159, 835, 846, 45, (8, '004cff1d028d037e'))
```

Body offset = entry offset + 2 (the header of a compact tag). `findings-0105.md` line 34 lists `67→68` at 94, 153, 205 and 240 and `1a→1b` at 237 for the normal Add→Subtract BDHb: they are the bodies of the tag-202 rows (offsets 92, 151, 203, 238) and the tag-203 row (offset 234, second body byte at 237) above, and the inserted entry `44200200` of the constant pairs is the `right_only` row at heap offset 312 (`findings-0105.md` line 40).


## 4. Third method: bytes and hand decode

Differing bytes of equal-length heaps lie inside the entries of the reported rows (all of them), and the two smallest pairs decoded by hand (header word: size_spec = bits 15-13, scope = bits 11-10, tag = low 10 bits − 31):

```
add-normal -> subtract-normal BDHb: 30 differing bytes, 30 inside the 21 changed rows' entries (left spans)
constant-1-normal -> constant-1-separate FPHb: 3 differing bytes, 3 inside the 1 changed rows' entries (left spans)
constant-2-normal -> constant-2-separate FPHb: 3 differing bytes, 3 inside the 1 changed rows' entries (left spans)
constant-1-normal--constant-2-normal BDHb right_only: L None R {'raw': '44200200', 'size_spec': 2, 'has_attrs': 0, 'scope': 1, 'tag': 1}
constant-1-normal--constant-2-normal BDHb changed: L {'raw': '866c00000001', 'size_spec': 4, 'has_attrs': 0, 'scope': 1, 'tag': 589} R {'raw': '866c00000002', 'size_spec': 4, 'has_attrs': 0, 'scope': 1, 'tag': 589}
constant-1-normal--constant-1-separate FPHb changed: L {'raw': '84d001120aa8', 'size_spec': 4, 'has_attrs': 0, 'scope': 1, 'tag': 177} R {'raw': '84d000920a5b', 'size_spec': 4, 'has_attrs': 0, 'scope': 1, 'tag': 177}
```

The inserted entry `44200200` and the changed value byte `01→02` are the two edits `findings-0105.md` (line 40) reads from `bdhb_alignments[2/3]` for the constant pairs; the aligned result gives exactly these two rows where the positional count is 350 bytes / 81 entries.

## 5. Mutation test over the corpus

Corpus: 884 heaps (442 `.vi/.ctl/.vim` files of the prepared environment, `BDHb` and `FPHb`; slice 9's 902 heaps in 451 files add the nine owner fixtures). Each heap is compared with a mutated copy of itself (entry tuples; random seed 274): one body change (the first two body hex digits replaced), one deleted leaf, one inserted copy of a leaf with a changed body. Expected rows: 1 `changed`, 1 `left_only`, 1 `right_only`, 0 `moved`. Invariant: the multiset of entries not reported as unmatched is equal on both sides. Second method: difflib on heaps of at most 3,000 entries.

```
single mutation: {'moved_rows': 0, 'runs_with_moved': 0, 'runs': 2652, 'rows_as_expected_body': 884, 'runs_body': 884, 'invariant': 2652, 'rows_as_expected_delete': 884, 'runs_delete': 884, 'rows_as_expected_insert': 884, 'runs_insert': 884, 'difflib_checked': 2445, 'difflib_agree': 2445} bad 0 seconds 32
six mutations (3 body, 2 delete, 1 insert): ('actor-framework/Providers/MessageMakerProvider/_Message Maker/_support/Build Read Attributes.vi', 'BDHb', 'multi', {'changed': 2, 'left_only': 2, 'right_only': 1}, {'changed': None}, True, None, [('changed', (150, 'leaf', None, None), (150, 'leaf', None, None), 1), ('changed', (283, 'leaf', None, None), (283, 'leaf', None, None), 1), ('moved', (-6, 'leaf', None, None), (-6, 'leaf', None, None), 1), ('left_only', (-6, 'leaf', None, None), None, 1)])
('pylavi/tests/empty_no_auto_err.vi', 'FPHb', 'multi', {'changed': 3, 'left_only': 1, 'right_only': 0}, {'changed': None}, True, True, [('changed', (0, 'leaf', None, None), (0, 'leaf', None, None), 1), ('moved', (172, 'leaf', None, None), (172, 'leaf', None, None), 1), ('changed', (80, 'leaf', None, None), (80, 'leaf', None, None), 1), ('left_only', (192, 'leaf', None, None), None, 1)])
('actor-framework/Core/ActorFramework/Palette Items/Last Ack Control.vi', 'BDHb', 'multi', {'changed': 3, 'left_only': 1, 'right_only': 0}, {'changed': None}, True, True, [('changed', (172, 'leaf', None, None), (172, 'leaf', None, None), 1), ('changed', (172, 'leaf', None, None), (172, 'leaf', None, None), 1), ('moved', (14, 'leaf', None, None), (14, 'leaf', None, None), 1), ('left_only', (2, 'leaf', None, None), None, 1)])
('actor-framework/Core/ActorFramework/Time-Delayed Send Message/Time-Delay Override Options.ctl', 'BDHb', 'multi', {'changed': 1, 'left_only': 2, 'right_only': 1}, {'changed': None}, True, False, [('changed', (231, 'leaf', None, None), (231, 'leaf', None, None), 1), ('moved', (14, 'leaf', None, None), (14, 'leaf', None, None), 1), ('right_only', None, (231, 'leaf', None, None), None), ('left_only', (9, 'leaf', None, None), None, 1)])
{'moved_rows': 4, 'runs_with_moved': 4, 'runs': 884, 'rows_as_expected_multi': 880, 'runs_multi': 884, 'invariant': 884, 'difflib_checked': 815, 'difflib_agree': 814} bad 4 seconds 15
```

Single mutation: 2,652 of 2,652 give exactly the expected rows, 0 `moved`, the invariant holds, and difflib agrees on all 2,445 checked runs. Six mutations: the invariant holds in 884 of 884; 4 runs report a spurious `moved` row (repeated identical-key siblings without uid whose changes interleave) and difflib disagrees in 1 of 815 runs. Before the common prefix/suffix step was added, 27 of 2,652 single-mutation runs had a spurious `moved` (greedy digest pairing of repeated siblings), so the step is part of the spec.

### 5.1 Ablation: what each pairing step buys

Without step 0 (common prefix and suffix; `ABLATE = 'prefix'` in Appendix A), single-mutation runs: `{'moved_rows': 51, 'runs_with_moved': 27, 'runs': 2652, 'rows_as_expected_body': 880, 'runs_body': 884, 'invariant': 2652, 'rows_as_expected_delete': 874, 'runs_delete': 884, 'rows_as_expected_insert': 871, 'runs_insert': 884, 'difflib_checked': 2445, 'difflib_agree': 2418} bad 27 seconds 32` (27 runs with spurious `moved`, 51 rows).

Without step 3 (loose key; `ABLATE = 'loose'`), the owner pairs whose uids change (not-equal counts against difflib; with step 3 all three are 21/21, 18/16, 18/16 and 0 `left_only`/`right_only` rows for Add→Subtract normal):

| Pair | heap | rows (changed/left_only/right_only/moved) | not equal L/R | difflib L/R |
|---|---|---|---|---|
| add-normal → subtract-normal | BDHb | 15 (5/5/5/0) | 52/52 | 21/21 |
| add-separate → subtract-separate | BDHb | 11 (0/6/5/0) | 48/46 | 18/16 |
| subtract-normal → subtract-separate | BDHb | 16 (5/6/5/0) | 53/51 | 18/16 |

## 6. Cost

Reference aligner (Appendix A), CPython 3.14.4 on a 16 GB runner, one scenario per process. `build` = hashing and node arrays of both sides, `align` = matching and rows; `RSS` = peak resident set of the whole process including the generated input tuples (`input` = RSS before the build). Real heap = `actor-framework/Providers/AddActor/Support/Add Actor.vi` `BDHb` (sha256 `cf26809fa75d4d82b71f2dbb9c61d92399c3647fe60392dbcbd455d7b8f77307`, 14,591 entries, the largest of the corpus).

| Scenario | entries L/R | build s | align s | rows | RSS input MB | RSS peak MB |
|---|---|---:|---:|---:|---:|---:|
| Add Actor:self | 14591/14591 | 0.061 | 0.0 | 0 | 35 | 39 |
| Add Actor:uid_shift | 14591/14591 | 0.064 | 0.044 | 3913 | 35 | 41 |
| Add Actor:insert_front | 14591/14592 | 0.062 | 0.0 | 1 | 35 | 39 |
| Add Actor:delete_5pct | 14591/14530 | 0.061 | 0.006 | 61 | 35 | 39 |
| Add Actor:body_flip | 14591/14591 | 0.061 | 0.022 | 618 | 35 | 39 |
| flat_same | 14593/14594 | 0.074 | 0.021 | 1 | 22 | 41 |
| flat_distinct | 14593/14594 | 0.077 | 0.024 | 1 | 22 | 42 |
| flat_uid_reverse | 14590/14590 | 0.066 | 0.008 | 3646 | 21 | 37 |
| flat_disjoint | 14590/14590 | 0.069 | 0.074 | 10941 | 24 | 43 |
| flat_all_changed | 14593/14593 | 0.076 | 0.086 | 14591 | 25 | 55 |
| deep | 14589/14589 | 0.055 | 0.054 | 1 | 23 | 36 |
| balanced_changed | 14588/14588 | 0.079 | 0.084 | 14300 | 24 | 41 |
| flat_same | 200002/200003 | 1.089 | 0.34 | 1 | 84 | 360 |
| flat_distinct | 200002/200003 | 1.072 | 0.363 | 1 | 84 | 360 |
| flat_uid_reverse | 200002/200002 | 1.033 | 0.146 | 49999 | 71 | 300 |
| flat_disjoint | 200002/200002 | 1.045 | 1.005 | 150000 | 116 | 388 |
| flat_all_changed | 200002/200002 | 1.109 | 1.218 | 200000 | 129 | 564 |
| deep | 199999/199999 | 0.794 | 0.759 | 1 | 107 | 286 |
| balanced_changed | 199922/199922 | 1.084 | 1.053 | 196000 | 113 | 341 |
| flat_same | 2000002/2000003 | 11.294 | 3.49 | 1 | 692 | 3350 |
| flat_distinct | 2000002/2000003 | 11.413 | 3.765 | 1 | 692 | 3350 |
| flat_uid_reverse | 2000002/2000002 | 11.586 | 1.688 | 499999 | 562 | 2839 |
| flat_disjoint | 2000002/2000002 | 11.615 | 10.565 | 1500000 | 1009 | 3681 |
| flat_all_changed | 2000002/2000002 | 11.842 | 9.249 | 1000000 | 1137 | 5277 |
| deep | 1999999/1999999 | 8.44 | 7.614 | 1 | 922 | 2726 |
| balanced_changed | 1999916/1999916 | 11.099 | 10.541 | 1960700 | 982 | 3264 |

Scenarios: `self` identical; `uid_shift` every uid +100000; `insert_front` one leaf inserted first; `delete_5pct` 61 leaves deleted; `body_flip` every 10th body changed; `flat_same` N identical uid-less leaves, one more on the right; `flat_distinct` N distinct bodies, one inserted first; `flat_uid_reverse` N/4 uid nodes in reverse order (all but one `moved`); `flat_disjoint` N/4 nodes with disjoint uids (all paired by ordinal); `flat_all_changed` every body differs (at 2,000,000 the two body ranges overlap, which turns half of the rows into `moved`); `deep` a chain of N/2 nested opens with one differing leaf; `balanced_changed` 100-leaf groups, every leaf differs.

Scaling 14,591 → 200,000 entries (×13.7): align time grows ×14.4 (`flat_all_changed` 0.084 s → 1.21 s); 200,000 → 2,000,000 (×10): ×7.6-10.7. No quadratic term appears.

## 7. Output size of rows

```
{'open': 247414, 'open_with_body': 0, 'leaf': 637523, 'close': 247414, 'close_nonplain': 0}
uid_shift rows 3913 total KB 3074 median 856 max 868 first200 bytes 165780 first1000 807465
body_flip rows 618 total KB 378 median 624 max 728 first200 bytes 125329 first1000 387745
capped worst row bytes (indent=2) 4547
```

Correction (#1230, finding 1 of review #1226): 4,547 was the row serialized flat (unnested). Serialized nested at `heap_compare.differences.rows` (`python3 -B 1226-probes.py rowsize`, release asset `iter-0275/1226-probes.py`; output in release asset `iter-0276/1230-rowsize-0276.txt`):

```
longest heapnames label 41; row bytes nested(utf8) 6112 nested(ascii-escaped) 6115 flat indent 4556; spec bound 4547
milder ints row bytes nested 5578
```

Close entries: 247,414 `close` entries in the 884 corpus heaps, 0 with a size_spec, attribute or body; 0 of 247,414 `open` entries has a body.

## Appendix A: reference aligner (prototype used for the measurements; not product code)

```python
"""Prototype: hierarchical Merkle alignment of two heap entry lists (not product code)."""
import hashlib
import struct

CLASS, UID = -2, -3
ABLATE = None  # 'prefix' or 'loose': switch a pairing step off (measurement only)


def compact(entries):
    """Entry dicts of heapread.tree -> tuples (scope, tag, size_spec, attrs, body, offset, end)."""
    out = []
    for e in entries:
        b = e["body"]
        body = None if b is None else (b["length"], b["hex"] if b["hex"] is not None else b["sha256"])
        out.append((e["scope"], e["tag"], e["size_spec"],
                    tuple((a["id"], a["value"]) for a in e["attributes"]), body, e["offset"], e["end"]))
    return out


def sig(t):
    return t[:5]


class Side:
    """Nodes of one heap: arrays indexed by node number; node = leaf or open..close."""

    def __init__(self, ents):
        self.ents = ents
        n = len(ents)
        self.first, self.last, self.kids, self.key, self.digest, self.size, self.own = [], [], [], [], [], [], []
        self.kfull, self.kloose = [], []  # bytes: dict keys with per-process randomised hashing
        stack = []  # node numbers of open nodes
        self.roots = []
        h = hashlib.sha256
        for i, t in enumerate(ents):
            scope, tag, spec, attrs, body = t[:5]
            if scope == "close":
                v = stack.pop()
                self.last[v] = i
                self.own[v] = (self.own[v], sig(t))
                self.size[v] += 1
                m = h(repr(self.own[v]).encode())
                for c in self.kids[v]:
                    m.update(self.digest[c])
                self.digest[v] = m.digest()
                if stack:
                    self.size[stack[-1]] += self.size[v]
                continue
            v = len(self.first)
            cls = uid = None
            for a, val in attrs:
                if a == CLASS:
                    cls = val
                elif a == UID:
                    uid = val
            self.first.append(i)
            self.last.append(i)
            self.kids.append([])
            self.key.append((tag, scope, cls, uid))
            self.kloose.append(struct.pack('>iBiB', tag, scope == 'open', cls if cls is not None else 0, cls is not None))
            self.kfull.append(self.kloose[-1] + struct.pack('>iB', uid if uid is not None else 0, uid is not None))
            self.own.append(sig(t))
            self.size.append(1)
            self.digest.append(h(repr(sig(t)).encode()).digest() if scope == "leaf" else None)
            if stack:
                self.kids[stack[-1]].append(v)
            else:
                self.roots.append(v)
            if scope == "open":
                stack.append(v)
            elif stack:
                self.size[stack[-1]] += 1
        assert not stack

    def own_entries(self, v):
        return 1 if self.first[v] == self.last[v] else 2


def lis_keep(seq):
    """Indexes (into seq) of one longest increasing subsequence."""
    import bisect
    tails, tail_idx, prev = [], [], [-1] * len(seq)
    for i, x in enumerate(seq):
        k = bisect.bisect_left(tails, x)
        if k == len(tails):
            tails.append(x)
            tail_idx.append(i)
        else:
            tails[k] = x
            tail_idx[k] = i
        prev[i] = tail_idx[k - 1] if k else -1
    keep, i = set(), tail_idx[-1] if tail_idx else -1
    while i >= 0:
        keep.add(i)
        i = prev[i]
    return keep


def match_children(L, R, cl, cr):
    """Return (pairs [(lnode, rnode)], left_only, right_only, moved set of lnodes)."""
    from collections import defaultdict, deque
    pair, lo = {}, []
    a, b = 0, 0  # common prefix and suffix of (key, digest): paired in place
    top = 0 if ABLATE == 'prefix' else min(len(cl), len(cr))
    while a < top and (L.key[cl[a]], L.digest[cl[a]]) == (R.key[cr[a]], R.digest[cr[a]]):
        pair[cl[a]] = cr[a]
        a += 1
    while b < top - a and (L.key[cl[-1 - b]], L.digest[cl[-1 - b]]) == (R.key[cr[-1 - b]], R.digest[cr[-1 - b]]):
        pair[cl[-1 - b]] = cr[-1 - b]
        b += 1
    byfull = defaultdict(deque)
    for r in cr[a:len(cr) - b]:
        byfull[R.kfull[r] + R.digest[r]].append(r)
    for l in cl[a:len(cl) - b]:
        q = byfull.get(L.kfull[l] + L.digest[l])
        if q:
            pair[l] = q.popleft()
        else:
            lo.append(l)
    used = set(pair.values())
    bykey = defaultdict(deque)
    for r in cr:
        if r not in used:
            bykey[R.kfull[r]].append(r)
    lo2 = []
    for l in lo:
        q = bykey.get(L.kfull[l])
        if q:
            pair[l] = q.popleft()
        else:
            lo2.append(l)
    used = set(pair.values())
    byloose = defaultdict(deque)
    for r in cr:
        if r not in used:
            byloose[R.kloose[r]].append(r)
    lo3 = []
    for l in lo2:
        q = None if ABLATE == 'loose' else byloose.get(L.kloose[l])
        if q:
            pair[l] = q.popleft()
        else:
            lo3.append(l)
    lo2 = lo3
    used = set(pair.values())
    ro = [r for r in cr if r not in used]
    order = [l for l in cl if l in pair]
    keep = lis_keep([pair[l] for l in order])
    moved = {l for k, l in enumerate(order) if k not in keep}
    return [(l, pair[l]) for l in order], lo2, ro, moved


def merged(L, R, cl, cr):
    """Children of a matched pair in row order: items (state, l, r, match); state None = stable pair."""
    pairs, lo, ro, moved = match_children(L, R, cl, cr)
    mate = dict(pairs)
    inv = {r: l for l, r in pairs}
    lpos = {l: i for i, l in enumerate(cl)}
    pend = sorted(lo, key=lpos.get)
    k = 0
    out = []
    for r in cr:
        l = inv.get(r)
        if l is None:
            out.append(("right_only", None, r, None))
        elif l in moved:
            out.append(("moved", l, r, kind(L, l, R, r)))
        else:
            while k < len(pend) and lpos[pend[k]] < lpos[l]:
                out.append(("left_only", pend[k], None, None))
                k += 1
            out.append((None, l, r, kind(L, l, R, r)))
    for l in pend[k:]:
        out.append(("left_only", l, None, None))
    return out


def kind(L, l, R, r):
    return "uid" if L.key[l][3] is not None and L.key[l] == R.key[r] else "ordinal"


def align(L, R):
    """Rows [(state, l, r, match)] in row order and counters; descends only into pairs whose digests differ."""
    rows = []
    cnt = dict(left_only=0, right_only=0, changed=0, moved=0, left_only_entries=0, right_only_entries=0,
               pairs_visited=0, equal_pairs_skipped=0)
    stack = [iter(merged(L, R, L.roots, R.roots))]
    while stack:
        item = next(stack[-1], None)
        if item is None:
            stack.pop()
            continue
        state, l, r, how = item
        if state in ("left_only", "right_only"):
            rows.append(item)
            cnt[state] += 1
            if state == "left_only":
                cnt["left_only_entries"] += L.size[l]
            else:
                cnt["right_only_entries"] += R.size[r]
            continue
        cnt["pairs_visited"] += 1
        same = L.digest[l] == R.digest[r]
        if state is None and L.own[l] != R.own[r]:
            state = "changed"
        if state is not None:
            rows.append((state, l, r, how))
            cnt[state] += 1
        if same:
            cnt["equal_pairs_skipped"] += 1
        else:
            stack.append(iter(merged(L, R, L.kids[l], R.kids[r])))
    return rows, cnt
```
