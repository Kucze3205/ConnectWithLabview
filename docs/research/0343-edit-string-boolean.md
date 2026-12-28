# 0343: editing a string or Boolean block diagram constant (task #1652)

## Question

When the value of a string or Boolean block diagram constant changes, which bytes besides the value must change?

STRING: rule settled

BOOLEAN: rule settled

Both rules cover only constants with **no data space copy** (see Coverage). Nothing here was run in LabVIEW; every statement about LabVIEW is unverified. Marks: **[M]** measured, **[R]** read, **[I]** inferred.

Corpus: `actor-framework/` of the prepared environment, 405 `.vi` files; "eligible" means the family 1 conditions of `0342-writing-direction.md` (376 strings, 358 eligible; 239 Booleans, 232 eligible). Second parser: pylabview 5f20e23d.

## Rule

### Both types: change

1. **The `OF__ConstValue` entry** in `BDHb`: header size bits, length field and body. Tag, scope and attributes stay. **[M]**
2. **Heap bytes 0..3**, the length of the rest of the heap **[R]** (`heapread.py:112`). No other count or offset changes: open entries carry no length **[R]** (`heapread.py:101-185`), and after each edit every other heap object read the same **[M]**.
3. **Container**: compressed block, its sizes, later resource offsets and header fields, as `viedit.py:271-290` does today **[R]**.
4. **`BDPW` bytes 32..47** = md5(hash_1 + md5(heap[4:])). Stored hash_1 (bytes 16..31) is **kept** **[R]** (0342). `viedit.build` as it is rewrites hash_1 with a zero salt (`viedit.py:131-134`), so it needs the family 1 change.

### Flattened value and size form

- A value whose flattened bytes are all zero carries **one extra `00`**. Exact on 781 constants of 9 type codes, no exception **[M]** (`0343-zeropad.py`).
- Body of 1..4 bytes: the size is in the header. 5..253: header size 6 and one length byte. 254..65535: size 6, `FF`, u16. These are the only forms among 95 169 size 6 entries of all `BDHb` and `FPHb` (94 428 short, 741 `FF`) **[M]** (`0343-fields.py`). `FE` + u32 was not seen.

### String (type code `0x30`)

- Body = u32 length + bytes; empty = `00000000 00`. A string body is never under 5 bytes, so the size is always 6. Example: `Core/ActorFramework/tracing/Support/Generate Trace.vi`, uid 1020, `BDHb` offset 5058: `00000012` + `AFDebugTraceFormat` **[M]**.
- **Encoding**: no byte ≥ 0x80, no CR and no NUL in the 358 values; 8 contain LF, stored as `0A` **[M]**. The code page of non-ASCII text is not established.
- **The text is not stored again** inside the constant's own heap objects (no `OF__text` of 358 subtrees equals it) **[M]** (`0343-subtree.py`).
- **Bounds: keep.** The text part (`SL__label`, part id `0B`) has bounds that follow the text (one-line median 6.2 px per byte), and the constant is that plus (2, 4) in 316 of 349 **[M]** (`0343-bounds.py`). After an edit they are stale; whether LabVIEW clips, wraps or resizes is unverified. Wires attach at these bounds **[I]**.

### Boolean (type code `0x21`)

| Value | `OF__ConstValue` | `OF__index` in `SL__multiCosm`, part id `15` | eligible |
|---|---|---|---|
| True | header size 1, `01` | entry `24 90 01`, directly before `OF__table` | 154 of 154 **[M]** |
| False | header size 2, `00 00` | no entry | 78 of 78 **[M]** |

The 2-byte form is `00` plus the extra zero byte. No third form among 239. True→False rewrites the value and removes `OF__index`; False→True rewrites it and inserts the entry. `OF__index` is the only other field of the constant that splits True from False **[M]** (`0343-fields.py`); it selects the shown state image **[I]**. Examples, `Core/ActorFramework/Actor/Actor Core.vi`: uid 752 True, value at 12192, `OF__index` at 12119; uid 2129 False, value at 2524.

### Copies outside `BDHb`: keep, or stop

Of 164 eligible strings of 12+ bytes (byte search and structural parse agree) **[M]** (`0343-copies.py`, `0343-owners.py`, `0343-targets.py`):

| Where | Constants | What the copy is | Action |
|---|---|---|---|
| `VCTP` | 50 | the `label` of a type descriptor: a **name** | keep |
| `DFDS` | 44 | the constant's **own default data** | stop |
| `LIbd` | 1 | a linked subVI's name (`Read Attributes.vi`, `Build Read Attributes.vi` uid 2777) | keep |

**The `DFDS` copy.** `TM80` lists type-map indices with flags. Indices below the `DTHP` IndexShift are not used by any heap `OF__typeDesc`: they are data space entries. No constant (0 of 590) has `DFDS` data at its own heap type index. A constant's copy is an entry below the shift whose `VCTP` descriptor is the one of its dco or ddo `OF__typeDesc` **[M]** (`0343-link.py`).

- **Strings**: 67 such String entries, flags `0x26000`. 64 pair one to one with a constant by (descriptor, value). 3, all in `Tooling/support/Prompt to Confirm Archival.vi`, pair with none (texts of theirs also sit in `FPHb` `OF__DefaultData`) **[M]** (`0343-space*.py`).
- **Booleans** have copies too, which a byte search cannot show: 17 entries, flags `0x2f000`, all True, each sharing its descriptor with True constants; in one of 14 (file, descriptor) groups there are fewer entries than constants **[M]** (`0343-tm.py`).
- **Default values**: the entry of a False or empty constant has flag bit `0x800` and `DFDS` stores nothing for it **[M]**; **[R]** pylabview `LVblock.py:2494-2500` (bits 3, 10, 11: no data; bits 13, 0: data). So a change between default and non-default would flip that bit and insert or remove `DFDS` data **[I]**.
- **Finding the copy**: possible when exactly one constant and one entry have that (descriptor, value). Descriptors are shared (up to 9 constants), so it is not always possible. Example, `Tooling/PrepareIESource.vi`: string uid 1040 has its copy at `TM80` index 44, True Boolean uid 318 at index 48 (`DFDS`, below the shift).
- **A file with none**: no `TM80` and no `DFDS` block (48 of the 156 eligible files with such constants), or no entry below the shift that shares the descriptor and has bit 13 or 0.

**In-memory edits** (`0343-edit.py`, own writer, read back by pylabview): `Actor Core.vi` uid 2129 False→True and uid 752 True→False; `Generate Trace.vi` uid 1020 to 300 bytes (`FF` form); `.../tracing/Support/Get Clone Name.vi` uid 103 to `ab`; one string to empty (`.../Trace Generation/Generate Trace for New Time Delayed Message.vi` uid 227). Each new value read back; no other `BDHb` object differed, `FPHb` was equal, only `BDHb` and `BDPW` changed, and hash_2 holds **[M]**.

## Coverage

| | Total | Fail family 1 | Eligible | **Covered** | Left out |
|---|---|---|---|---|---|
| String | 376 | 18 | 358 | **269** (247 text, 22 empty) | 81 + 8 |
| Boolean | 239 | 7 | 232 | **205** (136 True, 69 False) | 27 |

- 81 strings (69 text, 12 empty) and 27 Booleans (18 True, 9 False): a data space entry may be theirs. Editing `DFDS` is not proposed: whether LabVIEW reads it is unknown, and `lvagent` has no `DFDS` parser.
- 8 strings: empty constants of object class `SL__bDFixed`, not `SL__stdString`; not studied.

## Conditions

Stop and change nothing when:

| Test | Reason |
|---|---|
| a family 1 file condition fails (password, compiled code, one `BDPW` of 48 bytes, hash_2) | the file cannot be re-signed |
| uid is not one `SL__bDConstDCO` with one `OF__ConstValue` | wrong target |
| type code and ddo class are not `0x30` + `SL__stdString` or `0x21` + `SL__stdBool` | rule not measured |
| body is not u32 n + n bytes (plus `00` if n = 0), or not `01` / `0000` | unknown form |
| old value differs from the expected one, or new equals old | request is stale or empty |
| an entry below the `DTHP` shift shares the dco or ddo descriptor and has flags `& 0x2001` | possible data space copy |
| `TM80`, `DTHP` or `VCTP` does not parse, or a typeid is out of range | the previous test cannot be made |
| Boolean: not exactly one `SL__multiCosm` part `15` with `OF__table`, or `OF__index` does not match the old value | unknown layout |
| new string has a byte other than LF or 0x20..0x7E | encoding, CR and tab not established |
| new body over 65535 bytes | size form not seen |
| re-reading the output shows any other heap change | writer error |

`TM80` inflated: count, first index (only if count > 0), then count flag words; each is u16, or u32 when its top bit is set **[R]** (pylabview `LVblock.py:3335-3344`, `LVmisc.py:372-382`). The test is `data_copies` in `0343-edit.py`.

## Targets

Each is the only constant of its type in its VI, covered, and not named elsewhere in `docs/research/`. All need family 1. Folder: `Providers/MessageMakerProvider/_Message Maker/`.

| Path under the folder, sha256 | uid | Old | Request |
|---|---|---|---|
| `_Maker Classes/Message Scripter/Get Send Method Path.vi`, `f51826e3d5ef549fd38f9a9e20c626f7b3e5c508f9d2709cb210b990f045caea` | 266 | `Send %s.vi` | "Make the string constant say `Dispatch %s.vi`." |
| `_support/Filter For Replacement Terms.vi`, `d4836fbd3424b784c2e973a186f97f6e845e2d44e3117de62e2595725dfd21b3` | 291 | True | "Set the Boolean constant to False." |
| `_support/Create Send Method.vi`, `aa238d740b94869bd10c1eebc136023fb00d526bcb7318e4b6bad1aec37b542a` | 638 | False | "Set the Boolean constant to True." |

## Owner steps

The byte rule for covered constants needs no owner pair. Only LabVIEW can show that it accepts an edited file, and what it does with a data space copy. One set, LabVIEW 2026:

1. Copy the whole Actor Framework folder.
2. Open `Tooling/PrepareIESource.vi` (sha256 starts `e920b0e23ded90d0`), change nothing, File > Save As `control.vi` in the same folder. Close.
3. Open the original again. Change the string constant `vi.lib\LabVIEW Icon API` to `vi.lib\changed for test` and set both True Boolean constants to False. File > Save As `changed.vi`. Close.
4. Send the original, `control.vi`, `changed.vi` and the LabVIEW version. (Shows whether `DFDS` and `TM80` change; this could add up to 108 targets.)
5. Once an edit tool exists: open its output for one target above; record load messages, the Run arrow, the shown value and whether its box clips the text.

## Open

- LabVIEW accepting an edited file, and its use of the `DFDS` copy on load or run: unverified.
- Why only some files store data space entries; save version does not separate them **[M]** (`0343-perfile.py`).
- 5 non-empty strings in files with String copies have no entry holding their value; unexplained. The condition above leaves them out.
- Non-ASCII text, CR, tab, bodies over 65535 bytes.
- #1646 counted 57 `VCTP` and 49 `DFDS` of 170 before the family 1 filter; here 50 and 44 of 164.

Scripts in `.session/artifacts/`, run from the repository root after `mkdir .session/m`, in this order: `0343-scan.py` (collect), `0343-dump.py`, `0343-zeropad.py`, `0343-subtree.py`, `0343-fields.py`, `0343-bounds.py`, `0343-copies.py`, `0343-classify.py`, `0343-owners.py`, `0343-dfds.py`, `0343-space.py`, `0343-space2.py`, `0343-space3.py`, `0343-wiring.py`, `0343-perfile.py`, `0343-bool.py`, `0343-link.py`, `0343-tm.py`, `0343-edit.py`, `0343-targets.py`, `0343-offsets.py`, `0343-check.py` (hashes this document cites).
