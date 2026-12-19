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
import os
import stat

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
    "Descriptor flags and payloads are not decoded.")
TYPES_NOTES = [
    next(n for n in typelist.NOTES if n.startswith("typeid rule:")),
    "type is null for rows that are not decoded typeid rows",
    "flags and descriptor payloads are not decoded",
    "type_label is pylabview's TD_FULL_TYPE name for type_code, null if it has none",
]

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
    result["limits"] = LIMITS + " " + TYPES_LIMITS if types else LIMITS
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


def collect(h, tag, offset, limit):
    """`(framing counters, summary, values block)` of the decompressed heap `h`.

    One pass over `heapread.walk(h)`; raises `heapread.Stop` at the first failing entry. Memory
    is O(depth + page): the innermost four open entries, counters and the page window.
    """
    wanted = None if tag is None else RULE_NAMES.index(tag)
    stop = offset + limit
    decoded = [0] * len(_TABLE)
    raw = [0] * len(_TABLE)
    stack = []  # the open entries: (index, name, tag, class, uid, class context in force inside)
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
            stack.append((index, name, etag, cls, uid, context))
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
                         for (s_index, s_name, s_tag, s_cls, s_uid, _ctx) in stack[-ENCLOSING_LIMIT:]]
            rows.append({"ref": ref, "index": index, "offset": start, "depth": depth,
                         "tag": etag, "name": name, "kind": kind,
                         "state": "decoded" if ok else "raw",
                         "reason": reason,
                         "body": heapread._body(h, end - len(body), len(body)),
                         "value": value, "enclosing": enclosing})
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


def attach_types(raw, blocks, rows):
    """Set `type` on every row of the page and return the `types` object; raises `rsrcread.Refusal`
    for a VCTP or DTHP the slice 16 reader refuses."""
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
    memo = {}
    for row in rows:
        if row["kind"] != "typeid" or row["state"] != "decoded":
            row["type"] = None
            continue
        joined = typelist.resolve_typeid(row["value"]["typeid"], count, shift, parsed.top)
        flat = joined["flat_index"]
        if flat is not None and flat not in memo:
            memo[flat] = parsed.row(flat)
        found = memo.get(flat)
        row["type"] = {**joined,
                       "type_code": found["type_code"] if found else None,
                       "type_label": found["type_label"] if found else None,
                       "size": found["size"] if found else None,
                       "flags": found["flags"] if found else None}
    return {
        "vctp_block": typelist._block(vctp),
        "dthp_block": typelist._block(dthp),
        "heap_slice": {"count": count, "index_shift": shift},
        "flat_count": parsed.flat_count,
        "top_count": parsed.top_count,
        "notes": list(TYPES_NOTES),
    }


def values(raw, heap, tag, offset, limit, types=False):
    """The `heap_values` object of a successful read; raises `rsrcread.Refusal` for a refused file."""
    _, blocks = rsrcread.parse(raw)
    block, payload = heapread.select_block(raw, blocks, heap)
    try:
        h, declared = heapread.decompress(payload, heap)
        framing, summary, page = collect(h, tag, offset, limit)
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
