"""C6, C7, C8: check order, refusal of either side and bounded work of `read-rsrc-compare`.

Spec: docs/research/0262-reading-slice6-spec.md. All [fix]: synthetic bytes built by
`rsrc_support`; nothing here needs the prepared cache, and none skips except the symlink method
where `os.symlink` is unsupported.
"""
import contextlib
import hashlib
import io
import json
import os
import pathlib
import time
import unittest
from unittest import mock

import rsrc_support as su

from lvagent import cli

WRONG = su.WRONG


class Compare(su.CompareWorkspace, unittest.TestCase):
    """In-process calls with the open spy; the envelope is checked on every result."""

    def setUp(self):
        self.setUpWorkspace()
        self.raw, self.lay = su.build(su.CONTROL_BLOCKS, with_layout=True)
        self.good = self.write("good.vi", self.raw)
        self.other = self.write("other.vi", su.build(su.CONTROL_BLOCKS + [("RTSG", 0, b"abcd")]))

    def call(self, left, right, lsha=None, rsha=None, *extra):
        left, right = str(left), str(right)
        if lsha is None:
            lsha = (su.sha256_bytes(pathlib.Path(left).read_bytes()) if os.path.isfile(left)
                    else WRONG)
        if rsha is None:
            rsha = (su.sha256_bytes(pathlib.Path(right).read_bytes()) if os.path.isfile(right)
                    else WRONG)
        argv = [su.COMPARE, left, right, "--expect-left-sha256", lsha,
                "--expect-right-sha256", rsha, *extra]
        # the sentinel and the listings of the workspace and the fixtures stay unchanged (C6)
        inputs = [p for p in (left, right, self.sentinel) if os.path.isfile(p)]
        code, out, spy = su.run_main_checked(argv, inputs, watch=[self.work, su.FIXTURES])
        result = json.loads(out)
        self.assert_compare_no_native_claim(result)
        return code, result, spy

    def refused(self, left, right, lsha, rsha, side, reason, code, **top):
        """Assert a refusal of `side`; `top` are the expected top-level fields of that side."""
        got, result, spy = self.call(left, right, lsha, rsha)
        self.assertEqual((got, result["status"], result["reason"]),
                         (code, "refused" if code != 1 else "error", reason), result["message"])
        self.assertTrue(result["message"].startswith(side + ": "), result["message"])
        self.assertIsNone(result["rsrc"])
        for key, value in top.items():
            self.assertEqual(result[key], value, key)
        return result, spy

    def hashes(self, side):
        """`(left, right)` expected hashes for a test in which only `side` is bad: the other
        side's file is `good.vi` with its right hash, the bad side's hash is wrong."""
        good = su.sha256_bytes(self.raw)
        return (WRONG, good) if side == "left" else (good, WRONG)

    def test_c6_path_of_either_side(self):
        link_target = self.good
        for side in ("left", "right"):
            for kind in ("missing", "directory", "symlink"):
                with self.subTest(side=side, kind=kind):
                    if kind == "missing":
                        bad = self.work / "missing.vi"
                    elif kind == "directory":
                        bad = self.work
                    else:
                        bad = self.work / f"link-{side}.vi"
                        try:
                            os.symlink(link_target, bad)
                        except (OSError, NotImplementedError, AttributeError):
                            self.skipTest("os.symlink is not supported here")
                    args = (bad, self.good) if side == "left" else (self.good, bad)
                    lsha = su.sha256_bytes(self.raw) if side == "right" else WRONG
                    rsha = su.sha256_bytes(self.raw) if side == "left" else WRONG
                    result, spy = self.refused(*args, lsha, rsha, side, "path-not-regular-file", 1,
                                               path=str(bad), family=None, sha256=None, size=None,
                                               gap=None)
                    if side == "left":
                        self.assertFalse(spy.touched(self.good), "RIGHT touched after a LEFT refusal")

    def test_c6_unsupported_family_of_either_side(self):
        cases = {"x.lvproj": ("lvproj", b"<Project/>"), "x.vit": ("rsrc-binary", self.raw),
                 "x.exe": ("compiled", b"MZ\0\0")}
        for name, (family, data) in cases.items():
            bad = self.write(name, data)
            for side in ("left", "right"):
                with self.subTest(name=name, side=side):
                    args = (bad, self.good) if side == "left" else (self.good, bad)
                    result, spy = self.refused(
                        *args, *self.hashes(side), side, "unsupported-family", 3, path=str(bad),
                        family=family, sha256=su.sha256_bytes(data), size=len(data))
                    self.assertTrue(result["gap"])
                    if side == "left":
                        self.assertFalse(spy.touched(self.good))

    def test_c6_file_too_large_of_either_side(self):
        big = self.work / "big.vi"
        with open(big, "wb") as f:
            f.truncate(16777217)
        for side in ("left", "right"):
            with self.subTest(side=side):
                args = (big, self.good) if side == "left" else (self.good, big)
                result, spy = self.refused(*args, *self.hashes(side), side, "file-too-large", 2,
                                           path=str(big), size=16777217, sha256=None, family=None)
                self.assertFalse([p for p, _ in spy.opened if p == str(big)],
                                 "a file over the bound is not opened")
        with open(big, "wb") as f:
            f.truncate(16777216)
        self.refused(big, self.good, WRONG, su.sha256_bytes(self.raw), "left", "original-hash", 2,
                     size=16777216)

    def test_c6_wrong_hash_of_either_side(self):
        sha = su.sha256_bytes(self.raw)
        self.refused(self.good, self.other, WRONG, su.sha256_bytes(self.other.read_bytes()),
                     "left", "original-hash", 2, path=str(self.good), family="rsrc-binary",
                     sha256=sha, size=len(self.raw))
        other_sha = su.sha256_bytes(self.other.read_bytes())
        result, _ = self.refused(self.good, self.other, sha, WRONG, "right", "original-hash", 2,
                                 path=str(self.other), family="rsrc-binary", sha256=other_sha,
                                 size=len(self.other.read_bytes()))
        self.assertIn(WRONG, result["message"])
        # upper-case hashes are accepted
        code, result, _ = self.call(self.good, self.other, sha.upper(), other_sha.upper())
        self.assertEqual((code, result["status"]), (0, "read"))

    def test_c6_both_sides_bad_reports_left(self):
        self.refused(self.work / "missing.vi", self.work, WRONG, WRONG, "left",
                     "path-not-regular-file", 1)
        bad = self.write("x.lvproj", b"<Project/>")
        self.refused(self.good, bad, WRONG, WRONG, "left", "original-hash", 2)
        self.refused(bad, self.work / "missing.vi", WRONG, WRONG, "left", "unsupported-family", 3)

    def test_c6_both_hashes_are_checked_before_any_container_byte_is_parsed(self):
        short = self.write("short.vi", self.raw[:20])
        short_sha = su.sha256_bytes(self.raw[:20])
        good_sha = su.sha256_bytes(self.raw)
        # a wrong RIGHT hash comes before the truncated LEFT container
        self.refused(short, self.good, short_sha, WRONG, "right", "original-hash", 2)
        # a wrong LEFT hash comes before everything
        self.refused(short, self.good, WRONG, WRONG, "left", "original-hash", 2)
        # both hashes right: the container of LEFT, then the container of RIGHT
        self.refused(short, self.good, short_sha, good_sha, "left", "rsrc-truncated", 2,
                     path=str(short), family="rsrc-binary", sha256=short_sha, size=20)
        self.refused(self.good, short, good_sha, short_sha, "right", "rsrc-truncated", 2,
                     path=str(short), family="rsrc-binary", sha256=short_sha, size=20)
        self.refused(short, self.write("empty.vi", b""), short_sha, su.sha256_bytes(b""), "left",
                     "rsrc-truncated", 2)

    def test_c6_right_is_not_touched_after_a_left_refusal(self):
        right = self.other
        missing = self.work / "missing.vi"
        wrong_family = self.write("t.lvproj", b"<Project/>")
        too_big = self.work / "big.vi"
        with open(too_big, "wb") as f:
            f.truncate(16777217)
        cases = [(missing, WRONG), (self.work, WRONG), (wrong_family, WRONG), (too_big, WRONG),
                 (self.good, WRONG)]
        for left, lsha in cases:
            with self.subTest(left=left.name):
                code, result, spy = self.call(left, right, lsha, WRONG)
                self.assertIn(result["status"], ("refused", "error"))
                self.assertTrue(result["message"].startswith("left: "), result["message"])
                self.assertFalse(spy.touched(right), (spy.opened, spy.statted))

    def test_c7_refusal_controls_apply_to_either_side(self):
        mutations = su.refusal_mutations(self.raw, self.lay)
        self.assertEqual(len(mutations), 24)
        for name, data, reason in mutations:
            bad = self.write("bad.vi", data)
            for side in ("left", "right"):
                with self.subTest(name=name, side=side):
                    args = (bad, self.other) if side == "left" else (self.other, bad)
                    got, result, _ = self.call(*args, None, None)
                    self.assertEqual((got, result["status"], result["reason"]),
                                     (2, "refused", reason), result["message"])
                    self.assertTrue(result["message"].startswith(side + ": "))
                    self.assertIsNone(result["rsrc"])
                    self.assertEqual((result["path"], result["family"], result["sha256"],
                                      result["size"]),
                                     (str(bad), "rsrc-binary", su.sha256_bytes(data), len(data)))

    def test_c7_valid_control_and_trailing_bytes_stay_read(self):
        for name, data in (("control", self.raw), ("trailing", self.raw + b"\0" * 4)):
            for side in ("left", "right"):
                with self.subTest(name=name, side=side):
                    path = self.write("v.vi", data)
                    args = (path, self.other) if side == "left" else (self.other, path)
                    code, result, _ = self.call(*args)
                    self.assertEqual((code, result["status"], result["reason"]), (0, "read", None))

    def test_c7_block_limit_comes_before_block_range(self):
        late = su.late_bad_range_file()
        for side in ("left", "right"):
            path = self.write("late.vi", late)
            args = (path, self.other) if side == "left" else (self.other, path)
            got, result, _ = self.call(*args)
            self.assertEqual((got, result["reason"]), (2, "rsrc-block-limit"), result["message"])
            self.assertTrue(result["message"].startswith(side + ": "))
        many = self.write("many.vi", su.build([("TITL", i, b"x") for i in range(1024)]))
        code, result, _ = self.call(many, many)
        self.assertEqual((code, result["rsrc"]["compare"]["summary"]["left_blocks"]), (0, 1024))

    def test_c7_overlap_and_touching_controls(self):
        for name, data, reason in su.overlap_controls():
            bad = self.write(name + ".vi", data)
            for side in ("left", "right"):
                with self.subTest(name=name, side=side):
                    args = (bad, self.other) if side == "left" else (self.other, bad)
                    got, result, _ = self.call(*args)
                    if reason is None:
                        self.assertEqual((got, result["status"]), (0, "read"), name)
                    else:
                        self.assertEqual((got, result["reason"], result["status"]),
                                         (2, reason, "refused"), result["message"])
                        self.assertTrue(result["message"].startswith(side + ": "))

    def test_c8_a_shared_file_as_right_is_refused_fast(self):
        raw = su.c8_file()
        big = self.write("shared.vi", raw)
        out = io.StringIO()
        with su.empty_tmpdir(), contextlib.redirect_stdout(out):
            start = time.perf_counter()
            code = cli.main(su.compare_argv(self.good, big))
            elapsed = time.perf_counter() - start
        result = json.loads(out.getvalue())
        self.assert_compare_no_native_claim(result)
        self.assertEqual((code, result["reason"], result["path"]),
                         (2, "rsrc-block-overlap", str(big)))
        self.assertTrue(result["message"].startswith("right: "))
        self.assertLess(elapsed, 5)

    def test_c8_a_file_with_shared_entries_is_refused_fast_and_no_payload_is_hashed(self):
        raw = su.c8_file()
        self.assertGreater(len(raw), 1000000)
        big = self.write("shared.vi", raw)
        for name, count, argv in (
                ("compare", 2, [su.COMPARE, str(big), str(self.good), "--expect-left-sha256",
                                su.sha256_bytes(raw), "--expect-right-sha256",
                                su.sha256_bytes(self.raw)]),
                ("inventory", 1, [su.COMMAND, str(big), "--expect-sha256", su.sha256_bytes(raw)])):
            with self.subTest(name):
                out = io.StringIO()
                real = hashlib.sha256
                with su.empty_tmpdir(), mock.patch.object(hashlib, "sha256", wraps=real) as spy, \
                        contextlib.redirect_stdout(out):
                    start = time.perf_counter()
                    code = cli.main(argv)
                    elapsed = time.perf_counter() - start
                result = json.loads(out.getvalue())
                self.assertEqual((code, result["reason"], result["status"]),
                                 (2, "rsrc-block-overlap", "refused"), result["message"])
                if name == "compare":
                    self.assert_compare_no_native_claim(result)
                else:
                    self.assert_rsrc_no_native_claim(result)
                self.assertLess(elapsed, 5)
                self.assertEqual(spy.call_count, count, "only the whole-file hashes occur")
                self.assertIsNone(result["rsrc"])


if __name__ == "__main__":
    unittest.main()
