"""`lvagent read-heap-tree`: a read-only tag tree of the diagram or front-panel heap of a VI.

Contract: docs/product/cli.md (reading slice 9). Spec: docs/research/0270-reading-slice9-spec.md.
Read-only and stdlib only: the file is read once into memory, nothing is written, no pylavi,
pylabview or inspect_vi. The selected heap block (`BDHb` or `FPHb`) is decompressed, every
entry is framed (offset, scope, tag id, attributes, raw body bytes) and the open/close
structure is checked. Names are labels from `heapnames.py` (pylabview 5f20e23d), not verified
LabVIEW names; no body or attribute is interpreted and no LabVIEW behaviour is claimed.
`read_heap_tree` returns `(result, exit_code)` and never raises for a refusal.
"""
import hashlib
import os
import stat
import struct
import zlib

from lvagent import family, heapnames, rsrcread, xmlread

EXIT_OK = xmlread.EXIT_OK
MAX_SIZE = rsrcread.MAX_SIZE
MAX_HEAP = 16 * 1024 * 1024
MAX_ENTRIES = 2000000
DEFAULT_LIMIT = 200
MAX_LIMIT = 1000
VALUE_LIMIT = 128
PREVIEW_LENGTH = 40
HEAPS = ("BDHb", "FPHb")
SCOPES = ("open", "leaf", "close")
OFFSET_CONVENTION = ("decimal positions in the decompressed heap including its 4-byte length "
                     "prefix; first entry at 4")
NAMES_NOTE = ("labels as defined in the pinned source; unnamed tags keep a numeric id and name "
              "null; not verified LabVIEW names")
CLASS_ATTRIBUTE = -2


class Stop(Exception):
    """A heap that cannot be framed; `offset` is the heap offset of the failing entry."""

    def __init__(self, reason, text, offset):
        super().__init__(text)
        self.reason, self.text, self.offset = reason, text, offset


def _u124(h, p, n, start):
    """LVmisc.readVariableSizeFieldU124: `(value, next offset)`."""
    if p + 1 > n:
        raise Stop("heap-truncated", "a variable-size field runs past the end", start)
    b = h[p]
    size = 2 if b == 255 else 4 if b == 254 else 0
    if p + 1 + size > n:
        raise Stop("heap-truncated", "a variable-size field runs past the end", start)
    if size:
        return int.from_bytes(h[p + 1:p + 1 + size], "big"), p + 1 + size
    return b, p + 1


def _s124(h, p, n, start):
    """LVmisc.readVariableSizeFieldS124: -128 is followed by an int16, -127 by an int32."""
    if p + 1 > n:
        raise Stop("heap-truncated", "an attribute id runs past the end", start)
    b = h[p]
    b = b - 256 if b > 127 else b
    size = 2 if b == -128 else 4 if b == -127 else 0
    if p + 1 + size > n:
        raise Stop("heap-truncated", "an attribute id runs past the end", start)
    if size:
        return int.from_bytes(h[p + 1:p + 1 + size], "big", signed=True), p + 1 + size
    return b, p + 1


def _s24(h, p, n, start):
    """LVmisc.readVariableSizeFieldS24: an int16, or -0x8000 followed by an int32."""
    if p + 2 > n:
        raise Stop("heap-truncated", "an attribute value runs past the end", start)
    v = int.from_bytes(h[p:p + 2], "big", signed=True)
    if v != -0x8000:
        return v, p + 2
    if p + 6 > n:
        raise Stop("heap-truncated", "an attribute value runs past the end", start)
    return int.from_bytes(h[p + 2:p + 6], "big", signed=True), p + 6


def _body(h, offset, length):
    if length > VALUE_LIMIT:
        raw = h[offset:offset + length]
        return {"offset": offset, "length": length, "hex": None,
                "preview_hex": raw[:PREVIEW_LENGTH].hex(), "sha256": hashlib.sha256(raw).hexdigest()}
    return {"offset": offset, "length": length, "hex": h[offset:offset + length].hex()}


def _attributes(tag, pairs):
    out = []
    for attr_id, value in pairs:
        out.append({"id": attr_id, "value": value,
                    "name": heapnames.ATTRIBUTE_NAMES.get(attr_id),
                    "value_name": (heapnames.class_name(tag, value)
                                   if attr_id == CLASS_ATTRIBUTE else None)})
    return out


def walk(h, cap=None):
    """Generator over the entries of the decompressed heap `h`, one tuple per entry.

    Yields `(index, offset, end, depth, scope, tag, tag_form, name, size_spec, attributes,
    body)` with `scope` one of `SCOPES`, `attributes` a tuple of `(id, value)` pairs and `body`
    the raw body bytes (`None` for size specification 0 and 7). Raises `Stop` at the first
    failing entry and, once every entry is yielded, when the open entries are not all closed.
    With `cap`, reaching entry number `cap + 1` raises `compare-entry-limit` instead of the
    slice 9 `heap-entry-limit` bound; memory is O(depth).
    """
    n = len(h)
    if int.from_bytes(h[:4], "big") != n - 4:
        raise Stop("heap-length-prefix",
                   f"inner length prefix {int.from_bytes(h[:4], 'big')} is not heap bytes - 4 "
                   f"({n - 4})", 0)
    p, count = 4, 0
    stack = []  # (tag, name, class context before the entry, offset)
    context = heapnames.DEFAULT_CONTEXT
    tag_name = heapnames.tag_name
    while p < n:
        if cap is not None and count == cap:
            raise Stop("compare-entry-limit", f"more than {cap} entries", p)
        if count == MAX_ENTRIES:
            raise Stop("heap-entry-limit", f"more than {MAX_ENTRIES} entries", p)
        start = p
        if p + 2 > n:
            raise Stop("heap-truncated", "an entry header runs past the end", start)
        word = (h[p] << 8) | h[p + 1]
        p += 2
        size_spec, has_attrs, scope, raw_tag = word >> 13, (word >> 12) & 1, (word >> 10) & 3, word & 1023
        if raw_tag == 1023:
            if p + 4 > n:
                raise Stop("heap-truncated", "an extended tag id runs past the end", start)
            tag = int.from_bytes(h[p:p + 4], "big", signed=True)
            p += 4
        else:
            tag = raw_tag - 31
        if scope == 3:
            raise Stop("heap-reserved-scope", "header scope bits are 3 (reserved)", start)
        if size_spec == 5:
            raise Stop("heap-sizespec-5", "header size specification is 5", start)
        pairs = ()
        if has_attrs:
            c, p = _u124(h, p, n, start)
            if c > (n - p) // 3:
                raise Stop("heap-truncated", f"attribute count {c} does not fit the remaining "
                           f"{n - p} bytes", start)
            pairs = []
            for _ in range(c):
                attr_id, p = _s124(h, p, n, start)
                value, p = _s24(h, p, n, start)
                pairs.append((attr_id, value))
            pairs = tuple(pairs)
        if size_spec == 6:
            length, p = _u124(h, p, n, start)
        else:
            length = size_spec if 1 <= size_spec <= 4 else 0
        body_offset = p
        if p + length > n:
            raise Stop("heap-truncated", f"a body of {length} bytes runs past the end", start)
        p += length
        if scope == 2:
            if not stack:
                raise Stop("heap-unbalanced", f"close of tag {tag} with no open entry", start)
            if stack[-1][0] != tag:
                raise Stop("heap-unbalanced", f"close of tag {tag} does not match the open entry "
                           f"{stack[-1][3]} with tag {stack[-1][0]}", start)
            _, name, context, _ = stack.pop()
            depth = len(stack)
        else:
            depth = len(stack)
            name = tag_name(tag, context)
            if scope == 0:
                stack.append((tag, name, context, start))
                for attr_id, value in pairs:  # the last attribute -2 decides, as upstream's dict
                    if attr_id == CLASS_ATTRIBUTE:
                        context = heapnames.class_context(tag, value)
        yield (count, start, p, depth, SCOPES[scope], tag,
               "extended" if raw_tag == 1023 else "compact", name, size_spec, pairs,
               None if size_spec in (0, 7) else h[body_offset:p])
        count += 1
    if stack:
        tag, _, _, open_offset = stack[-1]
        raise Stop("heap-unbalanced", f"{len(stack)} open entries left at the end; the innermost "
                   f"is at offset {open_offset} with tag {tag}", n)


def frame(h, offset, limit):
    """One pass over the decompressed heap `h`: `(framing counters, entries of the window)`.

    Raises `Stop` at the first failing entry. Entry dictionaries are built only for the
    entries `offset <= index < offset + limit`; memory is O(window + depth).
    """
    count, depth_max, pair_count, extended, unnamed, end = 0, 0, 0, 0, 0, 4
    sizes = [0] * 8
    stop = offset + limit
    page = []
    for (index, start, end, depth, scope, tag, tag_form, name, size_spec, pairs,
         body) in walk(h):
        if depth > depth_max:
            depth_max = depth
        pair_count += len(pairs)
        if tag_form == "extended":
            extended += 1
        if name is None:
            unnamed += 1
        sizes[size_spec] += 1
        if offset <= index < stop:
            page.append({
                "index": index, "offset": start, "end": end, "depth": depth,
                "scope": scope, "tag": tag, "tag_form": tag_form,
                "name": name, "name_source": heapnames.SOURCE if name is not None else None,
                "size_spec": size_spec, "attributes": _attributes(tag, pairs),
                "inline_bool": False if size_spec == 0 else True if size_spec == 7 else None,
                "body": None if body is None else _body(h, end - len(body), len(body))})
        count = index + 1
    framing = {"entries": count, "end_offset": end, "max_depth": depth_max,
               "attribute_pairs": pair_count, "extended_tag_entries": extended,
               "size_spec_counts": {str(i): c for i, c in enumerate(sizes) if c},
               "balanced": True}
    return framing, unnamed, page


def decompress(payload, heap):
    """`(heap bytes, declared size)` of a block payload; raises `Stop` with a `heap-*` reason."""
    if len(payload) < 6:
        raise Stop("heap-decompression", f"{heap} payload of {len(payload)} bytes is under 6", None)
    declared = struct.unpack_from(">I", payload)[0]
    if declared < 4:
        raise Stop("heap-decompression", f"{heap} declared size {declared} is under 4", None)
    if declared > MAX_HEAP:
        raise Stop("heap-too-large",
                   f"{heap} declared size {declared} exceeds the {MAX_HEAP} byte bound", None)
    inflater = zlib.decompressobj()
    try:
        data = inflater.decompress(payload[4:], declared + 1)
    except zlib.error as exc:
        raise Stop("heap-decompression", f"{heap} zlib error: {exc}", None)
    if len(data) != declared:
        raise Stop("heap-decompression", f"{heap} decompressed size is not the declared {declared}",
                   None)
    if not inflater.eof:
        raise Stop("heap-decompression", f"{heap} zlib stream is incomplete", None)
    if inflater.unused_data or inflater.unconsumed_tail:
        raise Stop("heap-decompression", f"{heap} has bytes after the end of the zlib stream", None)
    return data, declared


def select_block(raw, blocks, heap):
    """`(block, payload)` of the one `heap` block; raises `rsrcread.Refusal` otherwise."""
    chosen = [b for b in blocks if b["type"] == heap]
    if not chosen:
        raise rsrcread.Refusal("heap-block-missing", f"no {heap} block in the file")
    if len(chosen) > 1:
        raise rsrcread.Refusal("heap-block-ambiguous", f"{len(chosen)} {heap} blocks in the file")
    block = chosen[0]
    return block, raw[block["offset"]:block["offset"] + block["length"]]


def framing_object(h, framing):
    """The `framing` object of a heap from the counters of one pass."""
    return {"heap_bytes": len(h), "heap_sha256": hashlib.sha256(h).hexdigest(),
            "entries": framing["entries"], "end_offset": framing["end_offset"],
            "max_depth": framing["max_depth"],
            "attribute_pairs": framing["attribute_pairs"],
            "extended_tag_entries": framing["extended_tag_entries"],
            "size_spec_counts": framing["size_spec_counts"],
            "balanced": framing["balanced"], "offset_convention": OFFSET_CONVENTION}


def tree(raw, heap, offset, limit):
    """The `heap` object of a successful read; raises `rsrcread.Refusal` for a refused file."""
    _, blocks = rsrcread.parse(raw)
    block, payload = select_block(raw, blocks, heap)
    try:
        h, declared = decompress(payload, heap)
        framing, unnamed, page = frame(h, offset, limit)
    except Stop as stop:
        where = f" (entry_offset {stop.offset})" if stop.offset is not None else ""
        raise rsrcread.Refusal(stop.reason, f"{heap}: {stop.text}{where}")
    total = framing["entries"]
    return {
        "selected": heap,
        "block": {k: block[k] for k in ("type", "id", "offset", "length")},
        "save_versions": rsrcread.save_versions(raw, blocks),
        "compression": {"algorithm": "zlib", "declared_size": declared,
                        "compressed_length": block["length"] - 4},
        "framing": framing_object(h, framing),
        "names": {"source": heapnames.SOURCE, "source_file": heapnames.SOURCE_FILE,
                  "source_sha256": heapnames.SOURCE_SHA256, "unnamed_entries": unnamed,
                  "note": NAMES_NOTE},
        "entries": {"total_entries": total, "offset": offset, "limit": limit,
                    "returned": len(page),
                    "next_offset": offset + len(page) if offset + len(page) < total else None,
                    "value_limit": VALUE_LIMIT, "preview_length": PREVIEW_LENGTH,
                    "entries": page},
    }


def read_heap_tree(command, path, heap, expect_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-heap-tree` on the file `path`; see the check order of the spec."""
    result = xmlread.new_result(command, path, heap=True)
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
        result["heap"] = tree(data, heap, offset, limit)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "heap tag tree framed as stored; see limits"
    return result, EXIT_OK
