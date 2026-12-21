#!/usr/bin/env python3
"""Set the value of the one I32 constant of a binary .vi (research tool, #1427; no LabVIEW was run).

    python3 -B edit_constant.py FILE --value N --out OUT [--rule {a,minimal}]

The constant is found with the reader code of src/lvagent (read-heap-values rows of OF__ConstValue
with types); no fixed offsets. Rule `a` is the candidate A rule of docs/research/0300-binary-edit-recheck.md
`## Candidate diff`: it also inserts the textRec `flags` leaf `44 20 02 00` that constant-2-separate
has (only if the value changes). Rule `minimal` changes the four value bytes and nothing else in the heap.
Both: zlib level 6 for BDHb, block padding to 4, later table offsets, data size, metadata offset and the
duplicate header, and BDPW (hash_1, hash_2) recomputed with the file's own LVSR. LVSR, RTSG, HIST and the
name table are kept as they are. Refuses (exit 1, message on stderr) whatever it cannot handle.
"""
import argparse
import hashlib
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))
from lvagent import heapread, heapvalues, rsrcread  # noqa: E402

FLAGS_LEAF = bytes.fromhex("44200200")


class Refuse(Exception):
    pass


def find_constant(raw, blocks):
    """(heap, row) of the single I32 ConstValue row of BDHb, through the reader code."""
    try:
        result = heapvalues.values(raw, "BDHb", "OF__ConstValue", 0, 1000, types=True)
        block, payload = heapread.select_block(raw, blocks, "BDHb")
        heap, _ = heapread.decompress(payload, "BDHb")
    except (rsrcread.Refusal, heapread.Stop) as exc:
        raise Refuse("reader refused the file: %s" % (getattr(exc, "message", None) or getattr(exc, "text", exc)))
    rows = result["values"]["rows"]
    if len(rows) != 1:
        raise Refuse("BDHb has %d OF__ConstValue rows; exactly one is handled" % len(rows))
    row = rows[0]
    reading = (row.get("type") or {}).get("reading") or {}
    if row["state"] != "decoded" or reading.get("form") != "int32" or row["body"]["length"] != 4:
        raise Refuse("the constant is not a decoded I32 (type %s)" % ((row.get("type") or {}).get("type_label"),))
    return heap, row


def textrec_insert_offset(heap, row):
    """Heap offset of the first child of the one textRec inside the constant's dco."""
    dco = row["enclosing"][-1]
    if dco["name"] != "OF__dco" or dco["class_name"] != "SL__bDConstDCO":
        raise Refuse("the constant is not inside a SL__bDConstDCO dco")
    inside, found, depth0 = False, [], None
    entries = list(heapread.walk(heap))
    for i, e in enumerate(entries):
        index, start, end, depth, scope, _tag, _form, name = e[:8]
        if index == dco["index"]:
            inside, depth0 = True, depth
        elif inside and scope == "close" and depth == depth0:
            break
        elif inside and scope == "open" and name == "OF__textRec":
            nxt = entries[i + 1]
            found.append((nxt[1], nxt[7], nxt[4]))
    if len(found) != 1:
        raise Refuse("%d textRec entries inside the constant; exactly one is handled" % len(found))
    offset, first, scope = found[0]
    if scope == "close" or first == "OF__flags":
        raise Refuse("the textRec is empty or already has a flags leaf")
    return offset


def edit_heap(heap, row, value, rule):
    body = row["body"]["offset"]
    old = int.from_bytes(heap[body:body + 4], "big", signed=True)
    new = heap[:body] + value.to_bytes(4, "big", signed=True) + heap[body + 4:]
    if rule == "a" and value != old:
        at = textrec_insert_offset(heap, row)
        new = new[:at] + FLAGS_LEAF + new[at:]
        new = struct.pack(">I", len(new) - 4) + new[4:]
    # validate: the edited heap must parse and carry the value
    try:
        list(heapread.walk(new))
    except heapread.Stop as exc:
        raise Refuse("edited heap does not parse: %s" % exc.text)
    return old, new


def table_entries(raw, meta):
    """(position, rel) of every 20-byte resource table entry (the same walk as rsrcread.parse)."""
    base = meta + 52
    count = struct.unpack_from(">I", raw, base)[0] + 1
    out = []
    for i in range(count):
        _t, minus1, off = struct.unpack_from(">4sII", raw, base + 4 + i * 12)
        for e in range(minus1 + 1):
            pos = base + off + e * 20
            out.append((pos, struct.unpack_from(">I", raw, pos + 12)[0]))
    return out


def bdpw_hashes(blocks, raw, stored_pw, heap):
    """hash_1, hash_2 as pylabview LVblock.py:4570-4636 (empty LIBN, zero salt)."""
    lvsr = [b for b in blocks if b["type"] == "LVSR"]
    if len(lvsr) != 1:
        raise Refuse("%d LVSR blocks; exactly one is handled" % len(lvsr))
    if any(b["type"] == "LIBN" for b in blocks):
        raise Refuse("the file has a LIBN block; the library-name hash input is not handled")
    lv = raw[lvsr[0]["offset"]:lvsr[0]["offset"] + lvsr[0]["length"]]
    h1 = hashlib.md5(stored_pw + b"" + lv + bytes(12)).digest()
    n = struct.unpack_from(">I", heap)[0]
    h2 = hashlib.md5(h1 + hashlib.md5(heap[4:4 + n]).digest()).digest()
    return h1, h2


def edit(raw, value, rule):
    container, blocks = rsrcread.parse(raw)
    if not -2 ** 31 <= value < 2 ** 31:
        raise Refuse("value %d does not fit I32" % value)
    heap, row = find_constant(raw, blocks)
    bd = [b for b in blocks if b["type"] == "BDHb"][0]
    pw = [b for b in blocks if b["type"] == "BDPW"]
    if len(pw) != 1 or pw[0]["length"] != 48:
        raise Refuse("BDPW is missing or not 48 bytes")
    pw = pw[0]
    stored = raw[pw["offset"]:pw["offset"] + 48]
    h1, h2 = bdpw_hashes(blocks, raw, stored[:16], heap)
    if (h1, h2) != (stored[16:32], stored[32:48]):
        raise Refuse("BDPW of the original does not recompute (non-zero salt, password or other rule)")
    old, new_heap = edit_heap(heap, row, value, rule)
    payload = struct.pack(">I", len(new_heap)) + zlib.compress(new_heap, 6)
    n1, n2 = bdpw_hashes(blocks, raw, stored[:16], new_heap)

    start, meta = container["data_offset"], container["metadata_offset"]
    loc = bd["offset"] - 4
    old_end = loc + 4 + ((bd["length"] + 3) & ~3)
    nxt = [b["offset"] - 4 for b in blocks if b["offset"] - 4 > loc]
    if raw[loc + 4 + bd["length"]:old_end].strip(b"\0") or (nxt and min(nxt) != old_end) \
            or (not nxt and old_end != meta):
        raise Refuse("the BDHb block is not followed by zero padding up to the next block")
    new_block = struct.pack(">I", len(payload)) + payload
    new_block += bytes(-len(new_block) % 4)
    delta = len(new_block) - (old_end - loc)

    out = bytearray(raw[:loc] + new_block + raw[old_end:])
    # BDPW chunks 1 and 2 (same length; the block may sit after the BDHb)
    pwpos = pw["offset"] + (delta if pw["offset"] > loc else 0)
    out[pwpos + 16:pwpos + 48] = n1 + n2
    # header, duplicate header, resource table offsets (the metadata section moved by delta)
    meta_new = meta + delta
    for hdr in (0, meta_new):
        struct.pack_into(">I", out, hdr + 16, meta_new)
        struct.pack_into(">I", out, hdr + 28, container["data_size"] + delta)
    for p, rel in table_entries(raw, meta):
        if start + rel > loc:
            struct.pack_into(">I", out, p + delta + 12, rel + delta)
    return bytes(out), old, heap, new_heap


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file")
    ap.add_argument("--value", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rule", choices=("a", "minimal"), default="a")
    a = ap.parse_args(argv)
    try:
        raw = Path(a.file).read_bytes()
        out, old, _h, new_heap = edit(raw, a.value, a.rule)
        rsrcread.parse(out)  # the result must still parse as a container
    except (Refuse, rsrcread.Refusal, OSError) as exc:
        print("edit_constant: refused: %s" % (getattr(exc, "message", None) or exc), file=sys.stderr)
        return 1
    Path(a.out).write_bytes(out)
    print("old value %d, new value %d, rule %s" % (old, a.value, a.rule))
    print("bdhb decompressed %d bytes sha256 %s" % (len(new_heap), hashlib.sha256(new_heap).hexdigest()))
    print("out %d bytes sha256 %s" % (len(out), hashlib.sha256(out).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
