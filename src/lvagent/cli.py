"""`python3 -m lvagent`: the edit commands and the readers, argparse, the JSON result
and exit codes.

Contract: docs/product/cli.md. `set_property_text` is the in-process core; it
returns `(result, exit_code)` and never raises for a refusal or a failed write.
The readers live in `xmlread.py`.
"""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile

from lvagent import (brokenpaths, classdata, classpanes, family, heapcompare, heapgraph, heapnode, heappane, heaprefs, heapread, heapvalues,
                     heapwires, linkinfo, neededfiles, projectitems, refindex, rsrccompare, rsrcread, typedefcopies, typedefusers, typelist,
                     viedit, visettings,
                     xmlmember, xmloutline, xmlread, xmltext)

EXIT_OK, EXIT_ERROR, EXIT_REFUSED, EXIT_UNSUPPORTED = 0, 1, 2, 3
MEMBER_COMMANDS = ("read-xml-member-values", "read-xml-member-inventory",
                   "read-xml-member-outline", "read-rsrc-member-inventory")
OUTLINE_COMMANDS = ("read-xml-outline", "read-xml-member-outline")
COMPARE_COMMANDS = ("read-rsrc-compare",)
RSRC_COMMANDS = ("read-rsrc-inventory", "read-rsrc-member-inventory") + COMPARE_COMMANDS
INDEX_COMMANDS = ("find-declared-references",)
TYPEDEF_USER_COMMANDS = ("find-typedef-users",)
NEEDED_FILE_COMMANDS = ("find-needed-files",)
BROKEN_PATH_COMMANDS = ("find-paths-broken-by-move",)
TYPEDEF_COPY_COMMANDS = ("find-typedef-copies",)
HEAP_COMMANDS = ("read-heap-tree",)
HEAP_COMPARE_COMMANDS = ("compare-heap-tree",)
HEAP_REFS_COMMANDS = ("read-heap-refs",)
HEAP_WIRES_COMMANDS = ("read-heap-wires",)
HEAP_VALUES_COMMANDS = ("read-heap-values",)
LINK_COMMANDS = ("read-link-entries",)
TYPE_COMMANDS = ("read-type-list",)
GRAPH_COMMANDS = ("read-diagram-graph",)
NODE_COMMANDS = ("read-diagram-node",)
PANE_COMMANDS = ("read-connector-pane",)
CLASS_DATA_COMMANDS = ("read-class-private-data",)
MEMBER_PANE_COMMANDS = ("read-class-member-panes",)
SETTINGS_COMMANDS = ("read-vi-settings",)
READ_COMMANDS = (("read-xml-values", "read-xml-inventory", "read-xml-outline") + MEMBER_COMMANDS
                 + RSRC_COMMANDS + INDEX_COMMANDS + TYPEDEF_USER_COMMANDS + HEAP_COMMANDS + HEAP_COMPARE_COMMANDS
                 + HEAP_REFS_COMMANDS + HEAP_WIRES_COMMANDS + HEAP_VALUES_COMMANDS
                 + LINK_COMMANDS + TYPE_COMMANDS + GRAPH_COMMANDS + NODE_COMMANDS + PANE_COMMANDS
                 + CLASS_DATA_COMMANDS + SETTINGS_COMMANDS
                 + MEMBER_PANE_COMMANDS + NEEDED_FILE_COMMANDS + TYPEDEF_COPY_COMMANDS
                 + BROKEN_PATH_COMMANDS)
ITEM_COMMANDS = projectitems.COMMANDS
VI_COMMANDS = viedit.COMMANDS

# WP1-project-build-text text_contract (benchmark/writing/method.json).
# Used only to label coverage; offsets always come from the parsed input.
WP1 = {
    "original_sha256": "1d5e140df788ce1f91c89241bbdb1227c5e4cc6fdf6efbbd820974bbe6082dcf",
    "locator": ("./Item[@Name='My Computer']/Item[@Name='Build Specifications']"
                "/Item[@Name='AF PPL']/Property[@Name='Bld_version.build']"),
    "before": "2",
    "after": "3",
}
WP1_COVERAGE = (
    "WP1-project-build-text: accepted offline text contract (benchmark/writing/method.json "
    "WP1-project-build-text text_contract); "
    "design only, text key proposed-awaiting-separate-check, native outcomes are a gap.")
# WP2-library-version-text text_contract (benchmark/writing/method.json).
WP2 = {
    "original_sha256": "83bd104933f209b839fa8438fbff3e380f6a5ad2e7289e76cb6c38dd1a6287d0",
    "locator": family.LVLIB_LOCATOR,
    "before": "1.0.0.0",
    "after": "1.1.0.0",
}
WP2_COVERAGE = (
    "WP2-library-version-text: accepted offline text contract (benchmark/writing/method.json "
    "WP2-library-version-text text_contract); "
    "design only, text key proposed-awaiting-separate-check, native outcomes are a gap.")
NO_COVERAGE = (
    "no accepted check: a .lvproj property change other than WP1's one is an uncovered gap "
    "(benchmark/writing/method.json matrix row family-04 reason); this result is the tool's self-check only.")
NO_COVERAGE_LVLIB = (
    "no accepted check: .lvlib NI.Lib.Version text other than WP2's 1.0.0.0\u21921.1.0.0 on the "
    "pinned original is not covered; self-check only (benchmark/writing/method.json "
    "WP2-library-version-text id, matrix row family-04 reason)")
LIMITS = (
    "No LabVIEW was run. Native validity, dependency resolution, build effect, behaviour and "
    "native save version are unexecuted/unverified (limitation-missing-runtime, "
    "benchmark/writing/method.json matrix row limitation-missing-runtime reason). "
    "LVVersion is a declaration, not save-version authority.")
LIMITS_LVLIB = (
    " For .lvlib the effect of NI.Lib.Version on LabVIEW (load, dependency resolution of member "
    "classes, build) is not known.")
NO_COVERAGE_ITEM = (
    "no accepted check for this project and request: only WP3-project-item-add, "
    "WP4-project-item-remove and WP5-project-item-url have one; this result is the tool's "
    "self-check only.")
LIMITS_ITEM = (
    "No LabVIEW was run: it is not shown that LabVIEW loads the edited project, and native "
    "validity, dependency resolution, build effect, behaviour and native save version are "
    "unexecuted/unverified. Callers, links, library membership and build specifications are "
    "not edited or checked.")
NO_COVERAGE_VI = (
    "no accepted check for this VI and request: only WM3-vi-i32-constant and "
    "WM4-vi-primitive-replace have one, each for its own pinned original and request; this "
    "result is the tool's self-check only.")
LIMITS_VI = (
    "No LabVIEW was run: it is not shown that LabVIEW loads or runs the edited VI, or what save "
    "version it reports. The byte rules, the Add to Subtract identifiers included, were learned "
    "from the public fixtures of WM3 and WM4; other VIs, values and save versions are untried. "
    "The LVSR version word is a declaration, not save-version authority.")
SELF_CHECK_BASIS = (
    "tool post-write re-read against the original bytes; not an independent check")

ERROR_REASONS = {"usage", "path-not-regular-file", "locator-invalid", "write-failed",
                 "post-write-verification", "restore-failed", "internal"}
SHA256_HEX = re.compile(r"[0-9a-fA-F]{64}")


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def new_result(path=None, locator=None, expect_text=None, new_text=None):
    """A result with every field present; native fields can only be unexecuted/unverified."""
    return {
        "status": None,
        "reason": None,
        "message": None,
        "command": "set-property-text",
        "path": path,
        "family": None,
        "accepted_task": "none",
        "coverage": NO_COVERAGE,
        "before_sha256": None,
        "after_sha256": None,
        "size_before": None,
        "size_after": None,
        "changes": [],
        "locator": locator,
        "before_text": expect_text,
        "after_text": new_text,
        "version_declaration": {"attribute": "LVVersion", "value": None, "preserved": None,
                                "authority": "declaration-only"},
        "text_correctness": "unexecuted",
        "root_version_declaration": "unexecuted",
        "self_check": {"performed": False, "basis": SELF_CHECK_BASIS, "checks": {}},
        "native": {"native_validity": "unexecuted", "dependency_resolution": "unexecuted",
                   "build": "unexecuted", "behavior": "unexecuted",
                   "save_version": "unverified"},
        "overall_writing": "unverified",
        "gap": None,
        "restored": False,
        "limits": LIMITS,
    }


def _finish(result, reason, message):
    result["reason"] = reason
    result["message"] = message
    if reason in ERROR_REASONS:
        result["status"] = "error"
        return result, EXIT_ERROR
    result["status"] = "refused"
    return result, EXIT_UNSUPPORTED if reason == "unsupported-family" else EXIT_REFUSED


def _write_atomic(path, data, mode):
    """Write `data` to a temp file beside `path`, then os.replace; no temp file survives."""
    fd, tmp = tempfile.mkstemp(prefix=".lvagent-", suffix=".tmp",
                               dir=os.path.realpath(os.path.dirname(path)))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def _open_regular(result, path):
    """`(stat, bytes, None)` of a regular file, or `(None, None, refusal)`."""
    try:
        st = os.lstat(path)
    except OSError as exc:
        return None, None, _finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return None, None, _finish(
            result, "path-not-regular-file",
            "path is not a regular file (symlinks and directories are refused)")
    original = _read(path)
    result["before_sha256"] = _sha256(original)
    result["size_before"] = len(original)
    return st, original, None


def _write_checked(result, path, original, st, output, verify, dry_run):
    """The one write path: temporary file, replace, read back, `verify`, restore on failure.

    Returns `(bytes checked, checks, None)` or `(None, None, refusal)`.
    """
    if not dry_run:
        try:
            _write_atomic(path, output, stat.S_IMODE(st.st_mode))
        except OSError as exc:
            return None, None, _finish(result, "write-failed",
                                       f"write failed, file not replaced: {exc}")
        try:
            output = _read(path)
        except OSError as exc:
            return None, None, _restore(result, path, original, st, [f"re-read: {exc}"])

    checks = verify(output)
    result["self_check"]["performed"] = True
    result["self_check"]["checks"] = checks
    if not all(checks.values()):
        failed = sorted(name for name, ok in checks.items() if not ok)
        if dry_run:
            return None, None, _finish(result, "post-write-verification",
                                       f"computed output failed checks {failed}; nothing written")
        return None, None, _restore(result, path, original, st, failed)
    return output, checks, None


def new_item_result(command, path=None, folder=None, item=None, item_path=None, after=None):
    """`new_result` for a project item command, with its request in place of the text keys."""
    result = {}
    for key, value in new_result(path).items():
        if key == "locator":
            result.update(folder=folder, item=item, item_path=item_path, after=after,
                          url_before=None, url_after=None)
        elif key not in ("before_text", "after_text"):
            result[key] = value
    result.update(command=command, coverage=NO_COVERAGE_ITEM, limits=LIMITS_ITEM)
    return result


def edit_project_item(command, path, expect_sha256, folder, item=None, item_path=None,
                      after=None, dry_run=False, splice=xmltext.splice):
    """Add, remove or re-point one VI Item of a folder in a `.lvproj`. `(result, exit_code)`."""
    request = {"folder": folder, "item": item, "item_path": item_path, "after": after}
    result = new_item_result(command, path, **request)
    st, original, refused = _open_regular(result, path)
    if refused:
        return refused
    fam = family.detect(path, original[:16])
    result["family"] = fam["family"]
    if fam["family"] != "lvproj":
        result["gap"] = fam["gap"] or family.LIBRARY_SCOPE_GAP  # .lvlib has no gap of its own
        return _finish(result, "unsupported-family",
                       f"family {fam['family']!r} has no project items to edit")
    if result["before_sha256"] != expect_sha256.lower():
        return _finish(result, "original-hash",
                       f"file sha256 {result['before_sha256']} != expected {expect_sha256}")
    try:
        planned = projectitems.plan(command, path, original, **request)
    except xmltext.Refusal as refusal:
        return _finish(result, refusal.reason, refusal.message)
    result["version_declaration"]["value"] = planned.lvversion
    result["url_before"], result["url_after"] = planned.url_before, planned.url_after

    output = splice(original, planned.start, planned.end, planned.new)
    output, checks, refused = _write_checked(
        result, path, original, st, output,
        lambda written: projectitems.verify(original, written, planned), dry_run)
    if refused:
        return refused

    result["status"] = "dry-run" if dry_run else "edited"
    result["after_sha256"] = _sha256(output)
    result["size_after"] = len(output)
    result["changes"] = [{
        "offset": planned.start,
        "line": original.count(b"\n", 0, planned.start) + 1,
        "removed_hex": original[planned.start:planned.end].hex(),
        "inserted_hex": planned.new.hex(),
    }]
    task = projectitems.accepted_task(command, path, request, result["before_sha256"],
                                      result["after_sha256"])
    if task:
        result["accepted_task"] = task
        result["coverage"] = (f"{task}: accepted offline text contract (benchmark/writing/"
                              "project-structure-draft-0339.md); native outcomes are a gap.")
    result["version_declaration"]["preserved"] = checks["lvversion_unchanged"]
    if not dry_run:
        result["text_correctness"] = "unverified"
        result["root_version_declaration"] = "unverified"
    result["message"] = ("would edit the project item; nothing written" if dry_run
                         else "project item edited; see limits")
    return result, EXIT_OK


def new_vi_result(command, path=None, uid=None, expected=None, requested=None):
    """`new_result` for a VI edit command, with its request in place of the text keys."""
    renamed = {"locator": ("uid", uid), "before_text": ("expected", expected),
               "after_text": ("requested", requested),
               "text_correctness": ("edit_correctness", "unexecuted")}
    result = {}
    for key, value in new_result(path).items():
        if key != "root_version_declaration":
            key, value = renamed.get(key, (key, value))
            result[key] = value
    result["version_declaration"] = {"attribute": "LVSR", "value": None, "preserved": None,
                                     "authority": "declaration-only"}
    result.update(command=command, coverage=NO_COVERAGE_VI, limits=LIMITS_VI, change_list=None)
    if command == viedit.REPLACE_PRIMITIVE:
        result["operands"] = None
    return result


def edit_vi(command, path, expect_sha256, uid, expected, requested, dry_run=False,
            build=viedit.build):
    """Change one I32 constant, or Add to Subtract, in a `.vi`. `(result, exit_code)`."""
    result = new_vi_result(command, path, uid, expected, requested)
    st, original, refused = _open_regular(result, path)
    if refused:
        return refused
    fam = family.detect(path, original[:16])
    result["family"] = fam["family"]
    if not (path.lower().endswith(".vi") and original.startswith(family.RSRC_MAGIC)):
        result["gap"] = fam["gap"]
        return _finish(result, "unsupported-family",
                       "only a binary file named .vi is edited by this command")
    if result["before_sha256"] != expect_sha256.lower():
        return _finish(result, "original-hash",
                       f"file sha256 {result['before_sha256']} != expected {expect_sha256}")
    try:
        planned = viedit.plan(command, original, uid, expected, requested)
        output = build(original, planned)
    except viedit.Refusal as refusal:
        return _finish(result, refusal.reason, refusal.message)
    result["version_declaration"]["value"] = planned.lvsr_version

    output, checks, refused = _write_checked(
        result, path, original, st, output,
        lambda written: viedit.verify(original, written, planned), dry_run)
    if refused:
        return refused

    result["status"] = "dry-run" if dry_run else "edited"
    result["after_sha256"] = _sha256(output)
    result["size_after"] = len(output)
    result["changes"] = [{"heap": "BDHb", "tag": c.tag, "uid": c.uid, "offset": c.offset,
                          "removed_hex": c.before.hex(), "inserted_hex": c.after.hex()}
                         for c in planned.changes]
    result["change_list"] = viedit.change_list(command, planned)
    if command == viedit.REPLACE_PRIMITIVE:  # the replacement keeps the wires and their slots
        result["operands"] = heapnode.operand_sources(original, uid, viedit.PRIMITIVES[requested])
    task = viedit.accepted_task(command, path, uid, expected, requested, result["before_sha256"])
    if task:
        result["accepted_task"] = task
        result["coverage"] = (f"{task}: accepted offline contract (benchmark/writing/"
                              "vi-edit-draft-0321.md); native outcomes are a gap. The result is "
                              "the tool's self-check, not the task's checker.")
    result["version_declaration"]["preserved"] = checks["save_version_unchanged"]
    if not dry_run:
        result["edit_correctness"] = "unverified"
    result["message"] = ("would edit the VI; nothing written" if dry_run
                         else "VI edited; see limits")
    return result, EXIT_OK


def set_property_text(path, locator, expect_sha256, expect_text, new_text, dry_run=False,
                      splice=xmltext.splice):
    """Replace the text of exactly one Property in a `.lvproj` file (`Type="Int"`) or the
    `.lvlib` `NI.Lib.Version` text (`Type="Str"`).

    Returns `(result, exit_code)`. `splice` is injectable so tests can simulate a
    faulty write; the post-write check does not depend on it.
    """
    result = new_result(path, locator, expect_text, new_text)
    st, original, refused = _open_regular(result, path)
    if refused:
        return refused
    fam = family.detect(path, original[:16])
    result["family"] = fam["family"]
    if not fam["supported"]:
        result["gap"] = fam["gap"]
        return _finish(result, "unsupported-family", f"family {fam['family']!r} is not writable")

    # The hash check comes first, then the family scope, then the file structure (spec F4).
    # The family texts are set before the hash check so every refusal carries them.
    if fam["family"] == "lvlib":
        result["coverage"] = NO_COVERAGE_LVLIB
        result["limits"] = LIMITS + LIMITS_LVLIB
    if result["before_sha256"] != expect_sha256.lower():
        return _finish(result, "original-hash",
                       f"file sha256 {result['before_sha256']} != expected {expect_sha256}")
    spec = family.WRITE_SPECS[fam["family"]]
    if fam["family"] == "lvlib":
        if locator != family.LVLIB_LOCATOR:
            result["gap"] = family.LIBRARY_SCOPE_GAP
            return _finish(result, "lvlib-scope",
                           f"locator {locator!r} is not {family.LVLIB_LOCATOR!r}")
    try:
        target = xmltext.find_property(original, locator, expect_text, spec)
        result["version_declaration"]["value"] = target.lvversion
        xmltext.check_texts(expect_text, new_text, spec)
        if new_text == expect_text:
            raise xmltext.Refusal("no-op", "new text equals old text (W3 rejects no-op)")
    except xmltext.Refusal as refusal:
        if refusal.reason == "unknown-save-version":
            result["gap"] = ("limitation-unknown-save-version (benchmark/writing/method.json "
                             "matrix row limitation-unknown-save-version reason)")
        return _finish(result, refusal.reason, refusal.message)

    new = new_text.encode("utf-8")
    output = splice(original, target.start, target.end, new)
    output, checks, refused = _write_checked(
        result, path, original, st, output,
        lambda written: xmltext.verify(original, written, target, new, locator, new_text), dry_run)
    if refused:
        return refused

    if (result["before_sha256"] == WP1["original_sha256"] and locator == WP1["locator"]
            and expect_text == WP1["before"] and new_text == WP1["after"]):
        # Only a passed hash check and a passed write/self-check carry the label (review #1014 F1).
        result["accepted_task"] = "WP1-project-build-text"
        result["coverage"] = WP1_COVERAGE
    elif (fam["family"] == "lvlib" and result["before_sha256"] == WP2["original_sha256"]
          and locator == WP2["locator"] and expect_text == WP2["before"]
          and new_text == WP2["after"]):
        result["accepted_task"] = "WP2-library-version-text"
        result["coverage"] = WP2_COVERAGE
    result["status"] = "dry-run" if dry_run else "edited"
    result["after_sha256"] = _sha256(output)
    result["size_after"] = len(output)
    result["changes"] = [{
        "offset": target.start,
        "line": original.count(b"\n", 0, target.start) + 1,
        "removed_hex": original[target.start:target.end].hex(),
        "inserted_hex": new.hex(),
    }]
    result["version_declaration"]["preserved"] = checks["lvversion_unchanged"]
    if not dry_run:
        result["text_correctness"] = "unverified"
        result["root_version_declaration"] = "unverified"
    result["message"] = ("would replace the property text; nothing written" if dry_run
                         else "property text replaced; see limits")
    return result, EXIT_OK


def _restore(result, path, original, st, failed):
    try:
        _write_atomic(path, original, stat.S_IMODE(st.st_mode))
        restored = _read(path)
    except OSError as exc:
        return _finish(result, "restore-failed",
                       f"post-write checks {failed} failed and restoring the original failed: "
                       f"{exc}; before_sha256 identifies the original bytes")
    result["after_sha256"] = _sha256(restored)
    result["size_after"] = len(restored)
    if restored != original:
        return _finish(result, "restore-failed",
                       f"post-write checks {failed} failed and the restored file differs")
    result["restored"] = True
    return _finish(result, "post-write-verification",
                   f"post-write checks {failed} failed; original bytes restored")


class _UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise _UsageError(message)


def _sha256_arg(value):
    if not SHA256_HEX.fullmatch(value):
        raise argparse.ArgumentTypeError("expected 64 hexadecimal characters")
    return value


def _i32_text(value):
    """An integer as -?[0-9]+; the I32 range is checked with the request."""
    if not re.fullmatch(r"-?[0-9]+", value):
        raise argparse.ArgumentTypeError(f"invalid integer {value!r}")
    return int(value)


def _name_arg(value):
    if not 1 <= len(value) <= refindex.NAME_MAX:
        raise argparse.ArgumentTypeError(f"expected 1 to {refindex.NAME_MAX} characters")
    if any(ord(c) < 0x20 or ord(c) == 0x7F or c in "/\\" for c in value):
        raise argparse.ArgumentTypeError("expected no slash, backslash or control character")
    return value


def _typedef_arg(value):
    parts = value.split(":")
    if not (len(parts) <= typedefusers.MAX_PARTS and all(parts)):
        raise argparse.ArgumentTypeError(
            f"expected 1 to {typedefusers.MAX_PARTS} non-empty parts joined by ':'")
    return value


def _paging_arg(low, high=None):
    def parse(value):
        try:
            number = int(value)
        except ValueError:
            raise argparse.ArgumentTypeError(f"invalid integer {value!r}")
        if number < low or (high is not None and number > high):
            raise argparse.ArgumentTypeError(
                f"expected an integer from {low}" + (f" to {high}" if high else " up"))
        return number
    return parse


def _add_paging(p):
    p.add_argument("--under", metavar="LOCATOR-PREFIX", default=None,
                   help="list only the subtree of one element: /Root/Tag[n]/... with the "
                        "index on every step below the root (checked after the file)")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first outline entry to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, xmloutline.MAX_LIMIT),
                   default=xmloutline.DEFAULT_LIMIT,
                   help=f"entries per page, 1 to {xmloutline.MAX_LIMIT} (default "
                        f"{xmloutline.DEFAULT_LIMIT})")


def build_parser():
    parser = _Parser(prog="python3 -m lvagent",
                     description="Offline byte-exact edits of LabVIEW XML text artifacts and two "
                                 "edits of a binary .vi. "
                                 "Prints one JSON object. No LabVIEW is run.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("set-property-text",
                       help="replace the text of one Type=\"Int\" Property in a .lvproj file, or the "
                            ".lvlib NI.Lib.Version Str text")
    p.add_argument("file", help="working-copy .lvproj or .lvlib path (edited in place)")
    p.add_argument("--locator", required=True,
                   help="ElementTree path relative to the root, e.g. ./Item[@Name='X']/Property")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have before the edit")
    p.add_argument("--expect-text", required=True, help="current property text")
    p.add_argument("--new-text", required=True, help="new property text (-?[0-9]+ for .lvproj, n.n.n.n for .lvlib)")
    p.add_argument("--dry-run", action="store_true",
                   help="check everything and report the change without writing")
    p = sub.add_parser("read-xml-values",
                       help="read declared XML values at xml-positional-path locators")
    p.add_argument("file", help=".lvproj, .lvlib or .lvclass path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--locator", required=True, action="append",
                   help="/Root/Child[n]/.../@Attr, /.../text() or /.../text()/utf8-sha256 "
                        "(locator.scheme xml-positional-path)")
    p = sub.add_parser("read-xml-inventory",
                       help="read the values at every locator a development case cites")
    p.add_argument("file", help=".lvproj, .lvlib or .lvclass path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--case", required=True,
                   help="development case JSON; only artifact.sha256, artifact.path, "
                        "archive_member_chain, claim_id and locator expressions are read")
    p = sub.add_parser("read-xml-member-values",
                       help="read declared XML values at locators from one zip member")
    p.add_argument("file", help="zip container path (opened read-only, never extracted)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the container must have")
    p.add_argument("--member-index", required=True, type=int,
                   help="zero-based position of the member in the zip's entry order")
    p.add_argument("--member-path", required=True, help="name of the member at that index")
    p.add_argument("--expect-member-sha256", required=True, type=_sha256_arg,
                   help="sha256 the member bytes must have")
    p.add_argument("--locator", required=True, action="append",
                   help="/Root/Child[n]/.../@Attr, /.../text() or /.../text()/utf8-sha256 "
                        "(locator.scheme xml-positional-path)")
    p = sub.add_parser("read-xml-member-inventory",
                       help="read the values at every locator a development case cites, from "
                            "the case's zip member")
    p.add_argument("file", help="zip container path (opened read-only, never extracted)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the container must have")
    p.add_argument("--expect-member-sha256", required=True, type=_sha256_arg,
                   help="sha256 the member bytes must have (must equal the case's)")
    p.add_argument("--case", required=True,
                   help="development case JSON with a one-link archive_member_chain")
    p = sub.add_parser("read-xml-outline",
                       help="list every declared attribute and text value with its locator")
    p.add_argument("file", help=".lvproj, .lvlib or .lvclass path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    _add_paging(p)
    p = sub.add_parser("read-xml-member-outline",
                       help="list every declared attribute and text value with its locator, "
                            "from one zip member")
    p.add_argument("file", help="zip container path (opened read-only, never extracted)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the container must have")
    p.add_argument("--member-index", required=True, type=int,
                   help="zero-based position of the member in the zip's entry order")
    p.add_argument("--member-path", required=True, help="name of the member at that index")
    p.add_argument("--expect-member-sha256", required=True, type=_sha256_arg,
                   help="sha256 the member bytes must have")
    _add_paging(p)
    p = sub.add_parser("read-rsrc-inventory",
                       help="list the container blocks, declared save versions and clear-text "
                            "strings of a binary .vi/.vim/.ctl file")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first string to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, rsrcread.MAX_LIMIT),
                   default=rsrcread.DEFAULT_LIMIT,
                   help=f"strings per page, 1 to {rsrcread.MAX_LIMIT} (default "
                        f"{rsrcread.DEFAULT_LIMIT})")
    p = sub.add_parser("read-rsrc-member-inventory",
                       help="list the container blocks, declared save versions and clear-text "
                            "strings of one binary .vi/.vim/.ctl member of a zip container")
    p.add_argument("file", help="zip container path (opened read-only, never extracted)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the container must have")
    p.add_argument("--member-index", required=True, type=int,
                   help="zero-based position of the member in the zip's entry order")
    p.add_argument("--member-path", required=True, help="name of the member at that index")
    p.add_argument("--expect-member-sha256", required=True, type=_sha256_arg,
                   help="sha256 the member bytes must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first string to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, rsrcread.MAX_LIMIT),
                   default=rsrcread.DEFAULT_LIMIT,
                   help=f"strings per page, 1 to {rsrcread.MAX_LIMIT} (default "
                        f"{rsrcread.DEFAULT_LIMIT})")
    p = sub.add_parser("read-rsrc-compare",
                       help="compare the resources of two binary .vi/.vim/.ctl files: which "
                            "bytes differ, not what a difference means")
    p.add_argument("left", metavar="LEFT", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("right", metavar="RIGHT", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--expect-left-sha256", required=True, type=_sha256_arg,
                   help="sha256 LEFT must have")
    p.add_argument("--expect-right-sha256", required=True, type=_sha256_arg,
                   help="sha256 RIGHT must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first resource to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, rsrccompare.MAX_LIMIT),
                   default=rsrccompare.DEFAULT_LIMIT,
                   help=f"resources per page, 1 to {rsrccompare.MAX_LIMIT} (default "
                        f"{rsrccompare.DEFAULT_LIMIT})")
    p = sub.add_parser("read-heap-tree",
                       help="list the framed heap entries (offsets, tag ids, attributes, raw "
                            "body bytes) of the block diagram or front panel heap of a binary "
                            ".vi/.vim/.ctl file")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--heap", required=True, choices=heapread.HEAPS,
                   help="heap block to read: BDHb or FPHb (exact)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first entry to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, heapread.MAX_LIMIT),
                   default=heapread.DEFAULT_LIMIT,
                   help=f"entries per page, 1 to {heapread.MAX_LIMIT} (default "
                        f"{heapread.DEFAULT_LIMIT})")
    p = sub.add_parser("compare-heap-tree",
                       help="align the framed heap entries of two binary .vi/.vim/.ctl files "
                            "as a tree: which nodes are changed, only on one side or moved, "
                            "not what a difference means")
    p.add_argument("left", metavar="LEFT", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("right", metavar="RIGHT", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--heap", required=True, choices=heapcompare.HEAPS,
                   help="heap block to align: BDHb or FPHb (exact)")
    p.add_argument("--expect-left-sha256", required=True, type=_sha256_arg,
                   help="sha256 LEFT must have")
    p.add_argument("--expect-right-sha256", required=True, type=_sha256_arg,
                   help="sha256 RIGHT must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, heapcompare.MAX_LIMIT),
                   default=heapcompare.DEFAULT_LIMIT,
                   help=f"rows per page, 1 to {heapcompare.MAX_LIMIT} (default "
                        f"{heapcompare.DEFAULT_LIMIT})")
    p = sub.add_parser("read-heap-refs",
                       help="list the uid references of one heap of a binary .vi/.vim/.ctl file "
                            "(leaf entries with attribute -3 resolved to the open entry with "
                            "the same uid), not LabVIEW dataflow")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--heap", required=True, choices=heaprefs.HEAPS,
                   help="heap block to read: BDHb or FPHb (exact)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first reference to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, heaprefs.MAX_LIMIT),
                   default=heaprefs.DEFAULT_LIMIT,
                   help=f"references per page, 1 to {heaprefs.MAX_LIMIT} (default "
                        f"{heaprefs.DEFAULT_LIMIT})")
    p = sub.add_parser("read-heap-wires",
                       help="list the signals of the BDHb heap of a binary .vi/.vim/.ctl file "
                            "(terminals, nodes, objFlags and wire table bytes with a form "
                            "label), a byte rule, not LabVIEW wires")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--heap", required=True, choices=heapwires.HEAPS,
                   help="heap block to read: BDHb (exact)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first signal to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, heapwires.MAX_LIMIT),
                   default=heapwires.DEFAULT_LIMIT,
                   help=f"signals per page, 1 to {heapwires.MAX_LIMIT} (default "
                        f"{heapwires.DEFAULT_LIMIT})")
    p = sub.add_parser("read-heap-values",
                       help="decode the selected bodies of one heap of a binary .vi/.vim/.ctl "
                            "file (rectangles, TypeIDs, integers, constants) as the parser's "
                            "reading of bytes, not LabVIEW values")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--heap", required=True, choices=heapvalues.HEAPS,
                   help="heap block to read: BDHb or FPHb (exact)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--tag", choices=heapvalues.RULE_NAMES, default=None,
                   help="list only the rows of this tag name (default: all nine)")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, heapvalues.MAX_LIMIT),
                   default=heapvalues.DEFAULT_LIMIT,
                   help=f"rows per page, 1 to {heapvalues.MAX_LIMIT} (default "
                        f"{heapvalues.DEFAULT_LIMIT})")
    p.add_argument("--types", action="store_true",
                   help="add a type to every row: the descriptor an OF__typeDesc TypeID joins to "
                        "by the slice 16 rule, null for other rows")
    p = sub.add_parser("find-declared-references",
                       help="list the files of a manifest that declare a string equal to NAME "
                            "(declared strings, not resolved dependencies)")
    p.add_argument("name", metavar="NAME", type=_name_arg,
                   help="the string to find: 1 to 128 characters, no slash, backslash or "
                        "control character")
    p.add_argument("--manifest", required=True, metavar="PATH",
                   help='JSON file {"files": [{"path": ..., "sha256": ...}, ...]}, 1 to 2000 '
                        "files")
    p.add_argument("--ignore-case", action="store_true",
                   help="fold ASCII A-Z on both sides (default: case-sensitive)")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first hit to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, refindex.MAX_LIMIT),
                   default=refindex.DEFAULT_LIMIT,
                   help=f"hits per page, 1 to {refindex.MAX_LIMIT} (default "
                        f"{refindex.DEFAULT_LIMIT})")
    p = sub.add_parser("read-link-entries",
                       help="list the entries (ident, number, stored paths) of the linker blocks "
                            "LIvi, LIfp and LIbd of a binary .vi/.vim/.ctl file as stored, not "
                            "resolved dependencies")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first entry to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, linkinfo.MAX_LIMIT),
                   default=linkinfo.DEFAULT_LIMIT,
                   help=f"entries per page, 1 to {linkinfo.MAX_LIMIT} (default "
                        f"{linkinfo.DEFAULT_LIMIT})")
    p = sub.add_parser("read-type-list",
                       help="list the type descriptors of the VCTP block of a binary "
                            ".vi/.vim/.ctl file as stored (pylabview type-code labels), and "
                            "optionally join one heap typeid to a descriptor by pylabview's "
                            "rule, not LabVIEW's meaning")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--typeid", type=_paging_arg(0, typelist.MAX_TYPEID), default=None,
                   help="also resolve this heap typeid (0 to 4294967295) to a descriptor")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first descriptor to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, typelist.MAX_LIMIT),
                   default=typelist.DEFAULT_LIMIT,
                   help=f"descriptors per page, 1 to {typelist.MAX_LIMIT} (default "
                        f"{typelist.DEFAULT_LIMIT})")
    p = sub.add_parser("read-diagram-graph",
                       help="list the block diagram nodes of a binary .vi/.vim/.ctl file with "
                            "terminals, types, constants, labels, frames and signal peers, a "
                            "byte rule, not LabVIEW's meaning")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--heap", required=True, choices=heapgraph.HEAPS,
                   help="heap block to read: BDHb (exact)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first node, with --texts of the first comment, to return "
                        "(default 0)")
    p.add_argument("--limit", type=_paging_arg(1, heapgraph.MAX_LIMIT),
                   default=heapgraph.DEFAULT_LIMIT,
                   help=f"nodes, with --texts comments, per page, 1 to {heapgraph.MAX_LIMIT} "
                        f"(default {heapgraph.DEFAULT_LIMIT})")
    p.add_argument("--texts", action="store_true",
                   help="instead of the nodes, list the whole VI description and the whole "
                        "diagram comments")
    p.add_argument("--text-offset", type=_paging_arg(0), default=None,
                   help=f"with --texts: first byte of each text to return (default 0; "
                        f"{heapgraph.TEXT_WINDOW} bytes per call)")
    p = sub.add_parser("read-diagram-node",
                       help="show one block diagram node of a binary .vi/.vim/.ctl file with the "
                            "ends of its wires, across structure borders, a byte rule, not "
                            "LabVIEW's meaning")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    which = p.add_mutually_exclusive_group(required=True)
    which.add_argument("--uid", type=_paging_arg(0), default=None, help="node uid")
    which.add_argument("--at", type=_paging_arg(0), default=None,
                       help="node ordinal: the --offset of read-diagram-graph")
    p.add_argument("--slot", type=_paging_arg(0), default=None,
                   help="one terminal (default: every wired or constant one)")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first terminal row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, heapnode.MAX_LIMIT),
                   default=heapnode.DEFAULT_LIMIT,
                   help=f"terminal rows per page, 1 to {heapnode.MAX_LIMIT} (default "
                        f"{heapnode.DEFAULT_LIMIT})")
    p = sub.add_parser("read-connector-pane",
                       help="list the connected connector pane slots of a binary .vi/.vim/.ctl "
                            "file with label, type and direction, a byte rule, not LabVIEW's "
                            "meaning")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first slot row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, heappane.MAX_LIMIT),
                   default=heappane.DEFAULT_LIMIT,
                   help=f"rows per page, 1 to {heappane.MAX_LIMIT} (default "
                        f"{heappane.DEFAULT_LIMIT})")
    p = sub.add_parser("read-class-private-data",
                       help="list the fields of the private data of a .lvclass file, a byte "
                            "rule, not LabVIEW's meaning")
    p.add_argument("file", help=".lvclass path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first field row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, classdata.MAX_LIMIT),
                   default=classdata.DEFAULT_LIMIT,
                   help=f"rows per page, 1 to {classdata.MAX_LIMIT} (default "
                        f"{classdata.DEFAULT_LIMIT})")
    p = sub.add_parser("read-vi-settings",
                       help="list the VI settings in the LVSR block of a binary .vi/.vim/.ctl "
                            "file as stored, named only where the bytes corroborate the name, "
                            "not LabVIEW's meaning")
    p.add_argument("file", help=".vi, .vim or .ctl path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p = sub.add_parser("read-class-member-panes",
                       help="list the connector-pane copies a .lvclass file stores for its "
                            "members, a byte rule, not LabVIEW's meaning")
    p.add_argument("file", help=".lvclass path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first member row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, classpanes.MAX_LIMIT),
                   default=classpanes.DEFAULT_LIMIT,
                   help=f"rows per page, 1 to {classpanes.MAX_LIMIT} (default "
                        f"{classpanes.DEFAULT_LIMIT})")
    p = sub.add_parser("find-typedef-users",
                       help="list the files of a folder that use one typedef (stored names, not "
                            "resolved dependencies)")
    p.add_argument("folder", metavar="FOLDER", help="directory to search (opened read-only)")
    p.add_argument("--typedef", required=True, metavar="NAME", type=_typedef_arg,
                   help="qualified name A.lvlib:B.lvclass:C.ctl, or C.ctl for every owner")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first file row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, typedefusers.MAX_LIMIT),
                   default=typedefusers.DEFAULT_LIMIT,
                   help=f"file rows per page, 1 to {typedefusers.MAX_LIMIT} (default "
                        f"{typedefusers.DEFAULT_LIMIT})")
    p = sub.add_parser("find-needed-files",
                       help="list the files that a project, library, class or VI needs, from the "
                            "paths stored in the files")
    p.add_argument("root", metavar="ROOT", help="directory of the tree (opened read-only)")
    p.add_argument("subject", metavar="SUBJECT",
                   help="path under ROOT of a .lvproj, .lvlib, .lvclass, .vi, .vim, .vit, .ctl "
                        "or .ctt file")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, neededfiles.MAX_LIMIT),
                   default=neededfiles.DEFAULT_LIMIT,
                   help=f"rows per page, 1 to {neededfiles.MAX_LIMIT} (default "
                        f"{neededfiles.DEFAULT_LIMIT})")
    p = sub.add_parser("find-paths-broken-by-move",
                       help="list the stored paths that would stop leading to their file if one "
                            "file moved (nothing is moved)")
    p.add_argument("root", metavar="ROOT", help="directory of the tree (opened read-only)")
    p.add_argument("old", metavar="OLD", help="the file to move, a path under ROOT")
    p.add_argument("new", metavar="NEW", help="its new path under ROOT (must be free)")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, brokenpaths.MAX_LIMIT),
                   default=brokenpaths.DEFAULT_LIMIT,
                   help=f"rows per page, 1 to {brokenpaths.MAX_LIMIT} (default "
                        f"{brokenpaths.DEFAULT_LIMIT})")
    p = sub.add_parser("find-typedef-copies",
                       help="list the places that hold a typedef's items or fields without a link "
                            "(candidates by equal names, not proof)")
    p.add_argument("folder", metavar="FOLDER", help="directory to search (opened read-only)")
    p.add_argument("--definition", required=True, metavar="FILE",
                   help="the typedef file, inside or outside FOLDER")
    p.add_argument("--expect-sha256", required=True, metavar="HEX", type=_sha256_arg,
                   help="sha256 FILE must have")
    p.add_argument("--offset", type=_paging_arg(0), default=0,
                   help="index of the first row to return (default 0)")
    p.add_argument("--limit", type=_paging_arg(1, typedefcopies.MAX_LIMIT),
                   default=typedefcopies.DEFAULT_LIMIT,
                   help=f"rows per page, 1 to {typedefcopies.MAX_LIMIT} (default "
                        f"{typedefcopies.DEFAULT_LIMIT})")
    for command, text in (
            (projectitems.ADD, "add one VI Item to a folder of a .lvproj, after an anchor Item"),
            (projectitems.REMOVE, "remove one VI Item line from a folder of a .lvproj"),
            (projectitems.URL, "point one VI Item of a .lvproj folder at its moved file")):
        p = sub.add_parser(command, help=text)
        p.add_argument("file", help="working-copy .lvproj path (edited in place)")
        p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                       help="sha256 the file must have before the edit")
        p.add_argument("--folder", required=True,
                       help="Item names from the root to the parent folder, joined by '/'")
        if command != projectitems.ADD:
            p.add_argument("--item", required=True, help="Name of the Item in the folder")
        if command != projectitems.REMOVE:
            p.add_argument("--item-path", required=True,
                           help="the VI file, '/'-separated, relative to the project's folder")
        if command == projectitems.ADD:
            p.add_argument("--after", required=True,
                           help="Name of the anchor Item; the new line goes directly after it")
        p.add_argument("--dry-run", action="store_true",
                       help="check everything and report the change without writing")
    for command, text in zip(VI_COMMANDS, (
            "change the value of one I32 block-diagram constant of a .vi",
            "replace one Add function of a .vi by Subtract")):
        p = sub.add_parser(command, help=text)
        p.add_argument("file", help="working-copy .vi path (edited in place)")
        p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                       help="sha256 the file must have before the edit")
        p.add_argument("--uid", required=True, type=_paging_arg(0),
                       help="uid of the constant's dco" if command == viedit.SET_CONSTANT
                       else "uid of the function node")
        if command == viedit.SET_CONSTANT:
            p.add_argument("--expect-value", required=True, type=_i32_text, dest="expected",
                           help="value the constant holds now")
            p.add_argument("--new-value", required=True, type=_i32_text, dest="requested",
                           help="new value (-?[0-9]+, I32)")
        else:
            p.add_argument("--expect-function", required=True, dest="expected",
                           help="function the node is now (add)")
            p.add_argument("--new-function", required=True, dest="requested",
                           help="function it becomes (subtract)")
        p.add_argument("--dry-run", action="store_true",
                       help="check everything and report the change without writing")
    return parser


def _new_read_result(command, path=None, **kinds):
    """A read result; the compare and index commands carry their own limits text."""
    if command in COMPARE_COMMANDS:
        return rsrccompare.new_compare_result(command, path)
    if command in HEAP_COMPARE_COMMANDS:
        return heapcompare.new_compare_result(command, path)
    if command in HEAP_REFS_COMMANDS:
        return heaprefs.new_refs_result(command, path)
    if command in HEAP_WIRES_COMMANDS:
        return heapwires.new_wires_result(command, path)
    if command in HEAP_VALUES_COMMANDS:
        return heapvalues.new_values_result(command, path)
    if command in INDEX_COMMANDS:
        return refindex.new_index_result(command, path)
    if command in TYPEDEF_USER_COMMANDS:
        return typedefusers.new_users_result(command, path)
    if command in NEEDED_FILE_COMMANDS:
        return neededfiles.new_needed_result(command, path)
    if command in BROKEN_PATH_COMMANDS:
        return brokenpaths.new_broken_result(command, path)
    if command in TYPEDEF_COPY_COMMANDS:
        return typedefcopies.new_copies_result(command, path)
    if command in LINK_COMMANDS:
        return linkinfo.new_link_result(command, path)
    if command in TYPE_COMMANDS:
        return typelist.new_type_result(command, path)
    if command in GRAPH_COMMANDS:
        return heapgraph.new_graph_result(command, path)
    if command in NODE_COMMANDS:
        return heapnode.new_node_result(command, path)
    if command in PANE_COMMANDS:
        return heappane.new_pane_result(command, path)
    if command in CLASS_DATA_COMMANDS:
        return classdata.new_class_result(command, path)
    if command in MEMBER_PANE_COMMANDS:
        return classpanes.new_panes_result(command, path)
    if command in SETTINGS_COMMANDS:
        return visettings.new_settings_result(command, path)
    return xmlread.new_result(command, path, **kinds)


def _emit(result):
    sys.stdout.write(json.dumps(result, indent=2) + "\n")


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    try:
        args = build_parser().parse_args(argv)
        if getattr(args, "text_offset", None) is not None and not args.texts:
            raise _UsageError("--text-offset needs --texts")
    except _UsageError as exc:
        if argv and argv[0] in READ_COMMANDS:
            result, code = xmlread._finish(
                _new_read_result(argv[0], member=argv[0] in MEMBER_COMMANDS,
                                 outline=argv[0] in OUTLINE_COMMANDS,
                                 rsrc=argv[0] in RSRC_COMMANDS,
                                 heap=argv[0] in HEAP_COMMANDS), "usage", str(exc))
        elif argv and argv[0] in ITEM_COMMANDS:
            result, code = _finish(new_item_result(argv[0]), "usage", str(exc))
        elif argv and argv[0] in VI_COMMANDS:
            result, code = _finish(new_vi_result(argv[0]), "usage", str(exc))
        else:
            result, code = _finish(new_result(), "usage", str(exc))
        _emit(result)
        return code
    if args.command in READ_COMMANDS:
        member = args.command in MEMBER_COMMANDS
        try:
            if args.command in INDEX_COMMANDS:
                result, code = refindex.find_declared_references(
                    args.command, args.name, args.manifest, args.ignore_case, args.offset,
                    args.limit)
            elif args.command in TYPEDEF_USER_COMMANDS:
                result, code = typedefusers.find_typedef_users(
                    args.command, args.folder, args.typedef, args.offset, args.limit)
            elif args.command in NEEDED_FILE_COMMANDS:
                result, code = neededfiles.find_needed_files(
                    args.command, args.root, args.subject, args.offset, args.limit)
            elif args.command in BROKEN_PATH_COMMANDS:
                result, code = brokenpaths.find_paths_broken_by_move(
                    args.command, args.root, args.old, args.new, args.offset, args.limit)
            elif args.command in TYPEDEF_COPY_COMMANDS:
                result, code = typedefcopies.find_typedef_copies(
                    args.command, args.folder, args.definition, args.expect_sha256, args.offset,
                    args.limit)
            elif args.command in HEAP_COMMANDS:
                result, code = heapread.read_heap_tree(
                    args.command, args.file, args.heap, args.expect_sha256, args.offset,
                    args.limit)
            elif args.command in HEAP_REFS_COMMANDS:
                result, code = heaprefs.read_heap_refs(
                    args.command, args.file, args.heap, args.expect_sha256, args.offset,
                    args.limit)
            elif args.command in HEAP_WIRES_COMMANDS:
                result, code = heapwires.read_heap_wires(
                    args.command, args.file, args.heap, args.expect_sha256, args.offset,
                    args.limit)
            elif args.command in HEAP_VALUES_COMMANDS:
                result, code = heapvalues.read_heap_values(
                    args.command, args.file, args.heap, args.tag, args.expect_sha256,
                    args.offset, args.limit, types=args.types)
            elif args.command in LINK_COMMANDS:
                result, code = linkinfo.read_link_entries(
                    args.command, args.file, args.expect_sha256, args.offset, args.limit)
            elif args.command in TYPE_COMMANDS:
                result, code = typelist.read_type_list(
                    args.command, args.file, args.expect_sha256, args.typeid, args.offset,
                    args.limit)
            elif args.command in GRAPH_COMMANDS:
                result, code = heapgraph.read_diagram_graph(
                    args.command, args.file, args.heap, args.expect_sha256, args.offset,
                    args.limit, args.texts, args.text_offset or 0)
            elif args.command in NODE_COMMANDS:
                result, code = heapnode.read_diagram_node(
                    args.command, args.file, args.expect_sha256, args.uid, args.at, args.slot,
                    args.offset, args.limit)
            elif args.command in PANE_COMMANDS:
                result, code = heappane.read_connector_pane(
                    args.command, args.file, args.expect_sha256, args.offset, args.limit)
            elif args.command in CLASS_DATA_COMMANDS:
                result, code = classdata.read_class_private_data(
                    args.command, args.file, args.expect_sha256, args.offset, args.limit)
            elif args.command in MEMBER_PANE_COMMANDS:
                result, code = classpanes.read_class_member_panes(
                    args.command, args.file, args.expect_sha256, args.offset, args.limit)
            elif args.command in SETTINGS_COMMANDS:
                result, code = visettings.read_vi_settings(
                    args.command, args.file, args.expect_sha256)
            elif args.command in HEAP_COMPARE_COMMANDS:
                result, code = heapcompare.read_heap_compare(
                    args.command, args.left, args.right, args.heap, args.expect_left_sha256,
                    args.expect_right_sha256, args.offset, args.limit)
            elif args.command in COMPARE_COMMANDS:
                result, code = rsrccompare.read_rsrc_compare(
                    args.command, args.left, args.right, args.expect_left_sha256,
                    args.expect_right_sha256, args.offset, args.limit)
            elif args.command == "read-rsrc-member-inventory":
                result, code = xmlmember.read_member(
                    args.command, args.file, args.expect_sha256, args.expect_member_sha256,
                    args.member_index, args.member_path, rsrc=True, offset=args.offset,
                    limit=args.limit)
            elif args.command in RSRC_COMMANDS:
                result, code = rsrcread.read_rsrc_inventory(args.command, args.file,
                                                            args.expect_sha256, args.offset,
                                                            args.limit)
            elif args.command == "read-xml-outline":
                result, code = xmloutline.read_outline(args.command, args.file,
                                                       args.expect_sha256, args.offset,
                                                       args.limit, args.under)
            elif args.command == "read-xml-member-outline":
                result, code = xmloutline.read_member_outline(
                    args.command, args.file, args.expect_sha256, args.expect_member_sha256,
                    args.member_index, args.member_path, args.offset, args.limit,
                    args.under)
            elif member:
                result, code = xmlmember.read_member(
                    args.command, args.file, args.expect_sha256, args.expect_member_sha256,
                    getattr(args, "member_index", None), getattr(args, "member_path", None),
                    getattr(args, "locator", None), getattr(args, "case", None))
            else:
                result, code = xmlread.read_xml(args.command, args.file, args.expect_sha256,
                                                getattr(args, "locator", None),
                                                getattr(args, "case", None))
        except Exception as exc:  # report, never a traceback in place of JSON
            result, code = xmlread._finish(
                _new_read_result(args.command, getattr(args, "file", None)
                                 or getattr(args, "manifest", None)
                                 or getattr(args, "folder", None), member=member,
                                 outline=args.command in OUTLINE_COMMANDS,
                                 rsrc=args.command in RSRC_COMMANDS,
                                 heap=args.command in HEAP_COMMANDS),
                "internal", f"{type(exc).__name__}: {exc}")
        _emit(result)
        return code
    if args.command in ITEM_COMMANDS:
        request = {name: getattr(args, name, None)
                   for name in ("folder", "item", "item_path", "after")}
        try:
            result, code = edit_project_item(args.command, args.file, args.expect_sha256,
                                             dry_run=args.dry_run, **request)
        except Exception as exc:  # report, never a traceback in place of JSON
            result, code = _finish(new_item_result(args.command, args.file, **request),
                                   "internal", f"{type(exc).__name__}: {exc}")
        _emit(result)
        return code
    if args.command in VI_COMMANDS:
        request = (args.uid, args.expected, args.requested)
        try:
            result, code = edit_vi(args.command, args.file, args.expect_sha256, *request,
                                   dry_run=args.dry_run)
        except Exception as exc:  # report, never a traceback in place of JSON
            result, code = _finish(new_vi_result(args.command, args.file, *request),
                                   "internal", f"{type(exc).__name__}: {exc}")
        _emit(result)
        return code
    try:
        result, code = set_property_text(args.file, args.locator, args.expect_sha256,
                                         args.expect_text, args.new_text, args.dry_run)
    except Exception as exc:  # report, never a traceback in place of JSON
        result, code = _finish(new_result(args.file, args.locator, args.expect_text,
                                          args.new_text),
                               "internal", f"{type(exc).__name__}: {exc}")
    _emit(result)
    return code
