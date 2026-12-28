"""`read-heap-tree` through the CLI: envelope, read-only, usage and check order (slice 9: H9-H12).

Expected values come from spec `## Tests`; the command is run in process through
`rsrc_support.run_main_checked` (empty test-owned `TMPDIR` that must stay empty, input hashes
unchanged, every `open` and `stat` recorded) or as a subprocess with an empty `TMPDIR`.
"""
import ast
import json
import os
import pathlib
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc

SRC = hs.REPO / "src" / "lvagent"
GOOD = hs.fixture(hs.ADD)
GOOD_SHA = rs.sha256_file(GOOD)
SPEC9_SHA256 = "aefd2309f7168d0cfeaecfcfc91057ddbae1a0b0252e59550e77fbc96dab923b"


def run(argv, inputs=(), watch=None):
    code, out, spy = rsrc.run_main_checked(argv, inputs, watch)
    return code, json.loads(out), spy, out


def base(path=GOOD, heap_name="BDHb", sha=GOOD_SHA):
    return [hs.COMMAND, str(path), "--heap", heap_name, "--expect-sha256", sha]


class Envelope(hs.HeapWorkspace, unittest.TestCase):
    def test_h9_every_result_has_the_17_fields_and_no_native_claim(self):
        for name in hs.OWNER_HEAPS:
            for heap_name in ("BDHb", "FPHb"):
                with self.subTest(file=name, heap=heap_name):
                    path = hs.fixture(name)
                    for extra in ([], ["--limit", "1000"], ["--offset", "10", "--limit", "7"]):
                        code, result, _, _ = run(base(path, heap_name, rs.sha256_file(path))
                                                 + extra, [path])
                        self.assertEqual(code, 0, result["message"])
                        self.assert_heap_envelope(result)

    def test_h9_refusals_have_the_same_fields_and_a_null_heap(self):
        code, result, _, _ = run(base(sha="0" * 64), [GOOD])
        self.assertEqual((code, result["reason"]), (2, "original-hash"))
        self.assert_heap_envelope(result)
        self.assertIsNone(result["heap"])

    def test_h9_output_sizes_stay_under_the_bounds(self):
        for name in hs.OWNER_HEAPS:
            for heap_name in ("BDHb", "FPHb"):
                path = hs.fixture(name)
                sha = rs.sha256_file(path)
                _, _, _, default = run(base(path, heap_name, sha), [path])
                _, _, _, big = run(base(path, heap_name, sha) + ["--limit", "1000"], [path])
                self.assertLess(len(default), 150000, (name, heap_name))
                self.assertLess(len(big), 650000, (name, heap_name))

    def test_h9_env_output_sizes_of_the_largest_heap_and_the_worst_pages(self):
        """[env]: `Add Actor.vi` `BDHb` (14,591 entries) and the two worst pages of the spec's
        `## Measurements` "Bounds"; the bounds are the spec's 150,000 / 650,000."""
        rs.require_cache(self)
        root = rs.cache_root()
        add_actor = root / "Providers" / "AddActor" / "Support" / "Add Actor.vi"
        registry = root / "Core" / "ActorFramework" / "tracing" / "Support" / "Actor Registry.vi"
        for path in (add_actor, registry):
            if not path.is_file():
                self.skipTest("%s is not in the prepared cache" % path.name)
        self.assertEqual(len(hs.second_parse(hs.heap_of(add_actor.read_bytes()))), 14591)
        cases = [(add_actor, [], 150000), (add_actor, ["--offset", "2427"], 150000),
                 (add_actor, ["--limit", "1000"], 650000),
                 (registry, ["--offset", "2646", "--limit", "1000"], 650000)]
        for path, extra, bound in cases:
            with self.subTest(file=path.name, extra=extra):
                code, result, _, out = run(base(path, "BDHb", rs.sha256_file(path)) + extra, [path])
                self.assertEqual(code, 0, result["message"])
                self.assert_heap_envelope(result)
                self.assertLess(len(out.encode("utf-8")), bound)

    def test_h9_names_are_labels_not_numbers(self):
        _, result, _, _ = run(base(), [GOOD])
        for e in result["heap"]["entries"]["entries"]:
            self.assertTrue(e["name"] is None or isinstance(e["name"], str))
            self.assertFalse(isinstance(e["name"], (int, float)))
        self.assertEqual(result["heap"]["names"]["source"], "pylabview 5f20e23d")


class ReadOnly(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.sentinel = self.write("sentinel.txt", b"sentinel")

    def test_h10_the_file_is_opened_for_reading_once_and_nothing_changes(self):
        work_file = self.write("copy.vi", GOOD.read_bytes())
        before = (rs.listing(self.work), rs.listing(hs.FIXTURES), rs.sha256_file(self.sentinel))
        for heap_name in ("BDHb", "FPHb"):
            code, result, spy, _ = run(base(work_file, heap_name), [work_file, self.sentinel],
                                       [self.work, hs.FIXTURES])
            self.assertEqual(code, 0, result["message"])
            self.assertEqual([(p, m) for p, m in spy.opened if p == str(work_file)],
                             [(str(work_file), "rb")])
            self.assertEqual([m for _, m in spy.opened if "w" in m or "a" in m or "+" in m
                              or m == "x"], [])
        after = (rs.listing(self.work), rs.listing(hs.FIXTURES), rs.sha256_file(self.sentinel))
        self.assertEqual(before, after)

    def test_h10_a_subprocess_with_an_empty_tmpdir_leaves_it_empty(self):
        scratch = self.tmp / "scratch"
        scratch.mkdir()
        before = rs.listing(self.work)
        got, result = rs.run_json(*base(), env_extra={"TMPDIR": str(scratch)})
        self.assertEqual((got, result["status"]), (0, "read"), result["message"])
        self.assertEqual(os.listdir(scratch), [])
        self.assertEqual(rs.listing(self.work), before)
        self.assertEqual(rs.sha256_file(GOOD), GOOD_SHA)

    def test_h10_no_foreign_import_zlib_only_where_allowed_no_compress_or_write_call(self):
        imports = {}
        for path in sorted(SRC.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""] + [a.name for a in node.names]
                else:
                    continue
                for n in names:
                    imports.setdefault(n.split(".")[0], set()).add(path.name)
        for foreign in ("pylavi", "pylabview", "inspect_vi"):
            self.assertNotIn(foreign, imports)
        self.assertEqual(imports["zlib"], {"heapread.py", "xmlmember.py", "viedit.py"})
        for name in ("heapread.py", "heapnames.py"):
            tree = ast.parse((SRC / name).read_text(encoding="utf-8"))
            calls = {n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
                     for n in ast.walk(tree) if isinstance(n, ast.Call)}
            self.assertEqual(calls & {"compress", "compressobj", "write", "write_text",
                                      "write_bytes", "writelines", "dump"}, set(), name)

    def test_h14_cli_md_has_a_slice_9_section(self):
        text = (hs.REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertLess(text.index("## Reading slice 8"), text.index("## Reading slice 9"))
        section = text[text.index("## Reading slice 9"):]
        spec = hs.REPO / "docs" / "research" / "0270-reading-slice9-spec.md"
        self.assertEqual(rsrc.sha256_bytes(spec.read_bytes()), SPEC9_SHA256)
        for word in (hs.COMMAND, "--heap", "--offset", "--limit", "--expect-sha256",
                     "0270-reading-slice9-spec.md", SPEC9_SHA256, "offset convention",
                     "heap-block-missing", "heap-block-ambiguous", "heap-decompression",
                     "heap-too-large", "heap-length-prefix", "heap-reserved-scope",
                     "heap-sizespec-5", "heap-truncated", "heap-unbalanced", "heap-entry-limit",
                     *hs.LIMIT_WORDS):
            self.assertIn(word, section)
        self.assertIn("including its 4-byte length prefix", section)

    def test_help_names_the_command_and_its_options(self):
        proc = rs.run_cli("read-heap-tree", "--help")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode()
        for word in ("--heap", "BDHb", "FPHb", "--expect-sha256", "--offset", "--limit"):
            self.assertIn(word, text)
        self.assertNotIn("--under", text)
        self.assertIn("read-heap-tree", rs.run_cli("--help").stdout.decode())


class Usage(hs.HeapWorkspace, unittest.TestCase):
    EXTRAS = [["--case", "X"], ["--locator", "L"], ["--under", "/P"], ["--member-index", "0"],
              ["--member-path", "p"], ["--expect-member-sha256", "0" * 64], ["--limit", "0"],
              ["--limit", "1001"], ["--limit", "x"], ["--offset", "-1"], ["--offset", "x"],
              ["--bogus"]]

    def usage(self, argv, touched=GOOD):
        code, result, spy, _ = run(argv)
        self.assertEqual((code, result["status"], result["reason"], result["heap"]),
                         (1, "error", "usage", None), argv)
        self.assertEqual(set(result), hs.HEAP_FIELDS)
        self.assertEqual(result["command"], hs.COMMAND)
        self.assertFalse(spy.touched(touched), "FILE was opened")
        self.assertEqual(result["values"], [])
        return result

    def test_h11_each_extra_option_is_usage(self):
        for extra in self.EXTRAS:
            with self.subTest(extra=extra):
                self.usage(base() + extra)

    def test_h11_heap_argument(self):
        sha = ["--expect-sha256", GOOD_SHA]
        self.usage([hs.COMMAND, str(GOOD), *sha])
        for value in ("bdhb", "BDHc", "", "FPHB", "BDHb ", "FPHc"):
            with self.subTest(heap=value):
                self.usage([hs.COMMAND, str(GOOD), "--heap", value, *sha])

    def test_h11_hash_argument(self):
        self.usage([hs.COMMAND, str(GOOD), "--heap", "BDHb"])
        for bad in ("", "abc", "0" * 63, "0" * 65, "g" * 64, " " + "0" * 63):
            with self.subTest(sha=bad):
                self.usage([hs.COMMAND, str(GOOD), "--heap", "BDHb", "--expect-sha256", bad])

    def test_h11_no_file_argument(self):
        self.usage([hs.COMMAND, "--heap", "BDHb", "--expect-sha256", GOOD_SHA])

    def test_h11_upper_case_hash_is_not_usage(self):
        code, result, _, _ = run(base(sha=GOOD_SHA.upper()), [GOOD])
        self.assertEqual((code, result["status"]), (0, "read"))

    def test_h11_missing_file_is_a_path_error_but_a_foreign_option_is_still_usage(self):
        missing = str(pathlib.Path(rs.REPO) / "no-such-file.vi")
        code, result, _, _ = run(base(missing))
        self.assertEqual((code, result["status"], result["reason"], result["heap"]),
                         (1, "error", "path-not-regular-file", None))
        self.assertEqual(set(result), hs.HEAP_FIELDS)
        self.usage(base(missing) + ["--case", "X"], touched=missing)

    def test_h11_the_usage_result_is_valid_json_on_stdout_only(self):
        proc = rs.run_cli(hs.COMMAND, str(GOOD), "--heap", "nope", "--expect-sha256", GOOD_SHA)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(json.loads(proc.stdout.decode())["reason"], "usage")


class CheckOrder(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def result(self, path, sha, code, reason, heap_name="BDHb"):
        got, result, _, _ = run(base(path, heap_name, sha), [path])
        self.assertEqual((got, result["reason"], result["heap"]), (code, reason, None),
                         result["message"])
        self.assert_heap_envelope(result)
        return result

    def test_h12_hash_comes_before_the_container_check(self):
        path = self.write("trunc.vi", GOOD.read_bytes()[:20])
        self.result(path, "0" * 64, 2, "original-hash")
        self.result(path, rsrc.sha256_bytes(path.read_bytes()), 2, "rsrc-truncated")

    def test_h12_unsupported_families_keep_slice_5s_gap_text(self):
        for name, data in (("p.lvproj", b"<Project/>"), ("t.vit", GOOD.read_bytes())):
            with self.subTest(name=name):
                path = self.write(name, data)
                sha = rsrc.sha256_bytes(data)
                result = self.result(path, sha, 3, "unsupported-family")
                self.assertEqual(result["status"], "refused")
                code, inventory = rsrc.read_inventory(path, sha)
                self.assertEqual((code, inventory["reason"]), (3, "unsupported-family"))
                self.assertEqual(result["gap"], inventory["gap"])
                self.assertIn("read-rsrc-inventory", result["gap"])
                self.assertNotIn("read-heap-tree", result["gap"])
                # the family comes before the hash
                self.result(path, "0" * 64, 3, "unsupported-family")

    def test_h12_a_symlink_to_a_valid_file_is_not_a_regular_file(self):
        link = self.work / "link.vi"
        link.symlink_to(GOOD)
        got, result, _, _ = run(base(link))
        self.assertEqual((got, result["status"], result["reason"]),
                         (1, "error", "path-not-regular-file"))

    def test_h12_a_file_over_16_mib_is_too_large_before_the_hash(self):
        path = self.write("big.vi", b"\0" * (16 * 1024 * 1024 + 1))
        result = self.result(path, "0" * 64, 2, "file-too-large")
        self.assertEqual(result["size"], 16 * 1024 * 1024 + 1)
        self.assertIsNone(result["sha256"])

    def test_h12_container_errors_come_before_heap_errors(self):
        path = self.write("magic.vi", b"x" * 40)
        self.result(path, rsrc.sha256_bytes(path.read_bytes()), 2, "rsrc-bad-magic")

    def test_h12_block_missing_comes_before_decompression(self):
        raw = hs.rebuild(GOOD.read_bytes(), {("FPHb", 0): b"\0\0\0\4\x78"}, drop=[("BDHb", 0)])
        path = self.write("order.vi", raw)
        sha = rsrc.sha256_bytes(raw)
        self.result(path, sha, 2, "heap-block-missing")
        self.result(path, sha, 2, "heap-decompression", "FPHb")


if __name__ == "__main__":
    unittest.main()
