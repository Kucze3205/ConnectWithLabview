"""S4-S5: member values against the independent resolver and against slice 1 (spec 0250).

Both skip as a whole without `LABVIEW_ENVIRONMENT`.
"""
import pathlib
import tempfile
import unittest

import read_support as rs

CASE_PATHS = (rs.PPL_ARCHIVE_CASE, rs.CLASS_ARCHIVE_CASE)


def member_args(container, link, *locators):
    args = ["read-xml-member-values", str(container), "--expect-sha256", link["container_sha256"],
            "--member-index", str(link["member_index"]), "--member-path", link["member_path"],
            "--expect-member-sha256", link["member_sha256"]]
    for loc in locators:
        args += ["--locator", loc]
    return args


class MemberKeys(rs.MemberNoNativeClaim, unittest.TestCase):
    def test_s4_values_equal_check_xml_keys_resolve(self):
        agreed = []
        for case_path in CASE_PATHS:
            case, container, member = rs.cache_archive(self, case_path)
            link = case["artifact"]["archive_member_chain"][0]
            locators = [loc for _, loc, _ in rs.expected_pairs(case)]
            code, result = rs.run_json(*member_args(container, link, *locators))
            self.assertEqual(code, 0, result["message"])
            self.assert_member_no_native_claim(result)
            self.assertEqual(len(result["values"]), len(locators))
            agreed.append(sum(
                1 for got in result["values"]
                if got["found"] and got["value"] == rs.resolve_independently(member,
                                                                           got["locator"])))
        self.assertEqual(agreed, [176, 27])

    def test_s5_same_values_as_slice_1_on_the_extracted_member(self):
        sizes = []
        for case_path in CASE_PATHS:
            case, container, member = rs.cache_archive(self, case_path)
            link = case["artifact"]["archive_member_chain"][0]
            locators = [loc for _, loc, _ in rs.expected_pairs(case)]
            code, from_zip = rs.run_json(*member_args(container, link, *locators))
            self.assertEqual(code, 0, from_zip["message"])
            self.assert_member_no_native_claim(from_zip)
            with tempfile.TemporaryDirectory(prefix="lvagent-s5-") as tmp:
                extracted = pathlib.Path(tmp) / pathlib.PurePosixPath(link["member_path"]).name
                extracted.write_bytes(member)
                args = ["read-xml-values", str(extracted), "--expect-sha256",
                        link["member_sha256"]]
                for loc in locators:
                    args += ["--locator", loc]
                code, from_file = rs.run_json(*args)
            self.assertEqual(code, 0, from_file["message"])
            self.assert_no_native_claim(from_file)
            self.assertEqual(from_zip["values"], from_file["values"])
            sizes.append(len(from_zip["values"]))
        self.assertEqual(sizes, [176, 27])


if __name__ == "__main__":
    unittest.main()
