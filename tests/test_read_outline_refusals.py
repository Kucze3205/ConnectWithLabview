"""O11-O12: the outline commands refuse exactly as `read-xml-values` / `read-xml-member-values`
do on the same input (spec 0253, #1128 M1, L1, I3).

Nothing here needs the prepared cache; no test skips. Every refusal has `outline: null`.
"""
import os
import unittest

import read_support as rs

OK_XML = b'<?xml version="1.0" encoding="UTF-8"?>\n<Library LVVersion="20008000"><A/></Library>\n'
NAME = "Inner/AF PPL.lvproj"
LOCATOR = "/Project/@LVVersion"
XML = b'<?xml version="1.0" encoding="UTF-8"?>\n<Project LVVersion="15008000"><A>t</A></Project>\n'
COMPARED = ("status", "reason", "family", "gap")
SLICE_2_REASONS = {"original-hash", "member-hash", "not-well-formed", "encoding-unsupported",
                   "unknown-save-version", "container-invalid", "member-missing",
                   "member-ambiguous", "member-path-unsafe", "member-too-large",
                   "unsupported-family", "nested-archive", "path-not-regular-file"}


class FileRefusals(rs.OutlineWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def both(self, path, sha, code, reason):
        """Run both commands on `path`; return the exit code of the outline command."""
        before = rs.sha256_file(path) if path.is_file() else None
        outline = self.run_outline("read-xml-outline", str(path), "--expect-sha256", sha)
        got_outline, _ = rs.run_json("read-xml-outline", str(path), "--expect-sha256", sha)
        got_values, ref = rs.run_json("read-xml-values", str(path), "--expect-sha256", sha,
                                      "--locator", "/Library/@LVVersion")
        self.assert_no_native_claim(ref)
        self.assertEqual((got_outline, outline["reason"]), (got_values, reason))
        self.assertEqual(got_outline, code)
        for key in COMPARED:
            self.assertEqual(outline[key], ref[key], key)
        self.assertEqual(outline["command"], "read-xml-outline")
        self.assertIsNone(outline["outline"])
        self.assertEqual(outline["values"], [])
        self.assertEqual(rs.sha256_file(path) if path.is_file() else None, before)
        return got_outline, outline

    def make(self, name, data):
        path = self.write(name, data)
        return path, rs.sha256_bytes(data)

    def test_o11_the_nine_fixtures_of_slice_1(self):
        fixtures = []
        path, sha = self.make("A.lvlib", OK_XML)
        fixtures.append((path, "0" * 64, 2, "original-hash"))
        path, sha = self.make("Fake.vi", b"RSRC\r\n" + b"\x00" * 64)
        fixtures.append((path, sha, 3, "unsupported-family"))
        path, sha = self.make("Out.lvlibp", OK_XML)
        fixtures.append((path, sha, 3, "unsupported-family"))
        path, sha = self.make("notes.txt", OK_XML)
        fixtures.append((path, sha, 3, "unsupported-family"))
        path, sha = self.make("Bad.lvlib", b'<Library LVVersion="1"><A></Library>')
        fixtures.append((path, sha, 2, "not-well-formed"))
        path, sha = self.make("Latin.lvlib", OK_XML.replace(b"UTF-8", b"ISO-8859-1"))
        fixtures.append((path, sha, 2, "encoding-unsupported"))
        path, sha = self.make("NoVer.lvlib", b'<Library Name="x"><A/></Library>')
        fixtures.append((path, sha, 2, "unknown-save-version"))
        directory = self.work / "dir.lvlib"
        directory.mkdir()
        fixtures.append((directory, "0" * 64, 1, "path-not-regular-file"))
        target, sha = self.make("real.lvlib", OK_XML)
        link = self.work / "link.lvlib"
        os.symlink(target, link)
        fixtures.append((link, sha, 1, "path-not-regular-file"))
        self.assertEqual(len(fixtures), 9)
        exits = []
        for path, sha, code, reason in fixtures:
            got, outline = self.both(path, sha, code, reason)
            exits.append(got)
            self.assertEqual(outline["status"], "error" if code == 1 else "refused")
        self.assertEqual(exits, [2, 3, 3, 3, 2, 2, 2, 1, 1])

    def test_o11_a_missing_file_is_not_a_regular_file(self):
        got, outline = self.both(self.work / "none.lvlib", "0" * 64, 1, "path-not-regular-file")
        self.assertEqual(got, 1)


class MemberRefusals(rs.OutlineWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.reasons = set()

    def zip_with(self, entries, name="c.zip"):
        container = self.write(name, rs.build_zip(entries))
        first_name, first_data = entries[0]
        return container, rs.chain_link(name, container.read_bytes(), 0, first_name, first_data)

    def compare(self, container, link, **kw):
        """Run both member commands on the same input and compare their refusals."""
        if container.is_file():
            values = self.values_args(container, link, LOCATOR, **kw)
        else:
            values = ["read-xml-member-values", str(container), "--expect-sha256", "0" * 64,
                      "--member-index", "0", "--member-path", NAME,
                      "--expect-member-sha256", "0" * 64, "--locator", LOCATOR]
        outline_args = ["read-xml-member-outline"] + values[1:-2]
        got_outline, outline = rs.run_json(*outline_args)
        got_values, ref = rs.run_json(*values)
        self.assert_member_no_native_claim(ref)
        # the outline run again through the read-only harness
        self.run_outline(*outline_args)
        self.assertEqual(got_outline, got_values, outline["message"])
        self.assertEqual(outline["command"], "read-xml-member-outline")
        for key in COMPARED + ("member",):
            self.assertEqual(outline[key], ref[key], key)
        self.assertIsNone(outline["outline"])
        self.assertEqual(set(outline), rs.MEMBER_OUTLINE_FIELDS)
        self.assertEqual(len(outline), 18)
        self.assertNotEqual(outline["status"], "read")
        self.reasons.add(outline["reason"])
        return got_outline, outline

    def check(self, entries, code, reason, **kw):
        container, link = self.zip_with(entries)
        got, outline = self.compare(container, link, **kw)
        self.assertEqual((got, outline["reason"]), (code, reason), outline["message"])
        return outline

    def test_o12_hashes_and_addressing(self):
        self.check([(NAME, XML)], 2, "original-hash", container_sha="0" * 64)
        self.check([(NAME, XML)], 2, "member-hash", member_sha="0" * 64)
        self.check([(NAME, XML), ("b.txt", b"b")], 2, "member-missing", index=5)
        self.check([(NAME, XML), ("b.txt", b"b")], 2, "member-missing", index=-1)
        self.check([(NAME, XML), ("b.txt", b"b")], 2, "member-missing", index=1,
                   member_path=NAME)
        self.check([(NAME, XML), (NAME, XML)], 2, "member-ambiguous")

    def test_o12_unsafe_names_and_kinds(self):
        for name in ("../x.lvproj", "/abs.lvproj", "a\\b.lvproj", "C:x.lvproj", "a//b.lvproj"):
            self.check([(name, XML)], 2, "member-path-unsafe")
        self.check([("dir/", b"")], 2, "member-path-unsafe")
        for name, data in (("inner.zip", rs.build_zip([("a.lvproj", XML)])),
                           ("lib.lvlibp", b"x"), ("x.lvproj", b"PK\x03\x04" + b"\x00" * 30)):
            self.check([(name, data)], 3, "nested-archive")
        for name, data in (("x.vi", b"RSRC\r\n" + b"\x00" * 32), ("x.txt", b"text")):
            self.check([(name, data)], 3, "unsupported-family")

    def test_o12_containers(self):
        for name in ("plain.zip", "plain.bin"):
            path = self.write(name, b"this is not a zip file")
            link = {"member_index": 0, "member_path": NAME, "member_sha256": "0" * 64}
            got, outline = self.compare(path, link)
            self.assertEqual((got, outline["reason"]), (2, "container-invalid"))
        data = rs.build_zip([(NAME, XML * 50), ("b.txt", b"b" * 100)])
        cut = self.write("cut.zip", data[:len(data) // 2])
        got, outline = self.compare(cut, {"member_index": 0, "member_path": NAME,
                                          "member_sha256": "0" * 64})
        self.assertEqual((got, outline["reason"]), (2, "container-invalid"))
        enc = bytearray(rs.build_zip([(NAME, XML)]))
        enc[6] |= 0x1
        enc[enc.rindex(b"PK\x01\x02") + 8] |= 0x1
        path = self.write("enc.zip", bytes(enc))
        got, outline = self.compare(path, {"member_index": 0, "member_path": NAME,
                                           "member_sha256": rs.sha256_bytes(XML)})
        self.assertEqual((got, outline["reason"]), (2, "container-invalid"))
        directory = self.work / "dir.zip"
        directory.mkdir()
        got, outline = self.compare(directory, {"member_index": 0, "member_path": NAME,
                                                "member_sha256": "0" * 64})
        self.assertEqual((got, outline["reason"]), (1, "path-not-regular-file"))
        target = self.write("real.zip", rs.build_zip([(NAME, XML)]))
        link = self.work / "link.zip"
        os.symlink(target, link)
        got, outline = self.compare(link, {"member_index": 0, "member_path": NAME,
                                           "member_sha256": rs.sha256_bytes(XML)})
        self.assertEqual((got, outline["reason"]), (1, "path-not-regular-file"))

    def test_o12_member_content(self):
        big = b"\x00" * (16 * 1024 * 1024 + 1)
        self.check([(NAME, big)], 2, "member-too-large")
        bom = rs.BOM + XML.replace(b"UTF-8", b"ISO-8859-1")
        self.check([(NAME, bom)], 2, "encoding-unsupported", member_sha=rs.sha256_bytes(bom))
        bad = b'<Project LVVersion="1"><A></Project>'
        self.check([(NAME, bad)], 2, "not-well-formed", member_sha=rs.sha256_bytes(bad))
        none = b"<Project><A/></Project>"
        self.check([(NAME, none)], 2, "unknown-save-version", member_sha=rs.sha256_bytes(none))

    def test_o12_the_thirteen_slice_2_reasons_are_all_reached(self):
        for method in (self.test_o12_hashes_and_addressing, self.test_o12_unsafe_names_and_kinds,
                       self.test_o12_containers, self.test_o12_member_content):
            method()
        self.assertEqual(self.reasons, SLICE_2_REASONS)
        self.assertEqual(len(self.reasons), 13)

    def test_o12_a_missing_container(self):
        got, outline = self.compare(self.work / "absent.zip",
                                    {"member_index": 0, "member_path": NAME,
                                     "member_sha256": "0" * 64})
        self.assertEqual((got, outline["reason"]), (1, "path-not-regular-file"))


if __name__ == "__main__":
    unittest.main()
