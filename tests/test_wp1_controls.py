"""T2, T3, T6 and T9 of docs/research/0233-writing-product-spec.md.

Each test names the accepted project_text controls it traces to
(benchmark/writing/controls.json). Serialization facts are read from the
original bytes, not from the tool.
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
NATIVE_FIELDS = {"native_validity": "unexecuted", "dependency_resolution": "unexecuted",
                 "build": "unexecuted", "behavior": "unexecuted", "save_version": "unverified"}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def scalar_values(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from scalar_values(item)
    elif isinstance(value, list):
        for item in value:
            yield from scalar_values(item)
    else:
        yield value


class Workspace(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-test-"))
        self.project = self.tmp / "AF PPL Build.lvproj"
        shutil.copyfile(ORIGINAL, self.project)
        self.original = ORIGINAL.read_bytes()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, **kwargs):
        args = dict(path=str(self.project), locator=LOCATOR, expect_sha256=ORIGINAL_SHA256,
                    expect_text="2", new_text="3")
        args.update(kwargs)
        return cli.set_property_text(**args)


class T2Serialization(Workspace):
    """project-bom-removed, project-xml-declaration, project-entity-rewrite,
    project-line-endings, project-final-newline, project-unrelated-byte,
    project-wrong-location-edit, WP1-other-project-bytes."""

    def setUp(self):
        super().setUp()
        self.edit()
        self.output = self.project.read_bytes()

    def test_bom_is_kept(self):
        self.assertEqual(self.original[:3], b"\xef\xbb\xbf")
        self.assertEqual(self.output[:3], b"\xef\xbb\xbf")

    def test_xml_declaration_is_kept(self):
        first = b"\xef\xbb\xbf<?xml version='1.0' encoding='UTF-8'?>"
        self.assertEqual(self.original.split(b"\n")[0], first)
        self.assertEqual(self.output.split(b"\n")[0], first)

    def test_entity_is_not_rewritten(self):
        self.assertEqual(self.original[1073:1077], b"&lt;")
        self.assertEqual(self.output[1073:1077], b"&lt;")
        self.assertEqual(self.output.count(b"&lt;"), self.original.count(b"&lt;"))

    def test_line_endings_final_newline_and_line_count(self):
        self.assertEqual(self.output.count(b"\r"), 0)
        self.assertTrue(self.output.endswith(b"\n"))
        self.assertEqual(self.output.count(b"\n"), self.original.count(b"\n"))

    def test_only_the_target_byte_differs(self):
        self.assertEqual(self.output[:3347], self.original[:3347])
        self.assertEqual(self.output[3348:], self.original[3348:])


class T3Version(Workspace):
    """project-version-drift, WP1-root-version-declaration, W4."""

    def test_root_version_declaration_is_kept_and_not_claimed_native(self):
        result, _ = self.edit()
        output = self.project.read_bytes()
        decl = b'<Project Type="Project" LVVersion="20008000">'
        self.assertEqual(self.original.count(decl), 1)
        self.assertEqual(output.count(decl), 1)
        self.assertEqual(output.count(b"LVVersion="), self.original.count(b"LVVersion="))
        self.assertEqual(result["version_declaration"], {
            "attribute": "LVVersion", "value": "20008000", "preserved": True,
            "authority": "declaration-only"})
        self.assertEqual(result["native"]["save_version"], "unverified")


class T6NoNativeClaim(Workspace):
    """project-false-native_validity/-dependency_resolution/-build/-behavior/
    -save_version/-overall_writing, W5."""

    def results(self):
        broken = self.tmp / "broken.lvproj"
        broken.write_bytes(b"<Project")
        rsrc = self.tmp / "x.vi"
        rsrc.write_bytes(b"RSRC\r\n\x00\x03")
        faulty = lambda data, s, e, new: data[:s] + new + data[e:] + b" "  # noqa: E731
        yield self.edit(dry_run=True)
        yield self.edit(new_text="2")
        yield self.edit(expect_sha256="0" * 64)
        yield self.edit(path=str(broken), expect_sha256=sha256(b"<Project"))
        yield self.edit(path=str(rsrc))
        yield self.edit(path=str(self.tmp / "missing.lvproj"))
        yield self.edit(locator="/abs")
        yield self.edit(splice=faulty)
        yield self.edit()

    def test_every_result_keeps_native_fields_unexecuted_or_unverified(self):
        statuses = set()
        for result, _ in self.results():
            statuses.add(result["status"])
            self.assertEqual(result["native"], NATIVE_FIELDS)
            self.assertEqual(result["overall_writing"], "unverified")
            self.assertIn(result["text_correctness"], ("unexecuted", "unverified"))
            self.assertIn(result["root_version_declaration"], ("unexecuted", "unverified"))
            self.assertNotIn("correct", list(scalar_values(result)))
        self.assertEqual(statuses, {"edited", "dry-run", "refused", "error"})

    def test_edited_result_carries_self_check_not_independent_check(self):
        result, _ = self.edit()
        self.assertEqual(result["text_correctness"], "unverified")
        self.assertEqual(result["root_version_declaration"], "unverified")
        self.assertTrue(all(result["self_check"]["checks"].values()))
        self.assertIn("not an independent check", result["self_check"]["basis"])


class T9AcceptedPins(unittest.TestCase):
    """project-method-invented-save-version, project-method-native-key,
    project-method-overall-pass, project-method-missing-task: drift is visible."""

    PINS = {
        "benchmark/writing/method.json":
            "47f1c183a7b5cb1c034507c58d74b06f82bb110674aff975eba6837895dcf13e",
        "benchmark/writing/controls.json":
            "f477bcd1fbb836d0d9d65835cdccbdc53d499e4c675da6465618778229f7f82f",
        "benchmark/real-project-0107/original.lvproj": ORIGINAL_SHA256,
    }

    def test_accepted_files_match_their_pins(self):
        for rel, pin in self.PINS.items():
            with self.subTest(path=rel):
                self.assertEqual(sha256((REPO / rel).read_bytes()), pin)


if __name__ == "__main__":
    unittest.main()
