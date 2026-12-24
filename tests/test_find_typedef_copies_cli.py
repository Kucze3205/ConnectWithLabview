"""`find-typedef-copies` (reader slice 38): arguments, refusals, paging, key order, omissions.

Contract C: docs/research/0337-reading-slice38-measurements.md `## Choice`. Files are built here;
these tests never skip. No LabVIEW was run.
"""
import json
import os
import pathlib
import struct
import tempfile
import unittest
from unittest import mock

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
import test_read_type_list_cases as tl
from test_find_typedef_copies_cases import (BDCO, COMMAND, FPDCO, SAME, T_CTL, built, leaf, obj,
                                            sha)
from test_find_typedef_users_cli import run_read_only
from test_read_class_private_data_cli import container, encode, lvclass, prop

from lvagent import typedefcopies

ENVELOPE = ["definition", "compared_total", "compared", "files_read", "bytes_read", "skipped",
            "matches", "unplaced", "total_rows", "offset", "limit", "returned", "next_offset",
            "rows", "uncompared", "undecided"]
ROW_KEYS = ["path", "sha256", "place", "match", "level", "shared", "of", "count", "types_differ",
            "names", "label", "flat_index", "heap", "heap_entry"]
BOOL, INT = 0x21, 0x03


def pstr(raw):
    return bytes([len(raw)]) + raw


def padded(raw):
    data = pstr(raw)
    return data + bytes(len(data) & 1)


def enum(*items):
    body = struct.pack(">H", len(items)) + b"".join(map(pstr, items))
    return tl.desc(0x16, 0, body + bytes(len(body) & 1) + bytes(2))


def scalar(name, code=BOOL):
    return tl.desc(code, 0x40, (b"\0" if code == INT else b"") + padded(name))  # a number: 1 byte


def cluster(*children, label=None):
    body = tl.u2p2(len(children)) + b"".join(map(tl.u2p2, children))
    return tl.desc(0x50, 0x40 if label is not None else 0,
                   body + (b"" if label is None else padded(label)))


def typedef(name, inner):
    """A TypeDef descriptor around the descriptor bytes `inner`, whose stored size then counts 4
    bytes over itself."""
    nested = struct.pack(">H", len(inner) + 4) + inner[2:]
    return tl.desc(0xF1, 0, struct.pack(">II", 0, 1) + pstr(name) + nested)


def vctp(*descs):
    return tl.vctp_data(list(descs), list(range(len(descs))))


def placed(*descs, **kwargs):
    """A file whose last descriptor is a panel control."""
    return built(vctp(*descs), obj(FPDCO, leaf(len(descs))), **kwargs)


class Tree(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.top = pathlib.Path(temp.name)
        self.root = self.top / "tree"
        self.root.mkdir()

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return str(path)

    def run_command(self, definition, *more, folder=None, digest=None):
        argv = [COMMAND, folder or str(self.root), "--definition", definition,
                "--expect-sha256", digest or sha(definition), *more]
        code, out = run_read_only(self, argv)
        return code, json.loads(out)

    def find(self, definition, *more):
        code, result = self.run_command(definition, *more)
        self.assertEqual((code, result["status"]), (0, "read"), result)
        return result["typedef_copies"]

    def refused(self, definition, reason, code=2, **kwargs):
        got, result = self.run_command(definition, **kwargs)
        self.assertEqual((got, result["reason"], result["typedef_copies"]), (code, reason, None),
                         result)
        self.assertEqual(result["status"], "error" if code == 1 else "refused")


class Result(Tree):
    def test_offered_and_key_order(self):
        self.assertIn(COMMAND, rs.offered_commands())
        definition = self.put("T.ctl", built(T_CTL))
        self.put("same.vi", built(SAME, obj(FPDCO, leaf(1))))
        code, result = self.run_command(definition)
        self.assertEqual(code, 0)
        self.assertIn("typedef_copies", result)
        self.assertNotIn("typedef_users", result)
        found = result["typedef_copies"]
        self.assertEqual(list(found), ENVELOPE)
        self.assertEqual(list(found["rows"][0]), ROW_KEYS)
        self.assertEqual(found["definition"],
                         {"path": definition, "sha256": sha(definition), "name": "T.ctl"})
        self.assertEqual(found["compared"], [{
            "kind": "enum", "level": 0, "count": 3,
            "names": [{"length": len(n), "text": n} for n in ("Low", "Mid", "High")]}])
        self.assertEqual((found["files_read"], found["total_rows"]), (2, 1))
        row = found["rows"][0]
        self.assertEqual((row["place"], row["label"], row["types_differ"], row["heap"]),
                         ("type-list", None, 0, "FPHb"))
        text = result["message"] + " " + result["limits"]
        for part in ("candidate", "not proof", "numeric constant", "unplaced", "OF__buf",
                     "one shared name", "private to a .lvclass", "No LabVIEW",
                     "share the type are not named", "another typedef", "VINS"):
            self.assertIn(part, text)

    def test_definition_outside_the_folder_and_itself_not_searched(self):
        inside = self.put("T.ctl", built(T_CTL))
        self.assertEqual(self.find(inside)["total_rows"], 0)
        outside = self.top / "T.ctl"
        outside.write_bytes((self.root / "T.ctl").read_bytes())
        self.put("same.vi", built(SAME, obj(FPDCO, leaf(1))))
        self.assertEqual([r["path"] for r in self.find(str(outside))["rows"]], ["same.vi"])

    def test_cluster_matches_and_types(self):
        fields = (scalar(b"A"), scalar(b"B"), scalar(b"C"))
        definition = self.put("D.ctl", built(vctp(
            *fields, typedef(b"D.ctl", cluster(0, 1, 2, label=b"D")))))
        extra = scalar(b"X")
        self.put("holds.vi", placed(*fields, extra, cluster(3, 2, 1, 0, label=b"big")))
        self.put("shares.vi", placed(scalar(b"A"), scalar(b"B", INT), extra, cluster(0, 1, 2)))
        self.put("one.vi", placed(scalar(b"A"), extra, cluster(0, 1)))
        found = self.find(definition)
        self.assertEqual(
            [(r["path"], r["match"], r["shared"], r["of"], r["count"], r["types_differ"],
              r["label"] and r["label"]["text"]) for r in found["rows"]],
            [("holds.vi", "holds", 3, 3, 4, 0, "big"), ("shares.vi", "shares", 2, 3, 3, 1, None)])
        self.assertEqual(found["unplaced"], 0)

    def test_levels_are_nested_and_equal_ones_count_once(self):
        definition = self.put("D.ctl", built(vctp(
            enum(b"p", b"q"), enum(b"p", b"q"), scalar(b"A"), cluster(0, 2, label=b"In"),
            typedef(b"D.ctl", cluster(3, 0, 1)))))
        self.put("in.vi", placed(enum(b"q", b"p")))
        found = self.find(definition)
        self.assertEqual([(c["kind"], c["level"], c["count"]) for c in found["compared"]],
                         [("enum", 2, 2)])
        self.assertEqual([(r["match"], r["level"]) for r in found["rows"]], [("reordered", 2)])

    def test_class_private_data_is_a_place(self):
        definition = self.put("T.ctl", built(T_CTL))
        inner = built(SAME, obj(FPDCO, leaf(1)))
        self.put("k.lvclass", lvclass(prop(encode(container(inner)))))
        self.put("l.lvlib", b"<not xml")  # no type content: not parsed
        found = self.find(definition)
        self.assertEqual(
            [(r["path"], r["place"], r["heap"], r["heap_entry"]) for r in found["rows"]],
            [("k.lvclass", "class-data", None, None)])
        self.assertEqual(found["undecided"]["total"], 0)

    def test_paging(self):
        definition = self.put("T.ctl", built(T_CTL))
        for n in range(3):
            self.put(f"{n}.vi", built(SAME, obj(BDCO, leaf(1)), heap="BDHb"))
        first = self.find(definition, "--limit", "2")
        self.assertEqual((first["returned"], first["next_offset"], first["total_rows"]), (2, 2, 3))
        last = self.find(definition, "--limit", "2", "--offset", "2")
        self.assertEqual(([r["path"] for r in last["rows"]], last["next_offset"]), (["2.vi"], None))
        self.assertEqual(last["matches"]["same"], 3)
        self.assertEqual(self.find(definition, "--offset", "9")["rows"], [])

    def test_page_ends_at_the_name_bytes_and_row_names_are_capped(self):
        names = [bytes([65 + n // 26, 65 + n % 26]) * 100 for n in range(40)]
        definition = self.put("D.ctl", built(vctp(typedef(b"D.ctl", enum(*names)))))
        for n in range(4):
            self.put(f"{n}.vi", placed(enum(*names)))
        found = self.find(definition)
        self.assertEqual([len(r["names"]) for r in found["rows"]], [32, 32])  # 6,400 bytes a row
        self.assertEqual((found["next_offset"], found["rows"][0]["count"]), (2, 40))
        self.assertEqual(len(found["compared"][0]["names"]), 32)

    def test_one_bad_file_never_stops_the_search(self):
        definition = self.put("T.ctl", built(T_CTL))
        self.put("same.vi", built(SAME, obj(FPDCO, leaf(1))))
        data = vctp(cluster(0))
        self.put("cycle.vi", built(data))
        self.put("junk.vi", b"junk")
        data = tl.vctp_block(bytes.fromhex(SAME))
        self.put("noheap.vi", rsrc.build([("VCTP", 0, data), ("DTHP", 0, tl.dthp(1, 1))]))
        self.put("heap.vi", rsrc.build([("VCTP", 0, data), ("DTHP", 0, tl.dthp(1, 1)),
                                        ("FPHb", 0, b"\0" * 8),
                                        ("BDHb", 0, hs.payload_of(hs.forest(obj(BDCO, leaf(1)))))]))
        found = self.find(definition)
        reasons = {r["path"]: r["reason"] for r in found["undecided"]["rows"]}
        self.assertEqual(sorted(reasons), ["cycle.vi", "heap.vi", "junk.vi", "noheap.vi"])
        self.assertEqual((reasons["cycle.vi"], reasons["noheap.vi"]),
                         ("type-list-malformed", "heap-block-missing"))
        self.assertTrue(reasons["heap.vi"].startswith("heap-"), reasons)
        # the place in the heap that does decode stays a row
        self.assertEqual([(r["path"], r["heap"]) for r in found["rows"]],
                         [("heap.vi", "BDHb"), ("same.vi", "FPHb")])
        self.assertEqual(found["unplaced"], 0)


class Refusals(Tree):
    def setUp(self):
        super().setUp()
        self.definition = self.put("T.ctl", built(T_CTL))

    def test_usage(self):
        base = [COMMAND, str(self.root), "--definition", self.definition,
                "--expect-sha256", "0" * 64]
        for argv in (base[:2], base[:4], base[:5] + ["zz"], base + ["--limit", "0"],
                     base + ["--limit", "201"], base + ["--offset", "-1"]):
            with self.subTest(argv=argv[2:]):
                code, out = run_read_only(self, argv)
                result = json.loads(out)
                self.assertEqual((code, result["reason"], result["typedef_copies"]),
                                 (1, "usage", None))

    def test_paths(self):
        link = self.top / "link"
        os.symlink(self.root, link)
        self.refused(self.definition, "path-not-directory", 1, folder=str(link))
        self.refused(self.definition, "path-not-directory", 1, folder=self.definition)
        self.refused(str(self.root), "path-not-regular-file", 1, digest="0" * 64)
        os.symlink(self.definition, self.top / "T.ctl")
        self.refused(str(self.top / "T.ctl"), "path-not-regular-file", 1, digest="0" * 64)

    def test_definition_file(self):
        self.refused(self.definition, "original-hash", digest="0" * 64)
        self.refused(self.put("x.ctl", b"<xml/>"), "unsupported-family", 3)
        self.refused(self.put("U.ctl", built(SAME)), "definition-not-typedef")
        self.refused(self.put("E.ctl", built(vctp(typedef(b"E.ctl", enum(b"only"))))),
                     "definition-nothing-to-compare")
        self.refused(self.put("D.ctl", built(vctp(typedef(b"D.ctl", enum(b"A", b"A"))))),
                     "definition-nothing-to-compare")
        cut = tl.desc(0xF1, 0, struct.pack(">II", 0, 1) + b"\x05R.ctl" + b"\0")
        self.refused(self.put("R.ctl", built(vctp(typedef(b"R.ctl", enum(b"A", b"B")), cut))),
                     "typedef-layout")
        with mock.patch.object(typedefcopies.typedefusers, "MAX_FILE", 8):
            self.refused(self.definition, "file-too-large")

    def test_folder_caps(self):
        for name, value, reason in (("MAX_FILES", 0, "too-many-files"),
                                    ("MAX_ENTRIES", 0, "too-many-entries"),
                                    ("MAX_TOTAL", 1, "total-too-large")):
            with self.subTest(name), mock.patch.object(typedefcopies.typedefusers, name, value):
                self.refused(self.definition, reason)
        self.put("d/x.vi", b"")
        with mock.patch.object(typedefcopies.typedefusers, "MAX_DEPTH", 0):
            self.refused(self.definition, "folder-too-deep")


if __name__ == "__main__":
    unittest.main()
