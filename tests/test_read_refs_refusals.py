"""R8-R15 and the #1193 corrections F1, F4: refusals, check order and read-only behaviour of
`find-declared-references`.

Spec: docs/research/0266-reading-slice8-spec.md (`## Refusals`, `## Tests`). All [fix]: files built
in the test; nothing here needs the cache and nothing skips (the 8 x 16 MiB case uses sparse files
and runs always: about one second, no skip switch). Every command goes through
`refs_support.run_index`: empty `TMPDIR`, no write-mode open, unchanged inputs and watched
directories, 17 fields, no native claim.
"""
import ast
import json
import os
import pathlib
import time
import unittest
from unittest import mock

import refs_support as rf
import rsrc_support as su
from lvagent import rsrcread, xmlread



class Refusals(rf.RefsWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def raw_manifest(self, data, name="manifest.json"):
        return self.write(name, data if isinstance(data, bytes) else json.dumps(data).encode())

    def refused(self, name, paths, code, reason, *extra, hashes=None, index=None, **top):
        """Run on `paths`; assert the exit, reason and the `files[<index>]: ` message prefix."""
        got, result = self.index(name, paths, *extra, code=code, reason=reason,
                                 status="error" if code == 1 else "refused", hashes=hashes)
        self.assertIsNone(result["references"])
        if index is not None:
            self.assertTrue(result["message"].startswith(f"files[{index}]: "), result["message"])
        for key, value in top.items():
            self.assertEqual(result[key], value, key)
        return result

    # ---- R8: hash pass before any parse -------------------------------------------------

    def test_r8_every_file_is_hashed_before_any_is_parsed(self):
        with mock.patch.object(xmlread, "parse_xml_bytes", wraps=xmlread.parse_xml_bytes) as xml, \
                mock.patch.object(rsrcread, "parse", wraps=rsrcread.parse) as rsrc:
            result = self.refused("Foo.lvclass", [self.lib, self.vi], 2, "original-hash",
                                  hashes={1: "0" * 64}, index=1, path=str(self.vi))
        self.assertEqual((xml.call_count, rsrc.call_count), (0, 0))
        self.assertEqual((result["size"], result["sha256"]),
                         (468, rf.VI_SHA256))
        self.assertEqual(result["family"], "rsrc-binary")

    def test_r8_the_first_failure_in_manifest_order_wins(self):
        result = self.refused("Foo.lvclass", [self.lib, self.vi], 2, "original-hash",
                              hashes={0: "0" * 64, 1: "1" * 64}, index=0, path=str(self.lib))
        self.assertEqual(result["sha256"], rf.LIB_SHA256)
        zipped = self.write("a.zip", su.build_member_zip([("m.vi", rf.VI)]))
        self.refused("Foo.lvclass", [self.lib, zipped], 2, "original-hash", hashes={0: "0" * 64},
                     index=0, path=str(self.lib))
        result = self.refused("Foo.lvclass", [zipped, self.lib], 3, "unsupported-family",
                              hashes={1: "0" * 64}, index=0, path=str(zipped))
        self.assertTrue(result["gap"])

    # ---- R9: stat pass before any read --------------------------------------------------

    def test_r9_a_missing_file_is_found_before_any_file_is_read(self):
        missing = self.tmp / "missing.vi"
        manifest = self.manifest([self.vi, missing])
        argv = rf.index_argv("Foo.lvclass", manifest)
        _, result = rf.run_index(self, argv, [self.vi], code=1, reason="path-not-regular-file",
                                 status="error")
        self.assertEqual(result["path"], str(missing))
        self.assertTrue(result["message"].startswith("files[1]: "), result["message"])
        # F4: `OpenSpy.touched` also counts `lstat`; the good file is stat-ed but never opened
        self.assertIn(str(self.vi), self.spy.statted)
        self.assertNotIn(str(self.vi), [p for p, _ in self.spy.opened])
        self.assertNotIn(str(missing), [p for p, _ in self.spy.opened])
        self.assertTrue(self.spy.touched(self.vi))

    def test_r9_a_directory_and_a_symlink_are_not_regular_files(self):
        folder = self.tmp / "folder.vi"
        folder.mkdir()
        self.refused("Foo.lvclass", [self.lib, folder], 1, "path-not-regular-file", index=1,
                     path=str(folder))
        link = self.tmp / "link.vi"
        try:
            os.symlink(self.vi, link)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not supported here")
        self.refused("Foo.lvclass", [link], 1, "path-not-regular-file", index=0, path=str(link))

    def test_r9_the_manifest_must_be_a_regular_file(self):
        for name, make in (("missing", lambda p: None), ("directory", lambda p: p.mkdir())):
            with self.subTest(name):
                path = self.tmp / f"m-{name}.json"
                make(path)
                _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", path), [], None, 1,
                                         "path-not-regular-file", "error")
                self.assertEqual(result["path"], str(path))
                self.assertIsNone(result["references"])
        target = self.raw_manifest({"files": [rf.entry_of(self.lib)]}, "target.json")
        link = self.tmp / "m-link.json"
        try:
            os.symlink(target, link)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not supported here")
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", link), [self.lib], None, 1,
                                 "path-not-regular-file", "error")
        self.assertEqual(result["path"], str(link))

    # ---- R10: manifest-invalid ----------------------------------------------------------

    def invalid(self, data, expect_path=None, **kw):
        manifest = self.raw_manifest(data)
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [self.lib],
                                 None, 1, "manifest-invalid", "error")
        self.assertIsNone(result["references"])
        self.assertEqual(result["path"], expect_path or str(manifest))
        self.assertEqual(self.spy.opened.count((str(self.lib), "rb")), 0)
        return result

    def test_r10_each_manifest_trigger_is_manifest_invalid(self):
        good = rf.entry_of(self.lib)
        h = rf.LIB_SHA256
        triggers = {
            "utf-16-bom": b"\xff\xfe{\x00}\x00",
            "byte-80": b"\x80",
            "not-json": b"not json",
            "empty": b"",
            "top-level-array": json.dumps([good]).encode(),
            "extra-top-key": json.dumps({"files": [good], "x": 1}).encode(),
            "no-files-key": b"{}",
            "files-not-array": json.dumps({"files": "x"}).encode(),
            "files-empty": json.dumps({"files": []}).encode(),
            "entry-not-object": json.dumps({"files": ["x"]}).encode(),
            "entry-extra-key": json.dumps({"files": [dict(good, extra=1)]}).encode(),
            "entry-no-sha256": json.dumps({"files": [{"path": good["path"]}]}).encode(),
            "entry-no-path": json.dumps({"files": [{"sha256": h}]}).encode(),
            "path-not-string": json.dumps({"files": [{"path": 1, "sha256": h}]}).encode(),
            "path-empty": json.dumps({"files": [{"path": "", "sha256": h}]}).encode(),
            "path-nul": json.dumps({"files": [{"path": "a\u0000b", "sha256": h}]}).encode(),
            "sha-63": json.dumps({"files": [{"path": good["path"], "sha256": h[:63]}]}).encode(),
            "sha-65": json.dumps({"files": [{"path": good["path"], "sha256": h + "0"}]}).encode(),
            "sha-not-hex": json.dumps({"files": [{"path": good["path"],
                                                  "sha256": "g" * 64}]}).encode(),
            "sha-not-string": json.dumps({"files": [{"path": good["path"],
                                                     "sha256": 5}]}).encode(),
            "same-path-twice": json.dumps({"files": [good, good]}).encode(),
            "deeply-nested": b"[" * 100000,
        }
        for name, data in triggers.items():
            with self.subTest(name):
                self.invalid(data)

    def test_r10_a_repeated_key_at_any_object_level_is_manifest_invalid(self):
        """Carried correction S1 (#1197): `json.loads` kept the last of two `"files"` keys and
        dropped the files of the first silently. The texts are written here, as a duplicate key
        cannot be produced by `json.dumps` of a dict."""
        good = json.dumps(rf.entry_of(self.lib))
        other = json.dumps(rf.entry_of(self.lib, ))
        h = rf.LIB_SHA256
        p = json.dumps(str(self.lib))
        texts = {
            "files-twice": '{"files": [%s], "files": [%s]}' % (good, other),
            "files-twice-empty-first": '{"files": [], "files": [%s]}' % good,
            "path-twice": '{"files": [{"path": %s, "path": %s, "sha256": "%s"}]}' % (p, p, h),
            "sha256-twice": '{"files": [{"path": %s, "sha256": "%s", "sha256": "%s"}]}' % (p, h, h),
            "second-entry": '{"files": [%s, {"path": "x", "path": "y", "sha256": "%s"}]}' % (
                good, h),
        }
        for name, text in texts.items():
            with self.subTest(name):
                result = self.invalid(text.encode())
                self.assertIn("repeats the key", result["message"])
        with self.subTest("the key is named"):
            self.assertIn('"files"', self.invalid(texts["files-twice"].encode())["message"])
            self.assertIn('"sha256"', self.invalid(texts["sha256-twice"].encode())["message"])
        with self.subTest("a valid manifest still reads"):
            path = self.raw_manifest(rf.manifest_bytes([rf.entry_of(self.lib)]), "valid.json")
            rf.run_index(self, rf.index_argv("Foo.lvclass", path), [self.lib], None, 0, None,
                         "read")

    def test_r10_a_manifest_over_4_mib_is_manifest_invalid(self):
        path = self.tmp / "big.json"
        with open(path, "wb") as f:
            f.truncate(4194305)
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", path), [], None, 1,
                                 "manifest-invalid", "error")
        self.assertEqual(result["path"], str(path))
        self.assertIn("4194305", result["message"])

    def test_r10_a_manifest_of_exactly_4_mib_is_read(self):
        entries = [rf.entry_of(self.lib)]
        data = rf.manifest_bytes(entries)
        data += b" " * (4194304 - len(data))
        path = self.raw_manifest(data, "exact.json")
        self.assertEqual(path.stat().st_size, 4194304)
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", path), [self.lib], None, 0,
                                 None, "read")
        self.assertEqual(result["references"]["manifest"]["size"], 4194304)

    def test_r10_a_bom_and_any_key_order_are_tolerated(self):
        data = (b"\xef\xbb\xbf" + json.dumps({"files": [{"sha256": rf.LIB_SHA256.upper(),
                                                         "path": str(self.lib)}]}).encode())
        path = self.raw_manifest(data, "bom.json")
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", path), [self.lib], None, 0,
                                 None, "read")
        self.assertEqual(result["references"]["summary"]["xml_hits"], 4)

    def test_r10_two_paths_that_are_the_same_file_are_manifest_invalid(self):
        twin = self.tmp / "twin.lvlib"
        try:
            os.link(self.lib, twin)
        except (OSError, NotImplementedError, AttributeError):
            self.skipTest("hard links are not supported here")
        result = self.refused("Foo.lvclass", [self.lib, twin], 1, "manifest-invalid", index=1,
                              path=str(twin))
        self.assertIn("files[0]", result["message"])

    def test_r10_manifest_shape_is_checked_before_any_listed_file_is_touched(self):
        data = json.dumps({"files": [rf.entry_of(self.lib), {"path": "x"}]}).encode()
        manifest = self.raw_manifest(data)
        rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [self.lib], None, 1,
                     "manifest-invalid", "error")
        self.assertFalse(self.spy.touched(self.lib))

    # ---- R11: bounds ---------------------------------------------------------------------

    def test_r11_2001_distinct_paths_are_too_many_files_and_none_is_stat_ed(self):
        """F1 (#1193): distinct path strings, since a repeated string is `manifest-invalid`."""
        paths = [str(self.tmp / f"nowhere-{i}.vi") for i in range(2001)]
        self.assertEqual(len(set(paths)), 2001)
        manifest = self.raw_manifest({"files": [{"path": p, "sha256": "0" * 64} for p in paths]})
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [], None, 2,
                                 "too-many-files", "refused")
        self.assertEqual((result["path"], result["references"]), (str(manifest), None))
        listed = set(paths)
        self.assertEqual([p for p in self.spy.statted if p in listed], [])
        self.assertEqual([p for p, _ in self.spy.opened if p in listed], [])
        self.assertIn("2001", result["message"])

    def test_r11_2001_copies_of_one_path_are_manifest_invalid_not_too_many_files(self):
        entry = {"path": str(self.tmp / "nowhere.vi"), "sha256": "0" * 64}
        manifest = self.raw_manifest({"files": [entry] * 2001})
        rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [], None, 1, "manifest-invalid",
                     "error")

    def test_r11_2000_files_pass_the_count_check(self):
        paths = []
        for i in range(2000):
            paths.append(self.write(f"copy-{i:04d}.lvlib", rf.LIB))
        manifest = self.manifest(paths)
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [], [self.tmp], 0,
                                 None, "read")
        summary = result["references"]["summary"]
        self.assertEqual((summary["files"], summary["xml_hits"], summary["files_with_hits"]),
                         (2000, 8000, 2000))
        self.assertEqual(result["references"]["hits"]["returned"], 200)
        self.assertEqual(len(result["references"]["files"]), 2000)

    def sparse(self, name, size):
        path = self.tmp / name
        with open(path, "wb") as f:
            f.truncate(size)
        return path

    def test_r11_nine_files_of_16_mib_are_total_too_large_before_any_is_opened(self):
        paths = [self.sparse(f"s{i}.vi", rf.MIB16) for i in range(9)]
        manifest = self.manifest(paths, hashes={i: "0" * 64 for i in range(9)})
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [], [self.tmp], 2,
                                 "total-too-large", "refused")
        self.assertEqual((result["path"], result["size"], result["sha256"]),
                         (str(paths[8]), rf.MIB16, None))
        self.assertTrue(result["message"].startswith("files[8]: "), result["message"])
        listed = {str(p) for p in paths}
        self.assertEqual([p for p, _ in self.spy.opened if p in listed], [])

    def test_r11_eight_files_of_16_mib_pass_the_total_bound_and_are_all_read_first(self):
        """Exactly 134,217,728 bytes: the run goes on to the hash pass (all eight read) and then
        refuses the first file by its parse (zeros are not RSRC). Sparse files; about 1 s."""
        paths = [self.sparse(f"s{i}.vi", rf.MIB16) for i in range(8)]
        digest = rf.sha256_bytes(bytes(rf.MIB16))
        manifest = self.manifest(paths, hashes={i: digest for i in range(8)})
        started = time.perf_counter()
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [], [self.tmp], 2,
                                 "rsrc-bad-magic", "refused")
        self.assertLess(time.perf_counter() - started, 60)
        self.assertTrue(result["message"].startswith("files[0]: "), result["message"])
        self.assertEqual(result["path"], str(paths[0]))
        opened = [p for p, m in self.spy.opened if m == "rb"]
        for p in paths:
            self.assertIn(str(p), opened)

    def test_r11_one_file_of_16_mib_plus_1_is_file_too_large(self):
        path = self.sparse("big.vi", rf.MIB16 + 1)
        manifest = self.manifest([path], hashes={0: "0" * 64})
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [], [self.tmp], 2,
                                 "file-too-large", "refused")
        self.assertEqual((result["size"], result["sha256"], result["path"]),
                         (rf.MIB16 + 1, None, str(path)))
        self.assertEqual([p for p, _ in self.spy.opened if p == str(path)], [])

    def test_r11_the_total_is_summed_after_every_file_is_stat_checked(self):
        """F6 (#1193): nine 16 MiB files then a missing one: the stat pass refuses the missing
        file first (the running total is checked after the per-file checks)."""
        paths = [self.sparse(f"s{i}.vi", rf.MIB16) for i in range(9)] + [self.tmp / "gone.vi"]
        manifest = self.manifest(paths, hashes={i: "0" * 64 for i in range(10)})
        _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [], [self.tmp], 1,
                                 "path-not-regular-file", "error")
        self.assertEqual(result["path"], str(paths[9]))
        self.assertTrue(result["message"].startswith("files[9]: "))

    # ---- R12: family and per-file parse refusals ----------------------------------------

    def test_r12_unsupported_families(self):
        zip_bytes = su.build_member_zip([("m.vi", rf.VI)])
        for name, data in (("a.zip", zip_bytes), ("a.llb", rf.VI), ("a.lvlibp", rf.LIB),
                           ("a.txt", b"text"), ("noext", b"bytes"), ("a.vit", rf.VI),
                           ("a.lvlib", b"RSRC" + rf.VI[4:])):
            with self.subTest(name):
                path = self.write(name, data)
                result = self.refused("Foo.lvclass", [self.lib, path], 3, "unsupported-family",
                                      index=1, path=str(path))
                self.assertTrue(result["gap"])
                self.assertEqual(result["size"], len(data))
                self.assertEqual(result["sha256"], rf.sha256_bytes(data))
                self.assertIsNotNone(result["family"])

    def test_r12_the_gap_texts_name_the_supported_extensions(self):
        path = self.write("a.zip", su.build_member_zip([("m.vi", rf.VI)]))
        result = self.refused("Foo.lvclass", [path], 3, "unsupported-family", index=0)
        for word in (".vi", ".vim", ".ctl", ".lvproj", ".lvlib", ".lvclass", "Zip members"):
            self.assertIn(word, result["gap"])

    def test_r12_per_file_parse_refusals(self):
        rows = [
            ("pk.vi", b"PK\x03\x04" + bytes(40), 2, "rsrc-bad-magic"),
            ("utf16.lvlib", b"\xff\xfe<\x00L\x00>\x00", 2, "encoding-unsupported"),
            ("cp.lvlib", b"<?xml version='1.0' encoding='ISO-8859-1'?><Library LVVersion='1'/>",
             2, "encoding-unsupported"),
            ("open.lvlib", b"<?xml version='1.0' encoding='UTF-8'?><Library LVVersion='1'>",
             2, "not-well-formed"),
            ("nover.lvclass", b"<?xml version='1.0' encoding='UTF-8'?><LVClass/>", 2,
             "unknown-save-version"),
            ("short.ctl", b"RSRC\r\n", 2, "rsrc-truncated"),
        ]
        for name, data, code, reason in rows:
            with self.subTest(name):
                path = self.write(name, data)
                result = self.refused("Foo.lvclass", [self.lib, path], code, reason, index=1,
                                      path=str(path))
                self.assertEqual((result["size"], result["sha256"]),
                                 (len(data), rf.sha256_bytes(data)))

    def test_r12_a_file_with_shared_entries_is_refused_fast(self):
        path = self.write("c8.vi", su.c8_file())
        started = time.perf_counter()
        self.refused("Foo.lvclass", [self.lib, path], 2, "rsrc-block-overlap", index=1,
                     path=str(path))
        self.assertLess(time.perf_counter() - started, 5)

    def test_r12_the_eight_slice_5_container_reasons_are_reused(self):
        raw, lay = su.build(su.CONTROL_BLOCKS, with_layout=True)
        rows = su.refusal_mutations(raw, lay)
        self.assertEqual(len(rows), 24)
        seen = set()
        for name, data, reason in rows:
            with self.subTest(name):
                path = self.write("m.vi", data)
                self.refused("Foo.lvclass", [self.lib, path], 2, reason, index=1, path=str(path))
                seen.add(reason)
        self.assertEqual(seen, {"rsrc-truncated", "rsrc-bad-magic", "rsrc-unknown-version",
                                "rsrc-bounds", "rsrc-table", "rsrc-block-range",
                                "rsrc-block-limit"})
        path = self.write("o.vi", su.c8_file())
        self.refused("Foo.lvclass", [path], 2, "rsrc-block-overlap", index=0)

    def test_r12_an_unknown_save_version_carries_the_gap(self):
        path = self.write("nover.lvlib", b"<?xml version='1.0' encoding='UTF-8'?><Library/>")
        result = self.refused("Foo.lvclass", [path], 2, "unknown-save-version", index=0)
        self.assertIn("limitation-unknown-save-version", result["gap"])

    # ---- R13: usage ---------------------------------------------------------------------

    def test_r13_every_usage_trigger(self):
        manifest = self.manifest([self.lib])
        base = ["--manifest", str(manifest)]
        triggers = {
            "empty-name": [rf.COMMAND, "", *base],
            "129-characters": [rf.COMMAND, "a" * 129, *base],
            "slash": [rf.COMMAND, "a/b", *base],
            "backslash": [rf.COMMAND, "a\\b", *base],
            "control-01": [rf.COMMAND, "a\x01b", *base],
            "control-1f": [rf.COMMAND, "a\x1fb", *base],
            "del": [rf.COMMAND, "a\x7fb", *base],
            "nul": [rf.COMMAND, "a\x00b", *base],
            "tab": [rf.COMMAND, "a\tb", *base],
            "no-manifest": [rf.COMMAND, "Foo.lvclass"],
            "no-name": [rf.COMMAND, *base],
            "limit-0": [rf.COMMAND, "Foo.lvclass", *base, "--limit", "0"],
            "limit-1001": [rf.COMMAND, "Foo.lvclass", *base, "--limit", "1001"],
            "limit-text": [rf.COMMAND, "Foo.lvclass", *base, "--limit", "many"],
            "offset-minus-1": [rf.COMMAND, "Foo.lvclass", *base, "--offset", "-1"],
            "expect-sha256": [rf.COMMAND, "Foo.lvclass", *base, "--expect-sha256", rf.LIB_SHA256],
            "case": [rf.COMMAND, "Foo.lvclass", *base, "--case", "x.json"],
            "locator": [rf.COMMAND, "Foo.lvclass", *base, "--locator", "/Library"],
            "under": [rf.COMMAND, "Foo.lvclass", *base, "--under", "/Library"],
            "member-index": [rf.COMMAND, "Foo.lvclass", *base, "--member-index", "1"],
            "member-path": [rf.COMMAND, "Foo.lvclass", *base, "--member-path", "a"],
            "unknown-option": [rf.COMMAND, "Foo.lvclass", *base, "--bogus"],
            "two-positionals": [rf.COMMAND, "Foo.lvclass", "Bar.lvlib", *base],
        }
        for name, argv in triggers.items():
            with self.subTest(name):
                _, result = rf.run_index(self, argv, [self.lib], None, 1, "usage", "error")
                self.assertEqual((result["path"], result["references"]), (None, None))
        self.assertEqual(len(triggers), 23)

    def test_r13_the_boundary_values_are_accepted(self):
        manifest = self.manifest([self.lib])
        for name, extra in (("128-characters", ["a" * 128]), ("colon", ["a:b"]),
                            ("non-ascii", ["Ää.vi"]), ("space", ["a b"]),
                            ("limit-1", ["Foo.lvclass", "--limit", "1"]),
                            ("limit-1000", ["Foo.lvclass", "--limit", "1000"]),
                            ("abbreviation", ["Foo.lvclass", "--ignore"]),
                            ("abbreviations", ["Foo.lvclass", "--off", "0", "--lim", "5"])):
            with self.subTest(name):
                argv = [rf.COMMAND, extra[0], "--manifest", str(manifest), *extra[1:]]
                rf.run_index(self, argv, [self.lib], None, 0, None, "read")

    # ---- R14: internal ------------------------------------------------------------------

    def test_r14_an_exception_inside_the_command_is_internal(self):
        manifest = self.manifest([self.lib])
        with mock.patch("lvagent.refindex.scan_file", side_effect=RuntimeError("boom")):
            _, result = rf.run_index(self, rf.index_argv("Foo.lvclass", manifest), [self.lib],
                                     None, 1, "internal", "error")
        self.assertEqual((result["path"], result["message"], result["references"]),
                         (str(manifest), "RuntimeError: boom", None))
        self.assertEqual(len(result), 17)

    # ---- R15: read-only -------------------------------------------------------------------

    def test_r15_reads_and_refusals_change_nothing_and_create_no_temporary_file(self):
        for name, paths, hashes in (("Foo.lvclass", [self.lib, self.vi], None),
                                    ("Nothing.vi", [self.lib, self.vi], None),
                                    ("Foo.lvclass", [self.lib, self.vi], {1: "0" * 64})):
            with self.subTest(name, hashes=hashes):
                self.index(name, paths, hashes=hashes)      # run_index asserts the guarantees

    def test_r15_the_module_imports_nothing_that_could_run_labview_or_write(self):
        path = pathlib.Path(__file__).resolve().parents[1] / "src" / "lvagent" / "refindex.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
                imported |= {a.name for a in node.names if node.module is None}
        banned = {"pylavi", "pylabview", "inspect_vi", "socket", "urllib", "subprocess",
                  "tempfile", "shutil", "http", "requests"}
        self.assertEqual(imported & banned, set(), sorted(imported))
        self.assertTrue(imported <= {"collections", "hashlib", "json", "os", "stat", "lvagent"},
                        sorted(imported))

    def test_r15_the_other_product_modules_of_slice_8_import_no_labview_tooling(self):
        src = pathlib.Path(__file__).resolve().parents[1] / "src" / "lvagent"
        for name in ("family.py", "cli.py", "refindex.py"):
            text = (src / name).read_text(encoding="utf-8")
            for word in ("pylavi", "pylabview", "inspect_vi"):
                self.assertNotIn(f"import {word}", text, name)
                self.assertNotIn(f"from {word}", text, name)


if __name__ == "__main__":
    unittest.main()
