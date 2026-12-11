"""V1-V6b, V10b: `read-rsrc-inventory` on the owner VIs and on the prepared cache (spec 0259).

V1 and V2 [fix] use the eight owner VIs of docs/research/poc/pair/fixtures/ (hashes from
`pins.json`); V3-V6b and V10b [env] skip as a whole without `LABVIEW_ENVIRONMENT` or without
pylavi in the cache. Expected values are the spec's measured numbers and a test-side parser
(`rsrc_support.parse_blocks`), never the command's own output.
"""
import collections
import pathlib
import random
import re
import struct
import tempfile
import time
import tracemalloc
import unittest

import read_support as rs
import rsrc_support as su

from lvagent import rsrcread


def declarations_of(raw):
    """Test-side `(source, id, offset, raw_hex)` of every LVSR/vers block with 4+ bytes."""
    _, blocks = su.parse_blocks(raw)
    return [(t, rid, off, "%08x" % struct.unpack(">I", raw[off:off + 4])[0])
            for t, rid, off, ln in blocks if t in ("LVSR", "vers") and ln >= 4]


class OwnerFixtures(su.NoNativeClaim, unittest.TestCase):
    """V1 and V2 [fix]."""

    def read(self, name, sha=None, *extra):
        path = su.FIXTURES / name
        code, result = su.read_inventory(path, sha, *extra)
        return code, result, path.read_bytes()

    def test_spec_is_pinned(self):
        self.assertEqual(su.sha256_bytes(su.SPEC.read_bytes()), su.SPEC_SHA256)

    def test_v1_owner_fixtures(self):
        pinned = su.pins()
        self.assertEqual(set(pinned), set(su.OWNER))
        for name, (size, blocks, types, digest) in su.OWNER.items():
            with self.subTest(name):
                code, result, raw = self.read(name, pinned[name])
                self.assertEqual((code, result["status"], result["family"]),
                                 (0, "read", "rsrc-binary"))
                self.assertEqual((result["sha256"], result["size"]), (pinned[name], size))
                self.assert_rsrc_no_native_claim(result)
                rsrc = result["rsrc"]
                container = rsrc["container"]
                self.assertEqual(list(container), su.CONTAINER_KEYS)
                self.assertEqual(
                    (container["file_type"], container["creator"], container["format_version"],
                     container["trailing_bytes"], container["block_count"],
                     container["type_count"]), ("LVIN", "LBVW", 3, 0, blocks, types))
                self.assertEqual(len(rsrc["blocks"]), blocks)
                self.assertEqual(rsrc["blocks"], su.expected_blocks(raw))
                self.assertEqual(su.blocks_digest(rsrc["blocks"]), digest)
                fields, _ = su.parse_blocks(raw)
                self.assertEqual(container, fields)
                self.assertEqual(rsrc["strings"]["total_entries"], 0)
                self.assertEqual(rsrc["strings"]["entries"], [])
                versions = rsrc["save_versions"]
                got = [(d["source"], d["id"], d["offset"], d["raw_hex"])
                       for d in versions["declarations"]]
                self.assertEqual(got, declarations_of(raw))
                by_key = {(d["source"], d["id"]): d for d in versions["declarations"]}
                self.assertEqual(by_key[("LVSR", 0)]["raw_hex"], "26008000")
                self.assertEqual(by_key[("LVSR", 0)]["decoded"], "26.0.0f0")
                self.assertEqual(by_key[("vers", 4)]["raw_hex"], "26118001")
                self.assertEqual(by_key[("vers", 4)]["decoded"], "26.1.1f1")
                self.assertEqual(versions["distinct_raw_hex"], ["26008000", "26118001"])
                if name.endswith("-normal.vi"):
                    self.assertEqual([by_key[("vers", i)]["raw_hex"] for i in (7, 8, 9, 10)],
                                     ["26008000", "26118001", "26008000", "26118001"])
                    self.assertEqual(len(by_key), 6)
                else:
                    self.assertEqual(len(by_key), 2)

    def test_v2_save_as_control_has_the_same_block_table(self):
        control = su.FIXTURES / su.CONTROL
        raw = control.read_bytes()
        digest = su.sha256_bytes(raw)
        self.assertEqual((digest[:8], digest[-4:], len(raw)), ("8eeaa0b2", "b66b", 3927))
        self.assertNotIn(su.CONTROL, su.pins())
        code, result = su.read_inventory(control, digest)
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assert_rsrc_no_native_claim(result)
        _, other = su.read_inventory(su.FIXTURES / "constant-1-separate.vi")
        self.assertEqual(result["rsrc"]["blocks"], other["rsrc"]["blocks"])
        self.assertEqual(len(result["rsrc"]["blocks"]), 24)
        self.assertEqual(su.blocks_digest(result["rsrc"]["blocks"]), su.OWNER[
            "constant-1-separate.vi"][3])
        sizes = (other["rsrc"]["container"]["metadata_size"],
                 result["rsrc"]["container"]["metadata_size"])
        self.assertEqual(sizes, (847, 855))
        self.assertEqual(other["rsrc"]["container"]["data_size"],
                         result["rsrc"]["container"]["data_size"])


# The 36 strings of `Actor Core.vi`: block table order (LIBN, LIvi, STRG, TITL, LIfp, LIbd),
# `(block, offset, text)`; spec `## Measurements`, "Strings".
CORE_STRINGS = (
    [("LIBN", 41, "Actor Framework.lvlib"), ("LIBN", 63, "Actor.lvclass"),
     ("LIvi", 326, "Actor.lvclass"), ("LIvi", 357, "Actor.ctl"), ("LIvi", 380, "Actor.lvclass"),
     ("LIvi", 394, "Actor.ctl"), ("STRG", 500, None),
     ("TITL", 2085, "Actor:Actor Core [Protected]"),
     ("LIfp", 2166, "Actor.lvclass"), ("LIfp", 2254, "Actor.lvclass")]
    + [("LIbd", off, text) for off, text in [
        (4661, "Message Priority Queue.lvclass"), (4692, "Priority Dequeue.vi"),
        (4727, "Message Priority Queue"), (4750, "Priority Dequeue.vi"),
        (4827, "Message Priority Queue"), (4850, "Message Priority Queue.lvclass"),
        (4893, "Stop.vi"), (4914, "Stop.vi"), (4989, "AF_Debug_Trace"),
        (5039, "AF_Debug_Trace"), (5071, "Receive Message.vi"), (5104, "Actor.lvclass"),
        (5175, "Handle Error.vi"), (5204, "Actor.lvclass"), (5273, "Read Self Enqueuer.vi"),
        (5308, "Read Self Enqueuer.vi"), (5397, "Actor Registry.vi"), (5429, "tracing"),
        (5437, "Support"), (5445, "Actor Registry.vi"), (5496, "Actor Framework.lvlib"),
        (5533, "Registration Mode.ctl"), (5569, "tracing"), (5577, "Support"),
        (5585, "Registration Mode.ctl"), (5640, "Actor Framework.lvlib")]])
CORE_DIGEST = "a177dc5cb9997a8e0473e4311d04010bff2f3163da099d394713711673303a90"
STRG_UTF8_SHA256 = "da4f574717c648b0dac1fcf350d76eccf31397feee93ae16983be935833ae5ed"


class ActorCore(su.NoNativeClaim, unittest.TestCase):
    """V3 [env]."""

    def test_v3_actor_core_container_versions_and_strings(self):
        case = rs.load_json(su.CORE_CASE)
        path = rs.cache_artifact(self, case)
        raw = path.read_bytes()
        self.assertEqual(len(raw), 14482)
        code, result = su.read_inventory(path, case["artifact"]["sha256"])
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assert_rsrc_no_native_claim(result)
        rsrc = result["rsrc"]
        container = rsrc["container"]
        self.assertEqual(
            (container["file_type"], container["creator"], container["data_offset"],
             container["data_size"], container["metadata_offset"], container["metadata_size"],
             container["type_count"], container["block_count"]),
            ("LVIN", "LBVW", 32, 13420, 13452, 1030, 30, 30))
        self.assertEqual(su.blocks_digest(rsrc["blocks"]), CORE_DIGEST)
        want = case["save_version"]
        by_key = {(d["source"], d["id"]): d for d in rsrc["save_versions"]["declarations"]}
        lvsr = by_key[("LVSR", 0)]
        self.assertEqual((lvsr["offset"], lvsr["raw_hex"], lvsr["decoded"]),
                         (want["byte_offset"], want["raw_hex"], "20.0.0f0"))
        self.assertEqual(want["byte_offset"], 80)
        vers = by_key[("vers", 4)]
        self.assertEqual((vers["offset"], vers["raw_hex"], vers["decoded"]),
                         (264, "20018007", "20.0.1f7"))
        self.assertEqual(rsrc["save_versions"]["distinct_raw_hex"], ["20008000", "20018007"])
        strings = rsrc["strings"]
        self.assertEqual(strings["total_entries"], 36)
        self.assertEqual(collections.Counter(e["block"] for e in strings["entries"]),
                         {"LIBN": 2, "LIvi": 4, "LIfp": 2, "LIbd": 26, "TITL": 1, "STRG": 1})
        self.assertEqual(
            [(e["block"], e["offset"], e["text"]) for e in strings["entries"]], CORE_STRINGS)
        for e in strings["entries"]:
            self.assertEqual(e["rule"], "u32-text" if e["block"] == "STRG" else "pascal-scan")
            if e["text"] is not None:
                self.assertEqual(raw[e["offset"]:e["offset"] + e["length"]],
                                 e["text"].encode("ascii"))
                self.assertEqual(raw[e["offset"] - 1], e["length"])
        strg = [e for e in strings["entries"] if e["block"] == "STRG"][0]
        self.assertEqual((strg["offset"], strg["length"], strg["text"]), (500, 471, None))
        self.assertEqual(len(strg["preview"]), 40)
        self.assertEqual(strg["utf8_sha256"], STRG_UTF8_SHA256)
        text = raw[500:500 + 471].decode("utf-8")
        self.assertEqual(text[:40], strg["preview"])
        self.assertEqual(su.sha256_bytes(text.encode("utf-8")), STRG_UTF8_SHA256)
        self.assertEqual(struct.unpack(">I", raw[496:500])[0], 471)
        self.assertEqual(strings["long_values"], 1)
        self.assertEqual(strings["omitted"], {"strg_unusable": 0, "non_ascii_candidates": 0})


def scan_b(payload):
    """A second scan (spec appendix `pascal_scan_b`): regex per length byte, then overlaps."""
    cands = []
    for n in range(4, 256):
        pat = re.compile(b"(?s)" + re.escape(bytes([n])) + rb"([\x20-\x7e]{%d})" % n)
        pos = 0
        while (m := pat.search(payload, pos)):
            cands.append((m.start(), n, m.group(1)))
            pos = m.start() + 1
    out, end = [], 0
    for start, n, text in sorted(cands, key=lambda c: (c[0], c[1])):
        if start >= end:
            out.append((start + 1, text.decode("ascii")))
            end = start + 1 + n
    return out


PASCAL = ("LIvi", "LIbd", "LIfp", "LIBN", "TITL")
NAME_SUFFIXES = (".vi", ".ctl", ".vim", ".lvclass", ".lvlib")


class Corpus(su.NoNativeClaim, unittest.TestCase):
    """V4-V6b [env]: every `.vi/.ctl/.vim` of `actor-framework/` and `pylavi/` in the cache."""

    @classmethod
    def results(cls):
        """`{repo: [(path, raw, result)]}`, computed once per class run."""
        if not hasattr(cls, "_results"):
            cls._results = {}
            for repo, files in su.cache_vi_files().items():
                rows = []
                for path in files:
                    raw = path.read_bytes()
                    code, result = su.read_inventory(path, su.sha256_bytes(raw), "--limit", "1000")
                    assert code == 0, (path, result["reason"], result["message"])
                    rows.append((path, raw, result))
                cls._results[repo] = rows
        return cls._results

    def corpus(self):
        rs.require_cache(self)
        results = self.results()
        if not hasattr(type(self), "_enveloped"):
            for rows in results.values():
                for _, _, result in rows:
                    self.assert_rsrc_no_native_claim(result)
            type(self)._enveloped = True
        return results

    def test_v4_container_agrees_with_pylavi(self):
        pfile, _, _ = su.pylavi_modules(self)
        corpus = self.corpus()
        files = {"actor-framework": 415, "pylavi": 27}
        compared = {"actor-framework": 15451, "pylavi": 998}
        for repo, rows in corpus.items():
            agree = collections.Counter()
            blocks_compared = 0
            for path, raw, result in rows:
                res = pfile.Resources.load(str(path))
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
                agree["count"] += len(got) == len(theirs) == sum(len(v) for v in payloads.values())
                agree["types"] += (list(dict.fromkeys(b["type"] for b in got)) == res.types())
                agree["ids"] += ([(b["type"], b["id"]) for b in got]
                                 == [(t, i) for t, i, _, _ in theirs])
                agree["offset-length"] += ([(b["offset"], b["length"]) for b in got]
                                           == [(o, n) for _, _, o, n in theirs])
                flat = [p for t in res.types() for p in payloads[t]]
                agree["payload"] += all(
                    raw[b["offset"]:b["offset"] + b["length"]] == p[2] for b, p in zip(got, flat)
                ) and len(flat) == len(got)
                blocks_compared += len(got)
            n = files[repo]
            self.assertEqual(len(rows), n, repo)
            self.assertEqual(dict(agree), {k: n for k in
                                           ("count", "types", "ids", "offset-length", "payload")},
                             repo)
            self.assertEqual(blocks_compared, compared[repo], repo)

    def test_v5_save_versions_agree_with_pylavi(self):
        pfile, ptypes, _ = su.pylavi_modules(self)
        corpus = self.corpus()
        expected_lvsr = {
            "actor-framework": {"20008000": 395, "21008000": 18, "24008000": 2},
            "pylavi": {"21008000": 13, "23008000": 5, "26008000": 5, "21000000": 1,
                       "21002000": 1, "21004000": 1, "21006000": 1}}
        differs = {"actor-framework": 137, "pylavi": 5}
        compared = {"actor-framework": 1974, "pylavi": 138}
        for repo, rows in corpus.items():
            total = raw_ok = comp_ok = sets_ok = 0
            lvsr = collections.Counter()
            lvsr_ne_vers4 = 0
            for path, raw, result in rows:
                res = pfile.Resources.load(str(path))
                decls = result["rsrc"]["save_versions"]["declarations"]
                theirs = {}
                for typ, cls in (("LVSR", ptypes.TypeLVSR), ("vers", ptypes.Typevers)):
                    for rid, _, payload in res.get_resources(typ):
                        theirs[(typ, rid)] = cls().from_bytes(payload).version
                sets_ok += ({(d["source"], d["id"]) for d in decls} == set(theirs)
                            and len(decls) == len(theirs))
                for d in decls:
                    version = theirs[(d["source"], d["id"])]
                    total += 1
                    raw_ok += int(d["raw_hex"], 16) == version.value
                    m = re.fullmatch(r"(\d+)\.(\d)\.(\d)(?:([dabf])|\{(\d)\})(\d+)", d["decoded"])
                    phase = "?dabf".index(m.group(4)) if m.group(4) else int(m.group(5))
                    comp_ok += ((int(m.group(1)), int(m.group(2)), int(m.group(3)), phase,
                                 int(m.group(6))) == (version.major(), version.minor(),
                                                      version.patch(), version.phase(),
                                                      version.build()))
                by_key = {(d["source"], d["id"]): d["raw_hex"] for d in decls}
                lvsr[by_key[("LVSR", 0)]] += 1
                lvsr_ne_vers4 += by_key[("LVSR", 0)] != by_key[("vers", 4)]
            self.assertEqual((total, raw_ok, comp_ok), (compared[repo],) * 3, repo)
            self.assertEqual(sets_ok, len(rows), repo)
            self.assertEqual(dict(lvsr), expected_lvsr[repo], repo)
            self.assertEqual(lvsr_ne_vers4, differs[repo], repo)

    def test_v6_strings_two_scans_and_exact_layouts(self):
        corpus = self.corpus()
        expected = {"actor-framework": {"LIBN": 557, "LIvi": 2315, "LIfp": 1362, "LIbd": 7137,
                                        "TITL": 30, "STRG": 114},
                    "pylavi": {"LIvi": 11, "LIbd": 11, "TITL": 1}}
        with_names = {"actor-framework": 412, "pylavi": 2}
        scanned = {"actor-framework": 1642, "pylavi": 82}
        non_ascii = {"actor-framework": 46, "pylavi": 0}
        libn_total = [0, 0]
        titl_blocks = 0
        for repo, rows in corpus.items():
            counts = collections.Counter()
            names = blocks_equal = candidates = unusable = 0
            for path, raw, result in rows:
                strings = result["rsrc"]["strings"]
                self.assertIsNone(strings["next_offset"])
                counts.update(e["block"] for e in strings["entries"])
                candidates += strings["omitted"]["non_ascii_candidates"]
                unusable += strings["omitted"]["strg_unusable"]
                got = collections.defaultdict(list)
                for e in strings["entries"]:
                    if e["rule"] == "pascal-scan":
                        got[(e["block"], e["id"])].append((e["offset"], e["text"]))
                has_name = False
                for b in result["rsrc"]["blocks"]:
                    if b["type"] not in PASCAL:
                        continue
                    payload = raw[b["offset"]:b["offset"] + b["length"]]
                    second = [(b["offset"] + i, t) for i, t in scan_b(payload)]
                    self.assertEqual(got[(b["type"], b["id"])], second, (path, b["type"]))
                    blocks_equal += 1
                    if b["type"] == "LIBN":
                        pos = 4
                        count = struct.unpack(">I", payload[:4])[0]
                        decoded = []
                        for _ in range(count):
                            n = payload[pos]
                            decoded.append((b["offset"] + pos + 1, payload[pos + 1:pos + 1 + n]))
                            pos += 1 + n
                        self.assertEqual(pos, len(payload), (path, "LIBN layout"))
                        libn_total[0] += 1
                        libn_total[1] += len(decoded)
                        self.assertEqual(
                            [(o, t.decode("ascii")) for o, t in decoded
                             if len(t) >= 4 and all(0x20 <= c <= 0x7E for c in t)], second)
                    if b["type"] == "TITL":
                        self.assertEqual(payload[0], len(payload) - 1, (path, "TITL layout"))
                        titl_blocks += 1
                    if b["type"] in ("LIvi", "LIbd", "LIfp"):
                        has_name |= any(t.endswith(NAME_SUFFIXES) for _, t in second)
                names += has_name
            self.assertEqual(dict(counts), expected[repo], repo)
            self.assertEqual(names, with_names[repo], repo)
            self.assertEqual(blocks_equal, scanned[repo], repo)
            self.assertEqual(candidates, non_ascii[repo], repo)
            self.assertEqual(unusable, 0, repo)
        self.assertEqual(libn_total, [367, 557])
        self.assertEqual(titl_blocks, 31)

    def test_v6b_pylavi_path_components_are_scan_strings(self):
        _, _, pvalidate = su.pylavi_modules(self)
        case = rs.load_json(su.CORE_CASE)
        path = rs.cache_artifact(self, case)
        raw = path.read_bytes()
        code, result = su.read_inventory(path, case["artifact"]["sha256"])
        self.assertEqual(code, 0)
        self.assert_rsrc_no_native_claim(result)
        _, blocks = su.parse_blocks(raw)
        paths = {}
        for t, rid, off, ln in blocks:
            if t in ("LIvi", "LIbd", "LIfp"):
                paths[t] = pvalidate.find_paths(raw[off:off + ln])
        self.assertEqual({t: len(p) for t, p in paths.items()}, {"LIvi": 2, "LIbd": 13, "LIfp": 2})
        self.assertEqual(sum(len(p) for p in paths.values()), 17)
        self.assertEqual(sum(1 for p in paths["LIbd"] if p.to_value() is None), 3)
        found = collections.Counter()
        for t, plist in paths.items():
            texts = {e["text"] for e in result["rsrc"]["strings"]["entries"] if e["block"] == t}
            for p in plist:
                for element in p.elements:
                    if element.value:
                        found[t] += 1
                        self.assertIn(element.value.decode("ascii"), texts, (t, element.value))
        self.assertEqual(dict(found), {"LIvi": 3, "LIbd": 16, "LIfp": 2})


class RealPaging(su.NoNativeClaim, unittest.TestCase):
    """V10b [env]: paging on the file with the most strings."""

    def test_v10b_295_strings_in_two_pages(self):
        rs.require_cache(self)
        name = "Stop Autostop Nested Actors_Stops Nested Actors.vi"
        found = [p for p in su.cache_vi_files()["actor-framework"] if p.name == name]
        self.assertEqual(len(found), 1)
        path = found[0]
        sha = su.sha256_bytes(path.read_bytes())
        _, first = su.read_inventory(path, sha)
        _, second = su.read_inventory(path, sha, "--offset", "200")
        _, whole = su.read_inventory(path, sha, "--limit", "1000")
        for r in (first, second, whole):
            self.assert_rsrc_no_native_claim(r)
        s1, s2, sw = (r["rsrc"]["strings"] for r in (first, second, whole))
        self.assertEqual((s1["returned"], s1["next_offset"], s1["total_entries"]), (200, 200, 295))
        self.assertEqual((s2["returned"], s2["next_offset"], s2["offset"]), (95, None, 200))
        self.assertEqual(sw["returned"], 295)
        self.assertEqual(s1["entries"] + s2["entries"], sw["entries"])
        for r in (second, whole):
            for key in ("container", "save_versions", "blocks"):
                self.assertEqual(r["rsrc"][key], first["rsrc"][key])


# ---- slice 6 corrections (spec 0262 `## Slice 5 corrections`): the linear scan, V16-V17b ----

def previous_pascal_scan(payload):
    """The scan of the merged slice 5 code (`64ec85e3`), copied here as the reference."""
    out, i, size = [], 0, len(payload)
    while i < size:
        n = payload[i]
        if n >= 4 and i + 1 + n <= size and all(0x20 <= x <= 0x7E for x in payload[i + 1:i + 1 + n]):
            out.append((i + 1, payload[i + 1:i + 1 + n].decode("ascii")))
            i += 1 + n
        else:
            i += 1
    return out


def previous_non_ascii_candidates(payload):
    count, size = 0, len(payload)
    for i in range(size):
        n = payload[i]
        if n < 4 or i + 1 + n > size:
            continue
        body = payload[i + 1:i + 1 + n]
        if all(x >= 0x20 and x != 0x7F for x in body) and any(x >= 0x80 for x in body):
            count += 1
    return count


def random_payloads(count, seed=6):
    """`count` payloads of 0-400 bytes in three alphabets: printable text with short length
    bytes, text with control and high bytes, and uniform bytes."""
    rng = random.Random(seed)
    for k in range(count):
        size = rng.randint(0, 400)
        kind = k % 3
        if kind == 0:
            data = bytes(rng.choice(range(4, 13)) if rng.random() < 0.15 else rng.randint(0x20, 0x7E)
                         for _ in range(size))
        elif kind == 1:
            data = bytes(rng.choice(range(4, 13)) if rng.random() < 0.1 else
                         rng.choice((rng.randint(0, 0x1F), 0x7F, rng.randint(0x80, 0xFF),
                                     rng.randint(0x20, 0x7E), rng.randint(0x20, 0x7E)))
                         for _ in range(size))
        else:
            data = bytes(rng.randrange(256) for _ in range(size))
        yield data


def scans_agree(payload):
    return (rsrcread.pascal_scan(payload) == previous_pascal_scan(payload)
            and rsrcread.non_ascii_candidates(payload) == previous_non_ascii_candidates(payload))


class LinearScan(su.RsrcWorkspace, unittest.TestCase):
    """V16 [fix]."""

    def setUp(self):
        self.setUpWorkspace()

    def test_v16_equals_the_previous_scan_on_3000_random_payloads(self):
        payloads = list(random_payloads(3000))
        found = sum(len(previous_pascal_scan(p)) for p in payloads)
        candidates = sum(previous_non_ascii_candidates(p) for p in payloads)
        self.assertGreater(found, 1000)
        self.assertGreater(candidates, 100)
        for index, payload in enumerate(payloads):
            self.assertTrue(scans_agree(payload), (index, payload))

    def test_v16_equals_the_previous_scan_on_every_block_of_the_nine_owner_files(self):
        blocks = 0
        for name in list(su.OWNER) + [su.CONTROL]:
            raw = (su.FIXTURES / name).read_bytes()
            _, parsed = su.parse_blocks(raw)
            for t, rid, off, ln in parsed:
                self.assertTrue(scans_agree(raw[off:off + ln]), (name, t, rid))
                blocks += 1
        self.assertEqual(blocks, 290)  # 266 in the eight owner VIs, 24 in the control

    def test_v16_edge_payloads(self):
        for payload in (b"", b"\x04", b"\x04abc", b"\x04abcd", b"\x04abcd\x04", b"\x05abcd\x80",
                        b"\x04ab\x7fc", b"\x04abcdefgh", b"\xff" + b"a" * 254, b"\xff" + b"a" * 255,
                        b"\x04\x04abcd", b"\x04\x80\x80\x80\x80", b"\x04abc\x80\x04abcd"):
            self.assertTrue(scans_agree(payload), payload)

    def test_v16_adversarial_4_mib_block_finishes_in_under_5_seconds(self):
        """Finding 3 of #1168: 4 MiB, so that the previous scan (14.3 s here, about 3.6 s per
        MiB) would fail the bound; the linear scan takes well under a second."""
        payload = (b"\x7e" * 126 + b"\x00") * (4 * 1024 * 1024 // 127 + 1)
        payload = payload[:4 * 1024 * 1024]
        raw = su.build([("LVSR", 0, su.version_payload(0x20008000)), ("LIbd", 0, payload)])
        path = self.write("adversarial.vi", raw)
        start = time.perf_counter()
        result = self.run_rsrc(path, None, code=0, reason=None, status="read")
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(result["rsrc"]["strings"]["total_entries"], 0)
        start = time.perf_counter()
        self.assertEqual((rsrcread.pascal_scan(payload), rsrcread.non_ascii_candidates(payload)),
                         ([], 0))
        self.assertLess(time.perf_counter() - start, 5)


class CorpusScan(unittest.TestCase):
    """V17 [env]."""

    PASCAL_TYPES = ("LIvi", "LIbd", "LIfp", "LIBN", "TITL")

    def test_v17_equals_the_previous_scan_on_the_1724_corpus_blocks(self):
        rs.require_cache(self)
        blocks = size = 0
        files = su.cache_vi_files()
        self.assertEqual(sum(len(v) for v in files.values()), 442)
        for repo, paths in files.items():
            for path in paths:
                raw = path.read_bytes()
                _, parsed = su.parse_blocks(raw)
                for t, rid, off, ln in parsed:
                    if t in self.PASCAL_TYPES:
                        payload = raw[off:off + ln]
                        self.assertTrue(scans_agree(payload), (path, t, rid))
                        blocks += 1
                        size += ln
        # 1751 scanned blocks include the 27 of the nine owner files (324 bytes): not these
        self.assertEqual((blocks, size), (1724, 366802))


class PageOnlyStrings(unittest.TestCase):
    """V17b [fix]: the memory of the string list is bounded by the page, not by the strings."""

    # measured in the session of the implementation (python3 -B, tracemalloc, 4 MiB of 5-byte
    # strings, `read_rsrc_inventory` with the default page): see the report; the threshold has
    # more than 2x margin above the new code and lies below the previous code
    THRESHOLD = 64 * 1024 * 1024

    def test_v17b_tracemalloc_peak_of_4_mib_of_five_byte_strings(self):
        payload = b"\x05abcde" * (4 * 1024 * 1024 // 6)
        raw = su.build([("LIbd", 0, payload)])
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "strings.vi"
            path.write_bytes(raw)
            sha = su.sha256_bytes(raw)
            tracemalloc.start()
            try:
                result, code = rsrcread.read_rsrc_inventory(su.COMMAND, str(path), sha)
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
        self.assertEqual((code, result["status"]), (0, "read"))
        strings = result["rsrc"]["strings"]
        self.assertEqual((strings["total_entries"], strings["returned"], strings["next_offset"]),
                         (len(payload) // 6, 200, 200))
        self.assertEqual(strings["entries"][0]["text"], "abcde")
        self.assertEqual(strings["entries"][199]["offset"], strings["entries"][0]["offset"] + 199 * 6)
        self.assertLess(peak, self.THRESHOLD, f"peak {peak / 2**20:.1f} MiB")


if __name__ == "__main__":
    unittest.main()
