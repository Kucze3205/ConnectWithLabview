"""Reading slice 33, `read-vi-settings`: the VI settings in `LVSR`.

Expected values come from `docs/research/0332-reading-slice33-measurements.md` (`## Test values`
and `## Choice`) and, for one corpus VI, from the separate parse in this file. Built-file tests
never skip; a corpus class skips as a whole without `LABVIEW_ENVIRONMENT`. No LabVIEW was run.
"""

import contextlib
import io
import json
import os
import pathlib
import shutil
import struct
import tempfile
import unittest
import zipfile

import read_support as rs
import rsrc_support as rsrc
from lvagent import cli

COMMAND = "read-vi-settings"
# The 40 bytes `B` of the contract.
B = bytes.fromhex("2000800001000080" "0000060000000004" "0003003c0000001f"
                  "4080020000000001" "00010002ffffffff")
ORDER = (("kind", 34, []), ("reentrancy", 4, [5, 7, 24]), ("inlined", 8, [17]),
         ("debugging_allowed", 24, [9]), ("run_when_opened", 4, [14]),
         ("suspend_when_called", 4, [12]), ("locked", 4, [13]),
         ("automatic_error_handling", 8, [29]), ("clear_indicators_when_called", 8, [24]),
         ("separate_compiled_code", 8, [10]), ("typedef", 4, [20]),
         ("class_private_data", 8, [27]))
WORDS = ((4, 4), (8, 4), (12, 4), (16, 2), (18, 2), (20, 2), (22, 2), (24, 4))
NUMBERS = ((28, 4, False), (32, 2, False), (34, 2, False), (36, 4, True), (68, 4, False),
           (72, 4, False), (76, 2, False), (78, 2, False), (112, 4, False), (116, 4, True),
           (136, 1, False))


def payload(length=160, **patches):
    """`P(length)`, with `at4="80000800"`-style patches written at those offsets."""
    data = bytearray(B[:length].ljust(length, b"\0"))
    for key, text in patches.items():
        at, raw = int(key[2:]), bytes.fromhex(text)
        data[at:at + len(raw)] = raw
    return bytes(data)


def values(found):
    return {s["name"]: s["value"] for s in found["settings"]}


def not_false(found):
    return {k: v for k, v in values(found).items() if v is not False}


def unnamed(found):
    return {w["offset"]: w["unnamed_bits"] for w in found["words"]}


class Run:
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-settings-"))
        self.addCleanup(shutil.rmtree, self.tmp)

    def write(self, name, data):
        path = self.tmp / name
        path.write_bytes(data)
        return path

    def run_path(self, path, sha=None, code=0, reason=None):
        path = pathlib.Path(path)
        before = path.read_bytes()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            got = cli.main([COMMAND, str(path), "--expect-sha256", sha or rs.sha256_bytes(before)])
        result = json.loads(out.getvalue())
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(set(result), rs.FIELDS | {"vi_settings"})
        for name in rs.NATIVE_FIELDS:
            self.assertIn(result["native"][name], ("unexecuted", "unverified"))
        if code:
            self.assertIsNone(result["vi_settings"])
        else:
            self.assertEqual(result["status"], "read")
        return result

    def built(self, blocks, name="x.vi", **kwargs):
        return self.run_path(self.write(name, rsrc.build(blocks)), **kwargs)

    def settings_of(self, data, name="x.vi"):
        return self.built([("LVSR", 0, data)], name)["vi_settings"]


class BuiltPayloads(Run, unittest.TestCase):
    def test_base_shape(self):
        data = payload()
        raw = rsrc.build([("LVSR", 0, data)])
        result = self.run_path(self.write("x.vi", raw))
        found = result["vi_settings"]
        self.assertEqual(list(found),
                         ["block", "save_versions", "settings", "words", "numbers", "notes"])
        self.assertEqual(found["block"], {"id": 0, "offset": raw.index(data), "length": 160})
        self.assertEqual(found["save_versions"]["distinct_raw_hex"], ["20008000"])
        self.assertEqual([(s["name"], s["offset"], s["bits"]) for s in found["settings"]],
                         list(ORDER))
        for row in found["settings"]:
            self.assertEqual(list(row), ["name", "value", "offset", "bits"])
        self.assertEqual(not_false(found),
                         {"kind": "vi", "reentrancy": "shared", "debugging_allowed": True,
                          "separate_compiled_code": True})
        self.assertEqual(found["words"][0], {"offset": 4, "width": 4, "raw_hex": "01000080",
                                             "unnamed_bits": []})
        self.assertEqual([(w["offset"], w["width"]) for w in found["words"]], list(WORDS))
        self.assertEqual(unnamed(found),
                         {4: [], 8: [9], 12: [2], 16: [0, 1], 18: [2, 3, 4, 5], 20: [],
                          22: [0, 1, 2, 3, 4], 24: [23, 30]})
        self.assertEqual([(n["offset"], n["width"], n["signed"]) for n in found["numbers"]],
                         list(NUMBERS))
        self.assertEqual([n["value"] for n in found["numbers"]],
                         [1, 1, 2, -1, 0, 0, 0, 0, 0, 0, 0])
        self.assertEqual(len(found["notes"]), 3)

    def test_extensions(self):
        for name in ("x.vim", "x.ctl", "X.VI"):
            with self.subTest(name=name):
                self.assertEqual(values(self.settings_of(payload(), name))["kind"], "vi")
        self.built([("LVSR", 0, payload())], "x.llb", code=3, reason="unsupported-family")

    def test_measured_layouts(self):
        for version, length in (("13", 136), ("14", 137), ("15", 144), ("16", 160), ("26", 160)):
            with self.subTest(version=version):
                found = self.settings_of(payload(length, at0=version + "008000"))
                self.assertEqual(found["block"]["length"], length)
                offsets = [n["offset"] for n in found["numbers"]]
                self.assertEqual(136 in offsets, length > 136)

    def test_refused_layouts(self):
        cases = (payload(159), payload(161), payload(136), payload(3),
                 payload(136, at0="12008000"), payload(160, at0="27008000"),
                 payload(160, at0="15008000"))
        for data in cases:
            with self.subTest(length=len(data), head=data[:4].hex()):
                result = self.built([("LVSR", 0, data)], code=2, reason="vi-settings-layout")
                self.assertEqual(result["status"], "refused")
                self.assertIn(f"{len(data)} bytes", result["message"])
                if len(data) >= 4:
                    self.assertIn(f"major version {int(data[:1].hex())}", result["message"])

    def test_no_block_or_two(self):
        vers = ("vers", 1, b"\x20\x00\x80\x00" + b"\0" * 8)
        self.built([vers], code=2, reason="vi-settings-no-block")
        self.built([("LVSR", 0, payload()), ("LVSR", 1, payload())],
                   code=2, reason="vi-settings-ambiguous")

    def test_unknown_bits(self):
        found = self.settings_of(payload(at4="80000800", at8="20000440"))
        self.assertEqual(values(found)["reentrancy"], "none")
        self.assertIs(values(found)["automatic_error_handling"], True)
        self.assertEqual((unnamed(found)[4], unnamed(found)[8]), ([11, 31], [6]))

    def test_reentrancy(self):
        for word, expected in (("00000000", "none"), ("00000020", "preallocated"),
                               ("01000000", "preallocated"), ("000000a0", "shared"),
                               ("00000080", None), ("01000020", None), ("010000a0", None)):
            with self.subTest(word=word):
                self.assertEqual(values(self.settings_of(payload(at4=word)))["reentrancy"],
                                 expected)

    def test_each_bit_names_one_setting(self):
        for name, offset, bits in ORDER[2:]:
            with self.subTest(name=name):
                word = f"{1 << bits[0]:08x}"
                clear = {"at4": "00000000", "at8": "00000000", "at24": "00000000"}
                found = self.settings_of(payload(**(clear | {f"at{offset}": word})))
                self.assertEqual([k for k, v in values(found).items() if v is True], [name])

    def test_kind(self):
        for word, expected in (("0002", "vi"), ("0006", "control"), ("0004", None)):
            with self.subTest(word=word):
                self.assertEqual(values(self.settings_of(payload(at34=word)))["kind"], expected)

    def test_earlier_refusals(self):
        raw = rsrc.build([("LVSR", 0, payload())])
        self.run_path(self.write("x.vi", raw), sha="0" * 64, code=2, reason="original-hash")
        self.run_path(self.write("y.vi", b"junk" * 16), code=2, reason="rsrc-bad-magic")

    def test_usage_error_keeps_the_result_shape(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main([COMMAND, str(self.tmp / "x.vi")])
        result = json.loads(out.getvalue())
        self.assertEqual((code, result["reason"], result["status"]), (1, "usage", "error"))
        self.assertIsNone(result["vi_settings"])

    def test_missing_path(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main([COMMAND, str(self.tmp / "none.vi"), "--expect-sha256", "0" * 64])
        self.assertEqual((code, json.loads(out.getvalue())["reason"]),
                         (1, "path-not-regular-file"))

    def test_refusals_before_the_file_is_read(self):
        link = self.tmp / "link.vi"
        link.symlink_to(self.write("x.vi", rsrc.build([("LVSR", 0, payload())])))
        self.run_path(link, code=1, reason="path-not-regular-file")
        self.run_path(self.write("big.vi", bytes(16 * 1024 * 1024 + 1)), code=2, reason="file-too-large")

    def test_a_version_digit_above_nine_is_refused(self):
        # 1a would count as 1 * 10 + 10 = 20, a major version with a measured layout
        self.built([("LVSR", 0, b"\x1a\x00\x80\x00" + payload()[4:])], code=2, reason="vi-settings-layout")

    def test_documented_invocation(self):
        path = self.write("x.vi", rsrc.build([("LVSR", 0, payload())]))
        code, result = rs.run_json(COMMAND, str(path), "--expect-sha256", rs.sha256_file(path))
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])


def environment():
    root = os.environ.get("LABVIEW_ENVIRONMENT")
    if not root:
        raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
    return pathlib.Path(root)


SAME_AS_ACTOR_CORE = {"kind": "vi", "reentrancy": "shared", "debugging_allowed": True,
                      "separate_compiled_code": True}


class CorpusValues(Run, unittest.TestCase):
    """The six real files of the contract's `## Test values`."""

    @classmethod
    def setUpClass(cls):
        cls.env = environment()
        cls.af = cls.env / "actor-framework"

    def case(self, path, sha, offset, length, expected, words):
        result = self.run_path(path, sha=sha)
        found = result["vi_settings"]
        self.assertEqual(found["block"], {"id": 0, "offset": offset, "length": length})
        self.assertEqual(not_false(found), expected)
        raw = {w["offset"]: (w["raw_hex"], w["unnamed_bits"]) for w in found["words"]}
        self.assertEqual([raw[4], raw[8], raw[24]], words)
        self.assertEqual(136 in [n["offset"] for n in found["numbers"]], length > 136)

    def member(self, archive, name):
        with zipfile.ZipFile(self.af / archive) as z:
            return self.write(name.rsplit("/", 1)[1], z.read(name))

    def test_1_typedef_control(self):
        self.case(self.af / "Core/ActorFramework/Message Enqueuer/Message Priority.ctl",
                  "dcde2cfe459fb476e51ed6b39b2bc1bfcdc4592596c70103e7a588a723d4886f", 92, 160,
                  {"kind": "control", "reentrancy": "none", "debugging_allowed": True,
                   "automatic_error_handling": True, "separate_compiled_code": True,
                   "typedef": True},
                  [("00100000", []), ("20000440", [6]), ("40802200", [13, 23, 30])])

    def test_2_shared_clone_bit_24(self):
        self.case(self.af / "Core/ActorFramework/Actor/Actor Core.vi",
                  "135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c", 80, 160,
                  SAME_AS_ACTOR_CORE,
                  [("01000080", []), ("00000600", [9]), ("40a02210", [4, 13, 21, 23, 30])])

    def test_3_inlined_bit_5(self):
        self.case(self.af / "Core/ActorFramework/Actor/Casting Utility For Actors.vim",
                  "b9e24bd166805b46c46dcb2723474035bbc1fc62f76d3ae756813fea56efd059", 36, 160,
                  {"kind": "vi", "reentrancy": "preallocated", "inlined": True,
                   "separate_compiled_code": True},
                  [("08000020", [27]), ("00020620", [5, 9]), ("00800000", [23])])

    def test_4_named_inline_file(self):
        self.case(self.env / "pylavi/tests/reentrancy/26.0/Inline - preallocate.vi",
                  "51584424621474f62eabc83489e5bbbe7a2250132af45e79943b754d1b7ffd4b", 36, 160,
                  {"kind": "vi", "reentrancy": "preallocated", "inlined": True,
                   "separate_compiled_code": True},
                  [("01000000", []), ("00020600", [9]), ("00802000", [13, 23])])

    def test_5_version_13_zip_member(self):
        path = self.member("Documentation/Test Plan/Test Harness Master.zip",
                           "Test Harness/VI Prototypes/Prototype Send Data Abstract.vi")
        self.case(path, "b4b9ea28a808970b1ac63555a946d0ea2fc05e3a31a5c28ff8c67a49433729d0",
                  36, 136, {"kind": "vi", "reentrancy": "preallocated", "inlined": True},
                  [("40000020", [30]), ("00020200", [9]), ("00800000", [23])])

    def test_6_package_copy(self):
        path = self.member("Builds/actor_framework_2024_for_2020-2.0.0.23.vip",
                           "File Group 0/vi.lib/ActorFramework/Actor/Actor Core.vi")
        self.case(path, "8bbee41c366c626c25ea4876f0a4be5620bbcc2b0414b149685ff457d2e63a14",
                  80, 160, SAME_AS_ACTOR_CORE,
                  [("000000a0", []), ("00000600", [9]), ("40800210", [4, 23, 30])])


def separate_lvsr(raw):
    """`(offset, length)` of the single `LVSR` payload, read with `struct` only."""
    meta, data = struct.unpack_from(">I", raw, 16)[0], struct.unpack_from(">I", raw, 24)[0]
    base = meta + 52
    found = []
    for i in range(struct.unpack_from(">I", raw, base)[0] + 1):
        name, last, table = struct.unpack_from(">4sII", raw, base + 4 + 12 * i)
        if name == b"LVSR":
            for e in range(last + 1):
                loc = data + struct.unpack_from(">I", raw, base + table + 20 * e + 12)[0]
                found.append((loc + 4, struct.unpack_from(">I", raw, loc)[0]))
    (only,) = found
    return only


class CorpusSeparateParse(Run, unittest.TestCase):
    """One VI that is not in `## Test values`, decoded here without the product."""

    @classmethod
    def setUpClass(cls):
        cls.path = environment() / "actor-framework/Core/ActorFramework/Actor/Launch Actor.vi"

    def test_every_field(self):
        raw = self.path.read_bytes()
        at, length = separate_lvsr(raw)
        block = raw[at:at + length]
        word = {o: int.from_bytes(block[o:o + w], "big") for o, w in WORDS}

        def bit(offset, n):
            return bool(word[offset] >> n & 1)

        call, shared = bit(4, 5) + bit(4, 24), bit(4, 7)
        expected = {
            "kind": {2: "vi", 6: "control"}.get(int.from_bytes(block[34:36], "big")),
            "reentrancy": {(0, False): "none", (1, False): "preallocated",
                           (1, True): "shared"}.get((call, shared)),
        }
        expected |= {name: bit(offset, bits[0]) for name, offset, bits in ORDER[2:]}
        found = self.run_path(self.path)["vi_settings"]
        self.assertEqual(found["block"], {"id": 0, "offset": at, "length": length})
        self.assertEqual(values(found), expected)
        named = {}
        for _, offset, bits in ORDER[1:]:
            named.setdefault(offset, set()).update(bits)
        self.assertEqual(
            [(w["raw_hex"], w["unnamed_bits"]) for w in found["words"]],
            [(block[o:o + w].hex(),
              [n for n in range(8 * w) if bit(o, n) and n not in named.get(o, ())])
             for o, w in WORDS])
        self.assertEqual(
            {n["offset"]: n["value"] for n in found["numbers"]},
            {o: int.from_bytes(block[o:o + w], "big", signed=s)
             for o, w, s in NUMBERS if o + w <= length})


if __name__ == "__main__":
    unittest.main()
