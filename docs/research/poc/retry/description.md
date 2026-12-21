# Blind description of two VIs (from reader output only)

Sources: `read-rsrc-inventory`, `read-heap-tree`, `read-heap-refs`, `read-heap-values --types`, `read-type-list`
(`docs/product/cli.md`), plus one own byte read (decompress BDHb of constant-1-separate.vi at heap offset 542).
No LabVIEW was run. "Reads as" means the parser's reading of bytes, not LabVIEW behaviour.

## constant-1-separate.vi (3,919 B, sha256 5fb16358...e6d8)

- Save version: LVSR `26008000` (26.0.0f0) at file offset 36; `vers` `26118001` (26.1.1f1) at offset 220.
- Block diagram (BDHb, 674 B decompressed, 133 heap entries): one diagram root (class `SL__diag`, uid 3).
- Nodes: one node, class `SL__sRN` (uid 7). Its terminal list has two elements:
  1. a front-panel terminal `SL__fPTerm` uid 70 (flags `04028040`), which carries a label object (uid 71) and
     refers to front-panel object uid 68 (`dco` leaf, uid=68; FPHb defines `SL__fPDCO` uid 68);
  2. a terminal `SL__term` uid 124 holding a diagram constant object `SL__bDConstDCO` (uid 118) with a numeric
     display object (`SL__stdNum`, uid 125, label part, cosmetic parts, `format` body `252e3066` = "%.0f").
- Constant: type id 3 = `NumInt32` (I32). `OF__ConstValue` body `00000001` at heap offset 542 (4 bytes, big-endian
  signed 1). So the diagram has one I32 constant of value 1.
- Wires: one signal (class `SL__signal`, uid 106) whose terminal list is [uid 124, uid 70], i.e. it connects the
  constant's terminal to the front-panel terminal node. Compressed wire table bytes `040800006c01` (not decoded).
  Direction is not stated by the reader; reading it as constant -> indicator is an inference.
- Front panel (FPHb): one `fPDCO` uid 68, type id 1 `NumInt32`, with a `stdNum` display and a label whose text is
  "Numeric"; the pane has the text "Pane". No other objects.
- No primitive/subVI node. Reads as: a VI whose single I32 indicator "Numeric" is wired to a constant 1.

## add-separate.vi (4,128 B, sha256 ae30143d...d15e)

- Same save-version fields as above (LVSR 26.0.0f0, vers 26.1.1f1).
- Block diagram (BDHb, 494 B compressed): one diagram root, `zPlaneList` of 4 elements, `nodeList` of 2.
- Nodes:
  - A primitive node `SL__prim` uid 285 (`primResID` 1050 = 0x041a, `primIndex` 103, shortCount 2), with three
    terminals, all type `NumInt32`:
    - term uid 291 (`overridableParm` dco uid 292, termBounds [0,10,21,21], `parmIndex` absent, extra fields
      inplace/override/overflow/quantize/maxWordLength): the first listed terminal, reads as the output;
    - term uid 294 (`parm` dco 295, `parmIndex` 1, termBounds [10,0,21,10]);
    - term uid 297 (`parm` dco 298, `parmIndex` 2, termBounds [0,0,10,10]).
  - A node `SL__sRN` uid 7 with three front-panel terminals (`SL__fPTerm`): uid 75, uid 115 (flags `04020040`) and
    uid 179 (flags `04028040`). Their `dco` references are 73, 113 and 177, which FPHb defines as three `SL__fPDCO`
    objects labelled "x" (73), "y" (113) and "result" (177), each type `NumInt32`.
  - The z-plane list orders: prim 285, then 179, 115, 75.
- Constants: none in the diagram (no `OF__ConstValue` row).
- Wires: three `SL__signal` objects, each joining two terminals:
  - uid 325: [291 (prim output-side terminal), 179 ("result")];
  - uid 314: [115 ("y"), 294 (prim parm 1)];
  - uid 303: [75 ("x"), 297 (prim parm 2)].
  Wire tables: `03080143`, `04080100191c`, `040800001923` (not decoded).
- Identity of the primitive is not in the reader output (only the numbers `primIndex` 103, `primResID` 1050). The
  file name says "add"; that is the name, not a reading. Reads as: a two-input, one-output I32 primitive node
  fed by controls x and y whose output goes to indicator "result". Which input is which operand is not stated.
- Front panel: three `stdNum` objects x, y, result (types 3 and others all `NumInt32`), pane text "Pane".

---

# Score (appended after the blind hash 6b40f3f1...a2f9; text above unchanged)

Reference: `docs/research/poc/pair/fixtures/authoring.md` (and `authoring-532.md`, which has nothing on diagram
content). Authoring says: constant-1 = "I32 constant 1 wired to one I32 indicator"; add = "I32 controls `x` (upper Add
input) and `y` (lower Add input), Add, I32 indicator `result`". Both saved in LabVIEW 26.1.1f1.

| # | Claim | Score | Note |
|---|---|---|---|
| 1 | constant-1: one I32 constant, value 1 | right | |
| 2 | constant-1: one I32 indicator (label "Numeric") | right | the label is not in authoring; not contradicted |
| 3 | constant-1: constant wired to the indicator, one wire | right | direction stated as inference only |
| 4 | constant-1: no primitive/subVI nodes | right | |
| 5 | add: three I32 front-panel objects x, y, result | right | labels from FPHb text rows |
| 6 | add: x, y feed the primitive, primitive output feeds result | right | |
| 7 | add: x -> primitive parm 2 (termBounds top), y -> parm 1 (lower) | right | consistent with x "upper", y "lower" |
| 8 | add: primitive is two-input one-output I32 | right | |
| 9 | add: primitive is Add | missing | not decoded (primIndex 103, primResID 1050); only the file name says add |
| 10 | add: no constants on the diagram | right | |
| 11 | add: which input is which operand not stated | right (hedge) | authoring gives x upper / y lower |
| 12 | save version LVSR 26.0.0f0 / vers 26.1.1f1 | right | authoring: 26.1.1f1; LVSR value 26.0.0f0 not in authoring, not contradicted |
| 13 | add: "overridableParm" terminal "reads as the output" | right | first term (uid 291) is wired to `result` |
| 14 | add: "types 3 and others all NumInt32" | wrong (sloppy) | wording error; all six FP and three BD typeDescs are NumInt32, nothing "other" |
| 15 | add: wire tables decoded | missing | `compressedWireTable` bytes left undecoded |
| 16 | add: sRN node's role (front-panel terminals container) | missing | described as a node with three fPTerms; its meaning is not decoded |
| 17 | constant-1: sRN node holds the constant's term inside its termList | unverified | structure as read; authoring says only "constant wired to indicator" |

Tally: 13 right (incl. hedge), 1 wrong (wording), 3 missing/undecoded. Row 17 cannot be scored from authoring.
