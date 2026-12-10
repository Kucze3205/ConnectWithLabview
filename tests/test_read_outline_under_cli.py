"""U13 and U15: no native claim and field sets of `--under`, `--help`, and the cli.md test list.

Nothing here needs the prepared cache; no test skips. The cache-dependent results are checked
for the same claims in test_read_outline_under_cases.py (`assert_outline_no_native_claim`).
"""
import pathlib
import re
import unittest

import read_support as rs

XML = b'<?xml version="1.0" encoding="UTF-8"?>\n<Project LVVersion="15008000"><A>t</A></Project>\n'
NAME = "Inner/AF PPL.lvproj"
CLI_MD = rs.REPO / "docs" / "product" / "cli.md"


class UnderFieldSets(rs.UnderWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.path = self.write("P.lvproj", XML)
        self.container = self.write("c.zip", rs.build_zip([(NAME, XML)]))
        self.commands = [
            ["read-xml-outline", str(self.path), "--expect-sha256", rs.sha256_bytes(XML)],
            ["read-xml-member-outline", str(self.container), "--expect-sha256",
             rs.sha256_bytes(self.container.read_bytes()), "--member-index", "0",
             "--member-path", NAME, "--expect-member-sha256", rs.sha256_bytes(XML)]]

    def test_u13_every_result_of_the_filter_makes_no_native_claim(self):
        for args, keys in zip(self.commands, (rs.OUTLINE_FIELDS, rs.MEMBER_OUTLINE_FIELDS)):
            for prefix, code, reason, status in (
                    ("/Project", 0, None, "read"), ("/Project/A[1]", 0, None, "read"),
                    ("/Project/A[2]", 2, "under-not-found", "refused"),
                    ("Project", 1, "locator-invalid", "error"),
                    ("/Project/A", 1, "locator-invalid", "error")):
                result = self.run_outline(*args, "--under", prefix, code=code, reason=reason,
                                          status=status)
                self.assertEqual(set(result), keys)
                self.assertEqual(len(result), len(keys))
                self.assertEqual(result["overall_reading"], "unverified")
                self.assertEqual(result["native"]["save_version"], "unverified")
                self.assertEqual(result["values"], [])
                self.assertIsNone(result["case"])
                self.assertEqual(("outline" in result and result["outline"] is not None),
                                 status == "read")
            usage = self.run_outline(*args, "--under", code=1, reason="usage", status="error")
            self.assertEqual(set(usage), keys)

    def test_u13_slice_1_and_2_commands_keep_their_field_sets(self):
        code, result = rs.run_json("read-xml-values", str(self.path), "--expect-sha256",
                                   rs.sha256_bytes(XML), "--locator", "/Project/@LVVersion")
        self.assertEqual((code, set(result)), (0, rs.FIELDS))
        self.assert_no_native_claim(result)
        code, result = rs.run_json(
            "read-xml-member-values", str(self.container), "--expect-sha256",
            rs.sha256_bytes(self.container.read_bytes()), "--member-index", "0",
            "--member-path", NAME, "--expect-member-sha256", rs.sha256_bytes(XML),
            "--locator", "/Project/@LVVersion")
        self.assertEqual((code, set(result)), (0, rs.MEMBER_FIELDS))
        self.assert_member_no_native_claim(result)

    def test_u13_the_values_commands_do_not_take_the_option(self):
        code, result = rs.run_json("read-xml-values", str(self.path), "--expect-sha256",
                                   rs.sha256_bytes(XML), "--locator", "/Project/@LVVersion",
                                   "--under", "/Project")
        self.assertEqual((code, result["reason"]), (1, "usage"))

    def test_u13_help_of_both_outline_commands_names_under(self):
        for command in ("read-xml-outline", "read-xml-member-outline"):
            proc = rs.run_cli(command, "--help")
            self.assertEqual(proc.returncode, 0)
            self.assertIn("--under", proc.stdout.decode("utf-8"))


class CliMdTestList(unittest.TestCase):
    def test_u15_the_slice_3_test_list_names_o4_once(self):
        text = pathlib.Path(CLI_MD).read_text(encoding="utf-8")
        section = text.split("## Reading slice 3 limits and tests", 1)[1]
        sentence = re.search(r"Tests: .*?\.\s", section, re.S).group(0)
        self.assertEqual(len(re.findall(r"\bO4\b", sentence)), 0)
        self.assertIn("(O1-O6 and the [env] part of O8)", sentence)
        self.assertNotIn("O1-O6, O4", sentence)

    def test_u15_the_old_no_subtree_filter_sentence_is_gone(self):
        text = pathlib.Path(CLI_MD).read_text(encoding="utf-8")
        self.assertNotIn("No subtree filter or search exists.", text)
        self.assertIn("--under", text)


if __name__ == "__main__":
    unittest.main()
