"""`read-heap-values --types` on Cluster (0x50) constants, built files (slice 21: F1-F7 [fix]).

Spec: docs/research/0316-reading-slice21-spec.md `## Tests`. Expected values come from the spec, from the
measurements file (M§Layout) and from test-side `struct` packing of the built descriptors and bodies,
never from the output of the command under test. [fix] tests never skip. No LabVIEW was run.
"""
import json
import pathlib
import re
import struct
import subprocess
import sys
import unittest

import heap_support as hs
import test_read_heap_constants_cli as base
import test_read_heap_strings_cli as strings
import test_read_heap_typedef_cli as typedefs
from lvagent import heapvalues

REPO = hs.REPO
READING_KEYS = ["form", "width", "body_width", "value"]
ELEMENT_KEYS = ["type_code", "type_label", "reading", "reading_reason"]
LABELS = {0x03: "NumInt32", 0x06: "NumUInt16", 0x09: "NumFloat32", 0x0A: "NumFloat64", 0x21: "Boolean",
          0x30: "String", 0x32: "Path", 0x50: "Cluster", 0xF1: "TypeDef"}
# the spec's exact texts (`## Interface`, `types.notes`, `limits`)
NEW_SENTENCE = (" Except for the count, element references and label length of a Cluster descriptor, which are "
                "read, a Cluster constant (type code 0x50, or a TypeDef of one) is read as the parser's byte "
                "rule of its elements in order, with no padding and with the count taken from the descriptor "
                "and the element references and the label length from the nested payload; the label, the "
                "element names and the meaning of the cluster are not claimed, and an element without a rule "
                "leaves the whole cluster unread.")
LAST_NOTE = ("reading is null unless the type code is a fixed-width scalar, a String, a Path, a "
             "Refnum of kind 8 or 30, or a TypeDef whose "
             "inner type is one of these (typedef-layout when the descriptor does not fit) and the body "
             "matches its layout; a Cluster, or a TypeDef whose inner type is a Cluster, is read when every "
             "element is one of these or a Cluster (element-unread when one is not, cluster-layout when the "
             "descriptor does not fit)")
# F4: the returned `reading` of the worst shape is at most this many bytes (`## Cost bound`)
BOUND_INDENT, BOUND_COMPACT = 810_000, 125_000


def label(text):
    """A Pascal label `[u8 L][L bytes]` padded so that `1 + L` is even."""
    out = bytes([len(text)]) + text
    return out + b"\x00" * (len(out) & 1)


def cluster_payload(refs, tail=b""):
    return base.u2p2(len(refs)) + b"".join(base.u2p2(r) for r in refs) + tail


def cluster(refs, text=None, flags=None, tail=None):
    """A Cluster descriptor: count, refs, then a label when `text` is given (flags 0x40)."""
    tail = (b"" if text is None else label(text)) if tail is None else tail
    return base.desc(0x50, 0x40 if flags is None and text is not None else (flags or 0),
                     cluster_payload(refs, tail))


def typedef_cluster(refs, text=None, name=b"T.ctl"):
    """A 0xF1 descriptor whose nested descriptor is a Cluster."""
    tail = b"" if text is None else label(text)
    flags = 0x40 if text is not None else 0
    return typedefs.typedef([name], tail=typedefs.nested(0x50, cluster_payload(refs, tail), flags=flags))


def scalar(form, width, value, body_width=None):
    return {"form": form, "width": width, "body_width": width if body_width is None else body_width,
            "value": value}


def element(code, reading):
    return {"type_code": code, "type_label": LABELS[code], "reading": reading, "reading_reason": None}


def clustered(width, body_width, elements):
    return {"form": "cluster", "width": width, "body_width": body_width,
            "value": {"count": len(elements), "elements": elements}}


def int32(value):
    return element(0x03, scalar("int32", 4, value))


def boolean(value):
    return element(0x21, scalar("boolean", 1, value))


def text_item(raw):
    return {"length": len(raw), "text": raw.decode("ascii")}


def string(raw, body_width=None):
    return element(0x30, scalar("string", len(raw), text_item(raw), 4 + len(raw) if body_width is None
                                else body_width))


class Pool:
    """Descriptors (flat index = position) and the const rows `(flat index, body)` of one built file."""

    def __init__(self):
        self.descs, self.rows = [], []

    def add(self, desc):
        self.descs.append(desc)
        return len(self.descs) - 1

    def row(self, desc, body):
        """Add `desc`, a const row typed by it, and return the position of the row."""
        self.rows.append((self.add(desc), body))
        return len(self.rows) - 1

    def next_index(self):
        return len(self.descs)


class Clusters(typedefs.Typedefs):
    """Built files: a pool of descriptors, one ConstValue row per row of the pool."""

    def build(self, pool, name="cluster.vi"):
        parts = [base.dco(base.td_leaf(bytes([flat + 1])), base.const_leaf(body)) for flat, body in pool.rows]
        data = base.vctp_data(pool.descs, list(range(len(pool.descs))))
        raw = hs.with_heap(self.raw, hs.forest(*parts), "BDHb")
        raw = hs.rebuild(raw, {("VCTP", 0): base.vctp_block(data),
                               ("DTHP", 0): base.dthp(len(pool.descs), 1)})
        return self.write(name, raw)

    def kinds(self, pool, name="cluster.vi"):
        rows = self.rows(self.build(pool, name), "--tag", "OF__ConstValue")
        self.assertEqual(len(rows), len(pool.rows))
        return [r["type"] for r in rows]

    def outcomes(self, pool):
        return [(k["reading"], k["reading_reason"]) for k in self.kinds(pool)]


class ClusterFits(Clusters):
    def test_f1_a_direct_cluster(self):
        """The Do.vi cluster of M§Layout (Boolean, int32, String), then a nested cluster with a typedef element."""
        pool = Pool()
        flat_bool, flat_int, flat_str = pool.add(base.desc(0x21)), pool.add(base.desc(0x03)), \
            pool.add(base.desc(0x30))
        flat_uint = pool.add(base.desc(0x06))
        flat_td = pool.add(typedefs.typedef([b"U.ctl"], inner=0x06))
        text = b"Hello, world!!"
        self.assertEqual(len(text), 14)
        body = b"\x01" + struct.pack(">i", 0x648) + strings.sbody(text)
        self.assertEqual(len(body), 23)
        first = pool.row(cluster([flat_bool, flat_int, flat_str], b"error out"), body)
        inner = pool.next_index()
        pool.add(cluster([flat_int, flat_td, flat_bool]))
        outer = pool.row(cluster([flat_uint, inner, flat_bool], b"outer"),
                         struct.pack(">H", 7) + struct.pack(">i", -2) + struct.pack(">H", 9) + b"\x01" + b"\x00")
        kinds = self.kinds(pool)
        kind = kinds[first]
        self.assertEqual(list(kind), base.TYPE_KEYS + ["reading", "reading_reason"])
        self.assertEqual(kind["type_code"], 0x50)
        self.assertIsNone(kind["reading_reason"])
        self.assertEqual(kind["reading"], clustered(23, 23, [boolean(True), int32(0x648), string(text)]))
        self.assertEqual(list(kind["reading"]), READING_KEYS)
        self.assertEqual(list(kind["reading"]["value"]), ["count", "elements"])
        for item in kind["reading"]["value"]["elements"]:
            self.assertEqual(list(item), ELEMENT_KEYS)
        # the nested cluster and the typedef element (inner uint16): the typedef element keeps type_code 0xF1
        got = kinds[outer]
        self.assertIsNone(got["reading_reason"])
        nested = clustered(7, 7, [int32(-2), element(0xF1, scalar("uint16", 2, 9)), boolean(True)])
        self.assertEqual(got["reading"], clustered(
            10, 10, [element(0x06, scalar("uint16", 2, 7)), element(0x50, nested), boolean(False)]))

    def test_f1_a_typedef_cluster(self):
        """`.../Add Abstract Message Attribute.vi` ref 6 (M§Layout): a 0xF1 whose nested descriptor is a Cluster."""
        pool = Pool()
        first, second = pool.add(base.desc(0x03)), pool.add(base.desc(0x03))
        flat = pool.row(typedef_cluster([first, second], b"position"), struct.pack(">ii", 1, 1))
        kind = self.kinds(pool)[flat]
        self.assertEqual(list(kind), base.TYPE_KEYS + ["typedef", "reading", "reading_reason"])
        self.assertEqual(kind["type_code"], 0xF1)
        self.assertEqual(list(kind["typedef"]), typedefs.TYPEDEF_KEYS)
        self.assertEqual((kind["typedef"]["inner_code"], kind["typedef"]["inner_label"]), (0x50, "Cluster"))
        self.assertEqual(kind["typedef"]["name"], [typedefs.item(b"T.ctl")])
        self.assertIsNone(kind["reading_reason"])
        self.assertEqual(kind["reading"], clustered(8, 8, [int32(1), int32(1)]))


class ZeroForm(Clusters):
    def test_f2_zero_form(self):
        pool = Pool()
        flat_int, flat_bool, flat_str, flat_path, flat_f64 = (
            pool.add(base.desc(c)) for c in (0x03, 0x21, 0x30, 0x32, 0x0A))
        rows = {
            "empty": pool.row(cluster([]), b"\x00"),
            "int_bool": pool.row(cluster([flat_int, flat_bool]), bytes(6)),
            "string": pool.row(cluster([flat_str]), bytes(5)),
            "float": pool.row(cluster([flat_f64]), bytes(9)),
            "path": pool.row(cluster([flat_path]), bytes(13)),
            "last_byte": pool.row(cluster([flat_int, flat_bool]), bytes(5) + b"\x01"),
        }
        got = self.outcomes(pool)
        self.assertEqual(got[rows["empty"]], (clustered(0, 1, []), None))
        self.assertEqual(got[rows["int_bool"]], (clustered(5, 6, [int32(0), boolean(False)]), None))
        zero_string = element(0x30, scalar("string", 0, {"length": 0, "text": ""}, 4))
        self.assertEqual(got[rows["string"]], (clustered(4, 5, [zero_string]), None))
        self.assertEqual(got[rows["float"]],
                         (clustered(8, 9, [element(0x0A, scalar("float64", 8, 0.0))]), None))
        self.assertEqual(got[rows["path"]], (None, "layout-mismatch"))
        self.assertEqual(got[rows["last_byte"]], (None, "layout-mismatch"))


class Reasons(Clusters):
    def test_f3_reasons(self):
        pool = Pool()
        i32, boolean_, string_, path, f32, array, refnum = (
            pool.add(base.desc(c)) for c in (0x03, 0x21, 0x30, 0x32, 0x09, 0x40, 0x70))
        want = []

        def case(desc, body, reading_reason, name):
            want.append((pool.row(desc, body), reading_reason, name))

        # element-unread: an Array element; a Cluster element holding a Refnum
        case(cluster([i32, array]), bytes(8), "element-unread", "array element")
        holder = pool.add(cluster([refnum]))
        case(cluster([i32, holder]), bytes(8), "element-unread", "cluster holding a refnum")
        # cluster-layout
        case(cluster([i32] * 65), bytes(260), "cluster-layout", "count 65")
        case(cluster([pool.next_index()]), bytes(4), "cluster-layout", "ref equal to the own index")
        case(cluster([pool.next_index() + 3]), bytes(4), "cluster-layout", "ref above the own index")
        case(cluster([i32], flags=0x40, tail=b"\x28ab"), bytes(4), "cluster-layout", "label past the payload")
        case(cluster([i32], tail=b"\x00\x00"), bytes(4), "cluster-layout", "payload bytes left without 0x40")
        level = pool.add(cluster([i32]))
        for _ in range(3):
            level = pool.add(cluster([level]))
        case(cluster([level]), bytes(4), "cluster-layout", "5 levels")
        # typedef-layout: a TypeDef element with a short payload
        case(cluster([pool.add(base.desc(0xF1, payload=bytes(8)))]), bytes(4), "typedef-layout", "short typedef")
        # an element's own reason
        case(cluster([boolean_] * 3), b"\x01\x00\x02", "boolean-range", "boolean byte 2")
        case(cluster([f32]), struct.pack(">I", 0x7FC00000), "float-nonfinite", "float32 NaN")
        # layout-mismatch
        case(cluster([i32, i32]), bytes(6), "layout-mismatch", "short body")
        case(cluster([i32]), bytes(4) + b"\x01", "layout-mismatch", "trailing byte")
        case(cluster([string_]), struct.pack(">I", 10) + b"abc", "layout-mismatch", "string past the end")
        case(cluster([path]), strings.pbody([b"a"], total=100), "layout-mismatch", "path past the end")
        # precedence: element-unread before body-too-long, a readable cluster of 4097 B is body-too-long
        case(cluster([i32, array]), bytes(5000), "element-unread", "unread with a 5000 B body")
        case(cluster([string_]), strings.sbody(b"a" * 4093), "body-too-long", "readable cluster of 4097 B")
        # slice 20 values for non-cluster codes
        case(base.desc(0x30), strings.sbody(b"a" * 253), "body-too-long", "257 B string")
        case(base.desc(0x03), bytes(257), "width-mismatch", "257 B int32")
        for code in (0x70, 0x40, 0x53):
            case(base.desc(code), b"\x01\x02", "type-not-scalar", f"code {code:#x}")
        got = self.outcomes(pool)
        for position, reason, name in want:
            self.assertEqual(got[position], (None, reason), name)


class Caps(Clusters):
    @staticmethod
    def leaves(reading):
        """The leaf values of a cluster reading in order, and the nesting levels (row cluster = 1)."""
        values, depth = [], 1
        for item in reading["value"]["elements"]:
            if item["reading"]["form"] == "cluster":
                sub, below = Caps.leaves(item["reading"])
                values += sub
                depth = max(depth, below + 1)
            else:
                values.append(item["reading"]["value"])
        return values, depth

    def test_f4_the_caps_read_and_the_first_value_past_them_refuses(self):
        pool = Pool()
        flag = pool.add(base.desc(0x21))
        text = pool.add(base.desc(0x30))
        # 4 levels, 64 elements in each cluster, 256 element objects in the row (4 x 64)
        level = pool.add(cluster([flag] * 64))
        for _ in range(3):
            level = pool.add(cluster([flag] * 63 + [level]))
        body = bytes(i % 2 for i in range(253))
        deep = pool.row(pool.descs[level], body)
        wide = pool.row(cluster([flag] * 64), bytes(64))
        full = pool.row(cluster([text]), strings.sbody(b"a" * 4092))
        # the first value past each
        over_elements = pool.row(cluster([flag] * 65), bytes(65))
        block = pool.add(cluster([flag] * 64))
        # exactly 257 element objects: 3 x 65, 60 flags, then a Cluster of 1 flag (2 objects)
        over_row = pool.row(cluster([block] * 3 + [flag] * 60 + [pool.add(cluster([flag]))]), bytes(253))
        more_levels = pool.add(cluster([level]))
        over_levels = pool.row(pool.descs[more_levels], body)
        over_body = pool.row(cluster([text]), strings.sbody(b"a" * 4093))
        got = self.outcomes(pool)
        reading, reason = got[deep]
        self.assertIsNone(reason)
        values, depth = self.leaves(reading)
        self.assertEqual((reading["width"], reading["body_width"], reading["value"]["count"]), (253, 253, 64))
        self.assertEqual((depth, values), (4, [bool(b) for b in body]))
        self.assertEqual(got[wide], (clustered(64, 64, [boolean(False)] * 64), None))
        reading, reason = got[full]
        self.assertIsNone(reason)
        self.assertEqual((reading["width"], reading["body_width"]), (4096, 4096))
        self.assertEqual(got[over_elements], (None, "cluster-layout"))
        self.assertEqual(got[over_row], (None, "cluster-layout"))
        self.assertEqual(got[over_levels], (None, "cluster-layout"))
        self.assertEqual(got[over_body], (None, "body-too-long"))
        self.assertEqual((heapvalues.CLUSTER_KEEP, heapvalues.CLUSTER_MAX_DEPTH, heapvalues.CLUSTER_MAX_ELEMENTS,
                          heapvalues.CLUSTER_MAX_ROW, heapvalues.BODY_KEEP), (4096, 4, 64, 256, 256))

    def test_f4_the_worst_shape_is_under_the_bound(self):
        """4 levels, 252 Boolean + 1 Path of 3,832 empty components at level 4 (256 element objects)."""
        pool = Pool()
        flag, path = pool.add(base.desc(0x21)), pool.add(base.desc(0x32))
        level = pool.add(cluster([flag] * 63 + [path]))
        for _ in range(3):
            level = pool.add(cluster([flag] * 63 + [level]))
        body = bytes(252) + strings.pbody([b""] * 3832)
        self.assertEqual(len(body), 4096)
        row = pool.row(pool.descs[level], body)
        reading, reason = self.outcomes(pool)[row]
        self.assertIsNone(reason)
        values, depth = self.leaves(reading)
        self.assertEqual(depth, 4)
        self.assertEqual(len(values), 253)
        self.assertEqual(values[-1]["path_type"], 1)
        self.assertEqual(len(values[-1]["components"]), 3832)
        indented = len(json.dumps(reading, indent=2))
        compact = len(json.dumps(reading, separators=(",", ":")))
        print(f"F4 worst shape (252 Boolean + 1 Path of 3832 components, 256 objects): "
              f"{indented} B indent=2, {compact} B compact")
        self.assertLessEqual(indented, BOUND_INDENT)
        self.assertLessEqual(compact, BOUND_COMPACT)


class NotesAndLimits(Clusters):
    def test_f5_notes_and_limits(self):
        pool = Pool()
        pool.row(cluster([]), b"\x00")
        result = self.read(self.build(pool), "BDHb", "--types")
        notes = result["heap_values"]["types"]["notes"]
        self.assertEqual(len(notes), 6)
        self.assertEqual(notes[-1], LAST_NOTE)
        self.assertEqual(notes[:5], base.NOTES[:5])
        self.assertEqual(notes, base.NOTES)
        self.assertIn(NEW_SENTENCE, result["limits"])
        self.assertIn(NEW_SENTENCE, base.CONST_LIMITS)
        self.assertEqual(result["limits"],
                         hs.VALUES_LIMITS + " " + heapvalues.TYPES_LIMITS + " " + heapvalues.CONST_LIMITS)
        self.assertEqual(heapvalues.CONST_LIMITS, base.CONST_LIMITS)


class Docs(unittest.TestCase):
    HEADING = "## Reading slice 21: cluster constants"

    def test_f6_the_last_section_of_cli_md(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(self.HEADING), 1)
        headings = re.findall(r"^## .*$", text, re.M)
        self.assertEqual(headings[-10], self.HEADING)
        section = text[text.index(self.HEADING):]
        for word in ("cluster", "element-unread", "cluster-layout", "CLUSTER_KEEP", "No LabVIEW"):
            self.assertIn(word, section)


CHILD = r"""
import sys, io, json, contextlib
sys.dont_write_bytecode = True
sys.path.insert(0, "src")
from lvagent import cli
out = io.StringIO()
with contextlib.redirect_stdout(out):
    code = cli.main(["read-heap-values", sys.argv[1], "--heap", "BDHb", "--expect-sha256", sys.argv[2],
                     "--types", "--tag", "OF__ConstValue"])
result = json.loads(out.getvalue())
assert code == 0, result["message"]
rows = result["heap_values"]["values"]["rows"]
assert len(rows) == 1 and rows[0]["type"]["reading"]["form"] == "cluster"
assert not [m for m in sys.modules if m.split(".")[0] == "pylabview"], "pylabview imported"
print("ok")
"""


class NoPylabview(Clusters):
    def test_f7_the_command_imports_no_pylabview(self):
        pool = Pool()
        flat = pool.add(base.desc(0x03))
        pool.row(cluster([flat]), bytes(4))
        path = pathlib.Path(self.build(pool))
        proc = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(path), base.sha(path.read_bytes())],
                              cwd=REPO, capture_output=True, timeout=120)
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, b"ok"), proc.stderr)


if __name__ == "__main__":
    unittest.main()
