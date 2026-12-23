import copy
import json
import re
import struct
import unittest

import heap_support as hs
import test_read_connector_pane_cli as cp
import test_read_diagram_graph_cli as dg
import test_read_heap_constants_cli as base
import test_read_heap_typedef_cli as tdc

TYPES_LIMITS = (
    "With --types a type is the parser's join rule (DTHP count and index shift, then the top list) checked "
    "against the file; the label is pylabview's TD_FULL_TYPE name and not a LabVIEW type name. The node a row "
    "types (its parent) and the meaning of a TypeID are not claimed. Descriptor flags are not decoded, and of "
    "descriptor payloads only what named_types, item, "
    "refnum_classes (the class code of a control refnum) and the sentences on constants below state is read. "
    "named_types gives the item names of an enum, the class name of a class refnum and the name parts of "
    "every TypeDef, and item gives the item of an enum constant: the parser's byte rule on stored "
    "bytes, not LabVIEW's meaning; no class, library or file is claimed to exist.")
NOTE = "flags are not decoded; a descriptor payload is read only for typedef, named_types, item, reading and the class code of refnum_classes"
LABEL_RULE = ("stored text, ASCII as a string, otherwise hex; the first 256 bytes; of a front panel terminal the "
              "first SL__label with OF__partID 16 in the OF__partsList of the DCO's OF__ddo, null without one"
              "; of a terminal the label stored in the VCTP type descriptor of its flat_index (the nested one of a typedef), the first 128 bytes, at an offset computed from the type code: for a constant it matched the heap name label in the corpus, for a subVI terminal it normally, not always, equals the callee's terminal name")
PANE_RULE = ("per flat_index of the page the stored item names of an enum or name parts of a class refnum, and "
             "the name parts of every TypeDef (typedef_reason says why one is missing); a byte rule, not LabVIEW's meaning; no class, library or "
             "file is claimed to exist")

ROW = ["flat_index", "kind", "typedef", "typedef_reason", "count", "names", "truncated"]


def pstr(s): return bytes([len(s)]) + s
def label(s=b"e"): return pstr(s) + bytes((1 + len(s)) & 1)
def enum_payload(items, count=None):
    block = b"".join(map(pstr, items))
    return struct.pack(">H", len(items) if count is None else count) + block + bytes(len(block) & 1) + b"\x00" + label()
def class_payload(block):   # block: e.g. pstr(lib) + pstr(cls) + b"\x00"
    return b"\x00\x1e\x00\x00" + pstr(block) + bytes((1 + len(block)) & 1) + label()
def enum(items, code=0x16):   # base.desc needs wide=True from 0x8000 bytes
    p = enum_payload(items)
    return base.desc(code, 0x40, p, len(p) + 4 >= 0x8000)
def klass(*parts): return base.desc(0x70, 0x40, class_payload(b"".join(map(pstr, parts)) + b"\x00"))
def tenum(parts, items): return tdc.typedef(parts, tail=tdc.nested(0x16, enum_payload(items)))


def ti(s):
    return {"length": len(s), "text": s.decode()}


class Fix(tdc.Typedefs):
    def full(self, cases):
        result = self.read(self.built_cases(cases), "BDHb", "--types", "--tag", "OF__ConstValue")
        types = result["heap_values"]["types"]
        rows = [r["type"] for r in result["heap_values"]["values"]["rows"]]
        return result, types["named_types"], rows

    def test_f1_item(self):
        e = enum([b"A", b"Bb"])
        te = tenum([b"L.lvlib", b"E.ctl"], [b"A", b"Bb"])
        _r, table, rows = self.full([(e, b"\x00\x01"), (e, b"\x00\x05"), (e, b"\x02"), (te, bytes(2)),
                                     (enum([b"A\xe9"]), bytes(2))])
        self.assertEqual(rows[0]["reading"]["item"], ti(b"Bb"))
        self.assertEqual(list(rows[0]["reading"]), ["form", "width", "body_width", "value", "item"])
        self.assertIsNone(rows[1]["reading"]["item"])
        self.assertEqual((rows[2]["reading"], rows[2]["reading_reason"]), (None, "width-mismatch"))
        self.assertEqual(rows[3]["reading"]["item"], ti(b"A"))
        self.assertEqual(table["rows"][3]["typedef"], [ti(b"L.lvlib"), ti(b"E.ctl")])
        self.assertEqual(rows[4]["reading"]["item"], {"length": 2, "text": None, "hex": "41e9"})

    def test_f2_table(self):
        ds = [klass(b"L.lvlib", b"C.lvclass"), enum([b"A"], 0x15), tenum([b"E.ctl"], [b"B"]), base.desc(0x03),
              base.desc(0x70, 0, b"\x00\x08" + bytes(6)), base.desc(0x70, 0, b"\x00\x01")]
        _r, table, _ = self.full([(d, bytes(2)) for d in ds])
        self.assertEqual((table["total"], table["truncated"]), (3, False))
        self.assertEqual(table["rows"], [
            dict(zip(ROW, (0, "class", None, None, 2, [ti(b"L.lvlib"), ti(b"C.lvclass")], False))),
            dict(zip(ROW, (1, "enum", None, None, 1, [ti(b"A")], False))),
            dict(zip(ROW, (2, "enum", [ti(b"E.ctl")], None, 1, [ti(b"B")], False)))])
        for r in table["rows"]:
            self.assertEqual(list(r), ROW)

    def test_f3_layout(self):
        def c(p): return base.desc(0x70, 0, p)
        bad = [base.desc(0x16), base.desc(0x16, 0, enum_payload([b"A"], count=9)[:4]), c(b"\x00\x1e\x00\x00\x00"),
               c(class_payload(b"\x05ab\x00")), c(class_payload(b"\x01\x00")), c(class_payload(b"\x00")),
               c(b"\x00\x1e\x00\x01" + class_payload(b"\x01a\x00")[4:])]
        good = [c(class_payload(b"name")), enum([])]
        _r, table, rows = self.full([(d, bytes(2)) for d in bad + good])
        self.assertEqual([r["flat_index"] for r in table["rows"]], [7, 8])
        self.assertEqual(table["rows"][0]["names"], [ti(b"name")])
        self.assertEqual(table["rows"][1]["count"], 0)
        for r in rows[:7]:
            self.assertNotIn("item", r["reading"] or {})
        self.assertIn("item", rows[8]["reading"])
        self.assertIsNone(rows[8]["reading"]["item"])

    def test_f4_caps(self):
        _r, table, rows = self.full([(enum([b"x"] * 129), b"\x00\x80")])
        r = table["rows"][0]
        self.assertEqual((r["count"], len(r["names"]), r["truncated"], table["truncated"]), (129, 128, True, True))
        self.assertEqual(rows[0]["reading"]["item"], ti(b"x"))
        _r, table, _ = self.full([(enum([b"x"] * 128), bytes(2))] * 9)
        self.assertEqual([len(r["names"]) for r in table["rows"]], [128] * 8 + [0])
        self.assertEqual((table["rows"][8]["count"], table["rows"][8]["truncated"]), (128, True))
        _r, table, _ = self.full([(enum([b"x" * 255] * 128), bytes(2))] * 2
                                 + [(tenum([b"T" * 200], [b"A"]), bytes(2))])
        self.assertEqual([len(r["names"]) for r in table["rows"]], [64, 0, 1])
        r = table["rows"][2]
        self.assertEqual((r["typedef"], r["names"], r["truncated"]), (None, [ti(b"A")], True))
        _r, table, _ = self.full([(enum([b"A"]), bytes(2))] * 65)
        self.assertEqual((table["total"], len(table["rows"]), table["truncated"]), (65, 64, True))

    def test_f5_pane(self):
        h = cp.fp(cp.pane(cp.elem(21)), cp.fpdco(21, 1))
        raw = hs.with_heap(hs.fixture(hs.ADD).read_bytes(), h, "FPHb")
        data = cp.vctp_data([klass(b"C.lvclass")], [0])
        raw = hs.rebuild(raw, {("VCTP", 0): cp.vctp_block(data), ("DTHP", 0): cp.dthp(1, 1)})
        code, result = hs.read_pane(self.write("synthetic.vi", raw), None)
        found = result["connector_pane"]
        self.assertEqual(code, 0)
        self.assertEqual(list(found), cp.PANE_KEYS)
        self.assertEqual(list(found)[-1], "named_types")
        self.assertEqual((found["named_types"]["rows"][0]["flat_index"], found["slots"]["rows"][0]["flat_index"]),
                         (0, 0))

    def test_f6_graph(self):
        raw = dg.built(dg.s_bd(), dg.s_fp())
        data = dg.vctp_data([klass(b"C.lvclass"), enum([b"A", b"B"])], [0, 1])
        raw = hs.rebuild(raw, {("VCTP", 0): dg.vctp_block(data)})
        code, result = hs.graph_of_bytes(self, raw)
        self.assertEqual(code, 0)
        g = result["diagram_graph"]
        rows = g["types"]["named_types"]["rows"]
        want = sorted({t["flat_index"] for n in g["nodes"]["nodes"] for t in n["terminals"]} - {None})
        self.assertEqual([r["flat_index"] for r in rows], want)
        self.assertEqual([r["kind"] for r in rows], ["class", "enum"])
        self.assertEqual(list(g["types"])[-2:], ["named_types", "refnum_classes"])

    def test_f7_label(self):
        A = dg.obj(10, 74, dg.s8(192, 1), dg.rec(b"caption"))
        B = dg.obj(10, 73, dg.s8(192, 16), dg.rec(b"x in"))
        for kids, want in (((A, B), "x in"), ((A,), None)):
            ddo = dg.obj(80, 72, dg.lst(194, *kids), tag=52)
            fp = hs.forest(dg.obj(18, 71, dg.s8(283, 2), ddo))
            _code, result = hs.graph_of_bytes(self, dg.built(dg.s_bd(), fp))
            row = [n for n in result["diagram_graph"]["nodes"]["nodes"] if n["class_name"] == "SL__fPTerm"]
            self.assertEqual([r["label"] for r in row], [want])

    def delta(self, cases):
        result, table, _ = self.full(cases)
        stripped = copy.deepcopy(result)
        stripped["heap_values"]["types"]["named_types"]["rows"] = []
        d = len(json.dumps(result, indent=2)) - len(json.dumps(stripped, indent=2))
        return d, table

    def test_f8_worst_page(self):
        d, table = self.delta([(tenum([b"\xe9"], [b"\x01" * 241] + [b"\xe9"] * 14), b"\x00\x00")] * 64)
        # slice 26 bound, plus the slice 34 key on each of the 64 rows
        self.assertLessEqual(d, 228165 + 64 * len('            "typedef_reason": null,\n'))
        self.assertEqual((len(table["rows"]), any(r["truncated"] for r in table["rows"])), (64, False))
        self.assertEqual(sum(len(r["typedef"]) + len(r["names"]) for r in table["rows"]), 1024)
        self.assertEqual(sum(i["length"] for r in table["rows"] for i in r["typedef"] + r["names"]), 16384)

    def test_f9_texts_docs(self):
        text = (hs.REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## .*$", text, re.M).count("## Reading slice 26: type names"), 1)
        result, _, _ = self.full([(enum([b"A"]), bytes(2))])
        limits = result["limits"]
        self.assertIn(TYPES_LIMITS, limits)
        self.assertIn("its reading is the byte rule of the inner type; the typedef flag is not decoded.", limits)
        self.assertIn("and the class name that named_types gives, a Refnum", limits)
        notes = result["heap_values"]["types"]["notes"]
        self.assertEqual(notes[2], NOTE)
        _code, found = hs.graph_of_bytes(self, dg.built(dg.s_bd(), dg.s_fp()))
        self.assertEqual(found["diagram_graph"]["rule"]["label"], LABEL_RULE)
        self.assertEqual(found["diagram_graph"]["types"]["notes"][2], NOTE)
        raw = cp.built(cp.fp(cp.pane(cp.elem(21)), cp.fpdco(21, 1)))
        _code, pane = hs.read_pane(self.write("pane.vi", raw), None)
        rule = pane["connector_pane"]["rule"]
        self.assertEqual((list(rule)[-1], rule["named_types"]), ("named_types", PANE_RULE))


if __name__ == "__main__":
    unittest.main()
