"""`find-needed-files`: the links of embedded VIs (VINS) and the paths in VITS and HLPP.

Contracts S (docs/research/0340-reading-slice41-measurements.md) and M
(docs/research/0342-vits-hlpp-measurements.md). Expected values are their `## Test values`, their
rules applied to files packed here, and a parse written here; never the output of the command.
No LabVIEW was run.
"""
import collections
import hashlib
import json
import os
import pathlib
import struct
import unittest

import rsrc_support as rsrc
from test_find_needed_files_cli import Built, link, u32
from test_find_typedef_users_cli import links, run_read_only

from lvagent import neededfiles

S0 = bytes.fromhex("0000000104692e7669").ljust(260, b"\0")
# M `## Test values` 6
V = bytes.fromhex(
    "00000001000000017400000031200080000000000100080032ffffffff00010000505448300000001100000002"
    "073c76696c69623e04612e766900000000")
H = bytes.fromhex("505448300000001400000002093c68656c706469723e05622e63686d")
BAD_VALUE = bytes.fromhex(
    "000000020000000362616400000031200080000000000100080032ffffffff0001000050544830000000110000"
    "0002073c76696c69623e047a2e766900000001000000017400000031200080000000000100080032ffffffff00"
    "010000505448300000001100000002073c76696c69623e04612e766900000000")
RELATIVE = bytes.fromhex(
    "0000000200000001740000002c200080000000000100080032ffffffff00010000505448300000000c00010002"
    "016405722e706e6700000000000000016500000024200080000000000100080032ffffffff0001000050544830"
    "000000040000000000000000")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def embedded():
    """S `I`."""
    return rsrc.build([links(link([b"<vilib>", b"a.vi"]), link([b"", b"b.vi"]),
                             link([b""], ident=b"IVOV"))])


def host(inner, *more, entries=()):
    """S `H(x)`, with optional further blocks and host link records."""
    return rsrc.build([links(link([b"i.vi"], ident=b"IUVI"), *entries), ("VINS", 0, S0),
                       ("VINS", 1, inner), *more])


def path(*parts, ptype=0):
    body = struct.pack(">HH", ptype, len(parts)) + b"".join(bytes([len(p)]) + p for p in parts)
    return b"PTH0" + u32(len(body)) + body


def value(data, code=0x32, attributes=0):
    """One flattened variant of one descriptor."""
    return (u32(0x20008000) + u32(1) + struct.pack(">HBB", 8, 0, code) + b"\xff" * 4
            + struct.pack(">HH", 1, 0) + data + u32(attributes))


def tags(*pairs):
    return u32(len(pairs)) + b"".join(u32(len(n)) + n + u32(len(v)) + v for n, v in pairs)


class Embedded(Built):
    def one(self, data):
        self.put(**{"h.vi": data})
        return self.needed("h.vi")

    def rows(self, needed):
        return [(r["state"], r["path"], r["reason"]) for r in needed["rows"]]

    def kinds(self, needed):
        return [k for row in needed["not_decoded"]["rows"] for k in row["kinds"]]

    def test_the_fixtures_are_those_of_the_contracts(self):
        self.assertEqual((len(embedded()), sha(embedded())), (220,
                         "e52532e6178c560f4c6b0bb26884165cae958b338df84759cc5bf3c9ad86688e"))
        good = rsrc.build([("VITS", 0, V), ("HLPP", 0, H)])
        self.assertEqual((len(good), sha(good)), (252,
                         "c92f8d98858d94df09ff3771d9c798057be386f4e179f3a52a0163fc5c707e9e"))
        self.assertEqual(V, tags((b"t", value(path(b"<vilib>", b"a.vi")))))
        self.assertEqual(H, path(b"<helpdir>", b"b.chm"))

    def test_the_links_of_an_embedded_vi(self):
        data = host(embedded())
        needed = self.one(data)
        self.assertEqual((needed["complete"], needed["not_followed"]["links_without_path"]),
                         (True, 0))
        self.assertEqual(self.rows(needed), [
            ("undecided", "/b.vi", "relative path in an embedded VI"),
            ("LabVIEW", "<vilib>/a.vi", None)])
        where = {"name": "i.vi", "offset": 344, "length": 220, "sha256": sha(embedded())}
        self.assertEqual([r["needed_by"] for r in needed["rows"]], [
            {"path": "h.vi", "sha256": sha(data), "embedded_vi": where, "entry": 1},
            {"path": "h.vi", "sha256": sha(data), "embedded_vi": where, "entry": 0}])
        self.assertEqual([r["distance"] for r in needed["rows"]], [1, 1])
        self.assertEqual(data[344:564], embedded())

    def test_an_embedded_vi_that_cannot_be_read(self):
        for inner in (embedded()[:32], bytes.fromhex("6e6f742061205649")):
            data = host(inner)
            needed = self.one(data)
            self.assertIs(needed["complete"], False)
            self.assertEqual(needed["not_decoded"]["rows"],
                             [{"path": "h.vi", "kinds": ["embedded-vi"]}])
            self.assertEqual(self.rows(needed),
                             [("undecided", "i.vi", "no leading parent step")])
            self.assertEqual(needed["rows"][0]["needed_by"], {
                "path": "h.vi", "sha256": sha(data),
                "command": "read-link-entries", "offset": 0})

    def test_a_vins_block_that_does_not_fit(self):
        inner = embedded()
        head = links(link([b"i.vi"], ident=b"IUVI"))
        for blocks in ([("VINS", 0, S0)],
                       [("VINS", 1, inner)],
                       [("VINS", 0, S0), ("VINS", 2, inner)],
                       [("VINS", 0, S0), ("VINS", 1, inner), ("VINS", 2, inner)],
                       [("VINS", 0, S0[:256]), ("VINS", 1, inner)],
                       [("VINS", 0, u32(2) + S0[4:]), ("VINS", 1, inner)],
                       [("VINS", 0, u32(1) + bytes(256)), ("VINS", 1, inner)],
                       [("VINS", 0, S0[:-1] + b"x"), ("VINS", 1, inner)]):
            needed = self.one(rsrc.build([head, *blocks]))
            self.assertEqual(self.kinds(needed), ["embedded-vi"])
            self.assertEqual(self.rows(needed),
                             [("undecided", "i.vi", "no leading parent step")])

    def test_an_embedded_vi_whose_link_records_do_not_decode(self):
        inner = rsrc.build([("LIvi", 0, b"\x00\x01LVIN\xff\xff\xff\xff")])
        needed = self.one(host(inner, entries=[link([b"<vilib>", b"h.vi"])]))
        self.assertEqual(self.kinds(needed), ["embedded-vi"])
        self.assertEqual(self.rows(needed), [("undecided", "i.vi", "no leading parent step"),
                                             ("LabVIEW", "<vilib>/h.vi", None)])

    def test_a_vins_block_inside_an_embedded_vi_is_not_opened(self):
        deepest = rsrc.build([links(link([b"<vilib>", b"deep.vi"]))])
        for nested in (rsrc.build([links()]), deepest):
            inner = rsrc.build([links(link([b"<vilib>", b"a.vi"])), ("VINS", 0, S0),
                                ("VINS", 1, nested)])
            needed = self.one(host(inner))
            self.assertEqual(self.rows(needed), [("LabVIEW", "<vilib>/a.vi", None)])
            self.assertEqual((needed["complete"], self.kinds(needed)), (False, ["embedded-vi"]))
            if len(nested) < len(deepest):
                self.assertEqual(needed["rows"][0]["needed_by"]["embedded_vi"]["length"], 628)

    def test_the_link_rules_of_an_embedded_vi(self):
        inner = rsrc.build([links(
            link([b"C", b"a.vi"], ptype=0), link([b"x", b"y.vi"]), link(None, ident=b"H2CC"),
            link(None), link([b""]))])
        needed = self.one(host(inner))
        self.assertEqual(self.rows(needed), [
            ("undecided", "C/a.vi", "absolute path of the saving computer"),
            ("undecided", "x/y.vi", "relative path in an embedded VI")])
        self.assertEqual(needed["not_followed"]["links_without_path"], 1)
        self.assertEqual(self.kinds(needed), ["link-without-path"])
        unparsed = rsrc.build([links(link([b""]) + b"PTH0\x00")])
        self.assertIn("link-path-unparsed", self.kinds(self.one(host(unparsed))))
        # the owner link is skipped in an embedded file only
        owner = rsrc.build([links(link([b""], ident=b"IVOV"))])
        self.assertEqual(self.kinds(self.one(owner)), ["link-without-path"])

    def test_tags_and_the_help_path(self):
        data = rsrc.build([("VITS", 0, V), ("HLPP", 0, H)])
        needed = self.one(data)
        self.assertIs(needed["complete"], True)
        self.assertEqual(self.rows(needed), [("LabVIEW", "<helpdir>/b.chm", None),
                                             ("LabVIEW", "<vilib>/a.vi", None)])
        by = {"path": "h.vi", "sha256": sha(data)}
        self.assertEqual([list(r["needed_by"].items()) for r in needed["rows"]], [
            list({**by, "block": "HLPP", "byte_offset": 104}.items()),
            list({**by, "block": "VITS", "tag": "t", "byte_offset": 69}.items())])

    def test_cut_blocks(self):
        needed = self.one(rsrc.build([("VITS", 0, V[:-1]), ("HLPP", 0, H[:-1])]))
        self.assertEqual((needed["rows"], needed["complete"]), ([], False))
        self.assertEqual(self.kinds(needed), ["help-path-unread", "vits-unread"])

    def test_a_bad_value_keeps_the_other_tags(self):
        needed = self.one(rsrc.build([("VITS", 0, BAD_VALUE)]))
        self.assertEqual(self.rows(needed), [("LabVIEW", "<vilib>/a.vi", None)])
        self.assertEqual(needed["rows"][0]["needed_by"]["byte_offset"], 129)
        self.assertEqual(self.kinds(needed), ["vits-unread"])

    def test_relative_and_empty_paths(self):
        needed = self.one(rsrc.build([("VITS", 0, RELATIVE)]))
        self.assertEqual(self.rows(needed),
                         [("undecided", "d/r.png", "relative path in a tag or help path")])
        self.assertEqual((needed["rows"][0]["stored"], needed["rows"][0]["needed_by"]["tag"],
                          needed["rows"][0]["needed_by"]["byte_offset"], needed["complete"]),
                         ("d/r.png", "t", 69, True))
        for empty in (path(), path(b""), path(ptype=2), b"PTH0" + u32(0)):
            needed = self.one(rsrc.build([("VITS", 0, tags((b"t", value(empty)))),
                                          ("HLPP", 0, empty)]))
            self.assertEqual((needed["rows"], needed["complete"],
                              needed["not_followed"]["links_without_path"]), ([], True, 0))

    def test_an_absolute_path_is_listed_and_not_followed(self):
        self.put(**{"a.vi": rsrc.build([links()])})
        needed = self.one(rsrc.build([("HLPP", 0, path(b"C", b"a.vi"))]))
        self.assertEqual(self.rows(needed),
                         [("undecided", "C/a.vi", "absolute path of the saving computer")])
        self.assertEqual(needed["files_read"], 1)

    def test_the_tags_of_an_embedded_vi(self):
        inner = rsrc.build([("VITS", 0, V)])
        needed = self.one(host(inner))
        self.assertEqual(self.rows(needed), [("LabVIEW", "<vilib>/a.vi", None)])
        need = needed["rows"][0]["needed_by"]
        self.assertEqual(list(need), ["path", "sha256", "embedded_vi", "block", "tag",
                                      "byte_offset"])
        self.assertEqual((need["embedded_vi"]["offset"], need["embedded_vi"]["length"],
                          need["block"], need["tag"], need["byte_offset"]),
                         (344, 188, "VITS", "t", 69))

    def test_a_bad_block_inside_keeps_the_link_records(self):
        inner = rsrc.build([links(link([b"<vilib>", b"a.vi"])), ("VITS", 0, b"x"),
                            ("HLPP", 0, b"x")])
        needed = self.one(host(inner))
        self.assertEqual(self.rows(needed), [("LabVIEW", "<vilib>/a.vi", None)])
        self.assertEqual(self.kinds(needed), ["help-path-unread", "vits-unread"])

    def test_the_order_of_the_sources(self):
        def names(*each):
            return [(b"n", value(path(b"<vilib>", n))) for n in each]

        inner = rsrc.build([
            links(link([b"<vilib>", b"3"]), link([b"<vilib>", b"4"])),
            ("VITS", 0, tags(*names(b"4", b"5"))), ("HLPP", 0, path(b"<vilib>", b"5"))])
        data = host(inner, ("HLPP", 0, path(b"<vilib>", b"2")),
                    ("VITS", 0, tags(*names(b"1", b"2"))), entries=[link([b"<vilib>", b"1"])])
        need = {r["path"][-1]: r["needed_by"] for r in self.one(data)["rows"]}
        self.assertEqual({k: (v.get("block", "link"), "embedded_vi" in v)
                          for k, v in need.items()},
                         {"1": ("link", False), "2": ("VITS", False), "3": ("link", True),
                          "4": ("link", True), "5": ("VITS", True)})

    def test_values_of_other_types(self):
        text = value(path(b"<vilib>", b"no.vi"), code=0x30)
        for code, kinds in ((0x30, []), (0xF1, ["vits-unread"])):
            needed = self.one(rsrc.build([("VITS", 0, tags(
                (b"s", value(path(b"<vilib>", b"no.vi"), code=code)),
                (b"t", value(path(b"<vilib>", b"a.vi")))))]))
            self.assertEqual(self.rows(needed), [("LabVIEW", "<vilib>/a.vi", None)])
            self.assertEqual(self.kinds(needed), kinds)
        for bad in (text[:9], u32(0x20008000) + u32(0xFFFFFFFF),
                    u32(0x20008000) + u32(1) + struct.pack(">HBB", 2, 0, 0x30)):
            needed = self.one(rsrc.build([("VITS", 0, tags((b"s", bad)))]))
            self.assertEqual((needed["rows"], self.kinds(needed)), ([], ["vits-unread"]))
        needed = self.one(rsrc.build([("VITS", 0, u32(0xFFFFFFFF))]))
        self.assertEqual(self.kinds(needed), ["vits-unread"])
        needed = self.one(rsrc.build([("HLPP", 0, path(b"<vilib>", b"a") + path(b"C"))]))
        self.assertEqual((needed["rows"], self.kinds(needed)), ([], ["help-path-unread"]))

    def test_a_long_tag_name_is_cut(self):
        needed = self.one(rsrc.build([("VITS", 0, tags(
            (b"n" * 300, value(path(b"<vilib>", b"a.vi")))))]))
        self.assertEqual(needed["rows"][0]["needed_by"]["tag"], "n" * 200)

    def test_damage_never_fails_the_run_nor_hides_a_host_reference(self):
        kept = ("LabVIEW", "<vilib>/h.vi")
        inner = rsrc.build([links(link([b"<vilib>", b"a.vi"])), ("VITS", 0, V), ("HLPP", 0, H)])
        parts = {"inner": inner, "tags": V, "help": H, "head": S0}
        for name, whole in parts.items():
            damaged = [whole[:n] for n in range(len(whole))]
            damaged += [whole[:n] + bytes([whole[n] ^ 0xFF]) + whole[n + 1:]
                        for n in range(len(whole))]
            for bytes_ in damaged:
                use = {**parts, name: bytes_}
                data = rsrc.build([
                    links(link([b"<vilib>", b"h.vi"])), ("VINS", 0, use["head"]),
                    ("VINS", 1, use["inner"]), ("VITS", 0, use["tags"]), ("HLPP", 0, use["help"])])
                facts = neededfiles._facts(data, "h.vi")
                self.assertIn(kept, [(kind, value_) for kind, value_, _, _ in facts.refs])

    def test_a_move_never_breaks_a_tag_or_an_embedded_path(self):
        inner = rsrc.build([links(link([b"", b"b.vi"]), link([b""], ident=b"IVOV")),
                            ("VITS", 0, RELATIVE)])
        self.put(**{"h.vi": host(inner, ("HLPP", 0, path(b"C", b"b.vi"))),
                    "b.vi": rsrc.build([links()]), "i.vi": rsrc.build([links()])})
        code, out = run_read_only(self, ["find-paths-broken-by-move", str(self.root), "b.vi",
                                         "x/b.vi"])
        self.assertEqual(code, 0)
        broken = json.loads(out)["broken_paths"]
        self.assertEqual((broken["rows"], broken["unresolved"], broken["complete"]), ([], {
            "absolute path of the saving computer": 1, "relative path in an embedded VI": 1,
            "relative path in a tag or help path": 1}, True))


class Corpus(unittest.TestCase):
    """S and M `## Test values` on the pinned corpus."""

    HELP = "<helpdir>/glang.chm"
    CONFIGURE = "<vilib>/express/express input/FileDialogConfig.llb/Configure File Dialog.vi"
    SOURCE = "<vilib>/express/express input/FileDialogBlock.llb/File Dialog Source.vi"
    SUB = "<vilib>/express/express input/FileDialogBlock.llb/subFile Dialog.vi"

    @classmethod
    def setUpClass(cls):
        root = os.environ.get("LABVIEW_ENVIRONMENT")
        if not root:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.root = pathlib.Path(root) / "actor-framework"

    def run_all(self, subject, sha256):
        rows, offset, first = [], 0, None
        while offset is not None:
            code, out = run_read_only(self, ["find-needed-files", str(self.root), subject,
                                             "--offset", str(offset), "--limit", "200"])
            self.assertEqual(code, 0)
            needed = json.loads(out)["needed_files"]
            first = first or needed
            rows += needed["rows"]
            offset = needed["next_offset"]
        self.assertEqual(first["subject"], {"path": subject, "sha256": sha256})
        self.assertEqual(len(rows), first["total_rows"])
        return first, rows

    def totals(self, needed):
        states = ("missing", "undecided", "in tree", "LabVIEW")
        return ([needed["counts"][s]["total"] for s in states],
                [needed["counts"][s]["direct"] for s in states])

    def second_method(self, subject, need, name):
        """The bytes a locator names, parsed here: S layout rule and the flattened path."""
        data = (self.root / subject).read_bytes()
        if "embedded_vi" in need:
            self.assertEqual(struct.unpack_from(">I", data, 32), (260,))
            where = need["embedded_vi"]
            self.assertEqual(struct.unpack_from(">I", data, 296), (where["length"],))
            self.assertEqual(where["offset"], 300)
            data = data[300:300 + where["length"]]
            self.assertEqual(sha(data), where["sha256"])
        at = need["byte_offset"]
        self.assertEqual(data[at:at + 4], b"PTH0")
        count = struct.unpack_from(">H", data, at + 10)[0]
        pos, parts = at + 12, []
        for _ in range(count):
            parts.append(data[pos + 1:pos + 1 + data[pos]].decode())
            pos += 1 + data[pos]
        self.assertEqual("/".join(parts), name)

    def express_host(self, subject, sha256, where, offsets):
        needed, rows = self.run_all(subject, sha256)
        by = {r["path"]: r for r in rows}
        for name, block, tag, at in (
                (self.HELP, "HLPP", None, offsets[0]),
                (self.CONFIGURE, "VITS", "_Wizard", offsets[1]),
                (self.SOURCE, "VITS", "_OriginalInstancePath", offsets[2])):
            need = by[name]["needed_by"]
            self.assertEqual((by[name]["state"], need["embedded_vi"], need["block"],
                              need.get("tag"), need["byte_offset"]),
                             ("LabVIEW", where, block, tag, at), name)
            self.second_method(subject, need, name)
        self.assertEqual((by[self.SUB]["needed_by"]["entry"],
                          by[self.SUB]["needed_by"]["embedded_vi"]), (1, where))
        self.assertNotIn(where["name"], by)
        return needed, rows

    def test_select_an_actor(self):
        subject = "Providers/AddActor/Support/Select an Actor.vi"
        needed, rows = self.express_host(
            subject, "b3c206c4f8d4dc7ba1ed1ac4364f25390619b5f00516c32b73e17772d6d17f35",
            {"name": "0", "offset": 300, "length": 11762, "sha256":
             "3b6964a3c5473446d8670ca8a2053dbd832fecff38e16d248f90ba4348e31197"},
            (860, 9101, 9242))
        self.assertEqual((len(rows), needed["files_read"], needed["complete"]), (87, 52, True))
        self.assertEqual(self.totals(needed), ([0, 3, 51, 33], [0, 0, 5, 7]))

    def test_create_concrete_message(self):
        subject = ("Providers/MessageMakerProvider/Support/"
                   "Create Concrete Message for Method.vi")
        needed, rows = self.express_host(
            subject, "9bd268f5a3954ab799d77c1db1d9f3a0a10d4218dd0f32a386378600a08ec1dd",
            {"name": "1", "offset": 300, "length": 11802, "sha256":
             "49c2473c932d6900951284fa2a1e383346c8110d3d924c1d6a09fa970923cba9"},
            (900, 9141, 9282))
        self.assertEqual((len(rows), needed["files_read"], needed["complete"]), (214, 154, False))
        self.assertEqual(self.totals(needed), ([0, 0, 153, 61], [0, 0, 8, 4]))
        self.assertEqual([r["kinds"] for r in needed["not_decoded"]["rows"]],
                         [["private-data-paths"]])

    def test_modify(self):
        subject = "Tooling/deployment/Modify_VIPB_Display_Information.vi"
        needed, rows = self.run_all(
            subject, "5b65527fcc68602d1341d2a741dd907196db66bc68152ca707c4f6c66322af4e")
        self.assertEqual((len(rows), needed["complete"]), (15, True))
        self.assertEqual(self.totals(needed), ([0, 0, 0, 15], [0, 0, 0, 15]))
        by = {r["path"]: r["needed_by"] for r in rows}
        base = "<vilib>/JDP Science/JSONtext/"
        self.assertEqual(by[base + "From JSON Text.vim"]["entry"], 1)
        self.assertEqual(by[base + "JSON text to Variant.vi"]["entry"], 6)
        self.assertEqual(by[base + "JSONtext.lvlib"]["entry"], 6)
        self.assertEqual(by[base + "From JSON Text.vim"]["embedded_vi"], {
            "name": "4199a0e4-84aa-42fd-b3f5-f9ce2ee7846d.vi", "offset": 300, "length": 30376,
            "sha256": "6a732a4d3a9a66981e41b09ee18d80047c4a954124241b06dfd3ad7a8672519d"})
        name = "<helpdir>/JDP Science/JSONtext Help/From JSON Text_VIM.html"
        self.assertEqual((by[name]["block"], by[name]["byte_offset"]), ("HLPP", 1976))
        self.second_method(subject, by[name], name)

    def test_a_tag_of_the_file_itself(self):
        subject = "Core/ActorFramework/Actor/Casting Utility For Actors.vim"
        needed, rows = self.run_all(
            subject, "b9e24bd166805b46c46dcb2723474035bbc1fc62f76d3ae756813fea56efd059")
        name = "<vilib>/ActorFramework/Actor/Casting Utility For Actors.vim"
        self.assertEqual([(r["state"], r["path"]) for r in rows], [("LabVIEW", name)])
        need = rows[0]["needed_by"]
        self.assertEqual((need["block"], need["tag"], need["byte_offset"], needed["complete"]),
                         ("VITS", "_OriginalInstancePath", 12862, True))
        self.second_method(subject, need, name)

    def test_an_absolute_tag_path(self):
        subject = "Core/Testing/Test Harness/Actor with Nesteds/Actor with Nesteds/Actor Core.vi"
        needed, rows = self.run_all(
            subject, "3e9f94f3470814b745567ff97ce46bd053b1c7822893923a5ff1260376f94acc")
        self.assertEqual(len(rows), 137)
        own = [r for r in rows if r["needed_by"].get("byte_offset") == 9250
               and r["needed_by"]["path"] == subject]
        self.assertEqual([(r["state"], r["reason"]) for r in own],
                         [("undecided", "absolute path of the saving computer")])
        self.assertTrue(own[0]["path"].endswith(
            "/Core/ActorFramework/Actor/Actor Core.vi"), own[0]["path"])
        self.second_method(subject, own[0]["needed_by"], own[0]["path"])

    def test_icon_data_is_not_listed(self):
        needed, rows = self.run_all(
            "Tooling/Unit tests/Text-Based VI Icon/Test Caller.vi",
            "bcad065f9d6b4b8359528dfed3699b828eaa6021d9d36fe570910232738b4214")
        self.assertEqual((len(rows), needed["complete"]), (9, True))
        self.assertEqual(collections.Counter(r["path"].endswith("Standard.png") for r in rows),
                         {False: 9})

    def test_the_offsets_of_the_missed_rows_in_the_host_files(self):
        """S `The 3 missed rows`: a byte scan of each host, without the package."""
        for subject, offsets in (
                ("Providers/AddActor/Support/Select an Actor.vi", (9542, 9401, 1160)),
                ("Providers/MessageMakerProvider/Support/"
                 "Create Concrete Message for Method.vi", (9582, 9441, 1200))):
            data = (self.root / subject).read_bytes()
            for name, at in zip((self.SOURCE, self.CONFIGURE, self.HELP), offsets):
                self.second_method(subject, {"byte_offset": at}, name)
                self.assertEqual(data[at:at + 4], b"PTH0")


if __name__ == "__main__":
    unittest.main()
