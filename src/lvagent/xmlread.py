"""`lvagent read-xml-values` and `read-xml-inventory`: declared XML values by locator.

Contract: docs/product/cli.md (reader section). Spec: docs/research/0247-reading-product-spec.md.
Read-only: `FILE` and `--case` are opened for reading and nothing is written. The tool
returns what the XML text says at a locator; it resolves nothing and never emits `correct`.
`read_xml` returns `(result, exit_code)` and never raises for a refusal.
"""
import hashlib
import json
import os
import re
import stat
import xml.etree.ElementTree as ET

from lvagent import family

EXIT_OK, EXIT_ERROR, EXIT_REFUSED, EXIT_UNSUPPORTED = 0, 1, 2, 3

LIMITS = (
    "No LabVIEW was run. The values are declared XML text at the given locators, not resolved "
    "dependencies, class inheritance, effective scope, dispatch or behaviour. Encoded genealogy "
    "and parent-link payloads are not decoded (only utf8-sha256 fingerprints are read). "
    "LVVersion is a declaration, not save-version authority.")

ERROR_REASONS = {"usage", "path-not-regular-file", "locator-invalid", "case-invalid", "internal"}
UNSUPPORTED_REASONS = {"unsupported-family", "nested-archive"}
STEP = re.compile(r"^([A-Za-z_][\w.-]*)(?:\[(\d+)\])?$")
ATTR = re.compile(r"^@([A-Za-z_][\w.:-]*)$")
DECLARED_ENCODING = re.compile(rb"^\s*<\?xml[^>]*?encoding\s*=\s*[\"']([^\"']+)[\"']")


OUTLINE_LIMITS = (
    " The outline lists every attribute and text node that has a locator; being listed says "
    "nothing about which values matter or are correct.")


RSRC_LIMITS = (
    "No LabVIEW was run. The inventory lists container fields, block checksums, save-version "
    "declarations and clear-text strings found by a byte scan. A string is not a resolved "
    "dependency, a class or library membership, a connector, a type or behaviour; the list is "
    "not known to be complete. The declared save versions LVSR and vers may differ and neither "
    "is verified.")


HEAP_LIMITS = (
    "No LabVIEW was run. The tree lists framed heap entries: offsets, tag ids, attributes and "
    "raw body bytes. Names are labels taken from pylabview 5f20e23d, not verified LabVIEW "
    "names. No tag, class, attribute or body is interpreted: no primitive, wire, type or "
    "behaviour is claimed, and a body is not decoded.")


def new_result(command, path=None, member=False, outline=False, rsrc=False, heap=False,
               heap_compare=False, heap_refs=False, heap_values=False, linkinfo=False,
               heap_wires=False, diagram_graph=False, connector_pane=False, vi_settings=False):
    """A result with every field present; native fields can only be unexecuted/unverified.

    `member=True` (the archive member commands) adds the key `member`, `None` until the
    member is read; `outline=True` (the outline commands) adds the key `outline`, `None`
    until an outline is read; `rsrc=True` (`read-rsrc-inventory`) adds the key `rsrc`, `None`
    until a container is read, and has no XML version declaration. The slice 1 commands keep
    exactly the 16 original fields. `heap=True` (`read-heap-tree`) adds the key `heap`,
    `None` until a heap is read, with the version declaration of slice 5 and the slice 9 limits.
    `heap_compare=True` (`compare-heap-tree`) adds the key `heap_compare`, `None` until two
    heaps are aligned, with the same version declaration; the command sets its own limits text.
    `heap_refs=True` (`read-heap-refs`) adds the key `heap_refs`, `None` until a heap is read,
    with the same version declaration; the command sets its own limits text.
    `heap_wires=True` (`read-heap-wires`) adds the key `heap_wires`, `None` until a heap is read,
    with the same version declaration; the command sets its own limits text.
    `diagram_graph=True` (`read-diagram-graph`) adds the key `diagram_graph` in the same way.
    `heap_values=True` (`read-heap-values`) adds the key `heap_values`, `None` until a heap is read,
    with the same version declaration; the command sets its own limits text.
    `linkinfo=True` (`read-link-entries`) adds the key `link_entries`, `None` until the linker
    blocks are read, with the same version declaration; the command sets its own limits text.
    `connector_pane=True` (`read-connector-pane`) adds the key `connector_pane` in the same way.
    `vi_settings=True` (`read-vi-settings`) adds the key `vi_settings` in the same way.
    """
    result = {
        "status": None,
        "reason": None,
        "message": None,
        "command": command,
        "path": path,
        "family": None,
        "sha256": None,
        "size": None,
        "root": None,
        "version_declaration": {"attribute": "LVVersion", "value": None,
                                "authority": "declaration-only"},
        "case": None,
        "values": [],
        "native": {"resolved_dependencies": "unexecuted", "class_inheritance": "unexecuted",
                   "effective_scope": "unexecuted", "resolved_membership": "unexecuted",
                   "connector_and_types": "unexecuted", "behavior": "unexecuted",
                   "save_version": "unverified"},
        "overall_reading": "unverified",
        "gap": None,
        "limits": LIMITS,
    }
    if member:
        result["member"] = None
    if outline:
        result["outline"] = None
        result["limits"] += OUTLINE_LIMITS
    if rsrc:
        result["rsrc"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
        result["limits"] = RSRC_LIMITS
    if heap:
        result["heap"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
        result["limits"] = HEAP_LIMITS
    if heap_compare:
        result["heap_compare"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
    if heap_refs:
        result["heap_refs"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
    if heap_wires:
        result["heap_wires"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
    if diagram_graph:
        result["diagram_graph"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
    if heap_values:
        result["heap_values"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
    if linkinfo:
        result["link_entries"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
    if connector_pane:
        result["connector_pane"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
    if vi_settings:
        result["vi_settings"] = None
        result["version_declaration"] = {"attribute": None, "value": None,
                                         "authority": "declaration-only"}
    return result


def _finish(result, reason, message):
    result["reason"] = reason
    result["message"] = message
    result["values"] = []
    if reason in ERROR_REASONS:
        result["status"] = "error"
        return result, EXIT_ERROR
    result["status"] = "refused"
    return result, EXIT_UNSUPPORTED if reason in UNSUPPORTED_REASONS else EXIT_REFUSED


def parse_locator(locator):
    """Return `(steps, leaf)` for `/Root/Child[n]/.../(@Attr|text()|text()/utf8-sha256)`.

    `steps` is `[(tag, index)]` with the root first (index None); raises ValueError if the
    locator is not of the three leaf forms or has an index below 1.
    """
    if not isinstance(locator, str) or not locator.startswith("/"):
        raise ValueError("locator must start with /")
    parts = locator[1:].split("/")
    if parts[-2:] == ["text()", "utf8-sha256"]:
        leaf, parts = ("utf8-sha256",), parts[:-2]
    elif parts[-1] == "text()":
        leaf, parts = ("text",), parts[:-1]
    elif ATTR.match(parts[-1]):
        leaf, parts = ("attr", parts[-1][1:]), parts[:-1]
    else:
        raise ValueError("unsupported leaf: expected @Attr, text() or text()/utf8-sha256")
    if not parts:
        raise ValueError("locator has no element step")
    steps = []
    for i, part in enumerate(parts):
        m = STEP.match(part)
        if not m:
            raise ValueError(f"bad step {part!r}")
        if i == 0 and m.group(2) is not None:
            raise ValueError("the root step takes no index")
        index = int(m.group(2)) if m.group(2) is not None else None
        if i > 0 and index is None:
            index = 1
        if index is not None and index < 1:
            raise ValueError(f"index below 1 in {part!r}")
        steps.append((m.group(1), index))
    return steps, leaf


def find_element(root, steps):
    """Return `(element, None)` or `(None, (depth, tag, index, count))` for the first missing step.

    `depth` is the position of the missing step in `steps`, `count` the number of children of
    that tag the parent has. Shared by `resolve` and by the outline subtree filter.
    """
    node = root
    for depth, (tag, index) in enumerate(steps[1:], 1):
        kids = [k for k in node if k.tag == tag]
        if index > len(kids):
            return None, (depth, tag, index, len(kids))
        node = kids[index - 1]
    return node, None


def resolve(root, steps, leaf):
    """Return `(found, value, error)`; absence is reported, never replaced by a guess."""
    node, missing = find_element(root, steps)
    if missing:
        _, tag, index, count = missing
        return False, None, f"no element {tag}[{index}] ({count} such children)"
    if leaf[0] == "attr":
        if leaf[1] not in node.attrib:
            return False, None, f"no attribute {leaf[1]}"
        return True, node.attrib[leaf[1]], None
    if node.text is None:
        return False, None, "element has no text"
    if leaf[0] == "text":
        return True, node.text, None
    return True, hashlib.sha256(node.text.encode("utf-8")).hexdigest(), None


def load_case(case_path):
    """Read only artifact.sha256, artifact.path, archive_member_chain, claim_id and locators.

    Never touches `atomic_fact`. Returns `(info, requests)`; raises ValueError if unusable.
    `archive_member_chain` is slice 1's merged chain (a citation chain overwrites the artifact
    chain); `artifact_chain` and `citation_chains` (one list per citation) keep them apart for
    the member commands.
    """
    try:
        with open(case_path, "rb") as f:
            case = json.loads(f.read().decode("utf-8"))
        artifact = case["artifact"]
        info = {"artifact_sha256": artifact["sha256"], "artifact_path": artifact.get("path"),
                "archive_member_chain": list(artifact.get("archive_member_chain") or []),
                "artifact_chain": list(artifact.get("archive_member_chain") or []),
                "citation_chains": []}
        requests = []
        for entry in case["reference_inventory"]:
            for cit in entry.get("citations") or []:
                info["citation_chains"].append(list(cit.get("archive_member_chain") or []))
                if cit.get("archive_member_chain"):
                    info["archive_member_chain"] = list(cit["archive_member_chain"])
                loc = cit["locator"]
                requests.append((entry["claim_id"], loc.get("scheme"), loc["expression"]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"case JSON unusable: {type(exc).__name__}: {exc}")
    return info, requests


def read_xml(command, path, expect_sha256, locators=None, case_path=None, finish_read=None):
    """Run `read-xml-values` (locators) or `read-xml-inventory` (case_path).

    `finish_read(result, data)` (the outline commands) replaces the final `read_xml_bytes`
    call and makes the result carry the key `outline`; every check before it is unchanged.
    """
    result = new_result(command, path, outline=finish_read is not None)
    try:
        st = os.lstat(path)
    except OSError as exc:
        return _finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return _finish(result, "path-not-regular-file",
                       "path is not a regular file (symlinks and directories are refused)")
    with open(path, "rb") as f:
        data = f.read()
    result["sha256"] = hashlib.sha256(data).hexdigest()
    result["size"] = len(data)

    fam = family.detect_read(path, data[:16])
    result["family"] = fam["family"]
    if not fam["supported"]:
        result["gap"] = fam["gap"]
        return _finish(result, "unsupported-family", f"family {fam['family']!r} is not readable")
    if result["sha256"] != expect_sha256.lower():
        return _finish(result, "original-hash",
                       f"file sha256 {result['sha256']} != expected {expect_sha256}")

    requests = [(None, "xml-positional-path", loc) for loc in locators or []]
    if case_path is not None:
        try:
            info, requests = load_case(case_path)
        except ValueError as exc:
            return _finish(result, "case-invalid", str(exc))
        result["case"] = {"artifact_path": info["artifact_path"],
                          "artifact_sha256": info["artifact_sha256"]}
        if info["artifact_sha256"] != result["sha256"]:
            return _finish(result, "case-mismatch",
                           f"case artifact.sha256 {info['artifact_sha256']} != file sha256")
        if info["archive_member_chain"]:
            return _finish(result, "case-mismatch",
                           "case lists an archive member chain; the tool reads files, not zip "
                           "members")

    if finish_read is not None:
        return finish_read(result, data)
    return read_xml_bytes(result, data, requests)


def parse_xml_bytes(result, data):
    """Encoding, well-formedness and `LVVersion` checks on file or archive member bytes.

    Returns `(root, None)`, or `(None, (result, exit_code))` for a refusal.
    """
    head = data[:200]
    if head.startswith((b"\xff\xfe", b"\xfe\xff", b"\x00\x00\xfe\xff")) or b"\x00" in head:
        return None, _finish(result, "encoding-unsupported",
                             "UTF-16/UTF-32 byte-order mark or NUL bytes in the prolog; only "
                             "UTF-8 is read")
    if head.startswith(b"\xef\xbb\xbf"):
        head = head[3:]
    m = DECLARED_ENCODING.match(head)
    if m:
        declared = m.group(1).decode("ascii", "replace")
        if declared.lower().replace("_", "-") not in ("utf-8", "utf8"):
            return None, _finish(result, "encoding-unsupported",
                                 f"declared encoding {declared!r} is not UTF-8")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        return None, _finish(result, "not-well-formed", f"XML does not parse: {exc}")
    result["root"] = {"tag": root.tag, "attributes": {"LVVersion": root.attrib.get("LVVersion")}}
    if "LVVersion" not in root.attrib:
        result["gap"] = ("limitation-unknown-save-version (benchmark/writing/method.json "
                         "matrix row limitation-unknown-save-version reason)")
        return None, _finish(result, "unknown-save-version", "root has no LVVersion attribute")
    result["version_declaration"]["value"] = root.attrib["LVVersion"]
    return root, None


def read_xml_bytes(result, data, requests):
    """The checks after the hash checks, on the bytes of a file or of an archive member."""
    root, refusal = parse_xml_bytes(result, data)
    if refusal:
        return refusal

    parsed = []
    for claim_id, scheme, locator in requests:
        try:
            if scheme != "xml-positional-path":
                raise ValueError(f"locator scheme {scheme!r} is not xml-positional-path")
            steps, leaf = parse_locator(locator)
            if steps[0][0] != root.tag:
                raise ValueError(f"root tag {steps[0][0]!r} differs from the file root "
                                 f"{root.tag!r}")
        except ValueError as exc:
            return _finish(result, "locator-invalid", f"{locator!r}: {exc}")
        parsed.append((claim_id, locator, steps, leaf))
    for claim_id, locator, steps, leaf in parsed:
        found, value, error = resolve(root, steps, leaf)
        result["values"].append({"claim_id": claim_id, "locator": locator, "found": found,
                                 "value": value, "error": error})
    result["status"] = "read"
    result["message"] = "values read as declared XML text; see limits"
    return result, EXIT_OK
