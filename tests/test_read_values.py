"""R4, R5, R7, R8: absent nodes, no native claim, no key peeking, read-only (spec 0247).

All of these use repository files or synthetic files and never skip.
"""
import json
import os
import pathlib
import shutil
import tempfile
import unittest

import read_support as rs

LIBRARY = (b'<?xml version="1.0" encoding="UTF-8"?>\n'
           b'<Library LVVersion="20008000">\n'
           b'\t<Property Name="NI.Lib.Icon" Type="Bin">abc</Property>\n'
           b'\t<Item Name="A.vi" Type="VI" URL="A.vi"/>\n'
           b'\t<Empty/>\n'
           b'</Library>\n')


class Workspace(rs.NoNativeClaim, unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-read-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.project = self.tmp / "AF PPL Build.lvproj"
        shutil.copyfile(rs.PROJECT, self.project)
        self.case = self.tmp / "project-ppl.json"
        shutil.copyfile(rs.PROJECT_CASE, self.case)
        self.library = self.tmp / "Synthetic.lvlib"
        self.library.write_bytes(LIBRARY)
        self.library_sha = rs.sha256_file(self.library)

    def read_values(self, path, sha, *locators):
        args = ["read-xml-values", str(path), "--expect-sha256", sha]
        for loc in locators:
            args += ["--locator", loc]
        return rs.run_json(*args)


class AbsentNodes(Workspace):
    def test_r4_absent_project_item_is_found_false(self):
        code, result = self.read_values(self.project, rs.PROJECT_SHA256,
                                        "/Project/Item[999999]/@Name")
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "read")
        self.assertEqual(result["values"], [{"claim_id": None,
                                             "locator": "/Project/Item[999999]/@Name",
                                             "found": False, "value": None,
                                             "error": result["values"][0]["error"]}])
        self.assertTrue(result["values"][0]["error"])
        self.assert_no_native_claim(result)

    def test_r4_absent_library_item_and_attribute_and_text(self):
        code, result = self.read_values(
            self.library, self.library_sha,
            "/Library/Item[999999]/@Name", "/Library/Item/@Missing", "/Library/Empty/text()",
            "/Library/Empty/text()/utf8-sha256", "/Library/Item/@Name")
        self.assertEqual(code, 0)
        found = [v["found"] for v in result["values"]]
        self.assertEqual(found, [False, False, False, False, True])
        self.assertTrue(all(v["value"] is None and v["error"]
                            for v in result["values"][:4]))
        self.assertEqual(result["values"][4]["value"], "A.vi")
        self.assert_no_native_claim(result)

    def test_r4_absent_node_in_the_real_specialty_library(self):
        case = rs.load_json(rs.CASES / "library-specialty.json")
        artifact = rs.cache_artifact(self, case)
        code, result = self.read_values(artifact, case["artifact"]["sha256"],
                                        "/Library/Item[999999]/@Name", "/Library/@LVVersion")
        self.assertEqual(code, 0)
        self.assertEqual([v["found"] for v in result["values"]], [False, True])
        self.assertIsNone(result["values"][0]["value"])
        self.assertEqual(result["values"][1]["value"], "20008000")
        self.assert_no_native_claim(result)

    def test_text_and_hash_leaves(self):
        code, result = self.read_values(self.library, self.library_sha,
                                        "/Library/Property/text()",
                                        "/Library/Property/text()/utf8-sha256",
                                        "/Library/Property[1]/@Name")
        self.assertEqual(code, 0)
        self.assertEqual([v["value"] for v in result["values"]],
                         ["abc", rs.hashlib.sha256(b"abc").hexdigest(), "NI.Lib.Icon"])
        self.assertEqual(result["version_declaration"]["value"], "20008000")
        self.assertEqual(result["root"], {"tag": "Library",
                                          "attributes": {"LVVersion": "20008000"}})


class NoKeyPeeking(Workspace):
    def test_r7_values_do_not_depend_on_atomic_fact_value(self):
        case = rs.load_json(self.case)
        for entry in case["reference_inventory"]:
            entry["atomic_fact"]["value"] = "X"
        blanked = self.tmp / "blanked.json"
        blanked.write_text(json.dumps(case), encoding="utf-8")
        outputs = []
        for case_path in (self.case, blanked):
            code, result = rs.run_json("read-xml-inventory", str(self.project),
                                       "--expect-sha256", rs.PROJECT_SHA256,
                                       "--case", str(case_path))
            self.assertEqual(code, 0)
            outputs.append(json.dumps(result["values"], sort_keys=True))
        self.assertEqual(outputs[0], outputs[1])
        self.assertNotIn('"X"', outputs[0])


class ReadOnly(Workspace):
    def snapshot(self):
        files = {p.name: rs.sha256_file(p) for p in self.tmp.iterdir() if p.is_file()}
        return files, sorted(os.listdir(self.tmp))

    def test_r8_commands_change_nothing(self):
        sentinel = self.tmp / "sentinel.txt"
        sentinel.write_text("do not touch", encoding="utf-8")
        before = self.snapshot()
        mtimes = {p.name: p.stat().st_mtime_ns for p in self.tmp.iterdir()}
        runs = [
            ("read-xml-inventory", str(self.project), "--expect-sha256", rs.PROJECT_SHA256,
             "--case", str(self.case)),
            ("read-xml-values", str(self.project), "--expect-sha256", rs.PROJECT_SHA256,
             "--locator", "/Project/@LVVersion"),
            ("read-xml-values", str(self.project), "--expect-sha256", "0" * 64,
             "--locator", "/Project/@LVVersion"),
        ]
        for args in runs:
            code, result = rs.run_json(*args)
            self.assertIn(code, (0, 2))
            self.assertEqual(self.snapshot(), before)
        self.assertEqual({p.name: p.stat().st_mtime_ns for p in self.tmp.iterdir()}, mtimes)
        self.assertEqual(rs.sha256_file(rs.PROJECT), rs.PROJECT_SHA256)


if __name__ == "__main__":
    unittest.main()
