"""`lvagent read-link-entries`: the entries of the linker blocks LIvi, LIfp and LIbd, as bytes.

Contract: docs/product/cli.md (reading slice 14). Spec: docs/research/0290-reading-slice14-spec.md.
Read-only and stdlib only: the file is read once into memory, nothing is written, no pylavi,
pylabview or inspect_vi. A byte scan finds the entry markers of each linker block (an ident, a
u32 `n`) and the `PTH0` paths inside each entry. The entry framing is a corpus regularity, not a
documented format: nothing is said about what an ident, a number or a path means.
`read_link_entries` returns `(result, exit_code)` and never raises for a refusal; `decode_block`
is pure over the block payload.
"""
import hashlib
import os
import re
import stat
import struct

from lvagent import family, linknames, rsrcread, xmlread

EXIT_OK = xmlread.EXIT_OK
MAX_SIZE = rsrcread.MAX_SIZE
DEFAULT_LIMIT = rsrcread.DEFAULT_LIMIT
MAX_LIMIT = rsrcread.MAX_LIMIT
BLOCKS = ("LIvi", "LIfp", "LIbd")
HEADER_SIZE = 10
# Saves below this major version put the VI's name between the header ident and the count.
NAMED_HEADER_BELOW = 14
MAX_PATHS_PER_ENTRY = 8
MAX_COMPONENTS = 16
PATH_TYPES = {0: "absolute", 1: "relative", 2: "not-a-path", 3: "unc"}

LIMITS = (
    "No LabVIEW was run. The entries are the stored linker records of the LIvi, LIfp and LIbd "
    "blocks, found by a byte scan: an ident, a number and a stored path, as bytes. A path is not "
    "a resolved file, a dependency, a class or library membership, a typedef or a behaviour. An "
    "ident_label is the class name that the parser pylabview gives the stored ident in its "
    "newLinkObject function: a label of that parser, not a LabVIEW name, dependency, sub-VI call "
    "or typedef claim. The meaning of idents and of the bytes between them is not decoded, and "
    "the list is not known to be complete.")
NOTES = [
    "idents are 4 bytes as stored",
    "n is a u32 as stored, not a string count",
    "a path is the stored PTH0 bytes, not a resolved file",
    "bytes between n and the path are not decoded",
    "ident_label is pylabview's class name for (header_ident, ident), null if it has none",
]
LABEL_SOURCE = {
    "source": linknames.SOURCE,
    "source_file": linknames.SOURCE_FILE,
    "source_function": linknames.SOURCE_FUNCTION,
    "source_lines": linknames.SOURCE_LINES,
    "source_sha256": linknames.SOURCE_SHA256,
    "source_commit": linknames.SOURCE_COMMIT,
    "note": "labels are pylabview class names (LinkObj + name) for (header_ident, ident), not "
            "LabVIEW names and not a dependency, sub-VI call or typedef claim; null: "
            "newLinkObject has no class for the pair",
}
_HEADER_IDENT = re.compile(rb"[A-Za-z0-9]{4}\Z")
# `.` would not match n = 10 (the newline byte) without re.DOTALL: use an explicit byte class.
_MARKER = re.compile(rb"\x00\x02[A-Za-z0-9]{4}\x00\x00\x00[\x00-\xff]")


def new_link_result(command, path=None):
    """The 17-field result of `read-link-entries` with the linker-entries limits text."""
    result = xmlread.new_result(command, path, linkinfo=True)
    result["limits"] = LIMITS
    return result


def _path_at(span, i):
    """Decode the `PTH0` candidate at `span[i:]`: `(type, components, size)`, None if invalid.

    `type` is None for the empty path (byte_count 0).
    """
    if i + 8 > len(span):
        return None
    byte_count = struct.unpack_from(">I", span, i + 4)[0]
    if byte_count == 0:
        return None, [], 8
    end = i + 8 + byte_count
    if byte_count < 4 or end > len(span):
        return None
    ptype, count = struct.unpack_from(">HH", span, i + 8)
    if ptype > 3 or count > MAX_COMPONENTS:
        return None
    if ptype == 2 and (count != 0 or byte_count != 4):
        return None
    pos, parts = i + 12, []
    for _ in range(count):
        if pos >= end:
            return None
        length = span[pos]
        if pos + 1 + length > end:
            return None
        try:
            parts.append(span[pos + 1:pos + 1 + length].decode("utf-8"))
        except UnicodeDecodeError:
            return None
        pos += 1 + length
    if pos != end:
        return None
    return ptype, parts, 8 + byte_count

def _scan_paths(span, base):
    """`(paths, unparsed, other)` of one entry span; `base` is the span's payload offset.

    `paths` is a list of `(payload offset of the tag, type or None, components)`.
    """
    paths, unparsed = [], 0
    pos = span.find(b"PTH0")
    while pos != -1:
        got = _path_at(span, pos)
        if got is None:
            unparsed += 1
            pos = span.find(b"PTH0", pos + 4)
        else:
            paths.append((base + pos, got[0], got[1]))
            pos = span.find(b"PTH0", pos + got[2])
    other = span.count(b"PTH1") + span.count(b"PTH2")
    return paths, unparsed, other


def _named_count_offset(payload):
    """Offset of the u32 count below `NAMED_HEADER_BELOW`: after the name, padding and u16 `N`."""
    at = 7 + payload[6]
    at += at & 1
    if at + 6 > len(payload):
        raise rsrcread.Refusal("linkinfo-header", "the name runs past the end of the block")
    extra = struct.unpack_from(">H", payload, at)[0]
    if extra:
        raise rsrcread.Refusal("linkinfo-header",
                               f"u16 {extra} before the count; only 0 is read")
    return at + 2


def _save_major(raw, blocks):
    """Major save version of the first LVSR declaration, None without one."""
    for d in rsrcread.save_versions(raw, blocks)["declarations"]:
        if d["source"] == "LVSR":
            return int(d["decoded"].split(".")[0])
    return None


def decode_block(payload, major=None):
    """`(header_ident, header_count, entries, unparsed, other)` of one linker block payload.

    `major` is the save version that chooses the header layout. `entries` is a list of
    `(offset, length, ident, n, paths)`; raises `rsrcread.Refusal` with `linkinfo-header` or
    `linkinfo-count-mismatch`.
    """
    if len(payload) < HEADER_SIZE:
        raise rsrcread.Refusal("linkinfo-header",
                               f"block of {len(payload)} bytes is shorter than {HEADER_SIZE}")
    first, ident = struct.unpack_from(">H4s", payload)
    if first != 1:
        raise rsrcread.Refusal("linkinfo-header", f"first u16 is {first}, not 1")
    if not _HEADER_IDENT.match(ident):
        raise rsrcread.Refusal("linkinfo-header", "header ident is not 4 characters of [A-Za-z0-9]")
    named = major is not None and major < NAMED_HEADER_BELOW
    at = _named_count_offset(payload) if named else 6
    count = struct.unpack_from(">I", payload, at)[0]
    marks = [m.start() for m in _MARKER.finditer(payload, at + 4)]
    if len(marks) != count:
        raise rsrcread.Refusal("linkinfo-count-mismatch",
                               f"{len(marks)} entry markers, header count {count}")
    entries, unparsed, other = [], 0, 0
    for k, start in enumerate(marks):
        stop = marks[k + 1] if k + 1 < len(marks) else len(payload)
        paths, bad, extra = _scan_paths(payload[start:stop], start)
        unparsed += bad
        other += extra
        entries.append((start, stop - start, payload[start + 2:start + 6].decode("ascii"),
                        int.from_bytes(payload[start + 6:start + 10], "big"), paths))
    return ident.decode("ascii"), count, entries, unparsed, other


def _path_row(path):
    offset, ptype, parts = path
    return {"offset": offset, "format": "PTH0", "type": ptype,
            "type_name": "empty" if ptype is None else PATH_TYPES[ptype], "components": parts}


def _row(block, block_id, header_ident, index, entry):
    offset, length, ident, n, paths = entry
    return {"block": block, "block_id": block_id, "entry": index, "offset": offset,
            "length": length, "ident": ident, "ident_label": linknames.label(header_ident, ident),
            "n": n, "paths_total": len(paths),
            "paths": [_path_row(p) for p in paths[:MAX_PATHS_PER_ENTRY]]}


def link_entries(raw, blocks, offset, limit):
    """The `link_entries` object of the RSRC bytes `raw` with the block table `blocks`."""
    summaries, decoded = [], []
    major = _save_major(raw, blocks)
    for b in blocks:
        if b["type"] not in BLOCKS:
            continue
        ident, count, entries, unparsed, other = decode_block(
            raw[b["offset"]:b["offset"] + b["length"]], major)
        paths = sum(len(e[4]) for e in entries)
        empty = sum(1 for e in entries for p in e[4] if p[1] is None)
        summaries.append({"block": b["type"], "block_id": b["id"], "offset": b["offset"],
                          "length": b["length"], "header_ident": ident, "header_count": count,
                          "entries_found": len(entries), "paths": paths, "empty_paths": empty,
                          "unparsed_paths": unparsed, "other_path_formats": other})
        decoded.append((b, ident, entries))
    total = sum(len(e) for _, _, e in decoded)
    rows, skip = [], offset
    for b, header, entries in decoded:
        if len(rows) >= limit:
            break
        if skip >= len(entries):
            skip -= len(entries)
            continue
        for index in range(skip, min(len(entries), skip + limit - len(rows))):
            rows.append(_row(b["type"], b["id"], header, index, entries[index]))
        skip = 0
    present = {b["type"] for b in blocks}
    unlabelled = sum(1 for _, header, entries in decoded for e in entries
                     if linknames.label(header, e[2]) is None)
    return {
        "blocks": summaries,
        "absent_blocks": [t for t in BLOCKS if t not in present],
        "entries": {
            "total_entries": total,
            "offset": offset,
            "limit": limit,
            "returned": len(rows),
            "next_offset": offset + len(rows) if offset + len(rows) < total else None,
            "max_paths_per_entry": MAX_PATHS_PER_ENTRY,
            "max_components": MAX_COMPONENTS,
            "rows": rows,
        },
        "notes": list(NOTES),
        "label_source": dict(LABEL_SOURCE),
        "unlabelled_entries": unlabelled,
    }


def read_link_entries(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-link-entries` on the file `path`; see the check order of the spec."""
    result = new_link_result(command, path)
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
        result["link_entries"] = link_entries(data, blocks, offset, limit)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "linker entries listed as stored; see notes"
    return result, EXIT_OK
