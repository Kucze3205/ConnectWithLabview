# 0300 binary constant edit re-check (#1340)

Verdict: partial

One line: the 1 -> 2 heap edit, the BDHb recompression, the size/offset fixes and BDPW chunks 1/2 are reproduced byte for byte offline. The candidate still differs from `constant-2-separate.vi` in LVSR (4 regions), RTSG and HIST, which no prepared source rule explains. No LabVIEW ran; nothing below says how LabVIEW treats the candidate.

## Inputs

- pylabview readiness: `pylabview-readiness.json` in `LABVIEW_ENVIRONMENT` has `status: ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1`, MIT. It was read as source only; pylabview was not run or imported.
- Source rules read (`pylabview/LVblock.py`): `BDPW.recalculateHash1` :4570-4607, `recalculateHash2` :4609-4636, `getPasswordSaltFromTerminalCounts` :4430-4434, `scanForHashSalt` :4436-4511, BDH `getContentHash` :5233-5235, `LVSR`/`LVSRData` field list (`LVinstrument.py:269-296`).
- Fixtures: the nine VIs in `docs/research/poc/pair/fixtures/`; eight sha256 values equal `pins.json`. `constant-1-separate-control.vi` (#532) is not in `pins.json`; its sha256 is `8eeaa0b264ef...` (first 12 digits, full value in `bdpw-table.json`).
- Parsers (read only): `lvagent.rsrcread.parse`, `lvagent.heapread.decompress`, `read-type-list` (slice 16).
- Scripts and raw output, session only (`.session/artifacts/`, not committed): `build_candidate.py`, `bdpw-table.json`, `tl-*.json`, `typedesc-c2.json`, the candidate VIs. A measuring script `bdpw.py` and `cmp.py` lived in `.session/m/`.
- BDPW inputs per file: password md5 = block bytes [0,16); LIBN = the file has no `LIBN` block, so the content is empty (pylabview :4586-4591); LVSR = whole 160-byte block payload; BDH hash = md5 of the `BDHb` content, that is the decompressed heap without its 4-byte inner length (:5226-5235; the same rule for `BDHb`, 670/674 bytes for the constants); salt = 12 bytes, three little-endian u32 (number, string, path terminal counts).
- Salt: pylabview derives it from connector/interface terminal counts (CPC2/VCTP, :4448-4488) or, failing that, by brute force. This session did not derive it from the VCTP. It searched counts 0..39 per field for the value that reproduces the stored hash_1. The first hit on all nine files is (0,0,0). pylabview itself names the zeroed-salt case (:4490).

## BDPW table

Rule: hash_1 = md5(password_md5 + LIBN + LVSR + salt); hash_2 = md5(hash_1 + md5(BDHb content)). Chunk 0 is md5 of the empty string (`d41d8cd9...`) in all nine files.

| file | chunk 0 | chunk 1 (stored, first 4 bytes) | chunk 2 (stored, first 4 bytes) | BDHb content bytes | chunk 1 | chunk 2 |
|---|---|---|---|---|---|---|
| add-normal | empty md5 | 6318b58d | 2194919b | 853 | match | match |
| add-separate | empty md5 | d70427e4 | 62f0b25c | 853 | match | match |
| subtract-normal | empty md5 | 86efcca9 | 1208e850 | 853 | match | match |
| subtract-separate | empty md5 | 64aa78b5 | 262cc94b | 845 | match | match |
| constant-1-normal | empty md5 | a85464e2 | 1d70ee02 | 670 | match | match |
| constant-2-normal | empty md5 | 20e302e0 | ebdfcde5 | 674 | match | match |
| constant-1-separate | empty md5 | 93f014ff | 0e88aab4 | 670 | match | match |
| constant-2-separate | empty md5 | 61f7929c | 4321fe1e | 674 | match | match |
| constant-1-separate-control | empty md5 | 93f014ff | 0e88aab4 | 670 | match | match |

Nine of nine files match on both chunks, with salt (0,0,0) and no LIBN. Chunk 2 was computed with the stored chunk 1 (which matched), so each chunk is checked independently. All files have `BDHb` and the BDPW payload is 48 bytes. This closes the 0106 gap on chunks 1/2 (:16-18, :32) for these files: the rule reproduces them, and it explains why BDPW differs while BDHb is equal across save modes (P7): chunk 1 depends on LVSR, which differs across modes.

## Typeid

Command (repository root, per the task; saved output in `.session/artifacts/tl-*.json`): `read-type-list docs/research/poc/pair/fixtures/constant-{1,2}-separate.vi --expect-sha256 <pins.json value> --typeid N`.

- Heap rows from `read-heap-values --heap BDHb --tag OF__typeDesc` on constant-2-separate: two `OF__typeDesc` bodies. Offset 210, body `03`, enclosing `bDConstDCO` (uid 118). Offset 536, body `04`, enclosing `stdNum` (uid 125) inside `bDConstDCO`; this node's next sibling at 540 is `OF__ConstValue`.
- Rule: pylabview `HeapNodeTDDataFill.findAndStoreTD` (`LVheap.py:1969-1979`) takes the `OF__typeDesc` child of the value's parent. `OF__ConstValue` itself is not a `HeapNodeTDDataFill` class in the prepared source (0106 :23), so that rule is applied by analogy to the sibling typeDesc at 536: **typeid 4**. This is an inference from sibling position, not a rule stated for ConstValue.
- Join, same in constant-1-separate and constant-2-separate: `heap_slice` count 4, `index_shift` 3, flat count 5, top count 6. typeid 4 -> top index 6 -> flat index 4. typeid 3 (the DCO) -> top index 5 -> flat index 4 as well.
- Descriptor flat index 4: offset 189, size 5, flags 0, `type_code` 3, `type_label` **NumInt32** (pylabview `TD_FULL_TYPE` label), payload `00`. It matches the author-reported I32 and the four big-endian value bytes. The descriptor and typeids are equal in both files, so the value edit needs no type change.

## Candidate diff

Build (`.session/artifacts/build_candidate.py`): start from constant-1-separate; heap offsets as 0106 P1/P2: insert the leaf `44 20 02 00` at decompressed offset 312, set the body at 542..546 from `00000001` to `00000002` (it ends at 550 after the insertion); inner length 670 -> 674 and outer declared size 674 -> 678; recompress with zlib level 6; fix the block padding, the later resource-table offsets, data size, metadata offset and the duplicate header; recompute BDPW. Result: 3923 bytes (= constant-2-separate), resource order and all block offsets equal.

- The edited heap equals constant-2-separate's decompressed BDHb byte for byte. zlib level 6 reproduces constant-2's compressed stream exactly (found by trying levels 0..9 on constant-2's own heap, then applied to the candidate), so the BDHb payload is identical.
- Candidate A (LVSR, RTSG, HIST kept as constant-1; sha256 `77b3730b...`; 99 bytes differ from constant-2):

| resource | equal to constant-2? | remaining difference | status |
|---|---|---|---|
| BDHb, VCTP, DTHP, FTAB, MUID, BDSE, VITS and all others | yes | none | n/a |
| BDPW | no | chunks 1 and 2 (32 bytes) | explained: consequence of LVSR. With constant-2's LVSR (candidate B) the recomputed BDPW equals constant-2's exactly |
| LVSR | no | byte 26 (`02` -> `22`); [52,68) `viSignature`; [80,96) `field50_md5`; [120,136) `field78_md5` | **unexplained**: pylabview stores these fields (`LVblock.py:3544-3560`, `3589-3603`) and has no rule to compute them; `LVinstrument.py:287` says only that the signature is "a hash identifying the VI file" |
| RTSG | no | whole 16-byte GUID (`82543326...` vs `938a0298...`) | **unexplained**: pylabview only stores the GUID (`LVblock.py:5350-5363`) |
| HIST | no | byte 11: `02` -> `03` (a u32 at [8,12) of the 40-byte block) | **unexplained**: pylabview `HIST` has no structure (`LVblock.py:3068-3074`); a counter is a guess |
| name text in the resource name table | no | one byte, `constant-1-separate` -> `constant-2-separate` (file name) | explained by the file name; an edit saved as constant-1-separate.vi would keep `1` |

- Candidate B (diagnostic, LVSR taken from constant-2; sha256 `15c1819d...`): 18 bytes differ from constant-2: RTSG 16, HIST 1, the file-name byte 1. Everything else, BDPW included, is identical.

LVSR byte 26 is part of the u32 at 24 (`instrState` in the pylabview field list); `02` -> `22` sets one bit. Whether LabVIEW changes it on the value edit, on the save, or for another reason is not established.

## Not established

- No LabVIEW behaviour: broken arrow, run result, save version, whether LabVIEW accepts the candidate, or whether it verifies LVSR/RTSG/HIST against the heap, are unverified.
- Source rules for LVSR byte 26 and the three LVSR md5 regions, for RTSG, and for the HIST counter. Also whether those values come from the 1 -> 2 edit or from a re-save: there is no unchanged-diagram re-save control for the separate mode (0106 :24; `constant-1-separate-control.vi` has the same BDPW as constant-1-separate and was not diffed further here).
- The salt derivation from VCTP terminal counts was not run; (0,0,0) is a search result that reproduces the stored hash_1 on these nine files.
- The typeid 4 for ConstValue is the sibling-typeDesc inference above. Other value types, other versions, `normal` mode (DFDS also changes, 0106 P8) were not tested; the candidate is for the separate pair only.
- The edit's generality: the offsets 312 and 542 are those of this VI.

## What next

- Verdict is `partial`, not `reproduced`: LVSR, RTSG and HIST differences are unexplained. Candidate A is usable as an owner test only as an unverified guess: if LabVIEW does not check those regions it might load; no claim is made.
- Suggested for the shaper: either accept an owner check of candidate A and B (`.session/artifacts/candidate-*.vi`; these are session files, to be uploaded as release assets if the epilogue lists them) in LabVIEW 2026 26.1.1f1 32-bit, recording only whether each opens unbroken and its value, or continue with reader slice 17 and treat LVSR/RTSG/HIST as the next source question (a primary source for those fields).
- Do not rerun the BDPW table or the typeid probe: both are settled for these nine files.
