"""`read-class-private-data` (reader slice 32: the private data of a class).

Contract C: docs/research/0331-reading-slice32-measurements.md. Expected values come from C's
`## Test values`, from test-side packing of built files and from a test-side parse of one corpus
class, never from the output of the command under test. Built-file tests never skip; the corpus
class skips as a whole without `LABVIEW_ENVIRONMENT`. No LabVIEW was run.
"""
import json
import os
import pathlib
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib

import rsrc_support as rsrc
import test_read_type_list_cases as tl

COMMAND = "read-class-private-data"
PROPERTY = "NI.LVClass.FlattenedPrivateDataCTL"
CLUSTER_LABEL = b"Cluster of class private data"
HEADER = bytes.fromhex("00000002 0005000500 000c00400001ffffffff0000 00010001")
KEYS = ["present", "locator", "text_length", "text_utf8_sha256", "container", "save_versions",
        "vctp", "field_count", "fields", "named_types", "refnum_classes"]
ROW_KEYS = ["depth", "position", "name", "flat_index", "type_code", "type_label", "typedef",
            "dims", "refnum_kind", "child_count", "typedef_name"]
# C `## Test values`, built payloads.
G = ")!#!!!!!!!)!\"1!&!!!-!%!!!@````]!!!!\"!!%!!!!%5F.31Q!!!!!"
G_WRONG_LENGTH = ")!#!!!!!!!)!\"1!&!!!-!%!!!@````]!!!!\"!!%!!!!&5F.31Q!!!!!"


# ---- built files ----

def encode(blob):
    """The inverse of C `## Layout rule` 2-4."""
    out = []
    for i in range(0, len(blob), 3):
        chunk = blob[i:i + 3]
        n = int.from_bytes(chunk + bytes(3 - len(chunk)), "big")
        out += [chr(0x21 + (n >> shift & 63)) for shift in (18, 12, 6, 0)[:len(chunk) + 1]]
    return "".join(out)


def container(inner, header=HEADER, length=None, tail=bytes(4)):
    return (bytes.fromhex("20008000") + header
            + struct.pack(">I", len(inner) if length is None else length) + inner + tail)


def prop(text, name=PROPERTY, kind="Bin"):
    escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<Property Name="{name}" Type="{kind}">{escaped}</Property>'


def lvclass(*properties, attributes=' LVVersion="20008000"'):
    return ("<?xml version='1.0' encoding='UTF-8'?>\n"
            f"<LVClass{attributes}>\n" + "".join(properties) + "\n</LVClass>\n").encode("utf-8")


def lab(text):
    data = bytes([len(text)]) + text
    return data + bytes(len(data) & 1)


def boolean(name):
    return tl.desc(0x21, 0x40, lab(name))


def string(name):
    return tl.desc(0x30, 0x40, b"\xff" * 4 + lab(name))


def cluster(refs, name=CLUSTER_LABEL, flags=0x40):
    return tl.desc(0x50, flags, tl.u2p2(len(refs)) + b"".join(map(tl.u2p2, refs)) + lab(name))


def array(ref, name, dims=1):
    return tl.desc(0x40, 0x40, struct.pack(">H", dims) + b"\xff" * (4 * dims) + tl.u2p2(ref)
                   + lab(name))


def control_refnum(name, class_code):
    return tl.desc(0x70, 0x40, struct.pack(">HHHH", 8, 0, class_code, 0) + lab(name))


def enum_nested(name, items=(b"Low", b"High")):
    body = struct.pack(">H", len(items)) + b"".join(bytes([len(i)]) + i for i in items)
    body += bytes(len(body) & 1) + b"\0" + lab(name)
    return tl.u2p2(len(body) + 8) + bytes([0x40, 0x16]) + body  # S - 4 is the bytes left


def typedef(parts, name, size_error=0):
    head = struct.pack(">II", 0, len(parts)) + b"".join(bytes([len(p)]) + p for p in parts)
    nested = bytearray(enum_nested(name))
    struct.pack_into(">H", nested, 0, len(nested) + 4 + size_error)
    return tl.desc(0xF1, 0, head + bytes(nested))


def inner_file(descs, top=None, count=1, shift=1, data=None, blocks=None):
    """An inner control file; TypeID 1 names the last descriptor by default."""
    if blocks is None:
        if data is None:
            data = tl.vctp_data(descs, [len(descs) - 1] if top is None else top)
        blocks = [("LVSR", 0, rsrc.version_payload(0x20008000)),
                  ("VCTP", 0, tl.vctp_block(data)), ("DTHP", 0, tl.dthp(count, shift))]
    return rsrc.build(blocks, file_type=b"LVCC")


def class_of(descs, **kw):
    return lvclass(prop(encode(container(inner_file(descs, **kw)))))


class Run:
    def write(self, raw, name="Built.lvclass"):
        if not hasattr(self, "dir"):
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            self.dir = pathlib.Path(tmp.name)
        path = self.dir / name
        path.write_bytes(raw)
        return path

    def run_path(self, path, *extra, sha=None, code=0, reason=None):
        sha = sha or rsrc.sha256_bytes(pathlib.Path(path).read_bytes())
        got, out, _ = rsrc.run_checked(
            self, [COMMAND, str(path), "--expect-sha256", sha, *extra], inputs=[path])
        result = json.loads(out)
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        self.assertEqual(list(result)[-1], "private_data")
        self.assertEqual(result["values"], [])
        self.assertEqual(result["command"], COMMAND)
        if reason is None:
            self.assertEqual(result["status"], "read")
            self.assertEqual(list(result["private_data"]), KEYS)
        else:
            self.assertIsNone(result["private_data"])
        return result

    def built(self, raw, *extra, **kw):
        return self.run_path(self.write(raw), *extra, **kw)

    def refused(self, raw, reason, code=2):
        return self.built(raw, code=code, reason=reason)

    def rows(self, descs, *extra, **kw):
        return self.built(class_of(descs, **kw), *extra)["private_data"]["fields"]["rows"]


class Payloads(Run, unittest.TestCase):
    def test_encoder_matches_the_built_payload_of_the_contract(self):
        self.assertEqual(encode(container(b"RSRC" + bytes(0))), G)
        self.assertEqual(len(G), 55)
        self.assertEqual(encode(container(b"RSRC", length=5)), G_WRONG_LENGTH)

    def test_contract_payload_table(self):
        cases = [(G, "rsrc-truncated"),
                 (G[:8] + "a" + G[9:], "private-data-encoding"),
                 (G[:8] + " " + G[9:], "private-data-encoding"),
                 (G[:-1], "private-data-layout"),
                 (G[:-4], "private-data-layout"),
                 (G[:-2], "private-data-encoding"),
                 ("", "private-data-layout"),
                 (G_WRONG_LENGTH, "private-data-layout")]
        for text, reason in cases:
            with self.subTest(text=text):
                self.refused(lvclass(prop(text)), reason)

    def test_non_zero_unused_bits(self):
        for blob, mask in ((b"\0" * 37, 0x0F), (b"\0" * 38, 0x03)):
            text = encode(blob)
            self.assertEqual(len(text) % 4, 2 if mask == 0x0F else 3)
            for bit in (1, mask ^ mask >> 1):
                with self.subTest(mask=mask, bit=bit):
                    self.refused(lvclass(prop(text[:-1] + chr(0x21 + bit))), "private-data-encoding")

    def test_container_layout(self):
        wrong = bytes([HEADER[0] ^ 1]) + HEADER[1:]
        last = HEADER[:-1] + bytes([HEADER[-1] ^ 1])
        for blob in (container(b"")[:-1], container(b"RSRC", header=wrong),
                     container(b"RSRC", header=last), container(b"RSRC", tail=b"\0\0\0\1"),
                     container(b"RSRC", tail=bytes(5)), container(b"RSRC", length=3)):
            with self.subTest(blob=blob.hex()):
                self.refused(lvclass(prop(encode(blob))), "private-data-layout")

    def test_property_checks(self):
        self.refused(lvclass(prop(G), prop(G)), "private-data-ambiguous")
        self.refused(lvclass(prop(G, kind="Str")), "private-data-not-bin")
        limit = 4 * 1024 * 1024
        self.refused(lvclass(prop("!" * (limit + 1))), "private-data-too-large")
        self.refused(lvclass(prop("!" * limit)), "private-data-layout")

    def test_file_checks_in_order(self):
        good = lvclass(prop(G))
        for name in ("a.lvlib", "a.lvproj", "a.txt"):
            self.run_path(self.write(good, name), sha="0" * 64, code=3, reason="unsupported-family")
        self.run_path(self.write(inner_file([cluster([])]), "a.vi"), code=3,
                      reason="unsupported-family")
        self.built(good, sha="0" * 64, code=2, reason="original-hash")
        self.refused(b"<LVClass", "not-well-formed")
        self.refused(lvclass(attributes=""), "unknown-save-version")
        self.refused(good.decode().encode("utf-16"), "encoding-unsupported")

    def test_path_and_size_before_reading(self):
        path = self.write(b"", "Big.lvclass")
        with open(path, "r+b") as f:
            f.truncate(16 * 1024 * 1024 + 1)
        result = self.run_path(path, sha="0" * 64, code=2, reason="file-too-large")
        self.assertEqual((result["size"], result["sha256"]), (16 * 1024 * 1024 + 1, None))
        link = self.dir / "Link.lvclass"
        link.symlink_to(path)
        from lvagent import cli
        import contextlib
        import io
        for target in (link, self.dir, self.dir / "none.lvclass"):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = cli.main([COMMAND, str(target), "--expect-sha256", "0" * 64])
            self.assertEqual((code, json.loads(out.getvalue())["reason"]),
                             (1, "path-not-regular-file"))

    def test_usage_errors_keep_the_result_shape(self):
        path = self.write(lvclass())
        for extra in (["--limit", "0"], ["--limit", "201"], ["--offset", "-1"]):
            result = self.run_path(path, *extra, code=1, reason="usage")
            self.assertEqual(result["status"], "error")

    def test_no_property(self):
        nested = f'<Item Name="m.vi" Type="VI">{prop(G)}</Item>'  # only a child of the root counts
        for properties in (prop("x", name="NI.LVClass.Other"), nested):
            with self.subTest(properties=properties):
                result = self.built(lvclass(properties))
                self.assertEqual(result["private_data"], dict.fromkeys(KEYS) | {"present": False})


class BuiltClasses(Run, unittest.TestCase):
    def test_positive_class(self):
        descs = [boolean(b"ok"), string(b"name"), cluster([0, 1])]
        data = tl.vctp_data(descs, [2])
        inner = inner_file(descs)
        text = encode(container(inner))
        raw = lvclass('<Property Name="first" Type="Str">x</Property>', prop(text))
        result = self.built(raw)
        got = result["private_data"]
        self.assertEqual(result["family"], "lvclass")
        self.assertTrue(got["present"])
        self.assertEqual(got["locator"], "/LVClass/Property[2]/text()")
        self.assertEqual(got["text_length"], len(text))
        self.assertEqual(got["text_utf8_sha256"], rsrc.sha256_bytes(text.encode()))
        self.assertEqual(got["container"], {
            "variant_version": "20008000", "decoded_length": len(inner) + 37, "inner_offset": 33,
            "inner_length": len(inner), "inner_sha256": rsrc.sha256_bytes(inner)})
        self.assertEqual(got["vctp"], {"length": len(data), "sha256": rsrc.sha256_bytes(data),
                                       "flat_count": 3, "typeid": 1, "flat_index": 2})
        self.assertEqual(got["field_count"], 2)
        page = got["fields"]
        self.assertEqual([page[k] for k in ("total", "offset", "limit", "returned", "next_offset")],
                         [2, 0, 200, 2, None])
        self.assertEqual([list(row) for row in page["rows"]], [ROW_KEYS, ROW_KEYS])
        self.assertEqual(page["rows"][0], {
            "depth": 0, "position": 0, "name": {"length": 2, "text": "ok"}, "flat_index": 0,
            "type_code": 0x21, "type_label": "Boolean", "typedef": False, "dims": None,
            "refnum_kind": None, "child_count": None, "typedef_name": None})
        self.assertEqual((page["rows"][1]["name"]["text"], page["rows"][1]["type_code"]),
                         ("name", 0x30))

    def test_paging_keeps_field_count(self):
        descs = [boolean(b"a"), boolean(b"b"), boolean(b"c"), cluster([0, 1, 2])]
        got = self.built(class_of(descs), "--offset", "1", "--limit", "1")["private_data"]
        self.assertEqual(got["field_count"], 3)
        page = got["fields"]
        self.assertEqual([page[k] for k in ("total", "returned", "next_offset")], [3, 1, 2])
        self.assertEqual([r["position"] for r in page["rows"]], [1])

    def test_names_arrays_typedefs_and_refnums(self):
        descs = [boolean(b"a\xff"),                       # 0 non-ASCII name
                 tl.desc(0x21, 0),                        # 1 no label
                 array(1, b"list", dims=2),               # 2
                 typedef([b"L.lvlib", b"T.ctl"], b"mode"),  # 3
                 typedef([b"T.ctl"], b"bad", size_error=1),  # 4 refused typedef
                 control_refnum(b"ref", 1),               # 5
                 cluster([0, 1], name=b"inner"),          # 6
                 cluster([2, 3, 4, 5, 6])]
        got = self.built(class_of(descs))["private_data"]
        rows = got["fields"]["rows"]
        self.assertEqual(got["field_count"], 5)
        self.assertEqual([(r["depth"], r["position"], r["flat_index"]) for r in rows],
                         [(0, 0, 2), (1, 0, 1), (0, 1, 3), (0, 2, 4), (0, 3, 5), (0, 4, 6),
                          (1, 0, 0), (1, 1, 1)])
        self.assertEqual((rows[0]["dims"], rows[0]["child_count"]), (2, 1))
        self.assertIsNone(rows[1]["name"])
        self.assertEqual((rows[2]["typedef"], rows[2]["type_code"], rows[2]["name"]["text"]),
                         (True, 0x16, "mode"))
        self.assertEqual([p["text"] for p in rows[2]["typedef_name"]], ["L.lvlib", "T.ctl"])
        self.assertEqual((rows[3]["typedef"], rows[3]["type_code"], rows[3]["typedef_name"]),
                         (False, 0xF1, None))
        self.assertEqual(rows[4]["refnum_kind"], 8)
        self.assertEqual(rows[5]["child_count"], 2)
        self.assertEqual(rows[6]["name"], {"length": 2, "text": None, "hex": "61ff"})
        self.assertEqual([r["flat_index"] for r in got["named_types"]["rows"]], [3, 4])
        self.assertEqual(got["refnum_classes"]["rows"],
                         [{"flat_index": 5, "class_code": 1, "class_name": "App"}])

    def test_typedef_name_budget_is_per_page(self):
        descs = [typedef([b"p" * 64] * 16, b"e"), cluster([0] * 17)]
        rows = self.rows(descs)
        self.assertEqual([r["typedef_name"] is not None for r in rows], [True] * 16 + [False])
        self.assertTrue(rows[16]["typedef"])
        self.assertEqual(len(self.rows(descs, "--offset", "16")[0]["typedef_name"]), 16)

    def test_cluster_that_lists_itself_stops_at_depth_8(self):
        rows = self.rows([cluster([0])])
        self.assertEqual([r["depth"] for r in rows], list(range(9)))
        self.assertEqual([r["child_count"] for r in rows], [1] * 9)

    def test_row_cap(self):
        got = self.built(class_of([boolean(b"a"), cluster([0] * 2000)]))["private_data"]
        self.assertEqual((got["field_count"], got["fields"]["total"], got["fields"]["returned"],
                          got["fields"]["next_offset"]), (2000, 2000, 200, 200))
        self.refused(class_of([boolean(b"a"), cluster([0] * 2001)]), "private-data-too-many-rows")
        self.refused(class_of([cluster([0, 0, 0])]), "private-data-too-many-rows")

    def test_cluster_missing(self):
        good = [boolean(b"a"), cluster([0])]
        for descs, kw in (([boolean(b"a"), cluster([0], name=b"other")], {}),
                          ([boolean(b"a"), cluster([0], flags=0)], {}),
                          ([boolean(CLUSTER_LABEL)], {}),
                          (good, {"count": 0}),
                          (good, {"shift": 5})):
            with self.subTest(kw=kw, descs=descs):
                self.refused(class_of(descs, **kw), "private-data-cluster-missing")

    def test_malformed_inner_types(self):
        short_cluster = tl.desc(0x50, 0, tl.u2p2(3) + tl.u2p2(0))
        short_array = tl.desc(0x40, 0, struct.pack(">H", 4))
        for name, descs in (("child outside", [boolean(b"a"), cluster([0, 9])]),
                            ("short cluster", [short_cluster, cluster([0])]),
                            ("short array", [short_array, cluster([0])]),
                            ("array element outside", [array(7, b"a"), cluster([0])])):
            with self.subTest(name):
                self.refused(class_of(descs), "type-list-malformed")
        short = struct.pack(">I", 9) + bytes(4)  # nine descriptors in eight bytes
        self.refused(class_of([], data=short), "type-list-malformed")

    def test_inner_file_refusals(self):
        for blocks, reason in (([("DTHP", 0, tl.dthp(1, 1))], "heap-block-missing"),
                               ([("VCTP", 0, bytes(12)), ("DTHP", 0, tl.dthp(1, 1))],
                                "heap-decompression")):
            raw = lvclass(prop(encode(container(inner_file([], blocks=blocks)))))
            self.refused(raw, reason)


# ---- corpus ----

# C `## Test values`: path, file sha256, property index, text_length, text_utf8_sha256,
# inner_length, inner_sha256, cluster flat_index, flat_count, field_count, total.
CASES = {
    "A": ("Providers/MessageMakerProvider/_Message Maker/_Maker Classes/Message Scripter/"
          "Message Scripter.lvclass",
          "b879e387d8008948959549ef65125e7b9e2681b9693f4e9bf1173e29df219cec", 11, 12286,
          "21cfd8b7d5d91c12c2ad7639af902afaf71536286e14fec69958927c25dd7b5b", 9177,
          "09348b0cde04750688fc40da3242b8144dab72f75acab66211ac33e984223a00", 21, 24, 13, 15),
    "B": ("Providers/AddActor/Classes/Actor Store/Actor Store.lvclass",
          "ad3f32adf2f3ce387421cb99ccda8e631438a617ce50c50cbb62b04b18e8756d", 8, 5991,
          "73a982d489a25ad9da838b8c01a922f6f31afca5abb3444f916d92235fc60471", 4456,
          "d5f8dd4412d6b81f3cab4d5b6d9cd1b5246c6a569bdad25a5e39ff06e70b2449", 6, 7, 0, 0),
    "D": ("Core/ActorFramework/Self-Addressed Msg/Self-Addressed Msg.lvclass",
          "713f16a08b4ca825963f662316069ad8eeff87012cb6284260895f5884155dbf", 11, 20619,
          "021a57332e30bf839f97ce638f84db7422e3142987ebd2b63f08e38dc7682bbb", 15427,
          "db30daee07e4b59135433c63544f5a0ea56f328cdff0f9fa10f5db5b0ef3cf25", 26, 29, 3, 3),
    "E": ("Core/ActorFramework/Actor/Actor.lvclass",
          "65e9c455596c6d028bf0f9320fd2416b4e0fadad27af17f3520e584e4ab5ec0e", 15, 16276,
          "77670452a45281bf0f9704030ba799e42df73b07bf1ecf30e317702a4b61ae9d", 12170,
          "da62c753ad2a2f03108cb91382cbd56e93e06cbab556b7d03edf9e968cd64471", 18, 27, 3, 4),
    "F": ("Core/ActorFramework/Message Priority Queue/Message Priority Queue.lvclass",
          "b1461a85587554284a3224eec5baf8e76a8f5799fe4eadc32cd2ab275e349a3b", 13, 15158,
          "3e4286245dc0a1413a9ecaf27040625161d90d54ecbf8748097dd9d04f96e9ef", 11331,
          "bc8ef9ace4479d4eb017d0905a0f90a3585e3f4cd277bce275317375b01cb98f", 36, 40, 1, 10),
}
NO_PROPERTY = ("Core/ActorFramework/Inspection API/AF Trace Format/AF Trace Format.lvclass",
               "437ccac0bb302fea25fcb7881af3cb1ed845f1e1569941ff99f482e72d857d16")
# depth, position, name, type code, flat index
ROWS = {
    "A": [(0, 0, "AppInst", 0x70, 0), (0, 1, "Local AppInst", 0x21, 1),
          (0, 2, "Method Path", 0x32, 2), (0, 3, "Class Name", 0x30, 3),
          (0, 4, "Destination Path", 0x32, 4), (0, 5, "Class Path", 0x32, 5),
          (0, 6, "Target Actor path", 0x32, 6), (0, 7, "Controls[]", 0x40, 8),
          (1, 0, None, 0x70, 7), (0, 8, "Wiring Rules", 0x40, 10), (1, 0, "Wire Rule", 0x16, 9),
          (0, 9, "Send Builder", 0x70, 11), (0, 10, "Prototyper", 0x70, 12),
          (0, 11, "Message Icon", 0x70, 13), (0, 12, "Target", 0x70, 14)],
    "B": [],
    "D": [(0, 0, "Message", 0x70, 1), (0, 1, "Destination", 0x70, 2),
          (0, 2, "Message Priority", 0x16, 0)],
    "E": [(0, 0, "Self-To-Caller Enqueuer", 0x70, 0), (0, 1, "Send-To-Self Enqueuer", 0x70, 1),
          (0, 2, "Nested Actors", 0x40, 3), (1, 0, "Nested Actor Enqueuer", 0x70, 2)],
    "F": [(0, 0, "priority queue", 0x70, 8), (1, 0, "Priority Queue Internals", 0x50, 7),
          (2, 0, "# Waiting", 0x07, 0), (2, 1, "Buffers", 0x40, 3), (3, 0, "queue", 0x70, 2),
          (4, 0, "Message", 0x70, 1), (2, 2, "Wait Msg", 0x70, 4), (3, 0, "Message", 0x70, 1),
          (2, 3, "Wait Prior", 0x70, 6), (3, 0, "priority", 0x03, 5)],
}
PRIORITY_TYPEDEF = ["Actor Framework.lvlib", "Message Enqueuer.lvclass", "Message Priority.ctl"]


def names_of(table):
    return {row["flat_index"]: [n["text"] for n in row["names"]] for row in table["rows"]}


class Corpus(Run, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = os.environ.get("LABVIEW_ENVIRONMENT")
        if not root:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.root = pathlib.Path(root) / "actor-framework"

    def case(self, key):
        (path, sha, n, length, text_sha, inner_length, inner_sha, flat, count, fields,
         total) = CASES[key]
        got = self.run_path(self.root / path, sha=sha)["private_data"]
        self.assertEqual(got["locator"], f"/LVClass/Property[{n}]/text()")
        self.assertEqual((got["text_length"], got["text_utf8_sha256"]), (length, text_sha))
        self.assertEqual(got["container"], {
            "variant_version": "20008000", "decoded_length": inner_length + 37,
            "inner_offset": 33, "inner_length": inner_length, "inner_sha256": inner_sha})
        self.assertEqual((got["vctp"]["typeid"], got["vctp"]["flat_index"],
                          got["vctp"]["flat_count"]), (1, flat, count))
        self.assertEqual((got["field_count"], got["fields"]["total"]), (fields, total))
        self.assertEqual([(r["depth"], r["position"], r["name"] and r["name"]["text"],
                           r["type_code"], r["flat_index"]) for r in got["fields"]["rows"]],
                         ROWS[key])
        return got, got["fields"]["rows"]

    def test_a_most_fields(self):
        got, rows = self.case("A")
        self.assertEqual({r["flat_index"]: r["refnum_kind"] for r in rows if r["type_code"] == 0x70},
                         {0: 8, 7: 8, 11: 30, 12: 30, 13: 30, 14: 8})
        self.assertEqual((rows[7]["dims"], rows[9]["dims"]), (1, 1))
        named = names_of(got["named_types"])
        self.assertEqual(named[9], ["Invalid Wire Rule", "Required", "Recommended", "Optional",
                                    "Dynamic Dispatch"])
        self.assertEqual(named[11], ["Message Maker.lvlib", "Send Builder.lvclass"])
        self.assertEqual(named[12], ["Message Maker.lvlib", "Prototyper.lvclass"])
        self.assertEqual(named[13], ["Icon.lvclass"])
        self.assertEqual([(r["flat_index"], r["class_code"], r["class_name"])
                          for r in got["refnum_classes"]["rows"]],
                         [(0, 1, "App"), (7, 6, "Ctl"), (14, 95, "TargetItem")])

    def test_b_zero_fields(self):
        got, _ = self.case("B")
        self.assertTrue(got["present"])

    def test_c_no_property(self):
        got = self.run_path(self.root / NO_PROPERTY[0], sha=NO_PROPERTY[1])["private_data"]
        self.assertEqual(got, dict.fromkeys(KEYS) | {"present": False})

    def test_d_typedef(self):
        got, rows = self.case("D")
        self.assertEqual([rows[0]["refnum_kind"], rows[1]["refnum_kind"]], [30, 30])
        self.assertTrue(rows[2]["typedef"])
        self.assertEqual([p["text"] for p in rows[2]["typedef_name"]], PRIORITY_TYPEDEF)
        named = names_of(got["named_types"])
        self.assertEqual(named[0], ["Low", "Normal", "High"])
        self.assertEqual(named[1], ["Actor Framework.lvlib", "Message.lvclass"])
        self.assertEqual(named[2], ["Actor Framework.lvlib", "Message Enqueuer.lvclass"])

    def test_e_array_of_class(self):
        _, rows = self.case("E")
        self.assertEqual((rows[2]["dims"], rows[2]["child_count"]), (1, 1))
        self.assertEqual([rows[i]["refnum_kind"] for i in (0, 1, 3)], [30, 30, 30])

    def test_f_unnamed_refnum_kind(self):
        got, rows = self.case("F")
        self.assertEqual(rows[0]["refnum_kind"], 32)
        self.assertEqual(got["refnum_classes"]["rows"], [])

    def test_d_against_a_separate_parse(self):
        """Every step redone here: XML, text to bytes, container, RSRC, VCTP, DTHP, labels."""
        path = self.root / CASES["D"][0]
        element = next(p for p in ET.fromstring(path.read_bytes()).findall("Property")
                       if p.get("Name") == PROPERTY)
        bits = "".join(format(ord(c) - 0x21, "06b") for c in element.text)
        blob = int(bits[:len(bits) // 8 * 8], 2).to_bytes(len(bits) // 8, "big")
        length = struct.unpack(">I", blob[29:33])[0]
        inner = blob[33:33 + length]
        self.assertEqual((blob[4:29], blob[33 + length:]), (HEADER, bytes(4)))
        _, blocks = rsrc.parse_blocks(inner)
        payload = {t: inner[at:at + n] for t, _, at, n in blocks}
        data = zlib.decompress(payload["VCTP"][4:])

        def number(buf, pos):
            value = struct.unpack_from(">H", buf, pos)[0]
            if value < 0x8000:
                return value, pos + 2
            return struct.unpack_from(">I", buf, pos)[0] & 0x7FFFFFFF, pos + 4

        descs, pos = [], 4
        for _ in range(struct.unpack_from(">I", data)[0]):
            size, after = number(data, pos)
            descs.append((data[after + 1], data[after + 2:pos + size]))
            pos += size
        total, pos = number(data, pos)
        top = []
        for _ in range(total):
            value, pos = number(data, pos)
            top.append(value)
        _, after = number(payload["DTHP"], 0)
        shift, _ = number(payload["DTHP"], after)
        root = top[shift - 1]

        def text_at(buf, at):
            return buf[at + 1:at + 1 + buf[at]].decode("ascii")

        def members(buf):
            count, at = number(buf, 0)
            refs = []
            for _ in range(count):
                ref, at = number(buf, at)
                refs.append(ref)
            return refs, at

        def field(ref):
            code, body = descs[ref]
            if code == 0xF1:  # skip the name parts, then the nested descriptor header
                at = 8
                for _ in range(struct.unpack_from(">I", body, 4)[0]):
                    at += 1 + body[at]
                _, at = number(body, at)
                code, body = body[at + 1], body[at + 2:]
            if code == 0x16:
                at = 2
                for _ in range(struct.unpack_from(">H", body)[0]):
                    at += 1 + body[at]
                return text_at(body, at + (at & 1) + 1), code, ref
            self.assertEqual((code, body[:2]), (0x70, b"\x00\x1e"))
            return text_at(body, 4 + 1 + body[4] + ((1 + body[4]) & 1)), code, ref

        refs, at = members(descs[root][1])
        self.assertEqual((descs[root][0], text_at(descs[root][1], at)),
                         (0x50, CLUSTER_LABEL.decode()))
        expected = [field(ref) for ref in refs]
        self.assertEqual(expected, [(row[2], row[3], row[4]) for row in ROWS["D"]])
        got = self.run_path(path)["private_data"]
        self.assertEqual(got["container"]["inner_sha256"], rsrc.sha256_bytes(inner))
        self.assertEqual(got["vctp"]["sha256"], rsrc.sha256_bytes(data))
        self.assertEqual(got["vctp"]["flat_index"], root)
        self.assertEqual([(r["name"]["text"], r["type_code"], r["flat_index"])
                          for r in got["fields"]["rows"]], expected)


if __name__ == "__main__":
    unittest.main()
