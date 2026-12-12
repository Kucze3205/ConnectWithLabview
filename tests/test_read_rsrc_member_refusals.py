"""M3-M7: refusals and check order of `read-rsrc-member-inventory` (spec 0264, slice 7).

All [fix]: zips built in the test by `rsrc_support.build_member_zip` around RSRC bytes built by
`rsrc_support.build`; nothing here needs the prepared cache and nothing skips. Every command goes
through `rsrc_support.run_member`: empty `TMPDIR`, no write-mode open, 18 fields, no native claim.
"""
import hashlib
import os
import pathlib
import shutil
import tempfile
import time
import unittest
from unittest import mock

import rsrc_support as su

WRONG = su.WRONG
VI = su.build(su.CONTROL_BLOCKS)
MIB16 = 16 * 1024 * 1024


class Base(su.MemberNoNativeClaim, unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-member-"))
        self.addCleanup(shutil.rmtree, self.tmp)

    def zip(self, entries, name="c.zip", stored=(), raw=None):
        path = self.tmp / name
        path.write_bytes(raw if raw is not None else su.build_member_zip(entries, stored))
        return path

    def run_row(self, path, index, name, member=None, *, code, reason, status="refused",
                container_sha=None, member_sha=None, extra=()):
        argv = su.member_argv(path, index, name, container_sha, member_sha, member, *extra)
        got, result = su.run_member(self, argv, [path] if path.is_file() else [], code, reason,
                                    status)
        self.assertEqual(result["command"], su.MEMBER_COMMAND)
        self.assertEqual(result["path"], str(path))
        self.assertIsNone(result["rsrc"])
        return result

    def run_entry(self, entries, index=0, *, code, reason, **kw):
        """Run on `entries[index]` with the member hash of its bytes."""
        name, data = entries[index]
        return self.run_row(self.zip(entries, **kw.pop("zip_kw", {})), index, name, data,
                            code=code, reason=reason, **kw)


class ContainerAndAddressing(Base):
    """M3."""

    def test_m3_wrong_container_hash_wins_over_a_bad_member(self):
        result = self.run_entry([("m.vi", b"RSRC")], code=2, reason="original-hash",
                                container_sha=WRONG)
        self.assertEqual((result["family"], result["member"]), ("zip", None))

    def test_m3_not_a_zip(self):
        text = b"this is not a zip file"
        # `.zip` passes the extension rule and `zipfile` refuses it; `.vip` fails the magic rule
        for name, fam in (("c.zip", "zip"), ("c.vip", "unknown")):
            path = self.zip(None, name, raw=text)
            result = self.run_row(path, 0, "m.vi", code=2, reason="container-invalid")
            self.assertEqual((result["family"], result["member"]), (fam, None), name)
        # RSRC bytes under `.llb` are not a zip either
        path = self.zip(None, "c.llb", raw=VI)
        result = self.run_row(path, 0, "m.vi", code=2, reason="container-invalid")
        self.assertEqual(result["family"], "unknown")

    def test_m3_zip_named_zip_that_zipfile_cannot_read_is_container_invalid(self):
        path = self.zip(None, "cut.zip", raw=su.build_member_zip([("m.vi", VI * 50)])[:100])
        result = self.run_row(path, 0, "m.vi", code=2, reason="container-invalid")
        self.assertEqual(result["family"], "zip")

    def test_m3_empty_zip_depends_on_the_name(self):
        empty = su.build_member_zip([])
        self.assertTrue(empty.startswith(b"PK\x05\x06"))
        vip = self.run_row(self.zip(None, "e.vip", raw=empty), 0, "m.vi", code=2,
                           reason="container-invalid")
        self.assertEqual(vip["family"], "unknown")
        zipped = self.run_row(self.zip(None, "e.zip", raw=empty), 0, "m.vi", code=2,
                              reason="member-missing")
        self.assertEqual((zipped["family"], zipped["member"]), ("zip", None))

    def test_m3_index_and_name_must_agree(self):
        path = self.zip([("m.vi", VI)])
        for index, name in ((5, "m.vi"), (1, "m.vi"), (-1, "m.vi"), (0, "other.vi")):
            result = self.run_row(path, index, name, VI, code=2, reason="member-missing")
            self.assertEqual((result["family"], result["member"]), ("zip", None), (index, name))

    def test_m3_two_entries_with_one_name_are_ambiguous(self):
        path = self.zip([("m.vi", VI), ("m.vi", VI + b"\0")])
        for index in (0, 1):
            result = self.run_row(path, index, "m.vi", VI, code=2, reason="member-ambiguous")
            self.assertEqual(result["member"], None)

    def test_m3_unsafe_names(self):
        for name in ("d/", "../x.vi", "a\\x.vi", "/x.vi", "a//x.vi", "a:x.vi"):
            result = self.run_entry([(name, VI)], code=2, reason="member-path-unsafe")
            self.assertEqual((result["family"], result["member"]), ("zip", None), name)

    def test_m3_not_regular_files(self):
        missing = self.tmp / "missing.zip"
        result = self.run_row(missing, 0, "m.vi", code=1, reason="path-not-regular-file",
                              status="error")
        self.assertIsNone(result["sha256"])
        directory = self.tmp / "dir.zip"
        directory.mkdir()
        self.run_row(directory, 0, "m.vi", code=1, reason="path-not-regular-file",
                     status="error")
        target = self.zip([("m.vi", VI)])
        link = self.tmp / "link.zip"
        os.symlink(target, link)
        result = self.run_row(link, 0, "m.vi", VI, code=1, reason="path-not-regular-file",
                              status="error")
        self.assertIsNone(result["sha256"])

    def test_m3_encrypted_member_is_container_invalid_with_family_zip(self):
        data = bytearray(su.build_member_zip([("m.vi", VI)]))
        data[6] |= 0x1                                  # local header flag bits
        data[data.rindex(b"PK\x01\x02") + 8] |= 0x1     # central directory flag bits
        result = self.run_row(self.zip(None, "enc.zip", raw=bytes(data)), 0, "m.vi", VI,
                              code=2, reason="container-invalid")
        self.assertIn("encrypted", result["message"])
        # #1178 finding 3: the member bytes were not read, so the family is still `zip`
        self.assertEqual((result["family"], result["member"]), ("zip", None))

    def test_m3_corrupt_deflate_stream_is_container_invalid_with_family_zip(self):
        data = bytearray(su.build_member_zip([("m.vi", VI * 40)]))
        data[30 + len("m.vi")] = 0x07               # BFINAL=1, BTYPE=11: an invalid block type
        result = self.run_row(self.zip(None, "bad.zip", raw=bytes(data)), 0, "m.vi", VI,
                              code=2, reason="container-invalid")
        self.assertIn("invalid block type", result["message"])
        self.assertEqual((result["family"], result["member"]), ("zip", None))


class NameAndKind(Base):
    """M4."""

    def test_m4_nested_archive_names(self):
        for name in ("x.zip", "x.lvlibp", "x.llb", "X.ZIP"):
            result = self.run_entry([(name, VI)], code=3, reason="nested-archive")
            self.assertEqual((result["family"], result["member"]), ("archive", None), name)

    def test_m4_a_vi_holding_zip_bytes_is_a_nested_archive(self):
        data = b"PK\x03\x04" + b"\0" * 30
        result = self.run_entry([("x.vi", data)], code=3, reason="nested-archive")
        self.assertEqual(result["member"]["kind"], "nested-archive")
        self.assertEqual(result["family"], "archive")
        self.assertEqual(result["member"]["sha256"], su.sha256_bytes(data))

    def test_m4_names_that_are_not_vi_ctl_vim_are_refused_before_the_bytes_are_read(self):
        rows = [("x.vit", "rsrc-binary", "rsrc"), ("x.ctt", "rsrc-binary", "rsrc"),
                ("x.mnu", "unknown", "other"), ("x.lvlib", "lvlib", "xml"),
                ("x.lvproj", "lvproj", "xml"), ("x.lvclass", "lvclass", "xml"),
                ("x.exe", "compiled", "other"), ("x.txt", "unknown", "other"),
                ("x", "unknown", "other")]
        for name, fam, kind in rows:
            for member_sha in (None, WRONG):   # a wrong member hash does not matter
                path = self.zip([(name, VI)])
                result = self.run_row(path, 0, name, VI, code=3, reason="unsupported-family",
                                      member_sha=member_sha)
                self.assertEqual((result["family"], result["member"]), (fam, None), name)
                gap = result["gap"]
                self.assertTrue(gap, name)
                self.assertNotIn("read-rsrc-inventory", gap)
                self.assertNotIn("read-xml-values", gap)
                if kind == "xml":
                    self.assertIn("read-xml-member-values", gap)
                else:
                    self.assertIn("read-rsrc-member-inventory", gap)

    def test_m4_vi_names_are_read_in_any_case(self):
        for name in ("x.vi", "X.VI", "x.ctl", "x.vim", "x.Vim"):
            path = self.zip([(name, VI)])
            _, result = su.run_member(self, su.member_argv(path, 0, name, member=VI), [path],
                                      0, None, "read")
            self.assertEqual(result["family"], "rsrc-binary")


class BoundAndSize(Base):
    """M5."""

    def test_m5_above_16_mib_is_too_large_with_family_zip(self):
        data = b"\0" * (MIB16 + 1)
        result = self.run_entry([("big.vi", data)], code=2, reason="member-too-large")
        self.assertEqual((result["family"], result["member"]), ("zip", None))

    def test_m5_exactly_16_mib_passes_the_bound(self):
        data = b"RSRC" + b"\0" * (MIB16 - 4)
        result = self.run_entry([("big.vi", data)], code=2, reason="rsrc-bad-magic")
        self.assertEqual(result["member"]["size"], MIB16)
        self.assertEqual(result["member"]["kind"], "rsrc-binary")
        self.assertEqual(result["family"], "rsrc-binary")


class CheckOrder(Base):
    """M6."""

    def test_m6_container_hash_before_everything(self):
        self.run_entry([("m.vi", b"RSRC")], code=2, reason="original-hash", container_sha=WRONG)

    def test_m6_member_hash_before_the_rsrc_parse(self):
        entries = [("m.vi", b"RSRC")]
        result = self.run_entry(entries, code=2, reason="member-hash", member_sha=WRONG)
        self.assertEqual(result["member"]["sha256"], su.sha256_bytes(b"RSRC"))
        self.assertEqual(result["family"], "rsrc-binary")
        self.run_entry(entries, code=2, reason="rsrc-truncated")

    def test_m6_name_checks_before_the_member_hash(self):
        self.run_entry([("x.vit", VI)], code=3, reason="unsupported-family", member_sha=WRONG)
        self.run_entry([("x.zip", VI)], code=3, reason="nested-archive", member_sha=WRONG)
        self.run_entry([("m.vi", b"PK\x03\x04" + b"\0" * 8)], code=3, reason="nested-archive",
                       member_sha=WRONG)

    def test_m6_size_bound_before_the_member_hash(self):
        data = b"\0" * (MIB16 + 1)
        self.run_entry([("big.vi", data)], code=2, reason="member-too-large", member_sha=WRONG)


class RsrcRefusals(Base):
    """M7: the slice 5 and 6 rows applied to a `.vi` member."""

    def member_row(self, raw, name="m.vi", **kw):
        path = self.zip([(name, raw)])
        return su.run_member(self, su.member_argv(path, 0, name, member=raw), [path], **kw)

    def test_m7_all_24_refusal_mutations(self):
        raw, lay = su.build(su.CONTROL_BLOCKS, with_layout=True)
        rows = su.refusal_mutations(raw, lay)
        self.assertEqual(len(rows), 24)
        for name, data, reason in rows:
            _, result = self.member_row(data, code=2, reason=reason, status="refused")
            self.assertIsNone(result["rsrc"], name)
            self.assertEqual(result["member"]["kind"], "rsrc-binary", name)
            self.assertEqual(result["family"], "rsrc-binary", name)
            self.assertEqual(result["member"]["sha256"], su.sha256_bytes(data), name)

    def test_m7_overlap_controls(self):
        seen = {}
        for name, data, reason in su.overlap_controls():
            if reason is None:
                _, result = self.member_row(data, code=0, reason=None, status="read")
                self.assertIsNotNone(result["rsrc"], name)
            else:
                self.member_row(data, code=2, reason=reason, status="refused")
            seen[name] = reason
        self.assertEqual(seen, {"control": None, "shared-offset": "rsrc-block-overlap",
                                "inside-previous-block": "rsrc-block-overlap",
                                "touching": None})

    def test_m7_late_bad_range_is_a_block_limit(self):
        _, result = self.member_row(su.late_bad_range_file(), code=2, reason="rsrc-block-limit",
                                    status="refused")
        self.assertIn("1025", result["message"])

    def test_m7_shared_entries_are_refused_fast_and_a_block_is_never_hashed(self):
        raw = su.c8_file()
        self.assertEqual(len(raw), 1045880)    # measured size (#1178 finding 1)
        path = self.zip([("c8.vi", raw)])
        argv = su.member_argv(path, 0, "c8.vi", member=raw)
        with mock.patch.object(hashlib, "sha256", wraps=hashlib.sha256) as spy:
            start = time.perf_counter()
            _, result = su.run_member(self, argv, [path], 2, "rsrc-block-overlap", "refused")
            elapsed = time.perf_counter() - start
        self.assertLess(elapsed, 5)
        # container and member hash only (#1178 finding 2): no block payload is hashed
        self.assertEqual(spy.call_count, 2)
        self.assertIsNone(result["rsrc"])
        self.assertEqual(result["member"]["size"], len(raw))

    def test_m10_an_exception_inside_the_command_is_internal(self):
        """C3 (#1182 f3): the handler of `cli.main` reports `internal`, 18 fields, no traceback."""
        path = self.zip([("a.vi", VI)])
        argv = su.member_argv(path, 0, "a.vi", member=VI)
        with mock.patch("lvagent.rsrcread.inventory", side_effect=RuntimeError("boom")):
            _, result = su.run_member(self, argv, [path], 1, "internal", "error")
        self.assertEqual(len(result), 18)
        self.assertEqual(result["path"], str(path))
        self.assertEqual(result["message"], "RuntimeError: boom")
        self.assertIsNone(result["rsrc"])

    def test_c1_a_directory_created_by_the_command_fails_the_run_helper(self):
        """C1 (#1182 f1): `run_member` compares the listing of the watched directories."""
        path = self.zip([("a.vi", VI)])
        argv = su.member_argv(path, 0, "a.vi", member=VI)

        def make_directory(*args, **kwargs):
            os.mkdir(self.tmp / "created")
            raise RuntimeError("after mkdir")

        with mock.patch("lvagent.xmlmember.read_member", side_effect=make_directory):
            with self.assertRaises(AssertionError) as caught:
                su.run_member(self, argv, [path])
        self.assertIn("watched directory changed", str(caught.exception))
        # an explicit `watch` replaces the default (the parents of the inputs)
        os.rmdir(self.tmp / "created")
        other = self.tmp / "elsewhere"
        other.mkdir()

        def make_other(*args, **kwargs):
            os.mkdir(other / "created")
            raise RuntimeError("after mkdir")

        with mock.patch("lvagent.xmlmember.read_member", side_effect=make_other):
            with self.assertRaises(AssertionError):
                su.run_member(self, argv, [path], watch=[other])


if __name__ == "__main__":
    unittest.main()
