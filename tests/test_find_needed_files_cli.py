"""`find-needed-files` (reader slice 37) on built trees: these tests never skip.

Contract C: docs/research/0337-reading-slice37-measurements.md. Expected values come from C's
`## Test values` 3 to 6 and extra forms, from its rules applied to files packed here, and from a
parse written here; never from the output of the command under test. No LabVIEW was run.
"""
import hashlib
import json
import os
import pathlib
import posixpath
import re
import struct
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

import read_support as rs
import rsrc_support as rsrc
from test_find_typedef_users_cli import Tree, entry, links, run_read_only
from test_read_class_private_data_cli import container, encode, prop

from lvagent import neededfiles, typedefusers

COMMAND = "find-needed-files"
KEYS = ["subject", "complete", "files_read", "bytes_read", "counts", "total_rows", "offset",
        "limit", "returned", "next_offset", "rows", "not_decoded", "not_read", "not_followed"]
ROW_KEYS = ["path", "state", "reason", "distance", "sha256", "needed_by", "needed_by_total",
            "stored", "case_differs"]
VI = rsrc.build([links()])


def u32(value):
    return struct.pack(">I", value)


def link(parts, ptype=1, ident=b"TDCC"):
    """One linker entry with one path; `parts` None is the path of byte count 0."""
    body = b""
    if parts is not None:
        body = struct.pack(">HH", ptype, len(parts)) + b"".join(bytes([len(p)]) + p for p in parts)
    return b"\x00\x02" + ident + u32(1) + b"PTH0" + u32(len(body)) + body


def items(*urls, extra="", root="Project"):
    body = "".join(f'<Item Name="i{n}" Type="{kind}" URL="{escape(url)}"/>\n'
                   for n, (kind, url) in enumerate(
                       (u if isinstance(u, tuple) else ("VI", u) for u in urls), 1))
    return document(extra + body, root)


def document(body, root="Project"):
    return f'<{root} LVVersion="20008000">\n{body}</{root}>\n'.encode()


def escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Built(Tree):
    def put(self, **files):
        for name, data in files.items():
            self.write(name, data)

    def write(self, path, data):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def run_it(self, subject, *more, code=0, root=None):
        got, out = run_read_only(self, [COMMAND, str(root or self.root), subject, *more])
        result = json.loads(out)
        self.assertEqual(got, code, result["message"])
        return result

    def needed(self, subject, *more):
        result = self.run_it(subject, *more)
        self.assertEqual(result["status"], "read")
        needed = result["needed_files"]
        self.assertEqual(list(needed), KEYS)
        for row in needed["rows"]:
            self.assertEqual(list(row), ROW_KEYS)
        return needed

    def brief(self, needed):
        return [(r["state"], r["path"], r["distance"]) for r in needed["rows"]]

    def by_path(self, needed):
        return {r["path"]: r for r in needed["rows"]}


class Values(Built):
    def test_missing_and_cut(self):
        self.write("p.lvproj", items("../c.vi", "../a.vi", "/<vilib>/b.vi"))
        self.write("a.vi", VI)
        needed = self.needed("p.lvproj")
        self.assertEqual(self.brief(needed), [("missing", "c.vi", 1), ("in tree", "a.vi", 1),
                                              ("LabVIEW", "<vilib>/b.vi", 1)])
        self.assertEqual([r["needed_by"] for r in needed["rows"]], [
            {"path": "p.lvproj", "sha256": sha((self.root / "p.lvproj").read_bytes()),
             "command": "read-xml-values", "locator": f"/Project/Item[{n}]/@URL"}
            for n in (1, 2, 3)])
        self.assertEqual([r["sha256"] for r in needed["rows"]], [None, sha(VI), None])
        self.assertEqual([r["stored"] for r in needed["rows"]],
                         ["../c.vi", "../a.vi", "/<vilib>/b.vi"])
        self.assertEqual(needed["counts"], {name: {"total": n, "direct": n} for name, n in
                                            (("missing", 1), ("undecided", 0), ("in tree", 1),
                                             ("LabVIEW", 1))})
        cut = self.needed("p.lvproj", "--limit", "1")
        self.assertEqual((cut["returned"], cut["next_offset"], cut["total_rows"]), (1, 1, 3))
        self.assertEqual(cut["counts"], needed["counts"])
        past = self.needed("p.lvproj", "--offset", "7")
        self.assertEqual((past["rows"], past["returned"], past["next_offset"]), ([], 0, None))

    def test_cycle(self):
        self.write("a.lvlib", items(("Library", "../b.lvlib"), root="Library"))
        self.write("b.lvlib", items(("Library", "../a.lvlib"), root="Library"))
        needed = self.needed("a.lvlib")
        self.assertEqual(self.brief(needed), [("in tree", "b.lvlib", 1)])
        self.assertEqual((needed["rows"][0]["needed_by_total"], needed["files_read"],
                          needed["complete"]), (1, 2, True))

    def test_two_files_of_one_name_stay_apart(self):
        x = rsrc.build([links(entry(None, [b"", b"Y.vi"]))])
        self.assertEqual(entry(None, [b"", b"Y.vi"]).hex(),
                         "00025444434300000001505448300000000a000100020004592e7669")
        self.write("p.lvproj", items("../one/X.vi", "../two/X.vi"))
        self.write("one/X.vi", x)
        self.write("two/X.vi", x)
        self.write("one/Y.vi", VI)
        needed = self.needed("p.lvproj")
        self.assertEqual(self.brief(needed), [("missing", "two/Y.vi", 2), ("in tree", "one/X.vi", 1),
                                              ("in tree", "two/X.vi", 1), ("in tree", "one/Y.vi", 2)])
        rows = self.by_path(needed)
        for target, source in (("two/Y.vi", "two/X.vi"), ("one/Y.vi", "one/X.vi")):
            self.assertEqual(rows[target]["needed_by"], {
                "path": source, "sha256": sha(x), "command": "read-link-entries", "offset": 0})
            self.assertEqual(rows[target]["stored"], "/Y.vi")

    def test_a_broken_needed_file(self):
        bad = bytes.fromhex("6e6f742061205649")
        self.write("p.lvproj", items("../bad.vi"))
        self.write("bad.vi", bad)
        needed = self.needed("p.lvproj")
        self.assertEqual(self.brief(needed), [("in tree", "bad.vi", 1)])
        self.assertEqual(needed["rows"][0]["sha256"], sha(bad))
        self.assertEqual(needed["not_read"], {"total": 1, "returned": 1, "rows": [
            {"path": "bad.vi", "reason": "rsrc-truncated"}]})
        self.assertEqual((needed["complete"], needed["files_read"]), (False, 2))

    def test_extra_forms(self):
        self.write("l.lvlib", items("../../out.vi", "/<vilib>/v.vi", "/C/x.vi", "../Sub/A.VI",
                                    ("Friended VI", "../friend.vi"), root="Library"))
        self.write("sub/a.vi", VI)
        needed = self.needed("l.lvlib")
        rows = self.by_path(needed)
        self.assertEqual({(r["state"], r["path"], r["reason"]) for r in needed["rows"]}, {
            ("undecided", "../../out.vi", "outside the root"),
            ("undecided", "/C/x.vi", "absolute path of the saving computer"),
            ("in tree", "sub/a.vi", None), ("LabVIEW", "<vilib>/v.vi", None)})
        self.assertIs(rows["sub/a.vi"]["case_differs"], True)
        self.assertIs(rows["<vilib>/v.vi"]["case_differs"], False)
        self.assertEqual(needed["not_followed"],
                         {"friends": 1, "build_specifications": 0, "links_without_path": 0})
        self.assertIs(needed["complete"], True)


class Rules(Built):
    def test_link_forms(self):
        self.write("s.vi", rsrc.build([links(
            link([b"C", b"lib", b"a.vi"], 0), link([b"srv", b"b.vi"], 3),
            link([b"<userlib>", b"u.vi"], 0), link([b"0"]), link([], 2),
            link([b"", b"c.lvclass", b"c.ctl"]), link([b"", b"z.llb", b"m.vi"]),
            link([b"", b"dir"]), link([b"", b"doc.txt"]), link(None, ident=b"H2CC"),
            link(None, ident=b"V2CC"), link(None, ident=b"TDCC"))]))
        self.write("c.lvclass", document("", "LVClass"))
        self.write("z.llb", b"zip")
        self.write("doc.txt", b"text")
        (self.root / "dir").mkdir()
        needed = self.needed("s.vi")
        self.assertEqual([(r["state"], r["path"], r["reason"]) for r in needed["rows"]], [
            ("undecided", "", "not a path"),
            ("undecided", "/dir", "a folder, not a file"),
            ("undecided", "/z.llb/m.vi", "inside an archive"),
            ("undecided", "0", "no leading parent step"),
            ("undecided", "C/lib/a.vi", "absolute path of the saving computer"),
            ("undecided", "srv/b.vi", "absolute path of the saving computer"),
            ("in tree", "c.lvclass", None), ("in tree", "doc.txt", None),
            ("LabVIEW", "<userlib>/u.vi", None)])
        rows = self.by_path(needed)
        self.assertIsNone(rows["doc.txt"]["sha256"])  # a leaf: not read
        self.assertEqual(rows["c.lvclass"]["needed_by"]["offset"], 5)
        self.assertEqual(needed["files_read"], 2)
        self.assertEqual(needed["not_followed"]["links_without_path"], 2)
        self.assertEqual(needed["not_decoded"]["rows"],
                         [{"path": "s.vi", "kinds": ["link-without-path"]}])

    def test_xml_forms(self):
        body = ('<Property Name="NI.Lib.ContainingLibPath" Type="Str">../../top.lvlib</Property>\n'
                '<Item Name="Parent" Type="Parent" URL="../../base.lvclass"/>\n'
                '<Item Name="d" Type="Class Private Data" URL="c.ctl"/>\n'
                '<Item Name="f" Type="Folder">\n'
                ' <Item Name="v" Type="VI" URL="../v.vi"/>\n'
                ' <Item Name="w" Type="VI" URL="../w.dll"/>\n'
                ' <Item Name="n" Type="VI" URL="plain.dll"/>\n'
                '</Item>\n'
                '<Item Name="u" Type="Folder" URL="../auto"/>\n'
                '<Item Name="Build" Type="Build">\n'
                ' <Item Name="b" Type="EXE" URL="../built.vi"/>\n'
                '</Item>\n'
                '<Item Name="F" Type="Friended Library" URL="../f.lvlib"/>\n'
                '<Item Name="x" Type="VI" URL="C:/x.vi"/>\n')
        self.write("k/c.lvclass", document(body, "LVClass"))
        self.write("k/v.vi", VI)
        needed = self.needed("k/c.lvclass")
        self.assertEqual([(r["state"], r["path"]) for r in needed["rows"]], [
            ("missing", "base.lvclass"), ("missing", "k/w.dll"), ("missing", "top.lvlib"),
            ("undecided", "C:/x.vi"), ("undecided", "plain.dll"), ("in tree", "k/v.vi")])
        rows = self.by_path(needed)
        self.assertEqual(rows["top.lvlib"]["needed_by"]["locator"], "/LVClass/Property[1]/text()")
        self.assertEqual(rows["k/v.vi"]["needed_by"]["locator"], "/LVClass/Item[3]/Item[1]/@URL")
        self.assertEqual(needed["not_followed"],
                         {"friends": 1, "build_specifications": 1, "links_without_path": 0})
        self.assertEqual(needed["not_decoded"]["rows"],
                         [{"path": "k/c.lvclass", "kinds": ["folder-url"]}])

    def test_blind_spots(self):
        inner = rsrc.build([links(link([b""]), link([b"", b"", b"o.lvclass"]))])
        self_only = rsrc.build([links(link([b""]))])
        bad_path = rsrc.build([links(link([b"", b"a.vi"]) + b"PTH0\x00")])
        for name, data in (("p", inner), ("q", self_only)):
            self.write(f"{name}.lvclass",
                       document(prop(encode(container(data))) + "\n", "LVClass"))
        self.write("v.vi", rsrc.build([links(), ("VINS", 0, b"x")]))
        self.write("u.vi", bad_path)
        self.write("a.vi", VI)
        self.write("s.lvproj", items("../p.lvclass", "../q.lvclass", "../v.vi", "../u.vi",
                                     "../e.xctl", "../f.llb"))
        self.write("e.xctl", b"x")
        self.write("f.llb", b"x")
        needed = self.needed("s.lvproj")
        self.assertEqual(needed["not_decoded"], {"total": 5, "returned": 5, "rows": [
            {"path": "e.xctl", "kinds": ["type-not-read"]},
            {"path": "f.llb", "kinds": ["type-not-read"]},
            {"path": "p.lvclass", "kinds": ["private-data-paths"]},
            {"path": "u.vi", "kinds": ["link-path-unparsed"]},
            {"path": "v.vi", "kinds": ["embedded-vi"]}]})
        self.assertIs(needed["complete"], False)
        subject = self.needed("v.vi")
        self.assertEqual(subject["not_decoded"]["rows"], [{"path": "v.vi", "kinds": ["embedded-vi"]}])

    def test_references_in_forms_that_are_not_decoded(self):
        other = (b"\x00\x02TDCC" + u32(1) + b"PTH2" + u32(12) + b"unc " + b"\x00\x01\x00\x04a.vi"
                 + link([b"", b"o.lvlib"])[10:])
        self.write("o.lvlib", document("", "Library"))
        self.write("m.vi", rsrc.build([links(other)]))
        self.write("k.lvclass", document(
            '<Property Name="NI.LVClass.ParentClassLinkInfo" Type="Bin">x</Property>\n', "LVClass"))
        for name, inner in (("p", [links(other)]), ("q", [links(link(None))]),
                            ("r", [links(link([b""])), ("VINS", 0, b"x")])):
            self.write(f"{name}.lvclass", document(
                prop(encode(container(rsrc.build(inner)))) + "\n", "LVClass"))
        for subject, kinds in (("m.vi", ["link-path-unparsed"]),
                               ("k.lvclass", ["parent-class-link"]),
                               ("p.lvclass", ["link-path-unparsed", "private-data-paths"]),
                               ("q.lvclass", ["link-without-path"]),
                               ("r.lvclass", ["embedded-vi"])):
            with self.subTest(subject):
                needed = self.needed(subject)
                self.assertEqual(needed["not_decoded"]["rows"], [{"path": subject, "kinds": kinds}])
                self.assertIs(needed["complete"], False)

    def test_case_names_and_libraries_of_the_installation(self):
        self.write("s.lvproj", items("../x.vi", "/<vilib>/b.vi", "/<VILIB>/B.vi", "../a.vi",
                                     "../A.vi"))
        self.write("X.vi", VI)
        self.write("x.VI", VI)
        self.write("a.vi", VI)
        needed = self.needed("s.lvproj")
        self.assertEqual([(r["state"], r["path"], r["reason"]) for r in needed["rows"]], [
            ("undecided", "../x.vi", "several names differ only in case"),
            ("in tree", "a.vi", None), ("LabVIEW", "<VILIB>/B.vi", None)])
        self.assertIs(self.by_path(needed)["a.vi"]["case_differs"], True)

    def test_symbolic_links_and_unreadable_folders(self):
        self.write("d/a.vi", VI)
        self.write("e/a.vi", VI)
        os.symlink(self.root / "d", self.root / "l")
        os.symlink(self.root / "d/a.vi", self.root / "f.vi")
        self.write("s.lvproj", items("../l/a.vi", "../f.vi", "../e/a.vi"))
        real = os.scandir

        def scandir(path):
            if str(path).endswith("/e"):
                raise PermissionError(path)
            return real(path)

        with mock.patch("os.scandir", scandir):
            needed = self.needed("s.lvproj")
        self.assertEqual({(r["path"], r["reason"]) for r in needed["rows"]}, {
            ("../l/a.vi", "symbolic link"), ("../f.vi", "symbolic link"),
            ("../e/a.vi", "unreadable folder")})
        self.assertEqual(needed["files_read"], 1)

    def test_order_distance_and_needed_by_total(self):
        self.write("s.lvproj", items("../z.vi", "../m.vi"))
        self.write("m.vi", rsrc.build([links(link([b"", b"b.vi"]), link([b"", b"z.vi"]),
                                             link([b"", b"b.vi"]), link([b"", b"m.vi"]))]))
        self.write("z.vi", rsrc.build([links(link([b"", b"b.vi"]), link([b"", b"s.lvproj"]))]))
        self.write("b.vi", VI)
        needed = self.needed("s.lvproj")
        self.assertEqual(self.brief(needed), [("in tree", "m.vi", 1), ("in tree", "z.vi", 1),
                                              ("in tree", "b.vi", 2)])
        rows = self.by_path(needed)
        self.assertEqual((rows["b.vi"]["needed_by"]["path"], rows["b.vi"]["needed_by_total"]),
                         ("m.vi", 2))
        self.assertEqual(rows["z.vi"]["needed_by_total"], 2)  # s.lvproj and m.vi
        self.assertEqual(rows["m.vi"]["needed_by_total"], 1)  # its own link is not a need


class Refusals(Built):
    def refused(self, subject, reason, code, *more, **kw):
        result = self.run_it(subject, *more, code=code, **kw)
        self.assertEqual((result["reason"], result["needed_files"]), (reason, None))
        self.assertEqual(result["status"], "error" if code == 1 else "refused")

    def test_arguments(self):
        self.write("p.lvproj", items())
        self.write("t.txt", b"x")
        self.write("d/p.lvproj", items())
        os.symlink(self.root / "d", self.root / "ld")
        os.symlink(self.root / "p.lvproj", self.root / "lp.lvproj")
        for subject in ("/p.lvproj", "d/../p.lvproj", ".."):
            self.refused(subject, "usage", 1)
        for more in (("--limit", "0"), ("--limit", "201"), ("--offset", "-1")):
            self.refused("p.lvproj", "usage", 1, *more)
        for subject in ("no.vi", "d", "ld/p.lvproj", "lp.lvproj", "p.lvproj/x.vi", "P.lvproj"):
            self.refused(subject, "path-not-regular-file", 1)
        self.refused("t.txt", "unsupported-family", 3)
        self.refused("p.lvproj", "path-not-directory", 1, root=self.root / "p.lvproj")
        link_root = self.root.parent / "link"
        os.symlink(self.root, link_root)
        self.refused("p.lvproj", "path-not-directory", 1, root=f"{link_root}/")
        self.assertEqual(self.needed("./p.lvproj")["subject"]["path"], "p.lvproj")

    def test_the_subject_itself(self):
        self.write("bad.lvlib", b"<Library")
        self.write("bad.vi", b"no")
        self.write("big.vi", VI)
        self.refused("bad.lvlib", "not-well-formed", 2)
        self.refused("bad.vi", "rsrc-truncated", 2)
        with mock.patch.object(typedefusers, "MAX_FILE", 8):
            self.refused("big.vi", "file-too-large", 2)

    def test_a_file_over_the_file_cap_is_not_read(self):
        self.write("s.lvproj", items("../a.vi"))
        self.write("a.vi", VI + bytes(4096))
        with mock.patch.object(typedefusers, "MAX_FILE", 1024):
            needed = self.needed("s.lvproj")
        self.assertEqual(needed["not_read"]["rows"], [{"path": "a.vi", "reason": "file-too-large"}])
        self.assertIsNone(needed["rows"][0]["sha256"])

    def test_run_caps(self):
        self.write("s.lvproj", items("../a.vi", "../b.vi"))
        self.write("a.vi", VI)
        self.write("b.vi", VI)
        for name, value, reason in (("MAX_FILES", 2, "too-many-files"),
                                    ("MAX_TOTAL", len(VI), "total-too-large"),
                                    ("MAX_ENTRIES", 2, "too-many-entries"),
                                    ("MAX_ROWS", 1, "too-many-rows")):
            with self.subTest(name), mock.patch.object(neededfiles, name, value):
                self.refused("s.lvproj", reason, 2)
        with mock.patch.object(neededfiles, "MAX_FILES", 3):
            self.assertEqual(self.needed("s.lvproj")["files_read"], 3)

    def test_the_command_is_offered(self):
        self.assertIn(COMMAND, rs.offered_commands())


class OwnParse(Built):
    """The same tree read by `ElementTree` and a `PTH0` search written here."""

    def own(self, subject):
        found, todo = {}, [subject]
        while todo:
            source = todo.pop()
            data = (self.root / source).read_bytes()
            if data.startswith(b"RSRC"):
                stored = []
                for match in re.finditer(rb"PTH0(....)", data, re.S):
                    body = data[match.end():match.end() + struct.unpack(">I", match[1])[0]]
                    parts, at = [], 4
                    while at < len(body):
                        parts.append(body[at + 1:at + 1 + body[at]].decode())
                        at += 1 + body[at]
                    stored.append("/".join(part or ".." for part in parts))
            else:
                stored = [node.get("URL") for node in ET.fromstring(data).iter("Item")
                          if node.get("URL")]
            for text in stored:
                if text.startswith("/<"):
                    key = ("LabVIEW", text[1:])
                else:
                    target = posixpath.normpath(posixpath.join(source, text))
                    there = (self.root / target).is_file()
                    key = ("in tree" if there else "missing", target)
                    if there and key not in found and target != subject:
                        todo.append(target)
                if key[1] != subject:
                    found[key] = True
        return set(found)

    def test_one_tree(self):
        self.write("app/p.lvproj", items("../main.vi", "../lib/l.lvlib", "/<vilib>/w.vi"))
        self.write("app/main.vi", rsrc.build([links(
            link([b"", b"lib", b"deep", b"d.vi"]), link([b"", b"gone.vi"]))]))
        self.write("app/lib/l.lvlib", items("../deep/d.vi", "../../main.vi", root="Library"))
        self.write("app/lib/deep/d.vi", rsrc.build([links(
            link([b"", b"", b"", b"", b"shared", b"s.vi"]))]))
        self.write("shared/s.vi", VI)
        self.write("shared/unused.vi", VI)
        expected = self.own("app/p.lvproj")
        self.assertEqual(len(expected), 6)
        needed = self.needed("app/p.lvproj")
        self.assertEqual({(r["state"], r["path"]) for r in needed["rows"]}, expected)


if __name__ == "__main__":
    unittest.main()
