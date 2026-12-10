"""S7-S13 and S15/S16 on refusals; #1119 N1 and N2 (spec 0250).

Every case builds a small zip with `zipfile` in a temporary workspace; nothing needs the
prepared cache. `run_member` also checks that no file is created or changed (S15).
"""
import contextlib
import io
import json
import os
import unittest
from unittest import mock

import read_support as rs

NAME = "Inner/AF PPL.lvproj"
LOCATOR = "/Project/@LVVersion"
XML = b'<?xml version="1.0" encoding="UTF-8"?>\n<Project LVVersion="15008000"><A>t</A></Project>\n'


class Base(rs.MemberWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def zip_with(self, entries, name="c.zip"):
        """`(container_path, link)` of a zip made from `entries`; link addresses entry 0."""
        container = self.write(name, rs.build_zip(entries))
        first_name, first_data = entries[0]
        link = rs.chain_link(name, container.read_bytes(), 0, first_name, first_data)
        return container, link

    def refuse(self, entries, code, reason, status="refused", index=None, member_path=None,
               member_sha=None, container_sha=None):
        container, link = self.zip_with(entries)
        return self.run_member(*self.values_args(container, link, LOCATOR, index=index,
                                                 member_path=member_path, member_sha=member_sha,
                                                 container_sha=container_sha),
                               code=code, reason=reason, status=status)

    def case_file(self, name, mutate):
        container, link = self.zip_with([(NAME, XML), ("other.txt", b"x")])
        case = rs.archive_case(self.project_case, link)
        mutate(case, link)
        case_path = self.write(name, json.dumps(case).encode("utf-8"))
        return container, link, case_path


class HashAndCaseRefusals(Base):
    def test_s7_wrong_container_hash(self):
        self.refuse([(NAME, XML)], 2, "original-hash", container_sha="0" * 64)

    def test_s7_wrong_member_hash(self):
        result = self.refuse([(NAME, XML)], 2, "member-hash", member_sha="0" * 64)
        self.assertEqual(result["member"]["sha256"], rs.sha256_bytes(XML))

    def test_s7_case_with_another_container_hash(self):
        def mutate(case, link):
            for chain in [case["artifact"]["archive_member_chain"]] + [
                    c["archive_member_chain"] for e in case["reference_inventory"]
                    for c in e.get("citations") or []]:
                chain[0]["container_sha256"] = "0" * 64
        container, link, case_path = self.case_file("a.json", mutate)
        self.run_member(*self.inventory_args(container, case_path, member_sha=link["member_sha256"]),
                        code=2, reason="case-mismatch", status="refused")

    def test_s7_case_with_another_member_hash(self):
        def mutate(case, link):
            for chain in [case["artifact"]["archive_member_chain"]] + [
                    c["archive_member_chain"] for e in case["reference_inventory"]
                    for c in e.get("citations") or []]:
                chain[0]["member_sha256"] = "0" * 64
            case["artifact"]["sha256"] = "0" * 64
        container, link, case_path = self.case_file("b.json", mutate)
        self.run_member(*self.inventory_args(container, case_path, member_sha=link["member_sha256"]),
                        code=2, reason="case-mismatch", status="refused")

    def test_s7_chain_of_two_links_is_nested(self):
        def mutate(case, link):
            case["artifact"]["archive_member_chain"] = [dict(link), dict(link)]
        container, link, case_path = self.case_file("c.json", mutate)
        result = self.run_member(*self.inventory_args(container, case_path),
                                 code=3, reason="nested-archive", status="refused")
        self.assertIsNone(result["member"])

    def test_s7_chain_of_no_links_is_a_case_mismatch(self):
        def mutate(case, link):
            case["artifact"]["archive_member_chain"] = []
            for entry in case["reference_inventory"]:
                for cit in entry.get("citations") or []:
                    cit["archive_member_chain"] = []
        container, link, case_path = self.case_file("d.json", mutate)
        self.run_member(*self.inventory_args(container, case_path, member_sha=link["member_sha256"]),
                        code=2, reason="case-mismatch", status="refused")

    def test_s7_artifact_sha256_must_equal_the_member_hash(self):
        def mutate(case, link):
            case["artifact"]["sha256"] = "1" * 64
        container, link, case_path = self.case_file("e.json", mutate)
        self.run_member(*self.inventory_args(container, case_path),
                        code=2, reason="case-mismatch", status="refused")

    def test_s7_a_citation_chain_must_equal_the_artifact_chain(self):
        def mutate(case, link):
            case["reference_inventory"][3]["citations"][0]["archive_member_chain"][0][
                "member_index"] = 7
        container, link, case_path = self.case_file("f.json", mutate)
        self.run_member(*self.inventory_args(container, case_path),
                        code=2, reason="case-mismatch", status="refused")

    def test_unusable_case_is_case_invalid(self):
        container, link = self.zip_with([(NAME, XML)])
        case_path = self.write("bad.json", b"{not json")
        self.run_member("read-xml-member-inventory", str(container),
                        "--expect-sha256", rs.sha256_file(container),
                        "--expect-member-sha256", link["member_sha256"], "--case", str(case_path),
                        code=1, reason="case-invalid", status="error")


class AddressingRefusals(Base):
    def test_s8_index_out_of_range(self):
        for index in (5, -1):
            self.refuse([(NAME, XML), ("b.txt", b"b")], 2, "member-missing", index=index)

    def test_s8_name_at_index_differs(self):
        self.refuse([(NAME, XML), ("b.txt", b"b")], 2, "member-missing", index=1,
                    member_path=NAME)

    def test_s8_duplicate_name_is_ambiguous(self):
        self.refuse([(NAME, XML), (NAME, XML)], 2, "member-ambiguous")


class PathSafetyRefusals(Base):
    def test_s9_unsafe_names(self):
        for name in ("../x.lvproj", "/abs.lvproj", "a\\b.lvproj", "C:x.lvproj", "dir/",
                     "a//b.lvproj"):
            with self.subTest(name=name):
                result = self.refuse([(name, XML if not name.endswith("/") else b"")], 2,
                                     "member-path-unsafe")
                self.assertIsNone(result["member"])


class KindRefusals(Base):
    def test_s10_nested_archives(self):
        inner = rs.build_zip([("a.lvproj", XML)])
        for name, data in (("inner.zip", inner), ("lib.lvlibp", b"x"), ("pack.llb", b"x"),
                           ("x.lvproj", b"PK\x03\x04" + b"\x00" * 30)):
            with self.subTest(name=name):
                result = self.refuse([(name, data)], 3, "nested-archive")
                self.assertEqual(result["family"], "archive")

    def test_s10_non_xml_members(self):
        for name, data, fam in (("x.vi", b"RSRC\r\n" + b"\x00" * 32, "rsrc-binary"),
                                ("x.txt", b"text", "unknown"),
                                ("x.lvlib", b"RSRC\r\n" + b"\x00" * 32, "rsrc-binary")):
            with self.subTest(name=name):
                result = self.refuse([(name, data)], 3, "unsupported-family")
                self.assertEqual(result["family"], fam)
                self.assertTrue(result["gap"])


class ContainerRefusals(Base):
    def container_args(self, path):
        return ["read-xml-member-values", str(path), "--expect-sha256", "0" * 64,
                "--member-index", "0", "--member-path", NAME,
                "--expect-member-sha256", "0" * 64, "--locator", LOCATOR]

    def test_s11_not_a_zip(self):
        for name in ("plain.zip", "plain.bin"):
            with self.subTest(name=name):
                path = self.write(name, b"this is not a zip file")
                link = {"member_index": 0, "member_path": NAME, "member_sha256": "0" * 64}
                self.run_member(*self.values_args(path, link, LOCATOR),
                                code=2, reason="container-invalid", status="refused")

    def test_s11_truncated_zip(self):
        data = rs.build_zip([(NAME, XML * 50), ("b.txt", b"b" * 100)])
        path = self.write("cut.zip", data[:len(data) // 2])
        link = {"member_index": 0, "member_path": NAME, "member_sha256": "0" * 64}
        self.run_member(*self.values_args(path, link, LOCATOR),
                        code=2, reason="container-invalid", status="refused")

    def test_s11_encrypted_member(self):
        data = bytearray(rs.build_zip([(NAME, XML)]))
        data[6] |= 0x1                       # local header flag bits
        data[data.rindex(b"PK\x01\x02") + 8] |= 0x1  # central directory flag bits
        path = self.write("enc.zip", bytes(data))
        link = {"member_index": 0, "member_path": NAME, "member_sha256": rs.sha256_bytes(XML)}
        result = self.run_member(*self.values_args(path, link, LOCATOR),
                                 code=2, reason="container-invalid", status="refused")
        self.assertIn("encrypted", result["message"])

    def test_n2_corrupt_deflate_stream_is_container_invalid(self):
        # #1119 N2: zlib.error from a corrupt stream used to fall through to `internal`.
        data = bytearray(rs.build_zip([(NAME, XML * 40)]))
        data[30 + len(NAME)] = 0x07          # BFINAL=1, BTYPE=11: an invalid deflate block
        path = self.write("bad-deflate.zip", bytes(data))
        link = {"member_index": 0, "member_path": NAME, "member_sha256": rs.sha256_bytes(XML)}
        result = self.run_member(*self.values_args(path, link, LOCATOR),
                                 code=2, reason="container-invalid", status="refused")
        self.assertIn("invalid block type", result["message"])

    def test_s11_directory_and_symlink_are_not_regular_files(self):
        directory = self.work / "dir.zip"
        directory.mkdir()
        self.run_member(*self.container_args(directory),
                        code=1, reason="path-not-regular-file", status="error")
        target = self.write("real.zip", rs.build_zip([(NAME, XML)]))
        link = self.work / "link.zip"
        os.symlink(target, link)
        self.run_member(*self.container_args(link),
                        code=1, reason="path-not-regular-file", status="error")

    def test_missing_container(self):
        self.run_member(*self.container_args(self.work / "absent.zip"),
                        code=1, reason="path-not-regular-file", status="error")


class MemberContentRefusals(Base):
    def test_s12_member_above_16_mib(self):
        data = b"\x00" * (16 * 1024 * 1024 + 1)
        container, link = self.zip_with([(NAME, data)])
        self.assertLess(container.stat().st_size, 1024 * 1024)
        self.run_member(*self.values_args(container, link, LOCATOR),
                        code=2, reason="member-too-large", status="refused")

    def test_s12_bom_with_a_non_utf8_declaration(self):
        data = rs.BOM + XML.replace(b"UTF-8", b"ISO-8859-1")
        self.refuse([(NAME, data)], 2, "encoding-unsupported",
                    member_sha=rs.sha256_bytes(data))

    def test_malformed_member(self):
        data = b'<Project LVVersion="1"><A></Project>'
        self.refuse([(NAME, data)], 2, "not-well-formed", member_sha=rs.sha256_bytes(data))

    def test_member_without_lvversion(self):
        data = b"<Project><A/></Project>"
        self.refuse([(NAME, data)], 2, "unknown-save-version", member_sha=rs.sha256_bytes(data))

    def test_s13_invalid_locators(self):
        container, link = self.zip_with([(NAME, XML)])
        for locator in ("/Project/A[0]/text()", "/Library/@LVVersion"):
            with self.subTest(locator=locator):
                result = self.run_member(*self.values_args(container, link, locator),
                                         code=1, reason="locator-invalid", status="error")
                self.assertEqual(result["values"], [])


class FieldSetsAndExit(Base):
    """#1119 N1: the usage and internal paths of the member commands carry `member`."""

    def test_n1_usage_error_has_member(self):
        for command in ("read-xml-member-values", "read-xml-member-inventory"):
            code, result = rs.run_json(command)
            self.assertEqual((code, result["status"], result["reason"]), (1, "error", "usage"))
            self.assertEqual(set(result), rs.MEMBER_FIELDS)
            self.assertIsNone(result["member"])
            self.assertEqual(result["command"], command)

    def test_n1_bad_member_index_is_a_usage_error(self):
        code, result = rs.run_json("read-xml-member-values", "x.zip", "--expect-sha256", "0" * 64,
                                   "--member-index", "two", "--member-path", NAME,
                                   "--expect-member-sha256", "0" * 64, "--locator", LOCATOR)
        self.assertEqual((code, result["reason"]), (1, "usage"))
        self.assertEqual(set(result), rs.MEMBER_FIELDS)

    def test_n1_internal_error_has_member(self):
        from lvagent import cli
        argv = ["read-xml-member-values", "x.zip", "--expect-sha256", "0" * 64,
                "--member-index", "0", "--member-path", NAME,
                "--expect-member-sha256", "0" * 64, "--locator", LOCATOR]
        out = io.StringIO()
        with mock.patch("lvagent.xmlmember.read_member", side_effect=RuntimeError("boom")), \
                contextlib.redirect_stdout(out):
            code = cli.main(argv)
        result = json.loads(out.getvalue())
        self.assertEqual((code, result["status"], result["reason"]), (1, "error", "internal"))
        self.assertEqual(set(result), rs.MEMBER_FIELDS)
        self.assertIsNone(result["member"])
        self.assertEqual(result["path"], "x.zip")

    def test_slice_1_usage_error_keeps_the_16_fields(self):
        code, result = rs.run_json("read-xml-values")
        self.assertEqual((code, result["reason"]), (1, "usage"))
        self.assertEqual(set(result), rs.FIELDS)

    def test_nested_archive_maps_to_exit_3(self):
        from lvagent import xmlread
        result, code = xmlread._finish(xmlread.new_result("read-xml-member-values", "p",
                                                          member=True), "nested-archive", "m")
        self.assertEqual((code, result["status"]), (3, "refused"))
        _, code = xmlread._finish(xmlread.new_result("read-xml-values"), "original-hash", "m")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
