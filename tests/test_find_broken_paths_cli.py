"""`find-paths-broken-by-move` (reader slice 40) on built trees: these tests never skip.

Contract C: docs/research/0339-reading-slice40-measurements.md. Expected values come from C's
`## Test values` 3 to 6, from its rules applied to files packed here, and from a parse written here
that really moves the file in a copy of the tree; never from the output of the command under test.
No LabVIEW was run.
"""
import io
import json
import os
import pathlib
import shutil
import struct
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

import read_support as rs
import rsrc_support as rsrc
from test_find_needed_files_cli import items, link, sha
from test_find_typedef_users_cli import Tree, links, run_read_only

from lvagent import brokenpaths, neededfiles, typedefusers

COMMAND = "find-paths-broken-by-move"
KEYS = ["moved", "complete", "files_read", "bytes_read", "counts", "total_rows", "offset", "limit",
        "returned", "next_offset", "rows", "not_decoded", "not_read", "already_broken",
        "undecided_inside", "case_only", "unresolved", "not_followed", "skipped"]
ROW_KEYS = ["direction", "file", "sha256", "stored", "locators", "locators_total", "before",
            "after", "url_after"]


def vi(*paths):
    """A VI with one linker entry per stored path, given as `/`-joined parts."""
    return rsrc.build([links(*[link([p.encode() for p in path.split("/")])
                               for path in paths])])


def lib(*urls):
    return items(*urls, root="Library")


def missing(path):
    return {"state": "missing", "reason": None, "path": path}


def url_at(n, root="Library"):
    return {"command": "read-xml-values", "locator": f"/{root}/Item[{n}]/@URL"}


def link_at(n):
    return {"command": "read-link-entries", "offset": n}


def state_of(root):
    return sorted((str(p.relative_to(root)), p.lstat().st_mode, p.lstat().st_mtime_ns,
                   p.read_bytes() if p.is_file() and not p.is_symlink() else None)
                  for p in [root, *root.rglob("*")] if p != root)


class Built(Tree):
    def write(self, path, data):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def run_it(self, old, new, *more, code=0, root=None):
        before = state_of(self.root)
        got, out = run_read_only(self, [COMMAND, str(root or self.root), old, new, *more])
        self.assertEqual(state_of(self.root), before)
        result = json.loads(out)
        self.assertEqual(got, code, result["message"])
        return result

    def broken(self, old, new, *more):
        result = self.run_it(old, new, *more)
        self.assertEqual((result["status"], result["message"]), (
            "read", "stored paths compared before and after the move; see complete, not_read "
                    "and limits"))
        broken = result["broken_paths"]
        self.assertEqual(list(broken), KEYS)
        for row in broken["rows"]:
            self.assertEqual(list(row), ROW_KEYS)
        return broken

    def brief(self, broken):
        return [(r["direction"], r["file"], r["stored"], r["before"], r["after"], r["url_after"])
                for r in broken["rows"]]


class Values(Built):
    """C `## Test values`, built trees 3 to 6."""

    def test_the_linker_entries_are_those_of_the_contract(self):
        self.assertEqual(link([b"", b"t.vi"]).hex(),
                         "00025444434300000001505448300000000a000100020004742e7669")
        self.assertEqual(link([b"", b"", b"a", b"s.vi"]).hex(),
                         "00025444434300000001505448300000000d000100040000016104732e7669")

    def test_3_namesake(self):
        self.write("a/s.vi", vi("/t.vi"))
        self.write("a/t.vi", vi())
        self.write("b/t.vi", vi())
        self.write("p.lvlib", lib("../a/s.vi"))
        broken = self.broken("a/s.vi", "b/s.vi")
        self.assertEqual(self.brief(broken), [
            ("to_moved", "p.lvlib", "../a/s.vi", "a/s.vi", missing("a/s.vi"), "../b/s.vi"),
            ("inside", "a/s.vi", "/t.vi", "a/t.vi",
             {"state": "in tree", "reason": None, "path": "b/t.vi"}, None)])
        self.assertEqual([(r["sha256"], r["locators"], r["locators_total"])
                          for r in broken["rows"]],
                         [(sha(lib("../a/s.vi")), [url_at(1)], 1),
                          (sha(vi("/t.vi")), [link_at(0)], 1)])
        self.assertEqual(broken["moved"],
                         {"from": "a/s.vi", "to": "b/s.vi", "sha256": sha(vi("/t.vi"))})
        self.assertEqual(broken["counts"], {"to_moved": 1, "inside": 1})
        self.assertEqual((broken["complete"], broken["files_read"], broken["bytes_read"]),
                         (True, 4, len(vi("/t.vi") + vi() + vi() + lib("../a/s.vi"))))
        self.assertFalse((self.root / "b/s.vi").exists())

    def test_4_already_broken(self):
        self.write("a/s.vi", vi("/gone.vi"))
        self.write("p.lvlib", lib("../b/s.vi", "../gone.vi", "../A/s.vi"))
        broken = self.broken("a/s.vi", "b/s.vi")
        self.assertEqual(self.brief(broken), [
            ("to_moved", "p.lvlib", "../A/s.vi", "a/s.vi", missing("a/s.vi"), "../b/s.vi")])
        self.assertEqual(broken["rows"][0]["locators"], [url_at(3)])
        self.assertEqual(broken["already_broken"],
                         {"total": 1, "returned": 1, "rows": ["/gone.vi"]})

    def test_5_breaks_nothing(self):
        self.write("a/s.vi", vi("<vilib>/x.vi"))
        self.write("a/t.vi", vi())
        self.write("p.lvlib", lib("../a/t.vi"))
        broken = self.broken("a/s.vi", "b/s.vi")
        self.assertEqual((broken["total_rows"], broken["rows"], broken["next_offset"]),
                         (0, [], None))

    def test_6a_case_only(self):
        self.write("a/s.vi", vi())
        self.write("p.lvlib", lib("../a/s.vi"))
        broken = self.broken("a/s.vi", "a/S.vi")
        self.assertEqual((broken["rows"], broken["case_only"]), ([], 1))

    def test_6b_self_path_and_character(self):
        self.write("a/s.vi", vi("//a/s.vi"))
        self.write("p.lvlib", lib("../a/s.vi"))
        broken = self.broken("a/s.vi", "b/c/s#.vi")
        self.assertEqual(self.brief(broken), [
            ("to_moved", "p.lvlib", "../a/s.vi", "a/s.vi", missing("a/s.vi"), None),
            ("inside", "a/s.vi", "//a/s.vi", "a/s.vi", missing("b/a/s.vi"), None)])


class Rules(Built):
    def test_url_after_characters(self):
        self.write("a.vi", vi())
        self.write("p.lvlib", lib("../a.vi"))
        for new, url in (("d/x (1)&_-.vi", "../d/x (1)&_-.vi"), ("d/x#.vi", None),
                         ("d/x%.vi", None), ("d/x\u00e4.vi", None), ("d/x+.vi", None)):
            with self.subTest(new):
                row, = self.broken("a.vi", new)["rows"]
                self.assertEqual((row["url_after"], row["after"]), (url, missing("a.vi")))

    def test_a_path_into_a_container_and_the_containing_library(self):
        prop = '<Property Name="NI.Lib.ContainingLibPath" Type="Str">../L.lvlib</Property>\n'
        self.write("c/X.lvclass", items("../X.ctl", extra=prop, root="LVClass"))
        self.write("c/L.lvlib", lib("../X.lvclass/X.ctl"))
        self.write("c/m.vi", vi("/X.lvclass/X.ctl"))
        broken = self.broken("c/X.lvclass", "c/d/X.lvclass")
        self.assertEqual(self.brief(broken), [
            ("to_moved", "c/L.lvlib", "../X.lvclass/X.ctl", "c/X.lvclass",
             missing("c/X.lvclass/X.ctl"), "../d/X.lvclass/X.ctl"),
            ("to_moved", "c/m.vi", "/X.lvclass/X.ctl", "c/X.lvclass",
             missing("c/X.lvclass/X.ctl"), None),
            ("inside", "c/X.lvclass", "../L.lvlib", "c/L.lvlib",
             missing("c/d/L.lvlib"), "../../L.lvlib")])
        self.assertEqual(broken["rows"][2]["locators"], [
            {"command": "read-xml-values", "locator": "/LVClass/Property[1]/text()"}])
        self.assertEqual(broken["counts"], {"to_moved": 2, "inside": 1})

    def test_one_row_per_file_and_stored_path_with_32_locators(self):
        self.write("a.vi", vi())
        self.write("p.lvlib", lib(*["../a.vi"] * 40))
        self.write("m.vi", vi("/a.vi", "/a.vi"))
        broken = self.broken("a.vi", "d/a.vi")
        self.assertEqual([(r["file"], r["locators_total"]) for r in broken["rows"]],
                         [("m.vi", 2), ("p.lvlib", 40)])
        self.assertEqual(broken["rows"][0]["locators"], [link_at(0), link_at(1)])
        self.assertEqual(broken["rows"][1]["locators"], [url_at(n) for n in range(1, 33)])

    def test_order_and_pages(self):
        self.write("s/a.vi", vi("/z.vi", "/b.vi"))
        self.write("s/z.vi", vi())
        self.write("s/b.vi", vi())
        for name in ("z.vi", "B.vi", "m.vi"):
            self.write(name, vi("/s/a.vi"))
        wanted = [("to_moved", "B.vi", "/s/a.vi"), ("to_moved", "m.vi", "/s/a.vi"),
                  ("to_moved", "z.vi", "/s/a.vi"), ("inside", "s/a.vi", "/b.vi"),
                  ("inside", "s/a.vi", "/z.vi")]
        got, offset = [], 0
        while offset is not None:
            broken = self.broken("s/a.vi", "t/a.vi", "--limit", "2", "--offset", str(offset))
            self.assertEqual((broken["total_rows"], broken["offset"], broken["limit"],
                              broken["returned"]), (5, offset, 2, len(broken["rows"])))
            self.assertEqual(broken["counts"], {"to_moved": 3, "inside": 2})
            got += [(r["direction"], r["file"], r["stored"]) for r in broken["rows"]]
            offset = broken["next_offset"]
        self.assertEqual(got, wanted)
        self.assertEqual(self.broken("s/a.vi", "t/a.vi", "--offset", "9")["rows"], [])
        self.assertEqual(self.broken("s/a.vi", "t/a.vi")["limit"], 100)

    def test_an_other_suffix_has_no_inside_rows(self):
        self.write("d/x.txt", b"../p.lvlib")
        self.write("p.lvlib", lib("../d/x.txt"))
        broken = self.broken("d/x.txt", "x.txt")
        self.assertEqual(broken["moved"], {"from": "d/x.txt", "to": "x.txt", "sha256": None})
        self.assertEqual(self.brief(broken), [
            ("to_moved", "p.lvlib", "../d/x.txt", "d/x.txt", missing("d/x.txt"), "../x.txt")])
        self.assertEqual((broken["files_read"], broken["counts"]),
                         (1, {"to_moved": 1, "inside": 0}))

    def test_undecided_after_the_move(self):
        self.write("a/s.vi", vi("/t.vi"))
        self.write("a/t.vi", vi())
        self.write("b/T.vi", vi())
        self.write("b/t.VI", vi())
        row, = self.broken("a/s.vi", "b/s.vi")["rows"]
        self.assertEqual(row["after"], {
            "state": "undecided", "reason": "several names differ only in case", "path": None})

    def test_an_undecided_path_of_old_is_not_called_broken(self):
        self.write("root/a/s.vi", vi("/gone.vi", "///o.vi", "//ln/t.vi", "//fold", "//c/q.vi"))
        self.write("o.vi", vi())
        for path in ("a/t.vi", "fold/k.vi", "c/Q.vi", "c/q.VI"):
            self.write(f"root/{path}", vi())
        os.symlink("a", self.root / "root/ln")
        broken = self.run_it("a/s.vi", "n/m/s.vi", root=self.root / "root")["broken_paths"]
        self.assertEqual((broken["rows"], broken["already_broken"]["rows"]), ([], ["/gone.vi"]))
        self.assertEqual(broken["undecided_inside"], {"total": 4, "returned": 4, "rows": [
            {"stored": "///o.vi", "reason": "outside the root"},
            {"stored": "//c/q.vi", "reason": "several names differ only in case"},
            {"stored": "//fold", "reason": "a folder, not a file"},
            {"stored": "//ln/t.vi", "reason": "symbolic link"}]})

    def test_unresolved_not_followed_and_skipped(self):
        self.write("a.vi", vi())
        self.write("p.lvproj", items("/C:/x.vi", "x.vi", "../../x.vi", ("Build", "../a.vi"),
                                     ("Friended VI", "../a.vi"), "/<vilib>/y.vi"))
        self.write("q.vi", rsrc.build([links(link([], 2),
                                             link(None, ident=b"H2CC"))]))
        self.write(".hidden/h.vi", vi("//a.vi"))
        os.symlink(self.root / "a.vi", self.root / "l.vi")
        broken = self.broken("a.vi", "d/a.vi")
        self.assertEqual(broken["rows"], [])
        self.assertEqual(broken["unresolved"], {
            "absolute path of the saving computer": 1, "no leading parent step": 1,
            "not a path": 1, "outside the root": 1})
        self.assertEqual(broken["not_followed"], {
            "friends": 1, "build_specifications": 1, "links_without_path": 1})
        self.assertEqual(broken["skipped"], {"symlinks": 1, "hidden_folders": 1})

    def test_unread_and_not_decoded_files_are_named(self):
        self.write("a.vi", vi())
        self.write("bad.vi", b"no")
        self.write("bad.lvlib", b"<Library")
        self.write("e.vi", rsrc.build([links(link(None))]))
        self.write("f.vi", rsrc.build([links(link(None))]))
        self.write("p.lvlib", lib("../a.vi"))
        broken = self.broken("a.vi", "d/a.vi")
        self.assertEqual((broken["complete"], broken["total_rows"], broken["files_read"]),
                         (False, 1, 6))
        self.assertEqual(broken["not_read"], {"total": 2, "returned": 2, "rows": [
            {"path": "bad.lvlib", "reason": "not-well-formed"},
            {"path": "bad.vi", "reason": "rsrc-truncated"}]})
        self.assertEqual(broken["not_decoded"]["rows"], [
            {"path": "e.vi", "kinds": ["link-without-path"]},
            {"path": "f.vi", "kinds": ["link-without-path"]}])
        with mock.patch.object(neededfiles, "MAX_SHOWN", 1):
            broken = self.broken("a.vi", "d/a.vi")
        for key in ("not_read", "not_decoded"):
            self.assertEqual((broken[key]["total"], broken[key]["returned"]), (2, 1))

    def test_an_unreadable_folder_is_named(self):
        self.write("a.vi", vi())
        self.write("e/b.vi", vi("//a.vi"))
        real = os.scandir

        def scandir(path):
            if str(path).endswith("/e"):
                raise PermissionError(path)
            return real(path)

        with mock.patch("os.scandir", scandir):
            broken = self.broken("a.vi", "d/a.vi")
        self.assertEqual(broken["not_read"]["rows"], [{"path": "e", "reason": "unreadable"}])


class Refusals(Built):
    def refused(self, old, new, reason, code, *more, **kw):
        result = self.run_it(old, new, *more, code=code, **kw)
        self.assertEqual((result["reason"], result["broken_paths"]), (reason, None))
        self.assertEqual(result["status"], "error" if code == 1 else "refused")

    def setUp(self):
        super().setUp()
        self.write("a.vi", vi())
        self.write("d/b.vi", vi())
        self.write("p.lvlib", lib("../a.vi", "../d/b.vi"))

    def test_usage(self):
        for bad in ("/a.vi", "", "..", "d/../a.vi", ".a.vi", "./a.vi", "d/.h/a.vi", "d//b.vi",
                    "d/"):
            with self.subTest(bad):
                self.refused(bad, "n.vi", "usage", 1)
                self.refused("a.vi", bad, "usage", 1)
        self.refused("a.vi", "a.vi", "usage", 1)
        for more in (("--limit", "0"), ("--limit", "201"), ("--offset", "-1")):
            self.refused("a.vi", "n.vi", "usage", 1, *more)
        self.refused("a.vi", "a.vi", "usage", 1, root=self.root / "no")  # checked before ROOT

    def test_root_and_old(self):
        os.symlink(self.root / "d", self.root / "ld")
        os.symlink(self.root / "a.vi", self.root / "lp.vi")
        self.refused("a.vi", "n.vi", "path-not-directory", 1, root=self.root / "a.vi")
        link_root = self.root.parent / "link"
        os.symlink(self.root, link_root)
        self.refused("a.vi", "n.vi", "path-not-directory", 1, root=f"{link_root}/")
        for old in ("no.vi", "d", "ld/b.vi", "lp.vi", "a.vi/x.vi", "A.vi", "no.xctl"):
            with self.subTest(old):
                self.refused(old, "n.vi", "path-not-regular-file", 1)

    def test_unsupported_family(self):
        for name in ("x.xctl", "x.XNODE", "x.lvlibp", "x.llb"):
            self.write(name, b"x")
            self.refused(name, "a.vi", "unsupported-family", 3)  # before the destination

    def test_destination_not_free(self):
        os.symlink(self.root / "d", self.root / "ld")
        for new in ("p.lvlib", "d", "d/b.vi", "p.lvlib/x.vi", "a.vi/x.vi", "ld", "ld/x.vi",
                    "D/x.vi", "D", "P.lvlib", "d/B.vi"):
            with self.subTest(new):
                self.refused("a.vi", new, "destination-not-free", 1)
        self.write("d/a.vi", vi())
        self.refused("a.vi", "d/A.vi", "destination-not-free", 1)  # OLD's name, another folder
        self.assertEqual(self.broken("a.vi", "A.vi")["total_rows"], 0)  # a case-only rename
        self.assertEqual(self.broken("a.vi", "n/m/a.vi")["total_rows"], 1)

    def test_sweep_caps(self):
        self.write("d/e/c.vi", vi())
        total = sum(len(p.read_bytes()) for p in self.root.rglob("*") if p.is_file())
        for module, name, value, reason in (
                (typedefusers, "MAX_FILES", 3, "too-many-files"),
                (typedefusers, "MAX_ENTRIES", 4, "too-many-entries"),
                (neededfiles, "MAX_ENTRIES", 1, "too-many-entries"),
                (typedefusers, "MAX_DEPTH", 1, "folder-too-deep"),
                (typedefusers, "MAX_TOTAL", total - 1, "total-too-large"),
                (brokenpaths, "MAX_ROWS", 0, "too-many-rows")):
            with self.subTest(name=name, module=module.__name__), \
                    mock.patch.object(module, name, value):
                self.refused("a.vi", "n.vi", reason, 2)
        with mock.patch.object(typedefusers, "MAX_TOTAL", total):
            self.assertEqual(self.broken("a.vi", "n.vi")["files_read"], 4)

    def test_old_that_cannot_be_read(self):
        self.write("bad.lvlib", b"<Library")
        self.write("bad.vi", b"no")
        self.refused("bad.lvlib", "n.lvlib", "not-well-formed", 2)
        self.refused("bad.vi", "n.vi", "rsrc-truncated", 2)
        self.write("big.vi", vi() + bytes(4096))
        with mock.patch.object(typedefusers, "MAX_FILE", 1024):
            self.refused("big.vi", "n.vi", "file-too-large", 2)
            self.assertEqual(self.broken("a.vi", "n.vi")["not_read"]["rows"][-1],
                             {"path": "big.vi", "reason": "file-too-large"})
        with mock.patch.object(neededfiles, "_binary", side_effect=ValueError):
            self.refused("a.vi", "n.vi", "internal", 2)

    def test_a_folder_that_cannot_be_listed(self):
        real = os.scandir

        def scandir(path):
            if str(path).endswith("/d"):
                raise PermissionError(path)
            return real(path)

        with mock.patch("os.scandir", scandir):
            self.refused("d/b.vi", "n.vi", "unreadable", 2)
            self.refused("a.vi", "d/n.vi", "destination-not-free", 1)

    def test_the_command_is_offered(self):
        self.assertIn(COMMAND, rs.offered_commands())


def stored_paths(data, suffix):
    """`(stored text, steps)` of the relative paths in `data`; None is one step up."""
    if suffix in (".lvproj", ".lvlib", ".lvclass"):
        root = ET.fromstring(data)
        texts = [item.get("URL") for item in root.iter("Item") if item.get("URL")]
        texts += [p.text for p in root.findall("Property")
                  if p.get("Name") == "NI.Lib.ContainingLibPath" and p.text]
        for text in texts:
            parts = text.split("/")
            if parts[0] == "..":
                yield text, [None if p == ".." else p for p in parts]
        return
    at = data.find(b"PTH0")
    while at >= 0:
        length, = struct.unpack_from(">I", data, at + 4)
        body = io.BytesIO(data[at + 8:at + 8 + length])
        if length >= 4:
            ptype, count = struct.unpack(">HH", body.read(4))
            parts = [body.read(body.read(1)[0]).decode() for _ in range(count)]
            if ptype == 1 and len(parts) > 1 and parts[0] == "":
                yield "/".join(parts), [p or None for p in parts]
        at = data.find(b"PTH0", at + 4)


def follow(source, steps, is_file):
    """The file that `steps` stored in `source` lead to, else None."""
    wanted = source.split("/")
    for step in steps:
        if step is None:
            if not wanted:
                return None
            wanted.pop()
        else:
            wanted.append(step)
    for end in range(1, len(wanted) + 1):
        if is_file("/".join(wanted[:end])):
            return "/".join(wanted[:end])
    return None


def second_reading(root, old, new, is_file_after):
    """The `(file, stored)` that the move breaks, by this file's own parse."""
    root, found = pathlib.Path(root), set()
    for path in root.rglob("*"):
        suffix = path.suffix.lower()
        if suffix not in (".lvproj", ".lvlib", ".lvclass", ".vi", ".vim", ".vit", ".ctl", ".ctt"):
            continue
        source = path.relative_to(root).as_posix()
        for stored, steps in stored_paths(path.read_bytes(), suffix):
            target = follow(source, steps, lambda p: (root / p).is_file())
            if target is None or (source != old and target != old):
                continue
            after = follow(new if source == old else source, steps, is_file_after)
            if after != (new if target == old else target):
                found.add((source, stored))
    return found


class OwnParse(Built):
    def test_one_tree_against_a_really_moved_copy(self):
        prop = '<Property Name="NI.Lib.ContainingLibPath" Type="Str">../../L.lvlib</Property>\n'
        self.write("L.lvlib", lib("../a/b/C.lvclass", "../a/s.vi", "../a/t.vi", "../gone.vi"))
        self.write("a/b/C.lvclass", items("../m.vi", "../../s.vi", extra=prop, root="LVClass"))
        self.write("a/b/m.vi", vi("/C.lvclass/C.ctl", "//s.vi", "//t.vi", "///L.lvlib"))
        self.write("a/s.vi", vi("/t.vi", "/b/C.lvclass", "//L.lvlib", "/gone.vi",
                                "<vilib>/x.vi"))
        self.write("a/t.vi", vi("/s.vi"))
        self.write("x/y/t.vi", vi("/s.vi"))
        self.write("p.lvproj", items("../a/s.vi", "../x/y/t.vi", "/C:/s.vi"))
        for old, new in (("a/s.vi", "x/y/s.vi"), ("a/s.vi", "a/renamed.vi"),
                         ("a/b/C.lvclass", "a/C.lvclass"), ("L.lvlib", "a/b/L.lvlib")):
            with self.subTest(old=old, new=new):
                copy = self.root.parent / "moved"
                shutil.rmtree(copy, ignore_errors=True)
                shutil.copytree(self.root, copy)
                (copy / new).parent.mkdir(parents=True, exist_ok=True)
                os.rename(copy / old, copy / new)
                wanted = second_reading(self.root, old, new, lambda p: (copy / p).is_file())
                self.assertTrue(wanted)
                rows = self.broken(old, new)["rows"]
                self.assertEqual({(r["file"], r["stored"]) for r in rows}, wanted)


if __name__ == "__main__":
    unittest.main()
