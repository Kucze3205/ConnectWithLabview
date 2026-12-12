"""Shared helpers of tests/test_read_rsrc_*.py (reader slice 5, spec 0259).

Expected values come from the spec's `## Measurements`, from `pins.json` and from the test-side
parser and builder below (written from the spec's table of the container, not from
`lvagent.rsrcread`). pylavi is imported only from the prepared cache, only inside tests.
"""
import contextlib
import hashlib
import io
import json
import os
import pathlib
import shutil
import struct
import sys
import tempfile
import warnings
import zipfile
from unittest import mock

import read_support as rs

REPO = rs.REPO
SPEC = REPO / "docs" / "research" / "0259-reading-slice5-spec.md"
SPEC_SHA256 = "bce6e9a4eadf5c8876a32b32878af4622a18e4d486611f17394ce895838e79f3"
FIXTURES = REPO / "docs" / "research" / "poc" / "pair" / "fixtures"
CORE_CASE = rs.CASES / "vi-actor-core-native-gap.json"
COMMAND = "read-rsrc-inventory"

RSRC_FIELDS = rs.FIELDS | {"rsrc"}
RSRC_KEYS = ["container", "save_versions", "blocks", "strings"]
CONTAINER_KEYS = ["file_type", "creator", "format_version", "data_offset", "data_size",
                  "metadata_offset", "metadata_size", "trailing_bytes", "type_count",
                  "block_count"]
STRINGS_KEYS = ["total_entries", "offset", "limit", "returned", "next_offset", "value_limit",
                "preview_length", "long_values", "omitted", "entries"]

# The eight owner VIs: name -> (size, blocks, types, block digest), from spec `## Measurements`.
OWNER = {
    "add-normal.vi": (6334, 42, 38,
                      "2c027a229430e77f2684da69637a0fb3b8ca10d2997cf0ae6cfcf33cd8a82346"),
    "add-separate.vi": (4128, 24, 24,
                        "1f5c9c6d1bc684a02e6b724c36980b9ce0d6c29d5ee8caf006f57e459162a71b"),
    "constant-1-normal.vi": (5937, 43, 39,
                             "bd44aa2bbb050e0e63ac59596a93aa82cc08c337c1922f326fc05b13639e5c77"),
    "constant-1-separate.vi": (3919, 24, 24,
                               "92924b8a73fa2f81750847ad6d09549cf4f6d710de0717dd14427cf49d560772"),
    "constant-2-normal.vi": (5941, 43, 39,
                             "9ab45a45cab50b59db6488fe6d8cbb4df52af89eef21c34b9170df6f12456edf"),
    "constant-2-separate.vi": (3923, 24, 24,
                               "c8b999f782e2e6296e646bf9db9e2400e9c309510cbd095c854f4b0001cfda5a"),
    "subtract-normal.vi": (6335, 42, 38,
                           "89b22bf5c455d031cc46e085a585085e72c28f80127f764658934020f508bf3a"),
    "subtract-separate.vi": (4129, 24, 24,
                             "d9628a6ef5ee3929f8fbf3eab860f8a58dd14e41d1c728f3c153dab0239993f1"),
}
CONTROL = "constant-1-separate-control.vi"


def pins():
    return json.loads((FIXTURES / "pins.json").read_text(encoding="utf-8"))["files"]


_SHA256 = hashlib.sha256  # bound at import: a test that patches `hashlib.sha256` to count the
# command's calls does not count the helper's own hashing (#1182 finding 2)


def sha256_bytes(data):
    return _SHA256(data).hexdigest()


def blocks_digest(blocks):
    """sha256 of the lines `type id offset length sha256\\n` of a block list (spec V1)."""
    text = "".join(f"{b['type']} {b['id']} {b['offset']} {b['length']} {b['sha256']}\n"
                   for b in blocks)
    return sha256_bytes(text.encode("ascii"))


# ---- test-side parser: struct unpacking written here, for well-formed files only ----

def parse_blocks(raw):
    """`(container fields, [(type, id, offset, length)])` in table order, no validation."""
    ver, = struct.unpack(">H", raw[6:8])
    ftype, creator = raw[8:12].decode("latin-1"), raw[12:16].decode("latin-1")
    meta_off, meta_size, data_off, data_size = struct.unpack(">4I", raw[16:32])
    base = meta_off + 52
    type_count = struct.unpack(">I", raw[base:base + 4])[0] + 1
    blocks = []
    for i in range(type_count):
        t = raw[base + 4 + 12 * i: base + 8 + 12 * i].decode("latin-1")
        n, rel = struct.unpack(">II", raw[base + 8 + 12 * i: base + 16 + 12 * i])
        for e in range(n + 1):
            pos = base + rel + 20 * e
            rid, _, _, drel, _ = struct.unpack(">5I", raw[pos:pos + 20])
            at = data_off + drel
            length, = struct.unpack(">I", raw[at:at + 4])
            blocks.append((t, rid, at + 4, length))
    fields = {"file_type": ftype, "creator": creator, "format_version": ver,
              "data_offset": data_off, "data_size": data_size, "metadata_offset": meta_off,
              "metadata_size": meta_size, "trailing_bytes": len(raw) - meta_off - meta_size,
              "type_count": type_count, "block_count": len(blocks)}
    return fields, blocks


def expected_blocks(raw):
    """The `blocks` list the command must give for `raw`, built by the test-side parser."""
    _, blocks = parse_blocks(raw)
    return [{"type": t, "id": rid, "offset": off, "length": ln,
             "sha256": sha256_bytes(raw[off:off + ln])} for t, rid, off, ln in blocks]


# ---- synthetic builder (spec appendix `build`, re-derived from the table of `## Refusals`) ----

class Layout:
    """Positions of a built file, for the mutations of V7."""

    def __init__(self, meta_off, base, types, tables):
        self.meta_off, self.base, self.types, self.tables = meta_off, base, types, tables

    def type_entry(self, i):
        return self.base + 4 + 12 * i


def build(blocks, file_type=b"LVIN", creator=b"LBVW", data_pad=0, with_layout=False):
    """A valid RSRC file from `[(type, id, payload)]`, blocks of one type adjacent.

    Data section: per block a UInt32 length and the payload padded to 4 bytes (`data_pad`
    extra zero bytes after the data section, a multiple-of-4 violation when not 0 mod 4).
    Metadata: the 32-byte header copy, the five UInt32 `0, 0, 32, 52, names_off`, the type
    count minus one, one `(type, count - 1, list_offset)` per type and one 20-byte
    `(id, 0xFFFFFFFF, 0, rel, 0)` entry per block.
    """
    order = []
    for t, rid, payload in blocks:
        if t not in order:
            order.append(t)
    data = bytearray()
    rels = {}
    for t in order:
        for tt, rid, payload in blocks:
            if tt == t:
                rels[(tt, rid)] = len(data)
                data += struct.pack(">I", len(payload)) + payload + b"\0" * (-len(payload) % 4)
    data_size = len(data)
    data += b"\0" * data_pad
    meta_off = 32 + len(data)
    count = {t: sum(1 for b in blocks if b[0] == t) for t in order}
    meta_size = 56 + 12 * len(order) + 20 * len(blocks)
    header = struct.pack(">4s2sH4s4sIIII", b"RSRC", b"\r\n", 3, file_type, creator, meta_off,
                         meta_size, 32, data_size + data_pad)
    meta = bytearray(header)
    meta += struct.pack(">5I", 0, 0, 32, 52, meta_size)
    meta += struct.pack(">I", len(order) - 1)
    offset = 4 + 12 * len(order)
    tables = {}
    for t in order:
        meta += struct.pack(">4sII", t.encode("latin-1"), count[t] - 1, offset)
        tables[t] = 52 + offset
        offset += 20 * count[t]
    for t in order:
        for tt, rid, payload in blocks:
            if tt == t:
                meta += struct.pack(">5I", rid, 0xFFFFFFFF, 0, rels[(tt, rid)], 0)
    raw = header + bytes(data) + bytes(meta)
    assert len(meta) == meta_size, (len(meta), meta_size)
    if with_layout:
        return raw, Layout(meta_off, meta_off + 52, order, tables)
    return raw


def grouped(blocks):
    """The `(type, id, payload)` list in the table order `build` gives it (types by first use)."""
    order = []
    for b in blocks:
        if b[0] not in order:
            order.append(b[0])
    return [b for t in order for b in blocks if b[0] == t]


def pstr(text):
    """A length-prefixed ASCII string as the `pascal-scan` rule reads it."""
    data = text.encode("ascii")
    assert 4 <= len(data) <= 255
    return bytes([len(data)]) + data


def version_payload(value, extra=b"\0" * 8):
    return struct.pack(">I", value) + extra


CONTROL_BLOCKS = [("LVSR", 0, version_payload(0x20008000)),
                  ("vers", 4, version_payload(0x20018007, b"\0\0\x03abc")),
                  ("TITL", 0, pstr("Hello.vi"))]


# ---- the workspace mixin and the no-native-claim assertion ----

LIMIT_WORDS = ("byte scan", "not a resolved dependency", "may differ")


class NoNativeClaim:
    """Mixin: `assert_rsrc_no_native_claim(result)` (V9) for every result of the command."""

    def assert_rsrc_no_native_claim(self, result):
        self.assertEqual(set(result), RSRC_FIELDS)
        self.assertEqual(result["values"], [])
        self.assertIsNone(result["case"])
        self.assertIsNone(result["root"])
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertIn("No LabVIEW was run", result["limits"])
        for words in LIMIT_WORDS:
            self.assertIn(words, result["limits"])
        if result["rsrc"] is not None:
            self.assertEqual(list(result["rsrc"]), RSRC_KEYS)
            self.assertEqual(set(result["rsrc"]["save_versions"]),
                             {"declarations", "distinct_raw_hex", "note"})
            self.assertTrue(
                {"save_version", "selected"}.isdisjoint(result["rsrc"]),
                "no key of rsrc names one save version")

        def scalars(obj):
            if isinstance(obj, dict):
                for v in obj.values():
                    yield from scalars(v)
            elif isinstance(obj, list):
                for v in obj:
                    yield from scalars(v)
            else:
                yield obj
        for s in scalars(result):
            self.assertNotIn(s, ("correct", "MET"))
            self.assertNotIsInstance(s, float)


class RsrcWorkspace(NoNativeClaim):
    """A temporary workspace and `run_rsrc`: the CLI as a subprocess with an empty `TMPDIR`."""

    def setUpWorkspace(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-rsrc-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.work = self.tmp / "work"
        self.scratch = self.tmp / "scratch"
        self.work.mkdir()
        self.scratch.mkdir()
        self.sentinel = self.write("sentinel.txt", b"sentinel")

    def write(self, name, data):
        path = self.work / name
        path.write_bytes(data)
        return path

    def run_rsrc(self, path, sha=None, *extra, code=None, reason=None, status=None):
        """Run the command on `path` (hash defaults to the file's) and check the invariants."""
        path = pathlib.Path(path)
        if sha is None:
            sha = sha256_bytes(path.read_bytes())
        args = [COMMAND, str(path), "--expect-sha256", sha, *extra]
        before_work = rs.listing(self.work)
        before_hash = {p: rs.sha256_file(p) for p in self.work.iterdir() if p.is_file()}
        got, result = rs.run_json(*args, env_extra={"TMPDIR": str(self.scratch)})
        self.assertEqual(os.listdir(self.scratch), [], "the command created a temporary file")
        self.assertEqual(rs.listing(self.work), before_work)
        self.assertEqual({p: rs.sha256_file(p) for p in self.work.iterdir() if p.is_file()},
                         before_hash)
        self.assert_rsrc_no_native_claim(result)
        if code is not None:
            self.assertEqual((got, result["reason"], result["status"]), (code, reason, status),
                             result["message"])
        return result


def read_inventory(path, sha=None, *extra):
    """`(exit code, result)` through `cli.main` in this process (no subprocess).

    The call carries the V11 guarantees (#1163 f3): `TMPDIR` is a test-owned empty directory
    that must stay empty (`empty_tmpdir` resets the `tempfile` cache) and the input file's
    sha256 is the same before and after.
    """
    path = pathlib.Path(path)
    if sha is None:
        sha = sha256_bytes(path.read_bytes())
    code, out, _ = run_main_checked([COMMAND, str(path), "--expect-sha256", sha, *extra], [path])
    return code, json.loads(out)


def pylavi_modules(test):
    """Import pylavi from the prepared cache or skip the whole test (#1096)."""
    rs.require_cache(test)
    root = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / "pylavi"
    if not (root / "pylavi" / "file.py").is_file():
        test.skipTest("pylavi is not in the prepared cache")
    sys.path.insert(0, str(root))
    try:
        import pylavi.file
        import pylavi.resource_types
        import pylavi.validate
    except Exception as exc:  # any import failure of the cache copy skips the whole test
        test.skipTest(f"pylavi cannot be imported from the cache: {type(exc).__name__}")
    finally:
        sys.path.remove(str(root))
    return pylavi.file, pylavi.resource_types, pylavi.validate


def cache_vi_files():
    """Sorted `.vi/.ctl/.vim` files under `actor-framework/` and `pylavi/` of the cache."""
    root = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"])
    found = {}
    for repo in ("actor-framework", "pylavi"):
        files = []
        for dirpath, dirnames, filenames in os.walk(root / repo):
            dirnames[:] = sorted(d for d in dirnames if d != ".git")
            files += [pathlib.Path(dirpath) / n for n in sorted(filenames)
                      if n.lower().endswith((".vi", ".ctl", ".vim"))]
        found[repo] = files
    return found


# ---- reader slice 6 (spec 0262): the compare command and the slice 5 corrections ----

SPEC6 = REPO / "docs" / "research" / "0262-reading-slice6-spec.md"
SPEC6_SHA256 = "57b8c89a46fa13fa2a8bbc7eec66973800c9c56480f9de6328f369e6e471fd59"
COMPARE = "read-rsrc-compare"
PAIR_DIR = REPO / "docs" / "research" / "poc" / "pair"
COMPARE_KEYS = ["left", "right", "same_file", "whole_file", "summary", "note", "resources"]
SIDE_KEYS = ["path", "size", "sha256", "container", "save_versions"]
WHOLE_KEYS = ["identical", "first_difference", "differing_bytes"]
SUMMARY_KEYS = ["left_blocks", "right_blocks", "both", "equal", "different", "left_only",
                "right_only", "changed", "changed_types"]
RESOURCES_KEYS = ["total_entries", "offset", "limit", "returned", "next_offset", "entries"]
ENTRY_KEYS = ["type", "id", "occurrence", "state", "left", "right", "first_difference",
              "differing_bytes"]
SPAN_KEYS = ["offset", "length", "sha256"]
COMPARE_WORDS = ("No LabVIEW was run", "which bytes differ", "not what a difference means",
                 "may differ")
FORBIDDEN_KEYS = {"save_version", "selected", "meaning", "agree", "verdict", "correct"}
WRONG = "0" * 64

LOGIC = ("BDHb BDPW BFAL GCDI HIST LVSR MUID NUID SUID VICD".split(),
         "BDHb BDPW HIST LVSR".split(), "BDHb BDPW DFDS HIST LVSR RTSG".split(),
         "BDHb BDPW HIST LVSR RTSG".split())
_ADD = ("BDPW BFAL BNID CCST CPC2 CPMp DFDS DLDR DTHP FPHb FPTD GCDI GCPR HIST LIds LVSR NUID "
        "SCSR SUID TM80 VCTP VICD VITS vers").split()
SAVE_TYPES = (_ADD, sorted(_ADD + ["BDHb", "MUID"]), sorted(_ADD + ["CNST"]),
              sorted(_ADD + ["CNST"]))

# The eight owner pairs: (left, right, sizes, blocks, equal/different/left_only/right_only,
# changed types, whole-file differing bytes, row digest, pair JSON sha256); spec 0262 `## Tests`
# C1, C2 and `## Measurements`.
PAIRS = [
    ("add-normal", "subtract-normal", (6334, 6335), (42, 42), (32, 10, 0, 0), LOGIC[0], 4419,
     "4380e7025375cbd28f52f7f7797040a835c2c257664469c9c265529df18992f0",
     "b448884b87a4c665de3da386953b993db0b502a05635f805ef14b5df02830925"),
    ("add-separate", "subtract-separate", (4128, 4129), (24, 24), (20, 4, 0, 0), LOGIC[1], 1337,
     "f4369c4b1c98240ba1d7d29924e1d95ced34efc7c2844dbdfcb257966ae472f9",
     "86b3d8db49fea48fa706fbff0107617122332b3862f941d1ab2e5f0eef964836"),
    ("constant-1-normal", "constant-2-normal", (5937, 5941), (43, 43), (37, 6, 0, 0), LOGIC[2],
     1885, "3efd8772f88535440aada7b671a22765e28f52cfd3134ff414ef57c40645aaeb",
     "16fd8ed26f84896d5c28df3cd8d470953435d8b333a60e908be5dd6476bf71df"),
    ("constant-1-separate", "constant-2-separate", (3919, 3923), (24, 24), (19, 5, 0, 0),
     LOGIC[3], 1315, "4eb1bf02421c4444deab535cc6fb1aadfcec0059ea42a3a090ca811227c70e83",
     "7a3c747f181208800bfe6920702da1e536545960841a4229db2c2d7655e81d62"),
    ("add-normal", "add-separate", (6334, 4128), (42, 24), (16, 7, 19, 1), SAVE_TYPES[0], 6018,
     "322e60af26b124ef1de87e762832afb5e3dc60c406aefc45c70e4dbe62cd2dfa",
     "8b588997da12295ebacbf487ccaa9895828afdc30abb369287961e7fb22dbe71"),
    ("subtract-normal", "subtract-separate", (6335, 4129), (42, 24), (14, 9, 19, 1),
     SAVE_TYPES[1], 6059, "864780ffd58dafe17d7ab1bab26d3b4fac27311f1179be9ae02aa599863a6e05",
     "359893960145ff1bc665b2fa5d3d90d6ba65e34520030ceb1778ca7c110d89f0"),
    ("constant-1-normal", "constant-1-separate", (5937, 3919), (43, 24), (16, 7, 20, 1),
     SAVE_TYPES[2], 5517, "61125075836ecba99238f1643b6019fb27e5d6dcb216def6d8b9437586685503",
     "757417316390d8ca7206fc4f82e2e2517ef03443c52d1aba9a885661896f40fd"),
    ("constant-2-normal", "constant-2-separate", (5941, 3923), (43, 24), (16, 7, 20, 1),
     SAVE_TYPES[3], 5576, "c1a3dc86be43f76a359a69c51ac0077e031df2f13713bf2ebbdca0dfe196cf77",
     "4efa1e2a8ad9fabdc7bf35faa9b7982f3b80c09542b01596912baeeb99189928"),
]


def pair_json_path(left, right):
    return PAIR_DIR / f"{left}--{right}.json"


def pair_state(row):
    """The state a committed pair-JSON resource row gives (test side, from `pair_diff.py`)."""
    one = row["present_in_one_only"]
    if one:
        return one + "_only"
    return "different" if row["raw"]["different"] else "equal"


def row_digest(rows):
    """sha256 of `type id occurrence state left_length left_sha256 right_length right_sha256\\n`
    over `rows` sorted by (type, id, occurrence); `- -` stands for an absent side."""
    def side(s):
        return "- -" if s is None else f"{s[0]} {s[1]}"
    text = ""
    for t, rid, occ, state, left, right in sorted(rows, key=lambda r: r[:3]):
        text += f"{t} {rid} {occ} {state} {side(left)} {side(right)}\n"
    return sha256_bytes(text.encode("ascii"))


def entry_row(entry):
    """A command resource entry as a `row_digest` row."""
    def side(s):
        return None if s is None else (s["length"], s["sha256"])
    return (entry["type"], entry["id"], entry["occurrence"], entry["state"], side(entry["left"]),
            side(entry["right"]))


# ---- builder variants: a repeated (type, id), shared or overlapping data offsets ----

def _block(payload):
    return struct.pack(">I", len(payload)) + payload + b"\0" * (-len(payload) % 4)


def assemble(types, data, file_type=b"LVIN", creator=b"LBVW"):
    """A valid RSRC file from `types` `[(type, [(id, data offset)])]` and the data section."""
    assert len(data) % 4 == 0
    count = sum(len(entries) for _, entries in types)
    meta_off = 32 + len(data)
    meta_size = 56 + 12 * len(types) + 20 * count
    header = struct.pack(">4s2sH4s4sIIII", b"RSRC", b"\r\n", 3, file_type, creator, meta_off,
                         meta_size, 32, len(data))
    meta = bytearray(header)
    meta += struct.pack(">5I", 0, 0, 32, 52, meta_size)
    meta += struct.pack(">I", len(types) - 1)
    offset = 4 + 12 * len(types)
    for t, entries in types:
        meta += struct.pack(">4sII", t.encode("latin-1"), len(entries) - 1, offset)
        offset += 20 * len(entries)
    for _, entries in types:
        for rid, rel in entries:
            meta += struct.pack(">5I", rid, 0xFFFFFFFF, 0, rel, 0)
    return header + bytes(data) + bytes(meta)


def build_entries(blocks, rels=None):
    """`build` for blocks whose `(type, id)` may repeat; `rels` `{table index: data offset}`
    replaces the data offset of the entry at that table position (shared or overlapping data).

    The table order is `grouped(blocks)` (types by first use); `data_offsets(blocks)` gives the
    offsets the blocks have without an override.
    """
    rels = rels or {}
    data, types = bytearray(), []
    for index, (t, rid, payload) in enumerate(grouped(blocks)):
        rel = rels.get(index, len(data))
        data += _block(payload)
        if not types or types[-1][0] != t:
            types.append((t, []))
        types[-1][1].append((rid, rel))
    return assemble(types, data)


def data_offsets(blocks):
    """Data offset of every block of `grouped(blocks)`, in table order, as `build_entries` lays out."""
    out, size = [], 0
    for _, _, payload in grouped(blocks):
        out.append(size)
        size += len(_block(payload))
    return out


def build_sharing(first, shared_type, ids, payload):
    """A file with the blocks `first` (distinct types) and one `shared_type` entry per id in
    `ids`, all pointing at the same data offset (one `payload` stored once)."""
    data, types = bytearray(), []
    for t, rid, p in first:
        types.append((t, [(rid, len(data))]))
        data += _block(p)
    types.append((shared_type, [(rid, len(data)) for rid in ids]))
    data += _block(payload)
    return assemble(types, data)


def patched(raw, pos, value, fmt=">I"):
    return raw[:pos] + struct.pack(fmt, value) + raw[pos + struct.calcsize(fmt):]


def u32_at(raw, pos):
    return struct.unpack(">I", raw[pos:pos + 4])[0]


def both_headers(raw, pos, value, fmt=">I"):
    """Patch a header field in the file header and in its copy at the metadata offset."""
    return patched(patched(raw, pos, value, fmt), u32_at(raw, 16) + pos, value, fmt)


def refusal_mutations(raw, lay):
    """`[(name, bytes, reason)]`: the refusal controls of slice 5 (V7) applied to `raw`."""
    out = [("first-31-bytes", raw[:31], "rsrc-truncated"), ("empty", b"", "rsrc-truncated"),
           ("rsrx", b"RSRX" + raw[4:], "rsrc-bad-magic"),
           ("bytes-4-5", raw[:4] + b"\x0d\x0d" + raw[6:], "rsrc-bad-magic"),
           ("version-2", patched(raw, 6, 2, ">H"), "rsrc-unknown-version"),
           ("version-4", patched(raw, 6, 4, ">H"), "rsrc-unknown-version"),
           ("data-off-36", both_headers(raw, 24, 36), "rsrc-bounds"),
           ("data-size-plus-1", both_headers(raw, 28, u32_at(raw, 28) + 1), "rsrc-bounds"),
           ("meta-off-plus-4", patched(raw, 16, u32_at(raw, 16) + 4), "rsrc-bounds"),
           ("one-byte-short", raw[:-1], "rsrc-bounds"),
           ("meta-size-60", both_headers(raw, 20, 60), "rsrc-bounds")]
    copy = bytearray(raw)
    copy[lay.meta_off + 12] ^= 0x01
    out.append(("second-header-differs", bytes(copy), "rsrc-bounds"))
    for pad in (1, 2, 3):
        out.append((f"data-size-mod4-{pad}", build(CONTROL_BLOCKS, data_pad=pad), "rsrc-bounds"))
    meta_size = u32_at(raw, 20)
    out += [("file-header-size-33", patched(raw, lay.meta_off + 40, 33), "rsrc-table"),
            ("type-count-100000", patched(raw, lay.base, 100000), "rsrc-table"),
            ("offsets-not-increasing",
             patched(raw, lay.type_entry(1) + 8, u32_at(raw, lay.type_entry(0) + 8)),
             "rsrc-table"),
            ("table-starts-at-meta-size", patched(raw, lay.type_entry(0) + 8, meta_size - 52),
             "rsrc-table"),
            ("table-before-type-list", patched(raw, lay.type_entry(0) + 8, 0), "rsrc-table"),
            ("names-off-beyond", patched(raw, lay.meta_off + 48, meta_size + 1), "rsrc-table")]
    entry = lay.meta_off + lay.tables[lay.types[0]] + 12
    out += [("data-offset-far", patched(raw, entry, 0x00FFFF00), "rsrc-block-range"),
            ("length-word-huge", patched(raw, 32, 0x7FFFFFF0), "rsrc-block-range"),
            ("1025-blocks", build([("TITL", i, b"x") for i in range(1025)]), "rsrc-block-limit")]
    return out


# ---- the TMPDIR check that works in process, the open spy and the compare helpers ----

@contextlib.contextmanager
def empty_tmpdir():
    """A test-owned empty directory as the temporary directory; yields it, then asserts it is empty.

    `tempfile` caches the directory it first found (`tempfile.tempdir`), so setting `TMPDIR`
    alone checks nothing for a process that already used `tempfile`: the cache is reset on
    entry and restored on exit.
    """
    scratch = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-scratch-"))
    saved_env, saved_cache = os.environ.get("TMPDIR"), tempfile.tempdir
    os.environ["TMPDIR"] = str(scratch)
    tempfile.tempdir = None
    try:
        yield scratch
        left = os.listdir(scratch)
        if left:
            raise AssertionError(f"the command created a temporary file: {left}")
    finally:
        tempfile.tempdir = saved_cache
        if saved_env is None:
            os.environ.pop("TMPDIR", None)
        else:
            os.environ["TMPDIR"] = saved_env
        shutil.rmtree(scratch, ignore_errors=True)


class OpenSpy:
    """Records every path passed to `open`, `os.open`, `os.lstat` and `os.stat` while active."""

    def __enter__(self):
        self.opened, self.statted = [], []
        real_open, real_os_open = open, os.open
        real_lstat, real_stat = os.lstat, os.stat

        def spy_open(file, mode="r", *a, **k):
            self.opened.append((os.fspath(file) if not isinstance(file, int) else file, mode))
            return real_open(file, mode, *a, **k)

        def spy_os_open(path, *a, **k):
            self.opened.append((os.fspath(path), "os.open"))
            return real_os_open(path, *a, **k)

        def spy_lstat(path, *a, **k):
            self.statted.append(os.fspath(path))
            return real_lstat(path, *a, **k)

        def spy_stat(path, *a, **k):
            self.statted.append(os.fspath(path))
            return real_stat(path, *a, **k)

        self.patches = [mock.patch("builtins.open", spy_open), mock.patch("os.open", spy_os_open),
                        mock.patch("os.lstat", spy_lstat), mock.patch("os.stat", spy_stat)]
        for p in self.patches:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in reversed(self.patches):
            p.stop()

    def touched(self, path):
        """Whether `path` was opened or stat-ed."""
        path = os.fspath(path)
        return any(p == path for p, _ in self.opened) or path in self.statted


def run_main_checked(argv, inputs=(), watch=None):
    """`(exit code, stdout text, OpenSpy)` of `lvagent.cli.main(argv)` in this process.

    The call runs with an empty test-owned `TMPDIR` (that stays empty), the sha256 of every
    path in `inputs` is the same before and after, and so is the listing of every directory in
    `watch` (default: none; #1172 finding 2).
    """
    from lvagent import cli
    before = {str(p): sha256_bytes(pathlib.Path(p).read_bytes()) for p in inputs}
    listed = {str(d): rs.listing(d) for d in watch or ()}
    out = io.StringIO()
    with empty_tmpdir(), OpenSpy() as spy, contextlib.redirect_stdout(out), \
            contextlib.redirect_stderr(io.StringIO()):
        code = cli.main(list(argv))
    after = {str(p): sha256_bytes(pathlib.Path(p).read_bytes()) for p in inputs}
    if before != after:
        raise AssertionError("an input file changed")
    if {str(d): rs.listing(d) for d in watch or ()} != listed:
        raise AssertionError("a watched directory changed")
    return code, out.getvalue(), spy


def compare_argv(left, right, lsha=None, rsha=None, *extra):
    """The arguments of a compare call; each hash defaults to the file's sha256."""
    left, right = pathlib.Path(left), pathlib.Path(right)
    lsha = (sha256_bytes(left.read_bytes()) if left.is_file() else WRONG) if lsha is None else lsha
    rsha = (sha256_bytes(right.read_bytes()) if right.is_file() else WRONG) if rsha is None else rsha
    return [COMPARE, str(left), str(right), "--expect-left-sha256", lsha,
            "--expect-right-sha256", rsha, *extra]


class CompareNoNativeClaim:
    """Mixin: `assert_compare_no_native_claim(result)` (C11) for every compare result."""

    def assert_compare_no_native_claim(self, result):
        self.assertEqual(set(result), RSRC_FIELDS)
        self.assertEqual(len(result), 17)
        self.assertEqual(result["command"], COMPARE)
        self.assertEqual(result["values"], [])
        self.assertIsNone(result["case"])
        self.assertIsNone(result["root"])
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        for words in COMPARE_WORDS:
            self.assertIn(words, result["limits"])
        if result["status"] == "read":
            self.assertEqual(list(result["rsrc"]), ["compare"])
            compare = result["rsrc"]["compare"]
            self.assertEqual(list(compare), COMPARE_KEYS)
            for side in ("left", "right"):
                self.assertEqual(list(compare[side]), SIDE_KEYS)
                self.assertEqual(list(compare[side]["container"]), CONTAINER_KEYS)
                self.assertEqual(set(compare[side]["save_versions"]),
                                 {"declarations", "distinct_raw_hex", "note"})
            self.assertEqual(list(compare["whole_file"]), WHOLE_KEYS)
            self.assertEqual(list(compare["summary"]), SUMMARY_KEYS)
            self.assertEqual(list(compare["resources"]), RESOURCES_KEYS)
            for entry in compare["resources"]["entries"]:
                self.assertEqual(list(entry), ENTRY_KEYS)
                for side in ("left", "right"):
                    if entry[side] is not None:
                        self.assertEqual(list(entry[side]), SPAN_KEYS)
        else:
            self.assertIsNone(result["rsrc"])

        def walk(obj, in_rsrc=False):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if in_rsrc:
                        self.assertNotIn(k, FORBIDDEN_KEYS)
                    yield from walk(v, in_rsrc or k == "rsrc")
            elif isinstance(obj, list):
                for v in obj:
                    yield from walk(v, in_rsrc)
            else:
                yield obj
        for s in walk(result):
            self.assertNotIn(s, ("correct", "MET"))
            self.assertNotIsInstance(s, float)


class CompareWorkspace(CompareNoNativeClaim, RsrcWorkspace):
    """A temporary workspace and `run_compare`: the CLI as a subprocess with an empty `TMPDIR`."""

    def run_compare(self, left, right, lsha=None, rsha=None, *extra, code=None, reason=None,
                    status=None):
        """Run the command on `left` and `right` and check the read-only invariants (C11, C12)."""
        args = compare_argv(left, right, lsha, rsha, *extra)
        inputs = [p for p in (pathlib.Path(left), pathlib.Path(right)) if p.is_file()]
        before_work = rs.listing(self.work)
        before_fixtures = rs.listing(FIXTURES)
        before_hash = {p: rs.sha256_file(p) for p in self.work.iterdir() if p.is_file()}
        before_inputs = [rs.sha256_file(p) for p in inputs]
        got, result = rs.run_json(*args, env_extra={"TMPDIR": str(self.scratch)})
        self.assertEqual(os.listdir(self.scratch), [], "the command created a temporary file")
        self.assertEqual(rs.listing(self.work), before_work)
        self.assertEqual(rs.listing(FIXTURES), before_fixtures)
        self.assertEqual({p: rs.sha256_file(p) for p in self.work.iterdir() if p.is_file()},
                         before_hash)
        self.assertEqual([rs.sha256_file(p) for p in inputs], before_inputs)
        self.assert_compare_no_native_claim(result)
        if code is not None:
            self.assertEqual((got, result["reason"], result["status"]), (code, reason, status),
                             result["message"])
        return result


# ---- bound controls shared by the slice 5 (V15) and slice 6 (C7, C8) tests ----

OVERLAP_BLOCKS = [("LVSR", 0, version_payload(0x20008000)), ("TITL", 0, b"\0\0\0\0abcd"),
                  ("TITL", 1, b"efgh")]
C8_PAYLOAD = (b"\x7e" * 126 + b"\x00") * 8224


def overlap_controls():
    """`[(name, bytes, reason or None)]`: the `rsrc-block-overlap` controls (spec 0262, C7).

    The second `TITL` entry is moved onto the first block (`shared-offset`), to 4 bytes inside
    it where the length word it finds is the zero word of the first payload
    (`inside-previous-block`), or to the first byte after the first block (`touching`, read).
    """
    offsets = data_offsets(OVERLAP_BLOCKS)
    first_end = offsets[1] + len(_block(OVERLAP_BLOCKS[1][2]))
    return [("control", build_entries(OVERLAP_BLOCKS), None),
            ("shared-offset", build_entries(OVERLAP_BLOCKS, {2: offsets[1]}),
             "rsrc-block-overlap"),
            ("inside-previous-block", build_entries(OVERLAP_BLOCKS, {2: offsets[1] + 4}),
             "rsrc-block-overlap"),
            ("touching", build_entries(OVERLAP_BLOCKS, {2: first_end}), None)]


def c8_file():
    """Review #1163 case C2: a `LVSR` block and 64 `LIbd` entries (ids 0-63) sharing one
    1,044,448-byte payload (126 x 0x7E then 0x00, repeated)."""
    assert len(C8_PAYLOAD) == 1044448
    return build_sharing([("LVSR", 0, version_payload(0x20008000))], "LIbd", range(64), C8_PAYLOAD)


def late_bad_range_file():
    """1025 one-byte blocks whose last entry has a bad data offset: `rsrc-block-limit` first."""
    raw, lay = build([("TITL", i, b"x") for i in range(1025)], with_layout=True)
    return patched(raw, lay.meta_off + lay.tables["TITL"] + 20 * 1024 + 12, 0x00FFFF00)


# ---- reader slice 7 (spec 0264): `read-rsrc-member-inventory` ----

SPEC7 = REPO / "docs" / "research" / "0264-reading-slice7-spec.md"
SPEC7_SHA256 = "2c5ef1043c52524ef134a3e2fdbfaee89f49225b851d26560d70df38d8692d95"
MEMBER_COMMAND = "read-rsrc-member-inventory"
RSRC_MEMBER_FIELDS = RSRC_FIELDS | {"member"}
WRITE_MODE_CHARS = set("wax+")


def build_member_zip(entries, stored=(), date_time=(1980, 1, 1, 0, 0, 0)):
    """Zip bytes from `[(name, bytes)]` in that order; duplicates allowed.

    A name listed in `stored` (or every name when `stored` is `True`) is `ZIP_STORED`, the others
    deflate; every entry has the fixed `date_time`, so equal arguments give equal bytes.
    (`read_support.build_zip` writes deflate only, #1178 finding 6.)
    """
    buf = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with zipfile.ZipFile(buf, "w") as zf:
            for name, data in entries:
                info = zipfile.ZipInfo(name, date_time)
                info.compress_type = (zipfile.ZIP_STORED if stored is True or name in stored
                                      else zipfile.ZIP_DEFLATED)
                zf.writestr(info, data)
    return buf.getvalue()


def member_argv(container, index, name, container_sha=None, member_sha=None, member=None,
                *extra):
    """The arguments of a `read-rsrc-member-inventory` call.

    Each hash defaults to the container's sha256 (`WRONG` when it is not a file) and to the
    sha256 of `member`, the bytes the test put in the zip (`WRONG` when none is given).
    """
    container = pathlib.Path(container)
    if container_sha is None:
        container_sha = sha256_bytes(container.read_bytes()) if container.is_file() else WRONG
    if member_sha is None:
        member_sha = sha256_bytes(member) if member is not None else WRONG
    return [MEMBER_COMMAND, str(container), "--expect-sha256", container_sha,
            "--member-index", str(index), "--member-path", name,
            "--expect-member-sha256", member_sha, *extra]


class MemberNoNativeClaim(NoNativeClaim):
    """Mixin: `assert_rsrc_member_no_native_claim(result)` (M10) for every result."""

    def assert_rsrc_member_no_native_claim(self, result):
        self.assertEqual(set(result), RSRC_MEMBER_FIELDS)
        self.assertEqual(len(result), 18)
        self.assertEqual(list(result)[-2:], ["member", "rsrc"])
        if result["member"] is not None:
            self.assertEqual(list(result["member"]),
                             ["index", "path", "size", "sha256", "compress_type", "kind"])
            self.assertIn(result["member"]["kind"], ("rsrc-binary", "nested-archive"))
        # the slice 5 checks cover the 17 other fields, `native`, `limits` and `rsrc`
        self.assert_rsrc_no_native_claim({k: v for k, v in result.items() if k != "member"})
        if result["status"] != "read":
            self.assertIsNone(result["rsrc"])


def run_checked(test, argv, inputs=(), watch=None):
    """`(exit code, stdout text)` of `cli.main(argv)` in this process, with the guarantees of #1178.

    `TMPDIR` is a test-owned empty directory that must stay empty, the sha256 of every path in
    `inputs` is the same before and after, no file is opened for writing (`OpenSpy` plus a spy on
    `io.open`, which `pathlib` uses: a file created and deleted during the command shows here,
    #1178 finding 5) and the listing of every directory in `watch` (default: the parent
    directories of `inputs`) is the same before and after, so a directory created or renamed by
    the command is seen (#1182 finding 1).
    """
    from lvagent import cli
    io_opened = []
    real_io_open = io.open

    def spy_io_open(file, mode="r", *a, **k):
        io_opened.append((file, mode))
        return real_io_open(file, mode, *a, **k)

    if watch is None:
        watch = {pathlib.Path(p).parent for p in inputs}
    before = {str(p): sha256_bytes(pathlib.Path(p).read_bytes()) for p in inputs}
    listed = {str(d): rs.listing(d) for d in watch}
    out = io.StringIO()
    with empty_tmpdir(), OpenSpy() as spy, mock.patch("io.open", spy_io_open), \
            contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        got = cli.main(list(argv))
    test.assertEqual({str(p): sha256_bytes(pathlib.Path(p).read_bytes()) for p in inputs}, before)
    test.assertEqual({str(d): rs.listing(d) for d in watch}, listed,
                     "a watched directory changed")
    for path, mode in spy.opened + io_opened:
        test.assertFalse(bool(WRITE_MODE_CHARS & set(str(mode))) or mode == "os.open",
                         f"the command opened {path!r} with {mode!r}")
    return got, out.getvalue(), spy


def run_member(test, argv, inputs=(), code=None, reason=None, status=None, watch=None):
    """`(exit code, result)` of `cli.main(argv)` in this process, with the slice 7 guarantees.

    The guarantees of `run_checked`, and the result passes `assert_rsrc_member_no_native_claim`.
    """
    got, out, _ = run_checked(test, argv, inputs, watch)
    result = json.loads(out)
    test.assert_rsrc_member_no_native_claim(result)
    if code is not None:
        test.assertEqual((got, result["reason"], result["status"]), (code, reason, status),
                         result["message"])
    return got, result
