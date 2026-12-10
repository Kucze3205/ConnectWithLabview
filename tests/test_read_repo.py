"""R1: the repository project original read through the project-ppl inventory (spec 0247)."""
import unittest

import read_support as rs


class RepoProjectValues(rs.NoNativeClaim, unittest.TestCase):
    def test_r1_every_project_ppl_value_equals_the_case(self):
        case = rs.load_json(rs.PROJECT_CASE)
        code, result = rs.run_json("read-xml-inventory", str(rs.PROJECT),
                                   "--expect-sha256", rs.PROJECT_SHA256,
                                   "--case", str(rs.PROJECT_CASE))
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "read")
        self.assertEqual(result["family"], "lvproj")
        self.assertEqual(len(result["values"]), 170)
        self.assertTrue(all(set(v) == rs.VALUE_FIELDS and v["found"] for v in result["values"]))
        self.assertEqual(rs.assert_inventory_equals_case(self, result, case), 170)
        self.assert_no_native_claim(result)

    def test_r1_values_agree_with_the_independent_resolver(self):
        case = rs.load_json(rs.PROJECT_CASE)
        data = rs.PROJECT.read_bytes()
        code, result = rs.run_json("read-xml-inventory", str(rs.PROJECT),
                                   "--expect-sha256", rs.PROJECT_SHA256,
                                   "--case", str(rs.PROJECT_CASE))
        self.assertEqual(code, 0)
        for got in result["values"]:
            self.assertEqual(got["value"], rs.resolve_independently(data, got["locator"]))
        self.assertEqual(case["artifact"]["sha256"], rs.PROJECT_SHA256)


if __name__ == "__main__":
    unittest.main()
