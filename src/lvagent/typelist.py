"""`lvagent read-type-list`: the type descriptors of the VCTP block, as bytes, and the TypeID join.

Contract: docs/product/cli.md (reading slice 16). Spec: docs/research/0298-reading-slice16-spec.md.
Read-only and stdlib only: the file is read once into memory, nothing is written, no pylavi,
pylabview or inspect_vi. The VCTP block is decompressed with `heapread.decompress` (no zlib here),
then a flat list of descriptors and a top-level list of flat indexes are read as the spec's
reading rules say. The payload of a descriptor and its flags stay bytes. The TypeID join is the
rule that pylabview reads (the DTHP count and index shift, then the top-level list), not
LabVIEW's meaning of a TypeID. `read_type_list` returns `(result, exit_code)` and never raises
for a refusal; `parse_vctp`, `parse_dthp` and `resolve_typeid` are pure.
"""
import hashlib
import os
import stat
import struct
from array import array

from lvagent import family, heapread, rsrcread, typenames, xmlread

EXIT_OK = xmlread.EXIT_OK
MAX_SIZE = rsrcread.MAX_SIZE
DEFAULT_LIMIT = rsrcread.DEFAULT_LIMIT
MAX_LIMIT = rsrcread.MAX_LIMIT
PREVIEW_LENGTH = rsrcread.PREVIEW_LENGTH
MAX_TYPEID = 0xFFFFFFFF
# At the 16 MiB heap bound a block holds at most (16,777,216 - 6) / 4 = 4,194,302 descriptors of
# 4 bytes each (the u32 flat count and the 2-byte top count leave 16,777,210 bytes), or at most
# 8,388,605 two-byte top entries.
MAX_DESCRIPTORS = (heapread.MAX_HEAP - 6) // 4
TYPEDEF_MAX_PARTS = 16
TYPEDEF, LABEL_FLAG = 0xF1, 0x40
UNREAD = object()  # a descriptor that says it stores a label which no rule reads

LIMITS = (
    "No LabVIEW was run. The rows are the stored type descriptors of the VCTP block: an index, a "
    "size, flags and a type code as bytes, with the payload left as bytes. A type_label is the "
    "name that the parser pylabview gives the type code in its TD_FULL_TYPE enumeration: a label "
    "of that parser, not a LabVIEW type name, wire type or data type. The flags and the payload "
    "(the members of a cluster, the element of an array) are not decoded, except the name of a "
    "TypeDef (type code 0xF1): typedef is the qualified name as stored, not a claim that the file "
    "exists or that LabVIEW resolves it. A typeid join states the rule of pylabview (the DTHP count and index shift, then "
    "the top-level list): it is a parser rule checked against the file, not LabVIEW's meaning of "
    "a TypeID, and a type found is not known to be the type LabVIEW means.")
NOTES = [
    "index is the position in the flat descriptor list, counted from 0",
    "size is the stored descriptor size and includes its header",
    "flags and the payload are not decoded, except the typedef object of a TypeDef (0xF1) payload",
    "typedef is null with typedef_reason typedef-layout (the payload does not fit) or name-budget "
    "(over 1024 name parts or 16384 name bytes on the page); both are null for another type code",
    "type_label is pylabview's TD_FULL_TYPE name for type_code, null if it has none",
    "top_refs is the number of top-level list entries that name the descriptor",
    "typeid rule: top_index = index_shift + typeid - 1 counted from 1, flat index = entry "
    "top_index of the top-level list; pylabview's rule, not LabVIEW's meaning",
    "payload shows at most preview_length bytes as hex; sha256 is over the whole payload",
]
LABEL_SOURCE = {
    "source": typenames.SOURCE,
    "source_file": typenames.SOURCE_FILE,
    "source_class": typenames.SOURCE_CLASS,
    "source_lines": typenames.SOURCE_LINES,
    "source_sha256": typenames.SOURCE_SHA256,
    "source_commit": typenames.SOURCE_COMMIT,
    "note": "labels are pylabview TD_FULL_TYPE names for a type code, not LabVIEW type names; "
            "null: the enumeration has no member for the code",
}


class Malformed(Exception):
    """A VCTP or DTHP block that the reading rules cannot parse; the text names the rule."""


def new_type_result(command, path=None):
    """The 17-field result of `read-type-list` with the type-list limits text."""
    result = xmlread.new_result(command, path)
    result["version_declaration"] = {"attribute": None, "value": None,
                                     "authority": "declaration-only"}
    result["limits"] = LIMITS
    result["type_list"] = None
    return result


def _u2p2(data, pos, what):
    """`(value, field size)` of the u2p2 field at `pos`; `Malformed` if it does not fit."""
    if pos + 2 > len(data):
        raise Malformed(f"{what}: u2p2 field at offset {pos} does not fit in {len(data)} bytes")
    value = struct.unpack_from(">H", data, pos)[0]
    if not value & 0x8000:
        return value, 2
    if pos + 4 > len(data):
        raise Malformed(f"{what}: u2p2 field at offset {pos} does not fit in {len(data)} bytes")
    return struct.unpack_from(">I", data, pos)[0] & 0x7FFFFFFF, 4


def nested_start(payload):
    """Offset in the payload of a 0xF1 descriptor of its nested descriptor header (after the name
    parts), or None when the payload does not fit."""
    if len(payload) < 12:
        return None
    count = int.from_bytes(payload[4:8], "big")
    if count > TYPEDEF_MAX_PARTS:
        return None
    pos = 8
    for _ in range(count):
        if pos >= len(payload):
            return None
        pos += 1 + payload[pos]
    return pos if pos < len(payload) else None


def _u16(data, pos):
    if pos + 2 > len(data):
        raise Malformed(f"label: u16 at offset {pos} does not fit in {len(data)} bytes")
    return struct.unpack_from(">H", data, pos)[0]


def _after_list(data, pos):
    """The end of the `[u2p2 n][n u2p2]` list at `pos`."""
    count, size = _u2p2(data, pos, "label")
    pos += size
    for _ in range(count):
        pos += _u2p2(data, pos, "label")[1]
    return pos


def _label_offset(code, payload):
    """Offset of the label in `payload` by the type code (slice 28), None without a rule."""
    if code in (0x00, 0x21, 0x53, 0x80):
        return 0
    if 0x01 <= code <= 0x0E:
        return 1
    if 0x15 <= code <= 0x17:
        pos = 2
        for _ in range(_u16(payload, 0)):
            if pos >= len(payload):
                return None
            pos += 1 + payload[pos]
        return pos + (pos & 1) + 1
    if 0x30 <= code <= 0x33 or code == 0x3F:
        return 4
    if code in (0x40, 0x4F):
        pos = 2 + 4 * _u16(payload, 0)
        return pos + _u2p2(payload, pos, "label")[1]
    if code == 0x50:
        return _after_list(payload, 0)
    if code == 0x54:
        return 2
    if code != 0x70:
        return None
    reftype = _u16(payload, 0)
    if reftype == 0x02:
        return 2
    if reftype in (0x01, 0x11, 0x12, 0x19):
        return _after_list(payload, 2)
    if reftype == 0x20:
        return _after_list(payload, 2) + 1
    if reftype == 0x08:
        return _after_list(payload, 2) + 4
    if reftype == 0x17:
        return 6 + 8 * _u16(payload, 4)
    if reftype == 0x1E and len(payload) > 4:
        return 4 + 1 + payload[4] + ((1 + payload[4]) & 1)
    return None


def _label(flags, code, payload):
    """The label bytes of a descriptor that is not a typedef, None without one, or `UNREAD`."""
    if not flags & LABEL_FLAG:
        return None
    try:
        at = _label_offset(code, payload)
    except Malformed:
        return UNREAD
    if at is None or at >= len(payload):
        return UNREAD
    length = payload[at]
    if at + 1 + length + ((1 + length) & 1) != len(payload):
        return UNREAD
    return bytes(payload[at + 1:at + 1 + length])


class TypeList:
    """The parsed VCTP data: the descriptor offsets, the top list and the counters over all rows."""

    def __init__(self, data, offsets, top, code_counts, top_refs):
        self.data, self.offsets, self.top = data, offsets, top
        self.code_counts, self.top_refs = code_counts, top_refs
        self.flat_count, self.top_count = len(offsets), len(top)

    def label(self, index):
        """The stored label of descriptor `index` (of the nested one for a typedef): its bytes,
        None without one, or `UNREAD`."""
        start = self.offsets[index]
        size, field = _u2p2(self.data, start, "descriptor")
        flags, code = self.data[start + field], self.data[start + field + 1]
        payload = self.data[start + field + 2:start + size]
        if code == TYPEDEF:
            at = nested_start(payload)
            if at is None:
                return UNREAD
            try:
                inner, field = _u2p2(payload, at, "nested descriptor")
            except Malformed:
                return UNREAD
            if at + field + 2 > len(payload) or inner - 4 != len(payload) - at:
                return UNREAD
            flags, code = payload[at + field], payload[at + field + 1]
            payload = payload[at + field + 2:]
        return _label(flags, code, payload)

    def row(self, index):
        """The result row of descriptor `index`."""
        start = self.offsets[index]
        size, field = _u2p2(self.data, start, "descriptor")
        header = field + 2
        flags, code = self.data[start + field], self.data[start + field + 1]
        payload = self.data[start + header:start + size]
        return {
            "index": index,
            "offset": start,
            "size": size,
            "header_bytes": header,
            "flags": flags,
            "type_code": code,
            "type_label": typenames.label(code),
            "top_refs": self.top_refs[index],
            "payload": {"length": len(payload), "preview_hex": payload[:PREVIEW_LENGTH].hex(),
                        "sha256": hashlib.sha256(payload).hexdigest()},
        }


def parse_vctp(data):
    """The `TypeList` of decompressed VCTP `data`; raises `Malformed` for the rules of the spec."""
    if len(data) < 4:
        raise Malformed("flat count: 4 bytes at offset 0 do not fit in "
                        f"{len(data)} bytes")
    n = struct.unpack_from(">I", data)[0]
    if n > (len(data) - 4) // 4:
        raise Malformed(f"flat count {n} at offset 0 does not fit in {len(data)} bytes "
                        "(a descriptor takes at least 4 bytes)")
    offsets = array("I")
    code_counts = [0] * 256
    pos = 4
    for index in range(n):
        size, field = _u2p2(data, pos, f"descriptor {index} size")
        header = field + 2
        if size < header:
            raise Malformed(f"descriptor {index} at offset {pos}: size {size} is under its "
                            f"header of {header} bytes")
        if pos + size > len(data):
            raise Malformed(f"descriptor {index} at offset {pos}: size {size} runs past the "
                            f"end of the {len(data)} data bytes")
        offsets.append(pos)
        code_counts[data[pos + field + 1]] += 1
        pos += size
    if pos >= len(data):
        raise Malformed(f"top count: field missing at offset {pos}")
    m, field = _u2p2(data, pos, "top count")
    pos += field
    if m > (len(data) - pos) // 2:
        raise Malformed(f"top count {m} at offset {pos - field} does not fit in {len(data)} "
                        "bytes (a top entry takes at least 2 bytes)")
    top = array("I")
    top_refs = array("I", bytes(4 * n))
    for k in range(m):
        value, field = _u2p2(data, pos, f"top entry {k}")
        if value >= n:
            raise Malformed(f"top entry {k} at offset {pos}: flat index {value} is not under "
                            f"the flat count {n}")
        top.append(value)
        top_refs[value] += 1
        pos += field
    if pos != len(data):
        raise Malformed(f"{len(data) - pos} bytes after the last top entry at offset {pos}")
    return TypeList(data, offsets, top, code_counts, top_refs)


def parse_dthp(block):
    """`(count, index_shift, trailing_bytes)` of the DTHP block bytes; `index_shift` is None
    when `count` is 0. Raises `Malformed` when the block is too short for its fields."""
    count, field = _u2p2(block, 0, "DTHP count")
    pos = field
    shift = None
    if count > 0:
        shift, field = _u2p2(block, pos, "DTHP index shift")
        pos += field
    return count, shift, len(block) - pos


def resolve_typeid(typeid, count, index_shift, top):
    """The join of the heap `typeid` through the DTHP `count`, `index_shift` and the top list.

    Returns `requested`, `resolved`, `unresolved_reason`, `top_index` (counted from 1) and
    `flat_index` (0-based); the descriptor row is added by the caller.
    """
    out = {"requested": typeid, "resolved": False, "unresolved_reason": None,
           "top_index": None, "flat_index": None}
    if typeid < 1 or typeid > count:
        out["unresolved_reason"] = "typeid-out-of-range"
        return out
    top_index = index_shift + typeid - 1
    out["top_index"] = top_index
    if top_index < 1 or top_index > len(top):
        out["unresolved_reason"] = "top-index-out-of-range"
        return out
    out["resolved"] = True
    out["flat_index"] = top[top_index - 1]
    return out


def _block(block):
    return {k: block[k] for k in ("type", "id", "offset", "length")}


def _add_typedefs(parsed, rows):
    """Set `typedef` and `typedef_reason` on `rows`, in order, under one budget of name parts and bytes."""
    from lvagent import heapvalues  # heapvalues imports this module
    names_left, bytes_left = heapvalues.NAMED_PAGE_NAMES, heapvalues.NAMED_PAGE_BYTES
    for row in rows:
        typedef = reason = None
        if row["type_code"] == TYPEDEF:
            payload = heapvalues._descriptor(parsed, row["index"])[2]
            typedef, _inner, reason = heapvalues._typedef(payload)
            if typedef is not None:
                size = sum(part["length"] for part in typedef["name"])
                if len(typedef["name"]) > names_left or size > bytes_left:
                    typedef, reason = None, "name-budget"
                else:
                    names_left -= len(typedef["name"])
                    bytes_left -= size
        row["typedef"], row["typedef_reason"] = typedef, reason


def type_list(raw, blocks, typeid, offset, limit):
    """The `type_list` object of a successful read; raises `rsrcread.Refusal` for a refused file."""
    vctp, vctp_payload = heapread.select_block(raw, blocks, "VCTP")
    dthp, dthp_payload = heapread.select_block(raw, blocks, "DTHP")
    try:
        data, declared = heapread.decompress(vctp_payload, "VCTP")
    except heapread.Stop as stop:
        raise rsrcread.Refusal(stop.reason, stop.text)
    try:
        parsed = parse_vctp(data)
        count, shift, trailing = parse_dthp(dthp_payload)
    except Malformed as exc:
        raise rsrcread.Refusal("type-list-malformed", str(exc))
    total = parsed.flat_count
    rows = [parsed.row(i) for i in range(offset, min(offset + limit, total))]
    _add_typedefs(parsed, rows)
    codes = [{"type_code": code, "type_label": typenames.label(code), "descriptors": found}
             for code, found in enumerate(parsed.code_counts) if found]
    joined = None
    if typeid is not None:
        joined = resolve_typeid(typeid, count, shift, parsed.top)
        joined["descriptor"] = (parsed.row(joined["flat_index"]) if joined["resolved"] else None)
        if joined["descriptor"]:
            _add_typedefs(parsed, [joined["descriptor"]])
    return {
        "vctp_block": _block(vctp),
        "dthp_block": _block(dthp),
        "save_versions": rsrcread.save_versions(raw, blocks),
        "compression": {"algorithm": "zlib", "declared_size": declared,
                        "compressed_length": vctp["length"] - 4},
        "heap_slice": {"count": count, "index_shift": shift, "trailing_bytes": trailing},
        "flat_count": total,
        "top_count": parsed.top_count,
        "descriptors": {
            "total": total,
            "offset": offset,
            "limit": limit,
            "returned": len(rows),
            "next_offset": offset + len(rows) if offset + len(rows) < total else None,
            "preview_length": PREVIEW_LENGTH,
            "rows": rows,
        },
        "type_codes": codes,
        "unlabelled_descriptors": sum(c["descriptors"] for c in codes if c["type_label"] is None),
        "typeid": joined,
        "notes": list(NOTES),
        "label_source": dict(LABEL_SOURCE),
    }


def read_type_list(command, path, expect_sha256, typeid=None, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-type-list` on the file `path`; see the check order of the spec."""
    result = new_type_result(command, path)
    try:
        st = os.lstat(path)
    except OSError as exc:
        return xmlread._finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return xmlread._finish(result, "path-not-regular-file",
                               "path is not a regular file (symlinks and directories are refused)")
    if st.st_size > MAX_SIZE:
        result["size"] = st.st_size
        return xmlread._finish(result, "file-too-large",
                               f"{st.st_size} bytes exceed the {MAX_SIZE} byte bound")
    with open(path, "rb") as f:
        data = f.read()
    result["sha256"] = hashlib.sha256(data).hexdigest()
    result["size"] = len(data)

    fam = family.detect_rsrc_read(path, data[:16])
    result["family"] = fam["family"]
    if not fam["supported"]:
        result["gap"] = fam["gap"]
        return xmlread._finish(result, "unsupported-family",
                               f"family {fam['family']!r} is not readable as an RSRC VI")
    if result["sha256"] != expect_sha256.lower():
        return xmlread._finish(result, "original-hash",
                               f"file sha256 {result['sha256']} != expected {expect_sha256}")
    try:
        _, blocks = rsrcread.parse(data)
        result["type_list"] = type_list(data, blocks, typeid, offset, limit)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "type list listed as stored; see notes"
    return result, EXIT_OK
