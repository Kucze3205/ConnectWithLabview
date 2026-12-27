"""`add-project-item`, `remove-project-item`, `set-project-item-url` (WP3-WP5).

Expected bytes come from benchmark/writing/project-structure-draft-0339.md (`## Edits`), the
original from project-structure-key-0339.json; none is taken from the command under test.
"""
import base64
import contextlib
import hashlib
import io
import json
import os
import pathlib
import shutil
import struct
import sys
import tempfile
import unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import rsrc_support as rsrc  # noqa: E402

from lvagent import cli  # noqa: E402

ADD, REMOVE, URL = "add-project-item", "remove-project-item", "set-project-item-url"
KEY = json.loads((REPO / "benchmark/writing/project-structure-key-0339.json").read_text("utf-8"))
ORIGINAL = base64.b64decode(KEY["original"]["base64"])
ORIGINAL_SHA = "8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a"
FOLDER = "My Computer/G-CLI"
LINE = '\t\t\t<Item Name="{0}" Type="VI" URL="../deployment/{0}"/>\n'
# K `## Edits`: offset, removed, inserted, output size, output sha256.
EDITS = {
    ADD: (1120, b"", LINE.format("BuildVIPackage.vi").encode(), 5896,
          "d5bc7206c92ca752a525b94d8a0b827a276e11acc3712f33c28ea2c9dda63cb5"),
    REMOVE: (1312, LINE.format("Destroy_LV_INI_Token.vi").encode(), b"", 5716,
             "5301a7b17f5d3666281b626571d6ff268bdc52455de053463b54ad97eb4418eb"),
    URL: (1576, b"../PrepareIESource.vi", b"../support/PrepareIESource.vi", 5820,
          "fd11c971f03411362dd4eaeac52eb38fb7cea658e48de2173df6547c1f0f88ed"),
}
REQUESTS = {
    ADD: {"folder": FOLDER, "item_path": "deployment/BuildVIPackage.vi", "after": "ApplyVIPC.vi"},
    REMOVE: {"folder": FOLDER, "item": "Destroy_LV_INI_Token.vi"},
    URL: {"folder": FOLDER, "item": "PrepareIESource.vi",
          "item_path": "support/PrepareIESource.vi"},
}
TASKS = {ADD: "WP3-project-item-add", REMOVE: "WP4-project-item-remove",
         URL: "WP5-project-item-url"}
PLAIN_VI = rsrc.build([("LVSR", 0, b"\0" * 8)])
OWNED_VI = rsrc.build([("LIBN", 0, struct.pack(">I", 1) + rsrc.pstr("Some.lvlib"))])


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def replaced(old, new, data=ORIGINAL):
    assert data.count(old) == 1, old
    return data.replace(old, new)


def item_line(name, data=ORIGINAL):
    start = data.index(f'<Item Name="{name}"'.encode())
    start = data.rfind(b"\n", 0, start) + 1
    return data[start:data.index(b"\n", start) + 1]


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes() if p.is_file() else None
            for p in sorted(root.rglob("*"))}


class Workspace(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.tooling = self.tmp / "Tooling"
        self.project = self.tooling / "CI CD.lvproj"

    def put(self, path, data):
        target = self.tooling / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return target

    def build(self, command, data=ORIGINAL, name="CI CD.lvproj"):
        """The workspace of one task: the project and the files its preconditions name."""
        self.project = self.put(name, data)
        if command == ADD:
            self.put("deployment/BuildVIPackage.vi", PLAIN_VI)
        if command == URL:
            self.put("support/PrepareIESource.vi", PLAIN_VI)

    def run_edit(self, command, request=None, sha=None, **kwargs):
        request = dict(REQUESTS[command], **(request or {}))
        return cli.edit_project_item(command, str(self.project),
                                     sha or sha256(self.project.read_bytes()), **request, **kwargs)

    def assert_refused(self, command, reason, request=None, code=2, **kwargs):
        before = snapshot(self.tmp)
        result, got = self.run_edit(command, request, **kwargs)
        self.assertEqual((result["reason"], got, result["status"]), (reason, code, "refused"),
                         result["message"])
        self.assertEqual((result["accepted_task"], result["changes"]), ("none", []))
        self.assertEqual(snapshot(self.tmp), before)
        return result


class Accepted(Workspace):
    def check(self, command, dry_run):
        offset, removed, inserted, size, digest = EDITS[command]
        self.assertEqual(sha256(ORIGINAL), ORIGINAL_SHA)
        expected = ORIGINAL[:offset] + inserted + ORIGINAL[offset + len(removed):]
        self.assertEqual((len(expected), sha256(expected)), (size, digest))
        self.build(command)
        before = snapshot(self.tmp)
        result, code = self.run_edit(command, sha=ORIGINAL_SHA, dry_run=dry_run)
        self.assertEqual((code, result["status"], result["reason"]),
                         (0, "dry-run" if dry_run else "edited", None), result["message"])
        self.assertEqual((result["command"], result["accepted_task"]), (command, TASKS[command]))
        self.assertIn(TASKS[command], result["coverage"])
        self.assertEqual((result["size_after"], result["after_sha256"]), (size, digest))
        self.assertEqual(result["changes"], [{
            "offset": offset, "line": ORIGINAL.count(b"\n", 0, offset) + 1,
            "removed_hex": removed.hex(), "inserted_hex": inserted.hex()}])
        if not dry_run:
            before["Tooling/CI CD.lvproj"] = expected
        self.assertEqual(snapshot(self.tmp), before)
        self.assertTrue(all(result["self_check"]["checks"].values()))
        self.assertEqual(result["native"]["native_validity"], "unexecuted")
        self.assertEqual(result["overall_writing"], "unverified")
        self.assertIn("LabVIEW loads", result["limits"])

    def test_add(self):
        self.check(ADD, False)

    def test_remove(self):
        self.check(REMOVE, False)

    def test_url(self):
        self.check(URL, False)

    def test_dry_runs(self):
        for command in TASKS:
            with self.subTest(command):
                shutil.rmtree(self.tooling, ignore_errors=True)
                self.check(command, True)

    def assert_unlabelled(self, command, request=None):
        result, code = self.run_edit(command, request)
        self.assertEqual((code, result["status"], result["accepted_task"]), (0, "edited", "none"),
                         result["message"])
        self.assertIn("no accepted check", result["coverage"])

    def test_other_project_is_not_labelled(self):
        for command in TASKS:
            with self.subTest(command):
                self.build(command, replaced(b'LVVersion="20008000"', b'LVVersion="21008000"'))
                self.assert_unlabelled(command)

    def test_other_file_name_is_not_labelled(self):
        self.build(REMOVE, name="Other.lvproj")
        self.assert_unlabelled(REMOVE)

    def test_other_request_is_not_labelled(self):
        self.build(ADD)
        self.assert_unlabelled(ADD, {"after": "Destroy_LV_INI_Token.vi"})
        self.build(REMOVE)
        self.assert_unlabelled(REMOVE, {"item": "ApplyVIPC.vi"})


class Refusals(Workspace):
    def test_1_original_hash(self):
        for command in TASKS:
            with self.subTest(command):
                self.build(command)
                self.assert_refused(command, "original-hash", sha="0" * 64)

    def test_2_folder_count(self):
        folder = b'<Item Name="G-CLI" Type="Folder">'
        start = ORIGINAL.rfind(b"\n", 0, ORIGINAL.index(folder)) + 1
        end = ORIGINAL.index(b"\n\t\t</Item>\n", start) + len(b"\n\t\t</Item>\n")
        for data in (replaced(folder, b'<Item Name="Other" Type="Folder">'),
                     ORIGINAL[:end] + ORIGINAL[start:end] + ORIGINAL[end:],
                     replaced(b'Name="My Computer"', b'Name="Mine"'),
                     replaced(b"</Project>", b'\t<Item Name="My Computer" Type="My Computer"/>\n'
                                             b"</Project>")):
            for command in TASKS:
                self.build(command, data)
                self.assert_refused(command, "folder-count")

    def test_2_anchor_count(self):
        line = item_line("ApplyVIPC.vi")
        for data in (replaced(line, b""), replaced(line, line + line)):
            self.build(ADD, data)
            self.assert_refused(ADD, "anchor-count")

    def test_2_item_count(self):
        for command in (REMOVE, URL):
            line = item_line(REQUESTS[command]["item"])
            for data in (replaced(line, b""), replaced(line, line + line)):
                self.build(command, data)
                self.assert_refused(command, "item-count")

    def test_3_item_exists(self):
        line = item_line("ApplyVIPC.vi")
        for extra in (b'Name="BuildVIPackage.vi" Type="VI" URL="../x.vi"',
                      b'Name="buildvipackage.VI" Type="VI" URL="../x.vi"',
                      b'Name="x.vi" Type="VI" URL="../deployment/BuildVIPackage.vi"'):
            self.build(ADD, replaced(line, line + b"\t\t\t<Item " + extra + b"/>\n"))
            self.assert_refused(ADD, "item-exists")
        self.build(URL, replaced(line, line + b'\t\t\t<Item Name="x.vi" Type="VI" '
                                              b'URL="../support/PrepareIESource.vi"/>\n'))
        self.assert_refused(URL, "item-exists")

    def test_4_target_missing(self):
        for command in (ADD, URL):
            self.build(command)
            target = self.tooling / REQUESTS[command]["item_path"]
            target.unlink()
            self.assert_refused(command, "target-missing")
            target.mkdir()
            self.assert_refused(command, "target-missing")
            target.rmdir()
            os.symlink(self.put("elsewhere.vi", PLAIN_VI), target)
            self.assert_refused(command, "target-missing")
            target.unlink()

    def test_4_old_file_present(self):
        self.build(URL)
        self.put("PrepareIESource.vi", PLAIN_VI)
        self.assert_refused(URL, "old-file-present")

    def test_5_item_has_children(self):
        for command in (REMOVE, URL):
            line = item_line(REQUESTS[command]["item"])
            opened = line.replace(b'"/>\n', b'">\n\t\t\t\t<Property Name="p" Type="Int">1'
                                            b"</Property>\n\t\t\t</Item>\n")
            self.build(command, replaced(line, opened))
            self.assert_refused(command, "item-has-children")

    def test_6_item_referenced(self):
        ref = (b'\t<Property Name="r" Type="Ref">/My Computer/G-CLI/Destroy_LV_INI_Token.vi'
               b"</Property>\n</Project>")
        self.build(REMOVE, replaced(b"</Project>", ref))
        self.assert_refused(REMOVE, "item-referenced")

    def test_7_library_owner(self):
        self.build(ADD)
        self.put("deployment/BuildVIPackage.vi", OWNED_VI)
        self.assert_refused(ADD, "library-owner")

    def test_7_owner_unreadable(self):
        self.build(ADD)
        for data in (b"", b"not a VI", PLAIN_VI[:40],
                     rsrc.build([("LVSR", 0, b"\0" * 8)], file_type=b"LVCC")):
            self.put("deployment/BuildVIPackage.vi", data)
            self.assert_refused(ADD, "owner-unreadable")


class Forms(Workspace):
    def test_name_form(self):
        for bad in ('a"b.vi', "a'b.vi", "a<b.vi", "a%20b.vi", "é.vi", ""):
            self.build(ADD)
            self.assert_refused(ADD, "name-form", {"after": bad})
            for command in (REMOVE, URL):
                self.build(command)
                self.assert_refused(command, "name-form", {"item": bad})

    def test_path_form(self):
        for bad in ("../BuildVIPackage.vi", "a/../b.vi", "./b.vi", "/abs/b.vi", "a//b.vi",
                    "a\\b.vi", 'a/q"q.vi', "b.ctl", "b", ""):
            for command in (ADD, URL):
                self.build(command)
                self.assert_refused(command, "path-form", {"item_path": bad})

    def test_url_above_the_project_folder_or_symbolic(self):
        for url in (b"../../x/ApplyVIPC.vi", b"/&lt;vilib&gt;/ApplyVIPC.vi", b"ApplyVIPC.vi"):
            self.build(ADD, replaced(b"../deployment/ApplyVIPC.vi", url))
            self.assert_refused(ADD, "item-form")
        self.build(URL, replaced(b"../PrepareIESource.vi", b"../../PrepareIESource.vi"))
        self.assert_refused(URL, "item-form")

    def test_item_line_form(self):
        line = item_line("Destroy_LV_INI_Token.vi")
        for other in (line.replace(b'Type="VI"', b'Type="Document"'),
                      line.replace(b'"/>', b'" />'),
                      line.replace(b'Type="VI" ', b'') .replace(b'"/>', b'" Type="VI"/>'),
                      line.replace(b"\t\t\t", b"   "),
                      line.replace(b"\n", b"<!-- c -->\n"),
                      line.replace(b'"/>', b'"></Item>')):
            self.build(REMOVE, replaced(line, other))
            self.assert_refused(REMOVE, "item-form")

    def test_empty_folder(self):
        lines = ORIGINAL.splitlines(True)
        only = item_line("Destroy_LV_INI_Token.vi")
        start = next(i for i, x in enumerate(lines) if b'Name="G-CLI"' in x) + 1
        end = next(i for i in range(start, len(lines)) if lines[i] == b"\t\t</Item>\n")
        self.build(REMOVE, b"".join(lines[:start] + [only] + lines[end:]))
        self.assert_refused(REMOVE, "folder-would-be-empty")

    def test_folder_that_is_not_a_folder(self):
        self.build(REMOVE, replaced(b'Name="G-CLI" Type="Folder"', b'Name="G-CLI" Type="X"'))
        self.assert_refused(REMOVE, "folder-form")

    def test_folder_with_a_url_or_below_dependencies(self):
        for old, new in ((b'Name="G-CLI" Type="Folder"', b'Name="G-CLI" Type="Folder" URL="../deployment"'),
                         (b'Name="My Computer" Type="My Computer"', b'Name="My Computer" Type="Dependencies"')):
            for command in (ADD, REMOVE, URL):
                self.build(command, replaced(old, new))
                self.assert_refused(command, "folder-form")

    def test_project_path_through_a_symlink_and_dotdot(self):
        self.build(ADD)  # Tooling holds the VI; other/ holds only the project
        (self.tmp / "other/sub").mkdir(parents=True)
        (self.tmp / "other/CI CD.lvproj").write_bytes(ORIGINAL)
        os.symlink(self.tmp / "other/sub", self.tooling / "link")
        self.project = f"{self.tooling}/link/../CI CD.lvproj"
        self.assert_refused(ADD, "target-missing", sha=ORIGINAL_SHA)

    def test_file_form(self):
        for data in (ORIGINAL.replace(b"\n", b"\r\n"), ORIGINAL[3:], ORIGINAL[:-1],
                     replaced(b"version='1.0'", b'version="1.0"')):
            self.build(REMOVE, data)
            self.assert_refused(REMOVE, "file-form")

    def test_name_mismatch_and_no_op(self):
        self.build(URL)
        self.put("support/Other.vi", PLAIN_VI)
        self.assert_refused(URL, "name-mismatch", {"item_path": "support/Other.vi"})
        self.assert_refused(URL, "no-op", {"item_path": "PrepareIESource.vi"})

    def test_root_and_xml(self):
        for data, reason in (
                (replaced(b'<Project Type="Project"', b'<Project Type="X"'), "root-precondition"),
                (replaced(b' LVVersion="20008000"', b""), "unknown-save-version"),
                (replaced(b"</Project>", b"</Projec>"), "not-well-formed")):
            self.build(REMOVE, data)
            self.assert_refused(REMOVE, reason)

    def test_other_family(self):
        for name in ("a.lvlib", "a.lvclass", "a.vi", "a.txt"):
            self.project = self.put(name, ORIGINAL)
            self.assert_refused(REMOVE, "unsupported-family", code=3)

    def test_ampersand_is_escaped(self):
        self.build(ADD)
        self.put("deployment/A & B (1).vi", PLAIN_VI)
        result, code = self.run_edit(ADD, {"item_path": "deployment/A & B (1).vi"})
        self.assertEqual(code, 0, result["message"])
        self.assertIn(b'\t\t\t<Item Name="A &amp; B (1).vi" Type="VI" '
                      b'URL="../deployment/A &amp; B (1).vi"/>\n', self.project.read_bytes())


class Writing(Workspace):
    def test_wrong_write_is_restored(self):
        for command in TASKS:
            self.build(command)
            result, code = self.run_edit(command,
                                         splice=lambda d, s, e, new: d[:s] + new + d[e + 1:])
            self.assertEqual((code, result["reason"], result["restored"]),
                             (1, "post-write-verification", True))
            self.assertEqual(self.project.read_bytes(), ORIGINAL)

    def test_failed_write(self):
        self.build(REMOVE)
        before = snapshot(self.tmp)
        with mock.patch.object(cli.os, "replace", side_effect=OSError("no")):
            result, code = self.run_edit(REMOVE)
        self.assertEqual((code, result["reason"]), (1, "write-failed"))
        self.assertEqual(snapshot(self.tmp), before)

    def test_symlink_project(self):
        self.build(REMOVE)
        link = self.tooling / "link.lvproj"
        os.symlink(self.project, link)
        self.project = link
        result, code = self.run_edit(REMOVE)
        self.assertEqual((code, result["reason"]), (1, "path-not-regular-file"))


class CommandLine(Workspace):
    def main(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(argv)
        return json.loads(out.getvalue()), code

    def test_the_three_commands(self):
        flags = {"folder": "--folder", "item": "--item", "item_path": "--item-path",
                 "after": "--after"}
        for command in TASKS:
            self.build(command)
            argv = [command, str(self.project), "--expect-sha256", ORIGINAL_SHA]
            for name, value in REQUESTS[command].items():
                argv += [flags[name], value]
            result, code = self.main(argv + ["--dry-run"])
            self.assertEqual((code, result["accepted_task"]), (0, TASKS[command]))
            result, code = self.main(argv)
            self.assertEqual(code, 0)
            self.assertEqual(sha256(self.project.read_bytes()), EDITS[command][4])

    def test_usage(self):
        for command in TASKS:
            result, code = self.main([command, "x.lvproj"])
            self.assertEqual((code, result["command"], result["reason"], result["status"]),
                             (1, command, "usage", "error"))


class Corpus(Workspace):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get("LABVIEW_ENVIRONMENT"):
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.source = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / "actor-framework"

    def setUp(self):
        super().setUp()
        shutil.copytree(self.source / "Tooling", self.tooling)

    def test_the_three_tasks_on_the_corpus_files(self):
        self.assertEqual(self.project.read_bytes(), ORIGINAL)
        (self.tooling / "support").mkdir(exist_ok=True)
        for command in TASKS:
            self.project.write_bytes(ORIGINAL)
            if command == URL:
                os.replace(self.tooling / "PrepareIESource.vi",
                           self.tooling / "support/PrepareIESource.vi")
            result, code = self.run_edit(command)
            self.assertEqual((code, result["accepted_task"]), (0, TASKS[command]),
                             result["message"])
            data = self.project.read_bytes()
            self.assertEqual((len(data), sha256(data)), EDITS[command][3:])

    def test_a_library_member_is_refused(self):
        shutil.copy(self.source / "Core/ActorFramework/Actor/Actor Core.vi",
                    self.tooling / "deployment/Actor Core.vi")
        self.assert_refused(ADD, "library-owner", {"item_path": "deployment/Actor Core.vi"})


if __name__ == "__main__":
    unittest.main()
