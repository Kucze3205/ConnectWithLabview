"""`lvagent read-heap-wires`: the signals of the `BDHb` heap of a binary VI, as bytes.

Contract: docs/product/cli.md (reading slice 22). Spec: docs/research/0317-reading-slice22-spec.md.
Read-only and stdlib only: the file is read once into memory, nothing is written, no pylavi,
pylabview or inspect_vi. One pass over `heapread.walk` collects the term definitions (open
entries with tag -6, class 21 or 22 and attribute -3) and the signals (open entries with tag -6
and class 23) with their terminals, their wire table bytes and a form label. This is the
parser's reading of a byte rule fitted on one family of files, not LabVIEW's meaning of a wire,
a source or a sink: no wire table field is decoded and no geometry, execution order or data type
is claimed. `read_heap_wires` returns `(result, exit_code)` and never raises for a refusal;
`collect` is pure over the decompressed heap.
"""
import hashlib
import os
import stat
from array import array

from lvagent import family, heapnames, heapread, rsrcread, xmlread

EXIT_OK = xmlread.EXIT_OK
DEFAULT_LIMIT = heapread.DEFAULT_LIMIT
MAX_LIMIT = heapread.MAX_LIMIT
HEAPS = ("BDHb",)
CLASS, UID = -2, -3
TERMLIST, OBJFLAGS, WIRE = 268, 172, 456
CARRIER = -6
TERM, FPTERM, SIGNAL = 21, 22, 23
TERMINAL_LIMIT = 16
HEX_LIMIT = 64
NONE = 1 << 40  # array('q') sentinel for "absent"
FORMS = ("none", "S", "G", "T", "unparsed")

LIMITS = (
    "No LabVIEW was run. A signal, its terminals and its wire table are the parser's reading of "
    "a byte rule fitted on one family of files. The first listed terminal is called the source "
    "because it agrees with the objFlags bits 0xC000 in the files read; this is not LabVIEW's "
    "meaning of a source, a sink or a wire. The wire table form is a fitted length rule; its flag "
    "byte, point section and numbers are not understood and no geometry is claimed. Two "
    "terminals of one signal on one node are counted and unexplained. No execution order, data "
    "type or behaviour is claimed.")
NAMES_NOTE = "labels as defined in the pinned source; not verified LabVIEW names"
RULE = {
    "signal": "open entry with tag -6 and attribute -2 = 23",
    "terminal_definition": "open entry with tag -6, attribute -2 = 21 or 22 and attribute -3, "
                           "lowest entry index",
    "terminals": "leaf entries with attribute -3 of the signal's first OF__termList child, in "
                 "list order",
    "node": "the entry holding the OF__termList that defines a class 21 terminal; a class 22 "
            "terminal is its own node",
    "source": "first listed terminal, the rest are sinks; fitted, not LabVIEW's meaning",
    "obj_flags": "big-endian value of the last OF__objFlags leaf child of 1 to 4 bytes",
    "wire_table": "first OF__compressedWireTable leaf child; form by exact length rule S, G, T, "
                  "else unparsed",
    "reading": "parser's byte rule, not LabVIEW dataflow",
}


def new_wires_result(command, path=None):
    """The 17-field result of `read-heap-wires` with the wires limits text."""
    result = xmlread.new_result(command, path, heap_wires=True)
    result["limits"] = LIMITS
    return result


def _last(pairs, wanted):
    """Value of the last attribute pair with id `wanted`, or None."""
    for attr_id, value in reversed(pairs):
        if attr_id == wanted:
            return value
    return None


def _varints_end(body, p, count):
    """Offset after `count` varints from `p` (a byte below 0xff, or 0xff and two bytes), or None."""
    n = len(body)
    for _ in range(count):
        if p >= n:
            return None
        p += 1 if body[p] < 0xFF else 3
        if p > n:
            return None
    return p


def wire_form(body, terminals):
    """Form label of a wire table `body` of a signal with `terminals` terminals."""
    n = len(body)
    if n == 1 and body[0] == 1 and terminals == 2:
        return "S"
    if n < 2:
        return "unparsed"
    b0 = body[0]
    if terminals == 2 and b0 >= 2 and _varints_end(body, 2, 2 * (b0 - 2)) == n:
        return "G"
    if terminals >= 2 and b0 >= 1 and 2 + (b0 - 1) <= n \
            and _varints_end(body, 2 + (b0 - 1), b0 - 1) == n:
        return "T"
    return "unparsed"


def _class_name(tag, value):
    return None if value is None or value == NONE else heapnames.class_name(tag, value)


def collect(h, offset, limit):
    """`(framing counters, summary, signals page)` of the decompressed heap `h`.

    One pass over `heapread.walk(h)`; raises `heapread.Stop` at the first failing entry. Memory
    is O(term definitions + terminal references + signals + depth + page).
    """
    first = {}  # term uid -> ordinal of its first (lowest index) definition
    duplicates = 0
    d_class, d_node, d_node_uid, d_node_tag, d_node_class = (array("q") for _ in range(5))
    d_term_index, d_flags = array("q"), array("q")
    node_cache = {}  # (tag, class) -> class name
    t_uids = array("q")  # the terminals of every signal, signal after signal
    s_start, s_count = array("q"), array("q")
    forms = dict.fromkeys(FORMS, 0)
    rows = {}  # signal ordinal -> row of the page
    stop = offset + limit
    stack = []  # frames [index, tag, class, uid, children, kind, data]
    count, depth_max, end = 0, 0, 4
    for (index, start, end, depth, scope, tag, _form, _name, _size, pairs, body) in heapread.walk(h):
        if depth > depth_max:
            depth_max = depth
        count = index + 1
        if scope == "close":
            frame = stack.pop()
            if frame[5] == 1:
                terms, wire = frame[6][1], frame[6][2]
                ordinal = frame[6][0]
                s_start[ordinal] = len(t_uids)
                s_count[ordinal] = len(terms)
                t_uids.extend(terms)
                if wire is None:
                    form = "none"
                else:
                    form = wire_form(wire[2], len(terms))
                forms[form] += 1
                row = rows.get(ordinal)
                if row is not None:
                    row["terminal_count"] = len(terms)
                    row["_terms"] = terms[:TERMINAL_LIMIT]
                    row["wire_table"] = None if wire is None else {
                        "index": wire[0], "offset": wire[1], "length": len(wire[2]),
                        "hex": wire[2][:HEX_LIMIT].hex(), "form": form}
            continue
        parent = stack[-1] if stack else None
        position = 0
        if parent is not None:
            position = parent[4]
            parent[4] += 1
        pairs_uid = _last(pairs, UID) if pairs else None
        if scope == "leaf":
            if parent is None:
                continue
            kind = parent[5]
            if kind == 3 and tag == OBJFLAGS and body is not None and 1 <= len(body) <= 4:
                d_flags[parent[6]] = int.from_bytes(body, "big")
            elif kind == 4 and pairs_uid is not None:
                parent[6][1].append(pairs_uid)
            elif kind == 1 and tag == WIRE and parent[6][2] is None:
                body = b"" if body is None else body
                parent[6][2] = (index, end - len(body), body)
            continue
        # an open entry
        cls = _last(pairs, CLASS) if pairs else None
        kind, data = 0, None
        if parent is not None and parent[5] == 1 and tag == TERMLIST and parent[6][3] is None:
            parent[6][3] = index  # the signal's first term list
        if tag == CARRIER and cls == SIGNAL:
            ordinal = len(s_start)
            s_start.append(NONE)
            s_count.append(0)
            kind, data = 1, [ordinal, [], None, None]
            if offset <= ordinal < stop:
                rows[ordinal] = {"signal": ordinal, "index": index, "offset": start,
                                 "uid": pairs_uid}
        elif tag == TERMLIST and parent is not None and parent[5] == 1 \
                and parent[6][3] == index:
            kind, data = 4, parent[6]
        elif tag == CARRIER and cls in (TERM, FPTERM) and pairs_uid is not None:
            if pairs_uid in first:
                duplicates += 1
            else:
                ordinal = len(d_class)
                first[pairs_uid] = ordinal
                d_class.append(cls)
                d_flags.append(NONE)
                node = None  # (index, uid, tag, class)
                term_index = NONE
                if cls == FPTERM:
                    node = (index, pairs_uid, tag, cls)
                elif parent is not None and parent[1] == TERMLIST and len(stack) >= 2:
                    grand = stack[-2]
                    node = (grand[0], grand[3], grand[1], grand[2])
                    term_index = position
                d_node.append(NONE if node is None else node[0])
                d_node_uid.append(NONE if node is None or node[1] is None else node[1])
                d_node_tag.append(NONE if node is None else node[2])
                d_node_class.append(NONE if node is None or node[3] is None else node[3])
                d_term_index.append(term_index)
                kind, data = 3, ordinal
        stack.append([index, tag, cls, pairs_uid, 0, kind, data])
    # the data of the signals is complete: resolve the terminals
    total_terms = len(t_uids)
    tied = same_node = agree = 0
    state_of = []
    for ordinal in range(len(s_start)):
        begin = s_start[ordinal]
        uids = t_uids[begin:begin + s_count[ordinal]]
        nodes, resolved_all = [], bool(uids)
        flags = []
        for uid in uids:
            d = first.get(uid)
            if d is None or d_node[d] == NONE:
                resolved_all = False
            else:
                nodes.append(d_node[d])
                flags.append(0 if d_flags[d] == NONE else d_flags[d])
        state_of.append(resolved_all)
        if resolved_all:
            tied += 1
            if len(set(nodes)) < len(nodes):
                same_node += 1
            if not flags[0] & 0xC000 and all(f & 0xC000 for f in flags[1:]):
                agree += 1
    total = len(s_start)
    out = []
    for ordinal in sorted(rows):
        row = rows.pop(ordinal)
        terms = row.pop("_terms")
        built = []
        for position, uid in enumerate(terms):
            d = first.get(uid)
            t_row = {"uid": uid, "role": "source" if position == 0 else "sink",
                     "state": "unresolved", "class_name": None, "node": None,
                     "term_index": None, "obj_flags": None}
            if d is not None:
                t_row["class_name"] = heapnames.class_name(CARRIER, d_class[d])
                if d_node[d] != NONE:
                    key = (d_node_tag[d], d_node_class[d])
                    if key not in node_cache:
                        node_cache[key] = _class_name(*key) if key[1] != NONE else None
                    t_row["state"] = "resolved"
                    t_row["node"] = {"index": d_node[d],
                                     "uid": None if d_node_uid[d] == NONE else d_node_uid[d],
                                     "class_name": node_cache[key]}
                    t_row["term_index"] = None if d_term_index[d] == NONE else d_term_index[d]
                    t_row["obj_flags"] = None if d_flags[d] == NONE else d_flags[d]
            built.append(t_row)
        out.append({"signal": row["signal"], "index": row["index"], "offset": row["offset"],
                    "uid": row["uid"], "state": "tied" if state_of[ordinal] else "untied",
                    "terminal_count": row["terminal_count"],
                    "terminals_truncated": row["terminal_count"] > TERMINAL_LIMIT,
                    "terminals": built, "wire_table": row["wire_table"]})
    framing = {"heap_bytes": len(h), "heap_sha256": hashlib.sha256(h).hexdigest(),
               "entries": count, "end_offset": end, "max_depth": depth_max, "balanced": True}
    summary = {"signals": total, "terminal_refs": total_terms, "tied": tied,
               "untied": total - tied, "same_node_signals": same_node,
               "source_flag_agree": agree, "duplicate_term_uids": duplicates,
               "wire_forms": forms}
    page = {"total_signals": total, "offset": offset, "limit": limit, "returned": len(out),
            "next_offset": offset + len(out) if offset + len(out) < total else None,
            "terminal_limit": TERMINAL_LIMIT, "hex_limit": HEX_LIMIT, "signals": out}
    return framing, summary, page


def wires(raw, heap, offset, limit):
    """The `heap_wires` object of a successful read; raises `rsrcread.Refusal` for a refused file."""
    _, blocks = rsrcread.parse(raw)
    block, payload = heapread.select_block(raw, blocks, heap)
    try:
        h, declared = heapread.decompress(payload, heap)
        framing, summary, page = collect(h, offset, limit)
    except heapread.Stop as stop:
        where = f" (entry_offset {stop.offset})" if stop.offset is not None else ""
        raise rsrcread.Refusal(stop.reason, f"{heap}: {stop.text}{where}")
    return {
        "selected": heap,
        "block": {k: block[k] for k in ("type", "id", "offset", "length")},
        "save_versions": rsrcread.save_versions(raw, blocks),
        "compression": {"algorithm": "zlib", "declared_size": declared,
                        "compressed_length": block["length"] - 4},
        "framing": framing,
        "names": {"source": heapnames.SOURCE, "source_file": heapnames.SOURCE_FILE,
                  "source_sha256": heapnames.SOURCE_SHA256, "note": NAMES_NOTE},
        "rule": dict(RULE),
        "summary": summary,
        "signals": page,
    }


def read_heap_wires(command, path, heap, expect_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-heap-wires` on the file `path`; see the check order of the spec."""
    result = new_wires_result(command, path)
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
        result["heap_wires"] = wires(data, heap, offset, limit)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "heap wires listed as computed; see limits"
    return result, EXIT_OK
