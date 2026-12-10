"""`python3 -m lvagent set-property-text` and the read-xml-* readers: argparse, the JSON result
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

from lvagent import family, xmlread, xmltext

EXIT_OK, EXIT_ERROR, EXIT_REFUSED, EXIT_UNSUPPORTED = 0, 1, 2, 3
READ_COMMANDS = ("read-xml-values", "read-xml-inventory")

# WP1-project-build-text text_contract (benchmark/writing/method.json:627-653).
# Used only to label coverage; offsets always come from the parsed input.
WP1 = {
    "original_sha256": "1d5e140df788ce1f91c89241bbdb1227c5e4cc6fdf6efbbd820974bbe6082dcf",
    "locator": ("./Item[@Name='My Computer']/Item[@Name='Build Specifications']"
                "/Item[@Name='AF PPL']/Property[@Name='Bld_version.build']"),
    "before": "2",
    "after": "3",
}
WP1_COVERAGE = (
    "WP1-project-build-text: accepted offline text contract (benchmark/writing/method.json:"
    "627-653); design only, text key proposed-awaiting-separate-check, native outcomes are a gap.")
NO_COVERAGE = (
    "no accepted check: .lvproj modification beyond WP1's one property is an uncovered gap "
    "(family-04, benchmark/writing/method.json:838); this result is the tool's self-check only.")
LIMITS = (
    "No LabVIEW was run. Native validity, dependency resolution, build effect, behaviour and "
    "native save version are unexecuted/unverified (limitation-missing-runtime, "
    "benchmark/writing/method.json:859). LVVersion is a declaration, not save-version authority.")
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
                               dir=os.path.dirname(os.path.abspath(path)))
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


def set_property_text(path, locator, expect_sha256, expect_text, new_text, dry_run=False,
                      splice=xmltext.splice):
    """Replace the text of exactly one `Type="Int"` Property in a `.lvproj` file.

    Returns `(result, exit_code)`. `splice` is injectable so tests can simulate a
    faulty write; the post-write check does not depend on it.
    """
    result = new_result(path, locator, expect_text, new_text)
    try:
        st = os.lstat(path)
    except OSError as exc:
        return _finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return _finish(result, "path-not-regular-file",
                       "path is not a regular file (symlinks and directories are refused)")
    original = _read(path)
    result["before_sha256"] = _sha256(original)
    result["size_before"] = len(original)

    fam = family.detect(path, original[:16])
    result["family"] = fam["family"]
    if not fam["supported"]:
        result["gap"] = fam["gap"]
        return _finish(result, "unsupported-family", f"family {fam['family']!r} is not writable")

    if result["before_sha256"] != expect_sha256.lower():
        return _finish(result, "original-hash",
                       f"file sha256 {result['before_sha256']} != expected {expect_sha256}")
    try:
        target = xmltext.find_int_property(original, locator, expect_text)
        result["version_declaration"]["value"] = target.lvversion
        xmltext.check_new_int_text(new_text)
        if new_text == expect_text:
            raise xmltext.Refusal("no-op", "new text equals old text (W3 rejects no-op)")
    except xmltext.Refusal as refusal:
        if refusal.reason == "unknown-save-version":
            result["gap"] = "limitation-unknown-save-version (benchmark/writing/method.json:863)"
        return _finish(result, refusal.reason, refusal.message)

    new = new_text.encode("utf-8")
    output = splice(original, target.start, target.end, new)
    if not dry_run:
        try:
            _write_atomic(path, output, stat.S_IMODE(st.st_mode))
        except OSError as exc:
            return _finish(result, "write-failed", f"write failed, file not replaced: {exc}")
        try:
            output = _read(path)
        except OSError as exc:
            return _restore(result, path, original, st, [f"re-read: {exc}"])

    checks = xmltext.verify(original, output, target, new, locator, new_text)
    result["self_check"]["performed"] = True
    result["self_check"]["checks"] = checks
    if not all(checks.values()):
        failed = sorted(name for name, ok in checks.items() if not ok)
        if dry_run:
            return _finish(result, "post-write-verification",
                           f"computed output failed checks {failed}; nothing written")
        return _restore(result, path, original, st, failed)

    if (result["before_sha256"] == WP1["original_sha256"] and locator == WP1["locator"]
            and expect_text == WP1["before"] and new_text == WP1["after"]):
        # Only a passed hash check and a passed write/self-check carry the label (review #1014 F1).
        result["accepted_task"] = "WP1-project-build-text"
        result["coverage"] = WP1_COVERAGE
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


def build_parser():
    parser = _Parser(prog="python3 -m lvagent",
                     description="Offline byte-exact edits of LabVIEW XML text artifacts. "
                                 "Prints one JSON object. No LabVIEW is run.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("set-property-text",
                       help="replace the text of one Type=\"Int\" Property in a .lvproj file")
    p.add_argument("file", help="working-copy .lvproj path (edited in place)")
    p.add_argument("--locator", required=True,
                   help="ElementTree path relative to the root, e.g. ./Item[@Name='X']/Property")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have before the edit")
    p.add_argument("--expect-text", required=True, help="current property text")
    p.add_argument("--new-text", required=True, help="new property text (-?[0-9]+)")
    p.add_argument("--dry-run", action="store_true",
                   help="check everything and report the change without writing")
    p = sub.add_parser("read-xml-values",
                       help="read declared XML values at xml-positional-path locators")
    p.add_argument("file", help=".lvproj, .lvlib or .lvclass path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--locator", required=True, action="append",
                   help="/Root/Child[n]/.../@Attr, /.../text() or /.../text()/utf8-sha256")
    p = sub.add_parser("read-xml-inventory",
                       help="read the values at every locator a development case cites")
    p.add_argument("file", help=".lvproj, .lvlib or .lvclass path (opened read-only)")
    p.add_argument("--expect-sha256", required=True, type=_sha256_arg,
                   help="sha256 the file must have")
    p.add_argument("--case", required=True,
                   help="development case JSON; only artifact.sha256, artifact.path, "
                        "archive_member_chain, claim_id and locator expressions are read")
    return parser


def _emit(result):
    sys.stdout.write(json.dumps(result, indent=2) + "\n")


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    try:
        args = build_parser().parse_args(argv)
    except _UsageError as exc:
        if argv and argv[0] in READ_COMMANDS:
            result, code = xmlread._finish(xmlread.new_result(argv[0]), "usage", str(exc))
        else:
            result, code = _finish(new_result(), "usage", str(exc))
        _emit(result)
        return code
    if args.command in READ_COMMANDS:
        try:
            result, code = xmlread.read_xml(args.command, args.file, args.expect_sha256,
                                            getattr(args, "locator", None),
                                            getattr(args, "case", None))
        except Exception as exc:  # report, never a traceback in place of JSON
            result, code = xmlread._finish(xmlread.new_result(args.command, args.file),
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
