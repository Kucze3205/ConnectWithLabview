"""C1-C5, C9, C10, C16: `read-rsrc-compare` on owner pairs, corpus pairs and synthetic pairs.

Spec: docs/research/0262-reading-slice6-spec.md (`## Tests`). C1-C3, C9, C10, C16 are [fix]: the
eight owner VIs and the control of docs/research/poc/pair/fixtures/, the committed pair JSONs and
synthetic bytes only. C4 and C5 are [env]: they skip as a whole without `LABVIEW_ENVIRONMENT` or
pylavi in the cache. Expected values come from the committed pair JSONs read here (each pinned by
its sha256), `pins.json`, a test-side parser and the spec's measurements, never from the command.
"""
import collections
import json
import pathlib
import shutil
import tempfile
import unittest

import read_support as rs
import rsrc_support as su

CONTROL_SHA256 = "8eeaa0b264efa1089db5e4171d54b8c8f9d538515fefbdb9065c6e8b7741b66b"


def fixture(name):
    return su.FIXTURES / (name + ".vi")


class OwnerPairs(su.CompareWorkspace, unittest.TestCase):
    """C1, C2, C16."""

    def setUp(self):
        self.setUpWorkspace()
        self.pins = su.pins()

    def compared(self, left, right, *extra):
        return self.run_compare(fixture(left), fixture(right), self.pins[left + ".vi"],
                                self.pins[right + ".vi"], "--limit", "1000", *extra, code=0,
                                reason=None, status="read")

    def check_pair(self, spec):
        """Assert one owner pair against its JSON; return the number of quantities that agree."""
        left, right, sizes, blocks, counts, types, whole, digest, _ = spec
        data = json.loads(su.pair_json_path(left, right).read_text(encoding="utf-8"))
        result = self.compared(left, right)
        self.assertEqual((result["family"], result["path"], result["sha256"], result["size"]),
                         ("rsrc-binary", None, None, None))
        compare = result["rsrc"]["compare"]
        agree = 0

        def same(got, want):
            nonlocal agree
            self.assertEqual(got, want, (left, right))
            agree += 1

        for side, name, size in (("left", left, sizes[0]), ("right", right, sizes[1])):
            raw = fixture(name).read_bytes()
            self.assertEqual((compare[side]["path"], compare[side]["size"],
                              compare[side]["sha256"]),
                             (str(fixture(name)), size, self.pins[name + ".vi"]))
            self.assertEqual(len(raw), size)
            same(compare[side]["size"], data["whole_file"][side + "_length"])
        rows = data["resources"]
        for side, count in (("left", blocks[0]), ("right", blocks[1])):
            self.assertEqual(compare["summary"][side + "_blocks"], count)
            same(compare["summary"][side + "_blocks"], sum(1 for r in rows if r[side]))
        entries = compare["resources"]["entries"]
        keys = lambda items: [(e["type"], e["id"], e["occurrence"]) for e in items]
        same(keys(entries), sorted((r["type"], r["id"], r["occurrence"]) for r in rows))
        by_key = {(r["type"], r["id"], r["occurrence"]): r for r in rows}
        changed = {k for k, r in by_key.items() if r["present_in_one_only"] or r["raw"]["different"]}
        same({k for k, e in zip(keys(entries), entries) if e["state"] != "equal"}, changed)
        same(compare["summary"]["changed_types"], sorted({k[0] for k in changed}))
        self.assertEqual(compare["summary"]["changed_types"], types)
        same(compare["whole_file"]["differing_bytes"], data["whole_file"]["differing_byte_count"])
        self.assertEqual(compare["whole_file"]["differing_bytes"], whole)
        self.assertEqual(compare["whole_file"]["first_difference"],
                         data["whole_file"]["ranges"][0]["offset"])
        self.assertFalse(compare["whole_file"]["identical"])
        self.assertFalse(compare["same_file"])
        for entry in entries:
            row = by_key[(entry["type"], entry["id"], entry["occurrence"])]
            self.assertEqual(entry["state"], su.pair_state(row), entry)
            for side in ("left", "right"):
                if row[side] is None:
                    same(entry[side], None)
                    continue
                same((entry[side]["length"], entry[side]["sha256"], entry[side]["offset"]),
                     (row[side]["length"], row[side]["sha256"], row[side]["file_payload_offset"]))
                raw = fixture(left if side == "left" else right).read_bytes()
                payload = raw[entry[side]["offset"]:entry[side]["offset"] + entry[side]["length"]]
                self.assertEqual(su.sha256_bytes(payload), entry[side]["sha256"])
            if entry["state"] == "different":
                same(entry["differing_bytes"], row["raw"]["differing_byte_count"])
                same(entry["first_difference"], row["raw"]["ranges"][0]["offset"])
            else:
                self.assertEqual((entry["first_difference"], entry["differing_bytes"]),
                                 (None, None))
        summary = compare["summary"]
        self.assertEqual((summary["equal"], summary["different"], summary["left_only"],
                          summary["right_only"]), counts)
        self.assertEqual((summary["both"], summary["changed"]),
                         (counts[0] + counts[1], sum(counts[1:])))
        resources = compare["resources"]
        self.assertEqual((resources["total_entries"], resources["returned"], resources["offset"],
                          resources["limit"], resources["next_offset"]),
                         (sum(counts), sum(counts), 0, 1000, None))
        self.assertEqual(su.row_digest([su.entry_row(e) for e in entries]), digest)
        # the digest also follows from the committed JSON alone
        self.assertEqual(su.row_digest(
            [(r["type"], r["id"], r["occurrence"], su.pair_state(r),
              r["left"] and (r["left"]["length"], r["left"]["sha256"]),
              r["right"] and (r["right"]["length"], r["right"]["sha256"])) for r in rows]),
            digest)
        return agree

    def test_c16_pair_jsons_are_pinned(self):
        for spec in su.PAIRS:
            path = su.pair_json_path(spec[0], spec[1])
            self.assertEqual(su.sha256_bytes(path.read_bytes()), spec[8], path.name)

    def test_spec_is_pinned(self):
        self.assertEqual(su.sha256_bytes(su.SPEC6.read_bytes()), su.SPEC6_SHA256)

    def test_c1_logic_pairs(self):
        self.assertEqual(sum(self.check_pair(spec) for spec in su.PAIRS[:4]), 348)

    def test_c2_save_setting_pairs(self):
        total = 0
        for spec in su.PAIRS[4:]:
            total += self.check_pair(spec)
        self.assertEqual(total, 440)
        left_only_vers = {}
        for spec in su.PAIRS[4:]:
            entries = self.compared(spec[0], spec[1])["rsrc"]["compare"]["resources"]["entries"]
            self.assertEqual([(e["type"], e["id"]) for e in entries if e["state"] == "right_only"],
                             [("VITS", 0)], spec[:2])
            left_only_vers[spec[0] + spec[1]] = sorted(
                e["id"] for e in entries if e["state"] == "left_only" and e["type"] == "vers")
            self.assertEqual(left_only_vers[spec[0] + spec[1]], [7, 8, 9, 10])

    def test_c1_c2_agree_on_788_quantities(self):
        self.assertEqual(sum(self.check_pair(spec) for spec in su.PAIRS), 788)
        self.assertEqual(len(su.PAIRS), 8)


class ControlSelfCopySwap(su.CompareWorkspace, unittest.TestCase):
    """C3."""

    def setUp(self):
        self.setUpWorkspace()
        self.pins = su.pins()

    def test_c3a_save_as_control_has_equal_payloads(self):
        control = su.FIXTURES / su.CONTROL
        self.assertEqual(su.sha256_bytes(control.read_bytes()), CONTROL_SHA256)
        result = self.run_compare(fixture("constant-1-separate"), control,
                                  self.pins["constant-1-separate.vi"], CONTROL_SHA256, code=0,
                                  reason=None, status="read")
        compare = result["rsrc"]["compare"]
        self.assertEqual(compare["summary"], {
            "left_blocks": 24, "right_blocks": 24, "both": 24, "equal": 24, "different": 0,
            "left_only": 0, "right_only": 0, "changed": 0, "changed_types": []})
        self.assertEqual({e["state"] for e in compare["resources"]["entries"]}, {"equal"})
        self.assertEqual(compare["resources"]["total_entries"], 24)
        self.assertEqual((compare["whole_file"]["identical"],
                          compare["whole_file"]["differing_bytes"]), (False, 14))
        self.assertEqual((compare["left"]["size"], compare["right"]["size"]), (3919, 3927))
        self.assertEqual((compare["left"]["container"]["metadata_size"],
                          compare["right"]["container"]["metadata_size"]), (847, 855))

    def test_c3b_same_file_twice(self):
        path = fixture("add-normal")
        result = self.run_compare(path, path, code=0, reason=None, status="read")
        compare = result["rsrc"]["compare"]
        self.assertTrue(compare["same_file"])
        self.assertEqual(compare["summary"]["equal"], 42)
        self.assertEqual(compare["summary"]["changed"], 0)
        self.assertEqual(compare["whole_file"],
                         {"identical": True, "first_difference": None, "differing_bytes": 0})
        self.assertEqual({e["state"] for e in compare["resources"]["entries"]}, {"equal"})

    def test_c3b_same_file_with_a_wrong_hash_is_original_hash_of_that_side(self):
        path = fixture("add-normal")
        right = self.run_compare(path, path, None, su.WRONG, code=2, reason="original-hash",
                                 status="refused")
        self.assertTrue(right["message"].startswith("right: "))
        left = self.run_compare(path, path, su.WRONG, None, code=2, reason="original-hash",
                                status="refused")
        self.assertTrue(left["message"].startswith("left: "))

    def test_c3c_copy_and_hard_link(self):
        source = fixture("add-normal")
        copy = self.write("copy.vi", source.read_bytes())
        compare = self.run_compare(source, copy, code=0, reason=None,
                                   status="read")["rsrc"]["compare"]
        self.assertFalse(compare["same_file"])
        self.assertTrue(compare["whole_file"]["identical"])
        self.assertEqual((compare["summary"]["equal"], compare["summary"]["changed"]), (42, 0))
        link = self.work / "link.vi"
        try:
            (self.work / "link.vi").hardlink_to(copy)
        except (OSError, NotImplementedError, AttributeError):
            self.skipTest("hard links are not supported here")
        compare = self.run_compare(copy, link, code=0, reason=None,
                                   status="read")["rsrc"]["compare"]
        self.assertTrue(compare["same_file"])
        self.assertTrue(compare["whole_file"]["identical"])

    def test_c3d_swapping_the_sides_mirrors_the_result(self):
        mirror = {"left_only": "right_only", "right_only": "left_only", "equal": "equal",
                  "different": "different"}
        for spec in su.PAIRS:
            left, right = spec[0], spec[1]
            a = self.run_compare(fixture(left), fixture(right), None, None, "--limit", "1000",
                                 code=0, reason=None, status="read")["rsrc"]["compare"]
            b = self.run_compare(fixture(right), fixture(left), None, None, "--limit", "1000",
                                 code=0, reason=None, status="read")["rsrc"]["compare"]
            self.assertEqual((a["left"]["size"], a["right"]["size"]),
                             (b["right"]["size"], b["left"]["size"]))
            self.assertEqual(a["whole_file"]["differing_bytes"], b["whole_file"]["differing_bytes"])
            self.assertEqual(a["summary"]["changed_types"], b["summary"]["changed_types"])
            sa, sb = a["summary"], b["summary"]
            self.assertEqual((sa["left_only"], sa["right_only"], sa["equal"], sa["different"]),
                             (sb["right_only"], sb["left_only"], sb["equal"], sb["different"]))
            self.assertEqual(len(a["resources"]["entries"]), len(b["resources"]["entries"]))
            for x, y in zip(a["resources"]["entries"], b["resources"]["entries"]):
                self.assertEqual((x["type"], x["id"], x["occurrence"]),
                                 (y["type"], y["id"], y["occurrence"]))
                self.assertEqual(mirror[x["state"]], y["state"])
                self.assertEqual((x["left"], x["right"]), (y["right"], y["left"]))
                self.assertEqual((x["first_difference"], x["differing_bytes"]),
                                 (y["first_difference"], y["differing_bytes"]))


def synthetic_pair(case, left, right):
    """`(left path, right path)` of two built files in the case's workspace."""
    return case.write("left.vi", left), case.write("right.vi", right)


class KeyingAndOrder(su.CompareWorkspace, unittest.TestCase):
    """C9."""

    def setUp(self):
        self.setUpWorkspace()

    def entries(self, left, right, *extra):
        l, r = synthetic_pair(self, left, right)
        return self.run_compare(l, r, None, None, "--limit", "1000", *extra, code=0, reason=None,
                                status="read")["rsrc"]["compare"]["resources"]["entries"]

    def test_c9a_sorted_by_type_id_occurrence_with_one_sided_rows(self):
        left = su.build_entries([("LIvi", 0, b"a"), ("TITL", 0, b"t0"), ("TITL", 1, b"t1")])
        right = su.build_entries([("TITL", 0, b"t0"), ("PRT ", 0, b"p")])
        entries = self.entries(left, right)
        self.assertEqual([(e["type"], e["id"], e["occurrence"], e["state"]) for e in entries],
                         [("LIvi", 0, 0, "left_only"), ("PRT ", 0, 0, "right_only"),
                          ("TITL", 0, 0, "equal"), ("TITL", 1, 0, "left_only")])
        self.assertIsNone(entries[0]["right"])
        self.assertIsNone(entries[1]["left"])
        self.assertEqual(entries[0]["left"]["length"], 1)
        self.assertEqual(entries[0]["left"]["sha256"], su.sha256_bytes(b"a"))

    def test_c9b_a_repeated_type_and_id_is_matched_by_occurrence(self):
        left = su.build_entries([("TITL", 0, b"first"), ("TITL", 0, b"second"),
                                 ("LVSR", 0, su.version_payload(0x20008000))])
        right = su.build_entries([("TITL", 0, b"second"), ("TITL", 0, b"first"),
                                  ("LVSR", 0, su.version_payload(0x20008000))])
        entries = self.entries(left, right)
        self.assertEqual([(e["type"], e["id"], e["occurrence"], e["state"]) for e in entries],
                         [("LVSR", 0, 0, "equal"), ("TITL", 0, 0, "different"),
                          ("TITL", 0, 1, "different")])
        first, second = entries[1], entries[2]
        self.assertEqual(first["left"]["sha256"], su.sha256_bytes(b"first"))
        self.assertEqual(first["right"]["sha256"], su.sha256_bytes(b"second"))
        self.assertEqual(second["left"]["sha256"], su.sha256_bytes(b"second"))
        self.assertEqual(second["right"]["sha256"], su.sha256_bytes(b"first"))
        # "first" and "second" differ at index 0 ('f' against 's'); b"first" is 5 bytes, "second" 6
        self.assertEqual((first["first_difference"], first["differing_bytes"]), (0, 6))
        # a repeated pair present once on the right: occurrence 1 is left only
        once = su.build_entries([("TITL", 0, b"first")])
        entries = self.entries(left, once)
        self.assertEqual([(e["occurrence"], e["state"]) for e in entries if e["type"] == "TITL"],
                         [(0, "equal"), (1, "left_only")])

    def test_c9c_empty_and_short_payloads(self):
        blocks = lambda payloads: [("TITL", i, p) for i, p in enumerate(payloads)]
        left = su.build_entries(blocks([b"", b"", b"ab", b"abc"]))
        right = su.build_entries(blocks([b"", b"x", b"abc", b"abd"]))
        e = self.entries(left, right)
        self.assertEqual([x["state"] for x in e], ["equal", "different", "different", "different"])
        self.assertEqual((e[0]["first_difference"], e[0]["differing_bytes"]), (None, None))
        self.assertEqual((e[0]["left"]["length"], e[0]["left"]["sha256"]),
                         (0, su.sha256_bytes(b"")))
        # 0 bytes against 1 byte: the length difference is one position, at index 0
        self.assertEqual((e[1]["first_difference"], e[1]["differing_bytes"]), (0, 1))
        # `ab` against `abc`: a prefix; the first difference is the shorter length, 2
        self.assertEqual((e[2]["first_difference"], e[2]["differing_bytes"]), (2, 1))
        # `abc` against `abd`: equal length, the last byte only
        self.assertEqual((e[3]["first_difference"], e[3]["differing_bytes"]), (2, 1))

    def test_c9d_prefix_and_last_byte_cases(self):
        """(d): one payload a prefix of the other, and equal-length payloads differing at the end.

        Expected values from the payloads written here:
        `abcdef` against `abcdefgh`: a prefix, first_difference 6, differing_bytes 2;
        `abcdefgh` against `abcdef`: the same from the other side;
        `0123456789` against `012345678X`: first_difference 9, differing_bytes 1;
        `0123456789` against `X123456789`: first_difference 0, differing_bytes 1;
        `aaaa` against `bbbbbb`: first_difference 0, differing_bytes 6 (four positions, two tail).
        """
        pairs = [(b"abcdef", b"abcdefgh", 6, 2), (b"abcdefgh", b"abcdef", 6, 2),
                 (b"0123456789", b"012345678X", 9, 1), (b"0123456789", b"X123456789", 0, 1),
                 (b"aaaa", b"bbbbbb", 0, 6)]
        left = su.build_entries([("TITL", i, a) for i, (a, _, _, _) in enumerate(pairs)])
        right = su.build_entries([("TITL", i, b) for i, (_, b, _, _) in enumerate(pairs)])
        entries = self.entries(left, right)
        for entry, (a, b, first, count) in zip(entries, pairs):
            self.assertEqual(entry["state"], "different")
            self.assertEqual((entry["first_difference"], entry["differing_bytes"]), (first, count),
                             (a, b))
        whole = self.run_compare(*synthetic_pair(self, left, right), None, None, code=0,
                                 reason=None, status="read")["rsrc"]["compare"]["whole_file"]
        self.assertEqual(whole["identical"], False)
        self.assertGreater(whole["differing_bytes"], 0)

    def test_c9_whole_file_prefix_is_the_shorter_length(self):
        base = su.build_entries([("TITL", 0, b"abc")])
        trailing = base + b"\0\0\0\0"
        compare = self.run_compare(*synthetic_pair(self, base, trailing), None, None, code=0,
                                   reason=None, status="read")["rsrc"]["compare"]
        self.assertEqual(compare["whole_file"],
                         {"identical": False, "first_difference": len(base), "differing_bytes": 4})
        self.assertEqual(compare["right"]["container"]["trailing_bytes"], 4)
        self.assertEqual(compare["summary"]["changed"], 0)


class Paging(su.CompareWorkspace, unittest.TestCase):
    """C10."""

    def setUp(self):
        self.setUpWorkspace()
        count = 450
        self.left = self.write("left.vi", su.build(
            [("TITL", i, b"L%04d" % i) for i in range(count)]))
        self.right = self.write("right.vi", su.build(
            [("TITL", i, b"R%04d" % i) for i in range(count)]))

    def page(self, *extra):
        return self.run_compare(self.left, self.right, None, None, *extra, code=0, reason=None,
                                status="read")["rsrc"]["compare"]

    def test_c10_pages_200_200_50(self):
        whole = self.page("--limit", "1000")
        self.assertEqual(whole["resources"]["total_entries"], 450)
        self.assertEqual({e["state"] for e in whole["resources"]["entries"]}, {"different"})
        pages, nexts, joined, offset, first = [], [], [], 0, None
        while offset is not None:
            page = self.page("--offset", str(offset))
            first = first or page
            for key in ("left", "right", "same_file", "whole_file", "summary", "note"):
                self.assertEqual(page[key], first[key])
            resources = page["resources"]
            self.assertEqual((resources["offset"], resources["limit"], resources["total_entries"]),
                             (offset, 200, 450))
            pages.append(resources["returned"])
            nexts.append(resources["next_offset"])
            joined += resources["entries"]
            offset = resources["next_offset"]
        self.assertEqual((pages, nexts), ([200, 200, 50], [200, 400, None]))
        self.assertEqual(joined, whole["resources"]["entries"])
        self.assertEqual(whole["summary"]["different"], 450)

    def test_c10_offset_at_or_beyond_the_end_is_an_empty_page(self):
        for offset in ("450", "9999"):
            page = self.page("--offset", offset)
            resources = page["resources"]
            self.assertEqual((resources["returned"], resources["next_offset"], resources["entries"],
                              resources["total_entries"]), (0, None, [], 450))
            self.assertEqual(page["summary"]["different"], 450)

    def test_c10_limit_one(self):
        resources = self.page("--limit", "1")["resources"]
        self.assertEqual((resources["returned"], resources["next_offset"]), (1, 1))

    def test_c10_the_maximum_page_of_a_1024_block_pair(self):
        left = self.write("l1024.vi", su.build([("TITL", i, b"L%04d" % i) for i in range(1024)]))
        right = self.write("r1024.vi", su.build([("TITL", i, b"R%04d" % i) for i in range(1024)]))
        result = self.run_compare(left, right, None, None, "--limit", "1000", code=0, reason=None,
                                  status="read")
        compare = result["rsrc"]["compare"]
        resources = compare["resources"]
        self.assertEqual((resources["total_entries"], resources["returned"],
                          resources["next_offset"]), (1024, 1000, 1000))
        self.assertEqual((compare["summary"]["different"], compare["summary"]["changed"]),
                         (1024, 1024))


# ---- [env]: pairs and bounds on the prepared cache ----

AF_PAIRS = [
    ("Core/AFDebug/Generate Custom Trace.vi",
     "Core/ActorFramework/tracing/Generate Custom Trace.vi",
     ("988277b9", "71cfa"), ("72487c2a", "073c"), (7129, 18877), (29, 29), (13, 16, 0, 0), 16,
     (29, 29), (58, 58), 18497),
    ("Core/AFDebug/Protected Actor Handle/Open Block Diagram.vi",
     "Core/ActorFramework/Inspection API/Protected Actor Handle/Open Block Diagram.vi",
     ("77e0f300", "2a02"), ("facfc64e", "4055"), (14046, 7906), (27, 28), (10, 17, 0, 1), 18,
     (28, 28), (55, 55), 13207),
    ("Core/AFDebug/Protected Actor Handle/Ping.vi",
     "Core/ActorFramework/Inspection API/Protected Actor Handle/Ping.vi",
     None, None, (15524, 8116), (28, 27), (12, 15, 1, 0), 16, (28, 28), (55, 55), 14625),
]


class CachePairs(su.CompareNoNativeClaim, unittest.TestCase):
    """C4 [env]: corpus pairs against pylavi payloads."""

    def test_c4_pairs_agree_with_pylavi_payloads(self):
        pfile, _, _ = su.pylavi_modules(self)
        root = rs.cache_root()
        for (lrel, rrel, lhash, rhash, sizes, blocks, counts, changed, states, sides,
             whole) in AF_PAIRS:
            left, right = root / lrel, root / rrel
            if not (left.is_file() and right.is_file()):
                self.skipTest(f"{lrel} or {rrel} is not in the prepared cache")
            code, result = self.compare(left, right)
            self.assertEqual(code, 0)
            self.assert_compare_no_native_claim(result)
            compare = result["rsrc"]["compare"]
            for side, path, hashes in (("left", left, lhash), ("right", right, rhash)):
                digest = su.sha256_bytes(path.read_bytes())
                if hashes:
                    self.assertEqual((digest[:8], digest[-len(hashes[1]):]), hashes)
                self.assertEqual(compare[side]["sha256"], digest)
            self.assertEqual((compare["left"]["size"], compare["right"]["size"]), sizes)
            summary = compare["summary"]
            self.assertEqual((summary["left_blocks"], summary["right_blocks"]), blocks)
            self.assertEqual((summary["equal"], summary["different"], summary["left_only"],
                              summary["right_only"]), counts)
            self.assertEqual(summary["changed"], changed)
            self.assertEqual(compare["whole_file"]["differing_bytes"], whole)
            theirs = [self.pylavi_payloads(pfile, p) for p in (left, right)]
            entries = compare["resources"]["entries"]
            self.assertEqual(len(entries), compare["resources"]["total_entries"])
            agree_state = agree_side = 0
            for entry in entries:
                key = (entry["type"], entry["id"], entry["occurrence"])
                a, b = theirs[0].get(key), theirs[1].get(key)
                want = ("left_only" if b is None else "right_only" if a is None
                        else "equal" if a == b else "different")
                agree_state += entry["state"] == want
                for side, payload in (("left", a), ("right", b)):
                    if payload is None:
                        self.assertIsNone(entry[side])
                    else:
                        agree_side += (entry[side]["length"], entry[side]["sha256"]) == (
                            len(payload), su.sha256_bytes(payload))
            self.assertEqual((agree_state, len(entries)), states)
            self.assertEqual((agree_side, blocks[0] + blocks[1]), sides)
            self.assertEqual(set(theirs[0]) | set(theirs[1]), {
                (e["type"], e["id"], e["occurrence"]) for e in entries})

    @staticmethod
    def pylavi_payloads(pfile, path):
        res = pfile.Resources.load(str(path))
        out = {}
        for t in res.types():
            seen = {}
            for rid, _, payload in res.get_resources(t):
                occ = seen.get(rid, 0)
                seen[rid] = occ + 1
                out[(t, rid, occ)] = bytes(payload)
        return out

    @staticmethod
    def compare(left, right):
        code, out, _ = su.run_main_checked(
            su.compare_argv(left, right, None, None, "--limit", "1000"), [left, right])
        return code, json.loads(out)


class CorpusBound(unittest.TestCase):
    """C5 [env]: the bound on the corpus, inventory and compare of each file against itself."""

    def test_c5_no_file_is_refused_and_no_payload_sum_exceeds_the_data_section(self):
        rs.require_cache(self)
        files = su.cache_vi_files()
        self.assertEqual({repo: len(paths) for repo, paths in files.items()},
                         {"actor-framework": 415, "pylavi": 27})
        paths = [p for repo in sorted(files) for p in files[repo]]
        paths += [su.FIXTURES / name for name in list(su.OWNER) + [su.CONTROL]]
        self.assertEqual(len(paths), 451)
        largest = (0, None, 0)
        for path in paths:
            raw = path.read_bytes()
            sha = su.sha256_bytes(raw)
            code, out, _ = su.run_main_checked([su.COMMAND, str(path), "--expect-sha256", sha,
                                                "--limit", "1"], [path])
            result = json.loads(out)
            self.assertEqual((code, result["reason"]), (0, None), str(path))
            code, out, _ = su.run_main_checked(
                su.compare_argv(path, path, sha, sha, "--limit", "1"), [path])
            both = json.loads(out)
            self.assertEqual((code, both["reason"]), (0, None), str(path))
            self.assertTrue(both["rsrc"]["compare"]["same_file"])
            self.assertEqual(both["rsrc"]["compare"]["summary"]["changed"], 0)
            total = sum(b["length"] for b in result["rsrc"]["blocks"])
            self.assertLessEqual(total, result["rsrc"]["container"]["data_size"], str(path))
            largest = max(largest, (total, path.name, len(raw)))
        self.assertEqual(largest, (71682, "Test Launch For Nested Actor Without Caller.vi", 73239))


if __name__ == "__main__":
    unittest.main()
