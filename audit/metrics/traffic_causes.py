#!/usr/bin/env python3
"""Tool traffic (inputs + results) per cause, with token-turns, of staged streams.

usage: traffic_causes.py STREAM_DIR|stream.ndjson [...]
Turn = distinct assistant message id. Bytes = UTF-8 length of the tool_use input
payload (Write content / Bash command / Edit strings) and of the tool_result text.
token-turns = bytes/4 x later turns (turns - turn). Also prints the sum of the
per-turn context (cache_read+creation+input tokens).
"""
import collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from context_growth import result_text


def payload(name, inp):
    if name == "Write":
        return len(inp.get("content", "").encode())
    if name == "Edit":
        return len((inp.get("old_string", "") + inp.get("new_string", "")).encode())
    if name == "Bash":
        return len(inp.get("command", "").encode())
    return len(json.dumps(inp).encode())


def klass(name, inp, out):
    p = inp.get("file_path", "") or ""
    cmd = inp.get("command", "") or ""
    if name == "Read":
        k = "spec/docs" if "/docs/" in p or "issue.md" in p or "SKILL" in p else "src" if "/src/" in p else "tests" if "/tests/" in p else "other"
        return "Read " + k
    if name == "Write":
        return "Write " + ("script (.session)" if "/.session/" in p else "spec md" if p.endswith(".md") else "other")
    if name == "Bash":
        if out:
            excerpt = any(w in cmd for w in ("sed -n", "grep", "cat ", "head", "diff"))
            return "Bash-out file excerpts" if excerpt else "Bash-out script/other"
        heredoc = "<<" in cmd or "python3 -B -c" in cmd or "python3 -I -B -c" in cmd
        return "Bash-in heredoc/inline script" if heredoc else "Bash-in plain command"
    return name + (" out" if out else " in")


def run(path):
    calls, tid, ctx, items = {}, {}, {}, []
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        m = d.get("message") or {}
        if d.get("type") == "assistant":
            mid = m.get("id")
            tid.setdefault(mid, len(tid) + 1)
            u = m.get("usage")
            if u:
                ctx[tid[mid]] = u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("input_tokens", 0)
            for b in m.get("content", []):
                if b.get("type") == "tool_use":
                    inp = b.get("input", {})
                    calls[b["id"]] = (tid[mid], b["name"], inp)
                    items.append((tid[mid], klass(b["name"], inp, False), payload(b["name"], inp), b["name"] + " " + str(inp.get("file_path") or inp.get("command") or "")[:90].replace("\n", " ")))
        elif d.get("type") == "user" and isinstance(m.get("content"), list):
            for b in m["content"]:
                if b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                    t, n, inp = calls[b["tool_use_id"]]
                    items.append((t, klass(n, inp, True), len(result_text(b.get("content")).encode()), n + " " + str(inp.get("file_path") or inp.get("command") or "")[:90].replace("\n", " ")))
    return len(tid), ctx, items


def main(argv):
    for p in argv:
        if os.path.isdir(p):
            p = os.path.join(p, "stream.ndjson")
        turns, ctx, items = run(p)
        tot = sum(i[2] for i in items)
        print(f"== {p}\nturns={turns} sum_context_tokens={sum(ctx.values())} traffic_bytes={tot}")
        agg = collections.defaultdict(lambda: [0, 0.0, 0])
        for t, k, b, _ in items:
            a = agg[k]; a[0] += b; a[1] += b / 4 * (turns - t); a[2] += 1
        print("class  n  bytes  share  token-turns(4B/tok)")
        for k, a in sorted(agg.items(), key=lambda kv: -kv[1][1]):
            print(f"{k:34} {a[2]:3} {a[0]:8} {a[0]/max(tot,1):6.1%} {a[1]/1e6:6.2f}M")
        print("top 12 items by token-turns: turn bytes tt class target")
        for t, k, b, tg in sorted(items, key=lambda i: -i[2] * (turns - i[0]))[:12]:
            print(f"{t:3} {b:7} {b/4*(turns-t)/1e6:5.2f}M {k[:14]:14} {tg}")
        print()


if __name__ == "__main__":
    main(sys.argv[1:])
