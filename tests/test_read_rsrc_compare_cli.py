"""C11-C15: envelope, read-only, `usage`, slice 1-5 unchanged and docs of `read-rsrc-compare`.

Spec: docs/research/0262-reading-slice6-spec.md. All [fix]: owner fixtures and synthetic bytes
only; nothing here needs the prepared cache.
"""
import ast
import contextlib
import hashlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

import read_support as rs
import rsrc_support as su

from lvagent import cli

LEFT = su.FIXTURES / "add-normal.vi"
RIGHT = su.FIXTURES / "add-separate.vi"
SRC = su.REPO / "src" / "lvagent"
NOTE = ("differing_bytes counts byte positions that differ; data that shifted position counts "
        "as many bytes: it is a positional count, not a count of edits")


class Envelope(su.CompareWorkspace, unittest.TestCase):
    """C11: every kind of result carries the 17-field object and no native claim."""

    def setUp(self):
        self.setUpWorkspace()
        self.pins = su.pins()

    def test_c11_success_refusal_and_usage_results(self):
        good = self.write("good.vi", su.build(su.CONTROL_BLOCKS))
        short = self.write("short.vi", b"x" * 40)
        results = [
            self.run_compare(LEFT, RIGHT, code=0, reason=None, status="read"),
            self.run_compare(good, LEFT, su.WRONG, None, code=2, reason="original-hash",
                             status="refused"),
            self.run_compare(short, LEFT, code=2, reason="rsrc-bad-magic", status="refused"),
            self.run_compare(self.write("x.lvproj", b"<Project/>"), LEFT, su.WRONG, None, code=3,
                             reason="unsupported-family", status="refused"),
            self.run_compare(self.work / "missing.vi", LEFT, su.WRONG, None, code=1,
                             reason="path-not-regular-file", status="error"),
            self.run_compare(LEFT, RIGHT, None, None, "--limit", "0", code=1, reason="usage",
                             status="error"),
            self.run_compare(good, good, code=0, reason=None, status="read"),
        ]
        self.assertIsNotNone(results[0]["rsrc"])
        self.assertTrue(all(r["rsrc"] is None for r in results[1:6]))
        self.assertEqual(results[0]["message"], "resource comparison listed as stored; see limits")
        self.assertIsNone(results[0]["gap"])
        self.assertEqual(results[0]["family"], "rsrc-binary")
        compare = results[0]["rsrc"]["compare"]
        self.assertEqual(compare["note"], NOTE)
        self.assertEqual(compare["left"]["path"], str(LEFT))
        self.assertEqual(compare["right"]["path"], str(RIGHT))

    def test_c11_every_compare_result_carries_the_compare_limits(self):
        reasons = {}
        for argv in (su.compare_argv(LEFT, RIGHT),
                     su.compare_argv(LEFT, RIGHT, su.WRONG),
                     su.compare_argv(LEFT, RIGHT, None, None, "--limit", "0"),
                     [su.COMPARE]):
            code, out, _ = su.run_main_checked(argv)
            result = json.loads(out)
            self.assert_compare_no_native_claim(result)
            reasons[result["reason"]] = code
        self.assertEqual(reasons, {None: 0, "original-hash": 2, "usage": 1})

    def test_c11_internal_error_keeps_the_compare_envelope(self):
        with mock.patch("lvagent.rsrccompare.read_rsrc_compare", side_effect=RuntimeError("boom")):
            code, out, _ = su.run_main_checked(su.compare_argv(LEFT, RIGHT))
        result = json.loads(out)
        self.assertEqual((code, result["status"], result["reason"]), (1, "error", "internal"))
        self.assertIn("RuntimeError: boom", result["message"])
        self.assert_compare_no_native_claim(result)

    def test_c11_inventory_results_keep_the_slice_5_limits(self):
        code, result = su.read_inventory(LEFT)
        self.assertEqual(code, 0)
        self.assert_rsrc_no_native_claim(result)
        self.assertNotIn("which bytes differ", result["limits"])
        self.assertEqual(list(result["rsrc"]), su.RSRC_KEYS)


class ReadOnly(su.CompareWorkspace, unittest.TestCase):
    """C12 [fix]: nothing is written, only LEFT and RIGHT are opened, no forbidden import."""

    def setUp(self):
        self.setUpWorkspace()

    def test_c12_fixtures_are_not_touched(self):
        before = rs.listing(su.FIXTURES)
        hashes = {p: rs.sha256_file(p) for p in sorted(su.FIXTURES.iterdir())}
        for left, right, *_ in su.PAIRS:
            self.run_compare(su.FIXTURES / (left + ".vi"), su.FIXTURES / (right + ".vi"), code=0,
                             reason=None, status="read")
        self.assertEqual(rs.listing(su.FIXTURES), before)
        self.assertEqual({p: rs.sha256_file(p) for p in sorted(su.FIXTURES.iterdir())}, hashes)
        self.assertEqual(self.sentinel.read_bytes(), b"sentinel")

    def test_c12_only_left_and_right_are_opened_in_rb(self):
        code, _, spy = su.run_main_checked(su.compare_argv(LEFT, RIGHT), [LEFT, RIGHT])
        self.assertEqual(code, 0)
        # the interpreter itself may stat or open unrelated files (locale data): only the
        # repository's own paths are listed
        repo = str(su.REPO)
        self.assertEqual(sorted(o for o in spy.opened if o[0].startswith(repo)),
                         sorted([(str(LEFT), "rb"), (str(RIGHT), "rb")]))
        self.assertEqual(sorted(p for p in spy.statted if p.startswith(repo)),
                         sorted([str(LEFT), str(RIGHT)]))

    def test_c12_tmpdir_check_is_effective_in_process(self):
        """Finding 2 of #1168: `tempfile` caches its directory, so the variable alone checks nothing."""
        tempfile.gettempdir()
        cached = tempfile.tempdir
        self.assertIsNotNone(cached)
        with self.assertRaises(AssertionError):
            with su.empty_tmpdir() as scratch:
                self.assertEqual(os.path.dirname(tempfile.mkstemp()[1]), str(scratch))
        self.assertEqual(tempfile.tempdir, cached)
        with su.empty_tmpdir() as scratch:
            self.assertEqual(tempfile.gettempdir(), str(scratch))
        # a command that created a temporary file would fail the in-process check
        real = cli.main

        def leaky(argv):
            tempfile.mkstemp()
            return real(argv)
        with mock.patch("lvagent.cli.main", leaky), self.assertRaises(AssertionError):
            su.run_main_checked(su.compare_argv(LEFT, RIGHT))

    def test_c12_source_imports_no_binary_reader_library(self):
        banned = ("pylavi", "pylabview", "inspect_vi", "pair_diff")
        for path in sorted(SRC.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""] + [a.name for a in node.names]
                for name in names:
                    self.assertFalse(any(b in name for b in banned), (path.name, name))

    def test_c12_import_sets_of_the_two_rsrc_modules(self):
        def imports(name):
            tree = ast.parse((SRC / name).read_text(encoding="utf-8"))
            found = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)
                     for a in n.names}
            return found | {n.module.split(".")[0] for n in ast.walk(tree)
                            if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imports("rsrcread.py"), {"hashlib", "os", "stat", "struct", "lvagent"})
        self.assertEqual(imports("rsrccompare.py"), {"hashlib", "os", "stat", "lvagent"})
        self.assertNotIn("re", imports("rsrcread.py") | imports("rsrccompare.py"))


class Usage(unittest.TestCase):
    """C13: every `usage` trigger, with neither file opened or stat-ed."""

    def setUp(self):
        self.h1 = su.pins()["add-normal.vi"]
        self.h2 = su.pins()["add-separate.vi"]
        self.base = [su.COMPARE, str(LEFT), str(RIGHT), "--expect-left-sha256", self.h1,
                     "--expect-right-sha256", self.h2]

    def call(self, argv):
        before = rs.listing(su.FIXTURES)
        with su.OpenSpy() as spy, contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()):
            code = cli.main(argv)
        self.assertEqual(rs.listing(su.FIXTURES), before)
        return code, out.getvalue(), spy

    def assert_usage(self, argv):
        code, out, spy = self.call(argv)
        self.assertEqual(code, 1, argv)
        result = json.loads(out)
        self.assertEqual(out, json.dumps(result, indent=2) + "\n")
        self.assertEqual(set(result), su.RSRC_FIELDS)
        self.assertEqual((result["command"], result["status"], result["reason"]),
                         (su.COMPARE, "error", "usage"))
        self.assertEqual((result["rsrc"], result["values"], result["sha256"], result["size"],
                          result["path"]), (None, [], None, None, None))
        self.assertIsNone(result["case"])
        self.assertIsNone(result["root"])
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertTrue(all(v == "unexecuted" for k, v in result["native"].items()
                            if k != "save_version"))
        self.assertEqual(result["native"]["save_version"], "unverified")
        for words in su.COMPARE_WORDS:
            self.assertIn(words, result["limits"])
        self.assertNotIn(result["status"], ("correct", "MET"))
        for path in (LEFT, RIGHT):
            self.assertFalse(spy.touched(path), (path, argv))

    def test_c13_one_extra_argument_at_a_time(self):
        digits = "0" * 64
        for extra in (["--expect-sha256", digits], ["--case", "X"], ["--locator", "L"],
                      ["--under", "/P"], ["--member-index", "0"], ["--member-path", "p"],
                      ["--expect-member-sha256", digits], ["--limit", "0"], ["--limit", "1001"],
                      ["--limit", "x"], ["--limit", "1.5"], ["--offset", "-1"],
                      ["--offset", "x"], ["--offset", "1.5"], ["--bogus"]):
            with self.subTest(extra):
                self.assert_usage(self.base + extra)

    def test_c13_missing_or_malformed_required_arguments(self):
        for drop in ("--expect-left-sha256", "--expect-right-sha256"):
            argv = list(self.base)
            i = argv.index(drop)
            with self.subTest(drop):
                self.assert_usage(argv[:i] + argv[i + 2:])
        for flag in ("--expect-left-sha256", "--expect-right-sha256"):
            for bad in ("abc", "a" * 63, "a" * 65, "g" * 64, ""):
                argv = list(self.base)
                argv[argv.index(flag) + 1] = bad
                with self.subTest(f"{flag} {bad!r}"):
                    self.assert_usage(argv)
        self.assert_usage([su.COMPARE, str(RIGHT), "--expect-left-sha256", self.h1,
                           "--expect-right-sha256", self.h2])
        self.assert_usage([su.COMPARE, str(LEFT), "--expect-left-sha256", self.h1,
                           "--expect-right-sha256", self.h2])
        self.assert_usage([su.COMPARE])

    def test_c13_usage_comes_before_the_path_check(self):
        self.assert_usage([su.COMPARE, "no/such/left.vi", str(RIGHT), "--expect-left-sha256",
                           self.h1, "--expect-right-sha256", self.h2, "--case", "X"])

    def test_c13_upper_case_hash_is_not_usage(self):
        argv = list(self.base)
        argv[argv.index("--expect-left-sha256") + 1] = self.h1.upper()
        code, out, _ = self.call(argv)
        result = json.loads(out)
        self.assertEqual((code, result["status"], result["reason"]), (0, "read", None))
        self.assertEqual(set(result), su.RSRC_FIELDS)


class SliceOneToFiveUnchanged(unittest.TestCase):
    """C14: the XML readers and the inventory give the same results as before."""

    VALUES = "918365501cec36f39f8076ef0152f18bed9fde62dcddfb976d8ddaf0732400ce"
    OUTLINE = "c6e32d0b539b2b6d060e539df91221e0aa560d6c3c91e2d13193d05cde351893"
    FIXTURE_REL = "docs/research/poc/pair/fixtures/add-separate.vi"

    def stdout_of(self, *args):
        sha = su.pins()["add-separate.vi"]
        proc = rs.run_cli(args[0], self.FIXTURE_REL, "--expect-sha256", sha, *args[1:])
        self.assertEqual(proc.returncode, 3)
        return proc.stdout

    def test_c14_read_xml_commands_on_a_vi_are_unchanged(self):
        for locator in ("/Project/Item[1]/@Name", "/Root", "/x/@a"):
            out = self.stdout_of("read-xml-values", "--locator", locator)
            self.assertEqual((hashlib.sha256(out).hexdigest(), len(out)), (self.VALUES, 1380))
        for extra in ((), ("--under", "/Project")):
            out = self.stdout_of("read-xml-outline", *extra)
            self.assertEqual((hashlib.sha256(out).hexdigest(), len(out)), (self.OUTLINE, 1536))

    def test_c14_inventory_of_the_owner_files_has_the_v1_digests(self):
        pinned = su.pins()
        for name, (size, blocks, types, digest) in su.OWNER.items():
            with self.subTest(name):
                code, result = su.read_inventory(su.FIXTURES / name, pinned[name])
                self.assertEqual((code, result["status"], result["size"]), (0, "read", size))
                self.assertEqual(len(result["rsrc"]["blocks"]), blocks)
                self.assertEqual(su.blocks_digest(result["rsrc"]["blocks"]), digest)
                self.assertEqual(result["rsrc"]["container"]["type_count"], types)
                self.assertEqual(set(result), su.RSRC_FIELDS)

    def test_c14_slice_1_to_4_commands_keep_their_field_sets(self):
        code, result = rs.run_json("read-xml-values", str(rs.PROJECT), "--expect-sha256",
                                   rs.PROJECT_SHA256, "--locator", "/Project/@LVVersion")
        self.assertEqual((code, set(result)), (0, rs.FIELDS))
        code, result = rs.run_json("read-xml-outline", str(rs.PROJECT), "--expect-sha256",
                                   rs.PROJECT_SHA256)
        self.assertEqual((code, set(result)), (0, rs.FIELDS | {"outline"}))
        self.assertIn("No LabVIEW was run", result["limits"])
        self.assertNotIn("which bytes differ", result["limits"])


class Docs(unittest.TestCase):
    """C15."""

    def test_c15_cli_md_has_a_slice_6_section(self):
        text = (su.REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        section = text[text.index("## Reading slice 6"):]
        for word in (su.COMPARE, "rsrc-block-overlap", "0262-reading-slice6-spec.md",
                     su.SPEC6_SHA256, "--expect-left-sha256", "--expect-right-sha256", "--offset",
                     "--limit", "not what a difference means", "left: ", "right: "):
            self.assertIn(word, section)
        slice5 = text[text.index("## Reading slice 5"):text.index("## Reading slice 6")]
        self.assertIn("rsrc-block-overlap", slice5)

    def test_c15_help_names_the_command_and_its_options(self):
        top = rs.run_cli("--help").stdout.decode()
        self.assertIn(su.COMPARE, top)
        sub = rs.run_cli(su.COMPARE, "--help")
        self.assertEqual(sub.returncode, 0)
        for word in ("LEFT", "RIGHT", "--expect-left-sha256", "--expect-right-sha256", "--offset",
                     "--limit"):
            self.assertIn(word, sub.stdout.decode())
        for word in ("--under", "--case", "--locator", "--member"):
            self.assertNotIn(word, sub.stdout.decode())


if __name__ == "__main__":
    unittest.main()
