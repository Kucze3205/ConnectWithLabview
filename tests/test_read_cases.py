"""R6: every non-archive XML development case read from the prepared cache (spec 0247).

The whole class skips without `LABVIEW_ENVIRONMENT`; no subtest skips and then asserts a total.
"""
import unittest

import read_support as rs

CASE_COUNTS = {"project-ppl": 170, "project-debug-ppl": 182, "library-specialty": 10,
               "library-icon-tests": 10, "library-debug": 27, "library-framework": 139,
               "class-stop-msg": 48, "class-actor": 264}


class CaseSweep(rs.NoNativeClaim, unittest.TestCase):
    def setUp(self):
        rs.require_cache(self)

    def test_r6_every_case_matches_its_inventory(self):
        total = 0
        for name, want in CASE_COUNTS.items():
            case_path = rs.CASES / f"{name}.json"
            case = rs.load_json(case_path)
            artifact = rs.cache_artifact(self, case)
            code, result = rs.run_json("read-xml-inventory", str(artifact),
                                       "--expect-sha256", case["artifact"]["sha256"],
                                       "--case", str(case_path))
            self.assertEqual(code, 0, (name, result["reason"], result["message"]))
            self.assertEqual(len(result["values"]), want, name)
            matches = rs.assert_inventory_equals_case(self, result, case)
            self.assertEqual(matches, want, name)
            self.assert_no_native_claim(result)
            total += matches
        self.assertEqual(total, 850)

    def test_r6_values_agree_with_the_independent_resolver(self):
        case_path = rs.CASES / "library-framework.json"
        case = rs.load_json(case_path)
        artifact = rs.cache_artifact(self, case)
        data = artifact.read_bytes()
        code, result = rs.run_json("read-xml-inventory", str(artifact),
                                   "--expect-sha256", case["artifact"]["sha256"],
                                   "--case", str(case_path))
        self.assertEqual(code, 0)
        for got in result["values"]:
            self.assertEqual(got["value"], rs.resolve_independently(data, got["locator"]))


if __name__ == "__main__":
    unittest.main()
