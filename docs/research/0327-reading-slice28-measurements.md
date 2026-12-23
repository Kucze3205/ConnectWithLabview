# Reader slice 28: labels of type descriptors and of constants in graph rows (measurements, #1511)

## Layout rule

Observed in the 415 `actor-framework/` files (commit of the prepared environment); parser cross-check: pylabview 5f20e23d.

**One rule serves all three sources: the label of the terminal's own type descriptor** (`flat_index` of the terminal, already joined from `OF__typeDesc` through DTHP).

**Where a descriptor stores it.** Descriptor = `[u2p2 size][u8 flags][u8 code][payload]`. `flags & 0x40` says a label is stored. It is a Pascal string `[u8 L][L bytes]` ending the payload, then one pad byte when `1+L` is odd. Its offset `o` in the payload follows from the code (computed, not searched):

| code | `o` |
|---|---|
| 0x00, 0x21, 0x53, 0x80 | 0 |
| 0x01-0x0E | 1 |
| 0x15-0x17 (enum: `[u16 n]`, n Pascal strings) | end of strings, rounded up to even, + 1 |
| 0x30-0x33, 0x3F | 4 |
| 0x40, 0x4F (`[u16 ndims][ndims u32][u2p2]`) | after the element index |
| 0x50 (`[u2p2 n][n u2p2]`) | after the last index |
| 0x54 | 2 |
| 0x70, `rt` = u16 at 0: 0x02 | 2 |
| 0x70 rt 0x01, 0x11, 0x12, 0x19 (`[u2p2 n at 2][n u2p2]`) | after the last index; rt 0x20: that + 1 |
| 0x70 rt 0x08 (same list) | after the list + 4 |
| 0x70 rt 0x17 | `6 + 8*n`, n = u16 at 4 |
| 0x70 rt 0x1E | `4 + 1+P + ((1+P)&1)`, P = byte 4 |

**Typedef (0xF1).** The outer descriptor has no label. Skip the name parts (`heapvalues._nested_start`), read `[u2p2 S][u8 flags][u8 code]`, apply the table to the rest of the outer payload (`S - 4` = bytes from S to the end).

**Check.** Over every flat descriptor, the rule and pylabview's `.label` (nested `.label` for typedefs) agree: 9,086 + 427 labelled equal, 7,056 + 5 both without, 0 differences. All 4,192 unflagged descriptors with a rule end exactly at `o` (+pad).

**Do not search backwards from the end** (longest Pascal string that fits): it reads a wrong label in 4 descriptors (2 arrays, 2 clusters; e.g. `Core/ActorFramework/Actor/Actor.vi` flat 15, payload `0001ffffffff000e 0d 4e65737465 ..`, where byte 0x0e also fits and yields `\rNested Actors`).

**Bundle / unbundle (`SL__nMux`, DCO `SL__nmxDCO`).** The DCO of slot 0 is the aggregate. A field DCO has `OF__i` = i (absent = 0); element i is the i-th entry of the depth-first **pre-order** walk of the aggregate's cluster members (member, then its own members if it is a cluster or typedef of one). The field terminal's flat index equals that entry in 204 of 204 fields with a cluster or typedef aggregate. So the product needs no walk. 167 fields have a class refnum aggregate (0x70): the class's cluster is not in the caller's VCTP, but the field's own type still carries the label.

**SubVI terminal.** The call-site DCO's type carries the label; terminal slot = connector pane slot. No callee file is read.

**Constant.** The heap stores the label at `term/OF__dco(SL__bDConstDCO)/OF__ddo/OF__partsList/` label with `OF__partID` 16 `/OF__textRec/OF__text` (the front panel path `_row` already uses). The terminal's type label equals it in all 916 constants that have a non-empty one, so no heap join is needed.

**Undecoded.** Codes with no corpus sample (0x19-0x1E, 0x37, 0x5E, 0x5F, 0xF0 and others) and other reftypes have no rule. Text of other label parts (e.g. `OF__partID` 84, the class caption `SubVI`) is not a type label.

## Coverage

415 files, 30,798 listed terminals (all pages of `read-diagram-graph`), no refusal, all with a flat index. 20,920 have a label; 9,878 have none, every one because the descriptor has no label flag (no unread rule, no misfit).

| Source (DCO classes) | terminals | label | none | codes of the unlabelled | longest | non-ASCII |
|---|---|---|---|---|---|---|
| bundle/unbundle (`nmx`, `dmx`, `mx`, `decompose`, `decomposeCluster`) | 1,084 | 998 | 86 | 0x50 72, 0x03 8, 0x00 6 | 46 | 0 |
| subVI, wired (`iUse`, `polyIUse`, `overridableParm`) | 3,429 | 3,399 | 30 | 0x03 19, 0x07 8, 0x02 2, 0x0A 1 | 51 | 0 |
| subVI, unwired | 6,596 | 935 | 5,661 | all 0x00 (unused pane slot) | 44 | 0 |
| constant | 1,177 | 916 | 261 | 0x30 88, 0x21 68, 0x70 55, 0x32 21, 0x03 14, 0x40 8, other 7 | 59 | 0 |

Two constant labels hold a newline. Field element check: see Layout rule.

**Constant, heap name label against type label:** 916 equal, 0 different, 0 type-only, 255 neither, 6 heap-only where the heap text is one NUL byte.

**SubVI against the callee's connector pane** (callee found by the node's label = file name; pane with the node's slot count; `polyIUse` excluded): 520 nodes compared. Connected pane slots: 2,267 type labels equal the callee's (and its control label), 10 differ. Not connected in the callee: 3,933 unlabelled, 2 labelled at the call.
- 5: `Enqueue.vi` slot 3, call says `Message Enqueuer in`, pane says `Message Enqueuer out`. The call's slot 3 has the same flat type as its input slot 11. 12 other `Enqueue.vi` calls say `out`. The bytes show no cause.
- 5: no label at the call, pane labelled (`Resolve Symbolic Paths.vi` slot 7 3x, `Split Text Into Words.vi` slots 0 and 8).

359 nodes (3,486 terminals) have no same-named file in the corpus. For wired terminals whose callee name is not in the corpus: 1,429 of 1,459 are labelled.

So a label is the **stored name of the type**, normally the callee's terminal name, not proven to be it.

## Choice

Both sources are one rule, so they fit one session. Command: `read-diagram-graph` only; no new option.

**Terminal keys** (every terminal), after `flat_index`, in this order:
- `label`: the stored bytes as ASCII, else null.
- `label_hex`: hex of the stored bytes when not ASCII, else null.
- `label_bytes`: stored length (the count).
- `label_truncated`: true when `label_bytes > 128`; `label`/`label_hex` then hold the first 128 bytes.

All four are null when `flat_index` is null, the flag 0x40 is clear, or the label is unread. An empty stored label gives `label: ""`, `label_bytes: 0`.

**`nodes` object:** add `label_limit: 128` and `labels_unread`, the count of listed terminals whose descriptor (nested one for a typedef) has flag 0x40 but no rule for its code/reftype, or bytes that do not fit the rule (`o` outside the payload, `1+L`+pad not ending it, typedef header not fitting). No new refusal; never fall back to a backward search.

**`rule["label"]`** and `LIMITS`: say that it is the label stored in the terminal's VCTP type descriptor; for a constant it matched the heap name label in the corpus; for a subVI terminal it normally, not always, equals the callee's terminal name.

**No page budget:** the cap per label bounds a 4,000-terminal page (below), so page boundaries do not change.

**Left out:**
- A join to the constant's heap name label: equal in all 916 cases, so it adds nothing.
- `OF__partID` 84 captions. The trial's B30 (`SubVI` on u1726, ddo u1715) is this caption: that constant has no name label and no type label, so **B30 stays open**.
- Reading callee files; `read-heap-values` and `read-connector-pane` output (unchanged).

## Cost

Simulated by inserting the four keys into the real CLI output and re-serialising with `indent=2` (first page holds all terminals for all three).

| file | terminals / labelled | stdout now | with keys | added |
|---|---|---|---|---|
| `Send Error Report.vi` | 21 / 15 | 32,787 | 35,854 | 3,067 |
| `Derive Target Method Name.vi` | 165 / 118 | 153,982 | 177,225 | 23,243 |
| `Actor Core.vi` (sha256 `135d50e68f002aea..`) | 154 / 109 | 142,929 | 164,485 | 21,556 |

At the caps (computed): per terminal at most 389 added bytes (128 non-ASCII bytes as hex), 136 when null; a 4,000-terminal page adds at most 1,556,000 bytes (544,000 all null). Time: 4,000 label reads take 0.003 s on the Python prototype; the three CLI runs took 0.09-0.10 s before the change.

## Test values

Locator: node uid `.s` slot. All values come from the prototype over the file bytes; pylabview gives the same labels.

1. `actor-framework/Core/ActorFramework/Report Error Msg/Send Error Report.vi`, sha256 `ff132a7fadc885c92af5e78352521e42f3b772b4001439d95ff6e11ac9c5c340`: u331.s2 (dco 346) flat 11 `error from sender` (17); u331.s0 flat 27 `Report Error Msg in` (19); constant u127.s2 (uid 237, dco 233) flat 27 `Report Error Msg in`. 15 of 21 terminals labelled, `labels_unread` 0.
2. `actor-framework/Providers/MessageRescripter/Support/Derive Target Method Name.vi`, sha256 `eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f`: `Traverse for GObjects.vi` is **u900** (node 19; not u7 as #1511 says): s11 `VI Refnum` (flat 57), s2 `References` (47), s3 `dup VI Refnum` (45), s4 all null (flat 4, Void). Constants: u1260.s7 `regular expression` (41); u1260.s5 all null (flat 20, refnum); u131.s5 `element` (61); u7.s0 `Traverse Target` (55, typedef). 118 of 165 labelled. The trial's other constant entries (by ddo uid in `.session/inputs/1503-verdicts.md`): u759.s1 `show call chain? (False)` (34), u759.s2 `error code (0)` (36), u759.s3 `is warning? (False)` (33), u1169.s1 `error out` (3).
3. `actor-framework/Core/ActorFramework/Actor/Launch Actor Core.vi`, sha256 `b86ebb66c9c47c1725329e693e611f82e6d6aa08dd445b70525875291894d03d`: constant u560.s1 flat 44 `options: Multiple Clones,\n  Fire & Forget` (41, one newline, ASCII).
4. `actor-framework/Core/ActorFramework/Inspection API/Ping msg/Drop Message Core.vi`, sha256 `4d84cce57449b64a9d51022d3a9be20cfa58bf30d79f2c40dfb9c5d1a7ade2c0`: u151.s5 flat 14 `error out` (9); a backward search would give `\terror out`.

Synthetic descriptors (whole `[size][flags][code][payload]`; wrap as `[u32 1] desc 0001 0000` for `parse_vctp`; each checked with the prototype):

| case | hex | expected |
|---|---|---|
| non-ASCII | `00064000018e` | label null, label_hex `8e`, label_bytes 1 |
| pad byte | `000c40210673746174757300` | `status` (6) |
| search trap | `001a40400001ffffffff000e0d4e6573746564204163746f7273` | `Nested Actors` (13) |
| over the cap | `00ce4000c8` + `41`*200 + `00` | 128 x `A`, label_bytes 200, truncated true |
| no rule | `000640370141` | nulls, counted unread |
| misfit | `000640210541` | nulls, counted unread |
| no flag | `00040021` | nulls, not counted |
| typedef | `001800f1000000000000000105782e63746c000a40210141` | `A` (1) |

## Design facts

Change:
- `src/lvagent/typelist.py:88` `TypeList`: add the label reader (table above); `_u2p2` :76, `parse_vctp` :117. It returns (no label | unread | stored bytes) and must not raise on an out-of-range payload.
- `src/lvagent/heapvalues.py:631` `attach_types`: it holds the parsed list. Also used by `read-heap-values --types` (:717) and `heappane.py:222`, whose output is `row["type"]`: return the label under a separate key only when the request asks, so their output stays byte-identical.
- `src/lvagent/heapvalues.py:365` `_nested_start` (typedef), :397 `_descriptor` (`(code, flags, payload)`).
- `src/lvagent/heapgraph.py:350` `graph`: the terminal dict (`"type": None, "flat_index": None`), the `typed` loop after `attach_types` (:453), the `nodes` object. `_bytes_keys` :220 truncates at `TEXT_LIMIT` 256 and emits no count: give the label its own four keys at 128. `RULE` :40, `LIMITS` :32.

Fixture builders: `tests/test_read_type_list_cases.py:95` `desc`, :101 `vctp_data`, :117 `file_of`; `tests/test_read_diagram_graph_cli.py:45` `obj`, :49 `lst`, :65 `term`, :77 `const`, :100 `built` (VCTP typeids 1 and 2), :107-124 cap builders.

Constants in force: `TERMINAL_LIMIT` 64, `PEER_LIMIT` 16, `TEXT_LIMIT` 256, `PAGE_TERMINAL_LIMIT` 4000, `PAGE_CONSTANT_LIMIT` 64, `PAGE_ITEM_NAME_LIMIT` 512, `CONST_JSON_LIMIT` 8192, `heapvalues.CLUSTER_KEEP` 4096, `rsrcread.MAX_SIZE` and `heapread.MAX_HEAP` 16 MiB, `--limit` 1-1000 (default 200). New: `LABEL_LIMIT` 128.

Refusals in force: those of `read-heap-wires` (`heap-sizespec-5` among them), `type-list-malformed`, `path-not-regular-file`. No new one.

**Unverified (no LabVIEW was run):** that the label is what LabVIEW shows on a terminal or constant; slot = connector pane slot (matched here by stored labels only); `OF__i` pre-order as LabVIEW's element numbering; the cause of the `Enqueue.vi` difference; the text encoding and display of newline or non-ASCII labels (the corpus has no non-ASCII one).

## Files

- `src/lvagent/typelist.py`, `src/lvagent/heapvalues.py`, `src/lvagent/heapgraph.py`.
- New: `tests/test_read_diagram_graph_labels.py` (synthetic cases and corpus values above).
- `docs/product/cli.md`: new section `Reading slice 28: terminal labels`, and the terminal keys, caps and rules of the slice 24 section (line 834 on).
- `docs/product/reading-guide.md` section 3 "Constant labels (call 6)": the heap join is no longer needed; print `label` in the graph script (its stdout figures change).
