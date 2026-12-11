"""M8, M10-M13 [fix]: `usage`, envelope, read-only, docs and slice 1-6 unchanged (spec 0264).

Nothing here needs the prepared cache. Zips are built by `rsrc_support.build_member_zip`.
"""
import ast
import json
import pathlib
import shutil
import tempfile
import unittest

import read_support as rs
import rsrc_support as su

from lvagent import family

VI = su.build(su.CONTROL_BLOCKS)
NAME = "a/Hello.vi"
DIGEST = "0" * 64
CLI_MD = su.REPO / "docs" / "product" / "cli.md"


class Workspace(su.MemberNoNativeClaim, unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-member-cli-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.path = self.tmp / "c.zip"
        self.path.write_bytes(su.build_member_zip([(NAME, VI)]))
        self.base = su.member_argv(self.path, 0, NAME, member=VI)


class Usage(Workspace):
    """M8: every `usage` trigger; the container is never opened."""

    def assert_usage(self, argv):
        code, out, spy = su.run_main_checked(argv, [self.path])
        self.assertEqual(code, 1, argv)
        result = json.loads(out)
        self.assertEqual(out, json.dumps(result, indent=2) + "\n", "one JSON object only")
        self.assert_rsrc_member_no_native_claim(result)
        self.assertEqual((result["command"], result["status"], result["reason"]),
                         (su.MEMBER_COMMAND, "error", "usage"))
        self.assertEqual((result["member"], result["rsrc"], result["path"], result["sha256"],
                          result["size"]), (None, None, None, None, None), argv)
        self.assertFalse(spy.touched(self.path), argv)

    def test_m8_one_extra_argument_at_a_time(self):
        for extra in (["--case", "X"], ["--locator", "L"], ["--under", "/P"],
                      ["--limit", "0"], ["--limit", "1001"], ["--limit", "x"],
                      ["--offset", "-1"], ["--offset", "x"], ["--bogus"]):
            self.assert_usage(self.base + extra)

    def test_m8_each_required_option_removed_in_turn(self):
        names = ["--expect-sha256", "--member-index", "--member-path", "--expect-member-sha256"]
        for name in names:
            argv = list(self.base)
            i = argv.index(name)
            del argv[i:i + 2]
            self.assert_usage(argv)
        self.assert_usage([su.MEMBER_COMMAND] + self.base[2:])   # the container itself

    def test_m8_bad_hash_forms_and_member_index(self):
        for bad in ("abc", "a" * 63, "a" * 65, "g" * 64):
            for name in ("--expect-sha256", "--expect-member-sha256"):
                argv = list(self.base)
                argv[argv.index(name) + 1] = bad
                self.assert_usage(argv)
        for bad in ("x", "1.5", ""):
            argv = list(self.base)
            argv[argv.index("--member-index") + 1] = bad
            self.assert_usage(argv)

    def test_m8_upper_case_hex_is_not_usage(self):
        argv = su.member_argv(self.path, 0, NAME, su.sha256_bytes(self.path.read_bytes()).upper(),
                              su.sha256_bytes(VI).upper())
        su.run_member(self, argv, [self.path], 0, None, "read")

    def test_m8_usage_comes_before_the_path_check(self):
        argv = su.member_argv(self.tmp / "missing.zip", 0, NAME, None, None, VI, "--limit", "0")
        self.assert_usage(argv)


class EnvelopeAndReadOnly(Workspace):
    """M10, M11: every result is checked by `run_member`; here the other read-only checks."""

    def test_m10_every_kind_of_result_has_the_18_fields(self):
        sha = su.sha256_bytes(self.path.read_bytes())
        rows = [(self.base, 0, None, "read"),
                (su.member_argv(self.path, 0, NAME, DIGEST, None, VI), 2, "original-hash",
                 "refused"),
                (su.member_argv(self.path, 0, NAME, sha, DIGEST), 2, "member-hash", "refused"),
                (su.member_argv(self.path, 3, NAME, member=VI), 2, "member-missing", "refused"),
                (su.member_argv(self.tmp / "gone.zip", 0, NAME, member=VI), 1,
                 "path-not-regular-file", "error")]
        for argv, code, reason, status in rows:
            _, result = su.run_member(self, argv, [self.path], code, reason, status)
            self.assertEqual(len(result), 18)
        self.assertIn("No LabVIEW was run", result["limits"])

    def test_m11_nothing_is_written_in_process(self):
        before = rs.listing(self.tmp)
        digest = su.sha256_bytes(self.path.read_bytes())
        for argv in (self.base, su.member_argv(self.path, 0, NAME, DIGEST, None, VI),
                     su.member_argv(self.path, 0, "x.vit", member=VI)):
            su.run_member(self, argv, [self.path])
        self.assertEqual(rs.listing(self.tmp), before)
        self.assertEqual(su.sha256_bytes(self.path.read_bytes()), digest)

    def test_m11_the_spy_catches_a_temporary_file_created_and_deleted(self):
        """#1178 finding 5: `run_member` fails on a write-mode open even if the file is removed."""
        from lvagent import cli
        real = cli.main

        def writes_a_temp_file(argv):
            with open(self.tmp / "t.tmp", "wb") as f:
                f.write(b"x")
            (self.tmp / "t.tmp").unlink()
            return real(argv)

        cli.main = writes_a_temp_file
        try:
            with self.assertRaises(AssertionError) as caught:
                su.run_member(self, self.base, [self.path])
        finally:
            cli.main = real
        self.assertIn("t.tmp", str(caught.exception))

    def test_m11_a_subprocess_with_an_empty_tmpdir_leaves_it_empty(self):
        scratch = self.tmp / "scratch"
        scratch.mkdir()
        proc = rs.run_cli(*self.base, env_extra={"TMPDIR": str(scratch)})
        self.assertEqual(proc.returncode, 0)
        result = json.loads(proc.stdout.decode())
        self.assert_rsrc_member_no_native_claim(result)
        self.assertEqual(list(scratch.iterdir()), [])

    def test_m11_source_imports_no_binary_reader_library_and_writes_nothing(self):
        banned = ("pylavi", "pylabview", "inspect_vi")
        for path in sorted((su.REPO / "src" / "lvagent").glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""] + [a.name for a in node.names]
                for name in names:
                    self.assertFalse(any(b in name for b in banned), (path.name, name))
        text = (su.REPO / "src" / "lvagent" / "xmlmember.py").read_text(encoding="utf-8")
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
                self.assertFalse(name.startswith("extract"), "ZipFile.extract*")
                if name == "open":
                    modes = [a.value for a in node.args[1:2] if isinstance(a, ast.Constant)]
                    modes += [k.value.value for k in node.keywords if k.arg == "mode"]
                    self.assertTrue(all(set(str(m)) <= set("rb") for m in modes), modes)
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
                self.assertNotIn("tempfile", names)


class Docs(unittest.TestCase):
    """M12."""

    def section(self):
        text = CLI_MD.read_text(encoding="utf-8")
        start = text.index("## Reading slice 7")
        return text[start:]

    def test_m12_cli_md_has_a_slice_7_section(self):
        section = self.section()
        for word in (su.MEMBER_COMMAND, "docs/research/0264-reading-slice7-spec.md",
                     su.SPEC7_SHA256, "18 fields", "offsets are inside the member",
                     "No LabVIEW was run", "--case", ".llb", "read-xml-member-values"):
            self.assertIn(word, section)
        self.assertIn("`rsrc-binary` only once the member bytes are read", section)
        self.assertIn("`member-too-large`", section)

    def test_m12_the_false_sentence_is_gone(self):
        text = CLI_MD.read_text(encoding="utf-8")
        self.assertNotIn("no byte is hashed or scanned twice", text)
        self.assertIn("once more after the whole-file hash", text)

    def test_m12_help_names_the_command_and_its_options(self):
        top = rs.run_cli("--help").stdout.decode()
        self.assertIn(su.MEMBER_COMMAND, top)
        sub = rs.run_cli(su.MEMBER_COMMAND, "--help")
        self.assertEqual(sub.returncode, 0)
        for word in ("--expect-sha256", "--member-index", "--member-path",
                     "--expect-member-sha256", "--offset", "--limit"):
            self.assertIn(word, sub.stdout.decode())
        for word in ("--under", "--case", "--locator"):
            self.assertNotIn(word, sub.stdout.decode())

    def test_m12_the_spec_is_pinned(self):
        self.assertEqual(su.sha256_bytes(su.SPEC7.read_bytes()), su.SPEC7_SHA256)


class Unchanged(unittest.TestCase):
    """M13b, M13c: slice 1-6 output is byte-identical (the existing tests are M13a)."""

    PROJECT = (b'<?xml version="1.0" encoding="UTF-8"?>\n'
               b'<Project Type="Project" LVVersion="20008000"/>\n')

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-member-gold-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.vit = su.build(su.CONTROL_BLOCKS)
        self.zip_bytes = su.build_member_zip(
            [("d/x.vi", VI), ("d/p.lvproj", self.PROJECT), ("d/y.vit", self.vit)], stored=True)
        self.path = self.tmp / "gold.zip"
        self.path.write_bytes(self.zip_bytes)

    def stdout(self, command, index, name, member, *extra):
        argv = [command, str(self.path), "--expect-sha256", su.sha256_bytes(self.zip_bytes),
                "--member-index", str(index), "--member-path", name,
                "--expect-member-sha256", su.sha256_bytes(member), *extra]
        code, out, _ = su.run_main_checked(argv, [self.path])
        text = out.replace(str(self.path), "CONTAINER")
        return code, len(text.encode()), su.sha256_bytes(text.encode())

    def test_m13b_the_container_and_its_members_are_the_spec_ones(self):
        self.assertEqual(self.PROJECT, b'<?xml version="1.0" encoding="UTF-8"?>\n'
                                       b'<Project Type="Project" LVVersion="20008000"/>\n')
        self.assertEqual(len(self.zip_bytes), 846)
        self.assertEqual(su.sha256_bytes(self.zip_bytes),
                         "6ea56a8d481a1279e82fffb989a88ba1502105511fdabcdd1b027c8d82fceb52")

    def test_m13b_slice_2_and_3_member_commands_keep_their_stdout(self):
        values = ["--locator", "/Project/@LVVersion"]
        vals_vi = (3, 1366, "eb9c702fe62190489490d80aa094bebff0e21606e10a1a53f3a8b4938e43437b")
        self.assertEqual(self.stdout("read-xml-member-values", 0, "d/x.vi", VI, *values), vals_vi)
        self.assertEqual(self.stdout("read-xml-member-values", 2, "d/y.vit", self.vit, *values),
                         vals_vi)
        self.assertEqual(
            self.stdout("read-xml-member-outline", 0, "d/x.vi", VI),
            (3, 1522, "a593d739e938d00c18ddf5f320d612f89511652f08f5ddf1e9d5b3b3542abc63"))
        self.assertEqual(
            self.stdout("read-xml-member-values", 1, "d/p.lvproj", self.PROJECT, *values),
            (0, 1551, "806bbced7bbb8dfb072bfb7d9bd31119d4bb2a60b3528f86fdd2f87a61b593d5"))
        self.assertEqual(
            self.stdout("read-xml-member-outline", 1, "d/p.lvproj", self.PROJECT),
            (0, 2072, "05163bd0a2b7c7febce935892e975c0eb9f44d85ec232ad1fd61b205c9a430b1"))

    def test_m13c_detect_rsrc_read_defaults_keep_their_dicts(self):
        inventory = ("read-rsrc-inventory reads .vi, .vim and .ctl files only; those extensions "
                     "were measured (docs/research/0259-reading-slice5-spec.md). Other RSRC "
                     "extensions (.vit, .ctt, .llb, .gbl, .glb) and RSRC bytes under another "
                     "extension are not read.")
        xml = ("read-rsrc-inventory reads binary RSRC .vi/.vim/.ctl files; this family is XML "
               "text: use read-xml-values, read-xml-inventory or read-xml-outline.")
        other = ("read-rsrc-inventory reads binary RSRC .vi/.vim/.ctl files; this file is not an "
                 "RSRC VI (compiled output or an unknown family).")
        self.assertEqual(family.detect_rsrc_read("x.vit", b"RSRC"),
                         {"family": "rsrc-binary", "supported": False, "gap": inventory})
        self.assertEqual(family.detect_rsrc_read("x.vi", b""),
                         {"family": "rsrc-binary", "supported": True, "gap": None})
        self.assertEqual(family.detect_rsrc_read("x.lvproj", b"<"),
                         {"family": "lvproj", "supported": False, "gap": xml})
        self.assertEqual(family.detect_rsrc_read("x.lvclass", b"<"),
                         {"family": "lvclass", "supported": False, "gap": xml})
        self.assertEqual(family.detect_rsrc_read("x.exe", b"MZ"),
                         {"family": "compiled", "supported": False, "gap": other})
        self.assertEqual(family.detect_rsrc_read("x.txt", b""),
                         {"family": "unknown", "supported": False, "gap": other})
        self.assertEqual(family.detect_rsrc_read("x.vit", b"RSRC", member=False),
                         family.detect_rsrc_read("x.vit", b"RSRC"))

    def test_m13c_member_gap_texts_name_the_member_command(self):
        rsrc = ("read-rsrc-member-inventory reads members named .vi, .vim or .ctl only; the "
                "member name decides before its bytes are read. Other RSRC names (.vit, .ctt, "
                ".gbl, .glb, ...) and RSRC bytes under another name are not read.")
        xml = ("this member is XML text: use read-xml-member-values, read-xml-member-inventory "
               "or read-xml-member-outline.")
        other = ("read-rsrc-member-inventory reads members named .vi, .vim or .ctl; this member "
                 "name is compiled output or an unknown family (its bytes are not read).")
        for name, fam, gap in (("x.vit", "rsrc-binary", rsrc), ("x.lvproj", "lvproj", xml),
                               ("x.lvlib", "lvlib", xml), ("x.lvclass", "lvclass", xml),
                               ("x.exe", "compiled", other), ("x.mnu", "unknown", other),
                               ("x", "unknown", other)):
            self.assertEqual(family.detect_rsrc_read(name, b"", member=True),
                             {"family": fam, "supported": False, "gap": gap}, name)
        for name in ("x.vi", "X.VIM", "x.ctl"):
            self.assertEqual(family.detect_rsrc_read(name, b"", member=True),
                             {"family": "rsrc-binary", "supported": True, "gap": None})


if __name__ == "__main__":
    unittest.main()
