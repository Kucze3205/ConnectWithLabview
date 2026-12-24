"""`find-typedef-copies` (reader slice 38): the values of contract C `## Test values`.

C: docs/research/0337-reading-slice38-measurements.md. Expected values come from C and from a parse
written here; never from the output of the command under test. The built trees never skip; the
corpus class skips without `LABVIEW_ENVIRONMENT`. No LabVIEW was run.
"""
import hashlib
import json
import os
import pathlib
import struct
import tempfile
import unittest
import zlib

import heap_support as hs
import rsrc_support as rsrc
import test_read_type_list_cases as tl
from test_find_typedef_users_cli import run_read_only

COMMAND = "find-typedef-copies"
FPDCO, BDCO, TYPEDEF_OBJECT = 18, 19, 100
TD = 283  # OF__typeDesc

T_CTL = ("00000001002800f1000000000000000105542e63746c001a00160003034c6f77034d6964044869676800000000"
         "010000")
SAME = "00000001001600160003034c6f77034d6964044869676800000000010000"
REORDERED = "000000010016001600030448696768034c6f77034d696400000000010000"
PART = "00000001001200160002034c6f77044869676800000000010000"
MIXED = ("00000002002800f1000000000000000105542e63746c001a00160003034c6f77034d69640448696768000000001600"
         "160003034c6f77034d69640448696768000000000200000001")
C_CTL = ("00000003000e4030ffffffff044e616d6500000e4030ffffffff045061746800001c00f100000000000000010543"
         "2e63746c000e005000020000000100010002")
CLUSTER = ("00000003000e4030ffffffff045061746800000e4030ffffffff044e616d6500000a005000020000000100010002")
NAMELESS = "0000000300080030ffffffff00080030ffffffff000a005000020000000100010002"


def obj(kind, *children):
    return hs.node(5, *children, attrs=[(-2, kind)])


def leaf(typeid):
    return hs.leaf(TD, bytes([typeid]))


def built(data, *objects, heap="FPHb"):
    """One file of C's built trees: VCTP, DTHP over the whole top list and one heap."""
    data = bytes.fromhex(data) if isinstance(data, str) else data
    top = top_list(data)[1]
    return rsrc.build([("VCTP", 0, tl.vctp_block(data)), ("DTHP", 0, tl.dthp(len(top), 1)),
                       (heap, 0, hs.payload_of(hs.forest(*objects)))])


def top_list(data):
    """`([(flags, code, payload)], [flat indexes of the top list])`, parsed here."""
    count, pos, descs = struct.unpack_from(">I", data)[0], 4, []
    for _ in range(count):
        size = struct.unpack_from(">H", data, pos)[0]
        descs.append((data[pos + 2], data[pos + 3], data[pos + 4:pos + size]))
        pos += size
    total = struct.unpack_from(">H", data, pos)[0]
    return descs, list(struct.unpack_from(f">{total}H", data, pos + 2))


TREE = {
    "T.ctl": (T_CTL, obj(FPDCO, leaf(1))),
    "same.vi": (SAME, obj(FPDCO, leaf(1))),
    "reordered.vi": (REORDERED, obj(BDCO, leaf(1))),
    "part.vi": (PART, obj(FPDCO, leaf(1))),
    "mixed.vi": (MIXED, obj(FPDCO, obj(TYPEDEF_OBJECT, leaf(2))), obj(BDCO, leaf(2))),
    "linked.vi": (MIXED, obj(FPDCO, obj(TYPEDEF_OBJECT, leaf(2)))),
    "wire.vi": (SAME,),
    "C.ctl": (C_CTL, obj(FPDCO, leaf(1))),
    "cluster.vi": (CLUSTER, obj(FPDCO, leaf(1))),
    "nameless.vi": (NAMELESS, obj(FPDCO, leaf(1))),
}


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


class Built(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        for name, (data, *objects) in TREE.items():
            (self.root / name).write_bytes(built(data, *objects))

    def find(self, definition):
        path = str(self.root / definition)
        code, out = run_read_only(self, [COMMAND, str(self.root), "--definition", path,
                                         "--expect-sha256", sha(path)])
        self.assertEqual(code, 0, out)
        return json.loads(out)["typedef_copies"]

    def rows(self, found):
        return [(r["match"], r["path"], r["flat_index"], r["heap_entry"], r["shared"], r["of"])
                for r in found["rows"]]

    def test_enum_definition(self):
        found = self.find("T.ctl")
        self.assertEqual(self.rows(found), [
            ("same", "mixed.vi", 1, 6, 3, 3), ("same", "same.vi", 0, 1, 3, 3),
            ("reordered", "reordered.vi", 0, 1, 3, 3), ("part", "part.vi", 0, 1, 2, 3)])
        self.assertEqual(found["unplaced"], 2)  # linked.vi, wire.vi
        self.assertEqual(found["uncompared"]["rows"], [
            {"path": "nameless.vi", "place": "type-list", "flat_index": 2, "fields": 2}])
        self.assertEqual(found["undecided"]["total"], 0)

    def test_cluster_definition(self):
        found = self.find("C.ctl")
        self.assertEqual(self.rows(found), [("reordered", "cluster.vi", 2, 1, 2, 2)])
        self.assertEqual(found["unplaced"], 0)
        self.assertEqual([r["path"] for r in found["uncompared"]["rows"]], ["nameless.vi"])

    def test_the_same_copies_by_a_separate_parse(self):
        """Test-side parse of the files on disk: container, VCTP, heap entries, the place rule."""
        def enum_items(payload):
            items, pos = [], 2
            for _ in range(struct.unpack_from(">H", payload)[0]):
                items.append(payload[pos + 1:pos + 1 + payload[pos]])
                pos += 1 + payload[pos]
            return items

        wanted = [b"Low", b"Mid", b"High"]
        expected = set()
        for name in TREE:
            if name == "T.ctl":
                continue
            payloads = {t: p for t, _, p in hs.block_payloads((self.root / name).read_bytes())}
            descs, top = top_list(zlib.decompress(payloads["VCTP"][4:]))
            stack, places = [], {}  # stack: (entry number, class) of the open objects
            for number, entry in enumerate(
                    hs.second_parse(zlib.decompress(payloads["FPHb"][4:]))):
                if entry["scope"] == hs.CLOSE:
                    stack.pop()
                    continue
                if entry["tag"] == TD:
                    classes = {kind for _, kind in stack}
                    if classes & {FPDCO, BDCO} and TYPEDEF_OBJECT not in classes:
                        places.setdefault(top[int.from_bytes(entry["body"], "big") - 1],
                                          stack[-1][0])
                if entry["scope"] == hs.OPEN:
                    stack.append((number, dict(entry["attrs"]).get(-2)))
            for flat, (_flags, code, payload) in enumerate(descs):
                if code != 0x16 or flat not in places:
                    continue
                items = enum_items(payload)
                if len(set(items) & set(wanted)) < 2:
                    continue
                if set(items) == set(wanted):
                    match = "same" if items == wanted else "reordered"
                else:
                    match = "part"
                expected.add((match, name, flat, places[flat]))
        self.assertEqual(len(expected), 4)
        self.assertEqual({row[:4] for row in self.rows(self.find("T.ctl"))}, expected)


AF = "Core/ActorFramework/"
SUPPORT = AF + "tracing/Support/"
PROTECTED = "Protected Actor Handle/"


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = os.environ.get("LABVIEW_ENVIRONMENT")
        if not root:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.root = pathlib.Path(root) / "actor-framework"
        cls.found = {}

    def find(self, definition, digest):
        if definition not in self.found:
            code, out = run_read_only(self, [
                COMMAND, str(self.root), "--definition", str(self.root / definition),
                "--expect-sha256", digest])
            self.assertEqual(code, 0, out)
            found = json.loads(out)["typedef_copies"]
            self.assertEqual((found["uncompared"]["total"], found["undecided"]["total"],
                              found["files_read"], found["bytes_read"]), (0, 0, 480, 7873984))
            self.found[definition] = found
        return self.found[definition]

    def rows(self, found):
        return [(r["match"], r["path"], r["flat_index"], r["heap_entry"], r["level"], r["shared"],
                 r["of"], r["count"]) for r in found["rows"]]

    def test_this_actor(self):
        found = self.find(SUPPORT + "This Actor.ctl",
                          "c4fbf8c20837a5e5d3be6bf889de85b08aecbaf06886e9c679653de7838b6d82")
        self.assertEqual(found["compared_total"], 2)
        self.assertEqual(found["matches"], {"same": 6, "reordered": 0, "holds": 2, "part": 0,
                                            "shares": 1})
        self.assertEqual(found["unplaced"], 20)
        debug = "Core/AFDebug/"
        same = [(debug + "Register Actor Msg/Register Actor Msg.lvclass", 4, None),
                (debug + "Register Actor Msg/Send Register Actor.vi", 9, 198),
                (SUPPORT + "Actor Registry.vi", 6, 3156),
                (SUPPORT + "TDM Registry.vi", 2, 502),
                (SUPPORT + "TDM Registry.vi", 9, 1240),
                (AF + "tracing/Trace Generation/Generate Trace for New Time Delayed Message.vi",
                 6, 85)]
        holds = [(debug + PROTECTED + "Read Details.vi", 5, 83),
                 (AF + "Inspection API/" + PROTECTED + "Read Details.vi", 5, 83)]
        self.assertEqual(self.rows(found), (
            [("same", *row, 1, 2, 2, 2) for row in same]
            + [("holds", *row, 1, 2, 2, 4) for row in holds]
            + [("shares", AF + "Inspection API/" + PROTECTED + "Protected Actor Handle.lvclass",
                19, None, 0, 4, 5, 6)]))
        self.assertEqual((found["rows"][0]["place"], found["rows"][0]["heap"]),
                         ("class-data", None))
        self.assertEqual(found["rows"][1]["heap"], "FPHb")

    def test_no_copies(self):
        for definition, digest, levels, unplaced in (
                ("Providers/MessageMakerProvider/AFPP Shared/Validation Mode.ctl",
                 "d61b3696f00ce33278a17eda007321f2c7612e0d5f77379d047184c525e56b0c", 1, 14),
                (SUPPORT + "Registration Mode.ctl",
                 "e2f35c5fdf8ae6349c935803a38b394931bf89a66257c9097cbf149ed2a73f4e", 1, 11)):
            with self.subTest(definition):
                found = self.find(definition, digest)
                self.assertEqual((found["rows"], found["compared_total"], found["unplaced"]),
                                 ([], levels, unplaced))

    def test_message_priority(self):
        found = self.find(AF + "Message Enqueuer/Message Priority.ctl",
                          "dcde2cfe459fb476e51ed6b39b2bc1bfcdc4592596c70103e7a588a723d4886f")
        self.assertEqual(
            [(r["match"], r["path"], r["flat_index"], r["heap"], r["heap_entry"])
             for r in found["rows"]],
            [("same", AF + "Stop Msg/Send Normal Stop.vi", 29, "BDHb", 334),
             ("holds", AF + "Message Dequeuer/Dequeue Priority.ctl", 6, "FPHb", 83)])
        self.assertEqual(found["unplaced"], 23)


if __name__ == "__main__":
    unittest.main()
