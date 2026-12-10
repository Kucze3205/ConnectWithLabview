"""O13: no native claim, field sets and the command list (spec 0253, #1128 L1).

Nothing here needs the prepared cache; no test skips. The cache-dependent results are checked
for the same claims in test_read_outline_cases.py (`assert_outline_no_native_claim`).
"""
import contextlib
import io
import json
import unittest
from unittest import mock

import read_support as rs

from lvagent import cli

XML = b'<?xml version="1.0" encoding="UTF-8"?>\n<Project LVVersion="15008000"><A>t</A></Project>\n'
NAME = "Inner/AF PPL.lvproj"
OUTLINE_LIMITS = ("The outline lists every attribute and text node that has a locator; being "
                  "listed says nothing about which values matter or are correct.")


class FieldSets(rs.OutlineWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.path = self.write("P.lvproj", XML)
        self.container = self.write("c.zip", rs.build_zip([(NAME, XML)]))
        self.link = rs.chain_link("c.zip", self.container.read_bytes(), 0, NAME, XML)
        self.file_args = ["--expect-sha256", rs.sha256_bytes(XML)]

    def member_args(self, command):
        return [command, str(self.container), "--expect-sha256",
                rs.sha256_bytes(self.container.read_bytes()), "--member-index", "0",
                "--member-path", NAME, "--expect-member-sha256", rs.sha256_bytes(XML)]

    def test_o13_the_outline_field_sets_have_17_keys_and_18_for_members(self):
        result = self.run_outline("read-xml-outline", str(self.path), *self.file_args,
                                  code=0, reason=None, status="read")
        self.assertEqual(set(result), rs.FIELDS | {"outline"})
        self.assertEqual(len(rs.FIELDS), 16)
        self.assertEqual(len(result), 17)
        member = self.run_outline(*self.member_args("read-xml-member-outline"),
                                  code=0, reason=None, status="read")
        self.assertEqual(set(member), rs.FIELDS | {"member", "outline"})
        self.assertEqual(len(member), 18)

    def test_o13_slice_1_and_2_commands_keep_their_field_sets(self):
        code, result = rs.run_json("read-xml-values", str(self.path), *self.file_args,
                                   "--locator", "/Project/@LVVersion")
        self.assertEqual((code, set(result)), (0, rs.FIELDS))
        self.assert_no_native_claim(result)
        values = self.member_args("read-xml-member-values") + ["--locator", "/Project/@LVVersion"]
        code, result = rs.run_json(*values)
        self.assertEqual((code, set(result)), (0, rs.MEMBER_FIELDS))
        self.assert_member_no_native_claim(result)

    def test_o13_the_outline_has_native_fields_unexecuted_and_the_added_limits_text(self):
        for args, member in (
                (["read-xml-outline", str(self.path), *self.file_args], False),
                (self.member_args("read-xml-member-outline"), True)):
            result = self.run_outline(*args, code=0, reason=None, status="read")
            self.assertTrue(result["limits"].endswith(" " + OUTLINE_LIMITS))
            self.assertTrue(result["limits"].startswith("No LabVIEW was run."))
            self.assertEqual(result["values"], [])
            self.assertIsNone(result["case"])
            self.assertEqual(result["overall_reading"], "unverified")
            self.assertEqual(result["native"]["save_version"], "unverified")
            self.assertEqual(("member" in result), member)

    def test_o13_usage_errors_carry_the_outline_key(self):
        for command, keys in (("read-xml-outline", rs.OUTLINE_FIELDS),
                              ("read-xml-member-outline", rs.MEMBER_OUTLINE_FIELDS)):
            code, result = rs.run_json(command)
            self.assertEqual((code, result["status"], result["reason"]), (1, "error", "usage"))
            self.assertEqual(set(result), keys)
            self.assertIsNone(result["outline"])
            self.assertEqual(result["command"], command)

    def test_o13_internal_errors_carry_the_outline_key(self):
        for command, target, extra in (
                ("read-xml-outline", "lvagent.xmloutline.read_outline", []),
                ("read-xml-member-outline", "lvagent.xmloutline.read_member_outline",
                 ["--member-index", "0", "--member-path", NAME, "--expect-member-sha256",
                  "0" * 64])):
            out = io.StringIO()
            with mock.patch(target, side_effect=RuntimeError("boom")), \
                    contextlib.redirect_stdout(out):
                code = cli.main([command, "x", "--expect-sha256", "0" * 64, *extra])
            result = json.loads(out.getvalue())
            self.assertEqual((code, result["status"], result["reason"]), (1, "error", "internal"))
            self.assertIsNone(result["outline"])
            self.assertEqual(set(result), rs.MEMBER_OUTLINE_FIELDS if "member" in command
                             else rs.OUTLINE_FIELDS)

    def test_o13_help_names_all_six_reading_commands(self):
        proc = rs.run_cli("--help")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode("utf-8")
        for command in rs.READ_COMMANDS:
            self.assertIn(command, text)
        for command in ("read-xml-outline", "read-xml-member-outline"):
            proc = rs.run_cli(command, "--help")
            self.assertEqual(proc.returncode, 0)
            self.assertIn("--offset", proc.stdout.decode("utf-8"))
            self.assertIn("--limit", proc.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
