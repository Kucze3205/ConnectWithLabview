"""Shared helpers of the tests/test_read_*.py files (reader slice 1, spec 0247).

Expected values come from the case files and from `check_xml_keys.resolve`, never from
`lvagent.xmlread`. Cache-dependent tests skip as a whole when `LABVIEW_ENVIRONMENT` is unset.
"""
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import xml.etree.ElementTree as ET

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

CASES = REPO / "benchmark" / "cases" / "dev"
CHALLENGES = REPO / "benchmark" / "challenges"
PROJECT = REPO / "benchmark" / "real-project-0107" / "original.lvproj"
PROJECT_SHA256 = "1d5e140df788ce1f91c89241bbdb1227c5e4cc6fdf6efbbd820974bbe6082dcf"
PROJECT_CASE = CASES / "project-ppl.json"

FIELDS = {"status", "reason", "message", "command", "path", "family", "sha256", "size", "root",
          "version_declaration", "case", "values", "native", "overall_reading", "gap", "limits"}
VALUE_FIELDS = {"claim_id", "locator", "found", "value", "error"}
NATIVE_FIELDS = {"resolved_dependencies", "class_inheritance", "effective_scope",
                 "resolved_membership", "connector_and_types", "behavior"}

_spec = importlib.util.spec_from_file_location("check_xml_keys", CHALLENGES / "check_xml_keys.py")
check_xml_keys = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_xml_keys)


def sha256_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def run_cli(*args):
    """Spawn the documented form `PYTHONPATH=src python3 -B -m lvagent` from the repo root."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONPATH"] = "src"
    return subprocess.run([sys.executable, "-B", "-m", "lvagent", *args], cwd=REPO, env=env,
                          capture_output=True, timeout=120)


def run_json(*args):
    """Return `(exit_code, result)`; stdout must be exactly one JSON object."""
    proc = run_cli(*args)
    return proc.returncode, json.loads(proc.stdout.decode("utf-8"))


def cache_root():
    """The prepared cache's `actor-framework/` directory, or None."""
    env = os.environ.get("LABVIEW_ENVIRONMENT")
    if not env:
        return None
    root = pathlib.Path(env) / "actor-framework"
    return root if root.is_dir() else None


def require_cache(test):
    """Skip the whole test, with the reason, when the prepared cache is not available."""
    if cache_root() is None:
        test.skipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/: the prepared "
                      "cache is needed for this test")


def cache_artifact(test, case):
    """Path of the case's artifact in the cache; skip when its hash differs from the case."""
    require_cache(test)
    path = cache_root() / case["artifact"]["path"]
    if not path.is_file() or sha256_file(path) != case["artifact"]["sha256"]:
        test.skipTest(f"cache artifact {case['artifact']['path']} is missing or differs from "
                      "the case artifact.sha256")
    return path


def load_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def expected_pairs(case):
    """`[(claim_id, locator, atomic_fact.value)]` for every citation of the case (test side)."""
    return [(e["claim_id"], c["locator"]["expression"], e["atomic_fact"]["value"])
            for e in case["reference_inventory"] for c in e.get("citations") or []]


def assert_inventory_equals_case(test, result, case):
    """Compare `values` to `atomic_fact.value` in the test; utf8-sha256 leaves are compared to the inventory hex, not recomputed here."""
    pairs = expected_pairs(case)
    test.assertEqual(len(result["values"]), len(pairs))
    matches = 0
    for got, (cid, loc, want) in zip(result["values"], pairs):
        test.assertEqual((got["claim_id"], got["locator"]), (cid, loc))
        test.assertTrue(got["found"], (cid, loc, got["error"]))
        test.assertIsInstance(got["value"], str)
        if got["value"] == want:
            matches += 1
    return matches


def resolve_independently(artifact_bytes, locator):
    """Expected value from `check_xml_keys.resolve`; the utf8-sha256 leaf is hashed here."""
    root = ET.fromstring(artifact_bytes)
    if locator.endswith("/text()/utf8-sha256"):
        text = check_xml_keys.resolve(root, locator[:-len("/utf8-sha256")])
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    return check_xml_keys.resolve(root, locator)


class NoNativeClaim:
    """Mixin: `assert_no_native_claim(result)` for R5."""

    def assert_no_native_claim(self, result):
        self.assertEqual(set(result), FIELDS)
        for name in NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertEqual(result["version_declaration"]["authority"], "declaration-only")
        self.assertIn("No LabVIEW was run", result["limits"])

        def scalars(obj):
            if isinstance(obj, dict):
                for v in obj.values():
                    yield from scalars(v)
            elif isinstance(obj, list):
                for v in obj:
                    yield from scalars(v)
            else:
                yield obj
        # no field except the read values themselves may claim correctness
        shell = {k: v for k, v in result.items() if k != "values"}
        for s in scalars(shell):
            self.assertNotIn(s, ("correct", "MET"))
            self.assertNotIsInstance(s, float)

