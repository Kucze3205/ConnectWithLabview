"""`lvagent read-rsrc-inventory`: a read-only inventory of the binary RSRC container of a VI.

Contract: docs/product/cli.md (reading slice 5). Spec: docs/research/0259-reading-slice5-spec.md.
Read-only and stdlib only: the file is read once into memory, nothing is written, no pylavi,
pylabview or inspect_vi. The tool lists container fields, blocks with their checksums, every
declared save version (LVSR and vers, none chosen) and clear-text strings found by a byte scan.
No heap, diagram or type is decoded and no LabVIEW behaviour is claimed.
`read_rsrc_inventory` returns `(result, exit_code)` and never raises for a refusal.
"""
import hashlib
import os
import stat
import struct

from lvagent import family, xmloutline, xmlread

EXIT_OK = xmlread.EXIT_OK
MAX_SIZE = 16 * 1024 * 1024
MAX_BLOCKS = 1024
MIN_STRING = 4
VALUE_LIMIT = xmloutline.VALUE_LIMIT
PREVIEW_LENGTH = xmloutline.PREVIEW_LENGTH
DEFAULT_LIMIT = xmloutline.DEFAULT_LIMIT
MAX_LIMIT = xmloutline.MAX_LIMIT
PASCAL_BLOCKS = ("LIvi", "LIbd", "LIfp", "LIBN", "TITL")
VERSION_BLOCKS = ("LVSR", "vers")
_NOT_PRINTABLE = bytes(0 if 0x20 <= x <= 0x7E else 1 for x in range(256))
_CONTROL = bytes(1 if x < 0x20 or x == 0x7F else 0 for x in range(256))
_HIGH = bytes(1 if x >= 0x80 else 0 for x in range(256))
VERSION_NOTE = ("declarations as stored in the file; LVSR and vers may differ and neither is "
                "verified as the version LabVIEW saved with")


class Refusal(Exception):
    def __init__(self, reason, message):
        super().__init__(message)
        self.reason, self.message = reason, message


def parse(raw):
    """`(container, blocks)` of the RSRC bytes `raw`; raises `Refusal` with an `rsrc-*` reason."""
    n = len(raw)
    if n < 32:
        raise Refusal("rsrc-truncated", f"{n} bytes: fewer than the 32-byte header")
    sig, chk, fmt, ftype, creator, meta, msize, start, size = struct.unpack_from(">4s2sH4s4sIIII", raw)
    if sig != b"RSRC" or chk != b"\r\n":
        raise Refusal("rsrc-bad-magic", "bytes 0-5 are not RSRC 0D 0A")
    if fmt != 3:
        raise Refusal("rsrc-unknown-version", f"container format version {fmt} is not 3")
    if start != 32:
        raise Refusal("rsrc-bounds", f"data offset {start} is not 32")
    if start + size != meta:
        raise Refusal("rsrc-bounds", "data offset + data size is not the metadata offset")
    if size % 4:
        raise Refusal("rsrc-bounds", "data size is not a multiple of 4")
    if meta + msize > n:
        raise Refusal("rsrc-bounds", "metadata section ends after the end of the file")
    if msize < 68:
        raise Refusal("rsrc-bounds", f"metadata size {msize} is below 68")
    if raw[meta:meta + 32] != raw[:32]:
        raise Refusal("rsrc-bounds", "the 32 bytes at the metadata offset differ from the header")
    _, _, fhs, mhs, names_off = struct.unpack_from(">5I", raw, meta + 32)
    base = meta + 52
    count = struct.unpack_from(">I", raw, base)[0] + 1
    if fhs != 32 or mhs != 52:
        raise Refusal("rsrc-table", "metadata header sizes are not 32 and 52")
    if names_off > msize:
        raise Refusal("rsrc-table", "names offset is beyond the metadata section")
    if count > (msize - 56) // 12:
        raise Refusal("rsrc-table", f"type count {count} does not fit the metadata section")
    list_end = base + 4 + count * 12
    types, last = [], 0
    for i in range(count):
        t, minus1, off = struct.unpack_from(">4sII", raw, base + 4 + i * 12)
        if i and off <= last:
            raise Refusal("rsrc-table", "type table offsets are not strictly increasing")
        last = off
        table, entries = base + off, minus1 + 1
        if table < list_end or table + entries * 20 > meta + msize:
            raise Refusal("rsrc-table", "a resource table lies outside the metadata section")
        types.append((t.decode("latin-1"), table, entries))
    total = sum(entries for _, _, entries in types)
    if total > MAX_BLOCKS:
        raise Refusal("rsrc-block-limit", f"{total} blocks exceed {MAX_BLOCKS}")
    spans = []
    for t, table, entries in types:
        for e in range(entries):
            rid, _, _, rel, _ = struct.unpack_from(">IIIII", raw, table + e * 20)
            loc = start + rel
            if loc + 4 > meta:
                raise Refusal("rsrc-block-range", "a block length word lies outside the data section")
            length = struct.unpack_from(">I", raw, loc)[0]
            if loc + 4 + length > meta:
                raise Refusal("rsrc-block-range", "a block payload ends after the data section")
            spans.append((loc, loc + 4 + length, t, rid, length))
    end = 0
    for loc, stop, *_ in sorted(spans):
        if loc < end:
            raise Refusal("rsrc-block-overlap",
                          "two table entries share or overlap bytes of the data section")
        end = stop
    blocks = [{"type": t, "id": rid, "offset": loc + 4, "length": length,
               "sha256": hashlib.sha256(raw[loc + 4:stop]).hexdigest()}
              for loc, stop, t, rid, length in spans]
    container = {"file_type": ftype.decode("latin-1"), "creator": creator.decode("latin-1"),
                 "format_version": fmt, "data_offset": start, "data_size": size,
                 "metadata_offset": meta, "metadata_size": msize,
                 "trailing_bytes": n - meta - msize, "type_count": count,
                 "block_count": len(blocks)}
    return container, blocks


def decode_version(v):
    """`MAJOR.MINOR.PATCH` + phase letter + build, from the nibble layout of pylavi's `Version`."""
    major = (v >> 28 & 15) * 10 + (v >> 24 & 15)
    phase = v >> 13 & 7
    letter = "?dabf"[phase] if 1 <= phase <= 4 else "{%d}" % phase
    build = (v >> 12 & 1) * 1000 + (v >> 8 & 15) * 100 + (v >> 4 & 15) * 10 + (v & 15)
    return f"{major}.{v >> 20 & 15}.{v >> 16 & 15}{letter}{build}"


def save_versions(raw, blocks):
    declarations = []
    for b in blocks:
        if b["type"] in VERSION_BLOCKS and b["length"] >= 4:
            value = struct.unpack_from(">I", raw, b["offset"])[0]
            declarations.append({"source": b["type"], "id": b["id"], "offset": b["offset"],
                                 "raw_hex": f"{value:08x}", "decoded": decode_version(value)})
    return {"declarations": declarations,
            "distinct_raw_hex": sorted({d["raw_hex"] for d in declarations}),
            "note": VERSION_NOTE}


def _next_flag(flags, start, size):
    """Index of the first byte `1` in `flags` at or after `start`, or `size` when there is none."""
    found = flags.find(b"\x01", start)
    return size if found < 0 else found


def pascal_spans(payload):
    """Rule `pascal-scan`: `(index of the first text byte, length)` in increasing order.

    Linear: the next byte outside `0x20..0x7E` is found once and reused while the scan moves on.
    """
    size = len(payload)
    flags = payload.translate(_NOT_PRINTABLE)
    bad, i = -1, 0
    while i < size:
        n = payload[i]
        if n >= MIN_STRING and i + 1 + n <= size:
            if bad < i + 1:
                bad = _next_flag(flags, i + 1, size)
            if bad >= i + 1 + n:
                yield i + 1, n
                i += 1 + n
                continue
        i += 1


def pascal_scan(payload):
    """Rule `pascal-scan`: `[(index of the first text byte, text)]`; see the spec's string rule."""
    return [(i, payload[i:i + n].decode("ascii")) for i, n in pascal_spans(payload)]


def non_ascii_candidates(payload):
    """Offsets a scan with another encoding might read: length byte, printable or high bytes."""
    count, size = 0, len(payload)
    control = payload.translate(_CONTROL)
    high = payload.translate(_HIGH)
    no_control = no_high = -1
    for i in range(size):
        n = payload[i]
        if n < MIN_STRING or i + 1 + n > size:
            continue
        if no_control < i + 1:
            no_control = _next_flag(control, i + 1, size)
        if no_control < i + 1 + n:
            continue
        if no_high < i + 1:
            no_high = _next_flag(high, i + 1, size)
        if no_high < i + 1 + n:
            count += 1
    return count


def u32_text(payload):
    """Rule `u32-text`: the text of a `STRG` payload, or None when the length does not fit."""
    if len(payload) < 4:
        return None
    d = struct.unpack_from(">I", payload)[0]
    if not 0 < d <= len(payload) - 4:
        return None
    try:
        return payload[4:4 + d].decode("utf-8")
    except UnicodeDecodeError:
        return None


def _entry(block, offset, length, rule, text):
    entry = {"block": block["type"], "id": block["id"], "offset": offset, "length": length,
             "rule": rule}
    if len(text) <= VALUE_LIMIT:
        entry["text"] = text
    else:
        entry.update({"text": None, "preview": text[:PREVIEW_LENGTH],
                      "utf8_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()})
    return entry


def scan_strings(raw, blocks, offset=0, limit=DEFAULT_LIMIT):
    """`(page, total, long_values, omitted)`: every string is counted, only the page is built.

    Strings are in table order and increasing offset; `page` holds entries `offset` to
    `offset + limit - 1` of that order.
    """
    page, total, long_values = [], 0, 0
    omitted = {"strg_unusable": 0, "non_ascii_candidates": 0}
    for b in blocks:
        payload = raw[b["offset"]:b["offset"] + b["length"]]
        if b["type"] in PASCAL_BLOCKS:
            for index, n in pascal_spans(payload):
                if n > VALUE_LIMIT:
                    long_values += 1
                if offset <= total < offset + limit:
                    page.append(_entry(b, b["offset"] + index, n, "pascal-scan",
                                       payload[index:index + n].decode("ascii")))
                total += 1
            omitted["non_ascii_candidates"] += non_ascii_candidates(payload)
        elif b["type"] == "STRG":
            text = u32_text(payload)
            if text is None:
                omitted["strg_unusable"] += 1
                continue
            if len(text) > VALUE_LIMIT:
                long_values += 1
            if offset <= total < offset + limit:
                page.append(_entry(b, b["offset"] + 4, len(text), "u32-text", text))
            total += 1
    return page, total, long_values, omitted


def inventory(raw, offset, limit):
    """The `rsrc` object of a successful read; raises `Refusal` for a refused container."""
    container, blocks = parse(raw)
    page, total, long_values, omitted = scan_strings(raw, blocks, offset, limit)
    return {
        "container": container,
        "save_versions": save_versions(raw, blocks),
        "blocks": blocks,
        "strings": {
            "total_entries": total,
            "offset": offset,
            "limit": limit,
            "returned": len(page),
            "next_offset": offset + len(page) if offset + len(page) < total else None,
            "value_limit": VALUE_LIMIT,
            "preview_length": PREVIEW_LENGTH,
            "long_values": long_values,
            "omitted": omitted,
            "entries": page,
        },
    }


def read_rsrc_inventory(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-rsrc-inventory` on the file `path`; see the check order of the spec."""
    result = xmlread.new_result(command, path, rsrc=True)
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
        result["rsrc"] = inventory(data, offset, limit)
    except Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "container inventory listed as stored; see limits"
    return result, EXIT_OK
