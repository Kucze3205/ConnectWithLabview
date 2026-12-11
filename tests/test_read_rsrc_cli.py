"""V9-V14: envelope, paging, read-only, slice 1-4 unchanged, docs and `usage` (spec 0259).

All [fix]: owner fixtures and synthetic bytes only; nothing here needs the prepared cache.
"""
import ast
import builtins
import contextlib
import hashlib
import io
import json
import os
import unittest
from unittest import mock

import read_support as rs
import rsrc_support as su

from lvagent import cli, family

FIXTURE = su.FIXTURES / "add-separate.vi"
FIXTURE_REL = "docs/research/poc/pair/fixtures/add-separate.vi"


class Envelope(su.RsrcWorkspace, unittest.TestCase):
    """V9: every kind of result carries the 17-field object and no native claim."""

    def setUp(self):
        self.setUpWorkspace()

    def test_v9_success_refusal_and_usage_results(self):
        good = self.write("good.vi", su.build(su.CONTROL_BLOCKS))
        results = [
            self.run_rsrc(good, code=0, reason=None, status="read"),
            self.run_rsrc(good, "0" * 64, code=2, reason="original-hash", status="refused"),
            self.run_rsrc(self.write("bad.vi", b"x" * 40), code=2, reason="rsrc-bad-magic",
                          status="refused"),
            self.run_rsrc(self.write("x.lvproj", b"<Project/>"), code=3,
                          reason="unsupported-family", status="refused"),
            self.run_rsrc(self.work / "missing.vi", "0" * 64, code=1,
                          reason="path-not-regular-file", status="error"),
            self.run_rsrc(good, None, "--limit", "0", code=1, reason="usage", status="error"),
        ]
        for result in results:
            self.assertEqual(result["command"], su.COMMAND)
            self.assertEqual(len(result), 17)
        self.assertIsNotNone(results[0]["rsrc"])
        self.assertTrue(all(r["rsrc"] is None for r in results[1:]))
        self.assertIsNone(results[0]["gap"])
        self.assertEqual(results[0]["family"], "rsrc-binary")
        self.assertEqual(list(results[0]["rsrc"]["container"]), su.CONTAINER_KEYS)
        self.assertEqual(list(results[0]["rsrc"]["strings"]), su.STRINGS_KEYS)
        for block in results[0]["rsrc"]["blocks"]:
            self.assertEqual(list(block), ["type", "id", "offset", "length", "sha256"])

    def test_v9_slice_1_to_4_commands_keep_their_field_sets(self):
        project = rs.PROJECT
        sha = rs.PROJECT_SHA256
        for args, extra in ((["read-xml-values", "--locator", "/Project/@LVVersion"], set()),
                            (["read-xml-outline"], {"outline"})):
            code, result = rs.run_json(args[0], str(project), "--expect-sha256", sha, *args[1:])
            self.assertEqual(code, 0)
            self.assertEqual(set(result), rs.FIELDS | extra)
            self.assertNotIn("rsrc", result)
        code, result = rs.run_json("read-xml-outline", str(project), "--limit", "0")
        self.assertEqual((code, set(result)), (1, rs.FIELDS | {"outline"}))


def strings_payload(n):
    return b"".join(su.pstr("Item%04d.vi" % i) for i in range(n))


class Paging(su.RsrcWorkspace, unittest.TestCase):
    """V10 [fix]: paging and long values on synthetic bytes."""

    def setUp(self):
        self.setUpWorkspace()
        self.raw = su.build([("LIbd", 0, strings_payload(450))])
        self.path = self.write("many.vi", self.raw)

    def page(self, *extra):
        return self.run_rsrc(self.path, None, *extra, code=0, reason=None, status="read")["rsrc"]

    def test_v10_pages_200_200_50(self):
        whole = self.page("--limit", "1000")["strings"]
        self.assertEqual((whole["total_entries"], whole["returned"], whole["next_offset"]),
                         (450, 450, None))
        _, blocks = su.parse_blocks(self.raw)
        base = blocks[0][2]
        self.assertEqual([e["offset"] for e in whole["entries"]],
                         [base + 12 * i + 1 for i in range(450)])
        self.assertEqual([e["text"] for e in whole["entries"]][:2], ["Item0000.vi", "Item0001.vi"])
        pages, nexts, joined, offset, first = [], [], [], 0, None
        while offset is not None:
            rsrc = self.page("--offset", str(offset))
            first = first or rsrc
            for key in ("container", "save_versions", "blocks"):
                self.assertEqual(rsrc[key], first[key])
            strings = rsrc["strings"]
            self.assertEqual((strings["offset"], strings["limit"]), (offset, 200))
            pages.append(strings["returned"])
            nexts.append(strings["next_offset"])
            joined += strings["entries"]
            offset = strings["next_offset"]
        self.assertEqual((pages, nexts), ([200, 200, 50], [200, 400, None]))
        self.assertEqual(joined, whole["entries"])

    def test_v10_offset_at_or_beyond_the_end_is_an_empty_page(self):
        for offset in ("450", "9999"):
            strings = self.page("--offset", offset)["strings"]
            self.assertEqual((strings["returned"], strings["next_offset"], strings["entries"],
                              strings["total_entries"]), (0, None, [], 450))

    def test_v10_limit_one(self):
        strings = self.page("--limit", "1")["strings"]
        self.assertEqual((strings["returned"], strings["next_offset"]), (1, 1))

    def test_v10_long_strg_text_is_a_preview_and_a_hash(self):
        for text, length in (("é" * 129, 129), ("é" * 128, 128)):
            data = text.encode("utf-8")
            raw = su.build([("STRG", 0, len(data).to_bytes(4, "big") + data + b"tail")])
            path = self.write("strg.vi", raw)
            entry = self.run_rsrc(path, None, code=0, reason=None,
                                  status="read")["rsrc"]["strings"]["entries"][0]
            self.assertEqual((entry["block"], entry["rule"], entry["length"]),
                             ("STRG", "u32-text", length))
            if length == 129:
                self.assertIsNone(entry["text"])
                self.assertEqual(entry["preview"], "é" * 40)
                self.assertEqual(entry["utf8_sha256"], hashlib.sha256(data).hexdigest())
            else:
                self.assertEqual(entry["text"], text)
                self.assertNotIn("preview", entry)

    def test_v10_string_rules_on_edge_bytes(self):
        payload = (b"\x03abc" + su.pstr("ok.vi") + b"\x04ab\x01d" + bytes([32]) + b"x" * 32
                   + b"\x05h\xc3\xa9llo")
        raw = su.build([("LIvi", 0, payload), ("TITL", 0, b"\x04\x01\x02\x03\x04"),
                        ("STRG", 0, b"\0\0\0\0"), ("STRG", 1, b"\0\0\0\x02\xff\xfe"),
                        ("STRG", 2, b"\0"), ("RTSG", 0, su.pstr("not-scanned"))])
        strings = self.run_rsrc(self.write("edge.vi", raw), None, "--limit", "1000", code=0,
                                reason=None, status="read")["rsrc"]["strings"]
        self.assertEqual([e["text"] for e in strings["entries"]], ["ok.vi", "x" * 32])
        self.assertEqual(strings["omitted"], {"strg_unusable": 3, "non_ascii_candidates": 1})


class ReadOnly(su.RsrcWorkspace, unittest.TestCase):
    """V11 [fix]: nothing is written, and the source has no forbidden import."""

    def setUp(self):
        self.setUpWorkspace()

    def test_v11_fixtures_are_not_touched(self):
        before = rs.listing(su.FIXTURES)
        hashes = {p: rs.sha256_file(p) for p in sorted(su.FIXTURES.iterdir())}
        for name in list(su.OWNER) + [su.CONTROL]:
            self.run_rsrc(su.FIXTURES / name, code=0, reason=None, status="read")
        self.assertEqual(rs.listing(su.FIXTURES), before)
        self.assertEqual({p: rs.sha256_file(p) for p in sorted(su.FIXTURES.iterdir())}, hashes)

    def test_v11_source_imports_no_binary_reader_library(self):
        banned = ("pylavi", "pylabview", "inspect_vi")
        for path in sorted((su.REPO / "src" / "lvagent").glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""] + [a.name for a in node.names]
                for name in names:
                    self.assertFalse(any(b in name for b in banned), (path.name, name))
        tree = ast.parse((su.REPO / "src" / "lvagent" / "rsrcread.py").read_text())
        imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)
                    for a in n.names}
        imported |= {n.module.split(".")[0] for n in ast.walk(tree)
                     if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imported, {"hashlib", "os", "stat", "struct", "lvagent"})


class SliceOneToFourUnchanged(unittest.TestCase):
    """V12 [fix]: the XML readers still refuse RSRC files with byte-identical output."""

    VALUES = "918365501cec36f39f8076ef0152f18bed9fde62dcddfb976d8ddaf0732400ce"
    OUTLINE = "c6e32d0b539b2b6d060e539df91221e0aa560d6c3c91e2d13193d05cde351893"

    def stdout_of(self, *args):
        sha = su.pins()["add-separate.vi"]
        proc = rs.run_cli(args[0], FIXTURE_REL, "--expect-sha256", sha, *args[1:])
        self.assertEqual(proc.returncode, 3)
        return proc.stdout

    def test_v12_read_xml_values_on_a_vi_is_unchanged(self):
        for locator in ("/Project/Item[1]/@Name", "/Root", "/x/@a"):
            out = self.stdout_of("read-xml-values", "--locator", locator)
            self.assertEqual((hashlib.sha256(out).hexdigest(), len(out)), (self.VALUES, 1380))

    def test_v12_read_xml_outline_on_a_vi_is_unchanged(self):
        for extra in ((), ("--under", "/Project")):
            out = self.stdout_of("read-xml-outline", *extra)
            self.assertEqual((hashlib.sha256(out).hexdigest(), len(out)), (self.OUTLINE, 1536))

    def test_v12_detect_read_still_refuses_rsrc(self):
        fam = family.detect_read("x.vi", b"RSRC")
        self.assertEqual(fam, {"family": "rsrc-binary", "supported": False,
                               "gap": family.RSRC_READ_GAP})
        self.assertEqual(family.detect("x.vi", b"RSRC")["gap"], family.RSRC_GAP)


class Docs(unittest.TestCase):
    """V13."""

    def test_v13_cli_md_has_a_slice_5_section(self):
        text = (su.REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        section = text[text.index("## Reading slice 5"):]
        for word in (su.COMMAND, "0259-reading-slice5-spec.md", su.SPEC_SHA256,
                     "file-too-large", "rsrc-truncated", "rsrc-bad-magic", "rsrc-unknown-version",
                     "rsrc-bounds", "rsrc-table", "rsrc-block-range", "rsrc-block-limit",
                     "--offset", "--limit", "byte scan"):
            self.assertIn(word, section)

    def test_v13_help_names_the_command_and_its_options(self):
        top = rs.run_cli("--help").stdout.decode()
        self.assertIn(su.COMMAND, top)
        sub = rs.run_cli(su.COMMAND, "--help")
        self.assertEqual(sub.returncode, 0)
        for word in ("--expect-sha256", "--offset", "--limit"):
            self.assertIn(word, sub.stdout.decode())
        for word in ("--under", "--case", "--locator"):
            self.assertNotIn(word, sub.stdout.decode())


class Usage(unittest.TestCase):
    """V14: every `usage` trigger, with the file never opened."""

    def setUp(self):
        self.sha = su.pins()["add-separate.vi"]
        self.base = [su.COMMAND, str(FIXTURE), "--expect-sha256", self.sha]

    def call(self, argv):
        opened = []
        real_open, real_os_open = builtins.open, os.open

        def spy_open(file, *a, **k):
            opened.append(os.fspath(file) if not isinstance(file, int) else file)
            return real_open(file, *a, **k)

        def spy_os_open(path, *a, **k):
            opened.append(os.fspath(path))
            return real_os_open(path, *a, **k)

        out = io.StringIO()
        before = rs.listing(su.FIXTURES)
        with mock.patch("builtins.open", spy_open), mock.patch("os.open", spy_os_open), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = cli.main(argv)
        self.assertEqual(rs.listing(su.FIXTURES), before)
        return code, out.getvalue(), opened

    def assert_usage(self, argv):
        code, out, opened = self.call(argv)
        self.assertEqual(code, 1, argv)
        result = json.loads(out)
        self.assertEqual(out, json.dumps(result, indent=2) + "\n")
        self.assertEqual(set(result), su.RSRC_FIELDS)
        self.assertEqual((result["command"], result["status"], result["reason"]),
                         (su.COMMAND, "error", "usage"))
        self.assertEqual((result["rsrc"], result["values"], result["sha256"], result["size"]),
                         (None, [], None, None))
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertIsNone(result["case"])
        self.assertIsNone(result["root"])
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        scalars = []

        def walk(obj):
            if isinstance(obj, dict):
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    walk(v)
            else:
                scalars.append(obj)
        walk(result)
        for scalar in scalars:
            self.assertNotIn(scalar, ("correct", "MET"))
            self.assertNotIsInstance(scalar, float)
        self.assertTrue(all(v == "unexecuted" for k, v in result["native"].items()
                            if k != "save_version"))
        self.assertEqual(result["native"]["save_version"], "unverified")
        for words in su.LIMIT_WORDS:
            self.assertIn(words, result["limits"])
        for path in opened:
            self.assertNotIn("add-separate.vi", str(path), argv)

    def test_v14_one_extra_argument_at_a_time(self):
        digits = "0" * 64
        for extra in (["--case", "X"], ["--locator", "L"], ["--under", "/P"],
                      ["--member-index", "0"], ["--member-path", "p"],
                      ["--expect-member-sha256", digits], ["--limit", "0"], ["--limit", "1001"],
                      ["--limit", "x"], ["--limit", "1.5"], ["--offset", "-1"],
                      ["--offset", "x"], ["--offset", "1.5"], ["--bogus"]):
            with self.subTest(extra):
                self.assert_usage(self.base + extra)

    def test_v14_missing_or_malformed_required_arguments(self):
        self.assert_usage(self.base[:2])
        self.assert_usage([su.COMMAND, "--expect-sha256", self.sha])
        self.assert_usage([su.COMMAND])
        for bad in ("abc", "a" * 63, "a" * 65, "g" * 64, ""):
            with self.subTest(bad):
                self.assert_usage([su.COMMAND, str(FIXTURE), "--expect-sha256", bad])

    def test_v14_usage_comes_before_the_path_check(self):
        self.assert_usage([su.COMMAND, "no/such/file.vi", "--expect-sha256", self.sha,
                           "--case", "X"])

    def test_v14_upper_case_hash_is_not_usage(self):
        code, out, _ = self.call([su.COMMAND, str(FIXTURE), "--expect-sha256", self.sha.upper()])
        result = json.loads(out)
        self.assertEqual((code, result["status"], result["reason"]), (0, "read", None))
        self.assertEqual(set(result), su.RSRC_FIELDS)


if __name__ == "__main__":
    unittest.main()
