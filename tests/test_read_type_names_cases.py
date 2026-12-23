import collections
import hashlib
import struct
import unittest
import zlib

import heap_support as hs
import read_support as rs
from lvagent import heapread, heapvalues, rsrcread, typelist

FILES = {
    "A": ("Core/ActorFramework/Actor/Actor Core.vi", "135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c"),
    "M": ("Providers/ActorMessageMaker/Support/Abstract Message Name Dialog.vi",
          "377610a77d0bcbd6ed09dd23651192cf0c2fcd13f9bdfe99ee1cb7f3dfd53180"),
    "N": ("Core/ActorFramework/Actor/Count Actors.vi", "aac561d5d37599302c34778c1f3928ddd86ee6f1ed843a953f948519cde65d27")}
AF = "Actor Framework.lvlib"


def data_of(raw):
    _, blocks = rsrcread.parse(raw)
    return zlib.decompress(heapread.select_block(raw, blocks, "VCTP")[1][4:])


def u2(d, p):
    v = struct.unpack_from(">H", d, p)[0]
    return (v, 2) if v < 0x8000 else (struct.unpack_from(">I", d, p)[0] & 0x7FFFFFFF, 4)


def items(rows):
    return [None if r is None else (r["text"] if r["text"] is not None else bytes.fromhex(r["hex"]).decode("latin1"))
            for r in rows]


def own(data):
    """Second method: every descriptor to None or (kind, typedef, names), names as latin-1 strings."""
    n = struct.unpack_from(">I", data)[0]
    pos, out = 4, []

    def strings(p, count):
        got = []
        for _ in range(count):
            size = p[0]
            assert len(p) > size
            got.append(p[1:1 + size].decode("latin1"))
            p = p[1 + size:]
        return got, p
    for _ in range(n):
        size, f = u2(data, pos)
        code, p = data[pos + f + 1], data[pos + f + 2:pos + size]
        pos += size
        td = None
        try:
            if code == 0xF1:
                count = struct.unpack_from(">I", p, 4)[0]
                assert len(p) >= 12 and count <= 16
                td, p = strings(p[8:], count)
                assert sum(map(len, td)) <= 1024
                s, f = u2(p, 0)
                assert s - 4 == len(p)
                code, p = p[f + 1], p[f + 2:]
            if code in (0x15, 0x16, 0x17):
                out.append(("enum", td, strings(p[2:], struct.unpack_from(">H", p)[0])[0]))
            elif code == 0x70 and p[:2] == b"\x00\x1e":
                assert p[2:4] == b"\0\0"
                block, got = p[5:5 + p[4]], []
                assert block and len(block) == p[4]
                if block[-1]:
                    got = [block.decode("latin1")]
                else:
                    while block[0]:
                        one, block = strings(block, 1)
                        got += one
                    assert got
                out.append(("class", td, got))
            else:
                out.append(None if td is None else ("typedef", td, []))
        except (AssertionError, IndexError, struct.error):
            # a class refnum that does not fit still leaves the name of its typedef (slice 34)
            out.append(None if td is None else ("typedef", td, []))
    return out


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")
        cls.path, cls.parsed, cls.raw = {}, {}, {}
        for k, (p, sha) in FILES.items():
            path = rs.cache_root() / p
            raw = path.read_bytes()
            assert hashlib.sha256(raw).hexdigest() == sha
            cls.path[k], cls.raw[k], cls.parsed[k] = path, raw, typelist.parse_vctp(data_of(raw))

    def graph(self, k):
        code, r = hs.read_graph(self.path[k], "BDHb", None, "--limit", "1000")
        self.assertEqual(code, 0)
        return r["diagram_graph"]

    def test_e1_class_names(self):
        code, r = hs.read_graph(self.path["A"])
        g = r["diagram_graph"]
        t = g["types"]["named_types"]
        self.assertEqual((t["total"], t["truncated"]), (12, False))
        self.assertEqual([r["flat_index"] for r in t["rows"]], [5, 7, 10, 16, 33, 39, 41, 47, 48, 52, 54, 56])
        self.assertEqual([r["flat_index"] for r in t["rows"] if r["kind"] != "class"], [33, 41])
        by = {r["flat_index"]: r for r in t["rows"]}
        self.assertEqual((by[5]["typedef"], by[5]["count"]), (None, 2))
        for f, n in ((5, "Actor"), (10, "Message Priority Queue"), (16, "Message"), (39, "Message Enqueuer")):
            self.assertEqual(items(by[f]["names"]), [AF, n + ".lvclass"])
        src = [(n, t) for n in g["nodes"]["nodes"] for t in n["terminals"] if t["role"] == "source"]
        s43 = [(n["node"], n["uid"], t["slot"], t["uid"], t["flat_index"]) for n, t in src if t["signal"] == 43]
        self.assertEqual(s43, [(0, 120, 3, 152, 5)])
        c = collections.Counter(items(by[t["flat_index"]]["names"])[-1] for _n, t in src
                                if t["flat_index"] in by and by[t["flat_index"]]["kind"] == "class")
        self.assertEqual(c, {"Actor.lvclass": 16, "Message Priority Queue.lvclass": 2, "Message.lvclass": 2,
                             "Message Enqueuer.lvclass": 1})

    def test_e2_enum_constant(self):
        code, r = hs.read_graph(self.path["A"])
        g = r["diagram_graph"]
        node = g["nodes"]["nodes"][11]
        t = [t for t in node["terminals"] if t["slot"] == 2][0]
        self.assertEqual((node["uid"], t["uid"]), (1167, 1781))
        want = {"form": "uint16", "width": 2, "body_width": 2, "value": 6,
                "item": {"length": 19, "text": "Set Actor Core Name"}}
        self.assertEqual(t["const"]["value"], want)
        row = [r for r in g["types"]["named_types"]["rows"] if r["flat_index"] == 41][0]
        self.assertEqual((row["count"], items(row["typedef"]), items(row["names"])), (7, [AF, "Registration Mode.ctl"], [
            "Register Actor", "Get ID", "Get Enqueuer", "Deregister Actor", "Get Update Event", "Get All Actors",
            "Set Actor Core Name"]))
        rows = self.consts("A")
        hit = [r for r in rows if r["type"]["flat_index"] == 41 and r["type"]["reading"]["value"] == 6]
        self.assertEqual(len(hit), 1)
        self.assertEqual((hit[0]["enclosing"][-1]["uid"], hit[0]["type"]["requested"], hit[0]["type"]["reading"]),
                         (1779, 70, want))

    def consts(self, k):
        code, r = hs.read_values(self.path[k], "BDHb", None, "--tag", "OF__ConstValue", "--types")
        self.assertEqual(code, 0)
        return r["heap_values"]["values"]["rows"]

    def test_e3_pane(self):
        code, r = hs.read_pane(self.path["A"])
        p = r["connector_pane"]
        t = p["named_types"]
        self.assertEqual((t["total"], [r["flat_index"] for r in t["rows"]]), (2, [5, 7]))
        self.assertEqual([items(r["names"])[-1] for r in t["rows"]], ["Actor.lvclass"] * 2)
        slots = {s["slot"]: (s["label"], s["flat_index"]) for s in p["slots"]["rows"]}
        self.assertEqual((slots[3], slots[11]), (("Actor out", 5), ("Actor in", 7)))

    def test_e4_enum_items(self):
        t = heapvalues.named_types(self.parsed["M"], [77, 58])
        a, b = t["rows"]
        self.assertEqual((a["flat_index"], b["flat_index"]), (58, 77))
        self.assertEqual((b["kind"], b["typedef"], b["count"], items(b["names"])),
                         ("enum", None, 3, ["Enabled", "Disabled", "Disabled and Grayed Out"]))
        n = items(a["names"])
        self.assertEqual((a["count"], items(a["typedef"]), n[:3], n[-1]),
                         (67, ["lveventtype.ctl"], ["Null", "Timeout", "Annotation Menu Selection"], "Value Change"))
        got = {(r["type"]["flat_index"], r["enclosing"][-1]["uid"], r["type"]["reading"]["value"]):
               r["type"]["reading"]["item"]["text"] for r in self.consts("M") if r["type"]["flat_index"] in (77, 78)}
        self.assertEqual((got[77, 1326, 2], got[78, 1488, 0]), ("Disabled and Grayed Out", "Enabled"))

    def test_e5_no_name(self):
        p = self.parsed["N"]
        self.assertEqual([heapvalues._descriptor(p, i)[2][:2].hex() for i in (12, 14)], ["0001", "0008"])
        t = heapvalues.named_types(p, [12, 14])
        self.assertEqual((t["total"], t["rows"]), (0, []))

    def test_e6_labels(self):
        rows = {n["uid"]: n for n in self.graph("M")["nodes"]["nodes"] if n["class_name"] == "SL__fPTerm"}
        self.assertEqual((rows[617]["label"], rows[475]["label"]), ("Path out", "Start Path"))

    def test_e7_second_method(self):
        for k, p in self.parsed.items():
            mine = own(data_of(self.raw[k]))
            self.assertEqual(len(mine), p.flat_count)
            for i, want in enumerate(mine):
                rows = heapvalues.named_types(p, [i])["rows"]
                if want is None:
                    self.assertEqual(rows, [])
                    continue
                r = rows[0]
                n = items(r["names"])
                self.assertEqual((r["kind"], r["typedef"] and items(r["typedef"]), r["count"]),
                                 (want[0], want[1], len(want[2])))
                self.assertEqual(n, want[2][:len(n)])
                self.assertTrue(r["truncated"] or len(n) == len(want[2]))


if __name__ == "__main__":
    unittest.main()
