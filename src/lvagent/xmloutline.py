"""`lvagent read-xml-outline` and `read-xml-member-outline`: every addressable declared value.

Contract: docs/product/cli.md (reading slice 3). Spec: docs/research/0253-reading-slice3-spec.md.
Read-only. The checks before the outline are slice 1's and slice 2's, reused through the
`finish_read` keyword of `read_xml` and `read_member`; this module only walks the parsed root
and lists each attribute and text value with the locator that slices 1-2 read back.
Nothing is resolved or decoded; the outline says nothing about which values matter.
"""
import collections
import hashlib
import re

from lvagent import xmlmember, xmlread

EXIT_OK = xmlread.EXIT_OK
VALUE_LIMIT = 128
PREVIEW_LENGTH = 40
DEFAULT_LIMIT = 200
MAX_LIMIT = 1000
# Name parts of slice 1's `STEP` and `ATTR`: a locator no command can resolve is never emitted.
TAG = re.compile(r"^[A-Za-z_][\w.-]*$")
ATTR = re.compile(r"^[A-Za-z_][\w.:-]*$")


def _entry(locator, value):
    if len(value) <= VALUE_LIMIT:
        return {"locator": locator, "value": value}
    fingerprint = locator + "/utf8-sha256" if locator.endswith("/text()") else None
    return {"locator": locator, "value": None, "length": len(value),
            "preview": value[:PREVIEW_LENGTH],
            "utf8_sha256": hashlib.sha256(value.encode("utf-8")).hexdigest(),
            "fingerprint_locator": fingerprint}


def build(root):
    """`(entries, omitted)` in pre-order document order: attributes, `text()`, children."""
    entries = []
    omitted = {"whitespace_text": 0, "tail_text": 0, "unaddressable_attribute": 0,
               "unaddressable_element": 0}
    if not TAG.match(root.tag):
        omitted["unaddressable_element"] += 1
        return entries, omitted
    stack = [(root, "/" + root.tag)]
    while stack:
        element, path = stack.pop()
        for name, value in element.attrib.items():
            if ATTR.match(name):
                entries.append(_entry(path + "/@" + name, value))
            else:
                omitted["unaddressable_attribute"] += 1
        if element.text is not None:
            if len(element) and element.text.strip() == "":
                omitted["whitespace_text"] += 1
            else:
                entries.append(_entry(path + "/text()", element.text))
        counts = collections.Counter()
        children = []
        for child in element:
            counts[child.tag] += 1
            if child.tag and TAG.match(child.tag):
                children.append((child, f"{path}/{child.tag}[{counts[child.tag]}]"))
            else:
                omitted["unaddressable_element"] += 1
            if child.tail and child.tail.strip():
                omitted["tail_text"] += 1
        stack.extend(reversed(children))
    return entries, omitted


def _finisher(offset, limit):
    def finish_read(result, data):
        root, refusal = xmlread.parse_xml_bytes(result, data)
        if refusal:
            return refusal
        entries, omitted = build(root)
        page = entries[offset:offset + limit]
        total = len(entries)
        result["outline"] = {
            "total_entries": total,
            "offset": offset,
            "limit": limit,
            "returned": len(page),
            "next_offset": offset + len(page) if offset + len(page) < total else None,
            "value_limit": VALUE_LIMIT,
            "preview_length": PREVIEW_LENGTH,
            "long_values": sum(1 for e in entries if e["value"] is None),
            "omitted": omitted,
            "entries": page,
        }
        result["status"] = "read"
        result["message"] = "outline listed as declared XML text; see limits"
        return result, EXIT_OK
    return finish_read


def read_outline(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-xml-outline` on the file `path`."""
    return xmlread.read_xml(command, path, expect_sha256, finish_read=_finisher(offset, limit))


def read_member_outline(command, path, expect_sha256, expect_member_sha256, member_index,
                        member_path, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-xml-member-outline` on one member of the zip container `path`."""
    return xmlmember.read_member(command, path, expect_sha256, expect_member_sha256,
                                 member_index, member_path,
                                 finish_read=_finisher(offset, limit))
