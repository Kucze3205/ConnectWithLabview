"""`find-typedef-users` (reader slice 35) on built trees: these tests never skip.

Contract C: docs/research/0335-reading-slice35-measurements.md. Expected values come from C's
`## Test values` 5 and 6, from its rules applied to files packed here, and from a parse written
here; never from the output of the command under test. No LabVIEW was run.
"""
import collections
import contextlib
import io
import json
import os
import pathlib
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib
from unittest import mock

import rsrc_support as rsrc
import test_read_type_list_cases as tl
from test_read_class_member_panes_cli import cprop, item, pane
from test_read_class_private_data_cli import container, encode, lvclass, prop

from lvagent import cli, refindex, typedefusers

COMMAND = "find-typedef-users"
ENVELOPE = ["typedef", "files_read", "bytes_read", "skipped", "names_total", "names",
            "definitions_total", "definitions", "total_files", "offset", "limit", "returned",
            "next_offset", "rows", "undecided"]
ROW_KEYS = ["path", "sha256", "names", "uses_total", "uses"]
# C `## Test values`, built trees
D = bytes.fromhex("00000001001e00f1000000000000000207412e6c766c696205542e63746c0008000300010000")
L = ('<?xml version="1.0" encoding="UTF-8"?>\n<Library LVVersion="20008000"><Item Name="T.ctl" '
     'Type="VI" URL="../T.ctl"/></Library>\n').encode()


def vi(data, *more):
    return rsrc.build([("VCTP", 0, tl.vctp_block(data)), *more])


VA, VB = vi(D), vi(D.replace(b"A", b"B"))


def pstr(raw):
    return bytes([len(raw)]) + raw


def u32(value):
    return struct.pack(">I", value)


def typedef(*parts):
    nested = struct.pack(">HBB", 8, 0, 3)  # its size counts 4 bytes over itself
    return tl.desc(0xF1, 0, u32(0) + u32(len(parts)) + b"".join(map(pstr, parts)) + nested)


def vctp(*descs):
    return tl.vctp_data(list(descs), [len(descs) - 1])


def cluster(*children):
    return tl.desc(0x50, 0, tl.u2p2(len(children)) + b"".join(map(tl.u2p2, children)))


def entry(names, path):
    """One linker entry: marker, n, `[u32 k][k pstr]`, a pad byte to even, one PTH0 path."""
    head = b"\x00\x02TDCC" + u32(1)
    if names is not None:
        head += u32(len(names)) + b"".join(map(pstr, names))
    head += bytes(len(head) & 1)
    body = struct.pack(">HH", 1, len(path)) + b"".join(map(pstr, path))
    return head + b"PTH0" + u32(len(body)) + body


def links(*entries):
    return ("LIvi", 0, struct.pack(">H4sI", 1, b"LVIN", len(entries)) + b"".join(entries))


WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND


def run_read_only(test, argv):
    """`(exit code, stdout)` of the command in this process: every `os.open` is read-only and does
    not follow a symlink, and nothing is opened for writing."""
    real_os_open, real_open, opened = os.open, io.open, []

    def spy_os_open(path, flags, *a, **k):
        test.assertEqual((flags & WRITE_FLAGS, bool(flags & os.O_NOFOLLOW)), (0, True), path)
        return real_os_open(path, flags, *a, **k)

    def spy_open(file, mode="r", *a, **k):
        opened.append(mode)
        return real_open(file, mode, *a, **k)

    out = io.StringIO()
    with mock.patch("os.open", spy_os_open), mock.patch("io.open", spy_open), \
            mock.patch("builtins.open", spy_open), contextlib.redirect_stdout(out):
        code = cli.main(list(argv))
    test.assertEqual(set(opened) - {"r", "rb"}, set())
    return code, out.getvalue()


class Tree(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name) / "tree"
        self.root.mkdir()

    def put(self, name, raw):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return path

    def run_cli(self, *argv, code=0, reason=None):
        def tree():
            return sorted((str(p), p.lstat().st_size, p.lstat().st_mtime_ns)
                          for p in self.root.rglob("*"))

        before = tree()
        got, out = run_read_only(self, [COMMAND, *argv])
        self.assertEqual(tree(), before)
        result = json.loads(out)
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        self.assertEqual(list(result)[-1], "typedef_users")
        self.assertEqual((result["command"], result["values"]), (COMMAND, []))
        if reason is None:
            self.assertEqual(result["status"], "read")
            found = result["typedef_users"]
            self.assertEqual(list(found), ENVELOPE)
            for row in found["rows"]:
                self.assertEqual(list(row), ROW_KEYS)
        else:
            self.assertEqual(result["status"], "error" if code == 1 else "refused")
            self.assertIsNone(result["typedef_users"])
        return result

    def find(self, name, *extra):
        return self.run_cli(str(self.root), "--typedef", name, *extra)["typedef_users"]

    def paths(self, found):
        return [row["path"] for row in found["rows"]]

    def uses(self, found, path):
        return next(row for row in found["rows"] if row["path"] == path)["uses"]

    def undecided(self, found):
        return [(row["path"], row["reason"]) for row in found["undecided"]["rows"]]


class TwoOwners(Tree):
    """C `## Test values` 5."""

    def setUp(self):
        super().setUp()
        for name, raw in (("a.vi", VA), ("b.vi", VB), ("A.lvlib", L), ("B.lvlib", L)):
            self.put(name, raw)
        os.symlink("a.vi", self.root / "link.vi")

    def test_full_name(self):
        found = self.find("A.lvlib:T.ctl")
        self.assertEqual(found["typedef"], "A.lvlib:T.ctl")
        self.assertEqual(self.paths(found), ["A.lvlib", "a.vi"])
        self.assertEqual(self.uses(found, "A.lvlib"), [
            {"kind": "member", "at": "/Library/Item[1]/@URL"}])
        self.assertEqual(self.uses(found, "a.vi"), [{"kind": "type-list", "at": 0}])
        self.assertEqual((found["files_read"], found["skipped"]),
                         (4, {"symlinks": 1, "hidden_folders": 0}))
        self.assertEqual(found["bytes_read"], 2 * len(L) + len(VA) + len(VB))
        self.assertEqual(found["rows"][1]["sha256"], rsrc.sha256_bytes(VA))
        self.assertEqual(found["names"], [{"name": "A.lvlib:T.ctl", "files": 2, "definitions": 0}])

    def test_case_is_folded_per_part(self):
        self.assertEqual(self.paths(self.find("a.LVLIB:t.CTL")), ["A.lvlib", "a.vi"])
        self.assertEqual(self.paths(self.find("X.lvlib:T.ctl")), [])
        # this library stores no containing library, so a longer name is not decided
        found = self.find("P.lvlib:A.lvlib:T.ctl")
        self.assertEqual(self.paths(found), [])
        self.assertEqual(self.undecided(found), [("A.lvlib", "partial-name"),
                                                 ("a.vi", "partial-name")])

    def test_bare_name_takes_all(self):
        found = self.find("T.ctl")
        self.assertEqual(self.paths(found), ["A.lvlib", "B.lvlib", "a.vi", "b.vi"])
        self.assertEqual(found["names"], [{"name": "A.lvlib:T.ctl", "files": 2, "definitions": 0},
                                          {"name": "B.lvlib:T.ctl", "files": 2, "definitions": 0}])
        self.assertEqual(found["names_total"], 2)

    def test_cut(self):
        first = self.find("T.ctl", "--limit", "3")
        self.assertEqual((first["total_files"], first["returned"], first["next_offset"]), (4, 3, 3))
        last = self.find("T.ctl", "--offset", "3", "--limit", "3")
        self.assertEqual((self.paths(last), last["next_offset"]), (["b.vi"], None))
        self.assertEqual(first["names"], last["names"])
        self.assertEqual(self.find("T.ctl", "--offset", "9")["rows"], [])


class BadFiles(Tree):
    def test_unreadable_files(self):
        """C `## Test values` 6."""
        self.put("a.vi", VA)
        self.put("bad.vi", b"RSRC")
        self.put("bad.lvlib", b"<Library>")
        found = self.find("A.lvlib:T.ctl")
        self.assertEqual(self.paths(found), ["a.vi"])
        self.assertEqual(self.undecided(found),
                         [("bad.lvlib", "not-well-formed"), ("bad.vi", "rsrc-truncated")])
        self.assertEqual((found["undecided"]["total"], found["files_read"]), (2, 3))

    def test_nothing_to_read(self):
        for name in (None, "readme.txt"):
            if name:
                self.put(name, b"A.lvlib:T.ctl")
            found = self.find("A.lvlib:T.ctl")
            self.assertEqual((found["files_read"], found["total_files"]), (0, 0))

    def test_vctp_and_descriptor_reasons(self):
        self.put("none.vi", rsrc.build([("LVSR", 0, bytes(4))]))
        self.put("zlib.vi", rsrc.build([("VCTP", 0, u32(8) + b"no zlib stream")]))
        self.put("list.vi", vi(u32(9)))
        self.put("layout.vi", vi(vctp(tl.desc(0xF1, 0, u32(0) + u32(17)), typedef(b"T.ctl"))))
        self.put("child.vi", vi(vctp(typedef(b"T.ctl"), cluster(9))))
        found = self.find("T.ctl")
        self.assertEqual(self.undecided(found), [
            ("child.vi", "type-list-malformed"), ("layout.vi", "typedef-layout"),
            ("list.vi", "type-list-malformed"), ("none.vi", "heap-block-missing"),
            ("zlib.vi", "heap-decompression")])
        self.assertEqual(self.paths(found), ["child.vi", "layout.vi"])

    def test_broken_heaps_and_links_keep_the_row(self):
        self.put("a.vi", vi(D, ("FPHb", 0, b"\0" * 8), ("BDHb", 0, b"\0" * 8),
                            ("LIvi", 0, b"\0" * 4)))
        found = self.find("A.lvlib:T.ctl")
        self.assertEqual(self.paths(found), ["a.vi"])
        self.assertEqual([reason.split(":")[0] for _, reason in self.undecided(found)],
                         ["diagram", "linkinfo-header", "pane"])

    def test_too_large_and_not_regular(self):
        self.put("a.vi", VA)
        with open(self.put("big.vi", b""), "wb") as f:
            f.truncate(refindex.MAX_FILE + 1)
        os.mkfifo(self.root / "pipe.vi")
        found = self.find("A.lvlib:T.ctl")
        self.assertEqual(self.undecided(found),
                         [("big.vi", "file-too-large"), ("pipe.vi", "unreadable")])
        self.assertEqual((found["files_read"], found["bytes_read"]), (3, len(VA)))

    def test_an_unlistable_folder_is_named(self):
        self.put("a.vi", VA)
        self.put("locked/b.vi", VA)
        real = os.scandir

        def scandir(path):
            if str(path).endswith("locked"):
                raise PermissionError(13, "denied")
            return real(path)

        with mock.patch.object(typedefusers.os, "scandir", scandir):
            found = self.find("A.lvlib:T.ctl")
        self.assertEqual(self.undecided(found), [("locked", "unreadable")])
        self.assertEqual(self.paths(found), ["a.vi"])

    def test_an_unexpected_error_in_one_file_does_not_stop_the_search(self):
        self.put("a.vi", VA)
        self.put("b.vi", VB)
        real = typedefusers.typelist.parse_vctp

        def parse(data):
            if b"B.lvlib" in data:
                raise IndexError("boom")
            return real(data)

        with mock.patch.object(typedefusers.typelist, "parse_vctp", parse):
            found = self.find("T.ctl")
        self.assertEqual((self.paths(found), self.undecided(found)),
                         (["a.vi"], [("b.vi", "internal")]))


class Walk(Tree):
    def test_folders_extensions_and_order(self):
        for name in ("z.vi", "Sub/a.VIM", "Sub/b.vit", "c.CTL", "d.ctt", ".hidden.vi",
                     ".git/x.vi"):
            self.put(name, VA)
        outside = self.root.parent / "outside"
        outside.mkdir()
        (outside / "o.vi").write_bytes(VA)
        os.symlink(outside, self.root / "linked")
        found = self.find("A.lvlib:T.ctl")
        self.assertEqual(self.paths(found),
                         [".hidden.vi", "Sub/a.VIM", "Sub/b.vit", "c.CTL", "d.ctt", "z.vi"])
        self.assertEqual(found["skipped"], {"symlinks": 1, "hidden_folders": 1})

    def test_definitions_are_not_users(self):
        other = vctp(typedef(b"B.lvlib", b"T.ctl"))
        self.put("one/T.ctl", vi(D))
        self.put("two/t.CTL", vi(other))
        self.put("a.vi", VA)
        found = self.find("A.lvlib:T.ctl")
        self.assertEqual(self.paths(found), ["a.vi"])
        self.assertEqual(found["definitions_total"], 2)
        self.assertEqual(found["definitions"], [
            {"path": "one/T.ctl", "sha256": rsrc.sha256_bytes(vi(D)), "names": ["A.lvlib:T.ctl"]},
            {"path": "two/t.CTL", "sha256": rsrc.sha256_bytes(vi(other)),
             "names": ["B.lvlib:T.ctl"]}])
        self.assertEqual(found["names"], [{"name": "A.lvlib:T.ctl", "files": 1, "definitions": 1}])

    def test_refusals(self):
        self.put("a.vi", VA)
        self.put("b.vi", VA)
        self.put("s/t/c.vi", VA)
        for attribute, value, reason in (
                ("MAX_FILES", 2, "too-many-files"), ("MAX_TOTAL", 2 * len(VA), "total-too-large"),
                ("MAX_ENTRIES", 4, "too-many-entries"), ("MAX_DEPTH", 1, "folder-too-deep")):
            with self.subTest(reason), mock.patch.object(typedefusers, attribute, value):
                self.run_cli(str(self.root), "--typedef", "T.ctl", code=2, reason=reason)
        with mock.patch.object(typedefusers, "MAX_DEPTH", 2):
            self.assertEqual(self.find("T.ctl")["files_read"], 3)

    def test_the_caps_of_the_contract(self):
        self.assertEqual((typedefusers.MAX_FILES, typedefusers.MAX_TOTAL, typedefusers.MAX_ENTRIES,
                          typedefusers.MAX_DEPTH, typedefusers.MAX_FILE),
                         (2000, 128 << 20, 100000, 32, 16 << 20))

    def test_the_texts_say_that_embedded_vis_are_not_read(self):
        limits = self.run_cli(str(self.root), "--typedef", "T.ctl")["limits"]
        self.assertIn("VIs embedded in a file (VINS blocks) are not read", limits)
        product = pathlib.Path(__file__).resolve().parents[1] / "docs" / "product" / "cli.md"
        section = product.read_text("utf-8").split("## Reading slice 35: users of a typedef")[1]
        self.assertIn("VIs embedded in a file (`VINS` blocks) are not read",
                      section.split("\n## ")[0])

    def test_folder_must_be_a_directory(self):
        os.symlink(self.root, self.root.parent / "alias")
        self.put("a.vi", VA)
        for path in (self.root / "a.vi", self.root / "gone", self.root.parent / "alias",
                     str(self.root.parent / "alias") + "/"):
            self.run_cli(str(path), "--typedef", "T.ctl", code=1, reason="path-not-directory")

    def test_usage(self):
        for argv in (["--typedef", ""], ["--typedef", "a::b"], ["--typedef", ":a"],
                     ["--typedef", ":".join("a" * 17)], [],
                     ["--typedef", "a", "--limit", "201"], ["--typedef", "a", "--limit", "0"],
                     ["--typedef", "a", "--offset", "-1"]):
            self.run_cli(str(self.root), *argv, code=1, reason="usage")
        self.find(":".join("a" * 16), "--limit", "200")


class Uses(Tree):
    def test_type_list_one_use_per_name_and_caps(self):
        owners = [b"o%02d" % n for n in range(40)]
        self.put("a.vi", vi(vctp(*[typedef(o, b"T.ctl") for o in owners + owners])))
        found = self.find("T.ctl")
        row = found["rows"][0]
        self.assertEqual(row["uses_total"], 40)
        self.assertEqual(row["uses"], [{"kind": "type-list", "at": n} for n in range(32)])
        self.assertEqual((found["names_total"], len(found["names"])), (40, 32))

    def test_holds_follows_clusters_and_arrays(self):
        array = tl.desc(0x40, 0, struct.pack(">H", 1) + u32(0) + tl.u2p2(2))
        parsed = typedefusers.typelist.parse_vctp(
            vctp(typedef(b"T.ctl"), tl.desc(0x03), cluster(1, 0), array, cluster(1),
                 cluster(3)))
        matches, broken = typedefusers._matches(parsed, {0})
        self.assertEqual(matches, {0: "is", 2: "holds", 3: "holds", 5: "holds"})
        self.assertFalse(broken)
        nested = typedefusers.typelist.parse_vctp(
            vctp(typedef(b"T.ctl"), cluster(0), tl.desc(
                0x40, 0, struct.pack(">H", 1) + u32(0) + tl.u2p2(1)), cluster(2)))
        self.assertEqual(typedefusers._matches(nested, {0})[0],
                         {0: "is", 1: "holds", 2: "holds", 3: "holds"})

    def test_links(self):
        full = entry([b"A.lvlib", b"T.ctl"], [b"", b"<vilib>", b"T.ctl"])
        short = entry([b"T.ctl"], [b"T.ctl"])
        other = entry([b"X.vi"], [b"X.vi"])
        nameless = entry(None, [b"T.ctl"])
        empty = vctp(tl.desc(0x03))
        self.put("full.vi", vi(empty, links(other, full)))
        self.put("short.vi", vi(D, links(short)))
        self.put("alone.vi", vi(empty, links(short)))
        self.put("owner.vi", vi(vctp(typedef(b"B.lvlib", b"T.ctl")), links(short)))
        self.put("nameless.vi", vi(empty, links(nameless)))
        self.put("other.vi", vi(empty, links(other)))
        found = self.find("A.lvlib:T.ctl")
        self.assertEqual(self.paths(found), ["full.vi", "short.vi"])
        self.assertEqual(self.uses(found, "full.vi"), [
            {"kind": "link", "at": 1, "name": "A.lvlib:T.ctl", "path": "/<vilib>/T.ctl"}])
        self.assertEqual(found["rows"][0]["names"], [])
        self.assertEqual(self.uses(found, "short.vi"), [
            {"kind": "type-list", "at": 0},
            {"kind": "link", "at": 0, "name": "T.ctl", "path": "T.ctl"}])
        self.assertEqual(self.undecided(found),
                         [("alone.vi", "link-name"), ("nameless.vi", "link-name")])
        bare = self.find("T.ctl")
        self.assertEqual(self.paths(bare),
                         ["alone.vi", "full.vi", "owner.vi", "short.vi"])

    def test_member_pane_beyond_the_row_cap_and_without_a_name(self):
        many = [typedef(b"x%02d.ctl" % n) for n in range(70)] + [typedef(b"A.lvlib", b"T.ctl")]
        bad = [tl.desc(0xF1, 0, u32(0) + u32(17))]
        self.put("C.lvclass", lvclass(item("A.vi", cprop(encode(pane(many))), "../A.vi")
                                      + item("B.vi", cprop(encode(pane(bad))), "../B.vi")
                                      + item("C.vi", cprop("x", kind="Str"), "../C.vi")))
        found = self.find("A.lvlib:T.ctl")
        self.assertEqual(self.uses(found, "C.lvclass"), [
            {"kind": "member-pane", "at": "/LVClass/Item[1]/Property[1]/text()", "member": "A.vi"}])
        self.assertEqual(self.undecided(found),
                         [("C.lvclass", "member-pane-not-bin"), ("C.lvclass", "typedef-layout")])

    def test_class_data(self):
        control = vi(vctp(typedef(b"A.lvlib", b"T.ctl")))
        self.put("C.lvclass", lvclass(prop(encode(container(control)))))
        self.put("D.lvclass", lvclass(prop("abcde")))
        found = self.find("A.lvlib:T.ctl")
        self.assertEqual(self.uses(found, "C.lvclass"), [
            {"kind": "class-data", "at": "/LVClass/Property[1]/text()"}])
        self.assertEqual(self.undecided(found), [("D.lvclass", "private-data-encoding")])

    def test_a_name_with_fewer_or_more_owner_parts_is_undecided(self):
        short, long = typedef(b"T.ctl"), typedef(b"A.lvlib", b"C.lvclass", b"T.ctl")
        self.put("short.vi", vi(vctp(short)))
        self.put("long.vi", vi(vctp(long)))
        self.put("D.lvclass", lvclass(prop(encode(container(vi(vctp(short)))))))
        self.put("M.lvclass", lvclass(item("A.vi", cprop(encode(pane([long]))), "../A.vi")))
        self.put("P.lvproj", b'<Project LVVersion="20008000"><Item Name="T.ctl" URL="T.ctl"/></Project>')
        found = self.find("C.lvclass:T.ctl")
        self.assertEqual(self.paths(found), [])
        self.assertEqual(self.undecided(found), [(name, "partial-name") for name in (
            "D.lvclass", "M.lvclass", "P.lvproj", "long.vi", "short.vi")])
        bare = self.find("T.ctl")
        self.assertEqual((len(bare["rows"]), bare["undecided"]["total"]), (5, 0))

    def test_a_link_that_the_type_list_does_not_explain_is_undecided(self):
        full = entry([b"A.lvlib", b"C.lvclass", b"T.ctl"], [b"T.ctl"])
        part = entry([b"C.lvclass", b"T.ctl"], [b"T.ctl"])
        self.put("full.vi", vi(vctp(typedef(b"Z.ctl")), links(full)))
        self.put("part.vi", vi(vctp(typedef(b"E.lvclass", b"T.ctl")), links(part)))
        found = self.find("C.lvclass:T.ctl")
        self.assertEqual(self.paths(found), ["part.vi"])
        self.assertEqual(self.undecided(found), [("full.vi", "partial-name")])
        found = self.find("A.lvlib:C.lvclass:T.ctl")
        self.assertEqual(self.paths(found), ["full.vi"])
        self.assertEqual(self.undecided(found), [("part.vi", "link-name")])

    def test_a_member_is_named_with_the_library_that_contains_its_class(self):
        inside = '<Property Name="NI.Lib.ContainingLib" Type="Str">{}</Property>'
        for folder, stored in (("a", inside.format("A.lvlib")), ("b", inside.format("B.lvlib")),
                               ("n", "")):
            self.put(f"{folder}/C.lvclass", (
                f'<LVClass LVVersion="20008000">{stored}'
                '<Item Name="T.ctl" URL="../T.ctl"/></LVClass>').encode())
        found = self.find("A.lvlib:C.lvclass:T.ctl")
        self.assertEqual(self.paths(found), ["a/C.lvclass"])
        self.assertEqual(found["rows"][0]["names"], ["A.lvlib:C.lvclass:T.ctl"])
        self.assertEqual(self.undecided(found), [("n/C.lvclass", "partial-name")])
        found = self.find("C.lvclass:T.ctl")
        self.assertEqual(self.paths(found), ["n/C.lvclass"])
        self.assertEqual(self.undecided(found), [("a/C.lvclass", "partial-name"),
                                                 ("b/C.lvclass", "partial-name")])

    def test_members(self):
        self.put("P.lvproj", b'<Project LVVersion="20008000"><Item Name="My Computer">'
                             b'<Item Name="T.ctl" URL="../x/T.ctl"/><Item Name="t.ctl"/>'
                             b'<Item Name="T.ctl" URL="../Other.ctl"/></Item></Project>')
        found = self.find("T.ctl")
        self.assertEqual(self.uses(found, "P.lvproj"), [
            {"kind": "member", "at": "/Project/Item[1]/Item[1]/@URL"},
            {"kind": "member", "at": "/Project/Item[1]/Item[2]/@Name"}])
        self.assertEqual(found["rows"][0]["names"], ["T.ctl"])
        self.assertEqual(self.paths(self.find("P.lvproj:T.ctl")), [])

    def test_a_stored_name_outside_ascii(self):
        self.put("u.vi", vi(vctp(typedef("Ü.ctl".encode("utf-8")))))
        self.put("w.vi", vi(vctp(typedef("Ü.ctl".encode("cp1252")))))
        found = self.find("Ü.ctl")
        self.assertEqual(self.paths(found), ["u.vi", "w.vi"])
        self.assertEqual(found["names"], [{"name": "Ü.ctl", "files": 2, "definitions": 0}])


def separate_users(root, asked):
    """Test-side search of well-formed files: `{relative path: {first index per name} or set of
    member locators}`, with no function of the product."""
    want = [p.lower() for p in asked.split(":")]

    def same(parts):
        parts = [p.lower() for p in parts]
        return parts == want if len(want) > 1 else parts[-1] == want[0]

    users = {}
    for path in root.rglob("*"):
        if path.is_dir():
            continue
        raw = path.read_bytes()
        hits = []
        if path.suffix in (".vi", ".ctl"):
            _, blocks = rsrc.parse_blocks(raw)
            (_, _, off, length), = [b for b in blocks if b[0] == "VCTP"]
            data = zlib.decompress(raw[off + 4:off + length])
            pos, names = 4, {}
            for index in range(struct.unpack(">I", data[:4])[0]):
                size, code = struct.unpack(">H", data[pos:pos + 2])[0], data[pos + 3]
                if code == 0xF1:
                    count = struct.unpack(">I", data[pos + 8:pos + 12])[0]
                    at, parts = pos + 12, []
                    for _ in range(count):
                        parts.append(data[at + 1:at + 1 + data[at]].decode("ascii"))
                        at += 1 + data[at]
                    if same(parts):
                        names.setdefault(":".join(parts), index)
                pos += size
            hits = sorted(names.values())
        else:
            tree = ET.fromstring(raw)
            for n, node in enumerate(tree.findall("Item"), 1):
                leaf = node.get("URL").rsplit("/", 1)[-1]
                if same([path.name, leaf]):
                    hits.append(f"/{tree.tag}/Item[{n}]/@URL")
        if hits:
            users[path.relative_to(root).as_posix()] = hits
    return users


class SeparateParse(Tree):
    def test_the_users_of_a_built_tree(self):
        a, b, c = (b"A.lvlib", b"T.ctl"), (b"B.lvlib", b"T.ctl"), (b"A.lvlib", b"U.ctl")
        kinds = [typedef(*a), typedef(*b), typedef(*c), tl.desc(0x03)]
        combos = [(0,), (1,), (2,), (3,), (3, 0, 2), (1, 0, 0), (2, 1), (3, 3, 1, 2, 0)]
        for n, combo in enumerate(combos):
            self.put(f"d{n % 3}/f{n}.vi", vi(vctp(*[kinds[i] for i in combo])))
        member = '<Item Name="{0}" URL="../{0}"/>'
        for name, items in (("A.lvlib", ["U.ctl", "T.ctl"]), ("B.lvlib", ["T.ctl"]),
                            ("Z.lvlib", ["T.ctl"])):
            self.put(f"lib/{name}", ('<Library LVVersion="20008000">'
                                     + "".join(map(member.format, items)) + "</Library>").encode())
        for asked in ("A.lvlib:T.ctl", "B.lvlib:T.ctl", "T.ctl", "A.lvlib:U.ctl", "Q.ctl"):
            with self.subTest(asked):
                found = self.find(asked)
                got = {row["path"]: [use["at"] for use in row["uses"]] for row in found["rows"]}
                self.assertEqual(got, separate_users(self.root, asked))
        self.assertEqual(collections.Counter(
            use["kind"] for row in self.find("T.ctl")["rows"] for use in row["uses"]),
            {"type-list": 8, "member": 3})


if __name__ == "__main__":
    unittest.main()
