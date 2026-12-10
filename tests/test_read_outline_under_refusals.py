"""U8 and U9: the refusals of `--under` and the check order (spec 0256, #1142 findings 1 and 4).

Nothing here needs the prepared cache; no test skips. U9 reruns slice 3's O11 (file: all nine
fixtures and the missing path) and O12 (member: the 13 slice 2 reasons) with an `--under` that
is invalid or names no element, and expects slice 3's reason, status, exit, family and gap.
"""
import unittest

import read_support as rs
import test_read_outline_refusals as slice3

PROJECT = (b'<?xml version="1.0" encoding="UTF-8"?>\n<Project LVVersion="15008000">'
           b'<Item Name="a"><Item Name="b"/></Item><Item Name="c"/><Item Name="d"/></Project>\n')
MEMBER_NAME = "Inner/Synth.lvproj"
INVALID = [
    "", "Project", "/Project/", "//Project", "/Project/Item", "/Project/Item[0]",
    "/Project/Item[01]", "/Project/Item[1000000000]", "/Project/Item[" + "1" * 5000 + "]",
    "/Project[1]", "/Wrong", "/Project/@LVVersion", "/Project/text()",
    "/Project/Item[1]/text()/utf8-sha256", "/Project/{u}x[1]", "/Project/Item[1] ",
    # #1142 finding 1: STEP's `$` accepts a final newline and its `\d` non-ASCII digits
    "/Project/Item[1]\n", "/Project/Item[١]"]
NOT_FOUND = ["/Project/Item[999]", "/Project/Nope[1]", "/Project/Item[1]/Item[999]"]
USAGE = [["--under"], ["--case", "X"], ["--locator", "L"]]


class PrefixRefusals(rs.UnderWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.path = self.write("P.lvproj", PROJECT)
        self.container = self.write("c.zip", rs.build_zip([(MEMBER_NAME, PROJECT)]))
        self.modes = [
            ["read-xml-outline", str(self.path), "--expect-sha256", rs.sha256_bytes(PROJECT)],
            ["read-xml-member-outline", str(self.container), "--expect-sha256",
             rs.sha256_bytes(self.container.read_bytes()), "--member-index", "0",
             "--member-path", MEMBER_NAME, "--expect-member-sha256",
             rs.sha256_bytes(PROJECT)]]

    def test_u8_the_cases_are_18_3_and_3(self):
        self.assertEqual((len(INVALID), len(NOT_FOUND), len(USAGE)), (18, 3, 3))
        self.assertEqual(len(set(INVALID)), 18)

    def test_u8_an_invalid_prefix_is_locator_invalid(self):
        for args in self.modes:
            for prefix in INVALID:
                result = self.run_outline(*args, "--under", prefix, code=1,
                                          reason="locator-invalid", status="error")
                self.assertIsNone(result["outline"], repr(prefix))
                self.assertNotEqual(result["reason"], "internal")
                self.assertTrue(result["message"], repr(prefix))

    def test_u8_a_prefix_naming_no_element_is_under_not_found(self):
        for args in self.modes:
            for prefix in NOT_FOUND:
                result = self.run_outline(*args, "--under", prefix, code=2,
                                          reason="under-not-found", status="refused")
                self.assertIsNone(result["outline"])
                self.assertIn("such children", result["message"])

    def test_u8_missing_value_and_foreign_options_are_usage(self):
        for args in self.modes:
            for extra in USAGE:
                result = self.run_outline(*args, *extra, code=1, reason="usage", status="error")
                self.assertIsNone(result["outline"])

    def test_u8_canonical_prefixes_are_read(self):
        for args in self.modes:
            for prefix, total in (("/Project", 5), ("/Project/Item[1]", 2),
                                  ("/Project/Item[1]/Item[1]", 1), ("/Project/Item[3]", 1)):
                outline = self.run_outline(*args, "--under", prefix, code=0, reason=None,
                                           status="read")["outline"]
                self.assertEqual((outline["under"], outline["total_entries"]), (prefix, total))


class FileCheckOrder(slice3.FileRefusals):
    """O11 with an invalid prefix: the prefix never masks a slice 1 reason."""

    under = "nonsense"

    def both(self, path, sha, code, reason):
        before = rs.sha256_file(path) if path.is_file() else None
        outline = self.run_outline("read-xml-outline", str(path), "--expect-sha256", sha,
                                   "--under", self.under)
        got_outline, _ = rs.run_json("read-xml-outline", str(path), "--expect-sha256", sha,
                                     "--under", self.under)
        got_values, ref = rs.run_json("read-xml-values", str(path), "--expect-sha256", sha,
                                      "--locator", "/Library/@LVVersion")
        self.assertEqual((got_outline, outline["reason"]), (got_values, reason))
        self.assertEqual(got_outline, code)
        self.assert_no_native_claim(ref)
        for key in slice3.COMPARED:
            self.assertEqual(outline[key], ref[key], key)
        self.assertIsNone(outline["outline"])
        self.assertEqual(outline["values"], [])
        self.assertEqual(rs.sha256_file(path) if path.is_file() else None, before)
        return got_outline, outline


class FileCheckOrderAbsentPrefix(FileCheckOrder):
    """O11 with a valid prefix that names no element."""

    under = "/Library/Nope[1]"


class MemberCheckOrder(slice3.MemberRefusals):
    """O12 with an invalid prefix: the prefix never masks a slice 2 reason."""

    under = "/Project/Item"

    def compare(self, container, link, **kw):
        if container.is_file():
            values = self.values_args(container, link, slice3.LOCATOR, **kw)
        else:
            values = ["read-xml-member-values", str(container), "--expect-sha256", "0" * 64,
                      "--member-index", "0", "--member-path", slice3.NAME,
                      "--expect-member-sha256", "0" * 64, "--locator", slice3.LOCATOR]
        outline_args = ["read-xml-member-outline"] + values[1:-2] + ["--under", self.under]
        got_outline, outline = rs.run_json(*outline_args)
        got_values, ref = rs.run_json(*values)
        self.run_outline(*outline_args)
        self.assertEqual(got_outline, got_values, outline["message"])
        self.assert_member_no_native_claim(ref)
        for key in slice3.COMPARED + ("member",):
            self.assertEqual(outline[key], ref[key], key)
        self.assertIsNone(outline["outline"])
        self.assertEqual(set(outline), rs.MEMBER_OUTLINE_FIELDS)
        self.assertNotEqual(outline["status"], "read")
        self.reasons.add(outline["reason"])
        return got_outline, outline


if __name__ == "__main__":
    unittest.main()
