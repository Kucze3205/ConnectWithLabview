"""T1, T4, T8 and the dry-run case of docs/research/0233-writing-product-spec.md.

Expected values come from the accepted WP1 contract
(benchmark/writing/method.json:569-581) and the spec's independently recomputed
output hash, never from the tool's own output.
"""
import hashlib
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from lvagent import cli  # noqa: E402

ORIGINAL = REPO / "benchmark" / "real-project-0107" / "original.lvproj"
ORIGINAL_SHA256 = "1d5e140df788ce1f91c89241bbdb1227c5e4cc6fdf6efbbd820974bbe6082dcf"
OUTPUT_SHA256 = "8d984c2efd827a7b16f0f44fbaaf89adba0e031e2af743444f09f674c96e0e42"
LOCATOR = ("./Item[@Name='My Computer']/Item[@Name='Build Specifications']"
           "/Item[@Name='AF PPL']/Property[@Name='Bld_version.build']")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Workspace(unittest.TestCase):
    """A temp workspace holding a copy of the WP1 original; benchmark/ is never written."""

    def setUp(self):
        self.original_before = sha256(ORIGINAL.read_bytes())
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-test-"))
        self.workspace = self.tmp / "workspace"
        self.workspace.mkdir()
        self.project = self.workspace / "AF PPL Build.lvproj"
        shutil.copyfile(ORIGINAL, self.project)
        self.original = ORIGINAL.read_bytes()

    def tearDown(self):
        shutil.rmtree(self.tmp)
        self.assertEqual(sha256(ORIGINAL.read_bytes()), self.original_before)

    def edit(self, **kwargs):
        args = dict(path=str(self.project), locator=LOCATOR, expect_sha256=ORIGINAL_SHA256,
                    expect_text="2", new_text="3")
        args.update(kwargs)
        return cli.set_property_text(**args)


class T1WP1Edit(Workspace):
    def test_wp1_edit_produces_the_accepted_one_byte_delta(self):
        result, code = self.edit()
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "edited")
        output = self.project.read_bytes()
        self.assertEqual(output, self.original[:3347] + b"3" + self.original[3348:])
        self.assertEqual(sha256(output), OUTPUT_SHA256)
        self.assertEqual(len(output), 5806)
        self.assertEqual(result["after_sha256"], OUTPUT_SHA256)
        self.assertEqual(result["before_sha256"], ORIGINAL_SHA256)
        self.assertEqual((result["size_before"], result["size_after"]), (5806, 5806))
        self.assertEqual(result["changes"], [
            {"offset": 3347, "line": 42, "removed_hex": "32", "inserted_hex": "33"}])
        self.assertEqual((result["before_text"], result["after_text"]), ("2", "3"))

    def test_exactly_one_byte_differs(self):
        self.edit()
        output = self.project.read_bytes()
        diffs = [i for i, (a, b) in enumerate(zip(self.original, output)) if a != b]
        self.assertEqual(diffs, [3347])

    def test_wp1_target_is_labelled_with_its_accepted_task(self):
        result, _ = self.edit()
        self.assertEqual(result["accepted_task"], "WP1-project-build-text")

    def test_refused_wp1_request_is_not_labelled_with_the_accepted_task(self):
        # Review #1014 F1: WP1 bytes with a wrong --expect-sha256 are refused, not accepted.
        result, code = self.edit(expect_sha256="0" * 64)
        self.assertEqual((result["status"], result["reason"], code), ("refused", "original-hash", 2))
        self.assertEqual(result["accepted_task"], "none")
        self.assertIn("no accepted check", result["coverage"])
        self.assertEqual(self.project.read_bytes(), self.original)

    def test_failed_wp1_write_is_not_labelled_with_the_accepted_task(self):
        result, code = self.edit(splice=lambda data, s, e, new: data[:s] + new + new + data[e:])
        self.assertEqual((result["status"], code), ("error", 1))
        self.assertEqual(result["accepted_task"], "none")

    def test_wp1_dry_run_is_labelled_with_its_accepted_task(self):
        result, code = self.edit(dry_run=True)
        self.assertEqual((result["status"], code), ("dry-run", 0))
        self.assertEqual(result["accepted_task"], "WP1-project-build-text")

    def test_other_value_on_wp1_property_has_no_accepted_check(self):
        result, code = self.edit(new_text="4")
        self.assertEqual(code, 0)
        self.assertEqual(result["accepted_task"], "none")
        self.assertIn("no accepted check", result["coverage"])


class T4Workspace(Workspace):
    def test_file_set_sentinel_and_preserved_original_are_unchanged(self):
        sentinel = self.workspace / "LICENSE.txt"
        sentinel.write_bytes(b"sentinel \r\n bytes\n")
        preserved = self.tmp / "preserved-original.lvproj"
        shutil.copyfile(ORIGINAL, preserved)
        preserved_before = sha256(preserved.read_bytes())
        files_before = sorted(os.listdir(self.workspace))

        result, code = self.edit()

        self.assertEqual(code, 0)
        self.assertEqual(sorted(os.listdir(self.workspace)), files_before)
        self.assertEqual(sentinel.read_bytes(), b"sentinel \r\n bytes\n")
        self.assertEqual(sha256(preserved.read_bytes()), preserved_before)
        self.assertEqual(sorted(os.listdir(self.tmp)), ["preserved-original.lvproj", "workspace"])

    def test_file_mode_is_kept(self):
        os.chmod(self.project, 0o640)
        self.edit()
        self.assertEqual(self.project.stat().st_mode & 0o777, 0o640)


class T8FailureRestore(Workspace):
    def test_faulty_splice_is_detected_and_original_restored(self):
        def faulty_splice(data, start, end, new):
            # Correct splice plus one unrelated byte change elsewhere.
            out = bytearray(data[:start] + new + data[end:])
            out[10] = ord("X")
            return bytes(out)

        files_before = sorted(os.listdir(self.workspace))
        result, code = self.edit(splice=faulty_splice)

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["reason"], "post-write-verification")
        self.assertTrue(result["restored"])
        self.assertEqual(self.project.read_bytes(), self.original)
        self.assertEqual(result["after_sha256"], ORIGINAL_SHA256)
        self.assertEqual(sorted(os.listdir(self.workspace)), files_before)
        self.assertEqual(result["overall_writing"], "unverified")

    def test_splice_that_changes_size_is_detected(self):
        result, code = self.edit(splice=lambda data, s, e, new: data[:s] + new + new + data[e:])
        self.assertEqual((result["status"], code), ("error", 1))
        self.assertEqual(self.project.read_bytes(), self.original)


class DryRun(Workspace):
    def test_dry_run_reports_the_delta_and_leaves_the_file_unchanged(self):
        files_before = sorted(os.listdir(self.workspace))
        result, code = self.edit(dry_run=True)
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "dry-run")
        self.assertEqual(self.project.read_bytes(), self.original)
        self.assertEqual(sorted(os.listdir(self.workspace)), files_before)
        self.assertEqual(result["after_sha256"], OUTPUT_SHA256)
        self.assertEqual(result["changes"], [
            {"offset": 3347, "line": 42, "removed_hex": "32", "inserted_hex": "33"}])
        self.assertEqual(result["text_correctness"], "unexecuted")


if __name__ == "__main__":
    unittest.main()
