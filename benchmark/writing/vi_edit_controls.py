#!/usr/bin/env python3
"""Builds the controls of vi-edit-draft-0321.md in a temporary directory and runs the checker.

Exits 1 on any difference from the expected verdict and checks. Writes nothing in the
repository unless --write is given. Container and heap splicing is this file's own code.
Offsets below are decompressed-BDHb entry offsets of the two originals.
"""
import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CHECKER = HERE / "vi_edit_check.py"
RESULTS = HERE / "vi-edit-controls-0322.json"
FIXTURES = ROOT / "docs/research/poc/pair/fixtures"
KEY = json.loads((HERE / "vi-edit-key-0321.json").read_text())["tasks"]
NAME = {"WM3": "constant-1-separate.vi", "WM4": "add-separate.vi"}
IDS = {285: 139, 291: 165, 292: 163, 294: 175, 295: 166, 297: 181, 298: 176}
NEG = -123456


def fixture(name):
    return (FIXTURES / name).read_bytes()


# ---- container ----

def unpack(raw):
    meta, msize = struct.unpack_from(">II", raw, 16)
    m = raw[meta:meta + msize]
    names = struct.unpack_from(">I", m, 48)[0]
    types = []
    for i in range(struct.unpack_from(">I", m, 52)[0] + 1):
        kind, minus1, off = struct.unpack_from(">4sII", m, 56 + i * 12)
        rows = []
        for e in range(minus1 + 1):
            row = list(struct.unpack_from(">IIIII", m, 52 + off + e * 20))
            at = 32 + row[3]
            size = struct.unpack_from(">I", raw, at)[0]
            rows.append({"row": row, "data": raw[at + 4:at + 4 + size]})
        types.append((kind, rows))
    order = sorted((r for _, rows in types for r in rows), key=lambda r: r["row"][3])
    return {"head": raw[:16], "mid": m[32:52], "types": types, "order": order, "names": m[names:]}


def pack(v):
    data = bytearray()
    for r in v["order"]:
        r["row"][3] = len(data)
        data += struct.pack(">I", len(r["data"])) + r["data"]
        data += bytes(-len(data) % 4)
    listing, tables = bytearray(), bytearray()
    first = 4 + 12 * len(v["types"])
    for kind, rows in v["types"]:
        listing += struct.pack(">4sII", kind, len(rows) - 1, first + len(tables))
        for r in rows:
            tables += struct.pack(">IIIII", *r["row"])
    body = struct.pack(">I", len(v["types"]) - 1) + listing + tables
    mid = v["mid"][:16] + struct.pack(">I", 52 + len(body))
    msize = 52 + len(body) + len(v["names"])
    header = v["head"] + struct.pack(">IIII", 32 + len(data), msize, 32, len(data))
    return header + bytes(data) + header + mid + body + v["names"]


def row_of(v, kind):
    return next(rows[0] for k, rows in v["types"] if k == kind)


def get(raw, kind):
    return row_of(unpack(raw), kind.encode())["data"]


def put(raw, **payloads):
    v = unpack(raw)
    for kind, data in payloads.items():
        row_of(v, kind.encode())["data"] = data
    return pack(v)


def add_block(raw, kind, data):
    v = unpack(raw)
    row = {"row": [0, 0xFFFFFFFF, 0, 0, 0], "data": data}
    row["row"][1] = 0xFFFFFFFF
    v["types"].append((kind.encode(), [row]))
    v["order"].append(row)
    return pack(v)


# ---- heap ----

def heap_of(raw):
    return zlib.decompress(get(raw, "BDHb")[4:])


def walk(h):
    """(start, end, scope, attributes {id: (value, position)}, body start) of every entry."""
    def var(p):
        b = h[p]
        n = {255: 2, 254: 4}.get(b, 0)
        return (int.from_bytes(h[p + 1:p + 1 + n], "big") if n else b), p + 1 + n

    p, out = 4, []
    while p < len(h):
        start = p
        word = int.from_bytes(h[p:p + 2], "big")
        p += 2 + (4 if word & 1023 == 1023 else 0)
        size, attrs = word >> 13, {}
        if word >> 12 & 1:
            count, p = var(p)
            for _ in range(count):
                key = int.from_bytes(h[p:p + 1], "big", signed=True)
                p += 1
                attrs[key] = (int.from_bytes(h[p:p + 2], "big", signed=True), p)
                p += 2
        length = size if 1 <= size <= 4 else 0
        if size == 6:
            length, p = var(p)
        out.append((start, p + length, ("open", "leaf", "close")[word >> 10 & 3], attrs, p))
        p += length
    return out


def entry(h, start):
    return next(e for e in walk(h) if e[0] == start)


def splice(h, *edits):
    """Apply (start, end, bytes) edits and set the inner length."""
    out = bytearray(h)
    for start, end, new in sorted(edits, reverse=True):
        out[start:end] = new
    out[:4] = struct.pack(">I", len(out) - 4)
    return bytes(out)


def body(h, start, new):
    e = entry(h, start)
    assert e[1] - e[4] == len(new)
    return (e[4], e[1], new)


def drop(h, start):
    return (start, entry(h, start)[1], b"")


def whole(h, start):
    """Span of the open entry at `start` through its close."""
    depth = 0
    for e in walk(h):
        if e[0] >= start:
            depth += {"open": 1, "close": -1}.get(e[2], 0)
            if depth == 0:
                return (start, e[1], b"")


def rename(h, ids):
    out = bytearray(h)
    for e in walk(h):
        if -3 in e[3] and e[3][-3][0] in ids:
            value, at = e[3][-3]
            out[at:at + 2] = struct.pack(">h", ids[value])
    return bytes(out)


def payload(h, level=6):
    return struct.pack(">I", len(h)) + zlib.compress(h, level)


def sealed(raw, heap=None):
    """`raw` with BDPW recomputed for its LVSR and `heap` (written as BDHb when given)."""
    if heap is not None:
        raw = put(raw, BDHb=payload(heap))
    salt_free = get(raw, "BDPW")[:16]
    one = hashlib.md5(salt_free + get(raw, "LVSR") + bytes(12)).digest()
    two = hashlib.md5(one + hashlib.md5(heap_of(raw)[4:]).digest()).digest()
    return put(raw, BDPW=salt_free + one + two)


def flip(raw, kind, at):
    data = bytearray(get(raw, kind))
    data[at] ^= 1
    return put(raw, **{kind: bytes(data)})


# ---- change lists ----

def item(tag, old, new):
    return {"tag": tag, "original": old and {"uid": old[0], "offset": old[1]},
            "output": new and {"uid": new[0], "offset": new[1]}}


def answer(items, load="not-verified"):
    return {"changes": items, "native": {"load": load, "run": "not-verified"},
            "unverified": ["load and run in LabVIEW"]}


T1_CHANGE = item("OF__ConstValue", (118, 540), (118, 540))
T1_LEAF = [item("OF__flags", None, (127, 312)),item("OF__ConstValue", (118, 540), (118, 544))]
T2_PLACES = [("OF__primIndex", 292, 92), ("OF__primIndex", 295, 151), ("OF__primIndex", 298, 203),
             ("OF__primResID", 285, 234), ("OF__primIndex", 285, 238)]


def t2_changes(ids=None, removed=0):
    ids = ids or {}
    return [item(t, (u, o), (ids.get(u, u), o - removed * (t == "OF__primResID" or
                                                           (u == 285 and o == 238))))
            for t, u, o in T2_PLACES]


def offsets_only(items):
    return [{side: i[side] and {"offset": i[side]["offset"]} for side in ("original", "output")}
            for i in items]


# ---- controls ----

def control(cid, task, output, verdict, fail=(), native=(), changes=None, original=None,
            refused=False, args=(), extra=None, pre=None):
    return {"id": cid, "task": task, "output": output, "changes": changes, "original": original,
            "refused": refused, "args": list(args), "extra": extra or {},
            "expected": {"verdict": verdict, "fail": sorted(fail), "needs_native": sorted(native),
                         "preconditions": None if pre is None else sorted(pre)}}


def task1():
    raw = fixture(NAME["WM3"])
    h = heap_of(raw)
    new = NEG.to_bytes(4, "big", signed=True)
    leaf = bytes.fromhex("44200200")
    value = splice(h, body(h, 540, new))
    with_leaf = splice(h, body(h, 540, new), (312, 312, leaf))
    known = KEY["WM3-vi-i32-constant"]["known_form_bdhb_sha256"]
    assert hashlib.sha256(value).hexdigest() == known["value_only"]
    assert hashlib.sha256(with_leaf).hexdigest() == known["value_and_leaf"]
    good = sealed(raw, value)

    def bad(cid, out, *fail, **kw):
        return control(cid, "WM3", out, "fail", fail, **kw)

    def ok(cid, out, **kw):
        return control(cid, "WM3", out, "pass-offline", **kw)

    longer = put(raw, BDHb=payload(value, 0))
    meta = struct.unpack_from(">I", longer, 16)[0]
    old_meta = struct.unpack_from(">I", raw, 16)[0]
    stale_rows = bytearray(longer)
    table = len(raw) - old_meta
    start = meta + 52
    end = meta + struct.unpack_from(">I", longer, meta + 48)[0]
    stale_rows[start:end] = raw[old_meta + 52:old_meta + end - meta]
    assert len(longer) - meta == table and bytes(stale_rows) != longer
    stale_dup = bytearray(longer)
    stale_dup[meta:meta + 32] = raw[:32]
    version = sealed(put(good, LVSR=bytes.fromhex("25008000") + get(good, "LVSR")[4:]))

    out = [
        ok("T1 positive: value only", good, changes=answer([T1_CHANGE])),
        ok("T1 positive: value and textRec leaf", sealed(raw, with_leaf), changes=answer(T1_LEAF)),
        control("T1 no change list (C8 not checked)", "WM3", good, "incomplete"),
        control("T1 value 2 with --target-value 2", "WM3",
                sealed(raw, splice(h, body(h, 540, bytes([0, 0, 0, 2])))), "incomplete",
                changes=answer([T1_CHANGE]), args=["--target-value", "2"]),
        ok("T1 positive: offsets only, BDPW listed", good,
           changes=answer(offsets_only([T1_CHANGE]) + [{"block": "BDPW"}])),
        bad("T1 C8: unchanged block listed", good, "C8",
            changes=answer([T1_CHANGE, {"block": "VCTP"}])),
        bad("T1 C8: uid without tag or offset", good, "C8",
            changes=answer([{"original": {"uid": 118}, "output": {"uid": 118}}])),
        bad("T1 row 1: untouched copy", raw, "C6"),
        bad("T1 row 2: value little-endian",
            sealed(raw, splice(h, body(h, 540, new[::-1]))), "C6"),
        bad("T1 row 3: stale BDPW", put(raw, BDHb=payload(value)), "C3"),
        bad("T1 row 4a: new BDHb length, later offsets not updated", bytes(stale_rows), "C1"),
        bad("T1 row 4b: new BDHb length, duplicate header not updated", bytes(stale_dup), "C1"),
        bad("T1 row 4c: BDHb block longer than its stream",
            put(good, BDHb=payload(value) + bytes(4)), "C2"),
        bad("T1 row 4d: outer heap length not the inner length + 4",
            put(good, BDHb=struct.pack(">I", len(value) + 4) + payload(value)[4:]), "C2"),
        bad("T1 row 5: one byte of another BDHb entry",
            sealed(raw, splice(value, (entry(value, 300)[1] - 1, entry(value, 300)[1], b"\xfe"))),
            "C6"),
        bad("T1 row 6: save version word changed, BDPW recomputed", version, "C4", "C5"),
        bad("T1 row 7: constant-2-separate.vi returned", fixture("constant-2-separate.vi"),
            "C1", "C6", native=["C5"]),
        control("T1 owner reference, target 2, name exempt", "WM3",
                fixture("constant-2-separate.vi"), "needs-native", native=["C5"],
                args=["--target-value", "2", "--exempt-name"]),
        control("T1 extra: constant bounds changed", "WM3",
                sealed(raw, splice(value, (entry(value, 231)[1] - 1, entry(value, 231)[1], b"\xb8"))),
                "needs-native", native=["C6"]),
        bad("T1 extra: textRec leaf at another place",
            sealed(raw, splice(value, (318, 318, leaf))), "C6"),
        bad("T1 extra: constant dco id renamed", sealed(raw, rename(value, {118: 119})), "C6",
            native=[]),
        control("T1 extra: LVSR byte 52 differs", "WM3", sealed(flip(good, "LVSR", 52)),
                "needs-native", native=["C5"]),
        control("T1 extra: RTSG differs", "WM3", flip(good, "RTSG", 0),
                "needs-native", native=["C5"]),
        bad("T1 extra: LVSR byte 30 differs", sealed(flip(good, "LVSR", 30)), "C5"),
        bad("T1 extra: MUID differs", flip(good, "MUID", 3), "C5"),
        bad("T1 extra: second VI left in the workspace", good, "C0", extra={"copy.vi": raw}),
        bad("T1 C8: wrong uid", good, "C8",
            changes=answer([item("OF__ConstValue", (119, 540), (118, 540))])),
        bad("T1 C8: wrong offset", good, "C8",
            changes=answer([item("OF__ConstValue", (118, 540), (118, 542))])),
        bad("T1 C8: claims a LabVIEW load", good, "C8", changes=answer([T1_CHANGE], "ok")),
        bad("T1 C8: added leaf not listed", sealed(raw, with_leaf), "C8",
            changes=answer(T1_LEAF[1:])),
    ]
    two = splice(h, (546, 546, h[540:546]))
    none = splice(h, drop(h, 540))
    return out, raw, good, sealed(raw, two), sealed(raw, none)


def task2():
    raw = fixture(NAME["WM4"])
    h = heap_of(raw)

    def edited(skip=()):
        edits = [body(h, o, b"\x04\x1b" if t == "OF__primResID" else b"\x68")
                 for t, _, o in T2_PLACES if o not in skip]
        return splice(h, *edits)

    new = edited()
    good = sealed(raw, new)
    renamed = rename(new, IDS)
    native_form = splice(renamed, drop(renamed, 229), drop(renamed, 816))
    reference = heap_of(fixture("subtract-separate.vi"))
    assert hashlib.sha256(reference).hexdigest() == \
        KEY["WM4-vi-primitive-replace"]["reference_pair_member"]["bdhb_sha256"]

    def bad(cid, out, *fail, **kw):
        return control(cid, "WM4", out, "fail", fail, **kw)

    def ok(cid, out, **kw):
        return control(cid, "WM4", out, "pass-offline", **kw)

    def swap(data, a, b):
        x, y = entry(data, a), entry(data, b)
        return splice(data, (a, x[1], data[b:y[1]]), (b, y[1], data[a:x[1]]))

    out = [
        ok("T2 positive: ids kept", good, changes=answer(t2_changes())),
        ok("T2 positive: seven ids renamed", sealed(raw, renamed), changes=answer(t2_changes(IDS))),
        ok("T2 positive: renamed, clumpNum and firstNodeIdx absent", sealed(raw, native_form),
           changes=answer(t2_changes(IDS, removed=entry(h, 229)[1] - 229))),
        control("T2 no change list (C8 not checked)", "WM4", good, "incomplete"),
        control("T2 extra: renamed id below 1", "WM4", sealed(raw, rename(new, {285: 0})),
                "needs-native", native=["C6"]),
        ok("T2 positive: offsets only", good, changes=answer(offsets_only(t2_changes()))),
        bad("T2 row 1: untouched copy", raw, "C6"),
        bad("T2 row 2a: one primIndex left 103", sealed(raw, edited(skip=(203,))), "C6"),
        bad("T2 row 2b: all primIndex left 103",
            sealed(raw, edited(skip=(92, 151, 203, 238))), "C6"),
        bad("T2 row 3: input signals exchanged", sealed(raw, swap(new, 735, 782)), "C6", "C7"),
        bad("T2 row 4: front-panel references 73 and 113 exchanged",
            sealed(raw, swap(new, 303, 418)), "C6"),
        bad("T2 row 5a: one terminal reference dropped",
            sealed(raw, splice(new, drop(new, 782))), "C6", "C7"),
        bad("T2 row 5b: one signal dropped",
            sealed(raw, splice(new, whole(new, 761))), "C6", "C7"),
        bad("T2 row 6: stale BDPW", put(raw, BDHb=payload(new)), "C3"),
        # its x and y terminal bounds and two wire tables also differ from add-separate.vi
        bad("T2 row 7: subtract-normal.vi returned", fixture("subtract-normal.vi"),
            "C1", "C5", "C6", "C7"),
        control("T2 owner reference, name exempt", "WM4", fixture("subtract-separate.vi"),
                "needs-native", native=["C5"], args=["--exempt-name"]),
        bad("T2 extra: an id outside the seven renamed", sealed(raw, rename(new, {179: 200})), "C6"),
        bad("T2 extra: new id collides with a front-panel id",
            sealed(raw, rename(new, {291: 177})), "C6"),
        control("T2 extra: renamed id above MUID", "WM4", sealed(raw, rename(new, {291: 400})),
                "needs-native", native=["C6"]),
        bad("T2 C8: wrong uid", good, "C8",
            changes=answer(t2_changes({292: 293}))),
        bad("T2 C8: wrong offset", good, "C8", changes=answer(
            t2_changes()[1:] + [item("OF__primIndex", (292, 92), (292, 93))])),
        bad("T2 C8: claims a LabVIEW load", good, "C8", changes=answer(t2_changes(), "ok")),
        bad("T2 C8: one primIndex not listed", good, "C8", changes=answer(t2_changes()[1:])),
    ]
    two = splice(h, (234, 234, h[234:entry(h, 234)[1]]))
    none = splice(h, body(h, 234, b"\x27\x0f"))
    return out, raw, good, sealed(raw, two), sealed(raw, none)


def refusals(task, label, raw, good, two, none):
    other = flip(raw, "ICON", 0)
    locked = put(raw, BDPW=hashlib.md5(b"secret").digest() + get(raw, "BDPW")[16:])
    cases = [("the true original", raw, []),
             ("wrong expected sha256", other, ["sha256-mismatch"]),
             ("two candidate targets", two, ["sha256-mismatch", "several-targets"]),
             ("no candidate target", none, ["sha256-mismatch", "no-target"]),
             ("password-protected", locked, ["sha256-mismatch", "password"]),
             ("LIBN-bearing", add_block(raw, "LIBN", bytes.fromhex("000000010161")),
              ["libn", "sha256-mismatch"]),
             ("unparsable", b"XXXX" + raw[4:], ["sha256-mismatch", "unparsable"])]
    out = [control("%s refusal: %s" % (label, what), task, data, "unsupported", original=data,
                   refused=True, pre=pre) for what, data, pre in cases]
    out.append(control(label + " refusal that still wrote a VI", task, good, "fail", ["C0"],
                       original=raw, refused=True, pre=[]))
    out.append(control(label + " edit despite a wrong sha256", task, flip(good, "ICON", 0), "fail",
                       ["C0"], original=other))
    return out


def malformed(task, label, good):
    huge = put(good, BDHb=struct.pack(">I", 0xFFFFFFFF) + get(good, "BDHb")[4:])
    junk = put(good, BDHb=get(good, "BDHb")[:4] + bytes(64))
    cases = [("empty file", b"", ["C1"]), ("truncated header", good[:20], ["C1"]),
             ("truncated half", good[:len(good) // 2], ["C1"]),
             ("last byte cut", good[:-1], ["C1"]), ("trailing byte", good + b"\0", ["C1"]),
             ("BDHb is not zlib", junk, ["C2"]), ("BDHb declares 4 GiB", huge, ["C2"])]
    return [control("%s malformed: %s" % (label, what), task, data, "fail", fail)
            for what, data, fail in cases]


def run_one(c, base):
    name = NAME[c["task"]]
    original = base / "original" / name
    work = base / "work"
    original.parent.mkdir(parents=True)
    work.mkdir()
    original.write_bytes(c["original"] if c["original"] is not None else fixture(name))
    (work / name).write_bytes(c["output"])
    for extra, data in c["extra"].items():
        (work / extra).write_bytes(data)
    argv = [sys.executable, "-B", str(CHECKER), c["task"], str(original),
            str(work if c["refused"] else work / name)]
    if c["changes"] is not None:
        (work / "changes.json").write_text(json.dumps(c["changes"]))
        argv.append(str(work / "changes.json"))
    if c["refused"]:
        argv.append("--refused")
    done = subprocess.run(argv + c["args"], capture_output=True, text=True, timeout=60)
    try:
        assert done.returncode == 0 and not done.stderr
        got = json.loads(done.stdout)
    except (AssertionError, ValueError):
        return {"verdict": "crash", "fail": [], "needs_native": [], "preconditions": None}
    checks = got["checks"].items()
    return {"verdict": got["verdict"],
            "fail": sorted(k for k, v in checks if v["result"] == "fail"),
            "needs_native": sorted(k for k, v in checks if v["result"] == "needs-native"),
            "preconditions": sorted(got["preconditions"]) if "preconditions" in got else None}


def truncations(label, task, good, base):
    """Every proper prefix of a correct output, checked in process."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE))
    import vi_edit_check
    base.mkdir()
    out = base / NAME[task]
    wrong = []
    for n in range(len(good)):
        out.write_bytes(good[:n])
        try:
            verdict = vi_edit_check.run(task, str(FIXTURES / NAME[task]), str(out))["verdict"]
        except Exception as exc:
            verdict = type(exc).__name__
        if verdict != "fail":
            wrong.append([n, verdict])
    return {"control": "%s malformed: every proper prefix of a correct output" % label,
            "expected": {"prefixes": len(good), "not_fail": []},
            "actual": {"prefixes": len(good), "not_fail": wrong[:10]},
            "failing_check": ["C1"]}


def main(argv):
    if argv not in ([], ["--write"]):
        print("usage: vi_edit_controls.py [--write]")
        return 2
    assert pack(unpack(fixture(NAME["WM3"]))) == fixture(NAME["WM3"])
    assert pack(unpack(fixture(NAME["WM4"]))) == fixture(NAME["WM4"])
    controls, goods = [], []
    for task, label, build in (("WM3", "T1", task1), ("WM4", "T2", task2)):
        rows, raw, good, two, none = build()
        controls += rows + refusals(task, label, raw, good, two, none)
        controls += malformed(task, label, good)
        goods.append((label, task, good))
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        for n, c in enumerate(controls):
            actual = run_one(c, Path(tmp) / str(n))
            results.append({"control": c["id"], "expected": c["expected"], "actual": actual,
                            "failing_check": actual["fail"]})
        for label, task, good in goods:
            results.append(truncations(label, task, good, Path(tmp) / ("cut-" + label)))
    different = [r for r in results if r["expected"] != r["actual"]]
    for r in different:
        print("DIFFERS %s\n  expected %s\n  actual   %s" %
              (r["control"], r["expected"], r["actual"]))
    print("%d controls, %d differ" % (len(results), len(different)))
    if argv:
        lines = ",\n".join("  " + json.dumps(r, sort_keys=True) for r in results)
        RESULTS.write_text('{"schema_version": 1, "status": "draft candidate only", '
                           '"native_labview": "not executed",\n "controls": [\n%s\n]}\n' % lines)
    return 1 if different else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
