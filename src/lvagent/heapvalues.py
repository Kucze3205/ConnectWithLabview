"""`lvagent read-heap-values`: selected heap bodies of one heap of a binary VI, decoded as bytes.

Contract: docs/product/cli.md (reading slices 12 and 13). Specs: docs/research/0282-reading-slice12-spec.md,
docs/research/0286-reading-slice13-spec.md.
Read-only and stdlib only: the file is read once into memory, nothing is written, no pylavi,
pylabview or inspect_vi. One pass over `heapread.walk` finds the `leaf` entries with a body whose
tag id and resolved name are one of nine rows of `RULES`, decodes each body by the fixed rule of
its row (big-endian integers of the stated width, ASCII text) and keeps the innermost four open entries
around it. Every value is the parser's reading of bytes, not a LabVIEW value. `read_heap_values`
returns `(result, exit_code)` and never raises for a refusal; `collect` is pure over the
decompressed heap.
"""
import hashlib
import math
import os
import stat
import struct

from lvagent import family, heapnames, heapread, heaprefs, rsrcread, typelist, typenames, xmlread

EXIT_OK = xmlread.EXIT_OK
DEFAULT_LIMIT = heapread.DEFAULT_LIMIT
MAX_LIMIT = heapread.MAX_LIMIT
HEAPS = heapread.HEAPS
CLASS, UID = -2, -3
ENCLOSING_LIMIT = 4

LIMITS = (
    "No LabVIEW was run. Each value is the parser's reading of body bytes under a fixed rule: "
    "big-endian integers of the stated width, as bytes. The type of a constant, the axes of a "
    "rectangle, the meaning of a term index, of a primitive number and of a TypeID are not "
    "claimed. No input, output, operand order or behaviour is claimed. Bodies not selected stay "
    "raw in read-heap-tree. A text value is the parser's reading of ASCII bytes; the code page of the file "
    "is not read, so bytes above 0x7F stay raw. No claim is made of which object a text belongs to, "
    "or whether it is a label, a caption or a free label.")

TYPES_LIMITS = (
    "With --types a type is the parser's join rule (DTHP count and index shift, then the top list) "
    "checked against the file; the label is pylabview's TD_FULL_TYPE name and not a LabVIEW type "
    "name. The node a row types (its parent) and the meaning of a TypeID are not claimed. "
    "Descriptor flags are not decoded, and of descriptor payloads only what named_types, item, "
    "refnum_classes (the class code of a control refnum) and the sentences on constants below state is read. "
    "named_types gives the item names of an enum, the class "
    "name of a class refnum and the name parts of every TypeDef, and item gives the item "
    "of an enum constant: the parser's byte rule on stored bytes, not LabVIEW's meaning; no class, library "
    "or file is claimed to exist.")
CONST_LIMITS = (
    "Exception to the sentences above on the type of a constant and on the node a row types: the type "
    "of an OF__ConstValue row is its parent's first OF__typeDesc child, by the parser's rule. A reading "
    "is the parser's rule at the width of that type code, checked against the file. No LabVIEW meaning "
    "of the value, of the constant or of the type is claimed. A String or Path reading is the parser's "
    "byte rule (a 4-byte big-endian length and the bytes; PTH0, a total, a type and counted components) "
    "checked against the file. Text is ASCII only: the code page is not read, so bytes above 0x7F are "
    "given as hex. The meaning of a string or path, of path_type, and of any file, name or location is "
    "not claimed. A TypeDef constant (type code 0xF1) is given the qualified name as stored in the descriptor, not "
    "LabVIEW's meaning of it; its reading is the byte rule of the inner type; the typedef flag is not "
    "decoded."
    " Except for the count, element references and label length of a Cluster descriptor, which are read, a "
    "Cluster constant (type code 0x50, or a TypeDef of one) is read as the parser's byte rule of its elements "
    "in order, with no padding and with the count taken from the descriptor and the element references and the "
    "label length from the nested payload; the label, the element names and the meaning of the cluster are not "
    "claimed, and an element without a rule leaves the whole cluster unread."
    " Except for the kind, its first 2 bytes, the class code that refnum_classes gives, and the class name "
    "that named_types gives, a Refnum "
    "descriptor payload (also one nested in a TypeDef or a "
    "Cluster) is not decoded; a Refnum constant of kind 8 is read as a 4-byte big-endian number and one of kind "
    "30 as the parser's byte rule of name parts and a version; no LabVIEW meaning of the refnum, the class, the "
    "names or the version is claimed, and other kinds are not read.")
TYPES_NOTES = [
    next(n for n in typelist.NOTES if n.startswith("typeid rule:")),
    "type is null for rows that are neither decoded typeid rows nor OF__ConstValue rows",
    "flags are not decoded; a descriptor payload is read only for typedef, named_types, item, reading and the "
    "class code of refnum_classes",
    "type_label is pylabview's TD_FULL_TYPE name for type_code, null if it has none",
    "type of an OF__ConstValue row is the first OF__typeDesc child of its parent",
    "class_name is the node_name that property and invoke nodes of one measured corpus store beside this "
    "class_code; not a list from LabVIEW",
    "reading is null unless the type code is a fixed-width scalar, a String, a Path, a Refnum of kind 8 or 30, or a "
    "TypeDef whose inner type is one of these (typedef-layout when the descriptor does not fit) and the body matches "
    "its layout; "
    "a Cluster, or a TypeDef whose inner type is a Cluster, is read when every element is one of these or a "
    "Cluster (element-unread when one is not, cluster-layout when the descriptor does not fit)",
]
TYPEDEF_MAX_PARTS = typelist.TYPEDEF_MAX_PARTS
TYPEDEF_MAX_NAME_BYTES = 1024
NAMED_MAX_NAMES = 128  # names of one named_types row
NAMED_MAX_ROWS = 64
NAMED_PAGE_NAMES = 1024
NAMED_PAGE_BYTES = 16384  # stored name bytes of one named_types table
CLASS_MAX_ROWS = 64  # rows of refnum_classes
# class code of a control refnum -> class name (reading slice 31)
CLASS_NAMES = {
    0x1: "App", 0x2: "VI", 0x5: "Txt", 0x6: "Ctl", 0x8: "Bool", 0xB: "Path", 0x1B: "Str", 0x1D: "CmbBox",
    0x1E: "Clust", 0x1F: "Pnl", 0x24: "GObj", 0x38: "ConPane", 0x41: "SubPanel", 0x49: "Project",
    0x4A: "ProjectItem", 0x4B: "Pane", 0x4D: "BuildSpec", 0x50: "Library", 0x55: "LVClassLibrary",
    0x5B: "LVTarget", 0x5F: "TargetItem", 0x66: "LVClassControl", 0x4000: "Diag", 0x4001: "Term",
    0x400B: "CtrlTerm", 0x400E: "Lcl", 0x4011: "SubVI", 0x4018: "CaseSel", 0x402A: "Tun", 0x4037: "Wire",
    0x4039: "InrTerm", 0x405C: "Bundler", 0x405D: "Unbundler", 0x405E: "NmdUnbndl", 0x4075: "LVClassConstant",
}

# type_code -> (form, width, struct format or None for the Boolean rule)
_FORMS = {
    0x01: ("int8", 1, ">b"), 0x02: ("int16", 2, ">h"), 0x03: ("int32", 4, ">i"),
    0x04: ("int64", 8, ">q"),
    0x05: ("uint8", 1, ">B"), 0x06: ("uint16", 2, ">H"), 0x07: ("uint32", 4, ">I"),
    0x08: ("uint64", 8, ">Q"),
    0x09: ("float32", 4, ">f"), 0x0A: ("float64", 8, ">d"),
    0x15: ("uint8", 1, ">B"), 0x16: ("uint16", 2, ">H"), 0x17: ("uint32", 4, ">I"),
    0x21: ("boolean", 1, None),
    0x7008: ("control-refnum", 4, ">I"),  # pseudo code of `_read_code`: a descriptor code is one byte
}
_CLASS_REFNUM = 0x701E  # pseudo code of `_read_code`: a class refnum has a variable width
BODY_KEEP = 256  # a scalar needs at most 9 bytes; a String or Path body is read up to 256
CLUSTER_KEEP = 4096  # a Cluster body is read up to 4096 bytes
CLUSTER_MAX_DEPTH = 4
CLUSTER_MAX_ELEMENTS = 64
CLUSTER_MAX_ROW = 256
_UNSET = object()

# (name, tag, kind, decoded_when, source, widths)
_TABLE = (
    ("OF__bounds", 14, "rect", "length 8", "pylabview", (8,)),
    ("OF__termBounds", 266, "rect", "length 8", "pylabview", (8,)),
    ("OF__typeDesc", 283, "typeid", "length 1..8", "pylabview", tuple(range(1, 9))),
    ("OF__parmIndex", 191, "int", "length 1..8", "pylabview", tuple(range(1, 9))),
    ("OF__primIndex", 202, "int", "length 1..8", "pylabview", tuple(range(1, 9))),
    ("OF__primResID", 203, "int", "length 1..8", "pylabview", tuple(range(1, 9))),
    ("OF__ddoUID", 6, "int", "length 1..8", "pylabview", tuple(range(1, 9))),
    ("OF__ConstValue", 589, "const", "length 1, 2, 4 or 8", "corpus rule", (1, 2, 4, 8)),
    ("OF__text", 3, "text", "length 1..128, bytes 0x00..0x7F", "pylabview", tuple(range(1, 129))),
)
TEXT_CONTEXT = ("class", 1)  # SL__textHair: tag 3 is a text row only under this class context
RULES = tuple({"name": n, "tag": t, "kind": k, "decoded_when": d, "source": s}
              for n, t, k, d, s, _ in _TABLE)
RULE_NAMES = tuple(row[0] for row in _TABLE)
_BY_TAG = {t: (i, n, k, w) for i, (n, t, k, _d, _s, w) in enumerate(_TABLE)}


def new_values_result(command, path=None, types=False):
    """The 17-field result of `read-heap-values` with the values limits text (longer with `types`)."""
    result = xmlread.new_result(command, path, heap_values=True)
    result["limits"] = LIMITS + " " + TYPES_LIMITS + " " + CONST_LIMITS if types else LIMITS
    return result


def _last(pairs, wanted):
    """Value of the last attribute pair with id `wanted`, or None."""
    for attr_id, value in reversed(pairs):
        if attr_id == wanted:
            return value
    return None


def _decode(kind, body):
    """The `value` object of a body of a selected row, as the rule of its kind says."""
    if kind == "rect":
        return {"ints": [int.from_bytes(body[i:i + 2], "big", signed=True)
                         for i in range(0, 8, 2)]}
    if kind == "text":
        return {"text": body.decode("ascii")}
    if kind == "const":
        return {"be_signed": int.from_bytes(body, "big", signed=True),
                "be_unsigned": int.from_bytes(body, "big")}
    return {kind: int.from_bytes(body, "big", signed=True)}


def collect(h, tag, offset, limit, types=False):
    """`(framing counters, summary, values block)` of the decompressed heap `h`.

    One pass over `heapread.walk(h)`; raises `heapread.Stop` at the first failing entry. Memory
    is O(depth + page): the innermost four open entries, counters and the page window.
    """
    wanted = None if tag is None else RULE_NAMES.index(tag)
    stop = offset + limit
    decoded = [0] * len(_TABLE)
    raw = [0] * len(_TABLE)
    stack = []  # the open entries: [index, name, tag, class, uid, class context in force inside, first typeDesc typeid]
    context = heapnames.DEFAULT_CONTEXT
    rows = []
    ref = 0
    count, depth_max, end = 0, 0, 4
    for (index, start, end, depth, scope, etag, _form, name, _size, pairs, body) in heapread.walk(h):
        if depth > depth_max:
            depth_max = depth
        count = index + 1
        if scope == "close":
            stack.pop()
            context = stack[-1][5] if stack else heapnames.DEFAULT_CONTEXT
            continue
        if scope == "open":
            cls = uid = None
            if pairs:
                cls = _last(pairs, CLASS)
                uid = _last(pairs, UID)
            if cls is not None:
                context = heapnames.class_context(etag, cls)
            stack.append([index, name, etag, cls, uid, context, _UNSET])
            continue
        if body is None:
            continue
        rule = _BY_TAG.get(etag)
        if rule is None or rule[1] != name:
            continue
        slot, _name, kind, widths = rule
        if kind == "text" and context != TEXT_CONTEXT:
            continue
        ok = len(body) in widths
        if types and kind == "typeid" and stack and stack[-1][6] is _UNSET:
            stack[-1][6] = int.from_bytes(body, "big", signed=True) if ok else None
        reason = None if ok else "length"
        if ok and kind == "text" and max(body) > 0x7F:
            ok, reason = False, "encoding"
        if ok:
            decoded[slot] += 1
        else:
            raw[slot] += 1
        if wanted is not None and slot != wanted:
            continue
        if offset <= ref < stop:
            value = _decode(kind, body) if ok else None
            enclosing = [{"index": s_index, "name": s_name, "class": s_cls,
                          "class_name": (None if s_cls is None
                                         else heapnames.class_name(s_tag, s_cls)),
                          "uid": s_uid}
                         for (s_index, s_name, s_tag, s_cls, s_uid, _ctx, _td) in stack[-ENCLOSING_LIMIT:]]
            row = {"ref": ref, "index": index, "offset": start, "depth": depth,
                   "tag": etag, "name": name, "kind": kind,
                   "state": "decoded" if ok else "raw",
                   "reason": reason,
                   "body": heapread._body(h, end - len(body), len(body)),
                   "value": value, "enclosing": enclosing}
            if types and kind == "const":
                row["_td"] = stack[-1][6] if stack else _UNSET
                row["_body"] = bytes(body) if len(body) <= CLUSTER_KEEP else None
            rows.append(row)
        ref += 1
    total = ref
    by_name = [{"name": row[0], "kind": row[2], "decoded": decoded[i], "raw": raw[i]}
               for i, row in enumerate(_TABLE)]
    all_decoded, all_raw = sum(decoded), sum(raw)
    framing = {"heap_bytes": len(h), "heap_sha256": hashlib.sha256(h).hexdigest(),
               "entries": count, "end_offset": end, "max_depth": depth_max, "balanced": True}
    summary = {"rows": all_decoded + all_raw, "decoded": all_decoded, "raw": all_raw,
               "by_name": by_name}
    block = {"tag": tag, "total_rows": total, "offset": offset, "limit": limit,
             "returned": len(rows),
             "next_offset": offset + len(rows) if offset + len(rows) < total else None,
             "enclosing_limit": ENCLOSING_LIMIT, "rows": rows}
    return framing, summary, block


def _text_item(raw):
    """`{"length", "text"}` of `raw`: ASCII text, else `text` null and a `hex` key."""
    if max(raw, default=0) > 0x7F:
        return {"length": len(raw), "text": None, "hex": raw.hex()}
    return {"length": len(raw), "text": raw.decode("ascii")}


def _string(body):
    """`(reading, reason)` of a String body: `[u32 BE n][n bytes]`, or the 5-zero-byte zero form."""
    if len(body) == 5 and not any(body):
        n = 0
    elif len(body) >= 4 and len(body) == 4 + int.from_bytes(body[:4], "big"):
        n = len(body) - 4
    else:
        return None, "layout-mismatch"
    value = _text_item(body[4:4 + n])
    return {"form": "string", "width": n, "body_width": len(body), "value": value}, None


def _path(body):
    """`(reading, reason)` of a Path body: `PTH0`, `[u32 BE total][u16 BE type][u16 BE count]`, components."""
    if len(body) < 12 or body[:4] != b"PTH0":
        return None, "layout-mismatch"
    total = int.from_bytes(body[4:8], "big")
    path_type = int.from_bytes(body[8:10], "big")
    count = int.from_bytes(body[10:12], "big")
    if total != len(body) - 8:
        return None, "layout-mismatch"
    components, pos = [], 12
    for _ in range(count):
        if pos >= len(body):
            return None, "layout-mismatch"
        length = body[pos]
        if pos + 1 + length > len(body):
            return None, "layout-mismatch"
        item = _text_item(body[pos + 1:pos + 1 + length])
        components.append(item)
        pos += 1 + length
    if pos != len(body):
        return None, "layout-mismatch"
    value = {"ident": "PTH0", "path_type": path_type, "components": components}
    return {"form": "path", "width": total, "body_width": len(body), "value": value}, None


def _class_width(body, pos):
    """The width of a class refnum body from `pos`, by its name block length; needs 5 bytes at `pos`."""
    return 4 + (1 + body[pos + 4] + 3) // 4 * 4 + 8


def _class_refnum(body):
    """`(reading, reason)` of a class refnum body: `[u32 BE 1][u8 L][name block][zero pad][8 zero bytes]`."""
    bad = None, "layout-mismatch"
    if len(body) < 5 or len(body) != _class_width(body, 0) or int.from_bytes(body[:4], "big") != 1:
        return bad
    block = body[5:5 + body[4]]
    names, pos = [], 0
    while pos < len(block) - 1:
        length = block[pos]
        if length < 1 or pos + 1 + length > len(block) - 1:
            return bad
        names.append(_text_item(block[pos + 1:pos + 1 + length]))
        pos += 1 + length
    if not names or block[-1] != 0 or any(body[5 + len(block):]):
        return bad
    value = {"names": names, "version": [0, 0, 0, 0]}
    return {"form": "class-refnum", "width": len(body), "body_width": len(body), "value": value}, None


def _reading(code, body):
    """`(reading, reading_reason)` of `body` (bytes, or None when longer than `BODY_KEEP`) at `code`."""
    if code in (0x30, 0x32):
        if body is None:
            return None, "body-too-long"
        return _string(body) if code == 0x30 else _path(body)
    if code == _CLASS_REFNUM:
        return (None, "body-too-long") if body is None else _class_refnum(body)
    form = _FORMS.get(code)
    if form is None:
        return None, "type-not-scalar"
    name, width, fmt = form
    if body is None or len(body) not in (width, width + 1):
        return None, "width-mismatch"
    if len(body) == width + 1:
        if any(body):
            return None, "width-mismatch"
        value = {"float32": 0.0, "float64": 0.0, "boolean": False}.get(name, 0)
    elif fmt is None:
        if body[0] > 1:
            return None, "boolean-range"
        value = bool(body[0])
    else:
        value = struct.unpack(fmt, body)[0]
        if isinstance(value, float) and not math.isfinite(value):
            return None, "float-nonfinite"
    return {"form": name, "width": width, "body_width": len(body), "value": value}, None


def _typedef(payload):
    """`(typedef, inner_code, reason)` of the payload of a 0xF1 descriptor: `[u32 flag][u32 n]`, n parts of
    `[u8 length][bytes]`, then the nested descriptor `[u2p2 S][u8 flags][u8 code][rest]` whose `S - 4` is
    the bytes left. `typedef` is None and `reason` is `typedef-layout` when the payload does not fit."""
    bad = None, None, "typedef-layout"
    if len(payload) < 12:
        return bad
    count = int.from_bytes(payload[4:8], "big")
    if count > TYPEDEF_MAX_PARTS:
        return bad
    parts, pos, total = [], 8, 0
    for _ in range(count):
        if pos >= len(payload):
            return bad
        length = payload[pos]
        total += length
        if total > TYPEDEF_MAX_NAME_BYTES or pos + 1 + length > len(payload):
            return bad
        parts.append(_text_item(payload[pos + 1:pos + 1 + length]))
        pos += 1 + length
    try:
        size, field = typelist._u2p2(payload, pos, "nested descriptor")
    except typelist.Malformed:
        return bad
    if pos + field + 2 > len(payload) or size - 4 != len(payload) - pos:
        return bad
    inner_code = payload[pos + field + 1]
    return ({"flag": int.from_bytes(payload[:4], "big"), "name": parts, "inner_code": inner_code,
             "inner_label": typenames.label(inner_code)}, inner_code, None)


class _ClusterStop(Exception):
    """A structural error of the cluster plan; `reason` is the `reading_reason`."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class _Plan:
    """Counters of one row's plan: element objects seen and whether an element has no rule."""

    def __init__(self):
        self.objects = 0
        self.unread = False


def _descriptor(parsed, index):
    """`(code, flags, payload)` of the VCTP descriptor `index`."""
    start = parsed.offsets[index]
    size, field = typelist._u2p2(parsed.data, start, "descriptor")
    return (parsed.data[start + field + 1], parsed.data[start + field],
            parsed.data[start + field + 2:start + size])


def _read_code(code, payload):
    """The code a constant is read at: a pseudo code for a Refnum of kind 8 or 30, else `code`."""
    if code != 0x70:
        return code
    return {b"\x00\x08": 0x7008, b"\x00\x1e": _CLASS_REFNUM}.get(bytes(payload[:2]), code)


def _nested_payload(payload):
    """The payload of the nested descriptor of a 0xF1 payload that `_typedef` accepts."""
    nested = typelist.nested_start(payload)
    field = typelist._u2p2(payload, nested, "nested descriptor")[1]
    return payload[nested + field + 2:]


def _plan_cluster(parsed, index, level, plan):
    """The element nodes `(type_code, read_code, children)` of the Cluster (or TypeDef of one) at VCTP row
    `index`: `read_code` is None for an element without a rule, `children` is the list of a Cluster."""
    if level > CLUSTER_MAX_DEPTH:
        raise _ClusterStop("cluster-layout")
    code, flags, payload = _descriptor(parsed, index)
    if code == 0xF1:
        nested = typelist.nested_start(payload)
        if nested is None or _typedef(payload)[2] is not None:
            raise _ClusterStop("typedef-layout")
        field = typelist._u2p2(payload, nested, "nested descriptor")[1]
        flags, payload = payload[nested + field], payload[nested + field + 2:]
    count, field = typelist._u2p2(payload, 0, "cluster count")
    if count > CLUSTER_MAX_ELEMENTS:
        raise _ClusterStop("cluster-layout")
    pos, refs = field, []
    for _ in range(count):
        ref, field = typelist._u2p2(payload, pos, "cluster element")
        if ref >= index:
            raise _ClusterStop("cluster-layout")
        refs.append(ref)
        pos += field
    if flags & 0x40:
        if pos >= len(payload):
            raise _ClusterStop("cluster-layout")
        label = 1 + payload[pos]
        pos += label + (label & 1)
    if pos != len(payload):
        raise _ClusterStop("cluster-layout")
    nodes = []
    for ref in refs:
        plan.objects += 1
        if plan.objects > CLUSTER_MAX_ROW:
            raise _ClusterStop("cluster-layout")
        code, _flags, payload = _descriptor(parsed, ref)
        inner = code
        if code == 0xF1:
            inner = _typedef(payload)[1]
            if inner is None:
                raise _ClusterStop("typedef-layout")
        if inner == 0x50:
            nodes.append((code, 0x50, _plan_cluster(parsed, ref, level + 1, plan)))
        else:
            read_code = _read_code(inner, _nested_payload(payload) if code == 0xF1 else payload)
            if read_code in _FORMS or read_code in (0x30, 0x32, _CLASS_REFNUM):
                nodes.append((code, read_code, None))
            else:
                plan.unread = True
                nodes.append((code, None, None))
    return nodes


def _piece(code, body, pos):
    """The bytes of one element at `code` from `pos`, or None when they do not fit."""
    if code == 0x30:
        if pos + 4 > len(body):
            return None
        width = 4 + int.from_bytes(body[pos:pos + 4], "big")
    elif code == 0x32:
        if pos + 8 > len(body) or body[pos:pos + 4] != b"PTH0":
            return None
        width = 8 + int.from_bytes(body[pos + 4:pos + 8], "big")
    elif code == _CLASS_REFNUM:
        if pos + 5 > len(body):
            return None
        width = _class_width(body, pos)
    else:
        width = _FORMS[code][1]
    return body[pos:pos + width] if pos + width <= len(body) else None


def _walk(nodes, body, pos):
    """`(elements, end, reason)` of reading `nodes` from `body[pos:]`, elements in order, no padding."""
    elements = []
    for type_code, read_code, children in nodes:
        if children is not None:
            sub, end, reason = _walk(children, body, pos)
            if reason is not None:
                return None, pos, reason
            reading = {"form": "cluster", "width": end - pos, "body_width": end - pos,
                       "value": {"count": len(sub), "elements": sub}}
            pos = end
        else:
            piece = _piece(read_code, body, pos)
            if piece is None:
                return None, pos, "layout-mismatch"
            reading, reason = _reading(read_code, piece)
            if reason is not None:
                return None, pos, reason
            pos += len(piece)
        elements.append({"type_code": type_code, "type_label": typenames.label(type_code),
                         "reading": reading, "reading_reason": None})
    return elements, pos, None


def _cluster_row(parsed, flat, body):
    """`(reading, reading_reason)` of a Cluster const row at VCTP row `flat` (code 0x50, or 0xF1 with inner
    0x50): the ordered readings of its elements, all or nothing; `body` is None above `CLUSTER_KEEP`."""
    plan = _Plan()
    try:
        nodes = _plan_cluster(parsed, flat, 1, plan)
    except _ClusterStop as stop:
        return None, stop.reason
    except typelist.Malformed:
        return None, "cluster-layout"
    if plan.unread:
        return None, "element-unread"
    if body is None:
        return None, "body-too-long"
    elements, used, reason = _walk(nodes, body, 0)
    if reason is not None:
        return None, reason
    if used == len(body):
        body_width = used
    elif used == len(body) - 1 and not any(body):
        body_width = used + 1
    else:
        return None, "layout-mismatch"
    return {"form": "cluster", "width": used, "body_width": body_width,
            "value": {"count": len(elements), "elements": elements}}, None


def _enum_names(payload):
    """The raw items of an enum payload `[u16 count]` and `count` pstr, or None when they do not fit."""
    if len(payload) < 2:
        return None
    names, pos = [], 2
    for _ in range(int.from_bytes(payload[:2], "big")):
        if pos >= len(payload) or pos + 1 + payload[pos] > len(payload):
            return None
        names.append(payload[pos + 1:pos + 1 + payload[pos]])
        pos += 1 + payload[pos]
    return names


def _class_names(payload):
    """The raw name parts of a class refnum payload, or None when it is not one or does not fit."""
    if len(payload) < 5 or payload[:4] != b"\x00\x1e\x00\x00":
        return None
    block = payload[5:5 + payload[4]]
    if not block or len(block) != payload[4]:
        return None
    if block[-1]:
        return [block]
    names, pos = [], 0
    while pos < len(block) and block[pos]:
        end = pos + 1 + block[pos]
        if end > len(block):
            return None
        names.append(block[pos + 1:end])
        pos = end
    return names if names and pos < len(block) else None


def _named(parsed, index):
    """`(kind, typedef, names, reason)` of the VCTP descriptor `index`, `names` raw byte strings, or None
    when it is no TypeDef and no enum or class refnum with names that fit."""
    code, _flags, payload = _descriptor(parsed, index)
    typedef = None
    if code == 0xF1:
        header, code, reason = _typedef(payload)
        if reason is not None:
            return "typedef", None, [], reason
        typedef, payload = header["name"], _nested_payload(payload)
    kind = names = None
    if code in (0x15, 0x16, 0x17):
        kind, names = "enum", _enum_names(payload)
    elif code == 0x70:
        kind, names = "class", _class_names(payload)
    if names is not None:
        return kind, typedef, names, None
    return None if typedef is None else ("typedef", typedef, [], None)


def _name_table(parsed, flats, memo):
    """The `named_types` object of `flats`; `memo` keeps `_named` by flat index."""
    rows, total, truncated = [], 0, False
    names_left, bytes_left = NAMED_PAGE_NAMES, NAMED_PAGE_BYTES
    for flat in sorted({f for f in flats if f is not None}):
        if flat not in memo:
            memo[flat] = _named(parsed, flat)
        if memo[flat] is None:
            continue
        total += 1
        if len(rows) == NAMED_MAX_ROWS:
            continue
        kind, typedef, names, reason = memo[flat]
        cut = False
        if typedef is not None:
            size = sum(part["length"] for part in typedef)
            if len(typedef) <= names_left and size <= bytes_left:
                names_left -= len(typedef)
                bytes_left -= size
            else:
                typedef, reason, cut = None, "name-budget", True
        shown = []
        for name in names:
            if len(shown) == NAMED_MAX_NAMES or not names_left or len(name) > bytes_left:
                break
            shown.append(_text_item(name))
            names_left -= 1
            bytes_left -= len(name)
        cut = cut or len(shown) < len(names)
        truncated = truncated or cut
        rows.append({"flat_index": flat, "kind": kind, "typedef": typedef, "typedef_reason": reason,
                     "count": len(names), "names": shown, "truncated": cut})
    return {"total": total, "truncated": truncated or total > len(rows), "rows": rows}


def named_types(parsed, flats):
    """The stored names of the typedefs, enums and class refnums among the VCTP indexes `flats`."""
    return _name_table(parsed, flats, {})


def _class_row(parsed, index):
    """The `refnum_classes` row of the VCTP descriptor `index`, None if it is not a control refnum."""
    code, _flags, payload = _descriptor(parsed, index)
    if code == 0xF1:
        _header, code, reason = _typedef(payload)
        if reason is not None:
            return None
        payload = _nested_payload(payload)
    if code != 0x70 or payload[:2] != b"\x00\x08":
        return None
    try:
        class_code = typelist._u16(payload, typelist._after_list(payload, 2))
    except typelist.Malformed:
        class_code = None
    return {"flat_index": index, "class_code": class_code, "class_name": CLASS_NAMES.get(class_code)}


def _class_table(parsed, flats):
    """The `refnum_classes` object of `flats`."""
    found = [row for row in (_class_row(parsed, f) for f in sorted({f for f in flats if f is not None})) if row]
    return {"total": len(found), "truncated": len(found) > CLASS_MAX_ROWS, "rows": found[:CLASS_MAX_ROWS]}


def attach_types(raw, blocks, rows):
    """Set `type` on every row of the page and return the `types` object; raises `rsrcread.Refusal`
    for a VCTP or DTHP the slice 16 reader refuses. A row with `_label` also gets `label`, the
    `TypeList.label` of its type."""
    vctp, vctp_payload = heapread.select_block(raw, blocks, "VCTP")
    dthp, dthp_payload = heapread.select_block(raw, blocks, "DTHP")
    try:
        data, _declared = heapread.decompress(vctp_payload, "VCTP")
    except heapread.Stop as stop:
        raise rsrcread.Refusal(stop.reason, stop.text)
    try:
        parsed = typelist.parse_vctp(data)
        count, shift, _trailing = typelist.parse_dthp(dthp_payload)
    except typelist.Malformed as exc:
        raise rsrcread.Refusal("type-list-malformed", str(exc))
    memo, named = {}, {}
    for row in rows:
        td = row.pop("_td", _UNSET)
        body = row.pop("_body", None)
        labelled = row.pop("_label", False)
        if row["kind"] == "const":
            typeid = None if td is _UNSET else td
        elif row["kind"] == "typeid" and row["state"] == "decoded":
            typeid = row["value"]["typeid"]
        else:
            typeid = None
        if typeid is None:
            row["type"] = None
            continue
        joined = typelist.resolve_typeid(typeid, count, shift, parsed.top)
        flat = joined["flat_index"]
        if flat is not None and flat not in memo:
            memo[flat] = parsed.row(flat)
        found = memo.get(flat)
        if labelled:
            row["label"] = None if flat is None else parsed.label(flat)
        row["type"] = {**joined,
                       "type_code": found["type_code"] if found else None,
                       "type_label": found["type_label"] if found else None,
                       "size": found["size"] if found else None,
                       "flags": found["flags"] if found else None}
        if row["kind"] == "const":
            short = body if body is not None and len(body) <= BODY_KEEP else None
            if not joined["resolved"]:
                reading, reason = None, "type-unresolved"
            elif row["type"]["type_code"] == 0xF1:
                start = parsed.offsets[flat]
                header = typelist._u2p2(parsed.data, start, "descriptor")[1] + 2
                payload = parsed.data[start + header:start + found["size"]]
                typedef, inner, reason = _typedef(payload)
                row["type"]["typedef"] = typedef
                reading = None
                if reason is None and inner == 0x50:
                    reading, reason = _cluster_row(parsed, flat, body)
                elif reason is None:
                    reading, reason = _reading(_read_code(inner, _nested_payload(payload)), short)
            elif row["type"]["type_code"] == 0x50:
                reading, reason = _cluster_row(parsed, flat, body)
            else:
                code, _flags, payload = _descriptor(parsed, flat)
                reading, reason = _reading(_read_code(code, payload), short)
            if reading is not None:
                if flat not in named:
                    named[flat] = _named(parsed, flat)
                if named[flat] is not None and named[flat][0] == "enum":
                    names, value = named[flat][2], reading["value"]
                    reading["item"] = _text_item(names[value]) if 0 <= value < len(names) else None
            row["type"]["reading"] = reading
            row["type"]["reading_reason"] = reason
    flats = [row["type"]["flat_index"] for row in rows if row["type"]]
    return {
        "vctp_block": typelist._block(vctp),
        "dthp_block": typelist._block(dthp),
        "heap_slice": {"count": count, "index_shift": shift},
        "flat_count": parsed.flat_count,
        "top_count": parsed.top_count,
        "notes": list(TYPES_NOTES),
        "named_types": _name_table(parsed, flats, named),
        "refnum_classes": _class_table(parsed, flats),
    }


def values(raw, heap, tag, offset, limit, types=False):
    """The `heap_values` object of a successful read; raises `rsrcread.Refusal` for a refused file."""
    _, blocks = rsrcread.parse(raw)
    block, payload = heapread.select_block(raw, blocks, heap)
    try:
        h, declared = heapread.decompress(payload, heap)
        framing, summary, page = collect(h, tag, offset, limit, types)
    except heapread.Stop as stop:
        where = f" (entry_offset {stop.offset})" if stop.offset is not None else ""
        raise rsrcread.Refusal(stop.reason, f"{heap}: {stop.text}{where}")
    attached = attach_types(raw, blocks, page["rows"]) if types else None
    out = {
        "selected": heap,
        "block": {k: block[k] for k in ("type", "id", "offset", "length")},
        "save_versions": rsrcread.save_versions(raw, blocks),
        "compression": {"algorithm": "zlib", "declared_size": declared,
                        "compressed_length": block["length"] - 4},
        "framing": framing,
        "names": {"source": heapnames.SOURCE, "source_file": heapnames.SOURCE_FILE,
                  "source_sha256": heapnames.SOURCE_SHA256, "note": heaprefs.NAMES_NOTE},
        "rules": [dict(rule) for rule in RULES],
        "summary": summary,
        "values": page,
    }
    if types:
        out["types"] = attached
    return out


def read_heap_values(command, path, heap, tag, expect_sha256, offset=0, limit=DEFAULT_LIMIT,
                      types=False):
    """Run `read-heap-values` on the file `path`; see the check order of the spec."""
    result = new_values_result(command, path, types)
    try:
        st = os.lstat(path)
    except OSError as exc:
        return xmlread._finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return xmlread._finish(result, "path-not-regular-file",
                               "path is not a regular file (symlinks and directories are refused)")
    if st.st_size > heapread.MAX_SIZE:
        result["size"] = st.st_size
        return xmlread._finish(result, "file-too-large",
                               f"{st.st_size} bytes exceed the {heapread.MAX_SIZE} byte bound")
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
        result["heap_values"] = values(data, heap, tag, offset, limit, types)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "heap body values decoded as computed; see limits"
    return result, EXIT_OK
