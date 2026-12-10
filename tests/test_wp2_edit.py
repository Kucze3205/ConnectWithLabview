"""T10-T16 of docs/research/0247-writing-slice2-spec.md (sha256 fca763ac...): the WP2 `.lvlib`
`NI.Lib.Version` text edit, its refusals (T13) and the self-check against wrong outputs (T14).

Two fixtures: a synthetic `.lvlib` built here (always runs) and the exact original read from
`$LABVIEW_ENVIRONMENT/actor-framework/...` (a test that needs it skips as a whole, with a
reason, without it; nothing is copied into the repository). Expected values come from the WP2
key (benchmark/writing/wp2-key-0238.json) and the contract (method.json:864-890), never from
the tool's output. Every refusal test states the hash it passes (#1099 N4).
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

from lvagent import cli, xmltext  # noqa: E402

LOCATOR = "./Property[@Name='NI.Lib.Version']"
PINNED_SHA256 = "83bd104933f209b839fa8438fbff3e380f6a5ad2e7289e76cb6c38dd1a6287d0"
OUTPUT_SHA256 = "5c2e4f843a861a18cb8c1257ef9f0b59a269f9ee9e0d484dceb6e510f96b6a92"
ORIGINAL_SUBPATH = ("actor-framework", "Core", "ActorFramework", "AF Specialty Messages.lvlib")
WRONG_OUTPUT_SHA256 = {  # wp2-key-0238.json:122-125
    "W2": "d755f62d5771b3103690f9ecff073dcb58fe529a0fa02d6f5efddf2d5b7b96e3",
    "W3": "4fcc6b30d1211e5359ea6b95791c12c0c28fc145b62ec40fbb41b69e3fbbb617",
    "W4": "4d873c0a8abd2c3177af9d0ca8daa63e01488937c6ff41b97b2918d687cb7c92",
    "W5": "a03e37ed8c1be8dab5ba4438e2c345b4860bd3ffe6be9084436a79eca17c67f1",
}
VERSION_LINE = b'\t<Property Name="NI.Lib.Version" Type="Str">1.0.0.0</Property>\n'
SOURCE_LINE = b'\t<Property Name="NI.Lib.SourceVersion" Type="Int">536903680</Property>\n'
SYNTHETIC = (
    b"\xef\xbb\xbf<?xml version='1.0' encoding='UTF-8'?>\n"
    b'<Library LVVersion="20008000">\n'
    b'\t<Property Name="NI.Lib.Icon" Type="Bin">)!#!!!!!!!)!"1!&amp;!!!-!%!!!@````]!!!!</Property>\n'
    + VERSION_LINE + SOURCE_LINE +
    b'\t<Item Name="Batch Msg.lvclass" Type="LVClass" URL="../Batch Msg/Batch Msg.lvclass"/>\n'
    b'\t<Item Name="Reply Msg.lvclass" Type="LVClass" URL="../Reply Msg/Reply Msg.lvclass"/>\n'
    b"</Library>\n")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def original_bytes(test):
    """The exact WP2 original from the prepared cache; skip the whole test without it."""
    env = os.environ.get("LABVIEW_ENVIRONMENT")
    path = pathlib.Path(env).joinpath(*ORIGINAL_SUBPATH) if env else None
    if path is None or not path.is_file():
        test.skipTest("LABVIEW_ENVIRONMENT is unset or has no AF Specialty Messages.lvlib: the "
                      "exact WP2 original is needed for this test (not committed, licence "
                      "notice open)")
    data = path.read_bytes()
    if sha256(data) != PINNED_SHA256:
        test.skipTest("the cached AF Specialty Messages.lvlib differs from the pinned original")
    return data


def differing_offsets(a, b):
    return [i for i, (x, y) in enumerate(zip(a, b)) if x != y]


class Workspace(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, data, name="AF Specialty Messages.lvlib"):
        path = self.tmp / name
        path.write_bytes(data)
        return path

    def edit(self, path, **kwargs):
        args = dict(path=str(path), locator=LOCATOR, expect_sha256=sha256(path.read_bytes()),
                    expect_text="1.0.0.0", new_text="1.1.0.0")
        args.update(kwargs)
        return cli.set_property_text(**args)

    def assertRefused(self, data, reason, code=2, name="AF Specialty Messages.lvlib", **kwargs):
        """Refusal on `data`. Unless `expect_sha256` is given, the file's own sha256 is passed."""
        path = self.write(data, name)
        result, exit_code = self.edit(path, **kwargs)
        self.assertEqual((result["status"], result["reason"], exit_code),
                         ("refused", reason, code), result.get("message"))
        self.assertEqual(path.read_bytes(), data)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), [path.name])
        self.assertIsNone(result["after_sha256"])
        self.assertEqual(result["changes"], [])
        self.assertEqual(result["accepted_task"], "none")
        self.assertEqual(result["overall_writing"], "unverified")
        return result


def assert_native_unverified(test, result):
    test.assertEqual(result["native"], {
        "native_validity": "unexecuted", "dependency_resolution": "unexecuted",
        "build": "unexecuted", "behavior": "unexecuted", "save_version": "unverified"})
    test.assertEqual(result["overall_writing"], "unverified")
    test.assertIn(result["text_correctness"], ("unexecuted", "unverified"))
    test.assertIn(result["root_version_declaration"], ("unexecuted", "unverified"))


class T10OriginalEdit(Workspace):
    def test_wp2_exact_edit(self):
        original = original_bytes(self)
        path = self.write(original)
        result, code = self.edit(path, expect_sha256=PINNED_SHA256)
        self.assertEqual((code, result["status"]), (0, "edited"), result["message"])
        output = path.read_bytes()
        self.assertEqual(sha256(output), OUTPUT_SHA256)
        self.assertEqual(len(output), 1401)
        self.assertEqual(result["after_sha256"], OUTPUT_SHA256)
        self.assertEqual((result["size_before"], result["size_after"]), (1401, 1401))
        self.assertEqual(result["changes"], [{"offset": 1094, "line": 5,
                                              "removed_hex": "312e302e302e30",
                                              "inserted_hex": "312e312e302e30"}])
        # The key's one-byte fact (offset 1096, 30 -> 31) is checked here, not reported.
        self.assertEqual(differing_offsets(original, output), [1096])
        self.assertEqual((original[1096], output[1096]), (0x30, 0x31))
        self.assertEqual(result["accepted_task"], "WP2-library-version-text")
        self.assertEqual((result["family"], result["before_text"], result["after_text"]),
                         ("lvlib", "1.0.0.0", "1.1.0.0"))
        self.assertEqual(result["version_declaration"], {
            "attribute": "LVVersion", "value": "20008000", "preserved": True,
            "authority": "declaration-only"})
        assert_native_unverified(self, result)
        self.assertEqual(result["text_correctness"], "unverified")

    def test_wp2_dry_run_on_the_original(self):
        original = original_bytes(self)
        path = self.write(original)
        result, code = self.edit(path, expect_sha256=PINNED_SHA256, dry_run=True)
        self.assertEqual((code, result["status"]), (0, "dry-run"))
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(result["after_sha256"], OUTPUT_SHA256)
        self.assertEqual(result["accepted_task"], "WP2-library-version-text")

    def test_already_edited_original_is_refused_by_the_pinned_hash(self):
        # R1 on the original: the key's output with the pinned hash gives original-hash.
        original = original_bytes(self)
        edited = original[:1096] + b"1" + original[1097:]
        self.assertEqual(sha256(edited), OUTPUT_SHA256)
        self.assertRefused(edited, "original-hash", expect_sha256=PINNED_SHA256)


class T11SyntheticEdit(Workspace):
    def test_one_byte_differs_and_everything_else_is_kept(self):
        path = self.write(SYNTHETIC)
        result, code = self.edit(path)
        self.assertEqual((code, result["status"]), (0, "edited"), result["message"])
        output = path.read_bytes()
        offset = SYNTHETIC.index(b"1.0.0.0")
        self.assertEqual(differing_offsets(SYNTHETIC, output), [offset + 2])
        self.assertEqual(output, SYNTHETIC.replace(b">1.0.0.0<", b">1.1.0.0<"))
        self.assertTrue(output.startswith(b"\xef\xbb\xbf<?xml version='1.0' encoding='UTF-8'?>\n"
                                          b'<Library LVVersion="20008000">\n'))
        self.assertTrue(output.endswith(b"</Library>\n"))
        self.assertNotIn(b"\r", output)
        for kept in (SOURCE_LINE, b'<Property Name="NI.Lib.Icon" Type="Bin">',
                     b'<Item Name="Batch Msg.lvclass"', b'<Item Name="Reply Msg.lvclass"'):
            self.assertIn(kept, output)
        self.assertEqual(result["changes"], [{
            "offset": offset, "line": SYNTHETIC.count(b"\n", 0, offset) + 1,
            "removed_hex": "312e302e302e30", "inserted_hex": "312e312e302e30"}])
        self.assertEqual(result["accepted_task"], "none")
        self.assertIn("no accepted check", result["coverage"])
        self.assertIn("NI.Lib.Version", result["coverage"])
        self.assertEqual(result["after_sha256"], sha256(output))
        self.assertTrue(all(result["self_check"]["checks"].values()))
        assert_native_unverified(self, result)

    def test_other_version_numbers_are_accepted_without_a_task_label(self):
        data = SYNTHETIC.replace(b">1.0.0.0<", b">2.10.3.4<")
        path = self.write(data)
        result, code = self.edit(path, expect_text="2.10.3.4", new_text="2.11.0.0")
        self.assertEqual((code, result["accepted_task"]), (0, "none"), result["message"])
        self.assertEqual(path.read_bytes(), data.replace(b">2.10.3.4<", b">2.11.0.0<"))

    def test_pinned_hash_does_not_label_a_synthetic_file(self):
        # The label needs the pinned hash AND the passed hash check on the same bytes.
        self.assertRefused(SYNTHETIC, "original-hash", expect_sha256=PINNED_SHA256)

    def test_lvlib_hash_refusal_keeps_the_lvlib_coverage_and_limits_text(self):
        result = self.assertRefused(SYNTHETIC, "original-hash", expect_sha256="0" * 64)
        self.assertEqual(result["coverage"], cli.NO_COVERAGE_LVLIB)
        self.assertEqual(result["limits"], cli.LIMITS + cli.LIMITS_LVLIB)


class T12DryRun(Workspace):
    def test_dry_run_leaves_the_file_and_reports_the_change(self):
        path = self.write(SYNTHETIC)
        real, _ = self.edit(self.write(SYNTHETIC, "copy.lvlib"))
        result, code = self.edit(path, dry_run=True)
        self.assertEqual((code, result["status"]), (0, "dry-run"))
        self.assertEqual(path.read_bytes(), SYNTHETIC)
        self.assertEqual(result["changes"], real["changes"])
        self.assertEqual(result["after_sha256"], real["after_sha256"])
        self.assertEqual(result["text_correctness"], "unexecuted")
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()),
                         ["AF Specialty Messages.lvlib", "copy.lvlib"])


class T13Refusals(Workspace):
    """Each refusal passes the hash named in its test (the file's own unless stated)."""

    def test_r1_text_already_new_own_hash(self):
        self.assertRefused(SYNTHETIC.replace(b">1.0.0.0<", b">1.1.0.0<"), "property-precondition")

    def test_r1_text_already_new_pinned_hash(self):
        self.assertRefused(SYNTHETIC.replace(b">1.0.0.0<", b">1.1.0.0<"), "original-hash",
                           expect_sha256=PINNED_SHA256)

    def test_r2_duplicate_root_level_property_own_hash(self):
        self.assertRefused(SYNTHETIC.replace(VERSION_LINE, VERSION_LINE * 2), "locator-count")

    def test_r2_missing_property_own_hash(self):
        self.assertRefused(SYNTHETIC.replace(VERSION_LINE, b""), "locator-count")

    def test_r2b_property_also_nested_elsewhere_own_hash(self):
        nested = (b'\t<Item Name="X" Type="Folder">\n\t\t'
                  b'<Property Name="NI.Lib.Version" Type="Str">1.0.0.0</Property>\n\t</Item>\n')
        self.assertRefused(SYNTHETIC.replace(b"</Library>", nested + b"</Library>"),
                           "locator-count")

    def test_r3_type_int_own_hash(self):
        self.assertRefused(SYNTHETIC.replace(VERSION_LINE, VERSION_LINE.replace(b"Str", b"Int")),
                           "property-precondition")

    def test_property_with_child_own_hash(self):
        self.assertRefused(SYNTHETIC.replace(b">1.0.0.0<", b">1.0.0.0<x/><"),
                           "property-precondition")

    def test_text_not_old_own_hash(self):
        self.assertRefused(SYNTHETIC, "property-precondition", expect_text="1.0.0.1")

    def test_r4_other_lvversion_with_pinned_hash(self):
        self.assertRefused(SYNTHETIC.replace(b"20008000", b"21008000"), "original-hash",
                           expect_sha256=PINNED_SHA256)

    def test_other_locator_is_out_of_scope_matching_hash(self):
        result = self.assertRefused(
            SYNTHETIC, "lvlib-scope", locator="./Property[@Name='NI.Lib.SourceVersion']",
            expect_text="536903680", new_text="536903681")
        self.assertIn("family-04", result["gap"])
        self.assertIn("WP2-library-version-text", result["gap"])

    def test_item_locator_is_out_of_scope_matching_hash(self):
        self.assertRefused(SYNTHETIC, "lvlib-scope", locator="./Item[@Name='Batch Msg.lvclass']")

    def test_hash_is_checked_before_scope(self):
        self.assertRefused(SYNTHETIC, "original-hash", expect_sha256="0" * 64,
                           locator="./Property[@Name='NI.Lib.SourceVersion']")

    def test_root_project_own_hash(self):
        data = SYNTHETIC.replace(b"<Library ", b'<Project Type="Project" ').replace(
            b"</Library>", b"</Project>")
        self.assertRefused(data, "root-precondition")

    def test_no_lvversion_own_hash(self):
        result = self.assertRefused(SYNTHETIC.replace(b' LVVersion="20008000"', b""),
                                    "unknown-save-version")
        self.assertIn("limitation-unknown-save-version", result["gap"])

    def test_new_text_not_a_four_part_number_own_hash(self):
        for new in ("1.1", "x", "1.1.0.0<", "1.1.0.0.0", "-1.0.0.0"):
            with self.subTest(new=new):
                self.assertRefused(SYNTHETIC, "new-text-invalid", new_text=new)
                self.assertFalse(any(p.name != "AF Specialty Messages.lvlib"
                                     for p in self.tmp.iterdir()))

    def test_new_text_equals_old_own_hash(self):
        self.assertRefused(SYNTHETIC, "no-op", new_text="1.0.0.0")

    def test_entity_in_text_own_hash(self):
        self.assertRefused(SYNTHETIC.replace(b">1.0.0.0<", b">1.0.&#48;.0<"),
                           "text-encoding-unsupported")

    def test_cdata_in_text_own_hash(self):
        self.assertRefused(SYNTHETIC.replace(b">1.0.0.0<", b"><![CDATA[1.0.0.0]]><"),
                           "text-encoding-unsupported")

    def test_comment_in_text_own_hash(self):
        self.assertRefused(SYNTHETIC.replace(b">1.0.0.0<", b">1.0.0.0<!--c--><"),
                           "text-encoding-unsupported")

    def test_non_utf8_declaration_own_hash(self):
        self.assertRefused(SYNTHETIC.replace(b"encoding='UTF-8'", b"encoding='ISO-8859-1'"),
                           "text-encoding-unsupported")

    def test_not_well_formed_own_hash(self):
        self.assertRefused(SYNTHETIC[:-12], "not-well-formed")

    def test_lvclass_is_still_an_unsupported_family(self):
        result = self.assertRefused(SYNTHETIC, "unsupported-family", code=3, name="A.lvclass")
        self.assertIn("family-03", result["gap"])

    def test_lvlibp_is_still_an_unsupported_family(self):
        self.assertRefused(SYNTHETIC, "unsupported-family", code=3, name="A.lvlibp")

    def test_rsrc_magic_wins_over_the_lvlib_extension(self):
        self.assertRefused(b"RSRC\r\n\x00\x03", "unsupported-family", code=3, name="fake.lvlib")


class T14WrongOutputsAreRejected(Workspace):
    """The key's wrong outputs, rebuilt from the input bytes, fail `xmltext.verify`."""

    def target(self, data):
        return xmltext.find_property(data, LOCATOR, "1.0.0.0", cli.family.WRITE_SPECS["lvlib"])

    def wrong_outputs(self, data):
        i = data.index(b">1.0.0.0<") + 1
        source = data.index(b">536903680<") + 1 + 8
        return {
            # W1-like: right text, but BOM and final newline dropped.
            "W1": data[3:i + 2] + b"1" + data[i + 3:-1],
            "W2": data[:source] + b"1" + data[source + 1:],
            "W3": data[:i + 6] + b"1" + data[i + 7:],
            "W4": (data[:i + 2] + b"1" + data[i + 3:]).replace(b"\n", b"\r\n"),
            "W5": data[:i + 2] + b"1" + data[i + 3:-1],
        }

    def check(self, data, with_key_hashes):
        target = self.target(data)
        new = b"1.1.0.0"
        good = data[:target.start] + new + data[target.end:]
        self.assertTrue(all(xmltext.verify(data, good, target, new, LOCATOR, "1.1.0.0").values()))
        wrong = self.wrong_outputs(data)
        for name, output in wrong.items():
            with self.subTest(wrong=name):
                if with_key_hashes and name in WRONG_OUTPUT_SHA256:
                    self.assertEqual(sha256(output), WRONG_OUTPUT_SHA256[name])
                checks = xmltext.verify(data, output, target, new, LOCATOR, "1.1.0.0")
                self.assertFalse(all(checks.values()), checks)

    def test_synthetic(self):
        self.check(SYNTHETIC, with_key_hashes=False)

    def test_original(self):
        self.check(original_bytes(self), with_key_hashes=True)

    def test_verify_applies_the_family_root_contract(self):
        data = SYNTHETIC
        target = self.target(data)
        new = b"1.1.0.0"
        good = data[:target.start] + new + data[target.end:]
        as_project = good.replace(b"<Library ", b'<Project Type="Project" ').replace(
            b"</Library>", b"</Project>")
        checks = xmltext.verify(data, as_project, target, new, LOCATOR, "1.1.0.0")
        self.assertFalse(checks["lvversion_unchanged"])


class T15SliceOneIntact(Workspace):
    def test_lvproj_still_checks_project_root_and_int_type(self):
        lvproj = (b"<?xml version='1.0' encoding='UTF-8'?>\n"
                  b'<Project Type="Project" LVVersion="20008000">\n'
                  b'\t<Property Name="N" Type="Str">1.0.0.0</Property>\n</Project>\n')
        path = self.write(lvproj, "A.lvproj")
        result, code = self.edit(path, locator="./Property[@Name='N']")
        self.assertEqual((result["reason"], code), ("property-precondition", 2))
        data = lvproj.replace(b"Str", b"Int").replace(b"1.0.0.0", b"2")
        path = self.write(data, "B.lvproj")
        result, code = self.edit(path, locator="./Property[@Name='N']", expect_text="2",
                                 new_text="3")
        self.assertEqual((result["status"], code, result["accepted_task"]), ("edited", 0, "none"))
        self.assertIn(".lvproj", result["coverage"])

    def test_lvproj_does_not_apply_the_lvlib_scope_or_text_shape(self):
        data = (b"<?xml version='1.0' encoding='UTF-8'?>\n"
                b'<Project Type="Project" LVVersion="20008000">\n'
                b'\t<Property Name="NI.Lib.Version" Type="Int">7</Property>\n</Project>\n')
        path = self.write(data, "C.lvproj")
        result, code = self.edit(path, locator="./Property[@Name='NI.Lib.Version']",
                                 expect_text="7", new_text="8")
        self.assertEqual((result["status"], code), ("edited", 0))
        self.assertEqual(path.read_bytes(), data.replace(b">7<", b">8<"))


class T16NoNativeClaim(Workspace):
    def test_every_lvlib_result_keeps_native_fields_unverified(self):
        path = self.write(SYNTHETIC)
        results = [self.edit(path, dry_run=True)[0], self.edit(path)[0],
                   self.edit(path, new_text="x")[0],
                   self.edit(path, locator="./Item", expect_sha256=sha256(
                       path.read_bytes()))[0]]
        for result in results:
            assert_native_unverified(self, result)
            self.assertNotIn("correct", (result["text_correctness"],
                                         result["root_version_declaration"]))
            self.assertIn("No LabVIEW was run", result["limits"])
            self.assertIn("NI.Lib.Version", result["limits"])


if __name__ == "__main__":
    unittest.main()
