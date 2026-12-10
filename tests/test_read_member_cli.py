"""S17: the CLI contract of the member commands and of slice 1 (spec 0250).

Spawned from the repository root as `PYTHONPATH=src python3 -B -m lvagent`. Slice 1 commands
output exactly the 16 `FIELDS`; the member commands `FIELDS | {"member"}`. Needs no cache.
"""
import json
import unittest

import read_support as rs

NAME = "Inner/AF PPL.lvproj"


class MemberCli(rs.MemberWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.container_bytes = rs.build_zip([("a.txt", b"a"), (NAME, self.project_bytes)])
        self.container = self.write("c.zip", self.container_bytes)
        self.link = rs.chain_link("c.zip", self.container_bytes, 1, NAME, self.project_bytes)
        self.locator = "/Project/@LVVersion"

    def test_member_values_outputs_the_17_fields(self):
        code, result = rs.run_json(*self.values_args(self.container, self.link, self.locator))
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(set(result), rs.MEMBER_FIELDS)
        self.assertEqual(len(result), 17)
        self.assertEqual(set(result["member"]), rs.MEMBER_KEYS)

    def test_member_inventory_outputs_the_17_fields(self):
        case = rs.archive_case(self.project_case, self.link)
        case_path = self.write("case.json", json.dumps(case).encode("utf-8"))
        code, result = rs.run_json(*self.inventory_args(self.container, case_path))
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(set(result), rs.MEMBER_FIELDS)
        self.assertEqual(result["command"], "read-xml-member-inventory")

    def test_slice_1_commands_output_exactly_the_16_fields(self):
        code, result = rs.run_json("read-xml-values", str(rs.PROJECT), "--expect-sha256",
                                   rs.PROJECT_SHA256, "--locator", self.locator)
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(set(result), rs.FIELDS)
        code, result = rs.run_json("read-xml-inventory", str(rs.PROJECT), "--expect-sha256",
                                   rs.PROJECT_SHA256, "--case", str(rs.PROJECT_CASE))
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(set(result), rs.FIELDS)

    def test_slice_1_still_refuses_an_archive_chain_case(self):
        case = rs.archive_case(self.project_case, self.link)
        case_path = self.write("case.json", json.dumps(case).encode("utf-8"))
        code, result = rs.run_json("read-xml-inventory", str(rs.PROJECT), "--expect-sha256",
                                   rs.PROJECT_SHA256, "--case", str(case_path))
        self.assertEqual((code, result["reason"]), (2, "case-mismatch"))
        self.assertEqual(set(result), rs.FIELDS)

    def test_help_names_every_command(self):
        proc = rs.run_cli("--help")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode("utf-8")
        for command in ("set-property-text", "read-xml-values", "read-xml-inventory",
                        "read-xml-member-values", "read-xml-member-inventory"):
            self.assertIn(command, text)


if __name__ == "__main__":
    unittest.main()
