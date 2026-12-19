# 0295 reading slice 15: linker ident labels, measurements (part 1)

Task #1316 (researcher). Measures only; no spec, no product code. Raw output and scripts: `.session/artifacts/` (not committed).
Labels are pylabview's class names, not LabVIEW's, and not a dependency, sub-VI call or typedef claim.

## Sources

- pylabview readiness (`$LABVIEW_ENVIRONMENT/pylabview-readiness.json`): `status: ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1`, MIT.
- File `pylabview/pylabview/LVlinkinfo.py` (4,470 lines by `split("\n")`), sha256 `43afc0286fedf1949e45283ef1d115a8c058c04e4bf2278159952611e44b6615`.
- `newLinkObject(vi, blockref, list_ident, ident, po)`: **lines 4235-4469** (`def` :4235, last statement `return ctor(...)` :4469, end of file). An if/elif chain setting `ctor`; first branch :4238, last branch :4464 (`.2TD`); no match raises `AttributeError("List {} contains unrecognized class {}")` (:4467).
- Caller `LVblock.py:2287` (and :2355): `newLinkObject(self.vi, blockref, section.ident, lnkobj_ident, po)`; `section.ident` is the 4 bytes after `00 01` at the block start (`LVblock.py:2265`) = slice 14 `header_ident`; `lnkobj_ident` = the 4 bytes after `00 02` = slice 14 row `ident`. So `list_ident` is known per block.
- Table, parsed from the source text (scripts `.session/m/parse_table.py`, `flatten.py`; listing in `.session/artifacts/`): **114 branches**; every `ident in (b'X',)` names one ident. Nine branches have a second, conditional clause `or list_ident in (...) and ident in (...)`: they add 9 conditional-only idents. **123 distinct idents** (114 unconditional + 9 conditional-only), **113 distinct classes** (`HeapToUDClassAPILink` serves `HOPI` and `UDPI`). First match wins; no ident has two unconditional branches. A pair with no branch raises (`:4467`).
- Idents are case-sensitive (`VIFl`/`VIFN`, `VIVl`/`VIVr`, `C2VI`/`C2vi`). `.2TD` (:4464) is the only non-`[A-Za-z0-9]` ident: slice 14's marker regex cannot see it (from reading the regex, not run: a block holding one would be refused `linkinfo-count-mismatch`; 0 in the corpus).

## Table

`ident=Class`, class names with the prefix `LinkObj` dropped (the label is `LinkObj` + name). Unconditional (114):

```
.2TD=NonVINonHeapToTypedefLink; AP2A=APIToAPILink; AP2C=APIToChildAPILink; AP2I=APIToNearestImplVILink; AXDT=ActiveXBDToTypeLib; AXTL=ActiveXTLibLinkObj; AXVT=ActiveXVIToTypeLib; BSVR=VIToStaticVILink; C2Pr=UDClassLibToPrivDataCtlLink; C2VI=UDClassLibToMemberVILink; C2vi=UDClassLibToVILink; CBMS=MSCallByRefToMSLink; CCLO=CCSymbolLink; CILO=ContainerItemLinkObj; CLIB=UDClassLibrary; CMem=MemberVIItem; DDPI=DDODefaultDataToUDClassAPILink; DNDA=HeapToAssembly; DNVA=VIToAssembly; DOPI=DDOToUDClassAPILink; DRPI=CreOrDesRefToUDClassAPILink; DSCB=DSToCallByRefLink; DSCN=DSToCINLink; DSDS=DSToDSLink; DSEF=DSToExtFuncLink; DSSC=DSToScriptLink; DSSV=DSToStaticVILink; DSVl=DSToVariableRelativeLink; DSVr=DSToVariableAbsoluteLink; DyOM=DynInfoToUDClassAPILink; EiVr=VIToEIOLink; FBIV=FBoxLineToInstantnVILink; FPPI=UDClassDDOToUDClassAPILink; GIAY=GIToAbilityVI; GINT=HeapToGInterface; GIVI=GIToAbstractVI; GUGV=GenIUseToGenVILink; H2CC=HeapToCCSymbolLink; H2LD=HeapToLibraryDataLink; HEIR=UDClassLibInheritsLink; HOPI=HeapToUDClassAPILink; HOXF=HeapToFilePathLink; HVIR=HeapToVILink; HXCI=HeapToXCtlInterface; HXNI=HeapToXNodeInterface; HpCI=HeapToContainerItemLink; HpEr=HeapToEIOLink; HpEx=HeapNamedLink; HpFN=HeapToFileNoWarnLink; HpFl=HeapToFileLink; HpVI=HeapToVINamedLink; HpVL=HeapToVariableRelativeLink; HpVr=HeapToVariableAbsoluteLink; IUIV=IUseToInstantiationVILink; IUPR=IUseToProgRetLink; IUVI=IUseToVILink; IVGV=InstantiationVIToGenVI; IVOV=InstanceVIToOwnerVI; LIBR=GInterfaceLink; LVXC=XCtlInterfaceLink; MNMS=MSNToMSLink; MSIM=MSToMSImplVILink; MUDF=MathScriptLink; NCIN=NodeToCINLink; NEXF=NodeToEFLink; NSCR=NodeToScriptLink; OBDR=OMHeapToResource; OVIR=OMVIToResource; OXTR=OMExtResLink; PNOM=PropNodeItemToUDClassAPILink; PUPV=PIUseToPolyLink; RCFL=HeapToRCFileLink; RFil=RCFilePathLink; RVPI=DataValueRefVIToUDClassAPILink; SCVI=StaticCallByRefToVILink; SVVI=StaticVIRefToVILink; TDCC=TypeDefToCCLink; UDPI=HeapToUDClassAPILink; V2CC=VIToCCSymbolLink; V2LD=VIToLibraryDataLink; VIAV=VIToAdaptiveVILink; VICC=VIToCCLink; VICI=VIToContainerItemLink; VIFN=VIToFileNoWarnLink; VIFl=VIToFileLink; VIGV=VIToGenVI; VIIV=VIToInstantiationVI; VILB=VIToLib; VIMS=VIToMSLink; VIPI=VIToUDClassAPILink; VIPR=VIToProgRetLink; VIPV=VIToPolyLink; VIRC=VIToRCFileLink; VIVI=VIToStdVILink; VIVl=VIToVariableRelativeLink; VIVr=VIToVariableAbsoluteLink; VIXC=VIToXCtlInterface; VIXF=VIToFilePathLink; VIXN=VIToXNodeInterface; VRPI=HeapObjToUDClassAPILink; VTVN=VIToVINamedLink; XCXI=XCtlToXInterface; XFil=FilePathLink; XHPR=HeapToXNodeProjectItemLink; XIMD=XIToMethodVI; XINT=XInterfaceLink; XIPY=XIToPropertyVI; XNDI=XNodeInterfaceLink; XNEF=XNodeToExtFuncLink; XNFP=XNodeToFilePathLink; XNVI=XNodeToVILink; XNXI=XNodeToXInterface; XPLO=XNodeProjectItemLinkObj; XVPR=VIToXNodeProjectItemLink
```

**Conditional (9 idents; the condition is `list_ident`, which is the block's `header_ident`, `LVlinkinfo.py:4272-4330`)**, in dispatch order, first match wins:

| ident | class (list_ident in) | line |
|---|---|---|
| `LVCC` | TypeDefToCCLink (`FPHP`), then VIToCCLink (`LVCC`,`LVIN`,`BDHP`) | 4272, 4330 |
| `CCCC` | VIToCCLink (`LVCC`,`LVIN`,`BDHP`) | 4330 |
| `LVIN` | VIToStdVILink (`LVIN`,`BDHP`) | 4324 |
| `LVPR` | VIToProgRetLink (`LVIN`) | 4326 |
| `POLY` | VIToPolyLink (`LVIN`,`BDHP`) | 4328 |
| `LVSB` | DSToCINLink (`VIDS`,`BDHP`) | 4316 |
| `XFun` | DSToExtFuncLink (`VIDS`,`BDHP`) | 4314 |
| `SFTB` | DSToScriptLink (`VIDS`) | 4318 |
| `VIDS` | DSToDSLink (`VIDS`) | 4312 |

Reading: the label of a row is a function of (`header_ident`, `ident`). The 114 unconditional idents ignore the header. A conditional ident whose header is not in its list has no class: pylabview raises, label `null`.

## Coverage

Method 1: the 2,526 slice 14 rows of the 442-file corpus (`src/lvagent/linkinfo.py` `decode_block`; same counts as 0290 `## Coverage`: 811 + 511 + 1,204; 442 x 3 = 1,326 blocks) looked up as (`header_ident`, `ident`) in the table above (`.session/m/coverage.py`, listing `.session/artifacts/coverage.tsv`).

| | LIvi | LIfp | LIbd | all |
|---|---|---|---|---|
| distinct idents | 8 | 3 | 11 | 19 |
| matched (unconditional branch) | 8 | 3 | 10 | 18 |
| unmatched | 0 | 0 | 1 (`TCPI`) | 1 |
| matched only by a conditional branch | 0 | 0 | 0 | 0 |
| rows matched / unmatched | 811 / 0 | 511 / 0 | 1,122 / 82 | 2,444 / 82 |

Unmatched: LIbd 82 rows (`TCPI` in 62 files, all header `BDHP`; `TCPI` occurs nowhere in pylabview, Grep 0). Distinct (`header_ident`, `ident`) pairs: 24. No ident maps to two classes over the corpus. Header idents seen: `LVIN`, `LVCC` (LIvi), `FPHP`, `BDHP`. **The 9 conditional idents and the `FPHP`/`LVCC` branch occur in no corpus row**: the conditional rule is untestable on the corpus; tests need synthetic blocks ([fix]).

## Second method

pylabview's own code (parser output, not LabVIEW), imported from the environment, run by scripts `.session/artifacts/second_method.py` and `full_parse.py` (PIL is not installed: a mock module stands in; `-W ignore` hides pylabview's SyntaxWarnings).

| check | rows/objects | same class | disagreements |
|---|---|---|---|
| `newLinkObject(None, None, header, ident, stub-po)` on all 2,526 rows | 2,526 | 2,444 | 0 (82 `TCPI` rows: pylabview raises `unrecognized class`, table says none) |
| full `VI(po, rsrc_fh)` parse of 20 files (`Actor Core.vi` + every 22nd corpus file), class of each parsed object | 95 objects (of 135 slice 14 rows in those files) | 95 | 0 |

The 40 rows missing from the full parse are pylabview's own parse failures in those files (`FPPI`/`DyOM` "Offset List length exceeds limit", `VIPI`/`FPPI` "incorrectly ended with 0", `TCPI` unrecognized): pylabview stops a block list at the first failure, slice 14's byte scan does not. So a label is the class pylabview's dispatch picks for the stored pair; it says nothing about whether pylabview can parse the entry (not a defect of slice 14).

## Slice choice

Smallest sound slice (measured reasons in brackets):

- **Row**: add `ident_label` after `ident` (string `LinkObj...` as pylabview names it, or `null`). One lookup `(header_ident, ident)`; `null` means "pylabview's `newLinkObject` has no class for this pair" (one reason covers an unknown ident, e.g. `TCPI` in 82 rows, and a conditional ident whose header is not listed). No second reason field.
- **Conditional idents**: resolved from the block's `header_ident` (= pylabview `list_ident`, `LVblock.py:2265,2287`), table keeps the `list_ident` tuple per branch; no `null` is needed for them beyond the rule above. No corpus row exercises it.
- **Block summary**: no label. `header_ident` is pylabview's `list_ident`, not a dispatch key; `LVIN`/`LVCC` are dispatch keys only as entry idents, so a label of the header would be a wrong class. Add nothing there (the issue allowed it; measured reason above).
- **`label_source`**: one object per result, in `link_entries` after `notes`: `{source: "pylabview 5f20e23d", source_file: "LVlinkinfo.py", source_function: "newLinkObject", source_lines: "4235-4469", source_sha256: 43afc028...4b6615 (full in Sources), source_commit: 5f20e23d... (full), note}`; the note: labels are pylabview class names, not LabVIEW names, not a dependency, sub-VI call or typedef claim.
- **`limits`/`notes`**: `limits` last clause becomes: "the meaning of idents is not decoded: `ident_label` is the class name pylabview `newLinkObject` gives the stored ident, a label of that parser, not a LabVIEW name, dependency, sub-VI call or typedef claim; and of the bytes between them is not decoded, and the list is not known to be complete." (spec fixes the exact text). One new `notes` line: "ident_label is pylabview's class name for (header_ident, ident), null if it has none".
- **Product table**: new generated module `src/lvagent/linknames.py` (precedent `heapnames.py` + `tests/heapnames_gen.py`): 113 idents `[A-Za-z0-9]{4}` unconditional + 9 conditional (122 reachable); `.2TD` omitted (unreachable by the scan). Command imports no pylabview.
- **Output bound**: longest label `LinkObjDDODefaultDataToUDClassAPILink` (37 chars) + key: +64 B per row indented; `label_source` once, about 400 B (estimate, unmeasured). Row bounds `4500` and `4500 + 6 * 32640` (`tests/test_read_link_entries_cases.py:621,628`) rise by 100; page of 1,000 rows rises by about 64 KB; the spec restates the cost bound.

## Design facts

- Reuse: `linkinfo._row(block, block_id, index, entry)` `src/lvagent/linkinfo.py:143` (add the label: needs `header_ident`, so signature gains it); `link_entries(raw, blocks, offset, limit)` :150 (calls `decode_block` :108 returning `(header_ident, count, entries, unparsed, other)`; holds `ident` per block, :156); `LIMITS` :29, `NOTES` :35, `new_link_result` :46; `read_link_entries` :194. Precedent `heapnames.SOURCE*` :7-10, `heapread.py:289` (`names` object).
- `## Files` the spec will list: `src/lvagent/linknames.py` (new, generated), `tests/linknames_gen.py` (new, generator from pinned `LVlinkinfo.py`), `src/lvagent/linkinfo.py`, `docs/product/cli.md:620-640`, `tests/test_read_link_entries_{cases,refusals,cli}.py`, a new label test file; carried #1309: f1 `tests/test_read_link_entries_cases.py:612-628` T9 bound measured on a standalone row (measure it inside the result), f3 `src/lvagent/linkinfo.py:86-88` three blank lines, f4 `tests/test_read_link_entries_refusals.py:167` GOOD_BLOCK order.
- Tests: [env] corpus rows against this file (24 pairs); [fix] synthetic blocks for the conditional rule (`FPHP`+`LVCC`, `LVIN`+`LVCC`, `LVIN`+`LVPR`, `BDHP`+`LVPR` -> null, `TCPI` -> null), expected via `LVlinkinfo.newLinkObject` imported test-side ([env]) or this file; 755 tests today.
- Refusals in force: unchanged (none new). Latent gap for the spec `## Gaps`: an entry ident outside `[A-Za-z0-9]` (`.2TD`) is invisible to the scan.
