"""`find-paths-broken-by-move` (reader slice 40) on the pinned corpus: the class skips as a whole
without `LABVIEW_ENVIRONMENT` (#1096).

Expected values are C `## Test values` 1 and 2 and the T6 hashes and counts
(docs/research/0339-reading-slice40-measurements.md), and the second parse of
test_find_broken_paths_cli. No LabVIEW was run.
"""
import json
import os
import pathlib
import unittest

from test_find_broken_paths_cli import second_reading
from test_find_typedef_users_cli import run_read_only

MMP = "MessageMakerProvider"
V = "Get Project Item from ID.vi"
A = "Abstract Message Rescripter"
SCRIPTER = (f"{MMP}/_Message Maker/_Maker Classes/Abstract Message Scripter/"
            "Abstract Message Scripter.lvclass")
T8M1 = (f"Providers/{MMP}/AFPP Shared/{V}", f"Providers/{MMP}/Support/{V}")
T8M2 = (f"Providers/MessageRescripter/Classes/{A}/{A}.lvclass",
        f"Providers/MessageRescripter/Classes/{A}.lvclass")
T6M1 = ("Tooling/deployment/VIP_Post-Install Custom Action.vi",
        "Tooling/moved/VIP_Post-Install Custom Action.vi")
T6M2 = ("Core/AFDebug/Protected Actor Handle/Protected Actor Handle.lvclass",
        "Core/AFDebug/Protected Actor Handle.lvclass")


def links(*offsets):
    return [{"command": "read-link-entries", "offset": n} for n in offsets]


def xml(locator):
    return [{"command": "read-xml-values", "locator": locator}]


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = os.environ.get("LABVIEW_ENVIRONMENT")
        if not root:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.root = pathlib.Path(root) / "actor-framework"

    def run_move(self, move):
        old, new = move
        code, out = run_read_only(self, ["find-paths-broken-by-move", str(self.root), old, new])
        self.assertEqual(code, 0)
        broken = json.loads(out)["broken_paths"]
        self.assertEqual((broken["next_offset"], broken["returned"]), (None, broken["total_rows"]))
        self.assertEqual((broken["files_read"], broken["bytes_read"]), (480, 7873984))
        self.assertEqual(broken["case_only"], 0)
        self.assertTrue((self.root / old).is_file())
        self.assertFalse((self.root / new).exists())
        wanted = second_reading(self.root, old, new,
                                lambda p: p == new or (p != old and (self.root / p).is_file()))
        self.assertEqual({(r["file"], r["stored"]) for r in broken["rows"]}, wanted)
        return broken

    def brief(self, broken):
        self.assertEqual({r["after"]["state"] for r in broken["rows"]}, {"missing"})
        return [(r["direction"], r["file"], r["stored"], r["locators"], r["url_after"])
                for r in broken["rows"]]

    def test_t8m1(self):
        broken = self.run_move(T8M1)
        self.assertEqual(broken["moved"]["sha256"],
                         "2243e8a0e4d4c9f435474b21c6848b39b480652d9624324e61c27a1ed289e211")
        self.assertEqual(broken["counts"], {"to_moved": 5, "inside": 1})
        under = "Providers/"
        stored = f"///{MMP}/AFPP Shared/{V}"
        library = f"{under}{MMP}/AFPP Shared/AFPP Shared.lvlib"
        self.assertEqual(self.brief(broken), [
            ("to_moved", under + "AddActor/Support/Add Actor.vi", stored, links(31), None),
            ("to_moved", under + "AddActor/Support/CreateNewWizard_Invoke Core.vi", stored,
             links(19), None),
            ("to_moved", under + "AddActorInterface/CreateNewWizard_Invoke.vi", stored[1:],
             links(15), None),
            ("to_moved", under + "AddActorInterface/Support/Add Interface Dialog.vi", stored,
             links(15), None),
            ("to_moved", library, f"../{V}", xml("/Library/Item[4]/@URL"), f"../../Support/{V}"),
            ("inside", T8M1[0], "/AFPP Shared.lvlib", links(0), None)])
        self.assertEqual([r["before"] for r in broken["rows"]], [T8M1[0]] * 5 + [library])

    def test_t8m2(self):
        broken = self.run_move(T8M2)
        self.assertEqual(broken["moved"]["sha256"],
                         "4fa30af5fd0d76b7057794e9bf42a149dce23c7c297d61422038e0f860bccb04")
        self.assertEqual(broken["counts"], {"to_moved": 7, "inside": 7})
        under = "Providers/MessageRescripter/"
        k = f"{under}Classes/{A}/"
        wanted = [("to_moved", f"{k}{name}.vi", f"/{A}.lvclass", links(*offsets), None)
                  for name, offsets in (("Add to Project", (0, 1)), ("Cleanup", (0, 1, 4)),
                                        ("Create Class", (0, 1, 10, 15, 17, 19)),
                                        ("Make", (0, 1, 10)), ("Prototype", (0, 1, 7)))]
        wanted += [
            ("to_moved", under + "Item_OnCommand.vi", f"/Classes/{A}/{A}.lvclass",
             links(8, 21), None),
            ("to_moved", under + "Message Rescripter.lvlib", f"../Classes/{A}/{A}.lvclass",
             xml("/Library/Item[1]/Item[1]/@URL"), f"../Classes/{A}.lvclass"),
            ("inside", T8M2[0], f"../../../../{SCRIPTER}", xml("/LVClass/Item[1]/Item[1]/@URL"),
             f"../../../{SCRIPTER}"),
            ("inside", T8M2[0], "../../../Message Rescripter.lvlib",
             xml("/LVClass/Property[2]/text()"), "../../Message Rescripter.lvlib")]
        wanted += [("inside", T8M2[0], f"../{name}.vi", xml(f"/LVClass/Item[{n}]/@URL"),
                    f"../{A}/{name}.vi")
                   for n, name in enumerate(("Add to Project", "Cleanup", "Create Class", "Make",
                                             "Prototype"), 3)]
        self.assertEqual(self.brief(broken), wanted)

    def test_t6(self):
        for move, sha, counts in (
                (T6M1, "28e281e518b7d1f69539bf23195b2f5f48b1f4f26158ef32fe65e1dd96923019", None),
                (T6M2, "3f42ad1b3957b5743ed3bdee362e77087443dbb3d78775a4291b09449872b7f6",
                 {"to_moved": 16, "inside": 8})):
            with self.subTest(move[0]):
                broken = self.run_move(move)
                self.assertEqual(broken["moved"]["sha256"], sha)
                if counts:
                    self.assertEqual(broken["counts"], counts)
                else:
                    self.assertEqual(broken["total_rows"], 1)

    def test_what_embedded_vis_and_tags_change(self):
        # docs/research/0342-vits-hlpp-measurements.md `## Design facts`: no new broken row
        broken = self.run_move(("Tooling/deployment/Modify_VIPB_Display_Information.vi",
                                "Tooling/x/Modify_VIPB_Display_Information.vi"))
        self.assertEqual(
            (broken["unresolved"]["absolute path of the saving computer"],
             broken["unresolved"]["no leading parent step"], broken["not_decoded"]["total"],
             broken["complete"]), (64, 3, 15, False))
        self.assertNotIn("embedded-vi", [k for r in broken["not_decoded"]["rows"]
                                         for k in r["kinds"]])


if __name__ == "__main__":
    unittest.main()
