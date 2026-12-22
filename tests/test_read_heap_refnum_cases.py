"""`read-heap-values --types` on Refnum (0x70) constants of the corpus (slice 23: K1-K7 [env]).

Spec: docs/research/0320-reading-slice23-spec.md `## Tests`, texts as replaced by review #1446. Expected values
come from the spec and the measurements file (M§Test values, M§Coverage, M§Layout), never from the output of
the command under test. The class skips as a whole without LABVIEW_ENVIRONMENT. No LabVIEW was run.
"""
import collections
import os
import pathlib
import unittest

import rsrc_support as rsrc
import test_read_heap_constants_cases as cases

AF = "actor-framework/Core/ActorFramework"
CREATE = ("actor-framework/Core/AFDebug/Protected Actor Handle/Create.vi",
          "db36d5bd7bc2bff36abfb0a549bb089d8b97402378518d68f3ca16106cf9ee28")
SEND_BATCH = (f"{AF}/Batch Msg/Send Batch.vi",
              "32410a37063b98a97c2f10bf360c524bbc360d0c3a81d373a76fae475e750da8")
LAUNCH = (f"{AF}/Actor/Launch Actor Core.vi",
          "b86ebb66c9c47c1725329e693e611f82e6d6aa08dd445b70525875291894d03d")
REGISTRY = (f"{AF}/tracing/Support/Actor Registry.vi",
            "d05b27ff3bb9e407b17ea60df98bb456e9118046558ae024a7d3bebdf7dbd3f0")
CLEAN_UP = ("actor-framework/Providers/MessageMakerProvider/_Message Maker/_support/Clean Up Panel.vi",
            "0deb784619447fb70b2a72d52cf2c815e80ebe56564817f64cc63aa92fd9919a")
QUEUE = (f"{AF}/Message Priority Queue/Obtain Priority Queue.vi",
         "3199c961494bed8067292089ea9732ea16ee1daba29324364a75e37de14ad3ae")
REFNUM_FORMS = ("control-refnum", "class-refnum")


def texts(*names):
    return [{"length": len(n), "text": n} for n in names]


def classed(width, *names):
    return {"form": "class-refnum", "width": width, "body_width": width,
            "value": {"names": texts(*names), "version": [0, 0, 0, 0]}}


def control(body_width):
    return {"form": "control-refnum", "width": 4, "body_width": body_width, "value": 0}


def refnum_leaves(reading):
    """The refnum readings in a reading: itself, or those of its elements at any level."""
    if reading["form"] in REFNUM_FORMS:
        return [reading]
    if reading["form"] != "cluster":
        return []
    return [leaf for item in reading["value"]["elements"] for leaf in refnum_leaves(item["reading"])]


class RefnumCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases.require_environment()
        cls.root = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"])

    def row(self, pinned, ref):
        """The row `ref` of a read without `--tag` of the pinned file's BDHb."""
        relative, sha256 = pinned
        path = self.root / relative
        self.assertEqual(rsrc.sha256_bytes(path.read_bytes()), sha256)
        found = [r for r in cases.read_heap(path, "BDHb", tag=None)[1] if r["ref"] == ref]
        self.assertEqual(len(found), 1)
        return found[0]["type"]

    def assert_reading(self, kind, reading):
        self.assertEqual((kind["reading"], kind["reading_reason"]), (reading, None))

    def test_k1_a_class_constant_of_two_parts(self):
        kind = self.row(CREATE, 21)
        self.assertEqual((kind["flat_index"], kind["type_code"]), (11, 0x70))
        self.assert_reading(kind, classed(60, "AF Debug.lvlib", "Protected Actor Handle.lvclass"))

    def test_k2_a_class_constant_of_one_part(self):
        kind = self.row(SEND_BATCH, 50)
        self.assertEqual((kind["flat_index"], kind["type_code"]), (29, 0x70))
        self.assert_reading(kind, classed(32, "Batch Msg.lvclass"))

    def test_k3_a_control_refnum(self):
        kind = self.row(LAUNCH, 174)
        self.assertEqual((kind["flat_index"], kind["type_code"]), (31, 0x70))
        self.assert_reading(kind, control(5))

    def test_k4_a_typedef_cluster_with_a_class_constant(self):
        kind = self.row(REGISTRY, 1159)
        self.assertEqual((kind["flat_index"], kind["type_code"]), (9, 0xF1))
        reading = kind["reading"]
        self.assertIsNone(kind["reading_reason"])
        self.assertEqual((reading["form"], reading["width"], reading["value"]["count"]), ("cluster", 84, 5))
        first, *strings, last = reading["value"]["elements"]
        self.assertEqual(first["reading"], classed(64, "Actor Framework.lvlib", "Message Enqueuer.lvclass"))
        empty = {"form": "string", "width": 0, "body_width": 4, "value": {"length": 0, "text": ""}}
        self.assertEqual([item["reading"] for item in strings], [empty] * 3)
        self.assertEqual((last["type_code"], last["reading"]["form"], last["reading"]["width"]),
                         (0x50, "cluster", 8))
        self.assertEqual([item["reading"] for item in last["reading"]["value"]["elements"]], [empty] * 2)

    def test_k5_a_cluster_with_a_control_refnum(self):
        kind = self.row(CLEAN_UP, 316)
        self.assertEqual((kind["flat_index"], kind["type_code"]), (50, 0x50))
        reading = kind["reading"]
        self.assertIsNone(kind["reading_reason"])
        self.assertEqual((reading["form"], reading["width"], reading["body_width"]), ("cluster", 12, 13))
        int32 = {"form": "int32", "width": 4, "body_width": 4, "value": 0}
        self.assertEqual([item["reading"] for item in reading["value"]["elements"]], [control(4), int32, int32])

    def test_k6_a_cluster_with_an_array_stays_unread(self):
        kind = self.row(QUEUE, 378)
        self.assertEqual((kind["reading"], kind["reading_reason"]), (None, "element-unread"))

    def test_k7_corpus_totals(self):
        found = rsrc.cache_vi_files()
        direct, elements, states = collections.Counter(), {}, collections.Counter()
        parts, versions = collections.Counter(), []
        for path in found["actor-framework"] + found["pylavi"]:
            for row in cases.read_heap(path, "BDHb")[1]:
                reading = row["type"]["reading"]
                if reading is None:
                    continue
                leaves = refnum_leaves(reading)
                if not leaves:
                    continue
                states[row["state"]] += 1
                versions += [leaf["value"]["version"] for leaf in leaves if leaf["form"] == "class-refnum"]
                if reading["form"] == "cluster":
                    elements.setdefault(pathlib.Path(path).relative_to(self.root).as_posix(), []).append(row["ref"])
                else:
                    direct[reading["form"]] += 1
                    if reading["form"] == "class-refnum":
                        parts[len(reading["value"]["names"])] += 1
        self.assertEqual(dict(direct), {"control-refnum": 64, "class-refnum": 64})
        self.assertEqual(elements, {REGISTRY[0]: [7, 9], CLEAN_UP[0]: [0, 5, 8]})
        self.assertEqual(dict(states), {"raw": 133})
        self.assertEqual([v for v in versions if v != [0, 0, 0, 0]], [])
        self.assertEqual(dict(parts), {2: 58, 1: 6})


if __name__ == "__main__":
    unittest.main()
