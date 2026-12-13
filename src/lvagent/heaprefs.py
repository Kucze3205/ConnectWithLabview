"""`lvagent read-heap-refs`: the uid references inside one heap of a binary VI, as bytes.

Contract: docs/product/cli.md (reading slice 11). Spec: docs/research/0280-reading-slice11-spec.md.
Read-only and stdlib only: the file is read once into memory, nothing is written, no pylavi,
pylabview or inspect_vi. One pass over `heapread.walk` collects the `open` entries that carry
attribute -3 (definitions) and the `leaf` entries that carry it (references); each reference is
resolved to the definition with the same uid in the same heap. This is the parser's reading of
attribute -3, not LabVIEW dataflow: no direction, order, type or behaviour is claimed and no
body is decoded. `read_heap_refs` returns `(result, exit_code)` and never raises for a refusal;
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
HEAPS = heapread.HEAPS
CLASS, UID = -2, -3
PATH_LIMIT = 64
NO_CLASS = 1 << 40  # array('q') sentinel for "no attribute -2"

LIMITS = (
    "No LabVIEW was run. The references are the parser's reading of attribute -3: a leaf entry "
    "that carries a uid and the open entry of the same heap that carries the same uid, as bytes. "
    "A reference not found in this heap may be defined in the other heap or nowhere. No wire "
    "direction, execution order, data type or behaviour is claimed, and no body is decoded.")
NAMES_NOTE = "labels as defined in the pinned source; not verified LabVIEW names"
RULE = {
    "definition": "open entry with attribute -3",
    "reference": "leaf entry with attribute -3",
    "match": "same attribute -3 value in the same heap, lowest entry index",
    "reading": "parser's reading, not LabVIEW dataflow",
}


def new_refs_result(command, path=None):
    """The 17-field result of `read-heap-refs` with the references limits text."""
    result = xmlread.new_result(command, path, heap_refs=True)
    result["limits"] = LIMITS
    return result


def _last(pairs, wanted):
    """Value of the last attribute pair with id `wanted`, or None."""
    for attr_id, value in reversed(pairs):
        if attr_id == wanted:
            return value
    return None


def _class_object(tag, value):
    return None if value is None else heapnames.class_name(tag, value)


def collect(h, offset, limit):
    """`(framing counters, summary, references block)` of the decompressed heap `h`.

    One pass over `heapread.walk(h)`; raises `heapread.Stop` at the first failing entry. Memory
    is O(definitions + references + depth + page).
    """
    first = {}  # uid -> ordinal of its first (lowest index) definition
    dups = {}  # uid -> number of open entries defining it, only when two or more
    d_index, d_offset, d_tag, d_class = array("q"), array("q"), array("q"), array("q")
    d_name = []
    definitions = 0
    ref_uids = array("q")
    window = []  # (ref, index, offset, depth, tag, name, uid, owner, path) of the page
    stop = offset + limit
    s_index, s_tag, s_name, s_class = [], [], [], []  # the open entries around the entry
    count, depth_max, end = 0, 0, 4
    for (index, start, end, depth, scope, tag, _form, name, _size, pairs, _body) in heapread.walk(h):
        if depth > depth_max:
            depth_max = depth
        count = index + 1
        if scope == "close":
            s_index.pop()
            s_tag.pop()
            s_name.pop()
            s_class.pop()
            continue
        cls = None
        if pairs:
            uid = _last(pairs, UID)
            cls = _last(pairs, CLASS)
            if uid is not None:
                if scope == "open":
                    definitions += 1
                    if uid in first:
                        dups[uid] = dups.get(uid, 1) + 1
                    else:
                        first[uid] = len(d_index)
                        d_index.append(index)
                        d_offset.append(start)
                        d_tag.append(tag)
                        d_class.append(NO_CLASS if cls is None else cls)
                        d_name.append(name)
                else:
                    ref = len(ref_uids)
                    ref_uids.append(uid)
                    if offset <= ref < stop:
                        owner = None
                        if s_index:
                            owner = {"index": s_index[-1], "tag": s_tag[-1], "name": s_name[-1],
                                     "class": s_class[-1],
                                     "class_name": _class_object(s_tag[-1], s_class[-1])}
                        window.append((ref, index, start, depth, tag, name, uid, owner,
                                       s_index[-PATH_LIMIT:]))
        if scope == "open":
            s_index.append(index)
            s_tag.append(tag)
            s_name.append(name)
            s_class.append(cls)
    resolved = ambiguous = 0
    for uid in ref_uids:
        if uid in first:
            resolved += 1
            if uid in dups:
                ambiguous += 1
    total = len(ref_uids)
    rows = []
    for ref, index, start, depth, tag, name, uid, owner, path in window:
        ordinal = first.get(uid)
        target = None
        if ordinal is not None:
            t_class = d_class[ordinal]
            t_class = None if t_class == NO_CLASS else t_class
            target = {"index": d_index[ordinal], "offset": d_offset[ordinal],
                      "tag": d_tag[ordinal], "name": d_name[ordinal], "class": t_class,
                      "class_name": _class_object(d_tag[ordinal], t_class),
                      "definitions": dups.get(uid, 1)}
        rows.append({"ref": ref, "index": index, "offset": start, "depth": depth, "tag": tag,
                     "name": name, "uid": uid,
                     "state": "resolved" if target is not None else "unresolved",
                     "target": target, "owner": owner, "path": path, "path_depth": depth,
                     "path_truncated": depth > PATH_LIMIT})
    framing = {"heap_bytes": len(h), "heap_sha256": hashlib.sha256(h).hexdigest(),
               "entries": count, "end_offset": end, "max_depth": depth_max, "balanced": True}
    summary = {"definitions": definitions, "distinct_uids": len(first),
               "duplicate_uids": len(dups), "references": total, "resolved": resolved,
               "unresolved": total - resolved, "ambiguous": ambiguous}
    block = {"total_references": total, "offset": offset, "limit": limit,
             "returned": len(rows),
             "next_offset": offset + len(rows) if offset + len(rows) < total else None,
             "path_limit": PATH_LIMIT, "references": rows}
    return framing, summary, block


def refs(raw, heap, offset, limit):
    """The `heap_refs` object of a successful read; raises `rsrcread.Refusal` for a refused file."""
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
        "references": page,
    }


def read_heap_refs(command, path, heap, expect_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-heap-refs` on the file `path`; see the check order of the spec."""
    result = new_refs_result(command, path)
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
        result["heap_refs"] = refs(data, heap, offset, limit)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "heap uid references listed as computed; see limits"
    return result, EXIT_OK
