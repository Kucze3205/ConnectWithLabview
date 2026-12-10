"""R2 and R10: the independent XML keys and the accepted key checker (spec 0247)."""
import subprocess
import sys
import unittest

import read_support as rs

KEYS = {
    "library-specialty": ["positive-control-key-0191", "positive-control-key-0203"],
    "library-icon-tests": ["positive-control-key-0204-icon-tests"],
}
CHECKER = rs.CHALLENGES / "check_xml_keys.py"


def key_path(name):
    return rs.CHALLENGES / f"{name}.json"


def run_checker(*args):
    proc = subprocess.run([sys.executable, "-B", str(CHECKER), *args], cwd=rs.REPO,
                          capture_output=True, timeout=120)
    return proc.returncode, proc.stdout.decode("utf-8")


class IndependentKeys(rs.NoNativeClaim, unittest.TestCase):
    def test_r2_read_xml_values_returns_the_key_values(self):
        rs.require_cache(self)
        total = 0
        for case_name, keys in KEYS.items():
            case = rs.load_json(rs.CASES / f"{case_name}.json")
            artifact = rs.cache_artifact(self, case)
            for key in keys:
                sha, claims = rs.check_xml_keys.load_claims(key_path(key))
                self.assertEqual(sha, rs.sha256_file(artifact), key)
                args = ["read-xml-values", str(artifact), "--expect-sha256", sha]
                for _cid, _value, locator in claims:
                    args += ["--locator", locator]
                code, result = rs.run_json(*args)
                self.assertEqual(code, 0, (key, result["reason"], result["message"]))
                self.assertEqual(len(result["values"]), len(claims))
                for got, (_cid, value, locator) in zip(result["values"], claims):
                    self.assertEqual(got["locator"], locator)
                    self.assertTrue(got["found"], (key, locator))
                    self.assertEqual(got["value"], value, (key, locator))
                    self.assertIsNone(got["claim_id"])
                    total += 1
                self.assert_no_native_claim(result)
        self.assertEqual(total, 20)


class KeyCheckerAgrees(unittest.TestCase):
    def test_r10_checker_agrees_with_keys_and_inventories(self):
        for case_name, keys in KEYS.items():
            code, out = run_checker(*[str(key_path(k)) for k in keys],
                                    "--inventory", str(rs.CASES / f"{case_name}.json"))
            self.assertEqual((code, out.strip()), (0, "xml keys: 10/10 OK"), case_name)

    def test_r10_checker_agrees_with_keys_and_artifacts(self):
        rs.require_cache(self)
        for case_name, keys in KEYS.items():
            case = rs.load_json(rs.CASES / f"{case_name}.json")
            artifact = rs.cache_artifact(self, case)
            code, out = run_checker(*[str(key_path(k)) for k in keys],
                                    "--artifact", str(artifact),
                                    "--inventory", str(rs.CASES / f"{case_name}.json"))
            self.assertEqual((code, out.strip()), (0, "xml keys: 10/10 OK"), case_name)

    def test_r10_checker_hash_is_the_specified_one(self):
        self.assertEqual(rs.sha256_file(CHECKER),
                         "63f01c0ec6b90222c5587f6569a562d8d4bbcff59ee85dd41ffb8c10a4a63de3")


if __name__ == "__main__":
    unittest.main()
