"""The agent-facing contract: the documented invocation, one JSON object on
stdout and the exit codes of docs/product/cli.md (review #1010 N3, N6, N8).

The CLI is spawned exactly as documented: `PYTHONPATH=src python3 -B -m lvagent`
from the repository root. `-I` is not used because it ignores PYTHONPATH.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
ORIGINAL = REPO / "benchmark" / "real-project-0107" / "original.lvproj"
ORIGINAL_SHA256 = "1d5e140df788ce1f91c89241bbdb1227c5e4cc6fdf6efbbd820974bbe6082dcf"
OUTPUT_SHA256 = "8d984c2efd827a7b16f0f44fbaaf89adba0e031e2af743444f09f674c96e0e42"
LOCATOR = ("./Item[@Name='My Computer']/Item[@Name='Build Specifications']"
           "/Item[@Name='AF PPL']/Property[@Name='Bld_version.build']")
FIELDS = {"status", "reason", "message", "command", "path", "family", "accepted_task",
          "coverage", "before_sha256", "after_sha256", "size_before", "size_after", "changes",
          "locator", "before_text", "after_text", "version_declaration", "text_correctness",
          "root_version_declaration", "self_check", "native", "overall_writing", "gap",
          "restored", "limits"}


def run_cli(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONPATH"] = "src"
    proc = subprocess.run([sys.executable, "-B", "-m", "lvagent", *args], cwd=REPO, env=env,
                          capture_output=True, timeout=60)
    return proc


class CliContract(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-test-"))
        self.project = self.tmp / "AF PPL Build.lvproj"
        shutil.copyfile(ORIGINAL, self.project)

    def tearDown(self):
        shutil.rmtree(self.tmp)
        self.assertFalse(list((REPO / "src").rglob("__pycache__")))

    def edit_args(self, *extra, new_text="3"):
        return ("set-property-text", str(self.project), "--locator", LOCATOR,
                "--expect-sha256", ORIGINAL_SHA256, "--expect-text", "2",
                "--new-text", new_text, *extra)

    def json_of(self, proc):
        result = json.loads(proc.stdout)
        self.assertIsInstance(result, dict)
        self.assertEqual(set(result), FIELDS)
        return result

    def test_documented_invocation_edits_wp1(self):
        proc = run_cli(*self.edit_args())
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = self.json_of(proc)
        self.assertEqual(result["status"], "edited")
        self.assertEqual(hashlib.sha256(self.project.read_bytes()).hexdigest(), OUTPUT_SHA256)
        self.assertEqual(result["accepted_task"], "WP1-project-build-text")

    def test_dry_run_exits_zero_and_writes_nothing(self):
        proc = run_cli(*self.edit_args("--dry-run"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(self.json_of(proc)["status"], "dry-run")
        self.assertEqual(self.project.read_bytes(), ORIGINAL.read_bytes())

    def test_refusal_exits_two(self):
        proc = run_cli(*self.edit_args(new_text="2"))
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(self.json_of(proc)["reason"], "no-op")

    def test_unsupported_family_exits_three(self):
        vi = self.tmp / "Actor.vi"
        vi.write_bytes(b"RSRC\r\n\x00\x03")
        proc = run_cli("set-property-text", str(vi), "--locator", LOCATOR, "--expect-sha256",
                       "0" * 64, "--expect-text", "2", "--new-text", "3")
        self.assertEqual(proc.returncode, 3)
        self.assertEqual(self.json_of(proc)["reason"], "unsupported-family")
        self.assertEqual(vi.read_bytes(), b"RSRC\r\n\x00\x03")

    def test_usage_error_exits_one_with_error_status(self):
        proc = run_cli("set-property-text", str(self.project), "--locator", LOCATOR)
        self.assertEqual(proc.returncode, 1)
        result = self.json_of(proc)
        self.assertEqual((result["status"], result["reason"]), ("error", "usage"))

    def test_bad_hash_argument_is_a_usage_error(self):
        proc = run_cli("set-property-text", str(self.project), "--locator", LOCATOR,
                       "--expect-sha256", "abc", "--expect-text", "2", "--new-text", "3")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.json_of(proc)["reason"], "usage")

    def test_missing_file_is_an_error(self):
        proc = run_cli("set-property-text", str(self.tmp / "none.lvproj"), "--locator", LOCATOR,
                       "--expect-sha256", ORIGINAL_SHA256, "--expect-text", "2",
                       "--new-text", "3")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.json_of(proc)["reason"], "path-not-regular-file")

    def test_invalid_locator_is_an_error(self):
        args = list(self.edit_args())
        args[args.index("--locator") + 1] = "/Project"
        proc = run_cli(*args)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.json_of(proc)["reason"], "locator-invalid")
        self.assertEqual(self.project.read_bytes(), ORIGINAL.read_bytes())

    def test_non_wp1_target_is_labelled_without_accepted_check(self):
        args = list(self.edit_args())
        args[args.index("--locator") + 1] = LOCATOR.replace("build", "major")
        args[args.index("--expect-text") + 1] = "1"
        proc = run_cli(*args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = self.json_of(proc)
        self.assertEqual(result["accepted_task"], "none")
        self.assertIn("family-04", result["coverage"])

    def test_help_names_the_command(self):
        proc = run_cli("--help")
        self.assertEqual(proc.returncode, 0)
        self.assertIn(b"set-property-text", proc.stdout)


if __name__ == "__main__":
    unittest.main()
