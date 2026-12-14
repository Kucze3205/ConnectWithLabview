#!/usr/bin/env bash
# Machine preparation: what this loop's goal needs on the runner before any session starts (packages, tools, data).
# Every session job runs it, before the agent. The setup map fills it in (topic B); the engine ships it empty.
# Keep it fast and idempotent: it runs once per job. It runs with no secrets in its environment.
set -euo pipefail
# Runs from the staged copy with the session's checkout as the working directory; the helper is engine code there.
CACHE="${LABVIEW_ENVIRONMENT:-${RUNNER_TEMP:-/tmp}/connectwithlabview-environment}"
python3 .github/loop/prepare_environment.py --cache "$CACHE"
# pylabview (MIT) at the commit of the files pinned in docs/research/poc/source-provenance.json: type, linker and
# write decoders for offline roles (Policymaker #1298). Optional: a failure writes status "unavailable" and the job goes on.
python3 -I -B - "$CACHE" <<'PY' || echo "pylabview preparation failed; sessions continue without it" >&2
import hashlib, json, subprocess, sys
from pathlib import Path
URL = "https://github.com/mefistotelis/pylabview.git"
COMMIT = "5f20e23de6a386021eb955c825cc43d221f09ff1"
LICENSE_SHA256 = "ee5593253506c58530b5e032b5b2a2c9365070b324f63812e4c8881d544d51bb"
cache = Path(sys.argv[1]).resolve()
target = cache / "pylabview"
report = {"name": "pylabview", "url": URL, "commit": COMMIT, "license": "MIT", "status": "unavailable"}


def git(*args, timeout=180):
    return subprocess.run(["git", "-C", str(target), *args], check=True, text=True,
                          capture_output=True, timeout=timeout).stdout.strip()


try:
    target.mkdir(parents=True, exist_ok=True)
    if not (target / ".git").exists():
        git("init", "-q")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("tracked changes in the cache")
    if subprocess.run(["git", "-C", str(target), "cat-file", "-e", COMMIT + "^{commit}"],
                      capture_output=True, timeout=20).returncode:
        git("fetch", "--quiet", "--depth=1", URL, COMMIT)
    git("-c", "advice.detachedHead=false", "checkout", "--quiet", "--detach", COMMIT)
    if git("rev-parse", "HEAD") != COMMIT:
        raise RuntimeError("wrong revision")
    if hashlib.sha256((target / "LICENSE").read_bytes()).hexdigest() != LICENSE_SHA256:
        raise RuntimeError("unexpected LICENSE")
    report["status"] = "ready"
except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
    report["error"] = str(exc)[:300]
(cache / "pylabview-readiness.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report))
PY
if [ -n "${GITHUB_ENV:-}" ]; then
  printf 'LABVIEW_ENVIRONMENT=%s\n' "$CACHE" >> "$GITHUB_ENV"
fi
