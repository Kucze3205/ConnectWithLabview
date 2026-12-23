"""`read-diagram-graph --texts` (slice 30): the whole VI description and whole diagram comments.

Contract: docs/research/0329-reading-slice30-measurements.md, `## Choice` and `## Test values`.
Expected values are the contract's or come from the test-side parsers, never from the output of the
command under test. The corpus class skips as a whole without `LABVIEW_ENVIRONMENT`; the built
cases never skip. No LabVIEW was run.
"""
import hashlib
import json
import os
import pathlib
import struct
import unittest
import zlib

import heap_support as hs
import rsrc_support as rsrc
from test_read_diagram_graph_cli import built, lst, obj, rec, s_bd, s_fp, top

RESULT_GRAPH_KEYS = ["selected", "block", "compression", "text_offset", "text_limit",
                     "page_text_limit", "vi_description", "comments"]
DESCRIPTION_KEYS = ["strg_blocks", "offset", "text", "text_hex", "text_bytes", "text_truncated"]
PAGE_KEYS = ["total_comments", "offset", "limit", "returned", "next_offset", "entries"]
ENTRY_KEYS = ["node", "uid", "diagram", "text", "text_hex", "text_bytes", "text_truncated"]
TEXT_KEYS = ["text", "text_hex", "text_bytes", "text_truncated"]
NULLS = dict.fromkeys(TEXT_KEYS)
ROOT = os.environ.get("LABVIEW_ENVIRONMENT")
CORPUS = pathlib.Path(ROOT) / "actor-framework" if ROOT else None


def strg(text, declared=None):
    return struct.pack(">I", len(text) if declared is None else declared) + text


def four(entry):
    return tuple(entry[k] for k in TEXT_KEYS)


def vi(z=(), descriptions=()):
    """A built file whose only `STRG` blocks hold the payloads `descriptions`."""
    raw = built(top(z), s_fp())
    drop = [(t, i) for t, i, _ in hs.block_payloads(raw) if t == "STRG"]
    return hs.rebuild(raw, drop=drop, extra=[("STRG", i, p) for i, p in enumerate(descriptions)])


def comment(uid, body):
    return obj(10, uid, rec(body))


class Built(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def run_texts(self, raw, *extra):
        code, out = hs.graph_stdout(self.write("t.vi", raw), "BDHb", "--texts", *extra)
        result = json.loads(out)
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])
        return result["diagram_graph"], out

    def description(self, payload, *extra):
        return self.run_texts(vi(descriptions=[payload]), *extra)[0]["vi_description"]

    def test_shape_and_envelope(self):
        raw = vi([comment(40, b"hello")], [strg(b"about")])
        graph, _ = self.run_texts(raw)
        self.assertEqual(list(graph), RESULT_GRAPH_KEYS)
        self.assertEqual(list(graph["vi_description"]), DESCRIPTION_KEYS)
        self.assertEqual(list(graph["comments"]), PAGE_KEYS)
        self.assertEqual(list(graph["comments"]["entries"][0]), ENTRY_KEYS)
        self.assertEqual((graph["selected"], graph["text_offset"], graph["text_limit"],
                          graph["page_text_limit"]), ("BDHb", 0, 4096, 16384))
        self.assertEqual(graph["comments"], {
            "total_comments": 1, "offset": 0, "limit": 200, "returned": 1, "next_offset": None,
            "entries": [{"node": 0, "uid": 40, "diagram": 1, "text": "hello", "text_hex": None,
                         "text_bytes": 5, "text_truncated": False}]})
        path = self.write("e.vi", raw)
        plain = hs.read_graph(path)[1]
        texts = hs.read_graph(path, "BDHb", None, "--texts")[1]
        self.assertEqual(list(texts), list(plain))
        self.assertEqual({k: v for k, v in texts.items() if k != "diagram_graph"},
                         {k: v for k, v in plain.items() if k != "diagram_graph"})
        for key in ("selected", "block", "compression"):
            self.assertEqual(texts["diagram_graph"][key], plain["diagram_graph"][key])

    def test_description_rows(self):
        rows = [
            (strg(bytes.fromhex("6361668e")), (None, "6361668e", 4, False)),
            (strg(b""), ("", None, 0, False)),
            (strg(b"hi") + bytes(4), ("hi", None, 2, False)),
        ]
        for payload, expected in rows:
            with self.subTest(payload=payload.hex()):
                raw = vi(descriptions=[payload])
                offset = next(off for t, _, off, _ in rsrc.parse_blocks(raw)[1] if t == "STRG")
                found = self.run_texts(raw)[0]["vi_description"]
                self.assertEqual((found["strg_blocks"], found["offset"]), (1, offset + 4))
                self.assertEqual(four(found), expected)

    def test_unusable_and_missing_description(self):
        nulls = {"offset": None, **NULLS}
        for payload in (strg(b"ab", 9), b"\x00\x00", b""):
            with self.subTest(payload=payload.hex()):
                self.assertEqual(self.description(payload), {"strg_blocks": 1, **nulls})
        self.assertEqual(self.run_texts(vi())[0]["vi_description"], {"strg_blocks": 0, **nulls})

    def test_first_description_block_wins(self):
        graph, _ = self.run_texts(vi(descriptions=[strg(b"one"), strg(b"two")]))
        self.assertEqual((graph["vi_description"]["strg_blocks"],
                          graph["vi_description"]["text"]), (2, "one"))

    def test_window_and_offset(self):
        payload = strg(b"a" * 4097)
        self.assertEqual(four(self.description(payload)), ("a" * 4096, None, 4097, True))
        for start, expected in ((4096, "a"), (4097, ""), (9000, "")):
            with self.subTest(start=start):
                found = self.description(payload, "--text-offset", str(start))
                self.assertEqual(four(found), (expected, None, 4097, False))

    def test_text_offset_applies_to_comments(self):
        graph, _ = self.run_texts(vi([comment(40, b"abcdef")]), "--text-offset", "4")
        self.assertEqual(graph["text_offset"], 4)
        self.assertEqual(four(graph["comments"]["entries"][0]), ("ef", None, 6, False))

    def test_window_decides_the_hex_form(self):
        payload = strg(b"a" * 4096 + b"\xe9")
        self.assertEqual(four(self.description(payload)), ("a" * 4096, None, 4097, True))
        found = self.description(payload, "--text-offset", "4096")
        self.assertEqual(four(found), (None, "e9", 4097, False))

    def test_comment_forms(self):
        graph, _ = self.run_texts(vi([comment(40, b"\xe9t"), obj(10, 41), comment(42, b"\x00"),
                                      comment(43, b"x" * 300), comment(44, b"a\r\nb\rc\n")]))
        entries = graph["comments"]["entries"]
        self.assertEqual([e["uid"] for e in entries], [40, 41, 42, 43, 44])
        self.assertEqual([four(e) for e in entries], [
            (None, "e974", 2, False), (None, None, None, None), ("\x00", None, 1, False),
            ("x" * 300, None, 300, False), ("a\r\nb\rc\n", None, 7, False)])

    def test_rows_are_the_label_rows_of_the_plain_listing(self):
        path = self.write("s.vi", built(s_bd(), s_fp()))
        plain = hs.read_graph(path)[1]["diagram_graph"]["nodes"]["nodes"]
        entries = hs.read_graph(path, "BDHb", None, "--texts")[1]["diagram_graph"]["comments"]
        self.assertEqual([(e["node"], e["uid"], e["diagram"]) for e in entries["entries"]],
                         [(r["node"], r["uid"], r["diagram"]) for r in plain
                          if r["class_name"] == "SL__label"])
        self.assertEqual([(e["node"], e["uid"], e["text_bytes"]) for e in entries["entries"]],
                         [(2, 40, 300), (3, 41, 2)])

    def test_page_text_limit_and_offset(self):
        raw = vi([comment(40 + i, b"a" * 4096) for i in range(5)])
        first = self.run_texts(raw)[0]["comments"]
        self.assertEqual((first["total_comments"], first["returned"], first["next_offset"]),
                         (5, 4, 4))
        rest = self.run_texts(raw, "--offset", "4")[0]["comments"]
        self.assertEqual((rest["offset"], rest["returned"], rest["next_offset"]), (4, 1, None))
        self.assertEqual(rest["entries"][0]["uid"], 44)
        one = self.run_texts(raw, "--offset", "1", "--limit", "1")[0]["comments"]
        self.assertEqual((one["limit"], one["returned"], one["next_offset"],
                          one["entries"][0]["uid"]), (1, 1, 2, 41))
        past = self.run_texts(raw, "--offset", "9")[0]["comments"]
        self.assertEqual((past["returned"], past["next_offset"], past["entries"]), (0, None, []))

    def test_page_limit_counts_window_bytes(self):
        raw = vi([comment(40 + i, b"a" * 5000) for i in range(5)])
        self.assertEqual(self.run_texts(raw)[0]["comments"]["returned"], 4)
        tail = self.run_texts(raw, "--text-offset", "4096")[0]["comments"]
        self.assertEqual((tail["returned"], tail["next_offset"]), (5, None))

    def test_stdout_bound_with_control_characters(self):
        worst = b"\x01" * 4096
        _, out = self.run_texts(vi(descriptions=[strg(worst)]))
        self.assertLessEqual(len(out), 6 * 4096 + 4096)
        graph, out = self.run_texts(vi([comment(40 + i, worst) for i in range(5)],
                                       [strg(worst)]))
        self.assertEqual(graph["comments"]["returned"], 4)
        self.assertGreater(len(out), 6 * (4096 + 16384))
        self.assertLessEqual(len(out), 6 * (4096 + 16384) + 4096)
        many = vi([comment(100 + i, b"\x01" * 16) for i in range(1100)], [strg(worst)])
        graph, out = self.run_texts(many, "--limit", "1000")
        self.assertEqual(graph["comments"]["returned"], 1000)
        self.assertLessEqual(len(out), 6 * (4096 + 16000) + 1000 * 220 + 4096)

    def test_usage(self):
        path = self.write("u.vi", vi())
        for extra in (["--text-offset", "0"], ["--texts", "--text-offset", "-1"],
                      ["--texts", "--text-offset", "x"], ["--texts", "--limit", "0"]):
            with self.subTest(extra=extra):
                code, result = hs.read_graph(path, "BDHb", None, *extra)
                self.assertEqual((code, result["reason"], result["diagram_graph"], result["limits"]),
                                 (1, "usage", None, hs.GRAPH_LIMITS))

    def test_refusals_are_those_of_the_plain_command(self):
        raw = vi([comment(40, b"x")])
        for name, broken in (("no FPHb", hs.rebuild(raw, drop=[("FPHb", 0)])),
                             ("bad BDHb", hs.rebuild(raw, {("BDHb", 0): b"\x00"}))):
            with self.subTest(name):
                path = self.write("r.vi", broken)
                plain = hs.graph_stdout(path)
                self.assertNotEqual(plain[0], 0)
                self.assertEqual(hs.graph_stdout(path, "BDHb", "--texts"), plain)

    def test_types_are_not_read(self):
        raw = hs.rebuild(vi([comment(40, b"x")]), drop=[("VCTP", 0), ("DTHP", 0)])
        graph, _ = self.run_texts(raw)
        self.assertEqual(graph["comments"]["entries"][0]["text"], "x")

    def test_help_names_the_vi_description(self):
        proc = hs.rs.run_cli(hs.GRAPH_COMMAND, "--help")
        text = " ".join(proc.stdout.decode("utf-8").split())
        self.assertIn("--texts", text)
        self.assertIn("--text-offset", text)
        self.assertIn("VI description", text)


def separate_texts(raw):
    """`(description bytes or None, [(uid, diagram uid, bytes)])` by struct, zlib and the test-side
    heap parser; comments are `SL__label` entries of a `SL__diag` node's `OF__zPlaneList`."""
    description, heap = None, None
    for block_type, _, payload in hs.block_payloads(raw):
        if block_type == "STRG" and description is None:
            description = payload[4:4 + struct.unpack(">I", payload[:4])[0]]
        elif block_type == "BDHb":
            heap = zlib.decompress(payload[4:])
    stack, comments = [], []
    for entry in hs.second_parse(heap):
        if entry["scope"] == 2:
            done = stack.pop()
            if done["comment"] is not None:
                comments.append(done["comment"])
            continue
        attrs = dict(entry["attrs"])
        here = {"tag": entry["tag"], "cls": attrs.get(-2), "uid": attrs.get(-3), "comment": None}
        if (here["cls"] == 10 and len(stack) > 1 and stack[-1]["tag"] == 303
                and stack[-2]["cls"] == 27):
            here["comment"] = [here["uid"], stack[-2]["uid"], None]
        if entry["tag"] == 3 and len(stack) > 1 and stack[-1]["tag"] == 270:
            owner = stack[-2]["comment"]
            if owner is not None:
                owner[2] = bytes(entry["body"])
        if entry["scope"] == 0:
            stack.append(here)
    return description, comments


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (CORPUS and CORPUS.is_dir()):
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")

    def read(self, relative, file_sha, *extra):
        path = CORPUS / relative
        self.assertEqual(rsrc.sha256_bytes(path.read_bytes()), file_sha)
        code, result = hs.read_graph(path, "BDHb", None, "--texts", *extra)
        self.assertEqual(code, 0, result["message"])
        return result["diagram_graph"]

    def assert_text(self, found, size, sha, first=None, last=None):
        self.assertIsNone(found["text_hex"])
        self.assertEqual((found["text_bytes"], found["text_truncated"]), (size, False))
        self.assertEqual(hashlib.sha256(found["text"].encode("ascii")).hexdigest(), sha)
        if first is not None:
            self.assertEqual((found["text"][:40], found["text"][-40:]), (first, last))

    def rows(self, graph):
        return [(e["node"], e["uid"], e["diagram"], e["text_bytes"])
                for e in graph["comments"]["entries"]]

    def test_t1_description_and_comment(self):
        args = ("Core/ActorFramework/Report Error Msg/Send Error Report.vi",
                "ff132a7fadc885c92af5e78352521e42f3b772b4001439d95ff6e11ac9c5c340")
        graph = self.read(*args)
        found = graph["vi_description"]
        self.assertEqual((found["strg_blocks"], found["offset"]), (1, 1548))
        self.assert_text(found, 506,
                         "946651d9a3abcd148b54e58402065e4c459195c6e7f9e10291e101253fcfaf8b",
                         "This message is <b>DEPRECATED</b>.  Plea",
                         "ill cause the actor to stop running.</p>")
        self.assertEqual(self.rows(graph), [(0, 831, 126, 304)])
        self.assert_text(graph["comments"]["entries"][0], 304,
                         "bc546eb7b8000e655e6e7d54904a5f1f4267cfa51352965dd44e5ada53b81a0b",
                         "NOTE: Modifying this VI will change its ",
                         "n modify without affecting other users.\n")
        tail = self.read(*args, "--text-offset", "256")["comments"]["entries"][0]
        self.assertEqual(four(tail), ("t you can modify without affecting other users.\n", None,
                                      304, False))

    def test_t2_no_texts(self):
        graph = self.read("Providers/MessageRescripter/Support/Derive Target Method Name.vi",
                          "eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f")
        self.assertEqual(graph["vi_description"],
                         {"strg_blocks": 0, "offset": None, **NULLS})
        self.assertEqual((graph["comments"]["total_comments"], graph["comments"]["returned"],
                          graph["comments"]["next_offset"]), (0, 0, None))

    def test_t3_longest_description(self):
        graph = self.read("Core/ActorFramework/Actor/Count Actors.vi",
                          "aac561d5d37599302c34778c1f3928ddd86ee6f1ed843a953f948519cde65d27")
        self.assertEqual(graph["vi_description"]["offset"], 988)
        self.assert_text(graph["vi_description"], 1251,
                         "6f5bbbc355034898413b3aac55f4ea9acbfc61fc0df402059811598992f8cf12",
                         "This VI compensates for a behavior of th",
                         "or of the runtime engine will not occur.")
        self.assertEqual(self.rows(graph), [(0, 249, 3, 116), (1, 778, 3, 217)])
        for entry, sha in zip(graph["comments"]["entries"], (
                "80085e1845115a1d38fffccc82c020a2806d16d411127c0820259e3d21a60f2a",
                "d9b58d03fdb498e6c0bbe157f686acd9329809b94514633d8508f8563461cea7")):
            self.assert_text(entry, entry["text_bytes"], sha)

    def test_t4_line_ends(self):
        found = self.read("Providers/AddActor/CreateNewWizard_Init.vi",
                          "dca20ef08d69d015896585b0aeaf97935732c127fdcaa2d5bb593e773a2a506a")
        self.assertEqual(found["vi_description"]["offset"], 736)
        self.assert_text(found["vi_description"], 576,
                         "2a002400bd1af1af8f174050c1fd34d1ae19b0f546ba3ff39b772bc79c00d519",
                         "NI Confidential \n\n/**\n@brief This VI is ",
                         "v** VIs, such as mxLvCreateItems.vi.\r\n*/")
        found = self.read("Providers/AddActor/CreateNewWizard_Interface.vi",
                          "76e914e622f35502648256c27893612ea71b805de4c9528a5db33c4a3fc97d22")
        self.assertEqual(found["vi_description"]["offset"], 760)
        self.assert_text(found["vi_description"], 539,
                         "b391bc9499becc85118362b9348ec789a3be37dfa8995af6775b3e795d9c81ca")

    def test_t5_long_comment(self):
        graph = self.read(
            "Providers/MessageMakerProvider/AFPP Shared/Update Target Tag - PPL Path.vi",
            "1464481dd98a1310e2114654e735c6ef2cbcd1a608fe1ad1f86e41a702c9a478")
        self.assertEqual(graph["vi_description"]["strg_blocks"], 0)
        self.assertEqual(self.rows(graph), [(10, 1204, 3, 714), (13, 1889, 444, 6),
                                            (16, 1903, 500, 7), (20, 1720, 868, 31)])
        entries = graph["comments"]["entries"]
        self.assert_text(entries[0], 714,
                         "5a859ef63e14a775363eb077f081b904a9abed6c9d619da270a9ea6bdf756b8a",
                         'Look for PPLs containing "Actor Framewor',
                         "e wrote for the rest of the AF provider.")
        self.assertEqual([e["text"] for e in entries[1:]],
                         ["No PPL", "One PPL", "More than one PPL is prohibited"])

    def test_t6_zero_byte_and_padded_description(self):
        graph = self.read("Providers/AddActor/Support/Add Actor Library to Project.vi",
                          "fe86b394ca8f0a38db50d7a7e57a3ad4010a3d953c79b1b536d032e64cb0f13a")
        by_node = {e["node"]: e for e in graph["comments"]["entries"]}
        self.assertEqual([(by_node[n]["uid"], by_node[n]["diagram"], by_node[n]["text_bytes"])
                          for n in (4, 6)], [(984, 816, 98), (995, 822, 1)])
        self.assertEqual(by_node[6]["text"], "\x00")
        graph = self.read(
            "Core/ActorFramework/Time-Delayed Send Message/Time-Delayed Send Message.vi",
            "4f489c0ba144e203674e3f8f74646c5affd21339e8f1eb3815105805e410c791")
        self.assertEqual(graph["vi_description"]["offset"], 404)
        self.assert_text(graph["vi_description"], 111,
                         "76823099c1768e59d090cf17271fa7005cf9f8bdeb864a4ec3726b6850662c93")
        self.assertEqual(graph["comments"]["total_comments"], 5)

    def test_every_text_against_a_separate_parse(self):
        files = sorted(p for p in CORPUS.rglob("*")
                       if p.is_file() and p.suffix in (".vi", ".vim", ".ctl"))
        self.assertEqual(len(files), 415)
        described = commented = 0
        for path in files:
            with self.subTest(path.relative_to(CORPUS).as_posix()):
                description, comments = separate_texts(path.read_bytes())
                code, result = hs.read_graph(path, "BDHb", None, "--texts")
                self.assertEqual(code, 0, result["message"])
                graph = result["diagram_graph"]
                text = graph["vi_description"]["text"]
                self.assertEqual(None if text is None else text.encode("ascii"), description)
                self.assertIsNone(graph["comments"]["next_offset"])
                self.assertEqual([(e["uid"], e["diagram"], e["text"].encode("ascii"))
                                  for e in graph["comments"]["entries"]],
                                 [tuple(c) for c in comments])
                described += description is not None
                commented += len(comments)
        self.assertEqual((described, commented), (114, 440))


if __name__ == "__main__":
    unittest.main()
