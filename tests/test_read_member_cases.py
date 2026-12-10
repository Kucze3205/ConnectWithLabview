"""S1-S3: the two archive development cases read from the prepared cache (spec 0250).

Every test skips as a whole, with the reason, without `LABVIEW_ENVIRONMENT`; no subtest skips
and then asserts a total. Expected values come from the case files, never from `lvagent`.
"""
import unittest

import read_support as rs

CASES = {"project-archive-ppl": (rs.PPL_ARCHIVE_CASE, "lvproj", 2, (132, 44, 0)),
         "class-archive-another-actor": (rs.CLASS_ARCHIVE_CASE, "lvclass", 45, (21, 4, 2))}


class MemberInventory(rs.MemberNoNativeClaim, unittest.TestCase):
    def read_case(self, name):
        case_path, fam, index, _ = CASES[name]
        case, container, member = rs.cache_archive(self, case_path)
        link = case["artifact"]["archive_member_chain"][0]
        code, result = rs.run_json("read-xml-member-inventory", str(container),
                                   "--expect-sha256", link["container_sha256"],
                                   "--expect-member-sha256", link["member_sha256"],
                                   "--case", str(case_path))
        self.assertEqual(code, 0, (result["reason"], result["message"]))
        self.assertEqual((result["status"], result["family"]), ("read", fam))
        self.assertEqual(result["member"]["index"], index)
        self.assertEqual(result["member"]["path"], link["member_path"])
        self.assertEqual(result["member"]["sha256"], link["member_sha256"])
        self.assertEqual(result["sha256"], link["container_sha256"])
        self.assertEqual(result["case"]["member_sha256"], link["member_sha256"])
        self.assertEqual(result["case"]["container_sha256"], link["container_sha256"])
        self.assert_member_no_native_claim(result)
        matches = rs.assert_inventory_equals_case(self, result, case)
        self.assertEqual(matches, len(result["values"]))
        absent = {e["claim_id"] for e in case["reference_inventory"] if not e.get("citations")}
        self.assertEqual(len(absent), 2)
        self.assertEqual({v["claim_id"] for v in result["values"]} & absent, set())
        return result

    def test_s1_project_member(self):
        result = self.read_case("project-archive-ppl")
        self.assertEqual(len(result["values"]), 176)
        self.assertEqual(rs.count_by_leaf([v["locator"] for v in result["values"]]),
                         (132, 44, 0))

    def test_s2_class_member(self):
        result = self.read_case("class-archive-another-actor")
        self.assertEqual(len(result["values"]), 27)
        self.assertEqual(rs.count_by_leaf([v["locator"] for v in result["values"]]), (21, 4, 2))

    def test_s3_counts_and_total(self):
        counts = {name: len(self.read_case(name)["values"]) for name in CASES}
        self.assertEqual(counts, {"project-archive-ppl": 176, "class-archive-another-actor": 27})
        self.assertEqual(sum(counts.values()), 203)


if __name__ == "__main__":
    unittest.main()
