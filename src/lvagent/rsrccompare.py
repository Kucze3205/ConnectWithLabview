"""`lvagent read-rsrc-compare`: a read-only resource-level compare of two binary VIs.

Contract: docs/product/cli.md (reading slice 6). Spec: docs/research/0262-reading-slice6-spec.md.
Read-only and stdlib only: each file is read once into memory, nothing is written, no pylavi,
pylabview or inspect_vi. Resources are matched by (type, id, occurrence); the result says which
resources and bytes differ, never what a difference means. No heap is decoded and no LabVIEW
behaviour is claimed. `read_rsrc_compare` returns `(result, exit_code)` and never raises for a
refusal.
"""
import hashlib
import os
import stat

from lvagent import family, rsrcread, xmlread

EXIT_OK = xmlread.EXIT_OK
MAX_SIZE = rsrcread.MAX_SIZE
DEFAULT_LIMIT = rsrcread.DEFAULT_LIMIT
MAX_LIMIT = rsrcread.MAX_LIMIT

COMPARE_LIMITS = (
    "No LabVIEW was run. The comparison lists, for each resource keyed by type, id and "
    "occurrence, the payload length and sha256 on each side, whether they are equal, and counts "
    "of differing byte positions. It states which bytes differ, not what a difference means: a "
    "difference is not known to be a diagram change, and saving alone may change bytes. Resource "
    "names and the container metadata are not compared. The declared save versions LVSR and vers "
    "may differ and neither is verified.")
COMPARE_NOTE = ("differing_bytes counts byte positions that differ; data that shifted position "
                "counts as many bytes: it is a positional count, not a count of edits")


def new_compare_result(command, path=None):
    """The 17-field result of a compare command with the compare limits text."""
    result = xmlread.new_result(command, path, rsrc=True)
    result["limits"] = COMPARE_LIMITS
    return result


def positional(a, b):
    """`(first differing index or None, differing positions)` of two byte strings.

    The positions below the shorter length that differ plus the length difference; the first
    index is the shorter length when one string is a prefix of the other. An integer XOR keeps
    the count free of a Python loop per byte.
    """
    m = min(len(a), len(b))
    x = (int.from_bytes(a[:m], "big") ^ int.from_bytes(b[:m], "big")).to_bytes(m, "big") if m else b""
    nonzero = m - x.count(0)
    count = nonzero + abs(len(a) - len(b))
    if count == 0:
        return None, 0
    return (m - len(x.lstrip(b"\0")) if nonzero else m), count


def _load(result, side, path, expect):
    """`(data, lstat)` of one side after the slice 5 steps 2-6, or `(None, refusal)`.

    A refusal sets the top-level `path`, `family`, `sha256`, `size` and `gap` of `result` to
    this side only, as slice 5 sets them for a single file.
    """
    result.update(path=path, family=None, sha256=None, size=None, gap=None)

    def refuse(reason, message):
        return xmlread._finish(result, reason, f"{side}: {message}")

    try:
        st = os.lstat(path)
    except OSError as exc:
        return None, refuse("path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return None, refuse("path-not-regular-file",
                            "path is not a regular file (symlinks and directories are refused)")
    if st.st_size > MAX_SIZE:
        result["size"] = st.st_size
        return None, refuse("file-too-large", f"{st.st_size} bytes exceed the {MAX_SIZE} byte bound")
    with open(path, "rb") as f:
        data = f.read()
    result["sha256"] = hashlib.sha256(data).hexdigest()
    result["size"] = len(data)
    fam = family.detect_rsrc_read(path, data[:16])
    result["family"] = fam["family"]
    if not fam["supported"]:
        result["gap"] = fam["gap"]
        return None, refuse("unsupported-family",
                            f"family {fam['family']!r} is not readable as an RSRC VI")
    if result["sha256"] != expect.lower():
        return None, refuse("original-hash",
                            f"file sha256 {result['sha256']} != expected {expect}")
    return (data, st), None


def _keyed(blocks):
    """`{(type, id, occurrence): block}`, occurrence counted in the file's own table order."""
    seen, out = {}, {}
    for b in blocks:
        occ = seen.get((b["type"], b["id"]), 0)
        seen[(b["type"], b["id"])] = occ + 1
        out[(b["type"], b["id"], occ)] = b
    return out


def _span(block):
    return None if block is None else {"offset": block["offset"], "length": block["length"],
                                       "sha256": block["sha256"]}


def _state(a, b):
    if b is None:
        return "left_only"
    if a is None:
        return "right_only"
    return "equal" if (a["length"], a["sha256"]) == (b["length"], b["sha256"]) else "different"


def _side(path, raw, container, blocks):
    return {"path": path, "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "container": container, "save_versions": rsrcread.save_versions(raw, blocks)}


def compare(lraw, rraw, lparsed, rparsed, lpath, rpath, same_file, offset, limit):
    """The `rsrc` object of a successful compare of two parsed files."""
    (lcontainer, lblocks), (rcontainer, rblocks) = lparsed, rparsed
    left, right = _keyed(lblocks), _keyed(rblocks)
    rows = [(key, left.get(key), right.get(key)) for key in sorted(left.keys() | right.keys())]
    states = [_state(a, b) for _, a, b in rows]
    count = {s: states.count(s) for s in ("equal", "different", "left_only", "right_only")}
    changed_types = sorted({key[0] for (key, _, _), s in zip(rows, states) if s != "equal"})
    total = len(rows)
    entries = []
    for (key, a, b), state in list(zip(rows, states))[offset:offset + limit]:
        first = diff = None
        if state == "different":
            first, diff = positional(lraw[a["offset"]:a["offset"] + a["length"]],
                                     rraw[b["offset"]:b["offset"] + b["length"]])
        entries.append({"type": key[0], "id": key[1], "occurrence": key[2], "state": state,
                        "left": _span(a), "right": _span(b),
                        "first_difference": first, "differing_bytes": diff})
    first, diff = positional(lraw, rraw)
    return {"compare": {
        "left": _side(lpath, lraw, lcontainer, lblocks),
        "right": _side(rpath, rraw, rcontainer, rblocks),
        "same_file": same_file,
        "whole_file": {"identical": diff == 0, "first_difference": first,
                       "differing_bytes": diff},
        "summary": {"left_blocks": len(lblocks), "right_blocks": len(rblocks),
                    "both": count["equal"] + count["different"], "equal": count["equal"],
                    "different": count["different"], "left_only": count["left_only"],
                    "right_only": count["right_only"],
                    "changed": total - count["equal"], "changed_types": changed_types},
        "note": COMPARE_NOTE,
        "resources": {"total_entries": total, "offset": offset, "limit": limit,
                      "returned": len(entries),
                      "next_offset": offset + len(entries) if offset + len(entries) < total
                      else None,
                      "entries": entries},
    }}


def read_rsrc_compare(command, left, right, expect_left, expect_right, offset=0,
                      limit=DEFAULT_LIMIT):
    """Run `read-rsrc-compare` on the files `left` and `right`; see the check order of the spec."""
    result = new_compare_result(command)
    loaded, refusal = _load(result, "left", left, expect_left)
    if refusal:
        return refusal
    ldata, lstat = loaded
    hashes = {"left": result["sha256"]}
    loaded, refusal = _load(result, "right", right, expect_right)
    if refusal:
        return refusal
    rdata, rstat = loaded
    hashes["right"] = result["sha256"]
    parsed = []
    for side, path, data in (("left", left, ldata), ("right", right, rdata)):
        try:
            parsed.append(rsrcread.parse(data))
        except rsrcread.Refusal as refused:
            result.update(path=path, family="rsrc-binary", sha256=hashes[side], size=len(data),
                          gap=None)
            return xmlread._finish(result, refused.reason, f"{side}: {refused.message}")
    result["rsrc"] = compare(ldata, rdata, parsed[0], parsed[1], left, right,
                             os.path.samestat(lstat, rstat), offset, limit)
    result.update(path=None, family="rsrc-binary", sha256=None, size=None, status="read",
                  message="resource comparison listed as stored; see limits")
    return result, EXIT_OK
