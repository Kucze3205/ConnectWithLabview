"""Support for the `read-heap-tree` tests (slice 9; spec docs/research/0270-reading-slice9-spec.md).

Everything here is test-side: an entry encoder and heap builder, a container rebuild with a
replaced block payload, a second framing parser written with `struct`, and the upstream reader
(`LVheap.HeapNode.parseRSRCData` of the pinned pylabview source, extracted by AST as in
`docs/research/poc/verify_poc.py`). Expected values never come from `src/`.
"""
import ast
import functools
import hashlib
import io
import json
import pathlib
import re
import struct
import types
import warnings
import zlib

import read_support as rs
import rsrc_support as rsrc

REPO = rs.REPO
FIXTURES = rsrc.FIXTURES
POC = REPO / "docs" / "research" / "poc"
COMMAND = "read-heap-tree"
HEAP_FIELDS = rs.FIELDS | {"heap"}
HEAP_KEYS = ["selected", "block", "save_versions", "compression", "framing", "names", "entries"]
ENTRY_KEYS = ["index", "offset", "end", "depth", "scope", "tag", "tag_form", "name", "name_source",
              "size_spec", "attributes", "inline_bool", "body"]
LIMIT_WORDS = ("raw body bytes", "not verified LabVIEW names", "no primitive")
WRONG = "0" * 64
ADD = "add-normal.vi"

# Spec `## Measurements`, "Owner fixtures": file -> {heap: (entries, bytes, heap sha256, attribute
# pairs, compressed length, max depth)}. The three-way "same as" cells are spelled out.
_BD = {"add": "8fa30b0cdcf821a492b97f27ce3ae331e7aa9d8e099f98839b80dd8d7d7e9a1a",
       "subtract": "590c529f70453f0bef8e1baa8e1c04aee5b97991ae0052cb1ba4d9317a91920c",
       "subtract-separate": "edd4f2307b5f82c184ac20fcb1f649e433317be9ae1314e6773e4056940ba23b",
       "constant-1": "87b927c23b82755f91789476d27eb0abe229c84664dc02db36fa9843a570643a",
       "constant-2": "b8e21c53d8562fdac2eec9ee62780230059d74356f793947c270dcfc587b39f1"}
_FP = {"add": "502591749f6ebb251619f046990f8264a0386a7a4f6b0b1d9ac3cdb2dc7a21b3",
       "add-separate": "b9b8286147f5a9d206ad3f80d8c7c6a524360f18caff77f77b9b161235960c0b",
       "constant-normal": "458153c412c55bb898683089830400fbd08fa4ccc4c110d4f37df20add02a56e",
       "constant-separate": "2b9c9f4f8317237462eb92ac1a2e8f0d7bc8dcf86791535d7901eb9f49380188"}
OWNER_HEAPS = {
    "add-normal.vi": {"BDHb": (163, 857, _BD["add"], 65, 490, 8),
                      "FPHb": (551, 2746, _FP["add"], 157, 921, 11)},
    "add-separate.vi": {"BDHb": (163, 857, _BD["add"], 65, 490, 8),
                        "FPHb": (550, 2743, _FP["add-separate"], 157, 912, 11)},
    "subtract-normal.vi": {"BDHb": (163, 857, _BD["subtract"], 65, 491, 8),
                           "FPHb": (551, 2746, _FP["add"], 157, 921, 11)},
    "subtract-separate.vi": {"BDHb": (161, 849, _BD["subtract-separate"], 65, 485, 8),
                             "FPHb": (550, 2743, _FP["add-separate"], 157, 912, 11)},
    "constant-1-normal.vi": {"BDHb": (133, 674, _BD["constant-1"], 48, 485, 12),
                             "FPHb": (252, 1274, _FP["constant-normal"], 75, 709, 11)},
    "constant-1-separate-control.vi": {"BDHb": (133, 674, _BD["constant-1"], 48, 485, 12),
                                       "FPHb": (252, 1274, _FP["constant-separate"], 75, 711, 11)},
    "constant-1-separate.vi": {"BDHb": (133, 674, _BD["constant-1"], 48, 485, 12),
                               "FPHb": (252, 1274, _FP["constant-separate"], 75, 711, 11)},
    "constant-2-normal.vi": {"BDHb": (134, 678, _BD["constant-2"], 48, 489, 12),
                             "FPHb": (252, 1274, _FP["constant-normal"], 75, 709, 11)},
    "constant-2-separate.vi": {"BDHb": (134, 678, _BD["constant-2"], 48, 489, 12),
                               "FPHb": (252, 1274, _FP["constant-separate"], 75, 711, 11)},
}


def fixture(name):
    return FIXTURES / name


def fixture_sha(name):
    return rsrc.pins()[name] if name in rsrc.pins() else rs.sha256_file(fixture(name))


# ---- container: read a heap out of a file and rebuild a file with another payload ----

def block_payloads(raw):
    """`[(type, id, payload)]` in table order from the test-side container parser."""
    _, blocks = rsrc.parse_blocks(raw)
    return [(t, rid, raw[off:off + ln]) for t, rid, off, ln in blocks]


def heap_of(raw, heap="BDHb"):
    """The decompressed heap of the unique `heap` block of `raw`, by zlib and the test parser."""
    payloads = [p for t, _, p in block_payloads(raw) if t == heap]
    assert len(payloads) == 1
    return zlib.decompress(payloads[0][4:])


def payload_of(h, declared=None):
    """A block payload: the declared size (UInt32) and the zlib stream of `h`."""
    return struct.pack(">I", len(h) if declared is None else declared) + zlib.compress(h)


def rebuild(raw, replace=None, drop=(), extra=()):
    """`raw` with block payloads replaced (`{(type, id): payload}`), blocks dropped or added."""
    replace = replace or {}
    blocks = [(t, rid, replace.get((t, rid), p)) for t, rid, p in block_payloads(raw)
              if (t, rid) not in drop]
    return rsrc.build(blocks + list(extra))


def with_heap(raw, h, heap="BDHb", declared=None):
    return rebuild(raw, {(heap, 0): payload_of(h, declared)})


def fix_prefix(h):
    return struct.pack(">I", len(h) - 4) + h[4:]


# ---- entry encoder and heap builder (test-side; the spec's header grammar) ----

def u124(v):
    if v < 254:
        return bytes([v])
    return b"\xff" + struct.pack(">H", v) if v < 65536 else b"\xfe" + struct.pack(">I", v)


def s124(v):
    if -126 <= v <= 127:
        return struct.pack(">b", v)
    if -32768 <= v <= 32767:
        return b"\x80" + struct.pack(">h", v)
    return b"\x81" + struct.pack(">i", v)


def s24(v):
    return struct.pack(">h", v) if -32767 <= v <= 32767 else b"\x80\x00" + struct.pack(">i", v)


OPEN, LEAF, CLOSE = 0, 1, 2


def entry(scope, tag, size_spec=0, attrs=(), body=b"", extended=False):
    """The bytes of one heap entry; `body` must fit `size_spec` (1-4 exact, 6 any length)."""
    raw_tag = 1023 if extended else tag + 31
    assert 0 <= raw_tag <= 1023
    out = struct.pack(">H", size_spec << 13 | (1 if attrs else 0) << 12 | scope << 10 | raw_tag)
    if extended:
        out += struct.pack(">i", tag)
    if attrs:
        out += u124(len(attrs)) + b"".join(s124(i) + s24(v) for i, v in attrs)
    if size_spec == 6:
        out += u124(len(body))
    elif 1 <= size_spec <= 4:
        assert len(body) == size_spec
    else:
        assert not body
    return out + body


def heap(*entries):
    """A decompressed heap: the inner length prefix and the entries."""
    data = b"".join(entries)
    return struct.pack(">I", len(data)) + data


def run_repeat(count, tag=5):
    """`[open, count leaves, close]` entries as one heap of `count + 2` entries."""
    leaf = entry(LEAF, tag)
    return heap(entry(OPEN, -7), leaf * count, entry(CLOSE, -7))


# ---- the second framing parser: struct unpacking written here, for well-formed heaps ----

def second_parse(h):
    """Entries of a well-formed heap `h` as dicts: start, end, scope, tag, size_spec, attrs,
    body_offset, body (bytes), depth. No name, no check of the heap beyond what reading needs."""
    out, stack, p = [], [], 4

    def u(fmt, at):
        return struct.unpack_from(fmt, h, at)[0]

    def var_u(at):
        b = h[at]
        if b == 255:
            return u(">H", at + 1), at + 3
        if b == 254:
            return u(">I", at + 1), at + 5
        return b, at + 1

    while p < len(h):
        start = p
        w = u(">H", p)
        p += 2
        size_spec, scope, tag = w >> 13, w >> 10 & 3, (w & 1023) - 31
        if w & 1023 == 1023:
            tag, p = u(">i", p), p + 4
        attrs = []
        if w >> 12 & 1:
            count, p = var_u(p)
            for _ in range(count):
                b = struct.unpack_from(">b", h, p)[0]
                if b == -128:
                    attr, p = u(">h", p + 1), p + 3
                elif b == -127:
                    attr, p = u(">i", p + 1), p + 5
                else:
                    attr, p = b, p + 1
                v = u(">h", p)
                if v == -0x8000:
                    v, p = u(">i", p + 2), p + 6
                else:
                    p += 2
                attrs.append((attr, v))
        if size_spec == 6:
            length, p = var_u(p)
        else:
            length = size_spec if 1 <= size_spec <= 4 else 0
        body_offset, p = p, p + length
        if scope == 2:
            assert stack.pop() == tag
        out.append({"start": start, "end": p, "scope": scope, "tag": tag, "size_spec": size_spec,
                    "attrs": attrs, "body_offset": body_offset, "body": h[body_offset:p],
                    "depth": len(stack)})
        if scope == 0:
            stack.append(tag)
    assert not stack and p == len(h)
    return out


# ---- slice 10 (spec 0274): synthetic forests, entry tuples and the compare command ----

COMPARE_COMMAND = "compare-heap-tree"
COMPARE_FIELDS = rs.FIELDS | {"heap_compare"}
COMPARE_WORDS = ("No LabVIEW was run", "not what a difference means", "is a heuristic",
                 "not verified LabVIEW names")
UID_ATTRIBUTE = -3


def leaf(tag=172, body=b"\x00\x00\x00\x00", uid=None, attrs=(), extended=False, size_spec=None):
    """One leaf entry; `uid` becomes the last attribute -3; the size_spec follows the body
    (1-4 bytes exact, longer 6, empty 0) unless given."""
    pairs = list(attrs) + ([(UID_ATTRIBUTE, uid)] if uid is not None else [])
    if size_spec is None:
        size_spec = len(body) if 1 <= len(body) <= 4 else 6 if body else 0
    return entry(LEAF, tag, size_spec, pairs, body, extended)


def node(tag, *children, uid=None, attrs=(), extended=False):
    """An open entry, the `children` (bytes of entries) and its close."""
    pairs = list(attrs) + ([(UID_ATTRIBUTE, uid)] if uid is not None else [])
    return (entry(OPEN, tag, 0, pairs, b"", extended) + b"".join(children)
            + entry(CLOSE, tag, 0, (), b"", extended))


def forest(*parts):
    """A heap: the root open tag -7 at entry 0, the `parts` and its close."""
    return heap(node(-7, *parts))


def entry_tuples(h):
    """`(scope, tag, size_spec, attributes, body, offset, end)` per entry of heap `h`, from the
    test-side parser (`second_parse`), the input of `heapcompare.align`."""
    return [(SCOPES[e["scope"]], e["tag"], e["size_spec"], tuple(e["attrs"]),
             None if e["size_spec"] in (0, 7) else e["body"], e["start"], e["end"])
            for e in second_parse(h)]


def difflib_unmatched(left, right):
    """`(left, right)` counts of entries `difflib.SequenceMatcher` leaves unmatched, comparing
    (scope, tag, size_spec, attributes, body) of the entry tuples (the second method of M§2)."""
    import difflib
    a, b = [t[:5] for t in left], [t[:5] for t in right]
    matched = sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False)
                  .get_matching_blocks())
    return len(a) - matched, len(b) - matched


def positional_differing(left, right):
    """Entries compared by index on the first five tuple items, plus the length difference."""
    return sum(a[:5] != b[:5] for a, b in zip(left, right)) + abs(len(left) - len(right))


def compare_argv(left, right, heap_name, lsha=None, rsha=None, *extra):
    """The arguments of a `compare-heap-tree` call; a hash defaults to the file's sha256."""
    left, right = pathlib.Path(left), pathlib.Path(right)
    lsha = rsrc.sha256_bytes(left.read_bytes()) if lsha is None else lsha
    rsha = rsrc.sha256_bytes(right.read_bytes()) if rsha is None else rsha
    return [COMPARE_COMMAND, str(left), str(right), "--heap", heap_name,
            "--expect-left-sha256", lsha, "--expect-right-sha256", rsha, *extra]


def compare_trees(left, right, heap_name="BDHb", lsha=None, rsha=None, *extra):
    """`(exit code, result)` of `compare-heap-tree` through `cli.main` in this process, with the
    checks of `rsrc.run_main_checked` (empty `TMPDIR`, both inputs unchanged)."""
    code, out, _ = rsrc.run_main_checked(compare_argv(left, right, heap_name, lsha, rsha, *extra),
                                         [left, right])
    return code, json.loads(out)


def compare_stdout(left, right, heap_name="BDHb", *extra):
    """`(exit code, stdout text)` of the same call, for the output bound."""
    code, out, _ = rsrc.run_main_checked(compare_argv(left, right, heap_name, None, None, *extra),
                                         [left, right])
    return code, out


# ---- the upstream reader, extracted by AST from the pinned source ----

def check_pinned():
    """Assert that the pinned sources are the files `source-provenance.json` names."""
    for record in json.loads((POC / "source-provenance.json").read_text()):
        assert hashlib.sha256((POC / record["file"]).read_bytes()).hexdigest() == record["sha256"]


def source_function(path, name, namespace):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        module = ast.parse(pathlib.Path(path).read_text())
        found = [n for n in ast.walk(module) if isinstance(n, ast.FunctionDef) and n.name == name]
        assert len(found) == 1, name
        exec(compile(ast.Module(body=found, type_ignores=[]), str(path), "exec"), namespace)
    return namespace[name]


_UPSTREAM = {}


def upstream_parser():
    """`parseRSRCData` of the pinned `LVheap.py`, with `LVmisc` from the pinned `LVmisc.py`."""
    if "parse" not in _UPSTREAM:
        check_pinned()
        misc_ns = {}
        misc = types.SimpleNamespace(**{
            n: source_function(POC / "LVmisc-source.txt", n, misc_ns)
            for n in ("readVariableSizeFieldU124", "readVariableSizeFieldS124",
                      "readVariableSizeFieldS24")})
        warnings_seen = []
        namespace = {"LVmisc": misc, "attributeValueIntToIntOrEn": lambda key, val, obj: val,
                     "eprint": lambda *args: warnings_seen.append(args)}
        _UPSTREAM["parse"] = source_function(POC / "LVheap-source.txt", "parseRSRCData", namespace)
        _UPSTREAM["warnings"] = warnings_seen
    return _UPSTREAM["parse"]


def upstream_walk(h):
    """Walk heap `h` entry by entry with the upstream reader: `(start, end, attribs, content)`.

    The 2-byte header, the extended tag id, `hasAttrList` and `sizeSpec` are decoded here with
    `struct`; `parseRSRCData` starts after them and the next entry starts where upstream's
    stream stopped. Nothing is taken from the command or from `second_parse`.
    """
    parse = upstream_parser()
    stream, p, out = io.BytesIO(h), 4, []
    while p < len(h):
        w = struct.unpack_from(">H", h, p)[0]
        stream.seek(p + 2 + (4 if w & 1023 == 1023 else 0))
        obj = types.SimpleNamespace(po=types.SimpleNamespace(verbose=0),
                                    parseRSRCContent=lambda: None)
        parse(obj, stream, bool(w & 0x1000), w >> 13)
        out.append((p, stream.tell(), obj.attribs, obj.content))
        p = stream.tell()
    return out


# ---- running the command ----

def read_tree(path, heap_name="BDHb", sha=None, *extra):
    """`(exit code, result)` through `cli.main` in this process, with the checks of
    `rsrc.run_main_checked` (empty `TMPDIR` that stays empty, input unchanged)."""
    path = pathlib.Path(path)
    if sha is None:
        sha = rsrc.sha256_bytes(path.read_bytes())
    argv = [COMMAND, str(path), "--heap", heap_name, "--expect-sha256", sha, *extra]
    code, out, _ = rsrc.run_main_checked(argv, [path])
    return code, json.loads(out)


def all_entries(path, heap_name="BDHb"):
    """Every entry of a heap through `--limit 1000` pages."""
    entries, offset = [], 0
    while offset is not None:
        code, result = read_tree(path, heap_name, None, "--offset", str(offset), "--limit", "1000")
        assert code == 0, result["message"]
        page = result["heap"]["entries"]
        entries += page["entries"]
        offset = page["next_offset"]
    return entries


class HeapWorkspace:
    """A temporary workspace and the slice 9 envelope check shared by the tests."""

    def setUpWorkspace(self):
        import shutil
        import tempfile
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-heap-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.work = self.tmp / "work"
        self.work.mkdir()

    def write(self, name, data):
        path = self.work / name
        path.write_bytes(data)
        return path

    def assert_heap_envelope(self, result):
        """H9 for one result: field set, no native claim, limits words, no forbidden heap key."""
        self.assertEqual(set(result), HEAP_FIELDS)
        self.assertEqual(result["values"], [])
        self.assertIsNone(result["case"])
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertIn("No LabVIEW was run", result["limits"])
        for words in LIMIT_WORDS:
            self.assertIn(words, result["limits"])
        if result["heap"] is None:
            self.assertNotEqual(result["status"], "read")
            return
        self.assertEqual(result["status"], "read")
        self.assertEqual(list(result["heap"]), HEAP_KEYS)
        self.assertTrue({"save_version", "selected_version", "meaning", "type", "primitive",
                         "wire"}.isdisjoint(result["heap"]))
        self.assertEqual(result["heap"]["names"]["source"], "pylabview 5f20e23d")
        for e in result["heap"]["entries"]["entries"]:
            self.assertEqual(list(e), ENTRY_KEYS)
            self.assertFalse(isinstance(e["name"], (int, float)))


# ---- the upstream name resolver (`tagIdToEnum` and friends), for the name tests ----

def upstream_resolver():
    """A namespace with the pinned enums and `tagIdToEnum`, `classIdToEnum`, `parentTopClassEn`,
    `attributeValueIntToIntOrEn` exec'd from `LVheap-source.txt` (AST extraction)."""
    if "names" not in _UPSTREAM:
        import heapnames_gen
        check_pinned()
        namespace = heapnames_gen.load_namespace(POC / "LVheap-source.txt")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            module = ast.parse((POC / "LVheap-source.txt").read_text())
        wanted = {"PHONY_ENUM", "UNRECOGNIZED_TAG", "UNRECOGNIZED_CLASS", "parentNodeTagMatches",
                  "parentTopClassEn", "tagIdToEnum", "classIdToEnum",
                  "attributeValueIntToIntOrEn"}
        nodes = [n for n in module.body
                 if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in wanted]
        assert {n.name for n in nodes} == wanted
        exec(compile(ast.Module(body=nodes, type_ignores=[]), "LVheap-source.txt", "exec"),
             namespace)
        _UPSTREAM["names"] = namespace
    return _UPSTREAM["names"]


def upstream_names(parsed):
    """Per-entry names the upstream resolver gives the entries of `second_parse(h)`: the
    identifier as written in the source, None for an unrecognized tag; the parent chain is built
    from the entries and a close takes its open's name."""
    ns = upstream_resolver()
    out, stack = [], []
    for e in parsed:
        if e["scope"] == 2:
            out.append(stack.pop().name)
            continue
        parent = stack[-1] if stack else None
        node = types.SimpleNamespace(parent=parent, attribs={})
        node.tagEn = ns["tagIdToEnum"](e["tag"], parent)
        node.name = None if isinstance(node.tagEn, ns["UNRECOGNIZED_TAG"]) else node.tagEn.name
        for attr_id, value in e["attrs"]:
            node.attribs[attr_id] = ns["attributeValueIntToIntOrEn"](attr_id, value, node)
        out.append(node.name)
        if e["scope"] == 0:
            stack.append(node)
    return out


def upstream_class_name(tag, value):
    """The identifier of the class member upstream gives attribute -2 `value` on an entry with
    tag `tag` (None when unrecognized)."""
    ns = upstream_resolver()
    node = types.SimpleNamespace(parent=None, attribs={})
    node.tagEn = ns["tagIdToEnum"](tag, None)
    en = ns["classIdToEnum"](value, node)
    return None if isinstance(en, ns["UNRECOGNIZED_CLASS"]) else en.name


# ---- the corpus [env]: H3, H3b, H6, H9 (a pass compares the command with the upstream reader) ----

SCOPES = {0: "open", 1: "leaf", 2: "close"}
CORPUS_SUFFIXES = (".vi", ".ctl", ".vim")


def corpus_paths():
    """Sorted `.vi/.ctl/.vim` of `actor-framework/` then `pylavi/` of the cache (`.git` skipped)
    and the nine owner fixtures, in that order."""
    found = rsrc.cache_vi_files()
    return found["actor-framework"] + found["pylavi"] + [fixture(n) for n in sorted(OWNER_HEAPS)]


def lvsr_of(raw):
    """First `LVSR` block's first four bytes as hex, by the test parser (None without one)."""
    for t, _, off, ln in rsrc.parse_blocks(raw)[1]:
        if t == "LVSR":
            return raw[off:off + 4].hex()
    return None


def zip_members(workdir):
    """Write the `.vi/.ctl/.vim` members of the `.vip`/`.zip` files of the checkout (sorted walk,
    `zipfile`) into `workdir`; return the paths in order."""
    import os
    import zipfile
    root = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / "actor-framework"
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for name in sorted(filenames):
            path = pathlib.Path(dirpath) / name
            if not name.lower().endswith((".vip", ".zip")) or not zipfile.is_zipfile(path):
                continue
            with zipfile.ZipFile(path) as zf:
                for info in zf.infolist():
                    if info.filename.lower().endswith(CORPUS_SUFFIXES):
                        base = pathlib.PurePosixPath(info.filename).name
                        target = pathlib.Path(workdir) / ("%03d-%s" % (len(out), base))
                        target.write_bytes(zf.read(info))
                        out.append(target)
    return out


def command_heap(path, heap_name):
    """`(heap object of the first page, every entry)` of a heap through `--limit 1000` pages."""
    entries, offset, first = [], 0, None
    while offset is not None:
        code, result = read_tree(path, heap_name, None, "--offset", str(offset), "--limit", "1000")
        assert code == 0, (str(path), heap_name, result["message"])
        first = first or result["heap"]
        page = result["heap"]["entries"]
        entries += page["entries"]
        offset = page["next_offset"]
    return first, entries


class CorpusPass:
    """Aggregates over files: the command against the upstream reader (H3) and against the
    upstream name resolver (H6). Headers, starts and ends come from the test side only."""

    def __init__(self):
        import collections
        self.files = self.heaps = self.entries = self.agree_heaps = self.agree_entries = 0
        self.repeated_ids = self.extended = 0
        self.pairs = collections.Counter()
        self.heap_entries = collections.Counter()
        self.size_specs = {"BDHb": collections.Counter(), "FPHb": collections.Counter()}
        self.bodies = self.bodies_40 = self.bodies_128 = 0
        self.lvsr = collections.Counter()
        self.name_compared = self.name_mismatches = 0
        self.null_names = collections.Counter()
        self.null_files = set()
        self.null_tag_files = collections.defaultdict(set)
        self.null_tags = collections.Counter()
        self.mismatches = []

    def bad(self, *what):
        if len(self.mismatches) < 10:
            self.mismatches.append(what)

    def heap(self, path, heap_name, raw):
        """Compare one heap with the upstream reader and the upstream resolver."""
        h = heap_of(raw, heap_name)
        walk = upstream_walk(h)
        names = upstream_names(second_parse(h))
        first, got = command_heap(path, heap_name)
        self.heaps += 1
        self.entries += len(walk)
        self.heap_entries[heap_name] += len(walk)
        framing, ok, stack, depth_max, pairs = first["framing"], True, [], 0, 0
        if (framing["entries"], framing["heap_bytes"], framing["end_offset"],
                framing["heap_sha256"], len(got), first["compression"]["declared_size"]) != (
                len(walk), len(h), walk[-1][1], hashlib.sha256(h).hexdigest(), len(walk), len(h)):
            self.bad(str(path), heap_name, "framing", framing["entries"], len(walk))
            ok = False
        counts = self.size_specs[heap_name]
        local = {}
        for i, ((start, end, attribs, content), e) in enumerate(zip(walk, got)):
            w = struct.unpack_from(">H", h, start)[0]
            size_spec, scope, tag = w >> 13, w >> 10 & 3, (w & 1023) - 31
            if w & 1023 == 1023:
                tag = struct.unpack_from(">i", h, start + 2)[0]
                self.extended += 1
            if scope == 2:
                stack.pop()
            depth = len(stack)
            if scope == 0:
                stack.append(tag)
            depth_max = max(depth_max, depth)
            counts[size_spec] += 1
            local[size_spec] = local.get(size_spec, 0) + 1
            ids = [a["id"] for a in e["attributes"]]
            pairs += len(ids)
            self.repeated_ids += len(ids) - len(set(ids))
            same = ((e["index"], e["offset"], e["end"], e["tag"], e["depth"], e["scope"],
                     e["size_spec"]) == (i, start, end, tag, depth, SCOPES[scope], size_spec)
                    and {a["id"]: a["value"] for a in e["attributes"]} == attribs)
            body = e["body"]
            if size_spec in (0, 7):
                same = same and body is None and e["inline_bool"] is content \
                    and isinstance(content, bool) and content == (size_spec == 7)
            elif content is None:
                same = same and e["inline_bool"] is None and size_spec == 6 and \
                    body == {"offset": end, "length": 0, "hex": ""}
            else:
                self.bodies += 1
                self.bodies_40 += len(content) > 40
                self.bodies_128 += len(content) > 128
                same = same and e["inline_bool"] is None and body["offset"] == end - len(content) \
                    and body["length"] == len(content) and h[end - len(content):end] == content
                if len(content) <= 128:
                    same = same and body["hex"] == content.hex()
                else:
                    same = same and body["hex"] is None \
                        and body["preview_hex"] == content[:40].hex() \
                        and body["sha256"] == hashlib.sha256(content).hexdigest()
            if not same:
                ok = False
                self.bad(str(path), heap_name, i, "entry")
            self.name_compared += 1
            if e["name"] != names[i]:
                self.name_mismatches += 1
                self.bad(str(path), heap_name, i, "name", e["name"], names[i])
            if names[i] is None:
                self.null_names[heap_name] += 1
                self.null_files.add((str(path), heap_name))
                self.null_tag_files[tag].add(str(path))
        if (framing["max_depth"], framing["attribute_pairs"], framing["size_spec_counts"],
                first["names"]["unnamed_entries"]) != (
                depth_max, pairs, {str(k): v for k, v in sorted(local.items())},
                sum(n is None for n in names)):
            ok = False
            self.bad(str(path), heap_name, "framing summary", framing["size_spec_counts"], local)
        self.pairs[heap_name] += pairs
        self.agree_heaps += ok
        self.agree_entries += len(walk) if ok else 0

    def file(self, path):
        raw = pathlib.Path(path).read_bytes()
        self.files += 1
        self.lvsr[lvsr_of(raw)] += 1
        for heap_name in ("BDHb", "FPHb"):
            self.heap(path, heap_name, raw)
        return self


# ---- slice 11: `read-heap-refs` (spec docs/research/0280-reading-slice11-spec.md) ----

REFS_COMMAND = "read-heap-refs"
REFS_FIELDS = rs.FIELDS | {"heap_refs"}
REFS_KEYS = ["selected", "block", "save_versions", "compression", "framing", "names", "rule",
             "summary", "references"]
REFS_FRAMING_KEYS = ["heap_bytes", "heap_sha256", "entries", "end_offset", "max_depth", "balanced"]
REFS_SUMMARY_KEYS = ["definitions", "distinct_uids", "duplicate_uids", "references", "resolved",
                     "unresolved", "ambiguous"]
REFS_BLOCK_KEYS = ["total_references", "offset", "limit", "returned", "next_offset", "path_limit",
                   "references"]
REFS_ROW_KEYS = ["ref", "index", "offset", "depth", "tag", "name", "uid", "state", "target",
                 "owner", "path", "path_depth", "path_truncated"]
REFS_TARGET_KEYS = ["index", "offset", "tag", "name", "class", "class_name", "definitions"]
REFS_OWNER_KEYS = ["index", "tag", "name", "class", "class_name"]
REFS_LIMITS = (
    "No LabVIEW was run. The references are the parser's reading of attribute -3: a leaf entry "
    "that carries a uid and the open entry of the same heap that carries the same uid, as bytes. "
    "A reference not found in this heap may be defined in the other heap or nowhere. No wire "
    "direction, execution order, data type or behaviour is claimed, and no body is decoded.")
REFS_WORDS = ("the parser's reading", "not found in this heap", "No wire direction")
REFS_RULE = {"definition": "open entry with attribute -3",
             "reference": "leaf entry with attribute -3",
             "match": "same attribute -3 value in the same heap, lowest entry index",
             "reading": "parser's reading, not LabVIEW dataflow"}
REFS_NAMES = {"source": "pylabview 5f20e23d", "source_file": "LVheap.py",
              "source_sha256": "379d6645839ade727257387be4529c47dcd6481cb7cf177ae11e782ec996a7f0",
              "note": "labels as defined in the pinned source; not verified LabVIEW names"}


def refs_argv(path, heap_name, sha=None, *extra):
    """The arguments of a `read-heap-refs` call; the hash defaults to the file's sha256."""
    path = pathlib.Path(path)
    sha = rsrc.sha256_bytes(path.read_bytes()) if sha is None else sha
    return [REFS_COMMAND, str(path), "--heap", heap_name, "--expect-sha256", sha, *extra]


def read_refs(path, heap_name="BDHb", sha=None, *extra):
    """`(exit code, result)` of `read-heap-refs` through `cli.main` in this process, with the
    checks of `rsrc.run_main_checked` (empty `TMPDIR` that stays empty, input unchanged)."""
    code, out, _ = rsrc.run_main_checked(refs_argv(path, heap_name, sha, *extra), [path])
    return code, json.loads(out)


def refs_stdout(path, heap_name="BDHb", *extra):
    """`(exit code, stdout text)` of the same call, for the output bound."""
    code, out, _ = rsrc.run_main_checked(refs_argv(path, heap_name, None, *extra), [path])
    return code, out


def refs_rows(path, heap_name="BDHb"):
    """`(heap_refs object of the first page, every row)` through `--limit 1000` pages."""
    rows, offset, first = [], 0, None
    while offset is not None:
        code, result = read_refs(path, heap_name, None, "--offset", str(offset), "--limit", "1000")
        assert code == 0, (str(path), heap_name, result["message"])
        first = first or result["heap_refs"]
        page = result["heap_refs"]["references"]
        rows += page["references"]
        offset = page["next_offset"]
    return first, rows


def triples(rows):
    """`(entry, uid, target index or None)` per row."""
    return [(r["index"], r["uid"], None if r["target"] is None else r["target"]["index"])
            for r in rows]


def scan_refs(entries):
    """The second method: `(summary, rows)` from the entry dictionaries of `read-heap-tree`
    pages (`all_entries`). A row is `(index, uid, target, owner, path)`; the rule is the spec's
    (last pair -3, open defines, leaf refers, lowest definition index), written independently."""
    defs, refs, stack = {}, [], []
    definitions = 0
    for e in entries:
        if e["scope"] == "close":
            stack.pop()
            continue
        uids = [a["value"] for a in e["attributes"] if a["id"] == UID_ATTRIBUTE]
        if uids and e["scope"] == "open":
            definitions += 1
            defs.setdefault(uids[-1], []).append(e["index"])
        elif uids:
            refs.append((e["index"], uids[-1], list(stack)))
        if e["scope"] == "open":
            stack.append(e["index"])
    rows = [(i, uid, defs[uid][0] if uid in defs else None, p[-1] if p else None, p[-64:])
            for i, uid, p in refs]
    resolved = sum(r[2] is not None for r in rows)
    summary = {"definitions": definitions, "distinct_uids": len(defs),
               "duplicate_uids": sum(len(v) > 1 for v in defs.values()),
               "references": len(rows), "resolved": resolved, "unresolved": len(rows) - resolved,
               "ambiguous": sum(len(defs[r[1]]) > 1 for r in rows if r[2] is not None)}
    return summary, rows


def refs_of_bytes(workspace, h, heap_name="BDHb", *extra):
    """`(exit code, result)` of `read-heap-refs` on a file made of the add fixture with the heap
    block `heap_name` replaced by `h` (`workspace` is a `HeapWorkspace` test)."""
    raw = fixture(ADD).read_bytes()
    return read_refs(workspace.write("synthetic.vi", with_heap(raw, h, heap_name)), heap_name,
                     None, *extra)


# ---- slice 12: `read-heap-values` (spec docs/research/0282-reading-slice12-spec.md) ----

VALUES_COMMAND = "read-heap-values"
VALUES_FIELDS = rs.FIELDS | {"heap_values"}
VALUES_KEYS = ["selected", "block", "save_versions", "compression", "framing", "names", "rules",
               "summary", "values"]
VALUES_FRAMING_KEYS = REFS_FRAMING_KEYS
VALUES_SUMMARY_KEYS = ["rows", "decoded", "raw", "by_name"]
VALUES_BY_NAME_KEYS = ["name", "kind", "decoded", "raw"]
VALUES_BLOCK_KEYS = ["tag", "total_rows", "offset", "limit", "returned", "next_offset",
                     "enclosing_limit", "rows"]
VALUES_ROW_KEYS = ["ref", "index", "offset", "depth", "tag", "name", "kind", "state", "reason",
                   "body", "value", "enclosing"]
VALUES_ENCLOSING_KEYS = ["index", "name", "class", "class_name", "uid"]
VALUES_LIMITS = (
    "No LabVIEW was run. Each value is the parser's reading of body bytes under a fixed rule: "
    "big-endian integers of the stated width, as bytes. The type of a constant, the axes of a "
    "rectangle, the meaning of a term index, of a primitive number and of a TypeID are not "
    "claimed. No input, output, operand order or behaviour is claimed. Bodies not selected stay "
    "raw in read-heap-tree. A text value is the parser's reading of ASCII bytes; the code page of the "
    "file is not read, so bytes above 0x7F stay raw. No claim is made of which object a text "
    "belongs to, or whether it is a label, a caption or a free label.")
VALUES_WORDS = ("the parser's reading", "are not claimed", "No input, output")
VALUES_MESSAGE = "heap body values decoded as computed; see limits"
# The spec's table typed again.
VALUES_RULES = [
    {"name": "OF__bounds", "tag": 14, "kind": "rect", "decoded_when": "length 8",
     "source": "pylabview"},
    {"name": "OF__termBounds", "tag": 266, "kind": "rect", "decoded_when": "length 8",
     "source": "pylabview"},
    {"name": "OF__typeDesc", "tag": 283, "kind": "typeid", "decoded_when": "length 1..8",
     "source": "pylabview"},
    {"name": "OF__parmIndex", "tag": 191, "kind": "int", "decoded_when": "length 1..8",
     "source": "pylabview"},
    {"name": "OF__primIndex", "tag": 202, "kind": "int", "decoded_when": "length 1..8",
     "source": "pylabview"},
    {"name": "OF__primResID", "tag": 203, "kind": "int", "decoded_when": "length 1..8",
     "source": "pylabview"},
    {"name": "OF__ddoUID", "tag": 6, "kind": "int", "decoded_when": "length 1..8",
     "source": "pylabview"},
    {"name": "OF__ConstValue", "tag": 589, "kind": "const", "decoded_when": "length 1, 2, 4 or 8",
     "source": "corpus rule"},
    {"name": "OF__text", "tag": 3, "kind": "text", "decoded_when": "length 1..128, bytes 0x00..0x7F",
     "source": "pylabview"},
]
VALUES_NAMES = [r["name"] for r in VALUES_RULES]
VALUES_WIDTHS = {"rect": (8,), "typeid": tuple(range(1, 9)), "int": tuple(range(1, 9)),
                 "const": (1, 2, 4, 8), "text": tuple(range(1, 129))}
TEXT_CLASS = 1


def values_argv(path, heap_name, sha=None, *extra):
    """The arguments of a `read-heap-values` call; the hash defaults to the file's sha256."""
    path = pathlib.Path(path)
    sha = rsrc.sha256_bytes(path.read_bytes()) if sha is None else sha
    return [VALUES_COMMAND, str(path), "--heap", heap_name, "--expect-sha256", sha, *extra]


def read_values(path, heap_name="BDHb", sha=None, *extra):
    """`(exit code, result)` of `read-heap-values` through `cli.main` in this process, with the
    checks of `rsrc.run_main_checked` (empty `TMPDIR` that stays empty, input unchanged)."""
    code, out, _ = rsrc.run_main_checked(values_argv(path, heap_name, sha, *extra), [path])
    return code, json.loads(out)


def values_stdout(path, heap_name="BDHb", *extra):
    """`(exit code, stdout text)` of the same call, for the output bound."""
    code, out, _ = rsrc.run_main_checked(values_argv(path, heap_name, None, *extra), [path])
    return code, out


def values_rows(path, heap_name="BDHb", tag=None):
    """`(heap_values object of the first page, every row)` through `--limit 1000` pages."""
    rows, offset, first = [], 0, None
    extra = [] if tag is None else ["--tag", tag]
    while offset is not None:
        code, result = read_values(path, heap_name, None, *extra, "--offset", str(offset),
                                   "--limit", "1000")
        assert code == 0, (str(path), heap_name, result["message"])
        first = first or result["heap_values"]
        page = result["heap_values"]["values"]
        rows += page["rows"]
        offset = page["next_offset"]
    return first, rows


def pairs(rows):
    """`(index, name, value)` per row, the form of the spec's tests."""
    return [(r["index"], r["name"], r["value"]) for r in rows]


def scan_values(entries):
    """The second method: the selected rows from the entry dictionaries of `read-heap-tree`
    pages (`all_entries`), with the spec's table typed again in `VALUES_RULES` and the widths
    above. Returns `[(index, name, value or None, state)]` in heap order; a selected entry is a
    leaf with a body whose tag and tree name are one row of the table."""
    by_tag = {r["tag"]: r for r in VALUES_RULES}
    out = []
    classes = []  # per open entry: its last attribute -2, or the class of the entry around it
    for e in entries:
        if e["scope"] == "close":
            classes.pop()
            continue
        if e["scope"] == "open":
            own = [a["value"] for a in e["attributes"] if a["id"] == -2]
            classes.append(own[-1] if own else classes[-1] if classes else None)
            continue
        rule = by_tag.get(e["tag"])
        if e["scope"] != "leaf" or e["body"] is None or rule is None or e["name"] != rule["name"]:
            continue
        if rule["kind"] == "text" and (classes[-1] if classes else None) != TEXT_CLASS:
            continue
        if e["body"]["length"] not in VALUES_WIDTHS[rule["kind"]]:
            out.append((e["index"], e["name"], None, "raw"))
            continue
        raw = bytes.fromhex(e["body"]["hex"])
        if rule["kind"] == "text":
            if max(raw) > 0x7F:
                out.append((e["index"], e["name"], None, "raw"))
                continue
            value = {"text": raw.decode("latin-1")}
        elif rule["kind"] == "rect":
            value = {"ints": list(struct.unpack(">4h", raw))}
        elif rule["kind"] == "const":
            value = {"be_signed": int.from_bytes(raw, "big", signed=True),
                     "be_unsigned": int.from_bytes(raw, "big")}
        else:
            value = {rule["kind"]: int.from_bytes(raw, "big", signed=True)}
        out.append((e["index"], e["name"], value, "decoded"))
    return out


def second_text_rows(h):
    """The text rows of a well-formed heap `h` by the second method of M§Coverage: `(index, body)`
    of each tag 3 leaf with a body whose innermost open raw tag is 270 (`OF__textRec`)."""
    rows, open_tags = [], []
    for index, e in enumerate(second_parse(h)):
        if e["scope"] == 0:
            open_tags.append(e["tag"])
        elif e["scope"] == 2:
            open_tags.pop()
        elif (e["tag"] == 3 and e["size_spec"] not in (0, 7) and open_tags
              and open_tags[-1] == 270):
            rows.append((index, e["body"]))
    return rows


def text_state(body):
    """`(state, reason, value)` of a text body by the spec's decoding steps, typed again."""
    if len(body) > 128:
        return "raw", "length", None
    if any(b >= 0x80 for b in body):
        return "raw", "encoding", None
    return "decoded", None, {"text": "".join(chr(b) for b in body)}


def values_summary(scanned):
    """`(rows, decoded, raw, {name: (decoded, raw)})` of `scan_values` output."""
    by_name = {name: [0, 0] for name in VALUES_NAMES}
    for _, name, _, state in scanned:
        by_name[name][0 if state == "decoded" else 1] += 1
    decoded = sum(v[0] for v in by_name.values())
    raw = sum(v[1] for v in by_name.values())
    return decoded + raw, decoded, raw, {k: tuple(v) for k, v in by_name.items()}


def values_of_bytes(workspace, h, heap_name="BDHb", *extra):
    """`(exit code, result)` of `read-heap-values` on a file made of the add fixture with the
    heap block `heap_name` replaced by `h` (`workspace` is a `HeapWorkspace` test)."""
    raw = fixture(ADD).read_bytes()
    return read_values(workspace.write("synthetic.vi", with_heap(raw, h, heap_name)), heap_name,
                       None, *extra)


# ---- slice 22: `read-heap-wires` (spec docs/research/0317-reading-slice22-spec.md) ----

WIRES_COMMAND = "read-heap-wires"
WIRES_FIELDS = rs.FIELDS | {"heap_wires"}
WIRES_KEYS = ["selected", "block", "save_versions", "compression", "framing", "names", "rule",
              "summary", "signals"]
WIRES_SUMMARY_KEYS = ["signals", "terminal_refs", "tied", "untied", "same_node_signals",
                      "source_flag_agree", "duplicate_term_uids", "wire_forms"]
WIRES_FORMS = ["none", "S", "G", "T", "unparsed"]
WIRES_PAGE_KEYS = ["total_signals", "offset", "limit", "returned", "next_offset", "terminal_limit",
                   "hex_limit", "signals"]
WIRES_ROW_KEYS = ["signal", "index", "offset", "uid", "state", "terminal_count",
                  "terminals_truncated", "terminals", "wire_table"]
WIRES_TERMINAL_KEYS = ["uid", "role", "state", "class_name", "node", "term_index", "obj_flags"]
WIRES_NODE_KEYS = ["index", "uid", "class_name"]
WIRES_WIRE_KEYS = ["index", "offset", "length", "hex", "form"]
WIRES_RULE_KEYS = ["signal", "terminal_definition", "terminals", "node", "source", "obj_flags",
                   "wire_table", "reading"]
WIRES_LIMITS = (
    "No LabVIEW was run. A signal, its terminals and its wire table are the parser's reading of "
    "a byte rule fitted on one family of files. The first listed terminal is called the source "
    "because it agrees with the objFlags bits 0xC000 in the files read; this is not LabVIEW's "
    "meaning of a source, a sink or a wire. The wire table form is a fitted length rule; its flag "
    "byte, point section and numbers are not understood and no geometry is claimed. Two "
    "terminals of one signal on one node are counted and unexplained. No execution order, data "
    "type or behaviour is claimed.")
WIRES_WORDS = ("No LabVIEW was run", "a byte rule", "not LabVIEW's meaning")
WIRES_NAMES_NOTE = "labels as defined in the pinned source; not verified LabVIEW names"
WIRES_CLASS_NAMES = {21: "SL__term", 22: "SL__fPTerm", 29: "SL__sRN", 47: "SL__prim"}


def wires_argv(path, heap_name, sha=None, *extra):
    """The arguments of a `read-heap-wires` call; the hash defaults to the file's sha256."""
    path = pathlib.Path(path)
    sha = rsrc.sha256_bytes(path.read_bytes()) if sha is None else sha
    return [WIRES_COMMAND, str(path), "--heap", heap_name, "--expect-sha256", sha, *extra]


def read_wires(path, heap_name="BDHb", sha=None, *extra):
    """`(exit code, result)` of `read-heap-wires` through `cli.main` in this process, with the
    checks of `rsrc.run_main_checked` (empty `TMPDIR` that stays empty, input unchanged)."""
    code, out, _ = rsrc.run_main_checked(wires_argv(path, heap_name, sha, *extra), [path])
    return code, json.loads(out)


def wires_stdout(path, heap_name="BDHb", *extra):
    """`(exit code, stdout text)` of the same call, for the output bound."""
    code, out, _ = rsrc.run_main_checked(wires_argv(path, heap_name, None, *extra), [path])
    return code, out


def wires_of_bytes(workspace, h, *extra):
    """`(exit code, result)` of `read-heap-wires` on a file made of the add fixture with the `BDHb`
    block replaced by `h` (`workspace` is a `HeapWorkspace` test), as `refs_of_bytes`."""
    raw = fixture(ADD).read_bytes()
    return read_wires(workspace.write("synthetic.vi", with_heap(raw, h, "BDHb")), "BDHb", None,
                      *extra)


def _wire_varints_end(body, p, count):
    """Offset after `count` varints from `p`, or None when one runs past the end."""
    for _ in range(count):
        if p >= len(body):
            return None
        p += 3 if body[p] == 255 else 1
        if p > len(body):
            return None
    return p


def second_wires(h):
    """The second method for slice 22: `(summary, signals)` of the heap `h` from `second_parse`
    (no `heapread`, no `heapwires`), the spec's rules written again. A signal is a dict with
    `index`, `offset`, `uid`, `terminals` (dicts `uid`, `resolved`, `class`, `node` (entry index),
    `node_uid`, `node_class`, `term_index`, `obj_flags`), `tied` and `wire` (`index`, `offset`,
    `length`, `hex`, `form`, or None). Classes are numbers."""
    es = second_parse(h)
    parent, kids, stack = [], {}, []
    for i, e in enumerate(es):
        if e["scope"] == 2:
            stack.pop()
            parent.append(None)
            continue
        parent.append(stack[-1] if stack else None)
        kids.setdefault(parent[i], []).append(i)
        if e["scope"] == 0:
            stack.append(i)

    def last(i, attr):
        found = [v for a, v in es[i]["attrs"] if a == attr]
        return found[-1] if found else None

    defs, duplicates = {}, 0
    for i, e in enumerate(es):
        if e["scope"] == 0 and e["tag"] == -6 and last(i, -2) in (21, 22) \
                and last(i, -3) is not None:
            if last(i, -3) in defs:
                duplicates += 1
            else:
                defs[last(i, -3)] = i

    def term(i):
        node = None
        if last(i, -2) == 22:
            node = i
        else:
            p = parent[i]
            if p is not None and es[p]["tag"] == 268 and parent[p] is not None:
                node = parent[p]
        flags = None
        for k in kids.get(i, []):
            if es[k]["scope"] == 1 and es[k]["tag"] == 172 and 1 <= len(es[k]["body"]) <= 4:
                flags = int.from_bytes(es[k]["body"], "big")
        return {"class": last(i, -2), "node": node, "obj_flags": flags,
                "term_index": None if node is None or last(i, -2) == 22
                else kids[parent[i]].index(i)}

    def form(b, n):
        if b == b"\x01" and n == 2:
            return "S"
        if len(b) >= 2 and n == 2 and b[0] >= 2 \
                and _wire_varints_end(b, 2, 2 * (b[0] - 2)) == len(b):
            return "G"
        if len(b) >= 2 and n >= 2 and b[0] >= 1 and 2 + b[0] - 1 <= len(b) \
                and _wire_varints_end(b, 2 + b[0] - 1, b[0] - 1) == len(b):
            return "T"
        return "unparsed"

    signals = []
    for i, e in enumerate(es):
        if not (e["scope"] == 0 and e["tag"] == -6 and last(i, -2) == 23):
            continue
        lists = [k for k in kids.get(i, []) if es[k]["scope"] == 0 and es[k]["tag"] == 268]
        uids = [last(k, -3) for k in kids.get(lists[0], [])
                if es[k]["scope"] == 1 and last(k, -3) is not None] if lists else []
        terminals = []
        for uid in uids:
            t = {"uid": uid, "resolved": False, "class": None, "node": None, "node_uid": None,
                 "node_class": None, "term_index": None, "obj_flags": None}
            if uid in defs:
                d = term(defs[uid])
                t["class"] = d["class"]
                if d["node"] is not None:
                    n = d["node"]
                    t.update(resolved=True, node=n, node_uid=last(n, -3),
                             node_class=last(n, -2), term_index=d["term_index"],
                             obj_flags=d["obj_flags"])
            terminals.append(t)
        wires = [k for k in kids.get(i, []) if es[k]["scope"] == 1 and es[k]["tag"] == 456]
        wire = None
        if wires:
            w = es[wires[0]]
            wire = {"index": wires[0], "offset": w["body_offset"], "length": len(w["body"]),
                    "hex": w["body"][:64].hex(), "form": form(w["body"], len(uids))}
        signals.append({"index": i, "offset": e["start"], "uid": last(i, -3),
                        "terminals": terminals, "wire": wire,
                        "tied": bool(terminals) and all(t["resolved"] for t in terminals)})
    tied = [s for s in signals if s["tied"]]
    forms = {name: 0 for name in WIRES_FORMS}
    for s in signals:
        forms["none" if s["wire"] is None else s["wire"]["form"]] += 1

    def flag(t):
        return (t["obj_flags"] or 0) & 0xC000

    summary = {"signals": len(signals), "terminal_refs": sum(len(s["terminals"]) for s in signals),
               "tied": len(tied), "untied": len(signals) - len(tied),
               "same_node_signals": sum(len({t["node"] for t in s["terminals"]})
                                        < len(s["terminals"]) for s in tied),
               "source_flag_agree": sum(flag(s["terminals"][0]) == 0
                                        and all(flag(t) != 0 for t in s["terminals"][1:])
                                        for s in tied),
               "duplicate_term_uids": duplicates, "wire_forms": forms}
    return summary, signals


def wires_expected_rows(signals, name, first=0):
    """The rows of `heap_wires.signals.signals` that `second_wires` signals predict, from the
    spec's row shape; `name(class)` maps a class number to its label (the tag is not needed)."""
    rows = []
    for ordinal, s in enumerate(signals, first):
        terminals = []
        for position, t in enumerate(s["terminals"][:16]):
            node = None
            if t["resolved"]:
                node = {"index": t["node"], "uid": t["node_uid"],
                        "class_name": None if t["node_class"] is None else name(t["node_class"])}
            terminals.append({"uid": t["uid"], "role": "source" if position == 0 else "sink",
                              "state": "resolved" if t["resolved"] else "unresolved",
                              "class_name": None if t["class"] is None else name(t["class"]),
                              "node": node, "term_index": t["term_index"],
                              "obj_flags": t["obj_flags"]})
        rows.append({"signal": ordinal, "index": s["index"], "offset": s["offset"],
                     "uid": s["uid"], "state": "tied" if s["tied"] else "untied",
                     "terminal_count": len(s["terminals"]),
                     "terminals_truncated": len(s["terminals"]) > 16, "terminals": terminals,
                     "wire_table": s["wire"]})
    return rows


# ---- slice 24 (spec 0321): read-diagram-graph ----

GRAPH_COMMAND = "read-diagram-graph"
GRAPH_LIMITS = (
    "No LabVIEW was run. Nodes, terminals, diagrams, frames and peers are the parser's reading of "
    "heap entries under the listed rules, checked on one family of files. A node is not given a "
    "callee name, function.name is looked up from two stored numbers in a table made from labels "
    "of one LabVIEW version and an authoring record (not read from this file, not checked in "
    "LabVIEW), a slot is not a "
    "verified connector index, and source and sink come "
    "from the listed order of a signal, not from LabVIEW's meaning of wire direction. A label is "
    "stored text, not a verified callee or terminal name; a terminal label is the one stored in "
    "the terminal's VCTP type descriptor, the stored name of a type, which for a subVI terminal "
    "normally but not always equals the callee's terminal name. Frame values, default frames, tunnel modes and paired "
    "registers are unverified. No execution order or behaviour is claimed, except function_names.operand_order. Node, method, XNode and "
    "item names are stored bytes, not what LabVIEW displays; XNode text is read for Error Ring only.")
GRAPH_RULE = {
    "node": "a classed array element of a diagram's zPlaneList or nodeList, or of a sequenceList, "
            "that owns a termList or sequenceList or is a label; and every front panel terminal",
    "order": "rows in the order the termList of each node opens; a node without one, and a front "
             "panel terminal, at its own entry",
    "diagram": "the uid of the nearest enclosing diagram; chain lists structure uid and frame "
               "position, outermost first",
    "terminal": "a term or fPTerm entry of a node's termList; the slot is its position there",
    "signal": "the first listed terminal of a signal's first termList is called the source, the "
              "others sinks",
    "type": "the typeDesc of the terminal's DCO, or for a terminal of an sRN node that of the DCO "
            "named by its OF__innerLpTunDCO when that one has a typeDesc, joined to VCTP through "
            "DTHP as read-heap-values --types does",
    "constant": "the ConstValue of a bDConstDCO held inline by a terminal of an sRN node",
    "label": "stored text, ASCII as a string, otherwise hex; the first 256 bytes; of a front panel terminal the first SL__label with OF__partID 16 in the OF__partsList of the DCO's OF__ddo, null without one; of a terminal the label stored in the VCTP type descriptor of its flat_index (the nested one of a typedef), the first 128 bytes, at an offset computed from the type code: for a constant it matched the heap name label in the corpus, for a subVI terminal it normally, not always, equals the callee's terminal name",
    "case_values": "of an SL__select, from OF__SelectRangeArray32, or 64 when that is empty: "
                   "ranges are [frame, start, end, start_type, end_type] as stored, frame a "
                   "position in frames; for a string selector start and end are positions in "
                   "strings; range types are not interpreted; a frame without a range is the "
                   "default, default_frame null reading as 0",
    "tunnel": "of an SL__lpTun DCO: type is OF__TunnelType as stored, null when absent; 1 was "
              "auto-indexing in every corpus case, 2 is not named; conditional is "
              "OF__IsConditional",
    "reading": "a byte rule fitted on one family of files, not LabVIEW's meaning"}


def graph_argv(path, heap_name, sha=None, *extra):
    """The arguments of a `read-diagram-graph` call; the hash defaults to the file's sha256."""
    path = pathlib.Path(path)
    sha = rsrc.sha256_bytes(path.read_bytes()) if sha is None else sha
    return [GRAPH_COMMAND, str(path), "--heap", heap_name, "--expect-sha256", sha, *extra]


def read_graph(path, heap_name="BDHb", sha=None, *extra):
    """`(exit code, result)` of `read-diagram-graph` through `cli.main` in this process."""
    code, out, _ = rsrc.run_main_checked(graph_argv(path, heap_name, sha, *extra), [path])
    return code, json.loads(out)


def graph_stdout(path, heap_name="BDHb", *extra):
    """`(exit code, stdout text)` of the same call."""
    code, out, _ = rsrc.run_main_checked(graph_argv(path, heap_name, None, *extra), [path])
    return code, out


def graph_of_bytes(workspace, raw, *extra):
    """`(exit code, result)` of `read-diagram-graph` on the file bytes `raw`."""
    return read_graph(workspace.write("synthetic.vi", raw), "BDHb", None, *extra)


def _graph_tree(h):
    """`(entries, definitions)` of heap `h` from `second_parse`, with parent and child links."""
    entries, stack, defs = [], [], {}
    for index, e in enumerate(second_parse(h)):
        if e["scope"] == 2:
            stack.pop()
            continue
        attrs = dict(e["attrs"])
        n = {"index": index, "offset": e["start"], "tag": e["tag"], "cls": attrs.get(-2),
             "uid": attrs.get(-3), "body": bytes(e["body"]), "size": e["size_spec"],
             "open": e["scope"] == 0,
             "parent": stack[-1] if stack else None, "kids": []}
        if stack:
            stack[-1]["kids"].append(n)
        entries.append(n)
        if n["cls"] is not None and n["uid"] is not None:
            defs.setdefault(n["uid"], n)
        if n["open"]:
            stack.append(n)
    return entries, defs


@functools.lru_cache(maxsize=None)
def _contract_names():
    """`## Name table` of the contract 0341, read from its text, and Add (authoring.md)."""
    path = pathlib.Path(__file__).resolve().parents[1] / "docs/research/0341-primitive-names.md"
    rows = re.findall(r'^\| (\d+) \| (\d+|null) \| `"(.*)"` \|', path.read_text("utf-8"), re.M)
    table = {(int(r), None if i == "null" else int(i)): name for r, i, name in rows}
    return {**table, (1050, 103): "Add"}


def second_graph(bd, fp):
    """The second method for slice 24: `(summary, rows)` of the decompressed heaps `bd` and `fp`
    by the spec's collection rules and tag and class numbers, without `heapread` or `heapgraph`.
    A row has every key of the command's row; a terminal lacks `type`, `flat_index`, `const`."""
    from lvagent import heapnames

    entries, defs = _graph_tree(bd)
    fp_defs = _graph_tree(fp)[1]

    def child(n, tag):
        return None if n is None else next((k for k in n["kids"] if k["tag"] == tag), None)

    def of_class(n, cls):
        return None if n is None else next((k for k in n["kids"] if k["cls"] == cls), None)

    def uid_of(n):
        return None if n is None else n["uid"]

    def number(n):
        if n is None or not 1 <= len(n["body"]) <= 4:
            return None
        return int.from_bytes(n["body"], "big", signed=True)

    def function(n):
        if n["cls"] != 47:
            return None
        res, index = child(n, 203), child(n, 202)
        pair = number(res), number(index)
        name = None if index is not None and pair[1] is None else _contract_names().get(pair)
        return {"primResID": pair[0], "primIndex": pair[1], "name": name,
                "operand_slots": [2, 1] if pair == (1051, 104) else None}

    def text(n, key):
        leaf = child(child(n, 270), 3)
        if leaf is None:
            return {key: None, key + "_hex": None, key + "_truncated": None}
        head = leaf["body"][:256]
        plain = all(b < 128 for b in head)
        return {key: head.decode("ascii") if plain else None,
                key + "_hex": None if plain else head.hex(),
                key + "_truncated": len(leaf["body"]) > 256}

    def stored(body, key):  # slice 27 (contract 0327): the text rule of labels
        if body is None:
            return {key: None, key + "_hex": None, key + "_truncated": None}
        head = body[:256]
        plain = all(b < 128 for b in head)
        return {key: head.decode("ascii") if plain else None,
                key + "_hex": None if plain else head.hex(),
                key + "_truncated": len(body) > 256}

    def body_of(n, tag):
        found = child(n, tag)
        return None if found is None else found["body"]

    def names(n):
        xnode = n["cls"] == 261
        display = body_of(n, 318) if xnode else None
        state = body_of(n, 574) if xnode else None
        text = None
        if display == b"Error Ring" and state is not None and len(state) >= 4:
            at = 4 + int.from_bytes(state[:4], "big")
            if at + 4 <= len(state):
                size = int.from_bytes(state[at:at + 4], "big")
                if at + 4 + size <= len(state):
                    text = state[at + 4:at + 4 + size]
        return {**stored(body_of(n, 165), "node_name"), **stored(body_of(n, 151), "method_name"),
                **stored(display, "xnode_name"), **stored(text, "xnode_text"),
                "xnode_state_bytes": None if state is None else len(state)}

    def item_names(d):
        listed = child(d, 206)
        if listed is None:
            return {"item_name_count": None, "item_names": None, "item_names_truncated": None}
        found = [k for k in listed["kids"] if k["tag"] == -6]
        return {"item_name_count": len(found),
                "item_names": [stored(body_of(k, 530), "name") for k in found[:8]],
                "item_names_truncated": len(found) > 8}

    def case_values(n):  # slice 29 (contract 0328)
        arrays = [child(n, 567), child(n, 568)]
        if n["cls"] != 44 or arrays == [None, None]:
            return None

        def elements(a):
            return [] if a is None else [k for k in a["kids"] if k["tag"] == -6]

        def field(k, tag):
            body = body_of(k, tag) if k["cls"] == 930 else None
            return int.from_bytes(body, "big", signed=True) if body and len(body) <= 8 else None

        def string(k):
            if k["open"]:
                return dict.fromkeys(("text", "text_hex", "text_bytes", "text_truncated"))
            head = k["body"][:128]
            plain = all(b < 128 for b in head)
            return {"text": head.decode("ascii") if plain else None,
                    "text_hex": None if plain else head.hex(), "text_bytes": len(k["body"]),
                    "text_truncated": len(k["body"]) > 128}

        ranges = elements(arrays[0]) or elements(arrays[1])
        strings = elements(child(n, 569))
        return {"range_count": len(ranges),
                "ranges": [[field(k, tag) for tag in (4, 0, 1, 2, 3)] for k in ranges[:64]],
                "ranges_truncated": len(ranges) > 64, "string_count": len(strings),
                "strings": [string(k) for k in strings[:64]],
                "strings_truncated": len(strings) > 64}

    def tunnel(d):
        if d is None or d["cls"] != 34:
            return None
        flag = child(d, 610)
        conditional = False if flag is None else {7: True, 0: False}.get(flag["size"])
        return {"type": number(child(d, 607)), "conditional": conditional}

    def element(n):
        return n["open"] and n["tag"] == -6 and n["cls"] is not None

    def is_node(n):
        if not element(n):
            return False
        if n["cls"] == 22 and n["uid"] is not None:
            return True
        if child(n, 268) is None and child(n, 230) is None and n["cls"] != 10:
            return False
        p = n["parent"]
        if p is None:
            return False
        return p["tag"] == 230 or (p["tag"] in (303, 164) and p["parent"] is not None
                                   and p["parent"]["cls"] == 27)

    def order(n):
        terms = child(n, 268)
        return n["index"] if terms is None or n["cls"] == 22 else terms["index"]

    nodes = sorted((n for n in entries if is_node(n)), key=order)
    for n in nodes:
        n["terms"] = []
    owners, unowned, duplicates = {}, 0, 0
    for t in entries:
        if not (element(t) and t["cls"] in (21, 22) and t["uid"] is not None):
            continue
        if t["uid"] in owners:
            duplicates += 1
            continue
        owner, slot = None, None
        if t["cls"] == 22:
            owner = t
        elif t["parent"] is not None and t["parent"]["tag"] == 268 and t["parent"]["parent"]:
            owner = t["parent"]["parent"]
            slot = next(k for k, x in enumerate(t["parent"]["kids"]) if x is t)
        if owner is None or "terms" not in owner:
            owners[t["uid"]] = None
            unowned += 1
        else:
            owners[t["uid"]] = (owner, slot)
            owner["terms"].append((t, slot))

    signals = [n for n in entries if element(n) and n["cls"] == 23]
    uses, unresolved = {}, 0
    for ordinal, s in enumerate(signals):
        listed = child(s, 268)
        refs = [] if listed is None else [k["uid"] for k in listed["kids"]
                                          if not k["open"] and k["uid"] is not None]
        for position, uid in enumerate(refs):
            uses.setdefault(uid, (ordinal, position, refs))
            unresolved += uid not in owners

    def peer(uid):
        found = owners.get(uid)
        return [None, None] if found is None else [found[0]["uid"], found[1]]

    def diagram(n):
        p = n["parent"]
        while p is not None and p["cls"] != 27:
            p = p["parent"]
        return uid_of(p)

    def chain(n):
        parts, cur = [], n
        while cur["parent"] is not None:
            lst, owner = cur["parent"], cur["parent"]["parent"]
            if owner is not None and (lst["tag"] == 230
                                      or (lst["tag"] == 63 and owner["cls"] != 289)):
                k = next(k for k, x in enumerate(lst["kids"]) if x is cur)
                parts.append(f"{'?' if owner['uid'] is None else owner['uid']}.{k}")
            cur = lst
        frame_of = None
        p = n["parent"]
        if p is not None and p["tag"] == 230 and p["parent"] is not None:
            frame_of, parts = parts[0], parts[1:]
        return {"chain": "/".join(reversed(parts[:32])), "chain_truncated": len(parts) > 32,
                "frame_of": frame_of}

    def frames(n):
        diagrams, sequence = child(n, 63), child(n, 230)
        if diagrams is not None and n["cls"] != 289:
            found = [k["uid"] for k in diagrams["kids"]]
        elif sequence is not None:
            found = [uid_of(of_class(child(k, 63), 27)) for k in sequence["kids"]]
        else:
            return {"frame_count": None, "frames": None}
        return {"frame_count": len(found), "frames": found[:64]}

    def terminal(t, slot):
        front = t["cls"] == 22
        dco = uid_of(child(t, 48))
        d = None if dco is None else (fp_defs if front else defs).get(dco)
        i = pair = None
        if d is not None and not front:
            if d["cls"] == 98:
                i = number(child(d, 107))
            pair = uid_of(child(d, 216))
            if pair is None:
                pair = uid_of(child(d, 145))
        signal = role = None
        count, peers = 0, []
        if t["uid"] in uses:
            signal, position, refs = uses[t["uid"]]
            role = "source" if position == 0 else "sink"
            others = refs[1:] if position == 0 else refs[:1]
            count, peers = len(others), [peer(u) for u in others[:16]]
        return {"slot": slot, "uid": t["uid"], "dco": dco,
                "dco_class": None if d is None else heapnames.class_name(d["tag"], d["cls"]),
                "tunnel": tunnel(d), **item_names(d), "i": i, "pair": pair, "signal": signal, "role": role, "peer_count": count,
                "peers": peers}

    rows = []
    for ordinal, n in enumerate(nodes):
        default = None
        if n["cls"] == 44:
            default = number(child(n, 565))
        elif n["cls"] == 205:
            default = number(child(n, 56))
        if n["cls"] == 22:
            d = fp_defs.get(uid_of(child(n, 48)))
            parts = child(child(d, 52), 194)
            label = text(next((k for k in (parts["kids"] if parts else []) if k["cls"] == 10
                               and child(k, 192) is not None
                               and int.from_bytes(child(k, 192)["body"], "big", signed=True) == 16), None), "label")
            selector = text(None, "selector_text")
        else:
            label = text(n if n["cls"] == 10 else child(n, 127), "label")
            selector = text(child(n, 227), "selector_text")
        rows.append({
            "node": ordinal, "index": n["index"], "offset": n["offset"], "uid": n["uid"],
            "class_name": heapnames.class_name(n["tag"], n["cls"]), "function": function(n),
            "diagram": diagram(n), **chain(n), **frames(n), "shown_frame": number(child(n, 46)),
            "default_frame": default, "case_values": case_values(n), **label, **selector, **names(n),
            "terminal_count": len(n["terms"]), "terminals_truncated": len(n["terms"]) > 64,
            "terminals": [terminal(t, slot) for t, slot in n["terms"][:64]]})
    summary = {"nodes": len(nodes), "terminals": len(owners), "signals": len(signals),
               "unowned_terminals": unowned, "unresolved_refs": unresolved,
               "duplicate_term_uids": duplicates}
    return summary, rows


# ---- slice 25 (spec 0324): read-connector-pane ----

PANE_COMMAND = "read-connector-pane"
PANE_LIMITS = (
    "No LabVIEW was run. Slots, the pattern id, the slot count, labels, types and directions are "
    "the parser's reading of FPHb entries under the listed rules, checked on one family of files. "
    "A slot is not verified to be the connector index LabVIEW shows, con_id is a raw number with "
    "no geometry, and direction is bit 0 of the stored object flags, not LabVIEW's meaning. Empty "
    "slots are not listed. Default values and wiring requirement flags are not read. A label is "
    "stored text, not a verified terminal name. No behaviour is claimed.")
PANE_RULE = {
    "pane": "the first OF__conPane entry under SL__rootObject > OF__root; con_id is its "
            "OF__conId, slot_count the attribute -5 of its OF__cons",
    "slot": "one row per SL__arrayElement of OF__cons in stored order; attribute -6, else the "
            "previous slot + 1, the first 0",
    "dco": "uid of the OF__ConnectionDCO child, joined to the first SL__fPDCO with that uid",
    "label": "the OF__textRec text of the first SL__label with OF__partID 16 in the "
             "OF__partsList of the DCO's OF__ddo",
    "type": "the OF__typeDesc of the DCO joined to VCTP through DTHP as read-heap-values "
            "--types does",
    "direction": "bit 0 of OF__objFlags: set is indicator, clear is control",
    "named_types": "per flat_index of the page the stored item names of an enum or name parts of a class "
                   "refnum, and the name parts of every TypeDef (typedef_reason says why one is missing); "
                   "a byte rule, not LabVIEW's meaning; no class, library or file is claimed to exist",
}


def pane_argv(path, sha=None, *extra):
    """The arguments of a `read-connector-pane` call; the hash defaults to the file's sha256."""
    path = pathlib.Path(path)
    sha = rsrc.sha256_bytes(path.read_bytes()) if sha is None else sha
    return [PANE_COMMAND, str(path), "--expect-sha256", sha, *extra]


def read_pane(path, sha=None, *extra):
    """`(exit code, result)` of `read-connector-pane` through `cli.main` in this process."""
    code, out, _ = rsrc.run_main_checked(pane_argv(path, sha, *extra), [path])
    return code, json.loads(out)


def pane_stdout(path, *extra):
    """`(exit code, stdout text)` of the same call."""
    code, out, _ = rsrc.run_main_checked(pane_argv(path, None, *extra), [path])
    return code, out


def second_pane(h):
    """`(slot, dco, OF__conNum or 0)` per connector pane element of the FPHb `h`."""
    root = {"tag": None, "attrs": {}, "body": b"", "kids": []}
    stack = [root]
    for e in second_parse(h):
        if e["scope"] == 2:
            stack.pop()
            continue
        item = {"tag": e["tag"], "attrs": dict(e["attrs"]), "body": e["body"], "kids": []}
        stack[-1]["kids"].append(item)
        if e["scope"] == 0:
            stack.append(item)

    def kid(item, tag):
        return next((k for k in item["kids"] if k["tag"] == tag), None)

    cons = kid(kid(kid(root["kids"][0], 214), 38), 42)  # OF__root, OF__conPane, OF__cons
    con_num, pending = {}, [root]
    while pending:
        item = pending.pop()
        pending += reversed(item["kids"])
        if item["attrs"].get(-2) == 18 and -3 in item["attrs"]:  # SL__fPDCO
            num = kid(item, 37)  # OF__conNum
            con_num.setdefault(item["attrs"][-3], 0 if num is None else
                               int.from_bytes(num["body"], "big", signed=True))
    rows, slot = [], -1
    for element in cons["kids"]:
        if element["tag"] == -6:
            slot = element["attrs"].get(-6, slot + 1)
            ref = kid(element, 0)  # OF__ConnectionDCO
            uid = None if ref is None else ref["attrs"].get(-3)
            rows.append((slot, uid, con_num.get(uid)))
    return rows
