"""Shared helpers of the tests/test_read_*.py files (reader slice 1, spec 0247).

Expected values come from the case files and from `check_xml_keys.resolve`, never from
`lvagent.xmlread`. Cache-dependent tests skip as a whole when `LABVIEW_ENVIRONMENT` is unset.
"""
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import warnings
import xml.etree.ElementTree as ET
import zipfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

CASES = REPO / "benchmark" / "cases" / "dev"
CHALLENGES = REPO / "benchmark" / "challenges"
PROJECT = REPO / "benchmark" / "real-project-0107" / "original.lvproj"
PROJECT_SHA256 = "1d5e140df788ce1f91c89241bbdb1227c5e4cc6fdf6efbbd820974bbe6082dcf"
PROJECT_CASE = CASES / "project-ppl.json"

FIELDS = {"status", "reason", "message", "command", "path", "family", "sha256", "size", "root",
          "version_declaration", "case", "values", "native", "overall_reading", "gap", "limits"}
VALUE_FIELDS = {"claim_id", "locator", "found", "value", "error"}
NATIVE_FIELDS = {"resolved_dependencies", "class_inheritance", "effective_scope",
                 "resolved_membership", "connector_and_types", "behavior"}

_spec = importlib.util.spec_from_file_location("check_xml_keys", CHALLENGES / "check_xml_keys.py")
check_xml_keys = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_xml_keys)


def sha256_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def run_cli(*args, env_extra=None):
    """Spawn the documented form `PYTHONPATH=src python3 -B -m lvagent` from the repo root."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONPATH"] = "src"
    env.update(env_extra or {})
    return subprocess.run([sys.executable, "-B", "-m", "lvagent", *args], cwd=REPO, env=env,
                          capture_output=True, timeout=120)


def run_json(*args, env_extra=None):
    """Return `(exit_code, result)`; stdout must be exactly one JSON object."""
    proc = run_cli(*args, env_extra=env_extra)
    return proc.returncode, json.loads(proc.stdout.decode("utf-8"))


def cache_root():
    """The prepared cache's `actor-framework/` directory, or None."""
    env = os.environ.get("LABVIEW_ENVIRONMENT")
    if not env:
        return None
    root = pathlib.Path(env) / "actor-framework"
    return root if root.is_dir() else None


def require_cache(test):
    """Skip the whole test, with the reason, when the prepared cache is not available."""
    if cache_root() is None:
        test.skipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/: the prepared "
                      "cache is needed for this test")


def cache_artifact(test, case):
    """Path of the case's artifact in the cache; skip when its hash differs from the case."""
    require_cache(test)
    path = cache_root() / case["artifact"]["path"]
    if not path.is_file() or sha256_file(path) != case["artifact"]["sha256"]:
        test.skipTest(f"cache artifact {case['artifact']['path']} is missing or differs from "
                      "the case artifact.sha256")
    return path


def load_json(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def expected_pairs(case):
    """`[(claim_id, locator, atomic_fact.value)]` for every citation of the case (test side)."""
    return [(e["claim_id"], c["locator"]["expression"], e["atomic_fact"]["value"])
            for e in case["reference_inventory"] for c in e.get("citations") or []]


def assert_inventory_equals_case(test, result, case):
    """Compare `values` to `atomic_fact.value` in the test; utf8-sha256 leaves are compared to the inventory hex, not recomputed here."""
    pairs = expected_pairs(case)
    test.assertEqual(len(result["values"]), len(pairs))
    matches = 0
    for got, (cid, loc, want) in zip(result["values"], pairs):
        test.assertEqual((got["claim_id"], got["locator"]), (cid, loc))
        test.assertTrue(got["found"], (cid, loc, got["error"]))
        test.assertIsInstance(got["value"], str)
        if got["value"] == want:
            matches += 1
    return matches


def resolve_independently(artifact_bytes, locator):
    """Expected value from `check_xml_keys.resolve`; the utf8-sha256 leaf is hashed here."""
    root = ET.fromstring(artifact_bytes)
    if locator.endswith("/text()/utf8-sha256"):
        text = check_xml_keys.resolve(root, locator[:-len("/utf8-sha256")])
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    return check_xml_keys.resolve(root, locator)


class NoNativeClaim:
    """Mixin: `assert_no_native_claim(result)` for R5."""

    def assert_no_native_claim(self, result):
        self.assertEqual(set(result), FIELDS)
        for name in NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertEqual(result["version_declaration"]["authority"], "declaration-only")
        self.assertIn("No LabVIEW was run", result["limits"])

        def scalars(obj):
            if isinstance(obj, dict):
                for v in obj.values():
                    yield from scalars(v)
            elif isinstance(obj, list):
                for v in obj:
                    yield from scalars(v)
            else:
                yield obj
        # no field except the read values themselves may claim correctness
        shell = {k: v for k, v in result.items() if k != "values"}
        for s in scalars(shell):
            self.assertNotIn(s, ("correct", "MET"))
            self.assertNotIsInstance(s, float)



# ---- reader slice 2 (spec 0250): zip members ----

MEMBER_FIELDS = FIELDS | {"member"}
MEMBER_KEYS = {"index", "path", "size", "sha256", "compress_type", "kind"}
PPL_ARCHIVE_CASE = CASES / "project-archive-ppl.json"
CLASS_ARCHIVE_CASE = CASES / "class-archive-another-actor.json"
BOM = b"\xef\xbb\xbf"


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def build_zip(entries):
    """Zip bytes (deflate) with `entries` `[(name, bytes)]` in that order; duplicates allowed."""
    buf = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, data in entries:
                zf.writestr(name, data)
    return buf.getvalue()


def chain_link(container_path, container, index, member_path, member):
    """The `archive_member_chain` record of a case, from container and member bytes."""
    return {"container_path": container_path, "container_sha256": sha256_bytes(container),
            "member_index": index, "member_path": member_path,
            "member_sha256": sha256_bytes(member)}


def archive_case(case, link, value=None):
    """A copy of `case` for a one-link chain: the artifact and every citation carry `link`.

    `value` (when given) replaces every `atomic_fact.value`, for the no-key-peeking test.
    """
    case = json.loads(json.dumps(case))
    case["artifact"]["sha256"] = link["member_sha256"]
    case["artifact"]["archive_member_chain"] = [dict(link)]
    for entry in case["reference_inventory"]:
        if value is not None:
            entry["atomic_fact"]["value"] = value
        for cit in entry.get("citations") or []:
            cit["archive_member_chain"] = [dict(link)]
            cit["sha256"] = link["member_sha256"]
    return case


def zip_member_bytes(container_path, index):
    """Member bytes read by the test itself with `zipfile` (never by `lvagent`)."""
    with zipfile.ZipFile(container_path) as zf:
        return zf.read(zf.infolist()[index])


def cache_archive(test, case_path):
    """`(case, container_path, member_bytes)` of an archive case; skip as a whole if absent."""
    case = load_json(case_path)
    link = case["artifact"]["archive_member_chain"][0]
    require_cache(test)
    container = cache_root() / link["container_path"]
    if not container.is_file() or sha256_file(container) != link["container_sha256"]:
        test.skipTest(f"cache container {link['container_path']} is missing or differs from "
                      "the case container_sha256")
    member = zip_member_bytes(container, link["member_index"])
    if sha256_bytes(member) != link["member_sha256"]:
        test.skipTest(f"member {link['member_path']} differs from the case member_sha256")
    return case, container, member


def listing(root):
    """Names, sizes and mtimes of every entry under `root` (for read-only checks)."""
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        for name in sorted(dirnames + filenames):
            st = os.lstat(os.path.join(dirpath, name))
            out.append((os.path.join(dirpath, name), st.st_size, st.st_mtime_ns))
    return sorted(out)


def count_by_leaf(locators):
    """`(attributes, texts, fingerprints)` among xml-positional-path `locators`."""
    fingerprints = sum(1 for loc in locators if loc.endswith("/text()/utf8-sha256"))
    texts = sum(1 for loc in locators if loc.endswith("/text()"))
    attributes = sum(1 for loc in locators if loc.rsplit("/", 1)[-1].startswith("@"))
    return attributes, texts, fingerprints


class MemberNoNativeClaim(NoNativeClaim):
    """Mixin: `assert_member_no_native_claim(result)` (S16) for the two member commands."""

    def assert_member_no_native_claim(self, result):
        self.assertEqual(set(result), MEMBER_FIELDS)
        if result["member"] is not None:
            self.assertEqual(set(result["member"]), MEMBER_KEYS)
        self.assert_no_native_claim({k: v for k, v in result.items() if k != "member"})
        if result["member"] is not None:
            for value in result["member"].values():
                self.assertNotIn(value, ("correct", "MET"))


class MemberWorkspace(MemberNoNativeClaim):
    """Mixin for the synthetic-zip tests: a temporary workspace and `run_member` (S15, S16).

    `run_member` spawns the CLI with `TMPDIR` set to a test-owned empty directory and asserts
    that it stays empty, that the inputs and `benchmark/` are unchanged and that the result
    makes no native claim.
    """

    def setUpWorkspace(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-member-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.work = self.tmp / "work"
        self.scratch = self.tmp / "scratch"
        self.work.mkdir()
        self.scratch.mkdir()
        self.project_bytes = PROJECT.read_bytes()
        self.project_case = load_json(PROJECT_CASE)

    def write(self, name, data):
        path = self.work / name
        path.write_bytes(data)
        return path

    def values_args(self, container, link, *locators, container_sha=None, member_sha=None,
                    index=None, member_path=None):
        data = pathlib.Path(container).read_bytes()
        args = ["read-xml-member-values", str(container),
                "--expect-sha256", container_sha or sha256_bytes(data),
                "--member-index", str(link["member_index"] if index is None else index),
                "--member-path", link["member_path"] if member_path is None else member_path,
                "--expect-member-sha256", member_sha or link["member_sha256"]]
        for loc in locators:
            args += ["--locator", loc]
        return args

    def inventory_args(self, container, case_path, container_sha=None, member_sha=None):
        case = load_json(case_path)
        chain = case["artifact"]["archive_member_chain"]
        link = chain[0] if chain else {}
        data = pathlib.Path(container).read_bytes()
        return ["read-xml-member-inventory", str(container),
                "--expect-sha256", container_sha or sha256_bytes(data),
                "--expect-member-sha256", member_sha or link.get("member_sha256", "0" * 64),
                "--case", str(case_path)]

    def run_member(self, *args, code=None, reason=None, status=None):
        before_work = listing(self.work)
        before_bench = listing(REPO / "benchmark")
        before_hash = {p: sha256_file(p) for p in self.work.iterdir() if p.is_file()}
        got, result = run_json(*args, env_extra={"TMPDIR": str(self.scratch)})
        self.assertEqual(os.listdir(self.scratch), [], "the command created a temporary file")
        self.assertEqual(listing(self.work), before_work)
        self.assertEqual(listing(REPO / "benchmark"), before_bench)
        self.assertEqual({p: sha256_file(p) for p in self.work.iterdir() if p.is_file()},
                         before_hash)
        self.assert_member_no_native_claim(result)
        if code is not None:
            self.assertEqual((got, result["reason"], result["status"]), (code, reason, status),
                             result["message"])
            if status != "read":
                self.assertEqual(result["values"], [])
        return result


# ---- reader slice 3 (spec 0253): outline commands ----

OUTLINE_FIELDS = FIELDS | {"outline"}
MEMBER_OUTLINE_FIELDS = MEMBER_FIELDS | {"outline"}
OUTLINE_KEYS = ["total_entries", "offset", "limit", "returned", "next_offset", "value_limit",
                "preview_length", "long_values", "omitted", "entries"]
OMITTED_KEYS = ["whitespace_text", "tail_text", "unaddressable_attribute",
                "unaddressable_element"]
READ_COMMANDS = ["read-xml-values", "read-xml-inventory", "read-xml-outline",
                 "read-xml-member-values", "read-xml-member-inventory",
                 "read-xml-member-outline"]


def offered_commands():
    """The commands that the unknown-command message offers."""
    # argparse quotes the choices from Python 3.12 or 3.14 on, not before: compare unquoted
    message = json.loads(run_cli("no-such-command").stdout)["message"].replace("'", "")
    return message.partition("(choose from ")[2].rstrip(")").split(", ")


# The ten development XML artifacts in the order of the spec's measurement table:
# `(case name, member?)`; the first eight are files, the last two zip members.
OUTLINE_ARTIFACTS = [("project-ppl", False), ("project-debug-ppl", False),
                     ("library-specialty", False), ("library-icon-tests", False),
                     ("library-debug", False), ("library-framework", False),
                     ("class-stop-msg", False), ("class-actor", False),
                     ("project-archive-ppl", True), ("class-archive-another-actor", True)]


def outline_artifact(test, name, member):
    """`(case, args, data)` for one development artifact; skip the whole test if absent.

    `args` are the command and the arguments before the paging options; `data` are the bytes
    of the file or of the member, read by the test with `zipfile`.
    """
    case_path = CASES / f"{name}.json"
    if member:
        case, container, data = cache_archive(test, case_path)
        link = case["artifact"]["archive_member_chain"][0]
        args = ["read-xml-member-outline", str(container), "--expect-sha256",
                link["container_sha256"], "--member-index", str(link["member_index"]),
                "--member-path", link["member_path"], "--expect-member-sha256",
                link["member_sha256"]]
        return case, args, data
    case = load_json(case_path)
    artifact = cache_artifact(test, case)
    return case, ["read-xml-outline", str(artifact), "--expect-sha256",
                  case["artifact"]["sha256"]], artifact.read_bytes()


def values_command(outline_args, locators):
    """The `read-xml-values` / `read-xml-member-values` call for the same artifact."""
    args = list(outline_args)
    args[0] = ("read-xml-member-values" if args[0] == "read-xml-member-outline"
               else "read-xml-values")
    for loc in locators:
        args += ["--locator", loc]
    return args


class OutlineNoNativeClaim(MemberNoNativeClaim):
    """Mixin: `assert_outline_no_native_claim(result, member)` (O13) for the outline commands."""

    def assert_outline_no_native_claim(self, result, member):
        self.assertEqual(set(result), MEMBER_OUTLINE_FIELDS if member else OUTLINE_FIELDS)
        rest = {k: v for k, v in result.items() if k != "outline"}
        if member:
            self.assert_member_no_native_claim(rest)
        else:
            self.assert_no_native_claim(rest)
        self.assertEqual(result["values"], [])
        self.assertIsNone(result["case"])
        if result["status"] != "read":
            self.assertIsNone(result["outline"])
        else:
            self.assertEqual(list(result["outline"]), OUTLINE_KEYS)
            self.assertEqual(list(result["outline"]["omitted"]), OMITTED_KEYS)


class OutlineWorkspace(OutlineNoNativeClaim, MemberWorkspace):
    """Mixin for the synthetic outline tests: `run_outline` (O10, O13) on a temporary workspace.

    The command runs with `TMPDIR` set to a test-owned empty directory that must stay empty;
    the workspace files (with a sentinel) and `benchmark/` must be unchanged.
    """

    def setUpWorkspace(self):
        super().setUpWorkspace()
        self.sentinel = self.write("sentinel.txt", b"sentinel")

    def run_outline(self, *args, code=None, reason=None, status=None):
        before_work = listing(self.work)
        before_bench = listing(REPO / "benchmark")
        before_hash = {p: sha256_file(p) for p in self.work.iterdir() if p.is_file()}
        got, result = run_json(*args, env_extra={"TMPDIR": str(self.scratch)})
        self.assertEqual(os.listdir(self.scratch), [], "the command created a temporary file")
        self.assertEqual(listing(self.work), before_work)
        self.assertEqual(listing(REPO / "benchmark"), before_bench)
        self.assertEqual({p: sha256_file(p) for p in self.work.iterdir() if p.is_file()},
                         before_hash)
        self.assert_outline_no_native_claim(result, "member" in result)
        if code is not None:
            self.assertEqual((got, result["reason"], result["status"]), (code, reason, status),
                             result["message"])
        return result

    def outline_of(self, xml, name="Synth.lvlib", **paging):
        """Run `read-xml-outline` on `xml` bytes written to the workspace; return the outline."""
        path = self.write(name, xml)
        args = ["read-xml-outline", str(path), "--expect-sha256", sha256_bytes(xml)]
        for key, value in paging.items():
            args += ["--" + key, str(value)]
        return self.run_outline(*args, code=0, reason=None, status="read")["outline"]


# ---- reader slice 4 (spec 0256): `--under` ----

UNDER_OUTLINE_KEYS = OUTLINE_KEYS[:3] + ["under"] + OUTLINE_KEYS[3:]


def run_inproc(*args):
    """Return `(exit_code, result)` of `lvagent.cli.main` run in this process (fast sweeps)."""
    import contextlib
    from lvagent import cli
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli.main(list(args))
    return code, json.loads(out.getvalue())


def elements_with_locators(root):
    """`[(locator, element)]` in document order: the test's own walk, never `lvagent`'s.

    Locators are the canonical form of the spec: the index is written on every step but the root.
    """
    out, stack = [], [(root, "/" + root.tag)]
    while stack:
        element, path = stack.pop()
        out.append((path, element))
        seen, children = {}, []
        for child in element:
            seen[child.tag] = seen.get(child.tag, 0) + 1
            children.append((child, f"{path}/{child.tag}[{seen[child.tag]}]"))
        stack.extend(reversed(children))
    return out


def parent_prefix(locator):
    """The element locator of a cited `locator` (the leaf removed)."""
    for leaf in ("/text()/utf8-sha256", "/text()"):
        if locator.endswith(leaf):
            return locator[:-len(leaf)]
    return locator.rsplit("/", 1)[0]


class UnderNoNativeClaim(OutlineNoNativeClaim):
    """Mixin: `assert_outline_no_native_claim` that also accepts the `under` key (after `limit`)."""

    def assert_outline_no_native_claim(self, result, member):
        outline = result.get("outline")
        if outline and "under" in outline:
            self.assertEqual(list(outline), UNDER_OUTLINE_KEYS)
            rest = {k: v for k, v in outline.items() if k != "under"}
            result = dict(result, outline=rest)
        super().assert_outline_no_native_claim(result, member)


class UnderWorkspace(UnderNoNativeClaim, OutlineWorkspace):
    """`OutlineWorkspace` whose `run_outline` accepts results that carry `under`."""
