#!/usr/bin/env python3
"""Turn the one Add node of a binary .vi into Subtract (research tool, #1451; no LabVIEW was run).

    python3 -B edit_primitive.py FILE --out OUT [--alt]

The node is found with the reader code of src/lvagent; no fixed offsets. Default rule: its
`primResID` 1050 -> 1051 and its four `primIndex` 103 -> 104 (differences.md); nothing else in the
heap changes. `--alt` also deletes the node's `clumpNum` leaf and its diagram's `firstNodeIdx` leaf.
The container rewrite and BDPW are edit_constant.edit(), imported from ../retry. Refuses (exit 1,
reason on stderr) a VI without separate compiled code, with no Add node or with more than one.
"""
import argparse
import hashlib
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "retry"))
import edit_constant  # noqa: E402  (also puts src/ on sys.path)
from edit_constant import Refuse, heapread, heapvalues, rsrcread  # noqa: E402

ADD_RES, SUB_RES = 1050, 1051
ADD_INDEX, SUB_INDEX = 103, 104
SEPARATE_CODE_BIT = 0x400  # LVSR word at byte 8; set in every *-separate fixture, clear in *-normal


def require_separate_code(raw, blocks):
    lvsr = [b for b in blocks if b["type"] == "LVSR"]
    if len(lvsr) != 1 or lvsr[0]["length"] < 12:
        raise Refuse("LVSR is missing, repeated or too short")
    flags = struct.unpack_from(">I", raw, lvsr[0]["offset"] + 8)[0]
    if not flags & SEPARATE_CODE_BIT or any(b["type"] == "VICD" for b in blocks):
        raise Refuse("the VI has no separate compiled code (LVSR word 8 = %08x, VICD %s)"
                     % (flags, "present" if any(b["type"] == "VICD" for b in blocks) else "absent"))


def rows_of(raw, tag):
    values = heapvalues.values(raw, "BDHb", tag, 0, 1000)["values"]
    if values["next_offset"] is not None:
        raise Refuse("more than 1000 %s rows; not handled" % tag)
    return values["rows"]


def find_add(raw, blocks):
    """(heap, rows): the primResID row and the primIndex rows of the single Add node."""
    require_separate_code(raw, blocks)
    try:
        res = [r for r in rows_of(raw, "OF__primResID")
               if r["state"] == "decoded" and r["value"]["int"] == ADD_RES]
        if len(res) != 1:
            raise Refuse("BDHb has %d Add nodes (primResID %d); exactly one is handled" % (len(res), ADD_RES))
        node = res[0]["enclosing"][-1]
        if node["class_name"] != "SL__prim":
            raise Refuse("primResID %d is not inside a SL__prim node" % ADD_RES)
        index = [r for r in rows_of(raw, "OF__primIndex")
                 if any(e["index"] == node["index"] for e in r["enclosing"])]
        block, payload = heapread.select_block(raw, blocks, "BDHb")
        heap, _ = heapread.decompress(payload, "BDHb")
    except (rsrcread.Refusal, heapread.Stop) as exc:
        raise Refuse("reader refused the file: %s" % (getattr(exc, "message", None) or getattr(exc, "text", exc)))
    found = [r["value"]["int"] if r["state"] == "decoded" else None for r in index]
    if found != [ADD_INDEX] * 4:
        raise Refuse("the node's primIndex values are %s; four of %d are handled" % (found, ADD_INDEX))
    return heap, {"node": node, "res": res[0], "index": index}


def alt_leaves(heap, node_index):
    """(start, end) of the node's clumpNum leaf and of its diagram's firstNodeIdx leaf."""
    stack, parent, spans = [], {}, {"OF__clumpNum": [], "OF__firstNodeIdx": []}
    for e in heapread.walk(heap):
        index, start, end, _depth, scope, name = e[0], e[1], e[2], e[3], e[4], e[7]
        if scope == "close":
            stack.pop()
            continue
        parent[index] = [i for i, _ in stack]
        if name in spans:
            spans[name].append((stack[-1], start, end))
        if scope == "open":
            stack.append((index, name))
    clump = [(s, t) for owner, s, t in spans["OF__clumpNum"] if owner[0] == node_index]
    first = [(s, t) for owner, s, t in spans["OF__firstNodeIdx"] if owner[0] in parent[node_index]]
    if len(clump) != 1 or len(first) != 1:
        raise Refuse("--alt needs one clumpNum (%d) and one firstNodeIdx (%d)" % (len(clump), len(first)))
    return clump + first


def make_edit_heap(alt):
    def edit_heap(heap, found, _value, _rule):
        new = bytearray(heap)
        for row, value in [(found["res"], SUB_RES)] + [(r, SUB_INDEX) for r in found["index"]]:
            at, n = row["body"]["offset"], row["body"]["length"]
            new[at:at + n] = value.to_bytes(n, "big")
        if alt:
            for start, end in sorted(alt_leaves(heap, found["node"]["index"]), reverse=True):
                del new[start:end]
            new[:4] = struct.pack(">I", len(new) - 4)
        new = bytes(new)
        try:
            list(heapread.walk(new))
        except heapread.Stop as exc:
            raise Refuse("edited heap does not parse: %s" % exc.text)
        return ADD_RES, new
    return edit_heap


def edit(raw, alt=False):
    saved = edit_constant.find_constant, edit_constant.edit_heap
    edit_constant.find_constant, edit_constant.edit_heap = find_add, make_edit_heap(alt)
    try:
        out, _old, heap, new_heap = edit_constant.edit(raw, 0, "minimal")
    finally:
        edit_constant.find_constant, edit_constant.edit_heap = saved
    return out, heap, new_heap


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--alt", action="store_true")
    a = ap.parse_args(argv)
    try:
        out, _heap, new_heap = edit(Path(a.file).read_bytes(), a.alt)
        rsrcread.parse(out)
    except (Refuse, rsrcread.Refusal, OSError) as exc:
        print("edit_primitive: refused: %s" % (getattr(exc, "message", None) or exc), file=sys.stderr)
        return 1
    Path(a.out).write_bytes(out)
    print("Add -> Subtract, rule %s" % ("alt" if a.alt else "minimal"))
    print("bdhb decompressed %d bytes sha256 %s" % (len(new_heap), hashlib.sha256(new_heap).hexdigest()))
    print("out %d bytes sha256 %s" % (len(out), hashlib.sha256(out).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
