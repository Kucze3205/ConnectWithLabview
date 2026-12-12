#!/usr/bin/env python3
"""Researcher byte-budget check of a staged stream: usage budget_check.py DIR.
Per tool call (turn = distinct assistant message id): Reads (limit, bytes), Bash results > 3 KB,
python -c inline > 400 B, typed Write bytes by path, excerpt bytes (Read non-spec + Bash out), spec Read bytes."""
import json, sys, os, re
p = sys.argv[1]
if os.path.isdir(p): p = os.path.join(p, "stream.ndjson")
calls, tid, res = {}, {}, {}
for l in open(p, encoding="utf-8"):
    try: d = json.loads(l)
    except ValueError: continue
    m = d.get("message") or {}
    if d.get("type") == "assistant":
        t = tid.setdefault(m.get("id"), len(tid) + 1)
        for b in m.get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use": calls[b["id"]] = (t, b["name"], b["input"])
    elif d.get("type") == "user" and isinstance(m.get("content"), list):
        for b in m["content"]:
            if isinstance(b, dict) and b.get("type") == "tool_result":
                c = b.get("content"); c = c if isinstance(c, str) else "".join(x.get("text", "") for x in c) if isinstance(c, list) else ""
                res[b["tool_use_id"]] = len(c.encode())
ex = spec = scr = typed = 0
for i, (t, n, inp) in sorted(calls.items(), key=lambda x: x[1][0]):
    r = res.get(i, 0); tgt = inp.get("file_path") or inp.get("command") or inp.get("pattern") or ""
    full = str(tgt); tgt = " ".join(full.split())[:70]
    if n == "Read":
        isspec = "reading-slice" in full
        if isspec: spec += r
        else: ex += r
        print(f"t{t} Read {r}B limit={inp.get('limit')} off={inp.get('offset')} {'SPEC ' if isspec else ''}{full[-60:]}")
    elif n in ("Bash", "Grep", "Glob"):
        ex += r
        c = inp.get("command", "")
        flag = []
        if r > 3072: flag.append(f"RESULT>3KB {r}")
        if re.search(r"python3?\b[^|;&]*\s-c\b", c) and len(c.encode()) > 400: flag.append(f"-c {len(c.encode())}B")
        if flag: print(f"t{t} {n} {flag} {tgt}")
    elif n == "Write":
        b = len(inp.get("content", "").encode())
        if "/.session/" in full or full.startswith(".session"): scr += b
        else: typed += b
        print(f"t{t} Write {b}B {full[-60:]}")
print(f"excerpt bytes (all Read non-spec + Bash/Grep/Glob out)={ex} spec Read bytes={spec} script typed (.session)={scr} other Write={typed}")
