#!/usr/bin/env python3
"""Re-read the edited VIs and exercise the refusals of edit_primitive.py (#1451).

    python3 -B check.py OUT ALT TWO_ADD

OUT and ALT are edit_primitive.py's default and --alt results; TWO_ADD is a path where this script
writes a built input with the Add node duplicated (a refusal fixture, not a loadable VI).
"""
import hashlib
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import edit_primitive as ep  # noqa: E402
from edit_primitive import edit_constant, heapread, heapvalues, rsrcread  # noqa: E402

FIX = HERE.parent / "pair" / "fixtures"


def load(path):
    raw = Path(path).read_bytes()
    _c, blocks = rsrcread.parse(raw)
    data = dict(((b["type"], b.get("id")), raw[b["offset"]:b["offset"] + b["length"]]) for b in blocks)
    heap = heapread.decompress(data[("BDHb", 0)], "BDHb")[0]
    return raw, blocks, data, heap


def entries(heap):
    return [(e[7], e[4], dict(e[9]), e[10], heap[e[1]:e[2]]) for e in heapread.walk(heap)]


def wires(heap):
    """(signal uid, terminal uids, wire table hex) of every object with a compressedWireTable."""
    out, stack = [], []
    for name, scope, attrs, body, _raw in entries(heap):
        if scope == "open":
            stack.append([name, attrs.get(-3), [], None])
        elif scope == "close":
            frame = stack.pop()
            if frame[3] is not None:
                out.append((frame[1], frame[2], frame[3]))
        elif name == "OF__compressedWireTable":
            stack[-1][3] = body.hex()
        elif name == "SL__arrayElement" and -3 in attrs and stack[-1][0] == "OF__termList":
            stack[-2][2].append(attrs[-3])
    return out


def changed(a, b):
    ea, eb = entries(a), entries(b)
    assert len(ea) == len(eb), "entry count %d != %d" % (len(ea), len(eb))
    return [(i, x[0], x[3].hex(), y[3].hex()) for i, (x, y) in enumerate(zip(ea, eb))
            if x[4] != y[4] and x[1] == "leaf"], sum(x[:4] != y[:4] for x, y in zip(ea, eb))


def build_two_add(raw, path):
    """Duplicate the SL__prim element of add-separate with the imported container and BDPW code."""
    def edit_heap(heap, found, _value, _rule):
        node, depth, start = found["node"]["index"], None, None
        for e in heapread.walk(heap):
            if e[0] == node:
                start, depth = e[1], e[3]
            elif start is not None and e[4] == "close" and e[3] == depth:
                new = heap[:e[2]] + heap[start:e[2]] + heap[e[2]:]
                return 0, struct.pack(">I", len(new) - 4) + new[4:]
    saved = edit_constant.find_constant, edit_constant.edit_heap
    edit_constant.find_constant, edit_constant.edit_heap = ep.find_add, edit_heap
    try:
        Path(path).write_bytes(edit_constant.edit(raw, 0, "minimal")[0])
    finally:
        edit_constant.find_constant, edit_constant.edit_heap = saved


def main():
    out_path, alt_path, two_path = sys.argv[1:4]
    a_raw, a_blocks, a_data, a_heap = load(FIX / "add-separate.vi")
    s_heap = load(FIX / "subtract-separate.vi")[3]
    for label, path in (("minimal", out_path), ("alt", alt_path)):
        raw, blocks, data, heap = load(path)
        print("==", label, len(raw), "bytes sha256", hashlib.sha256(raw).hexdigest())
        print(" blocks changed:", [k[0] for k in a_data if a_data[k] != data[k]])
        print(" LVSR equal", a_data[("LVSR", 0)] == data[("LVSR", 0)],
              "vers equal", [a_data[k] == data[k] for k in a_data if k[0] == "vers"])
        stored = data[("BDPW", 0)]
        h1, h2 = edit_constant.bdpw_hashes(blocks, raw, stored[:16], heap)
        print(" BDPW recomputes", (h1, h2) == (stored[16:32], stored[32:48]))
        print(" wires equal", wires(a_heap) == wires(heap), wires(heap))
        refs = [heapvalues.values(r, "BDHb", "OF__primResID", 0, 10)["values"]["rows"][0]["value"]["int"]
                for r in (a_raw, raw)]
        print(" primResID", refs)
        if len(heap) == len(a_heap):
            rows, n = changed(a_heap, heap)
            print(" vs add: entries changed", n, [(r[0], r[1][4:], r[2], r[3]) for r in rows])
        ea, es = entries(heap), entries(s_heap)
        print(" vs subtract heap: bytes", len(heap), len(s_heap), "entries", len(ea), len(es))
        stripped = bytearray(heap)
        if len(ea) != len(es):
            node = heapvalues.values(raw, "BDHb", "OF__primResID", 0, 10)["values"]["rows"][0]["enclosing"][-1]
            for start, end in sorted(ep.alt_leaves(heap, node["index"]), reverse=True):
                del stripped[start:end]
            stripped[:4] = struct.pack(">I", len(stripped) - 4)
        kept = entries(bytes(stripped))
        uid = {}
        other = 0
        for x, y in zip(kept, es):
            if x[4] == y[4]:
                continue
            ux, uy = x[2].get(-3), y[2].get(-3)
            rest = lambda e: (e[0], e[1], dict((k, v) for k, v in e[2].items() if k != -3), e[3])
            if ux is not None and rest(x) == rest(y) and uid.setdefault(ux, uy) == uy:
                continue
            other += 1
        extra = [e[0][4:] for e in ea if e[0] in ("OF__clumpNum", "OF__firstNodeIdx")]
        sub = [e[0][4:] for e in es if e[0] in ("OF__clumpNum", "OF__firstNodeIdx")]
        print(" after dropping add-only leaves: aligned", len(kept) == len(es), "uid map", uid,
              "non-uid differences", other)
        print(" leaves here", extra, "in subtract", sub)
    build_two_add(a_raw, two_path)
    for label, path in (("no Add node", FIX / "constant-1-separate.vi"), ("two Add nodes", two_path),
                        ("no separate code", FIX / "add-normal.vi")):
        print("== refusal:", label, flush=True)
        code = ep.main([str(path), "--out", two_path + ".refused"])
        sys.stderr.flush()
        print(" exit", code, "output written", Path(two_path + ".refused").exists())


if __name__ == "__main__":
    main()
