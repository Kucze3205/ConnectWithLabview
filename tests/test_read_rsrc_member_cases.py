"""M1, M2, M9 [fix] and M14-M19 [env]: `read-rsrc-member-inventory` successes (spec 0264).

M1, M2 and M9 build small zips in the test. M14-M19 read the 208 `.vi/.ctl/.vim` members of four
zip containers of the prepared cache; each skips as a whole without `LABVIEW_ENVIRONMENT`, with a
container whose hash differs from the spec's table, or (M15) without pylavi. Expected values are
the spec's `## Measurements` numbers and test-side parsers (`rsrc_support.parse_blocks`, `zipfile`
read by the test, pylavi), never the command's own output. M14-M19 show that the command
reproduces what one independent parser says about these bytes; no LabVIEW was run.
"""
import collections
import contextlib
import io
import json
import os
import pathlib
import re
import shutil
import struct
import tempfile
import unittest
import zipfile

import read_support as rs
import rsrc_support as su

from lvagent import cli

VI = su.build(su.CONTROL_BLOCKS)


class Workspace(su.MemberNoNativeClaim, unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-member-"))
        self.addCleanup(shutil.rmtree, self.tmp)

    def zip(self, entries, name="c.zip", stored=()):
        path = self.tmp / name
        path.write_bytes(su.build_member_zip(entries, stored))
        return path

    def read(self, path, index, name, member, *extra):
        argv = su.member_argv(path, index, name, None, None, member, *extra)
        return su.run_member(self, argv, [path], 0, None, "read")[1]


class Success(Workspace):
    """M1, M2."""

    def test_m1_success(self):
        path = self.zip([("a/Hello.vi", VI)])
        result = self.read(path, 0, "a/Hello.vi", VI)
        self.assertEqual((result["status"], result["reason"], result["command"]),
                         ("read", None, su.MEMBER_COMMAND))
        self.assertEqual(result["path"], str(path))
        self.assertEqual((result["sha256"], result["size"]),
                         (su.sha256_bytes(path.read_bytes()), path.stat().st_size))
        self.assertEqual(result["family"], "rsrc-binary")
        self.assertIsNone(result["gap"])
        self.assertEqual(len(VI), 232)
        self.assertEqual(result["member"],
                         {"index": 0, "path": "a/Hello.vi", "size": 232,
                          "sha256": "705b70ba77f0125e7310ea6388a1f764fa445eecb9fcffcc1f3b09b2cddb29c4",
                          "compress_type": 8, "kind": "rsrc-binary"})
        rsrc = result["rsrc"]
        self.assertEqual(rsrc["blocks"], su.expected_blocks(VI))
        self.assertEqual(rsrc["save_versions"]["distinct_raw_hex"], ["20008000", "20018007"])
        self.assertEqual(rsrc["strings"]["total_entries"], 1)
        self.assertEqual(rsrc["strings"]["entries"][0]["text"], "Hello.vi")
        self.assertEqual(rsrc["strings"]["entries"][0]["block"], "TITL")
        # the same bytes written to a file give the same `rsrc`
        disk = self.tmp / "Hello.vi"
        disk.write_bytes(VI)
        code, on_disk = su.read_inventory(disk)
        self.assertEqual((code, on_disk["rsrc"]), (0, rsrc))
        # offsets are inside the member, not the container
        self.assertEqual(rsrc["blocks"][0]["offset"], su.parse_blocks(VI)[1][0][2])

    def test_m2_names_compression_and_container_names(self):
        combos = 0
        for name in ("x.vi", "X.VI", "x.ctl", "x.vim"):
            path = self.zip([(name, VI)], f"n-{combos}.zip")
            self.assertEqual(self.read(path, 0, name, VI)["member"]["compress_type"], 8)
            combos += 1
        path = self.zip([("x.vi", VI)], "stored.zip", stored=True)
        self.assertEqual(self.read(path, 0, "x.vi", VI)["member"]["compress_type"], 0)
        combos += 1
        data = su.build_member_zip([("x.vi", VI)])
        for name in ("c.zip", "c.vip", "c.vipc", "c.docx", "c", "c.llb"):
            path = self.tmp / name
            path.write_bytes(data)
            self.assertEqual(self.read(path, 0, "x.vi", VI)["member"]["index"], 0, name)
            combos += 1
        self.assertEqual(combos, 11)


class Paging(Workspace):
    """M9."""

    def test_m9_pages_of_a_member_with_450_strings(self):
        payload = b"".join(su.pstr(f"str{i:04d}") for i in range(450))
        member = su.build([("LVSR", 0, su.version_payload(0x20008000)), ("LIbd", 0, payload)])
        path = self.zip([("p.vi", member)])
        pages = []
        for offset, limit in ((0, 200), (200, 200), (400, 200)):
            pages.append(self.read(path, 0, "p.vi", member, "--offset", str(offset), "--limit",
                                   str(limit))["rsrc"])
        self.assertEqual([p["strings"]["returned"] for p in pages], [200, 200, 50])
        self.assertEqual([p["strings"]["next_offset"] for p in pages], [200, 400, None])
        self.assertEqual({p["strings"]["total_entries"] for p in pages}, {450})
        whole = self.read(path, 0, "p.vi", member, "--limit", "1000")["rsrc"]
        self.assertEqual(sum((p["strings"]["entries"] for p in pages), []),
                         whole["strings"]["entries"])
        self.assertEqual(len(whole["strings"]["entries"]), 450)
        for key in ("container", "save_versions", "blocks"):
            self.assertEqual({json.dumps(p[key]) for p in pages + [whole]},
                             {json.dumps(whole[key])}, key)
        for offset in (450, 9999):
            beyond = self.read(path, 0, "p.vi", member, "--offset", str(offset))["rsrc"]
            self.assertEqual((beyond["strings"]["returned"], beyond["strings"]["next_offset"]),
                             (0, None))
            self.assertEqual(beyond["blocks"], whole["blocks"])


# ---- the corpus [env] ----

CONTAINERS = [  # path under actor-framework/ in os.walk order, sha256, VI members
    ("Builds/actor_framework_2024_for_2020-2.0.0.23.vip",
     "73d702c094e3a293c641357c93d4cf474f165f7b34ae389703b9e3b0fe81d5f0", 142),
    ("Documentation/Test Plan/AF Debug VAN Test Harness.zip",
     "d755a63c742f35c166a3b22d936aa7588647797bc4ec13efaeb29d4eee14affb", 12),
    ("Documentation/Test Plan/PPL Test.zip",
     "1174da0d93e00a33a26b8ea65155020abba2edfdab8a78b87cce807960272273", 4),
    ("Documentation/Test Plan/Test Harness Master.zip",
     "34b7d61d6cd82ec3f4f25e2839e070970cdda4de31242469af9557681269fe5d", 50)]
VI_SUFFIXES = (".vi", ".ctl", ".vim")


def declarations(raw):
    """Test-side `{(source, id): raw_hex}` of the LVSR/vers blocks of 4+ bytes."""
    return {(t, rid): "%08x" % struct.unpack(">I", raw[off:off + 4])[0]
            for t, rid, off, ln in su.parse_blocks(raw)[1] if t in ("LVSR", "vers") and ln >= 4}


_ROWS = []


def corpus_rows(test):
    """`[(container path, container sha, index, name, member bytes, result)]` of the 208 members.

    Cached; skips `test` as a whole without the cache or with a container that differs from the
    spec's table. Names, indices and hashes come from `zipfile` read here, not from the command.
    """
    rs.require_cache(test)
    if _ROWS:
        return _ROWS
    root = rs.cache_root()
    rows = []
    for rel, sha, count in CONTAINERS:
        path = root / rel
        if not path.is_file() or rs.sha256_file(path) != sha:
            test.skipTest(f"container {rel} is missing or differs from the spec's table")
        with zipfile.ZipFile(path) as zf:
            members = [(i, info.filename, zf.read(info)) for i, info in enumerate(zf.infolist())
                       if info.filename.lower().endswith(VI_SUFFIXES)]
        test.assertEqual(len(members), count, path.name)
        for index, name, data in members:
            argv = su.member_argv(path, index, name, sha, su.sha256_bytes(data))
            _, result = su.run_member(test, argv, [path], 0, None, "read")
            rows.append((path, sha, index, name, data, result))
    _ROWS.extend(rows)
    return _ROWS


class CorpusMembers(su.MemberNoNativeClaim, unittest.TestCase):
    """M14, M16, M17, M19: every `.vi/.ctl/.vim` member of the four containers."""

    def test_m14_members_read(self):
        rows = corpus_rows(self)
        self.assertEqual(len(rows), 208)
        self.assertEqual(collections.Counter(r[1][:8] for r in rows),
                         {"73d702c0": 142, "34b7d61d": 50, "d755a63c": 12, "1174da0d": 4})
        self.assertEqual(collections.Counter(r[3].rsplit(".", 1)[1].lower() for r in rows),
                         {"vi": 200, "ctl": 7, "vim": 1})
        majors, raws, lines = collections.Counter(), collections.Counter(), []
        blocks = strings = 0
        most_strings = 0
        for path, sha, index, name, data, result in rows:
            self.assertEqual(result["member"]["index"], index)
            self.assertEqual(result["member"]["path"], name)
            self.assertEqual(result["member"]["sha256"], su.sha256_bytes(data))
            self.assertEqual(result["member"]["size"], len(data))
            decl = declarations(data)
            lvsr, vers4 = decl[("LVSR", 0)], decl[("vers", 4)]
            majors[int(lvsr[:2])] += 1
            raws[lvsr] += 1
            block_list = su.parse_blocks(data)[1]
            lines.append(f"{sha} {index} {name} {su.sha256_bytes(data)} {len(data)} "
                         f"{len(block_list)} {lvsr} {vers4}\n")
            blocks += len(result["rsrc"]["blocks"])
            strings += result["rsrc"]["strings"]["total_entries"]
            most_strings = max(most_strings, result["rsrc"]["strings"]["total_entries"])
            self.assertEqual(result["rsrc"]["container"]["trailing_bytes"], 0, name)
        self.assertEqual(dict(majors), {13: 8, 14: 41, 15: 16, 16: 1, 20: 142})
        self.assertEqual(dict(raws), {"13008000": 8, "14008000": 41, "15006000": 12,
                                      "15008000": 4, "16008000": 1, "20008000": 142})
        self.assertEqual(len({r[4] for r in rows}), 200)
        text = "".join(lines).encode()
        self.assertEqual((len(lines), len(text)), (208, 47781))
        self.assertEqual(su.sha256_bytes(text),
                         "5e4d1cfb41a32d74ab05b2e3f6c5fc5aa3cccf0fdbc086512b71055fdd2b129c")
        self.assertEqual((blocks, strings, most_strings), (6768, 6884, 237))

    def test_m16_the_member_inventory_equals_the_disk_inventory(self):
        rows = corpus_rows(self)
        path = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-m16-"))
        self.addCleanup(shutil.rmtree, path)
        equal = 0
        for container, sha, index, name, data, _ in rows:
            argv = su.member_argv(container, index, name, sha, su.sha256_bytes(data),
                                  None, "--limit", "1000")
            _, member = su.run_member(self, argv, [container], 0, None, "read")
            disk = path / "m.vi"
            disk.write_bytes(data)
            code, on_disk = su.read_inventory(disk, None, "--limit", "1000")
            self.assertEqual(code, 0, name)
            equal += member["rsrc"] == on_disk["rsrc"]
        self.assertEqual(equal, 208)

    def test_m17_the_bound_fits_the_members(self):
        rows = corpus_rows(self)
        refused = [r for r in rows if r[5]["status"] != "read"]
        self.assertEqual(refused, [])
        most_blocks = max(len(r[5]["rsrc"]["blocks"]) for r in rows)
        self.assertEqual(most_blocks, 51)
        self.assertLess(most_blocks, 1024)
        self.assertEqual(max(b["length"] for r in rows for b in r[5]["rsrc"]["blocks"]), 21163)
        # payload plus length-word bytes hashed per member, from the test-side parse
        hashed, data_size = max((sum(ln + 4 for _, _, _, ln in su.parse_blocks(r[4])[1]),
                                 su.parse_blocks(r[4])[0]["data_size"]) for r in rows)
        self.assertEqual(hashed, 38792)
        self.assertEqual(round(100 * hashed / data_size, 2), 99.94)
        self.assertEqual(max(len(r[4]) for r in rows), 39815)
        self.assertLess(39815, 16 * 1024 * 1024)
        self.assertEqual({r[5]["member"]["compress_type"] for r in rows}, {8})

    def test_m19_duplicates_are_addressed_by_index(self):
        rows = corpus_rows(self)
        harness = [r for r in rows if r[1].startswith("34b7d61d")]
        by_index = {r[2]: r for r in harness}
        pairs = [(7, 46), (10, 49), (11, 50), (20, 92), (31, 106), (32, 107), (33, 108),
                 (34, 109)]
        for first, second in pairs:
            a, b = by_index[first], by_index[second]
            self.assertEqual(a[4], b[4])            # same bytes (test-side zipfile read)
            self.assertNotEqual(a[3], b[3])
            self.assertEqual((a[5]["member"]["index"], b[5]["member"]["index"]), (first, second))
            self.assertEqual(a[5]["rsrc"]["blocks"], b[5]["rsrc"]["blocks"])
        path, sha = by_index[7][0], by_index[7][1]
        argv = su.member_argv(path, 46, by_index[7][3], sha, su.sha256_bytes(by_index[7][4]))
        su.run_member(self, argv, [path], 2, "member-missing", "refused")


class PylaviAgreement(su.MemberNoNativeClaim, unittest.TestCase):
    """M15: per member, pylavi `Resources.load` and a replay of its offset classes."""

    def test_m15_pylavi_agrees_per_member(self):
        pfile, ptypes, _ = su.pylavi_modules(self)
        rows = corpus_rows(self)
        agree = collections.Counter()
        blocks_compared = declarations_compared = components = 0
        scratch = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-m15-"))
        self.addCleanup(shutil.rmtree, scratch)
        for _, _, index, name, raw, result in rows:
            copy = scratch / "member.vi"
            copy.write_bytes(raw)
            res = pfile.Resources.load(str(copy))
            got = result["rsrc"]["blocks"]
            header = pfile.Header().from_bytes(raw)
            off = header.metadata_offset.value + header.size()
            meta = pfile.MetadataHeader().from_bytes(raw, off)
            types = pfile.TypeList().from_bytes(raw, off + meta.size())
            theirs = []
            for entry in types:
                table = (header.metadata_offset.value + header.size() + meta.size()
                         + entry.list_offset.value)
                rlist = pfile.ResourceList(length=entry.number_of_resources())
                rlist.from_bytes(raw, table)
                for r in rlist:
                    at = header.data_offset.value + r.data_offset.value
                    length = struct.unpack(">I", raw[at:at + 4])[0]
                    theirs.append((entry.resource_type.to_string(), r.resource_id.value,
                                   at + 4, length))
            payloads = {t: res.get_resources(t) for t in res.types()}
            flat = [p for t in res.types() for p in payloads[t]]
            agree["count"] += len(got) == len(theirs) == len(flat)
            agree["types"] += list(dict.fromkeys(b["type"] for b in got)) == res.types()
            agree["ids"] += [(b["type"], b["id"]) for b in got] == [(t, i) for t, i, _, _ in theirs]
            agree["offset-length"] += ([(b["offset"], b["length"]) for b in got]
                                       == [(o, n) for _, _, o, n in theirs])
            agree["payload"] += len(flat) == len(got) and all(
                raw[b["offset"]:b["offset"] + b["length"]] == p[2] for b, p in zip(got, flat))
            versions = {}
            for typ, cls in (("LVSR", ptypes.TypeLVSR), ("vers", ptypes.Typevers)):
                for rid, _, payload in res.get_resources(typ):
                    versions[(typ, rid)] = cls().from_bytes(payload).version
            decls = result["rsrc"]["save_versions"]["declarations"]
            agree["declaration-set"] += ({(d["source"], d["id"]) for d in decls} == set(versions)
                                         and len(decls) == len(versions))
            agree["declaration-raw"] += all(
                int(d["raw_hex"], 16) == versions[(d["source"], d["id"])].value for d in decls)
            for d in decls:
                version = versions[(d["source"], d["id"])]
                m = re.fullmatch(r"(\d+)\.(\d)\.(\d)(?:([dabf])|\{(\d)\})(\d+)", d["decoded"])
                phase = "?dabf".index(m.group(4)) if m.group(4) else int(m.group(5))
                components += ((int(m.group(1)), int(m.group(2)), int(m.group(3)), phase,
                                int(m.group(6))) == (version.major(), version.minor(),
                                                     version.patch(), version.phase(),
                                                     version.build()))
            blocks_compared += len(got)
            declarations_compared += len(decls)
        self.assertEqual(dict(agree), {k: 208 for k in (
            "count", "types", "ids", "offset-length", "payload", "declaration-set",
            "declaration-raw")})
        self.assertEqual((blocks_compared, declarations_compared, components),
                         (6768, 668, 668))


class OtherMembers(su.MemberNoNativeClaim, unittest.TestCase):
    """M18: the other members of the containers."""

    def zips(self):
        """`{sha256: path}` of the 12 zip containers and the path of the `.lvlibp` file."""
        rs.require_cache(self)
        root = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"])
        zips, lvlibp = {}, []
        for repo in ("actor-framework", "pylavi"):
            for dirpath, dirnames, filenames in os.walk(root / repo):
                dirnames[:] = sorted(d for d in dirnames if d != ".git")
                for n in sorted(filenames):
                    p = pathlib.Path(dirpath) / n
                    with open(p, "rb") as f:
                        magic = f.read(4)
                    if magic == b"PK\x03\x04" or n.lower().endswith(".zip"):
                        zips[rs.sha256_file(p)] = p
                    elif n.lower().endswith(".lvlibp"):
                        lvlibp.append(p)
        if len(zips) != 12:
            self.skipTest(f"{len(zips)} zip containers found, the spec measured 12")
        return zips, lvlibp

    def names(self, path):
        with zipfile.ZipFile(path) as zf:
            return [i.filename for i in zf.infolist()]

    def command(self, path, index, name, member_sha="0" * 64):
        """`(exit code, result)` through `cli.main`, with the container's real hash."""
        argv = su.member_argv(path, index, name, rs.sha256_file(path), member_sha)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(argv)
        result = json.loads(out.getvalue())
        self.assert_rsrc_member_no_native_claim(result)
        return code, result

    def ask(self, path, index, name, code, reason):
        got, result = self.command(path, index, name)
        self.assertEqual((got, result["reason"]), (code, reason), (path.name, index, name))
        return result

    def test_m18_the_other_members_and_containers(self):
        zips, lvlibp = self.zips()
        by_prefix = {sha[:8]: p for sha, p in zips.items()}
        vip = by_prefix["73d702c0"]
        names = self.names(vip)
        mnu = [i for i, n in enumerate(names) if n.lower().endswith(".mnu")]
        self.assertEqual(mnu, [168, 169, 170, 171, 172])
        for i in mnu:
            self.assertEqual(self.ask(vip, i, names[i], 3, "unsupported-family")["family"],
                             "unknown")
        ppl = by_prefix["1174da0d"]
        libs = [i for i, n in enumerate(self.names(ppl)) if n.lower().endswith(".lvlibp")]
        self.assertEqual(libs, [5, 7, 9])
        big = by_prefix["a76c6108"]
        big_names = self.names(big)
        big_libs = [i for i, n in enumerate(big_names) if n.lower().endswith(".lvlibp")]
        self.assertEqual(big_libs, [4, 6, 8, 10, 12, 14, 16, 18])
        self.assertEqual(big.stat().st_size, 22852906)
        for path, indexes in ((ppl, libs), (big, big_libs)):
            for i in indexes:
                result = self.ask(path, i, self.names(path)[i], 3, "nested-archive")
                self.assertEqual((result["family"], result["member"]), ("archive", None))
        framework = [p for p in lvlibp if p.name == "Actor Framework.lvlibp"]
        self.assertEqual(len(framework), 1)
        self.ask(framework[0], 0, "x.vi", 2, "container-invalid")
        small = [p for p in zips.values() if p.suffix.lower() in (".vipc", ".docx", ".vsix")]
        self.assertEqual(len(small), 6)
        for p in small:
            self.assertEqual(self.ask(p, 0, self.names(p)[0], 3, "unsupported-family")["family"],
                             "unknown")
        total = internal = 0
        for p in zips.values():
            for i, n in enumerate(self.names(p)):
                _, result = self.command(p, i, n)
                total += 1
                internal += result["reason"] == "internal"
        self.assertEqual((total, internal), (554, 0))


if __name__ == "__main__":
    unittest.main()
