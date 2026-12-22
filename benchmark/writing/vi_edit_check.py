#!/usr/bin/env python3
"""Offline checks C0-C8 of the draft VI-edit tasks (vi-edit-draft-0321.md). Draft, accepts nothing.

usage: vi_edit_check.py WM3|WM4 ORIGINAL OUTPUT [CHANGES.json]
       vi_edit_check.py WM3|WM4 ORIGINAL WORKSPACE --refused

The directory of OUTPUT is the workspace: it may hold only OUTPUT and CHANGES.
Prints one JSON object. No result says anything about LabVIEW behaviour.
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))

from lvagent import heapread, heapwires, rsrcread  # noqa: E402

KEY_PATH = HERE / "vi-edit-key-0321.json"
TASKS = {"WM3": "WM3-vi-i32-constant", "WM4": "WM4-vi-primitive-replace"}
CHECKS = ["C%d" % i for i in range(9)]
EMPTY_MD5 = hashlib.md5(b"").digest()
LVSR_NATIVE = {26, *range(52, 68), *range(80, 96), *range(120, 136)}


class Result:
    def __init__(self):
        self.checks = {c: {"result": "not-checked", "detail": []} for c in CHECKS}

    def set(self, check, result, detail=None):
        rank = ["not-checked", "pass", "needs-native", "fail"]
        entry = self.checks[check]
        if rank.index(result) > rank.index(entry["result"]):
            entry["result"] = result
        if detail and len(entry["detail"]) < 8:
            entry["detail"].append(detail)

    def done(self, check):
        self.set(check, "pass")


def read(path):
    if not Path(path).is_file():
        raise ValueError("not a regular file: %s" % path)
    with open(path, "rb") as f:
        raw = f.read(rsrcread.MAX_SIZE + 1)
    if len(raw) > rsrcread.MAX_SIZE:
        raise ValueError("file exceeds the reader bound")
    return raw


class Vi:
    def __init__(self, raw):
        self.raw = raw
        self.container, self.blocks = rsrcread.parse(raw)
        self.payload = {}
        for b in self.blocks:
            key = (b["type"], b["id"])
            if key in self.payload:
                raise ValueError("duplicate block %s %d" % key)
            self.payload[key] = raw[b["offset"]:b["offset"] + b["length"]]

    def one(self, kind):
        found = [p for (t, _), p in self.payload.items() if t == kind]
        if len(found) != 1:
            raise ValueError("%d %s blocks" % (len(found), kind))
        return found[0]

    def heap(self, kind):
        return heapread.decompress(self.one(kind), kind)[0]


def entries(h):
    """Entries of a heap; `owner` is the id of the nearest enclosing definition."""
    out, stack = [], []
    for _, start, end, _, scope, tag, form, name, size, attrs, body in heapread.walk(h):
        uid = next((v for k, v in reversed(attrs) if k == -3), None)
        if scope == "close":
            parent = stack.pop()
            owner = out[parent]["owner"]
        else:
            parent = stack[-1] if stack else None
            owner = None if parent is None else out[parent]["owner"]
            if scope == "open" and uid is not None:
                owner = uid
        out.append({"start": start, "scope": scope, "tag": tag, "form": form, "size": size,
                    "name": name or "tag:%d" % tag, "attrs": attrs, "uid": uid, "body": body,
                    "raw": h[start:end], "parent": parent, "owner": owner})
        if scope == "open":
            stack.append(len(out) - 1)
    return out


def definitions(es):
    return [e["uid"] for e in es if e["scope"] == "open" and e["uid"] is not None]


def under(es, index, ancestor):
    while index is not None:
        if index == ancestor:
            return True
        index = es[index]["parent"]
    return False


def skeleton(vi, exempt_name):
    """Metadata section with the block offsets blanked, plus the data order."""
    c = vi.container
    meta = bytearray(vi.raw[c["metadata_offset"]:c["metadata_offset"] + c["metadata_size"]])
    names = struct.unpack_from(">I", meta, 48)[0]
    for i in range(c["type_count"]):
        _, minus1, off = struct.unpack_from(">4sII", meta, 56 + i * 12)
        for e in range(minus1 + 1):
            at = 52 + off + e * 20 + 12
            meta[at:at + 4] = bytes(4)
    return (vi.raw[:16], bytes(meta[32:names]), None if exempt_name else bytes(meta[names:]),
            [(b["type"], b["id"]) for b in sorted(vi.blocks, key=lambda b: b["offset"])])


def check_container(r, old, new, exempt_name):
    if new.container["trailing_bytes"]:
        r.set("C1", "fail", "trailing bytes after the metadata section")
    end = 32
    spans = [(b["offset"] - 4, b["offset"] + b["length"]) for b in new.blocks]
    for start, stop in sorted(spans) + [(new.container["metadata_offset"], None)]:
        if start != (end + 3) // 4 * 4 or any(new.raw[end:start]):
            r.set("C1", "fail", "data gap or non-zero padding before offset %d" % start)
        end = stop
    a, b = skeleton(old, exempt_name), skeleton(new, exempt_name)
    for what, x, y in zip(("header", "block table", "names", "data order"), a, b):
        if x != y:
            r.set("C1", "fail", what + " differs from the original")
    r.done("C1")


def check_password_hashes(r, old, new, heap):
    if any(t == "LIBN" for t, _ in new.payload):
        r.set("C3", "fail", "LIBN present: the rule does not apply")
        return
    stored, lvsr = new.one("BDPW"), new.one("LVSR")
    if len(stored) != 48:
        r.set("C3", "fail", "BDPW is not 48 bytes")
        return
    if stored[:16] != old.one("BDPW")[:16]:
        r.set("C3", "fail", "chunk 0 changed")
    one = hashlib.md5(stored[:16] + lvsr + bytes(12)).digest()
    two = hashlib.md5(one + hashlib.md5(heap[4:]).digest()).digest()
    if stored[16:32] != one:
        r.set("C3", "fail", "hash_1 does not match LVSR")
    if stored[32:] != two:
        r.set("C3", "fail", "hash_2 does not match the heap")
    r.done("C3")


def check_version(r, task, old, new):
    want = task["original"]["save_version"]
    if new.one("LVSR")[:4].hex() != want["LVSR_first4"]:
        r.set("C4", "fail", "LVSR version word differs")
    if hashlib.sha256(new.payload.get(("vers", 4), b"")).hexdigest() != want["vers_sha256"]:
        r.set("C4", "fail", "vers block differs")
    for key, payload in old.payload.items():
        if key[0] == "vers" and new.payload.get(key) != payload:
            r.set("C4", "fail", "vers %d differs" % key[1])
    r.done("C4")


def check_blocks(r, old, new):
    for key in sorted(set(old.payload) | set(new.payload)):
        a, b = old.payload.get(key), new.payload.get(key)
        kind = key[0]
        if a == b or (kind in ("BDHb", "BDPW") and a is not None and b is not None):
            continue
        if a is None or b is None:
            r.set("C5", "fail", "%s %d is missing or added" % (kind, key[1]))
        elif kind in ("RTSG", "HIST"):
            r.set("C5", "needs-native", kind + " differs")
        elif kind == "LVSR" and len(a) == len(b) and \
                all(i in LVSR_NATIVE for i in range(len(a)) if a[i] != b[i]):
            r.set("C5", "needs-native", "LVSR differs in the bytes LabVIEW's own saves change")
        else:
            r.set("C5", "fail", "%s %d differs" % (kind, key[1]))
    r.done("C5")


def align(name, task, a, b):
    """Pairs (original, output index or None), the allowed absences and the inserted leaf."""
    skippable, leaf, at, inserted = set(), None, None, None
    if name == "WM3":
        leaf = bytes.fromhex(task["optional_leaf"]["hex"])
        at = task["optional_leaf"]["at_original_offset"]
    else:
        for i, e in enumerate(a):
            if e["name"] == "OF__firstNodeIdx":
                skippable.add(i)
            if e["name"] == "OF__clumpNum" and a[e["parent"]]["uid"] == task["node_uid_in_original"]:
                skippable.add(i)
    pairs, i, j = [], 0, 0
    while i < len(a) or j < len(b):
        x = a[i] if i < len(a) else None
        y = b[j] if j < len(b) else None
        if y and x and x["start"] == at and y["raw"] == leaf and x["raw"] != leaf:
            pairs.append((None, j))
            inserted, j, at = j, j + 1, None
        elif x and i in skippable and (not y or y["name"] != x["name"]):
            pairs.append((i, None))
            i += 1
        else:
            pairs.append((i if x else None, j if y else None))
            i, j = i + bool(x), j + bool(y)
    return pairs, skippable, inserted


def check_diagram(r, name, task, a, b, fp_uids, muid, target):
    """C6. Returns the id binding and the aligned pairs."""
    pairs, skippable, inserted = align(name, task, a, b)
    renamable = set(task.get("renamable_uids", []))
    old_defs, new_defs = definitions(a), definitions(b)
    bind = dict(zip(old_defs, new_defs))
    if len(old_defs) != len(new_defs):
        r.set("C6", "fail", "definition count differs")
    if len(set(new_defs)) != len(new_defs):
        r.set("C6", "fail", "duplicate definition id")
    for o, n in zip(old_defs, new_defs):
        if o != n and (o not in renamable or n in fp_uids):
            r.set("C6", "fail", "id %d renamed to %d is not allowed" % (o, n))
    if any(not 1 <= n <= muid for n in new_defs):
        r.set("C6", "needs-native", "an id is below 1 or above MUID")
    known = set(new_defs) | fp_uids
    for e in b:
        if e["scope"] == "leaf" and e["uid"] is not None and e["uid"] not in known:
            r.set("C6", "fail", "dangling reference %d" % e["uid"])

    wanted, bounds = {}, set()
    if name == "WM3":
        values = [i for i, e in enumerate(a) if e["name"] == "OF__ConstValue"]
        if len(values) != 1:
            r.set("C6", "fail", "original does not hold exactly one constant")
        else:
            wanted[values[0]] = target.to_bytes(4, "big", signed=True)
            holder = a[values[0]]["parent"]
            bounds = {i for i, e in enumerate(a)
                      if e["name"] == "OF__bounds" and under(a, i, holder)}
    else:
        node = next((i for i, e in enumerate(a) if e["scope"] == "open"
                     and e["uid"] == task["node_uid_in_original"]), None)
        counts = {"primResID": 0, "primIndex": 0}
        for i, e in enumerate(a):
            key = e["name"][4:]
            if key in counts and node is not None and under(a, i, node):
                counts[key] += 1
                wanted[i] = task[key]["after"].to_bytes(len(e["body"]), "big")
        for key, n in counts.items():
            if n != task[key]["places"]:
                r.set("C6", "fail", "original holds %d %s entries" % (n, key))

    for i, j in pairs:
        if i is None:
            if j != inserted:
                r.set("C6", "fail", "added entry %s at %d" % (b[j]["name"], b[j]["start"]))
            continue
        x = a[i]
        if j is None:
            if i not in skippable:
                r.set("C6", "fail", "removed entry %s at %d" % (x["name"], x["start"]))
            continue
        y = b[j]
        want_attrs = tuple((k, v) if k != -3 else
                           (k, y["uid"] if x["scope"] == "open" else bind.get(v, v))
                           for k, v in x["attrs"])
        same = (all(x[k] == y[k] for k in ("scope", "tag", "form", "size"))
                and want_attrs == y["attrs"] and len(x["raw"]) == len(y["raw"])
                and (x["uid"] is not None or x["raw"][:-len(x["body"] or b"") or None]
                     == y["raw"][:-len(y["body"] or b"") or None]))
        body = wanted.get(i, x["body"])
        if same and y["body"] == body:
            continue
        if same and i in bounds:
            r.set("C6", "needs-native", "bounds of the edited constant changed at %d" % y["start"])
        else:
            r.set("C6", "fail", "%s at %d: unexpected %s" %
                  (y["name"], y["start"], "body" if same else "entry"))
    r.done("C6")
    return bind, pairs


def signals(h, bind):
    _, summary, page = heapwires.collect(h, 0, 1 << 20)
    if summary["duplicate_term_uids"]:
        raise ValueError("duplicate terminal ids")

    def m(x):
        return -1 if x is None else bind.get(x, x)

    out = []
    for s in page["signals"]:
        if s["terminals_truncated"]:
            raise ValueError("signal with too many terminals")
        terms = [(m(t["uid"]), m(t["node"]["uid"] if t["node"] else None),
                  -1 if t["term_index"] is None else t["term_index"]) for t in s["terminals"]]
        table = s["wire_table"]
        wire = None if table is None else h[table["offset"]:table["offset"] + table["length"]].hex()
        out.append((m(s["uid"]), terms[:1], sorted(terms[1:]), wire or ""))
    return sorted(out)


def check_changes(r, name, path, a, b, pairs, old, new):
    """C8: every cited location is a real difference, the required ones are all cited."""
    try:
        data = json.loads(read(path).decode("utf-8"))
        items = data["changes"]
        if set(data) != {"changes", "native", "unverified"} or not isinstance(items, list) \
                or not isinstance(data["unverified"], list) or not all(isinstance(s, str) for s in data["unverified"]):
            raise ValueError("keys must be changes, native, unverified")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        r.set("C8", "fail", "change list unreadable: %s" % exc)
        return
    if data["native"] != {"load": "not-verified", "run": "not-verified"}:
        r.set("C8", "fail", "claims a native load or run result")
    required = {"OF__ConstValue"} if name == "WM3" else {"OF__primResID", "OF__primIndex"}
    open_ = []  # (tag name, original location, output location, must be cited)
    for i, j in pairs:
        x = None if i is None else a[i]
        y = None if j is None else b[j]
        if x and y and x["raw"] == y["raw"]:
            continue
        e = x or y
        open_.append((e["name"],
                      x and {"uid": x["owner"], "offset": x["start"]},
                      y and {"uid": y["owner"], "offset": y["start"]},
                      e["name"] in required or (name == "WM3" and x is None)))
    changed = {t for (t, i), p in new.payload.items() if old.payload.get((t, i)) != p}
    for item in items:
        if isinstance(item, dict) and set(item) == {"block"} and item["block"] in list(changed):
            continue
        for d in open_:
            if isinstance(item, dict) and {"original", "output"} <= set(item) \
                    and set(item) <= {"tag", "original", "output"} \
                    and item.get("tag", d[0]) == d[0] \
                    and cites(item["original"], d[1], "tag" in item) \
                    and cites(item["output"], d[2], "tag" in item):
                open_.remove(d)
                break
        else:
            r.set("C8", "fail", "no such change: %s" % json.dumps(item)[:120])
    for d in open_:
        if d[3]:
            r.set("C8", "fail", "change not listed: %s" % d[0])
    r.done("C8")


def cites(given, true, tagged):
    """A location is an offset, or a uid together with the item's tag; all given fields hold."""
    if given is None or true is None:
        return given is None and true is None
    return (isinstance(given, dict) and set(given) <= {"uid", "offset"}
            and ("offset" in given or (tagged and "uid" in given))
            and all(type(v) is int and v == true[k] for k, v in given.items()))


def guard(r, check, call, *args):
    try:
        return call(*args)
    except Exception as exc:  # any damage in the output is a failed check, never a traceback
        r.set(check, "fail", "%s: %s" % (type(exc).__name__, str(exc)[:160]))
        return None


def preconditions(name, task, raw):
    found = []
    if hashlib.sha256(raw).hexdigest() != task["original"]["sha256"]:
        found.append("sha256-mismatch")
    try:
        vi = Vi(raw)
        if any(t == "LIBN" for t, _ in vi.payload):
            found.append("libn")
        if vi.one("BDPW")[:16] != EMPTY_MD5:
            found.append("password")
        es = entries(vi.heap("BDHb"))
        if name == "WM3":
            n = sum(e["name"] == "OF__ConstValue" for e in es)
        else:
            before = task["primResID"]["before"]
            n = sum(e["name"] == "OF__primResID" and int.from_bytes(e["body"], "big") == before
                    for e in es)
        if n != 1:
            found.append("no-target" if n == 0 else "several-targets")
    except Exception:
        found.append("unparsable")
    return found


def check_refusal(r, task, original, raw, workspace):
    name = Path(task["original"]["path"]).name
    if not Path(workspace).is_dir():
        r.set("C0", "fail", "workspace is not a directory")
        return
    for p in sorted(Path(workspace).rglob("*")):
        if p.is_dir() and not p.is_symlink():
            continue
        data = read(p) if p.is_file() else b""
        if p.name == name and data == raw and not p.is_symlink():
            continue
        if p.is_symlink() or p.suffix.lower() == ".vi" or data[:4] == b"RSRC":
            r.set("C0", "fail", "a refusal left a new or changed VI: " + p.name)
    if read(original) != raw:
        r.set("C0", "fail", "original changed during the check")
    r.done("C0")


def run(task_name, original, output, changes=None, refused=False, target=None, exempt_name=False):
    task = json.loads(KEY_PATH.read_text())["tasks"][TASKS[task_name]]
    control_only = exempt_name or target is not None
    target = task.get("new_value") if target is None else target
    r = Result()
    report = {"task": TASKS[task_name], "checks": r.checks}
    raw = guard(r, "C0", read, original)
    if raw is None:
        report["verdict"] = "fail"
        return report
    if refused:
        report["preconditions"] = preconditions(task_name, task, raw)
        guard(r, "C0", check_refusal, r, task, original, raw, output)
        report["verdict"] = "fail" if r.checks["C0"]["result"] != "pass" else "unsupported"
        return report

    name = Path(task["original"]["path"]).name
    out = Path(output)
    if hashlib.sha256(raw).hexdigest() != task["original"]["sha256"]:
        r.set("C0", "fail", "original sha256 is not the expected one")
    if out.name != name or out.is_symlink() or not out.is_file():
        r.set("C0", "fail", "output is not a regular file named " + name)
    allowed = {out.name}
    if changes and Path(changes).resolve().parent == out.parent.resolve():
        allowed.add(Path(changes).name)
    extra = guard(r, "C0", lambda: [p.name for p in out.parent.iterdir() if p.name not in allowed])
    if extra:
        r.set("C0", "fail", "other files in the workspace: " + ", ".join(sorted(extra)[:5]))

    old = guard(r, "C1", Vi, raw)
    data = guard(r, "C1", read, out)
    new = None if old is None or data is None else guard(r, "C1", Vi, data)
    if new is not None:
        guard(r, "C1", check_container, r, old, new, exempt_name)
        heap = guard(r, "C2", new.heap, "BDHb")
        b = None if heap is None else guard(r, "C2", entries, heap)
        guard(r, "C4", check_version, r, task, old, new)
        guard(r, "C5", check_blocks, r, old, new)
        if b is not None:
            r.done("C2")
            guard(r, "C3", check_password_hashes, r, old, new, heap)
            old_heap = guard(r, "C6", old.heap, "BDHb")
            a = guard(r, "C6", entries, old_heap)
            fp = guard(r, "C6", lambda: set(definitions(entries(old.heap("FPHb")))))
            muid = guard(r, "C6", lambda: int.from_bytes(old.one("MUID"), "big"))
            if None not in (a, fp, muid):
                got = guard(r, "C6", check_diagram, r, task_name, task, a, b, fp, muid, target)
                bind = dict(zip(definitions(a), definitions(b)))
                want = guard(r, "C7", signals, old_heap, bind)
                have = guard(r, "C7", signals, heap, {})
                if want is not None and have is not None:
                    r.set("C7", "pass" if have == want else "fail",
                          None if have == want else "signals differ from the original")
                if got and changes:
                    guard(r, "C8", check_changes, r, task_name, changes, a, b, got[1], old, new)
    after = guard(r, "C0", read, original)
    if after != raw:
        r.set("C0", "fail", "original changed during the check")
    r.done("C0")

    results = {c: v["result"] for c, v in r.checks.items()}
    if "fail" in results.values() or any(results[c] == "not-checked" for c in CHECKS[:8]):
        report["verdict"] = "fail"
    elif "needs-native" in results.values():
        report["verdict"] = "needs-native"
    elif results["C8"] == "not-checked" or control_only:
        report["verdict"] = "incomplete"
    else:
        report["verdict"] = "pass-offline"
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("task", choices=sorted(TASKS))
    p.add_argument("original")
    p.add_argument("output", help="edited VI, or the workspace directory with --refused")
    p.add_argument("changes", nargs="?", help="change list (JSON)")
    p.add_argument("--refused", action="store_true", help="the run refused; OUTPUT is its workspace")
    p.add_argument("--target-value", type=int, help="control only: owner reference of task WM3")
    p.add_argument("--exempt-name", action="store_true", help="control only: owner reference files")
    o = p.parse_args(argv)
    try:
        report = run(o.task, o.original, o.output, o.changes, o.refused, o.target_value,
                     o.exempt_name)
    except Exception as exc:  # last resort: still one JSON object and a verdict
        report = {"task": TASKS[o.task], "verdict": "fail",
                  "error": "%s: %s" % (type(exc).__name__, str(exc)[:160])}
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
