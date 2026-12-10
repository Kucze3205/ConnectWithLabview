"""T5 and T7 of docs/research/0233-writing-product-spec.md, plus review #1010
N2 (root Type="Project"), N4 (mutated files pass their own hash) and N5
(text-encoding-unsupported).

Every refusal must exit with its documented code and leave the file byte-identical.
"""
import hashlib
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
LOCATOR = ("./Item[@Name='My Computer']/Item[@Name='Build Specifications']"
           "/Item[@Name='AF PPL']/Property[@Name='Bld_version.build']")
TARGET_LINE = b'\t\t\t\t<Property Name="Bld_version.build" Type="Int">2</Property>\n'


def sha256(data):
    return hashlib.sha256(data).hexdigest()


class Refusals(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-test-"))
        self.original = ORIGINAL.read_bytes()
        self.assertEqual(self.original.count(TARGET_LINE), 1)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, data, name="AF PPL Build.lvproj"):
        path = self.tmp / name
        path.write_bytes(data)
        return path

    def mutate(self, old, new):
        """The original with one textual mutation; returns the file and its own hash (N4)."""
        self.assertEqual(self.original.count(old), 1)
        data = self.original.replace(old, new)
        return self.write(data), sha256(data)

    def assertRefused(self, path, reason, code=2, **kwargs):
        before = path.read_bytes()
        args = dict(path=str(path), locator=LOCATOR, expect_sha256=sha256(before),
                    expect_text="2", new_text="3")
        args.update(kwargs)
        result, exit_code = cli.set_property_text(**args)
        self.assertEqual((result["status"], result["reason"], exit_code),
                         ("refused", reason, code), result.get("message"))
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), [path.name])
        self.assertIsNone(result["after_sha256"])
        self.assertEqual(result["changes"], [])
        self.assertEqual(result["overall_writing"], "unverified")
        return result


class T5Refusals(Refusals):
    def test_no_op(self):
        self.assertRefused(self.write(self.original), "no-op", new_text="2")

    def test_wrong_expected_text(self):
        self.assertRefused(self.write(self.original), "property-precondition", expect_text="1")

    def test_wrong_locator_major(self):
        locator = LOCATOR.replace("Bld_version.build", "Bld_version.major")
        self.assertRefused(self.write(self.original), "property-precondition", locator=locator)

    def test_wrong_original(self):
        changed = self.original[:3347] + b"1" + self.original[3348:]
        self.assertRefused(self.write(changed), "original-hash", expect_sha256=ORIGINAL_SHA256)

    def test_duplicate_property(self):
        path, _ = self.mutate(TARGET_LINE, TARGET_LINE * 2)
        self.assertRefused(path, "locator-count")

    def test_missing_property(self):
        self.assertRefused(self.write(self.original), "locator-count",
                           locator=LOCATOR.replace("Bld_version.build", "Bld_version.none"))

    def test_property_type_str(self):
        path, _ = self.mutate(TARGET_LINE, TARGET_LINE.replace(b'Type="Int"', b'Type="Str"'))
        self.assertRefused(path, "property-precondition")

    def test_property_with_child(self):
        path, _ = self.mutate(TARGET_LINE, TARGET_LINE.replace(b">2<", b">2<x/><"))
        self.assertRefused(path, "property-precondition")

    def test_target_is_not_a_property(self):
        self.assertRefused(self.write(self.original), "property-precondition",
                           locator="./Item[@Name='My Computer']")

    def test_new_text_not_int(self):
        self.assertRefused(self.write(self.original), "new-text-invalid", new_text="x")

    def test_new_text_with_markup_is_invalid(self):
        self.assertRefused(self.write(self.original), "new-text-invalid", new_text="3<")


class EncodingRefusals(Refusals):
    def test_character_reference(self):
        path, _ = self.mutate(TARGET_LINE, TARGET_LINE.replace(b">2<", b">&#50;<"))
        self.assertRefused(path, "text-encoding-unsupported")

    def test_cdata(self):
        path, _ = self.mutate(TARGET_LINE, TARGET_LINE.replace(b">2<", b"><![CDATA[2]]><"))
        self.assertRefused(path, "text-encoding-unsupported")

    def test_whitespace_variance(self):
        path, _ = self.mutate(TARGET_LINE, TARGET_LINE.replace(b">2<", b"> 2<"))
        self.assertRefused(path, "property-precondition")

    def test_comment_inside_text(self):
        path, _ = self.mutate(TARGET_LINE, TARGET_LINE.replace(b">2<", b">2<!--c--><"))
        self.assertRefused(path, "text-encoding-unsupported")

    def test_non_utf8_declaration(self):
        path, _ = self.mutate(b"encoding='UTF-8'", b"encoding='ISO-8859-1'")
        self.assertRefused(path, "text-encoding-unsupported")


class RootRefusals(Refusals):
    def test_root_type_must_be_project(self):
        path, _ = self.mutate(b'<Project Type="Project"', b'<Project Type="Library"')
        self.assertRefused(path, "root-precondition")

    def test_root_tag_must_be_project(self):
        data = self.original.replace(b"<Project ", b"<Library ", 1).replace(
            b"</Project>", b"</Library>")
        self.assertRefused(self.write(data), "root-precondition")

    def test_not_well_formed(self):
        self.assertRefused(self.write(self.original[:-20]), "not-well-formed")


class T7UnsupportedFamilies(Refusals):
    def test_rsrc_vi(self):
        result = self.assertRefused(self.write(b"RSRC\r\n\x00\x03LVINLBVW", "Actor.vi"),
                                    "unsupported-family", code=3)
        self.assertIn("docs/research/poc/edit-readiness.md", result["gap"])

    def test_rsrc_magic_wins_over_lvproj_extension(self):
        self.assertRefused(self.write(b"RSRC\r\n\x00\x03", "fake.lvproj"),
                           "unsupported-family", code=3)

    def test_packed_library(self):
        result = self.assertRefused(self.write(b"\x00\x01", "Core.lvlibp"),
                                    "unsupported-family", code=3)
        self.assertIn("W6", result["gap"])

    def test_class(self):
        # `.lvlib` is no longer family-refused (writing slice 2, spec T7 change): its refusals
        # are tests/test_wp2_edit.py T13; the family-04 text is in the exit-2 `lvlib-scope` result.
        result = self.assertRefused(self.write(b"<?xml version='1.0'?><Library/>", "A.lvclass"),
                                    "unsupported-family", code=3)
        self.assertIn("family-03", result["gap"])

    def test_unknown_extension(self):
        result = self.assertRefused(self.write(b"<x/>", "notes.xml"), "unsupported-family", code=3)
        self.assertIn("limitation-unsupported-family-or-version", result["gap"])

    def test_project_without_lvversion(self):
        path, _ = self.mutate(b' LVVersion="20008000"', b"")
        result = self.assertRefused(path, "unknown-save-version")
        self.assertIn("limitation-unknown-save-version", result["gap"])


if __name__ == "__main__":
    unittest.main()
