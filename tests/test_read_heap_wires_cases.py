"""`read-heap-wires` on the 415 `actor-framework/` files of the prepared cache (slice 22: W1-W4 [env]).

Spec: docs/research/0317-reading-slice22-spec.md `## Tests`. Expected values come from the spec, from the
measurements file (M `## Test values`) and from the test-side second method `heap_support.second_wires`
(a walk of `second_parse`; neither `heapread` nor `heapwires` is used), never from the output of the command
under test alone. [env] tests: the class skips as a whole without `LABVIEW_ENVIRONMENT`. No pylabview
imported by product code. No LabVIEW was run.
"""
import json
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc

ACTOR_CORE_SHA256 = "135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c"
ADD_ACTOR_SUFFIX = "Providers/AddActor/Support/Add Actor.vi"
ADD_ACTOR_PREFIX = "cf26809f"
ADD_ACTOR_SUFFIX_SHA = "f77307"
CORPUS = {"files": 415, "with_signals": 391, "signals": 9302, "terminal_refs": 19478, "tied": 9302,
          "untied": 0, "source_flag_agree": 9302, "same_node_signals": 640, "G": 8610, "T": 681,
          "S": 9, "unparsed": 2, "none": 0, "duplicate_term_uids": 0}


def class_label(value):
    """The label the pinned upstream source gives class `value` (the carrier tag does not matter
    for the classes of terminals and nodes)."""
    return hs.upstream_class_name(-6, value)


class WiresCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")
        cls.files = rsrc.cache_vi_files()["actor-framework"]
        cls.by_sha = {}
        for path in cls.files:
            cls.by_sha.setdefault(rsrc.sha256_bytes(path.read_bytes()), path)

    def pages(self, path, limit="1000"):
        """`(first result, every signal row)` of `read-heap-wires` through pages of `limit`."""
        rows, offset, first = [], 0, None
        while offset is not None:
            code, result = hs.read_wires(path, "BDHb", None, "--offset", str(offset), "--limit", limit)
            self.assertEqual(code, 0, (str(path), result["message"]))
            first = first or result
            page = result["heap_wires"]["signals"]
            rows += page["signals"]
            offset = page["next_offset"]
        return first, rows

    def second(self, path):
        return hs.second_wires(hs.heap_of(path.read_bytes()))

    def check_second(self, path, result, rows):
        summary, signals = self.second(path)
        self.assertEqual(result["heap_wires"]["summary"], summary, str(path))
        self.assertEqual(rows, hs.wires_expected_rows(signals, class_label), str(path))

    def signal_by_uid(self, rows, uid):
        found = [r for r in rows if r["uid"] == uid]
        self.assertEqual(len(found), 1, uid)
        return found[0]

    @staticmethod
    def flat(row):
        return [(t["uid"], t["role"], t["state"], t["class_name"],
                 None if t["node"] is None else t["node"]["uid"],
                 None if t["node"] is None else t["node"]["class_name"],
                 t["term_index"], t["obj_flags"]) for t in row["terminals"]]

    # ---- W1 ---------------------------------------------------------------------------------

    def test_w1_actor_core(self):
        path = self.by_sha[ACTOR_CORE_SHA256]
        self.assertTrue(str(path).endswith("Core/ActorFramework/Actor/Actor Core.vi"))
        result, rows = self.pages(path)
        wires = result["heap_wires"]
        self.assertEqual(wires["summary"], {
            "signals": 47, "terminal_refs": 97, "tied": 47, "untied": 0, "same_node_signals": 8,
            "source_flag_agree": 47, "duplicate_term_uids": 0,
            "wire_forms": {"none": 0, "S": 0, "G": 45, "T": 2, "unparsed": 0}})
        self.assertEqual([r["signal"] for r in rows], list(range(47)))
        row = self.signal_by_uid(rows, 2008)
        self.assertEqual((row["signal"], row["index"], row["offset"], row["terminal_count"]),
                         (4, 1112, 6201, 2))
        self.assertEqual(row["wire_table"], {"index": 1118, "offset": 6236, "length": 6,
                                             "hex": "040800004b13", "form": "G"})
        self.assertEqual(self.flat(row), [
            (1781, "source", "resolved", "SL__term", 1167, "SL__sRN", 2, 0x20040),
            (1776, "sink", "resolved", "SL__term", 1693, "SL__iUse", 11, 0x9000)])
        row = self.signal_by_uid(rows, 2024)
        self.assertEqual([t["obj_flags"] for t in row["terminals"]], [0x1000, 0x5000])
        row = self.signal_by_uid(rows, 664)
        self.assertEqual((row["terminal_count"], row["index"], row["wire_table"]["index"],
                          row["wire_table"]["length"], row["wire_table"]["form"]),
                         (4, 2622, 2630, 16, "T"))
        row = self.signal_by_uid(rows, 277)
        self.assertEqual((row["terminal_count"], row["index"], row["wire_table"]["index"],
                          row["wire_table"]["length"], row["wire_table"]["form"]),
                         (3, 2880, 2887, 10, "T"))
        second = row["terminals"][1]
        self.assertEqual((second["uid"], second["class_name"], second["node"]["uid"],
                          second["term_index"]), (332, "SL__fPTerm", 332, None))
        row = self.signal_by_uid(rows, 2135)
        self.assertEqual([t["node"]["uid"] for t in row["terminals"]], [1158, 1158])
        self.check_second(path, result, rows)

    # ---- W2 ---------------------------------------------------------------------------------

    def test_w2_add_actor(self):
        found = [p for sha, p in self.by_sha.items() if sha.startswith(ADD_ACTOR_PREFIX)
                 and sha.endswith(ADD_ACTOR_SUFFIX_SHA)]
        self.assertEqual(len(found), 1)
        path = found[0]
        self.assertTrue(path.as_posix().endswith(ADD_ACTOR_SUFFIX))
        result, rows = self.pages(path)
        summary = result["heap_wires"]["summary"]
        self.assertEqual({k: summary[k] for k in ("signals", "terminal_refs", "tied",
                                                  "same_node_signals")},
                         {"signals": 275, "terminal_refs": 576, "tied": 275,
                          "same_node_signals": 30})
        self.assertEqual((summary["wire_forms"]["G"], summary["wire_forms"]["T"]), (253, 22))
        row = self.signal_by_uid(rows, 5418)
        self.assertEqual(row["terminal_count"], 4)
        self.assertEqual(row["wire_table"], {"index": 4234, "offset": 23585, "length": 14,
                                             "hex": "07000805030503003c7a377a6f76", "form": "T"})
        self.check_second(path, result, rows)

    # ---- W3 ---------------------------------------------------------------------------------

    def test_w3_the_corpus(self):
        self.assertEqual(len(self.files), CORPUS["files"])
        totals = {"signals": 0, "terminal_refs": 0, "tied": 0, "untied": 0, "same_node_signals": 0,
                  "source_flag_agree": 0, "duplicate_term_uids": 0, "G": 0, "T": 0, "S": 0,
                  "unparsed": 0, "none": 0}
        with_signals = 0
        for path in self.files:
            raw = path.read_bytes()
            if len([1 for t, _, _ in hs.block_payloads(raw) if t == "BDHb"]) != 1:
                continue
            code, result = hs.read_wires(path, "BDHb", None, "--limit", "1")
            self.assertEqual(code, 0, (str(path), result["message"]))
            summary = result["heap_wires"]["summary"]
            expected, _ = hs.second_wires(hs.heap_of(raw))
            self.assertEqual(summary, expected, str(path))
            if summary["signals"]:
                with_signals += 1
            for key in totals:
                totals[key] += summary["wire_forms"][key] if key in hs.WIRES_FORMS \
                    else summary[key]
        self.assertEqual(with_signals, CORPUS["with_signals"])
        self.assertEqual(totals, {k: v for k, v in CORPUS.items()
                                  if k not in ("files", "with_signals")})

    # ---- W4 ---------------------------------------------------------------------------------

    def test_w4_paging_on_actor_core(self):
        path = self.by_sha[ACTOR_CORE_SHA256]
        _, everything = self.pages(path)
        self.assertEqual(len(everything), 47)
        joined, nexts, summaries = [], [], []
        for offset in (0, 10, 20, 30, 40):
            code, result = hs.read_wires(path, "BDHb", None, "--offset", str(offset), "--limit", "10")
            self.assertEqual(code, 0, result["message"])
            page = result["heap_wires"]["signals"]
            joined += page["signals"]
            nexts.append(page["next_offset"])
            summaries.append(json.dumps(result["heap_wires"]["summary"], sort_keys=True))
        self.assertEqual(joined, everything)
        self.assertEqual([r["signal"] for r in joined], list(range(47)))
        self.assertEqual(nexts, [10, 20, 30, 40, None])
        self.assertEqual(len(set(summaries)), 1)


if __name__ == "__main__":
    unittest.main()
