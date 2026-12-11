#!/usr/bin/env python3
"""Per-session tool-call census of a staged stream.ndjson.

usage: context_growth.py STREAM.ndjson|DIR [...]
Prints per session: tool calls by tool, tool-result bytes by tool, the 15 largest
tool results (turn, tool, bytes, number of later turns, target <=120 chars) and
repeated-read statistics. A turn is one distinct assistant message id (one API
call). Bytes are the UTF-8 length of the tool_result text. Read-only.
"""
import collections
import json
import os
import sys


def result_text(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in c)
    return json.dumps(c)


def target(inp):
    t = inp.get("command") or inp.get("file_path") or inp.get("pattern") or json.dumps(inp)
    return " ".join(str(t).split())[:120]


def analyse(path):
    calls = {}
    turn_ids = {}
    rows = []
    usage = {}
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        m = d.get("message") or {}
        if d.get("type") == "assistant":
            mid = m.get("id")
            if mid not in turn_ids:
                turn_ids[mid] = len(turn_ids) + 1
            u = m.get("usage")
            if u:
                usage[turn_ids[mid]] = (u.get("cache_read_input_tokens", 0)
                                        + u.get("cache_creation_input_tokens", 0)
                                        + u.get("input_tokens", 0))
            for b in m.get("content", []):
                if b.get("type") == "tool_use":
                    calls[b["id"]] = (turn_ids[mid], b["name"], target(b.get("input", {})))
        elif d.get("type") == "user" and isinstance(m.get("content"), list):
            for b in m["content"]:
                if b.get("type") == "tool_result":
                    t, n, tg = calls.get(b.get("tool_use_id"), (0, "?", "?"))
                    rows.append((t, n, tg, len(result_text(b.get("content")).encode())))
    return rows, len(turn_ids), usage


def main(argv):
    for p in argv:
        if os.path.isdir(p):
            p = os.path.join(p, "stream.ndjson")
        rows, turns, usage = analyse(p)
        cnt = collections.Counter(r[1] for r in rows)
        byt = collections.Counter()
        for r in rows:
            byt[r[1]] += r[3]
        tot = sum(byt.values())
        print(f"== {p}\nturns={turns} tool_calls={len(rows)} result_bytes={tot} "
              f"peak_context_tokens={max(usage.values(), default=0)}")
        print("tool  calls  result_bytes  share")
        for n in sorted(byt, key=byt.get, reverse=True):
            print(f"{n:8} {cnt[n]:4} {byt[n]:9} {byt[n]/max(tot, 1):6.1%}")
        reads = collections.defaultdict(list)
        for t, n, tg, b in rows:
            if n == "Read":
                reads[tg].append(b)
        rep = sum(sum(v[1:]) for v in reads.values() if len(v) > 1)
        print(f"repeated Read bytes (2nd+ read of same target string): {rep}")
        print("15 largest results: turn tool bytes later_turns target")
        for t, n, tg, b in sorted(rows, key=lambda r: -r[3])[:15]:
            print(f"{t:4} {n:6} {b:8} later={turns - t:3}  {tg}")
        print()


if __name__ == "__main__":
    main(sys.argv[1:])
