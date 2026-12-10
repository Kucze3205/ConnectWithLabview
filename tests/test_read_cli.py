"""R9: the reader CLI contract, spawned as documented (spec 0247).

`PYTHONPATH=src python3 -B -m lvagent` from the repository root; one JSON object on stdout;
`--help` is the only non-JSON output. `tests/test_cli.py` is a separate, unedited file.
"""
import json
import unittest

import read_support as rs


class ReaderCli(rs.NoNativeClaim, unittest.TestCase):
    def test_r9_read_xml_values_prints_one_object_with_every_field(self):
        proc = rs.run_cli("read-xml-values", str(rs.PROJECT), "--expect-sha256",
                          rs.PROJECT_SHA256, "--locator", "/Project/@LVVersion",
                          "--locator", "/Project/Item[999999]/@Name")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode("utf-8")
        result = json.loads(text)
        self.assertEqual(json.JSONDecoder().raw_decode(text)[1], len(text.rstrip("\n")))
        self.assertEqual(result["command"], "read-xml-values")
        self.assertEqual(result["status"], "read")
        self.assertEqual(result["sha256"], rs.PROJECT_SHA256)
        self.assertEqual(result["size"], 5806)
        self.assertEqual(result["family"], "lvproj")
        self.assertEqual(result["values"][0]["value"], "20008000")
        self.assertEqual(set(result["values"][0]), rs.VALUE_FIELDS)
        self.assertIsNone(result["case"])
        self.assert_no_native_claim(result)

    def test_r9_inventory_reports_the_case_it_read(self):
        proc = rs.run_cli("read-xml-inventory", str(rs.PROJECT), "--expect-sha256",
                          rs.PROJECT_SHA256, "--case", str(rs.PROJECT_CASE))
        result = json.loads(proc.stdout.decode("utf-8"))
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(result["command"], "read-xml-inventory")
        self.assertEqual(result["case"]["artifact_sha256"], rs.PROJECT_SHA256)
        self.assertEqual(result["values"][0]["claim_id"], "A0001")
        self.assert_no_native_claim(result)

    def test_r9_help_names_both_readers_and_the_writer(self):
        for args in (["--help"], ["read-xml-values", "--help"]):
            proc = rs.run_cli(*args)
            self.assertEqual(proc.returncode, 0)
            self.assertFalse(proc.stdout.lstrip().startswith(b"{"))
        top = rs.run_cli("--help").stdout.decode("utf-8")
        for name in ("read-xml-values", "read-xml-inventory", "set-property-text"):
            self.assertIn(name, top)

    def test_r9_no_bytecode_is_written_under_src(self):
        rs.run_cli("read-xml-values", str(rs.PROJECT), "--expect-sha256", rs.PROJECT_SHA256,
                   "--locator", "/Project/@LVVersion")
        self.assertFalse(list((rs.REPO / "src").rglob("__pycache__")))


if __name__ == "__main__":
    unittest.main()
