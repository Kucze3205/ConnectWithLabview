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
INDEX = re.compile(r"[1-9][0-9]{0,8}")


def _entry(locator, value):
    if len(value) <= VALUE_LIMIT:
        return {"locator": locator, "value": value}
    fingerprint = locator + "/utf8-sha256" if locator.endswith("/text()") else None
    return {"locator": locator, "value": None, "length": len(value),
            "preview": value[:PREVIEW_LENGTH],
            "utf8_sha256": hashlib.sha256(value.encode("utf-8")).hexdigest(),
            "fingerprint_locator": fingerprint}


def parse_prefix(prefix, root_tag):
    """The steps `[(tag, index)]` of an `--under` prefix, the root first with index `None`.

    A prefix names one element in the canonical form of this module's locators: the index is
    written on every step but the root. Raises ValueError naming the rule that is broken.
    """
    if not isinstance(prefix, str) or not prefix.startswith("/"):
        raise ValueError("a prefix starts with /")
    steps = []
    for i, part in enumerate(prefix[1:].split("/")):
        if part == "":
            raise ValueError("empty step (// or a trailing /)")
        if part.startswith("@") or part in ("text()", "utf8-sha256"):
            raise ValueError(f"{part!r} is a value, not an element: a prefix has no leaf")
        m = xmlread.STEP.match(part)
        if not m:
            raise ValueError(f"bad step {part!r}")
        tag, digits = m.groups()
        if i == 0:
            if digits is not None:
                raise ValueError("the root step takes no index")
            if tag != root_tag:
                raise ValueError(f"root tag {tag!r} differs from the file root {root_tag!r}")
            steps.append((tag, None))
            continue
        if digits is None:
            raise ValueError(f"step {part!r} needs its index, for example {part}[1]")
        if not INDEX.fullmatch(digits):
            raise ValueError(f"index of {part!r} must be 1 to 9 ASCII digits, from 1, "
                             "without leading zeros")
        steps.append((tag, int(digits)))
    # STEP's `$` accepts a final newline and its `\d` non-ASCII digits: compare the whole string
    if render_steps(steps) != prefix:
        raise ValueError(f"not in canonical form (expected {render_steps(steps)!r})")
    return steps


def render_steps(steps):
    return "/" + steps[0][0] + "".join(f"/{tag}[{index}]" for tag, index in steps[1:])


def build(element, path=None):
    """`(entries, omitted)` in pre-order document order: attributes, `text()`, children.

    Starts at `element` with locator `path` (default: `element` is the root).
    """
    entries = []
    omitted = {"whitespace_text": 0, "tail_text": 0, "unaddressable_attribute": 0,
               "unaddressable_element": 0}
    if path is None:
        if not xmlread.STEP.match(element.tag):
            omitted["unaddressable_element"] += 1
            return entries, omitted
        path = "/" + element.tag
    stack = [(element, path)]
    while stack:
        element, path = stack.pop()
        for name, value in element.attrib.items():
            if xmlread.ATTR.match("@" + name):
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
            if child.tag and xmlread.STEP.match(child.tag):
                children.append((child, f"{path}/{child.tag}[{counts[child.tag]}]"))
            else:
                omitted["unaddressable_element"] += 1
            if child.tail and child.tail.strip():
                omitted["tail_text"] += 1
        stack.extend(reversed(children))
    return entries, omitted


def _finisher(offset, limit, under):
    def finish_read(result, data):
        root, refusal = xmlread.parse_xml_bytes(result, data)
        if refusal:
            return refusal
        element, path = root, None
        if under is not None:
            try:
                steps = parse_prefix(under, root.tag)
            except ValueError as exc:
                return xmlread._finish(result, "locator-invalid", f"{under!r}: {exc}")
            element, missing = xmlread.find_element(root, steps)
            if missing:
                depth, tag, index, count = missing
                return xmlread._finish(
                    result, "under-not-found",
                    f"no element {tag}[{index}] under {render_steps(steps[:depth])} "
                    f"({count} such children)")
            path = under
        entries, omitted = build(element, path)
        page = entries[offset:offset + limit]
        total = len(entries)
        outline = {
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
        if under is not None:
            keys = list(outline)
            at = keys.index("limit") + 1
            outline = {k: outline[k] for k in keys[:at]} | {"under": under} | {
                k: outline[k] for k in keys[at:]}
        result["outline"] = outline
        result["status"] = "read"
        result["message"] = "outline listed as declared XML text; see limits"
        return result, EXIT_OK
    return finish_read


def read_outline(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT, under=None):
    """Run `read-xml-outline` on the file `path`; `under` limits it to one element's subtree."""
    return xmlread.read_xml(command, path, expect_sha256,
                            finish_read=_finisher(offset, limit, under))


def read_member_outline(command, path, expect_sha256, expect_member_sha256, member_index,
                        member_path, offset=0, limit=DEFAULT_LIMIT, under=None):
    """Run `read-xml-member-outline` on one member of the zip container `path`."""
    return xmlmember.read_member(command, path, expect_sha256, expect_member_sha256,
                                 member_index, member_path,
                                 finish_read=_finisher(offset, limit, under))
