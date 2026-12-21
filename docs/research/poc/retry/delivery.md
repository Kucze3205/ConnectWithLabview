# POC retry delivery (#1427): constant-1-separate.vi edited to return 7

**Outcome:** a changed VI exists and was produced offline; every LabVIEW-side claim (loads, no broken arrow, Run shows 7,
no version prompt) is **unverified** until the owner checks. No session ran LabVIEW. pylabview readiness: `status: ready`
(5f20e23d), used only for the BDPW rule text.

## Files

| File | sha256 | Note |
|---|---|---|
| original `docs/research/poc/pair/fixtures/constant-1-separate.vi` (3,919 B) | `5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8` | pinned |
| tool `docs/research/poc/retry/edit_constant.py` | not pinned (text file) | `python3 -B edit_constant.py FILE --value N --out OUT [--rule a\|minimal]` |
| asset `poc-retry-constant-7.vi` (3,919 B, release asset) | `bf3cdbcfd667a3ec016a4ac09e2039c3e12c7f519507299a06e0dca8394b8572` | `--value 7 --rule minimal` |
| alternate `poc-retry-constant-7-flags.vi` (3,923 B) | `3bccc1f03fcc1794c188c4200adfb4c0327267b8c76ce89204696c1ba81c61c0` | `--value 7` (rule a, adds the `flags 0200` leaf); try only if the asset fails to load |

## What was measured offline

- Blind description of add-separate and constant-1-separate: [description.md](description.md), blind sha256
  `6b40f3f1a34a000986bd943548a62021b2482a57e05111c812e8ced224b8a2f9` (taken before opening `authoring*.md`). Score: 13 right,
  1 wrong (wording), 3 missing (primitive identity, wire-table decoding, the sRN node's role).
- Tool self-check, `--value 2` on constant-1-separate (rule a): decompressed BDHb is **equal byte for byte** to
  constant-2-separate's (678 B); file 3,923 B, sha256 `77b3730b472de7788f20c75c91c390b2f38a70fa526dfd9f345565458487df5a`; the
  prefix `77b3730b` matches candidate A; 99 bytes differ from constant-2 (LVSR, RTSG, HIST, name byte, as in 0300).
  Extra check: `--value 1 --rule minimal` reproduces the original file byte for byte (same sha256).
- Tool finds the constant through `heapvalues.values(... OF__ConstValue, types=True)` (one decoded `int32` row, body 4 B);
  BDPW is recomputed as md5(pw+LVSR+0-salt) and md5(h1+md5(BDHb content)) after first checking that the original's BDPW
  recomputes. Refusals seen: add-separate (no constant: exit 1), value 2147483648 (exit 1).
- Asset vs original: 98 bytes differ, all inside BDHb payload [2268,2757) or BDPW hash_2 (BDPW 264..312); header,
  tables, name table, LVSR, RTSG, HIST and every other block are equal; size unchanged (compressed BDHb is again 489 B), so no
  offset moved. Reader re-read ([reread-diff.txt](reread-diff.txt)): BDHb 133 entries and FPHb 252 identical in names, depths, attributes, uids, labels and wire-table bytes; the
  only changed entry is `OF__ConstValue` index 105, body `00000001` -> `00000007` (`be_signed` 7); uid references, type
  list and block order identical.
- Save version: LVSR `26008000` (26.0.0f0) at file offset 36 and `vers` `26118001` (26.1.1f1) at offset 220 are identical
  in original and asset.

## Criterion table

| Criterion | Status | Evidence |
|---|---|---|
| Describe two unseen VIs | measured offline (partial) | description.md; reader output only; hash before authoring files |
| Change a value without LabVIEW | measured offline | asset above; the rule is a 1 -> 2 reproduction, extended to 7 by inference |
| Opens without broken arrow | **unverified** | owner step 2(a) |
| Behaves as asked (Run shows 7) | **unverified** | the bytes read 7; behaviour needs LabVIEW (owner step 2(b)) |
| Keeps save version | measured offline (bytes); LabVIEW view unverified | LVSR and `vers` bytes equal; no conversion prompt unverified (owner step 2(c)) |
| Files, report, instruction | done | this file |

Open risks (not measured): LabVIEW may check LVSR/RTSG/HIST/BDPW more strictly than the owner's 1 -> 2 load
(#1343) showed, because that load used a candidate with the same kept fields but the extra `flags` leaf; the minimal
asset omits that leaf (a smaller guess than rule a, but not the one that was loaded). Hence the alternate file.

## Owner instruction

1. Download `poc-retry-constant-7.vi` from the release assets and check its sha256 equals `bf3cdbcf...8572`.
2. Open it in LabVIEW 2026 26.1.1f1 32-bit. Do **not** save. Check: (a) no broken Run arrow, (b) Run shows 7 at the
   indicator, (c) no version-conversion or "load with warnings" prompt. Close without saving.
3. If it fails to load, try `poc-retry-constant-7-flags.vi` the same way and report which file, and any message.
4. File name: use the asset name as downloaded. The file keeps the internal name `constant-1-separate` in its resource
   name table (offset 3897; the tool does not rewrite it). If LabVIEW complains about a name mismatch, copy the file to a new
   folder as `constant-1-separate.vi` and open that copy instead (an identical name avoids the mismatch, but it must not
   overwrite the repository original).
