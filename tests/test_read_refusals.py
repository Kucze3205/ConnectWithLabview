"""R3: reader refusals and errors, exit codes and byte-identical inputs (spec 0247, #1092 F1).

`locator-invalid` keeps the existing CLI contract: `error`, exit 1 (docs/product/cli.md).
"""
import json
import pathlib
import shutil
import tempfile
import unittest

import read_support as rs

OK_XML = b'<?xml version="1.0" encoding="UTF-8"?>\n<Library LVVersion="20008000"><A/></Library>\n'


class Refusals(rs.NoNativeClaim, unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-read-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.project = self.tmp / "AF PPL Build.lvproj"
        shutil.copyfile(rs.PROJECT, self.project)
        self.case = self.tmp / "project-ppl.json"
        shutil.copyfile(rs.PROJECT_CASE, self.case)

    def make(self, name, data):
        path = self.tmp / name
        path.write_bytes(data)
        return path, rs.sha256_file(path)

    def check(self, code, reason, status, args, *, inputs=()):
        before = [rs.sha256_file(p) for p in inputs]
        got, result = rs.run_json(*args)
        self.assertEqual((got, result["status"], result["reason"]), (code, status, reason),
                         result["message"])
        self.assertEqual([rs.sha256_file(p) for p in inputs], before)
        self.assertEqual(result["values"], [])
        self.assert_no_native_claim(result)
        return result

    def values(self, path, sha, *locators):
        args = ["read-xml-values", str(path), "--expect-sha256", sha]
        for loc in locators:
            args += ["--locator", loc]
        return args

    def test_wrong_hash(self):
        self.check(2, "original-hash", "refused",
                   self.values(self.project, "0" * 64, "/Project/@LVVersion"),
                   inputs=[self.project])

    def test_rsrc_prefix_named_vi(self):
        path, sha = self.make("Fake.vi", b"RSRC\r\n" + b"\x00" * 64)
        result = self.check(3, "unsupported-family", "refused",
                            self.values(path, sha, "/Project/@LVVersion"), inputs=[path])
        self.assertEqual(result["family"], "rsrc-binary")
        self.assertIn("docs/research/poc/delivery.md", result["gap"])

    def test_rsrc_magic_wins_over_the_extension(self):
        path, sha = self.make("Fake.lvlib", b"RSRC\r\n" + b"\x00" * 64)
        result = self.check(3, "unsupported-family", "refused",
                            self.values(path, sha, "/Library/@LVVersion"), inputs=[path])
        self.assertEqual(result["family"], "rsrc-binary")

    def test_compiled_and_other_extensions(self):
        for name, fam in (("Out.lvlibp", "compiled"), ("notes.txt", "unknown")):
            path, sha = self.make(name, OK_XML)
            result = self.check(3, "unsupported-family", "refused",
                                self.values(path, sha, "/Library/@LVVersion"), inputs=[path])
            self.assertEqual(result["family"], fam)
            self.assertTrue(result["gap"])

    def test_malformed_xml(self):
        path, sha = self.make("Bad.lvlib", b'<Library LVVersion="1"><A></Library>')
        self.check(2, "not-well-formed", "refused",
                   self.values(path, sha, "/Library/@LVVersion"), inputs=[path])

    def test_declared_encoding_other_than_utf8(self):
        path, sha = self.make("Latin.lvlib", OK_XML.replace(b"UTF-8", b"ISO-8859-1"))
        self.check(2, "encoding-unsupported", "refused",
                   self.values(path, sha, "/Library/@LVVersion"), inputs=[path])

    def test_utf8_bom_before_a_non_utf8_declaration(self):
        path, sha = self.make("BomLatin.lvlib",
                              b"\xef\xbb\xbf" + OK_XML.replace(b"UTF-8", b"ISO-8859-1"))
        self.check(2, "encoding-unsupported", "refused",
                   self.values(path, sha, "/Library/@LVVersion"), inputs=[path])

    def test_utf16_file(self):
        path, sha = self.make("Utf16.lvlib", OK_XML.decode("ascii").encode("utf-16"))
        self.check(2, "encoding-unsupported", "refused",
                   self.values(path, sha, "/Library/@LVVersion"), inputs=[path])

    def test_locator_invalid_is_an_error_with_exit_1(self):
        for locator in ("/Wrong/@LVVersion", "/Project/Item[0]/@Name", "/Project/Item",
                        "Project/@LVVersion", "/Project/Item[x]/@Name", "/Project/@LVVersion/x",
                        "/Project[2]/@LVVersion", "/@LVVersion"):
            result = self.check(1, "locator-invalid", "error",
                                self.values(self.project, rs.PROJECT_SHA256, locator),
                                inputs=[self.project])
            self.assertIn(locator, result["message"])

    def test_one_invalid_locator_returns_no_values(self):
        self.check(1, "locator-invalid", "error",
                   self.values(self.project, rs.PROJECT_SHA256, "/Project/@LVVersion",
                               "/Project/Item[0]/@Name"), inputs=[self.project])

    def test_root_without_lvversion(self):
        path, sha = self.make("NoVer.lvlib", b'<Library Name="x"><A/></Library>')
        result = self.check(2, "unknown-save-version", "refused",
                            self.values(path, sha, "/Library/@Name"), inputs=[path])
        self.assertTrue(result["gap"])

    def test_case_hash_differs_from_file(self):
        path, sha = self.make("Other.lvproj", OK_XML.replace(b"Library", b"Project"))
        self.check(2, "case-mismatch", "refused",
                   ["read-xml-inventory", str(path), "--expect-sha256", sha,
                    "--case", str(self.case)], inputs=[path, self.case])

    def test_case_with_an_archive_chain(self):
        case = rs.load_json(self.case)
        case["artifact"]["archive_member_chain"] = ["PPL Test/AF PPL.lvproj"]
        archived = self.tmp / "archived.json"
        archived.write_text(json.dumps(case), encoding="utf-8")
        self.check(2, "case-mismatch", "refused",
                   ["read-xml-inventory", str(self.project), "--expect-sha256", rs.PROJECT_SHA256,
                    "--case", str(archived)], inputs=[self.project, archived])

    def test_unreadable_case_is_an_error(self):
        broken = self.tmp / "broken.json"
        broken.write_text("{not json", encoding="utf-8")
        self.check(1, "case-invalid", "error",
                   ["read-xml-inventory", str(self.project), "--expect-sha256", rs.PROJECT_SHA256,
                    "--case", str(broken)], inputs=[self.project, broken])

    def test_directory_and_symlink(self):
        directory = self.tmp / "dir.lvproj"
        directory.mkdir()
        self.check(1, "path-not-regular-file", "error",
                   self.values(directory, rs.PROJECT_SHA256, "/Project/@LVVersion"))
        link = self.tmp / "link.lvproj"
        link.symlink_to(self.project)
        self.check(1, "path-not-regular-file", "error",
                   self.values(link, rs.PROJECT_SHA256, "/Project/@LVVersion"),
                   inputs=[self.project])

    def test_missing_file(self):
        self.check(1, "path-not-regular-file", "error",
                   self.values(self.tmp / "none.lvproj", rs.PROJECT_SHA256, "/Project/@LVVersion"))

    def test_usage_errors_are_json_with_exit_1(self):
        for args in (["read-xml-values", str(self.project)],
                     ["read-xml-values", str(self.project), "--expect-sha256", "xyz",
                      "--locator", "/Project/@LVVersion"],
                     ["read-xml-inventory", str(self.project), "--expect-sha256", rs.PROJECT_SHA256]):
            result = self.check(1, "usage", "error", args)
            self.assertEqual(result["command"], args[0])

    def test_vi_gap_case_refuses_the_cached_artifact(self):
        case = rs.load_json(rs.CASES / "vi-actor-core-native-gap.json")
        artifact = rs.cache_artifact(self, case)
        result = self.check(3, "unsupported-family", "refused",
                            ["read-xml-inventory", str(artifact), "--expect-sha256",
                             case["artifact"]["sha256"], "--case",
                             str(rs.CASES / "vi-actor-core-native-gap.json")],
                            inputs=[artifact])
        self.assertEqual(result["family"], "rsrc-binary")


if __name__ == "__main__":
    unittest.main()
