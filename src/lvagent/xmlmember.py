"""`lvagent read-xml-member-values` and `read-xml-member-inventory`: declared XML values from
one zip member.

Contract: docs/product/cli.md (reading slice 2). Spec: docs/research/0250-reading-slice2-spec.md.
Read-only and in memory: the container is read once, hashed and parsed from those bytes; the
member is read with `ZipFile.read`-style calls into memory. Nothing is extracted or written.
`read_member` returns `(result, exit_code)` and never raises for a refusal.
"""
import hashlib
import io
import os
import stat
import zipfile
import zlib

from lvagent import family, rsrcread, xmlread
from lvagent.xmlread import _finish, new_result, read_xml_bytes

MEMBER_LIMIT = 16 * 1024 * 1024
ZIP_MAGIC = b"PK\x03\x04"
NESTED_EXTENSIONS = (".zip", ".lvlibp", ".llb")
CHAIN_FIELDS = ("container_sha256", "member_index", "member_path", "member_sha256")


def unsafe_name(name):
    """Why `name` is not a safe relative member path, or None."""
    if not isinstance(name, str) or not name:
        return "empty name"
    if "\x00" in name:
        return "NUL byte"
    if "\\" in name:
        return "backslash"
    if ":" in name:
        return "drive letter or colon"
    if name.startswith("/"):
        return "absolute path"
    if name.endswith("/"):
        return "directory entry"
    parts = name.split("/")
    if "" in parts:
        return "empty path segment"
    if ".." in parts:
        return "'..' segment"
    return None


def _chain_triple(link):
    """`(container_sha256, member_index, member_path, member_sha256)` of one chain link."""
    triple = tuple(link[name] for name in CHAIN_FIELDS)
    if (not isinstance(triple[1], int) or isinstance(triple[1], bool)
            or not all(isinstance(triple[i], str) for i in (0, 2, 3))):
        raise ValueError("chain link fields have the wrong types")
    return triple


def _check_case(result, info, expect_sha256, expect_member_sha256):
    """Inventory-mode case checks; returns `(triple, None)` or `(None, finish_tuple)`."""
    result["case"] = {"artifact_path": info["artifact_path"],
                      "artifact_sha256": info["artifact_sha256"],
                      "container_sha256": None, "member_sha256": None}
    chain = info["artifact_chain"]
    if len(chain) == 0:
        return None, _finish(result, "case-mismatch",
                             "case lists no archive member chain; this command reads zip members")
    if len(chain) > 1:
        return None, _finish(result, "nested-archive",
                             f"case chain has {len(chain)} links: the member is itself inside "
                             "an archive and nested archives are not read")
    try:
        triple = _chain_triple(chain[0])
        for citation_chain in info["citation_chains"]:
            if len(citation_chain) == 1:
                _chain_triple(citation_chain[0])
    except (KeyError, TypeError, ValueError) as exc:
        return None, _finish(result, "case-invalid",
                             f"case archive_member_chain unusable: {type(exc).__name__}: {exc}")
    container_sha, _, _, member_sha = triple
    result["case"]["container_sha256"] = container_sha
    result["case"]["member_sha256"] = member_sha
    if container_sha.lower() != expect_sha256.lower():
        return None, _finish(result, "case-mismatch",
                             f"case container_sha256 {container_sha} != expected container hash")
    if member_sha.lower() != expect_member_sha256.lower():
        return None, _finish(result, "case-mismatch",
                             f"case member_sha256 {member_sha} != expected member hash")
    if info["artifact_sha256"].lower() != member_sha.lower():
        return None, _finish(result, "case-mismatch",
                             f"case artifact.sha256 {info['artifact_sha256']} != chain "
                             "member_sha256")
    for citation_chain in info["citation_chains"]:
        if citation_chain != chain:
            return None, _finish(result, "case-mismatch",
                                 "a citation archive_member_chain differs from the artifact "
                                 "archive_member_chain")
    return triple, None


def _read_member_bytes(zf, info):
    """Member bytes, bounded; raises `_Refusal` for what the container cannot give."""
    if info.flag_bits & 0x1:
        raise _Refusal("container-invalid", "member is encrypted")
    if info.file_size > MEMBER_LIMIT:
        raise _Refusal("member-too-large",
                       f"member declares {info.file_size} bytes, above {MEMBER_LIMIT}")
    try:
        with zf.open(info) as f:
            data = f.read(MEMBER_LIMIT + 1)
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError, EOFError) as exc:
        raise _Refusal("container-invalid",
                       f"member cannot be read: {type(exc).__name__}: {exc}")
    if len(data) > MEMBER_LIMIT:
        raise _Refusal("member-too-large", f"member exceeds {MEMBER_LIMIT} bytes decompressed")
    return data


def _detect(rsrc, name, head):
    """Family of a member: the RSRC rule (name decides) for slice 7, the XML rule otherwise."""
    if rsrc:
        return family.detect_rsrc_read(name, head, member=True)
    return family.detect_read(name, head)


class _Refusal(Exception):
    def __init__(self, reason, message):
        super().__init__(message)
        self.reason, self.message = reason, message


def read_member(command, path, expect_sha256, expect_member_sha256, member_index=None,
                member_path=None, locators=None, case_path=None, finish_read=None,
                rsrc=False, offset=0, limit=None):
    """Run `read-xml-member-values` (index, path, locators) or `read-xml-member-inventory`
    (case_path) on one member of the zip container `path`.

    `rsrc=True` (`read-rsrc-member-inventory`, reading slice 7) reads a `.vi/.vim/.ctl` member
    with the slice 5 RSRC parse and returns the `rsrc` object paged by `offset` and `limit`;
    every check before the parse is the one below. With `rsrc=False` nothing changes.

    `finish_read(result, data)` (the outline commands) replaces the final `read_xml_bytes`
    call and makes the result carry the key `outline`; every check before it is unchanged.
    """
    result = new_result(command, path, member=True, outline=finish_read is not None,
                        rsrc=rsrc)
    try:
        st = os.lstat(path)
    except OSError as exc:
        return _finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return _finish(result, "path-not-regular-file",
                       "path is not a regular file (symlinks and directories are refused)")
    with open(path, "rb") as f:
        data = f.read()
    result["sha256"] = hashlib.sha256(data).hexdigest()
    result["size"] = len(data)

    if not (os.path.splitext(path)[1].lower() == ".zip" or data.startswith(ZIP_MAGIC)):
        result["family"] = "unknown"
        return _finish(result, "container-invalid",
                       "container is not a zip file (extension and magic bytes)")
    result["family"] = "zip"
    if result["sha256"] != expect_sha256.lower():
        return _finish(result, "original-hash",
                       f"container sha256 {result['sha256']} != expected {expect_sha256}")

    requests = [(None, "xml-positional-path", loc) for loc in locators or []]
    if case_path is not None:
        try:
            info, requests = xmlread.load_case(case_path)
        except ValueError as exc:
            return _finish(result, "case-invalid", str(exc))
        triple, refusal = _check_case(result, info, expect_sha256, expect_member_sha256)
        if refusal:
            return refusal
        _, member_index, member_path, _ = triple

    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, NotImplementedError, EOFError, OSError, ValueError) as exc:
        return _finish(result, "container-invalid",
                       f"container is not a readable zip: {type(exc).__name__}: {exc}")
    with zf:
        return _read_from_zip(result, zf, member_index, member_path, expect_member_sha256,
                              requests, finish_read, rsrc, offset, limit)


def _read_from_zip(result, zf, member_index, member_path, expect_member_sha256, requests,
                   finish_read=None, rsrc=False, offset=0, limit=None):
    infos = zf.infolist()
    if not 0 <= member_index < len(infos) or infos[member_index].filename != member_path:
        return _finish(result, "member-missing",
                       f"no entry {member_path!r} at index {member_index} "
                       f"({len(infos)} entries)")
    if sum(1 for i in infos if i.filename == member_path) > 1:
        return _finish(result, "member-ambiguous", f"more than one entry named {member_path!r}")
    info = infos[member_index]
    why = unsafe_name(info.filename)
    if why:
        return _finish(result, "member-path-unsafe", f"member path {info.filename!r}: {why}")

    lower = info.filename.lower()
    if lower.endswith(NESTED_EXTENSIONS):
        result["family"] = "archive"
        return _finish(result, "nested-archive",
                       "member is an archive; nested archives are not read")
    fam = _detect(rsrc, info.filename, b"")
    if not fam["supported"]:
        result["family"], result["gap"] = fam["family"], fam["gap"]
        return _finish(result, "unsupported-family", f"family {fam['family']!r} is not readable")

    try:
        member = _read_member_bytes(zf, info)
    except _Refusal as refusal:
        return _finish(result, refusal.reason, refusal.message)
    member_sha = hashlib.sha256(member).hexdigest()
    result["member"] = {"index": member_index, "path": info.filename, "size": len(member),
                        "sha256": member_sha, "compress_type": info.compress_type,
                        "kind": "rsrc-binary" if rsrc else "xml-text"}
    result["family"] = fam["family"]
    if member.startswith(ZIP_MAGIC):
        result["member"]["kind"] = "nested-archive"
        result["family"] = "archive"
        return _finish(result, "nested-archive",
                       "member bytes are a zip archive; nested archives are not read")
    fam = _detect(rsrc, info.filename, member[:16])
    if not fam["supported"]:
        result["member"]["kind"] = fam["family"]
        result["family"], result["gap"] = fam["family"], fam["gap"]
        return _finish(result, "unsupported-family", f"family {fam['family']!r} is not readable")
    if member_sha != expect_member_sha256.lower():
        return _finish(result, "member-hash",
                       f"member sha256 {member_sha} != expected {expect_member_sha256}")
    if rsrc:
        try:
            result["rsrc"] = rsrcread.inventory(
                member, offset, rsrcread.DEFAULT_LIMIT if limit is None else limit)
        except rsrcread.Refusal as refusal:
            return _finish(result, refusal.reason, refusal.message)
        result["status"] = "read"
        result["message"] = "container inventory listed as stored; see limits"
        return result, xmlread.EXIT_OK
    if finish_read is not None:
        return finish_read(result, member)
    return read_xml_bytes(result, member, requests)
