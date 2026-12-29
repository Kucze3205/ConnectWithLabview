"""`set-vi-constant` and `replace-vi-primitive`.

Expected values come from benchmark/writing/vi-edit-draft-0321.md (`## Task 1`, `## Task 2`,
`## Offline checks` C3-C5) and from the two originals' heaps, never from the command's output.
The block rewriting of the variants below is this file's own.
"""
import hashlib
import json
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from lvagent import cli, family, rsrcread, typelist, viedit  # noqa: E402

FIXTURES = REPO / "docs" / "research" / "poc" / "pair" / "fixtures"
CONSTANT = FIXTURES / "constant-1-separate.vi"
ADD = FIXTURES / "add-separate.vi"
CONSTANT_SHA = "5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8"
ADD_SHA = "ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e"
EMPTY_MD5 = hashlib.md5(b"").digest()

# (heap offset of the body, old bytes, new bytes) in the decompressed BDHb of each original
CONSTANT_PATCHES = [(542, "00000001", "fffe1dc0")]
ADD_PATCHES = [(94, "67", "68"), (153, "67", "68"), (205, "67", "68"),
               (236, "041a", "041b"), (240, "67", "68")]
# (tag, uid of the nearest enclosing object, offset of the entry)
CONSTANT_CHANGES = [("OF__ConstValue", 118, 540)]
ADD_CHANGES = [("OF__primIndex", 292, 92), ("OF__primIndex", 295, 151),
               ("OF__primIndex", 298, 203), ("OF__primResID", 285, 234),
               ("OF__primIndex", 285, 238)]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def payloads(raw):
    _, blocks = rsrcread.parse(raw)
    return {(b["type"], b["id"]): raw[b["offset"]:b["offset"] + b["length"]] for b in blocks}


def block(raw, kind):
    return next(v for (t, _), v in payloads(raw).items() if t == kind)


def heap_of(raw, kind="BDHb"):
    payload = block(raw, kind)
    data = zlib.decompress(payload[4:])
    assert struct.unpack_from(">I", payload)[0] == len(data)
    return data


def patched(heap, patches):
    out = bytearray(heap)
    for at, old, new in patches:
        assert out[at:at + len(old) // 2] == bytes.fromhex(old), (at, old)
        out[at:at + len(old) // 2] = bytes.fromhex(new)
    return bytes(out)


def packed(data):
    return struct.pack(">I", len(data)) + zlib.compress(data, 9)


def with_block(raw, kind, payload):
    """`raw` with the payload of its one `kind` block replaced, all offsets updated."""
    container, blocks = rsrcread.parse(raw)
    chosen = next(b for b in blocks if b["type"] == kind)
    start, meta = container["data_offset"], container["metadata_offset"]
    loc = chosen["offset"] - 4
    old_end = loc + 4 + (chosen["length"] + 3) // 4 * 4
    new = struct.pack(">I", len(payload)) + payload
    new += bytes(-len(new) % 4)
    delta = len(new) - (old_end - loc)
    out = bytearray(raw[:loc] + new + raw[old_end:])
    for header in (0, meta + delta):
        struct.pack_into(">I", out, header + 16, meta + delta)
        struct.pack_into(">I", out, header + 28, container["data_size"] + delta)
    base = meta + 52
    for i in range(struct.unpack_from(">I", raw, base)[0] + 1):
        _, minus1, table = struct.unpack_from(">4sII", raw, base + 4 + i * 12)
        for entry in range(minus1 + 1):
            at = base + table + entry * 20 + 12
            rel = struct.unpack_from(">I", raw, at)[0]
            if start + rel > loc:
                struct.pack_into(">I", out, at + delta, rel + delta)
    return bytes(out)


def signed(raw, password=EMPTY_MD5, salt=bytes(12)):
    """`raw` with BDPW recomputed by rule C3 (`salt` other than zero breaks it on purpose)."""
    one = hashlib.md5(password + block(raw, "LVSR") + salt).digest()
    two = hashlib.md5(one + hashlib.md5(heap_of(raw)[4:]).digest()).digest()
    return with_block(raw, "BDPW", password + one + two)


def with_heap(raw, patches, kind="BDHb"):
    return signed(with_block(raw, kind, packed(patched(heap_of(raw, kind), patches))))


def renamed_block(raw, old, new):
    meta = rsrcread.parse(raw)[0]["metadata_offset"]
    assert raw[meta:].count(old) == 1
    return raw[:meta] + raw[meta:].replace(old, new)


def with_constant_type(raw, code):
    """Every I32 descriptor of VCTP gets the type code `code`."""
    payload = block(raw, "VCTP")
    data = bytearray(zlib.decompress(payload[4:]))
    offsets = typelist.parse_vctp(bytes(data)).offsets
    hits = [at + 3 for at in offsets if data[at + 3] == 0x03]
    assert hits
    for at in hits:
        data[at] = code
    return with_block(raw, "VCTP", packed(bytes(data)))


def with_data_space(raw, table):
    """`raw` with a TM80 block of `table` (in place of ICON) and data space index 1 given the
    descriptor of the constant's dco and ddo."""
    data = bytearray(zlib.decompress(block(raw, "VCTP")[4:]))
    top = typelist.parse_vctp(bytes(data)).top
    assert list(top) == [1, 2, 3, 3, 4, 4] and data[-12:-10] == bytes.fromhex("0001")
    data[-12:-10] = bytes.fromhex("0004")
    raw = with_block(raw, "VCTP", packed(bytes(data)))
    return with_block(renamed_block(raw, b"ICON", b"TM80"), "TM80", table)


def space(*words):
    return packed(bytes.fromhex("".join(words)))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-test-"))
        self.addCleanup(shutil.rmtree, self.tmp)

    def copy(self, source, raw=None):
        path = self.tmp / source.name
        path.write_bytes(source.read_bytes() if raw is None else raw)
        return path

    def constant(self, path, uid=118, old="1", new="-123456", want=None, dry=False):
        args = ["set-vi-constant", str(path), "--expect-sha256", want or sha(path.read_bytes()),
                "--uid", str(uid), "--expect-value", old, "--new-value", new]
        return self.run_cli(args + (["--dry-run"] if dry else []))

    def primitive(self, path, uid=285, old="add", new="subtract", want=None, dry=False):
        args = ["replace-vi-primitive", str(path), "--expect-sha256",
                want or sha(path.read_bytes()), "--uid", str(uid), "--expect-function", old,
                "--new-function", new]
        return self.run_cli(args + (["--dry-run"] if dry else []))

    def run_cli(self, args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["PYTHONPATH"] = "src"
        proc = subprocess.run([sys.executable, "-B", "-m", "lvagent", *args], cwd=REPO, env=env,
                              capture_output=True, timeout=60)
        return json.loads(proc.stdout), proc.returncode


class Edited(Base):
    def check_output(self, original, written, patches):
        self.assertEqual(heap_of(written), patched(heap_of(original), patches))
        before, after = payloads(original), payloads(written)
        self.assertEqual(list(before), list(after))
        self.assertEqual(sorted(t for t, _ in before if before[(t, _)] != after[(t, _)]),
                         ["BDHb", "BDPW"])
        stored = block(written, "BDPW")
        one = hashlib.md5(EMPTY_MD5 + block(written, "LVSR") + bytes(12)).digest()
        two = hashlib.md5(one + hashlib.md5(heap_of(written)[4:]).digest()).digest()
        self.assertEqual(stored, EMPTY_MD5 + one + two)
        self.assertEqual(block(written, "LVSR")[:4].hex(), "26008000")
        self.assertEqual(block(written, "vers"), block(original, "vers"))
        container = rsrcread.parse(written)[0]
        self.assertEqual(container["trailing_bytes"], 0)
        self.assertEqual(written[:32],
                         written[container["metadata_offset"]:container["metadata_offset"] + 32])

    def change_list(self, result, changes):
        listed = result["change_list"]
        self.assertEqual(listed["changes"], [
            {"tag": tag, "original": {"uid": uid, "offset": at},
             "output": {"uid": uid, "offset": at}} for tag, uid, at in changes
        ] + [{"block": "BDHb"}, {"block": "BDPW"}])
        self.assertEqual(listed["native"], {"load": "not-verified", "run": "not-verified"})
        self.assertTrue(listed["unverified"])
        self.assertEqual(set(listed), {"changes", "native", "unverified"})

    def check_edit(self, source, command, patches, changes, task):
        original = source.read_bytes()
        path = self.copy(source)
        dry, code = command(path, dry=True)
        self.assertEqual((code, dry["status"], dry["accepted_task"]), (0, "dry-run", task))
        self.assertEqual(path.read_bytes(), original)
        self.change_list(dry, changes)
        result, code = command(path)
        self.assertEqual((code, result["status"], result["accepted_task"]), (0, "edited", task))
        written = path.read_bytes()
        self.check_output(original, written, patches)
        self.change_list(result, changes)
        self.assertEqual(result["after_sha256"], sha(written))
        self.assertEqual(result["size_after"], len(written))
        self.assertEqual(dry["after_sha256"], sha(written))
        self.assertTrue(all(result["self_check"]["checks"].values()))
        self.assertEqual(result["version_declaration"]["value"], "26008000")
        self.assertIs(result["version_declaration"]["preserved"], True)
        self.assertEqual(result["native"]["native_validity"], "unexecuted")
        self.assertEqual(result["overall_writing"], "unverified")
        self.assertEqual(os.listdir(self.tmp), [source.name])

    def test_task_1_constant(self):
        self.check_edit(CONSTANT, self.constant, CONSTANT_PATCHES, CONSTANT_CHANGES,
                        "WM3-vi-i32-constant")

    def test_task_2_primitive(self):
        self.check_edit(ADD, self.primitive, ADD_PATCHES, ADD_CHANGES,
                        "WM4-vi-primitive-replace")

    def test_operands_of_the_replacement(self):
        def source(slot, uid, label):  # uids and labels: the original heaps of the fixture
            end = {"uid": uid, "slot": None, "class_name": "SL__fPTerm", "function": None,
                   "label": label, "label_hex": None, "label_bytes": 1,
                   "label_truncated": False, "stop": "node"}
            return {"slot": slot, "from": [end], "from_total": 1, "from_truncated": False,
                    "from_depth_cut": False}
        path = self.copy(ADD)
        for dry in (True, False):
            result, code = self.primitive(path, dry=dry)
            operands = result["operands"]
            self.assertEqual(code, 0)
            self.assertIn("first minus second", operands.pop("operand_order"))
            self.assertEqual(operands, {"first": source(2, 75, "x"),
                                        "second": source(1, 115, "y")})
        refused, code = self.primitive(path)
        self.assertEqual((code, refused["status"], refused["operands"]), (2, "refused", None))
        constant, _ = self.constant(self.copy(CONSTANT), dry=True)
        self.assertNotIn("operands", constant)

    def test_two_inputs_with_one_uid_have_no_operands(self):
        # the uid of the terminal in slot 2 (297) becomes that of slot 1 (294)
        path = self.copy(ADD, with_heap(ADD.read_bytes(), [(168, "0129", "0126")]))
        for dry, status in ((True, "dry-run"), (False, "edited")):
            result, code = self.primitive(path, dry=dry)
            self.assertEqual((code, result["status"], result["operands"]), (0, status, None))
        self.assertEqual(result["after_sha256"], sha(path.read_bytes()))

    def test_task_1_output_bytes(self):
        original = CONSTANT.read_bytes()
        heap = patched(heap_of(original), CONSTANT_PATCHES)
        payload = struct.pack(">I", len(heap)) + zlib.compress(heap, 6)
        path = self.copy(CONSTANT)
        self.assertEqual(self.constant(path)[0]["status"], "edited")
        self.assertEqual(path.read_bytes(), signed(with_block(original, "BDHb", payload)))

    def test_data_space_entries_that_are_no_copy(self):
        # no data flag; another descriptor; index 3, which is not below the shift
        for table in (space("0001", "0001", "0800"), space("0001", "0002", "2001"),
                      space("0001", "0003", "2001")):
            path = self.copy(CONSTANT, with_data_space(CONSTANT.read_bytes(), table))
            result, code = self.constant(path, new="7")
            self.assertEqual((code, result["status"]), (0, "edited"), result)

    def test_other_value_has_no_accepted_check(self):
        path = self.copy(CONSTANT)
        result, code = self.constant(path, new="7")
        self.assertEqual((code, result["status"], result["accepted_task"]), (0, "edited", "none"))
        self.assertIn("no accepted check", result["coverage"])
        self.assertEqual(heap_of(path.read_bytes()),
                         patched(heap_of(CONSTANT.read_bytes()), [(542, "00000001", "00000007")]))

    def test_edit_that_changes_the_block_size_moves_the_offsets(self):
        original = CONSTANT.read_bytes()
        for new, delta in ((123456789, 4), (2 ** 31 - 1, -4)):
            path = self.copy(CONSTANT)
            result, code = self.constant(path, new=str(new))
            written = path.read_bytes()
            self.assertEqual((code, result["status"], len(written) - len(original)),
                             (0, "edited", delta))
            self.check_output(original, written, [(542, "00000001", f"{new:08x}")])

    def test_other_file_name_or_bytes_has_no_accepted_check(self):
        for source, command in ((CONSTANT, self.constant), (ADD, self.primitive)):
            renamed = self.tmp / "copy.vi"
            renamed.write_bytes(source.read_bytes())
            result, _ = command(renamed, dry=True)
            self.assertEqual((result["status"], result["accepted_task"]), ("dry-run", "none"))
            other = signed(with_block(source.read_bytes(), "BDHb",
                                      packed(heap_of(source.read_bytes()))))
            self.assertNotEqual(other, source.read_bytes())
            result, _ = command(self.copy(source, other), dry=True)
            self.assertEqual((result["status"], result["accepted_task"]), ("dry-run", "none"))

    def test_failed_self_check_restores_the_original(self):
        path = self.copy(CONSTANT)

        def damaged(raw, plan):
            out = bytearray(cli.viedit.build(raw, plan))
            out[-1] ^= 1
            return bytes(out)

        result, code = cli.edit_vi("set-vi-constant", str(path), CONSTANT_SHA, 118, 1, 7,
                                   build=damaged)
        self.assertEqual((code, result["reason"], result["restored"]),
                         (1, "post-write-verification", True))
        self.assertEqual(path.read_bytes(), CONSTANT.read_bytes())
        self.assertIsNone(result["change_list"])


class Refused(Base):
    def refused(self, source, command, reason, raw=None, code=2, **request):
        path = self.copy(source, raw)
        before = path.read_bytes()
        result, got = command(path, **request)
        self.assertEqual((got, result["reason"], result["accepted_task"]), (code, reason, "none"),
                         result["message"])
        self.assertIsNone(result["change_list"])
        self.assertEqual(result["changes"], [])
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(os.listdir(self.tmp), [path.name])
        path.unlink()

    def both(self, reason, vary, code=2):
        """The refusal `reason` for both commands on `vary(original bytes)`."""
        for source, command in ((CONSTANT, self.constant), (ADD, self.primitive)):
            with self.subTest(source.name):
                self.refused(source, command, reason, vary(source.read_bytes()), code)

    def test_variant_builder_keeps_a_file_editable(self):
        for source, command in ((CONSTANT, self.constant), (ADD, self.primitive)):
            path = self.copy(source, signed(source.read_bytes()))
            self.assertEqual(path.read_bytes(), source.read_bytes())
            self.assertEqual(command(path, dry=True)[0]["status"], "dry-run")

    def test_wrong_sha256(self):
        for source, command in ((CONSTANT, self.constant), (ADD, self.primitive)):
            self.refused(source, command, "original-hash", want="0" * 64)

    def test_no_target(self):
        self.refused(CONSTANT, self.constant, "target-not-found", uid=999)
        self.refused(ADD, self.primitive, "target-not-found", uid=999)

    def test_not_the_stated_kind(self):
        self.refused(CONSTANT, self.constant, "target-kind", uid=124)  # the constant's terminal
        self.refused(ADD, self.primitive, "target-kind", uid=292)  # a terminal's dco
        self.refused(ADD, self.primitive, "target-kind",  # one terminal of another primitive
                     with_heap(ADD.read_bytes(), [(94, "67", "68")]))
        self.refused(ADD, self.primitive, "expected-function",  # the node is already Subtract
                     with_heap(ADD.read_bytes(), ADD_PATCHES))

    def test_two_objects_with_the_target_uid(self):
        heap = heap_of(CONSTANT.read_bytes())
        at = heap.index((124).to_bytes(2, "big"), 187)
        self.refused(CONSTANT, self.constant, "target-ambiguous",
                     with_heap(CONSTANT.read_bytes(), [(at, "007c", "0076")]))

    def test_expected_value(self):
        self.refused(CONSTANT, self.constant, "expected-value", old="2")

    def test_no_op_and_range(self):
        self.refused(CONSTANT, self.constant, "no-op", new="1")
        self.refused(CONSTANT, self.constant, "value-range", new=str(2 ** 31))

    def test_zero_value(self):
        self.refused(CONSTANT, self.constant, "zero-value", new="0")
        self.refused(CONSTANT, self.constant, "zero-value", new="0", dry=True)

    def test_data_space_copy(self):
        for flags in ("2000", "0001", "80026000"):
            raw = with_data_space(CONSTANT.read_bytes(), space("0001", "0001", flags))
            for dry in (True, False):
                with self.subTest(flags=flags, dry=dry):
                    self.refused(CONSTANT, self.constant, "data-space-copy", raw, dry=dry)

    def test_data_space_test_cannot_be_made(self):
        tables = {"short": space("0002", "0001", "0800"),
                  "bytes left": space("0001", "0001", "0800", "00"),
                  "index 0": space("0001", "0000", "0800"),
                  "index past the top list": space("0001", "0007", "0800"),
                  "not zlib": bytes.fromhex("00000006") + b"broken"}
        for name, table in tables.items():
            with self.subTest(name):
                self.refused(CONSTANT, self.constant, "data-space-copy",
                             with_data_space(CONSTANT.read_bytes(), table))

    def test_data_space_type_blocks_that_do_not_parse(self):
        good = with_data_space(CONSTANT.read_bytes(), space("0001", "0001", "0800"))
        _, entries = viedit._heap(good, viedit._open(good)[2], "BDHb")
        dco = next(e for e in entries if e.uid == 118 and e.scope == "open")
        self.assertEqual(viedit.data_space_copies(good, rsrcread.parse(good)[1], entries, dco), [])
        for kind, payload in (("DTHP", b"\x00"), ("DTHP", bytes.fromhex("00010003")),
                              ("VCTP", packed(bytes(4)))):
            with self.subTest(kind=kind, payload=payload):
                raw = with_block(good, kind, payload)
                with self.assertRaises(viedit.Refusal) as caught:
                    viedit.data_space_copies(raw, rsrcread.parse(raw)[1], entries, dco)
                self.assertEqual(caught.exception.reason, "data-space-copy")

    def test_another_data_type(self):
        for code in (0x07, 0x0A):  # U32, DBL
            for source, command in ((CONSTANT, self.constant), (ADD, self.primitive)):
                self.refused(source, command, "data-type",
                             with_constant_type(source.read_bytes(), code))

    def test_other_function_pairs(self):
        for old, new in (("subtract", "add"), ("add", "multiply"), ("add", "add"),
                         ("multiply", "subtract")):
            self.refused(ADD, self.primitive, "function-pair", old=old, new=new)

    def test_libn_block(self):
        self.both("libn-block", lambda raw: renamed_block(raw, b"ICON", b"LIBN"))

    def test_password(self):
        self.both("password", lambda raw: signed(raw, password=hashlib.md5(b"x").digest()))

    def test_non_zero_salt(self):
        self.both("integrity-mismatch", lambda raw: signed(raw, salt=bytes(11) + b"\x01"))

    def test_rule_does_not_reproduce_each_hash(self):
        for at in (16, 47):
            def vary(raw):
                stored = bytearray(block(raw, "BDPW"))
                stored[at] ^= 1
                return with_block(raw, "BDPW", bytes(stored))
            self.both("integrity-mismatch", vary)

    def test_compiled_code_not_separated(self):
        def bit_clear(raw):
            lvsr = bytearray(block(raw, "LVSR"))
            struct.pack_into(">I", lvsr, 8, struct.unpack_from(">I", lvsr, 8)[0] & ~0x400)
            return signed(with_block(raw, "LVSR", bytes(lvsr)))
        self.both("compiled-code-not-separated", bit_clear)
        self.both("compiled-code-not-separated",
                  lambda raw: renamed_block(raw, b"CPC2", b"VICD"))

    def test_file_not_read_whole(self):
        self.both("rsrc-bounds", lambda raw: raw[:-8])
        self.both("container-layout", lambda raw: raw + b"\0\0\0\0")
        self.both("heap-decompression",
                  lambda raw: with_block(raw, "BDHb", block(raw, "BDHb") + b"\0"))
        self.both("heap-decompression",
                  lambda raw: with_block(raw, "FPHb", block(raw, "FPHb")[:-6]))
        self.both("block-count", lambda raw: renamed_block(raw, b"FPHb", b"FPHx"))

        def padded(raw):  # a non-zero byte between two blocks
            _, blocks = rsrcread.parse(raw)
            gap = next(b["offset"] + b["length"] for b in blocks if b["length"] % 4)
            return raw[:gap] + b"\x01" + raw[gap + 1:]
        self.both("container-layout", padded)

    def test_not_a_vi(self):
        other = self.tmp / "constant.ctl"
        other.write_bytes(CONSTANT.read_bytes())
        result, code = self.constant(other)
        self.assertEqual((code, result["reason"]), (3, "unsupported-family"))
        self.assertEqual(other.read_bytes(), CONSTANT.read_bytes())

    def test_link_and_missing_file(self):
        target = self.copy(CONSTANT)
        link = self.tmp / "link.vi"
        link.symlink_to(target)
        result, code = self.constant(link)
        self.assertEqual((code, result["reason"]), (1, "path-not-regular-file"))
        self.assertEqual(target.read_bytes(), CONSTANT.read_bytes())

    def test_usage(self):
        for args in (["set-vi-constant"], ["replace-vi-primitive", "x.vi"],
                     ["set-vi-constant", "x.vi", "--expect-sha256", CONSTANT_SHA, "--uid", "118",
                      "--expect-value", "1", "--new-value", "1.5"]):
            result, code = self.run_cli(args)
            self.assertEqual((code, result["reason"], result["command"]), (1, "usage", args[0]))


class Corpus(Base):
    """`Tooling/PrepareIESource.vi` of actor-framework: I32 constant uid 875 holds 7."""

    @classmethod
    def setUpClass(cls):
        root = os.environ.get("LABVIEW_ENVIRONMENT")
        if not root:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.source = pathlib.Path(root, "actor-framework", "Tooling", "PrepareIESource.vi")

    def test_constant_with_a_data_space_copy_is_refused(self):
        source = self.source
        path = self.copy(source)
        for dry in (True, False):
            result, code = self.constant(path, uid=875, old="7", new="8", dry=dry)
            self.assertEqual((code, result["status"], result["reason"]),
                             (2, "refused", "data-space-copy"), result["message"])
        self.assertEqual(path.read_bytes(), source.read_bytes())

    def test_default_data_holds_the_value_a_second_time(self):
        # bytes only, no TM80 or type table: 7 (uid 875), then 1000 (the next constant, uid 1343)
        data = zlib.decompress(block(self.source.read_bytes(), "DFDS")[4:])
        self.assertEqual(data.count(bytes.fromhex("00000007000003e8")), 1)


class Texts(unittest.TestCase):
    def test_gap_texts_no_longer_deny_a_vi_edit(self):
        gap = family.detect("x.vi", b"RSRC")["gap"]
        self.assertIn("set-vi-constant", gap)
        self.assertIn("replace-vi-primitive", gap)
        self.assertNotIn("no executable semantic edit route", gap)
        self.assertNotIn("No executable semantic route", family.RSRC_READ_GAP)


if __name__ == "__main__":
    unittest.main()
