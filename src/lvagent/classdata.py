"""`read-class-private-data`: the fields of the private data of a `.lvclass` (reader slice 32).

Contract: docs/product/cli.md, reading slice 32; byte rule:
docs/research/0331-reading-slice32-measurements.md. The file is opened for reading only and the
control file stored in the property is decoded in memory, never written.
"""
import base64
import hashlib
import os
import stat
import string

from lvagent import family, heapread, heapvalues, rsrcread, typelist, typenames, xmlread

PROPERTY = "NI.LVClass.FlattenedPrivateDataCTL"
CLUSTER_LABEL = b"Cluster of class private data"
MAX_SIZE = rsrcread.MAX_SIZE
MAX_TEXT = 4 * 1024 * 1024  # characters of the property text
DEFAULT_LIMIT = MAX_LIMIT = 200
MAX_DEPTH = 8
MAX_ROWS = 2000
# refnum kinds whose payload names at most one referenced type in the measured layout
TARGET_KINDS = (1, 8, 17, 18, 25, 32)
ALPHABET = "".join(map(chr, range(0x21, 0x61)))  # the character of value 0 to 63
TO_BASE64 = str.maketrans(ALPHABET, string.ascii_uppercase + string.ascii_lowercase
                          + string.digits + "+/")
HEADER = bytes.fromhex("00000002" "0005000500" "000c00400001ffffffff0000" "00010001")
INNER_OFFSET = 4 + len(HEADER) + 4
KEYS = ("present", "locator", "text_length", "text_utf8_sha256", "container", "save_versions",
        "vctp", "field_count", "fields", "named_types", "refnum_classes")
LIMITS = (
    "No LabVIEW was run. The fields are the members of the cluster that TypeID 1 names in the "
    "type list of the control file stored in the property NI.LVClass.FlattenedPrivateDataCTL, "
    "decoded by a byte rule measured on files of save version 20.0; names are stored labels, not "
    "what LabVIEW displays. A refnum of kind 1, 8, 17, 18, 25 or 32 has its referenced type as a "
    "child. Default values, fields of parent classes, element types other than of arrays and "
    "clusters, the referenced type of other refnum kinds and the control's appearance are not read. "
    "LVVersion is a declaration, not save-version authority.")


def new_class_result(command, path=None):
    result = xmlread.new_result(command, path)
    result["limits"] = LIMITS
    result["private_data"] = None
    return result


def decode(text):
    """The bytes of the property text; raises `rsrcread.Refusal`."""
    rest = len(text) % 4
    if (text.strip(ALPHABET) or rest == 1
            or rest and (ord(text[-1]) - 0x21) & (0x0F if rest == 2 else 0x03)):
        raise rsrcread.Refusal("private-data-encoding",
                               "a character outside 0x21-0x60, one character over a group of "
                               "four, or non-zero unused bits")
    return base64.b64decode(text.translate(TO_BASE64) + "=" * (-len(text) % 4))


def inner_file(blob):
    """The control file in the flattened variant `blob`; raises `rsrcread.Refusal`."""
    length = int.from_bytes(blob[INNER_OFFSET - 4:INNER_OFFSET], "big")
    if (len(blob) < INNER_OFFSET + 4 or blob[4:4 + len(HEADER)] != HEADER
            or len(blob) != INNER_OFFSET + length + 4 or blob[-4:] != bytes(4)):
        raise rsrcread.Refusal("private-data-layout",
                               "the decoded bytes are not the measured variant of a U8 array")
    return blob[INNER_OFFSET:-4]


def _target(payload, index):
    """The referenced type `[flat index]` or `[]` of the refnum payload of descriptor `index`:
    `[u16 kind][u2p2 count][count u2p2]`; None when the layout does not fit."""
    try:
        count, pos = typelist._u2p2(payload, 2, "refnum count")
        if count != 1:
            return [] if count == 0 else None
        child = typelist._u2p2(payload, 2 + pos, "refnum type")[0]
    except typelist.Malformed:
        return None
    return [child] if child < index else None


def _describe(parsed, index):
    """What a row takes from the VCTP descriptor `index`, and the indexes of its children (None
    when it is no cluster, array or followed refnum); raises `typelist.Malformed`."""
    code, _flags, payload = heapvalues._descriptor(parsed, index)
    parts = dims = kind = children = None
    if code == typelist.TYPEDEF:
        header, inner, reason = heapvalues._typedef(payload)
        if reason is None:
            parts, code, payload = header["name"], inner, heapvalues._nested_payload(payload)
    if code == 0x70 and len(payload) >= 2:
        kind = int.from_bytes(payload[:2], "big")
        if kind in TARGET_KINDS:
            children = _target(payload, index)
    elif code == 0x50:
        count, pos = typelist._u2p2(payload, 0, "cluster count")
        children = []
        for _ in range(count):
            child, size = typelist._u2p2(payload, pos, "cluster member")
            children.append(child)
            pos += size
    elif code == 0x40:
        dims = typelist._u16(payload, 0)
        children = [typelist._u2p2(payload, 2 + 4 * dims, "array element")[0]]
    if children and max(children) >= parsed.flat_count:
        raise typelist.Malformed(f"descriptor {index}: child index {max(children)} is not under "
                                 f"the flat count {parsed.flat_count}")
    label = parsed.label(index)
    return {"name": (None if label is None or label is typelist.UNREAD
                     else heapvalues._text_item(label)),
            "code": code, "parts": parts, "dims": dims, "kind": kind, "children": children}


def _walk(parsed, fields):
    """`(depth, position, flat index, description)` of every member of `fields`, preorder."""
    memo, found = {}, []

    def visit(children, depth):
        for position, index in enumerate(children):
            if len(found) == MAX_ROWS:
                raise rsrcread.Refusal("private-data-too-many-rows",
                                       f"the walk of the private data has over {MAX_ROWS} rows")
            if index not in memo:
                memo[index] = _describe(parsed, index)
            item = memo[index]
            found.append((depth, position, index, item))
            if item["children"] is not None and depth < MAX_DEPTH:
                visit(item["children"], depth + 1)

    visit(fields, 0)
    return found


def _rows(page):
    rows, bytes_left = [], heapvalues.NAMED_PAGE_BYTES
    for depth, position, index, item in page:
        parts = item["parts"]
        size = sum(part["length"] for part in parts or ())
        shown = None
        if parts is not None and size <= bytes_left:
            shown, bytes_left = parts, bytes_left - size
        children = item["children"]
        rows.append({"depth": depth, "position": position, "name": item["name"],
                     "flat_index": index, "type_code": item["code"],
                     "type_label": typenames.label(item["code"]), "typedef": parts is not None,
                     "dims": item["dims"], "refnum_kind": item["kind"],
                     "child_count": None if children is None else len(children),
                     "typedef_name": shown})
    return rows


def _control(inner, offset, limit):
    """The keys of `private_data` that come from the control file; raises `rsrcread.Refusal`."""
    _, blocks = rsrcread.parse(inner)
    versions = rsrcread.save_versions(inner, blocks)
    _, vctp_payload = heapread.select_block(inner, blocks, "VCTP")
    _, dthp_payload = heapread.select_block(inner, blocks, "DTHP")
    try:
        data, _declared = heapread.decompress(vctp_payload, "VCTP")
    except heapread.Stop as stop:
        raise rsrcread.Refusal(stop.reason, stop.text)
    try:
        parsed = typelist.parse_vctp(data)
        count, shift, _trailing = typelist.parse_dthp(dthp_payload)
        flat = typelist.resolve_typeid(1, count, shift, parsed.top)["flat_index"]
        if (flat is None or heapvalues._descriptor(parsed, flat)[0] != 0x50
                or parsed.label(flat) != CLUSTER_LABEL):
            raise rsrcread.Refusal("private-data-cluster-missing",
                                   "TypeID 1 does not name a cluster labelled "
                                   f"{CLUSTER_LABEL.decode()!r}")
        fields = _describe(parsed, flat)["children"]
        found = _walk(parsed, fields)
        rows = _rows(found[offset:offset + limit])
        flats = [row["flat_index"] for row in rows]
        named = heapvalues.named_types(parsed, flats)
        classes = heapvalues._class_table(parsed, flats)
    except typelist.Malformed as exc:
        raise rsrcread.Refusal("type-list-malformed", str(exc))
    end = offset + len(rows)
    return {
        "save_versions": versions,
        "vctp": {"length": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                 "flat_count": parsed.flat_count, "typeid": 1, "flat_index": flat},
        "field_count": len(fields),
        "fields": {"total": len(found), "offset": offset, "limit": limit, "returned": len(rows),
                   "next_offset": end if end < len(found) else None, "rows": rows},
        "named_types": named,
        "refnum_classes": classes,
    }


def stored_control(root):
    """`(position, text, blob, control file)` of the property under the XML `root`, None without
    one; raises `rsrcread.Refusal`."""
    found = [(n, node) for n, node in enumerate(root.findall("Property"), 1)
             if node.get("Name") == PROPERTY]
    if not found:
        return None
    if len(found) > 1:
        raise rsrcread.Refusal("private-data-ambiguous", f"{len(found)} {PROPERTY} properties")
    n, node = found[0]
    if node.get("Type") != "Bin":
        raise rsrcread.Refusal("private-data-not-bin", f"the property Type is {node.get('Type')!r}")
    text = node.text or ""
    if len(text) > MAX_TEXT:
        raise rsrcread.Refusal("private-data-too-large",
                               f"{len(text)} characters exceed the {MAX_TEXT} character bound")
    blob = decode(text)
    return n, text, blob, inner_file(blob)


def private_data(root, offset, limit):
    """The `private_data` object of the XML `root`; raises `rsrcread.Refusal`."""
    out = dict.fromkeys(KEYS)
    found = stored_control(root)
    out["present"] = found is not None
    if found is None:
        return out
    n, text, blob, inner = found
    out.update(
        locator=f"/{root.tag}/Property[{n}]/text()",
        text_length=len(text),
        text_utf8_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        container={"variant_version": blob[:4].hex(), "decoded_length": len(blob),
                   "inner_offset": INNER_OFFSET, "inner_length": len(inner),
                   "inner_sha256": hashlib.sha256(inner).hexdigest()})
    out.update(_control(inner, offset, limit))
    return out


def open_class(result, path, expect_sha256):
    """The XML root of the `.lvclass` file `path`, after the path, size, family, hash and XML
    checks: `(root, None)`, or `(None, (result, exit_code))` for a refusal."""
    try:
        st = os.lstat(path)
    except OSError as exc:
        return None, xmlread._finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return None, xmlread._finish(
            result, "path-not-regular-file",
            "path is not a regular file (symlinks and directories are refused)")
    if st.st_size > MAX_SIZE:
        result["size"] = st.st_size
        return None, xmlread._finish(result, "file-too-large",
                                     f"{st.st_size} bytes exceed the {MAX_SIZE} byte bound")
    with open(path, "rb") as f:
        data = f.read()
    result["sha256"] = hashlib.sha256(data).hexdigest()
    result["size"] = len(data)

    fam = family.detect_read(path, data[:16])
    result["family"] = fam["family"]
    if fam["family"] != "lvclass":
        result["gap"] = fam["gap"]
        return None, xmlread._finish(result, "unsupported-family",
                                     f"family {fam['family']!r} is not a .lvclass file")
    if result["sha256"] != expect_sha256.lower():
        return None, xmlread._finish(result, "original-hash",
                                     f"file sha256 {result['sha256']} != expected {expect_sha256}")
    return xmlread.parse_xml_bytes(result, data)


def read_class_private_data(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-class-private-data` on the file `path`."""
    result = new_class_result(command, path)
    root, refused = open_class(result, path, expect_sha256)
    if refused:
        return refused
    try:
        result["private_data"] = private_data(root, offset, limit)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = ("private data listed as stored; see limits" if result["private_data"]
                         ["present"] else f"the file has no {PROPERTY} property")
    return result, xmlread.EXIT_OK
