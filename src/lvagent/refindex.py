"""`lvagent find-declared-references`: which listed files declare a string equal to NAME.

Spec: docs/research/0266-reading-slice8-spec.md. Contract: docs/product/cli.md (reading slice 8).
Read-only: the manifest and every listed file are opened for reading, once, and nothing is
written. A hit is a declared string (an XML `Item` attribute or a slice 5 string of a binary
VI), never a resolved dependency. `find_declared_references` returns `(result, exit_code)` and
never raises for a refusal.
"""
import collections
import hashlib
import json
import os
import stat

from lvagent import family, rsrcread, xmlread

EXIT_OK, EXIT_ERROR, EXIT_REFUSED, EXIT_UNSUPPORTED = 0, 1, 2, 3
MAX_FILES = 2000
MAX_TOTAL = 128 * 1024 * 1024
MAX_FILE = rsrcread.MAX_SIZE
MAX_MANIFEST = 4 * 1024 * 1024
NAME_MAX = 128
DEFAULT_LIMIT = rsrcread.DEFAULT_LIMIT
MAX_LIMIT = rsrcread.MAX_LIMIT
VALUE_LIMIT = rsrcread.VALUE_LIMIT
PREVIEW_LENGTH = rsrcread.PREVIEW_LENGTH
RULES = ["name", "name-segment", "url-basename", "pascal-scan", "u32-text"]
FAMILIES = ("lvproj", "lvlib", "lvclass", "rsrc-binary")
NOTE = "declared strings, not resolved dependencies"
ERROR_REASONS = {"usage", "path-not-regular-file", "manifest-invalid", "internal"}
HEX = frozenset("0123456789abcdefABCDEF")
_FOLD = {c: c + 32 for c in range(ord("A"), ord("Z") + 1)}

INDEX_LIMITS = (
    "No LabVIEW was run. The index lists declared strings: the Name and URL attributes of "
    "`Item` elements of .lvproj, .lvlib and .lvclass files, and the strings of the LIvi, LIbd, "
    "LIfp, LIBN, TITL and STRG blocks of .vi, .vim and .ctl files. A hit is not a resolved "
    "dependency: these are declared strings, not resolved dependencies, callee identities, "
    "class or library membership, load order or the effect of a change. Property values, Bin "
    "text, VITS, VINS, the heap and strings under 4 characters are not searched. No hit means "
    "this scan found no equal string in these files.")


def new_index_result(command, path=None):
    """The slice 1 object with a 17th field `references` and the index `limits` text."""
    result = xmlread.new_result(command, path)
    result["version_declaration"]["attribute"] = None
    result["limits"] = INDEX_LIMITS
    result["references"] = None
    return result


def _finish(result, reason, message):
    result["reason"] = reason
    result["message"] = message
    result["values"] = []
    if reason in ERROR_REASONS:
        result["status"] = "error"
        return result, EXIT_ERROR
    result["status"] = "refused"
    return result, EXIT_UNSUPPORTED if reason == "unsupported-family" else EXIT_REFUSED


def fold(text):
    """ASCII `A-Z` to lower case only; every other character is left as it is."""
    return text.translate(_FOLD)


def _preview(value):
    """`(value, preview, utf8_sha256)` of an attribute text under the 128 character rule."""
    if value is None:
        return None, None, None
    if len(value) <= VALUE_LIMIT:
        return value, None, None
    return None, value[:PREVIEW_LENGTH], hashlib.sha256(value.encode("utf-8")).hexdigest()


def scan_xml(root, want, ignore_case):
    """Hits `(locator, rules, Type, Name, URL)` of the `Item` elements, pre-order document order."""
    key = fold if ignore_case else (lambda s: s)
    hits = []
    stack = [(root, "/" + root.tag)]
    while stack:
        element, path = stack.pop()
        if element.tag == "Item":
            name, url = element.get("Name"), element.get("URL")
            rules = []
            if name is not None and key(name) == want:
                rules.append("name")
            if name is not None and ":" in name and any(key(s) == want for s in name.split(":")):
                rules.append("name-segment")
            if url is not None and key(url.rsplit("/", 1)[-1]) == want:
                rules.append("url-basename")
            if rules:
                hits.append((path, rules, element.get("Type"), name, url))
        counts = collections.Counter()
        children = []
        for child in element:
            counts[child.tag] += 1
            children.append((child, f"{path}/{child.tag}[{counts[child.tag]}]"))
        stack.extend(reversed(children))
    return hits


def scan_rsrc(raw, blocks, want, ignore_case):
    """Hits `(block, id, offset, length, rule, text)` in the slice 5 order (table order)."""
    try:
        want_bytes = want.encode("ascii")
    except UnicodeEncodeError:
        want_bytes = None  # a binary pascal string is ASCII by the slice 5 rule
    hits = []
    for b in blocks:
        payload = raw[b["offset"]:b["offset"] + b["length"]]
        if b["type"] in rsrcread.PASCAL_BLOCKS:
            if want_bytes is None:
                continue
            for index, n in rsrcread.pascal_spans(payload):
                text = payload[index:index + n]
                if (text.lower() if ignore_case else text) == want_bytes:
                    hits.append((b["type"], b["id"], b["offset"] + index, n, "pascal-scan",
                                 text.decode("ascii")))
        elif b["type"] == "STRG":
            text = rsrcread.u32_text(payload)
            if text is not None and (fold(text) if ignore_case else text) == want:
                hits.append((b["type"], b["id"], b["offset"] + 4, len(text), "u32-text", text))
    return hits


def scan_file(fam, raw, parsed, want, ignore_case):
    """The hits of one parsed file: `parsed` is the XML root or the RSRC `blocks`."""
    if fam == "rsrc-binary":
        return scan_rsrc(raw, parsed, want, ignore_case)
    return scan_xml(parsed, want, ignore_case)


def _xml_entry(index, path, fam, hit):
    locator, rules, item_type, name, url = hit
    name_value, name_preview, name_hash = _preview(name)
    url_value, url_preview, url_hash = _preview(url)
    return {"file_index": index, "path": path, "family": fam, "kind": "xml-item",
            "locator": locator, "rules": rules, "item_type": item_type, "name": name_value,
            "name_preview": name_preview, "name_utf8_sha256": name_hash, "url": url_value,
            "url_preview": url_preview, "url_utf8_sha256": url_hash}


def _rsrc_entry(index, path, hit):
    block, rid, offset, length, rule, text = hit
    return {"file_index": index, "path": path, "family": "rsrc-binary", "kind": "rsrc-string",
            "block": block, "id": rid, "offset": offset, "length": length, "rule": rule,
            "text": text}


class _RepeatedKey(ValueError):
    pass


def _no_repeated_keys(pairs):
    """`object_pairs_hook`: a key repeated in one object is refused, not silently overwritten."""
    seen = set()
    for key, _ in pairs:
        if key in seen:
            raise _RepeatedKey(key)
        seen.add(key)
    return dict(pairs)


def _load_manifest(result):
    """`(entries, manifest_info)`, or `(None, (result, exit_code))` for a refusal."""
    path = result["path"]
    try:
        st = os.lstat(path)
    except (OSError, ValueError) as exc:
        return None, _finish(result, "path-not-regular-file", f"cannot stat manifest: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return None, _finish(result, "path-not-regular-file",
                             "manifest is not a regular file (symlinks and directories are "
                             "refused)")
    if st.st_size > MAX_MANIFEST:
        return None, _finish(result, "manifest-invalid",
                             f"manifest of {st.st_size} bytes exceeds {MAX_MANIFEST} bytes")
    with open(path, "rb") as f:
        data = f.read()

    def bad(message):
        return None, _finish(result, "manifest-invalid", message)

    try:
        doc = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_no_repeated_keys)
    except _RepeatedKey as exc:
        return bad(f"manifest repeats the key {json.dumps(exc.args[0])} in one object")
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        return bad(f"manifest is not UTF-8 JSON: {type(exc).__name__}")
    if not isinstance(doc, dict) or set(doc) != {"files"}:
        return bad('manifest must be an object with exactly the key "files"')
    files = doc["files"]
    if not isinstance(files, list) or not files:
        return bad('"files" must be a non-empty array')
    seen = set()
    for i, entry in enumerate(files):
        if not isinstance(entry, dict) or set(entry) != {"path", "sha256"}:
            return bad(f'files[{i}] must be an object with exactly "path" and "sha256"')
        p, h = entry["path"], entry["sha256"]
        if not isinstance(p, str) or p == "" or "\x00" in p:
            return bad(f"files[{i}].path must be a non-empty string without NUL")
        if not isinstance(h, str) or len(h) != 64 or not set(h) <= HEX:
            return bad(f"files[{i}].sha256 must be 64 hexadecimal characters")
        if p in seen:
            return bad(f"files[{i}].path repeats an earlier path string")
        seen.add(p)
    if len(files) > MAX_FILES:
        return None, _finish(result, "too-many-files",
                             f"{len(files)} files exceed the {MAX_FILES} file bound")
    info = {"path": path, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data),
            "files": len(files)}
    return [(e["path"], e["sha256"].lower()) for e in files], info


def _file_refusal(result, index, path, reason, message, size=None):
    result["path"] = path
    if size is not None:
        result["size"] = size
    return _finish(result, reason, f"files[{index}]: {message}")


def _stat_pass(result, entries):
    """Sizes in manifest order, or a refusal; no file is opened."""
    sizes, same = [], {}
    for i, (path, _) in enumerate(entries):
        try:
            st = os.lstat(path)
        except (OSError, ValueError) as exc:
            return None, _file_refusal(result, i, path, "path-not-regular-file",
                                       f"cannot stat path: {exc}")
        if not stat.S_ISREG(st.st_mode):
            return None, _file_refusal(
                result, i, path, "path-not-regular-file",
                "path is not a regular file (symlinks and directories are refused)")
        if st.st_size > MAX_FILE:
            return None, _file_refusal(result, i, path, "file-too-large",
                                       f"{st.st_size} bytes exceed the {MAX_FILE} byte bound",
                                       st.st_size)
        other = same.get((st.st_dev, st.st_ino))
        if other is not None and os.path.samestat(st, other[1]):
            return None, _file_refusal(
                result, i, path, "manifest-invalid",
                f"path is the same file as files[{other[0]}]")
        same[(st.st_dev, st.st_ino)] = (i, st)
        sizes.append(st.st_size)
    total = 0
    for i, size in enumerate(sizes):
        total += size
        if total > MAX_TOTAL:
            return None, _file_refusal(
                result, i, entries[i][0], "total-too-large",
                f"the running total {total} bytes exceeds the {MAX_TOTAL} byte bound", size)
    return sizes, None


def find_declared_references(command, name, manifest_path, ignore_case=False, offset=0,
                             limit=DEFAULT_LIMIT):
    """Run `find-declared-references`; see the check order of the spec."""
    result = new_index_result(command, manifest_path)
    entries, info = _load_manifest(result)
    if entries is None:
        return info
    sizes, refusal = _stat_pass(result, entries)
    if sizes is None:
        return refusal

    # hash pass: every input is read, its family decided and its hash compared before any parse
    loaded = []
    for i, (path, expected) in enumerate(entries):
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError as exc:
            return _file_refusal(result, i, path, "path-not-regular-file",
                                 f"cannot read path: {exc}")
        digest = hashlib.sha256(data).hexdigest()
        result["sha256"], result["size"] = digest, len(data)
        fam = family.detect_index(path, data[:16])
        result["family"] = fam["family"]
        if not fam["supported"]:
            result["gap"] = fam["gap"]
            return _file_refusal(result, i, path, "unsupported-family",
                                 f"family {fam['family']!r} is not readable", len(data))
        if digest != expected:
            return _file_refusal(result, i, path, "original-hash",
                                 f"file sha256 {digest} != expected {expected}", len(data))
        loaded.append((fam["family"], data, digest))
    result["family"] = result["sha256"] = result["size"] = None

    # parse pass: each file is scanned right after its own parse
    want = fold(name) if ignore_case else name
    by_family = dict.fromkeys(FAMILIES, 0)
    file_hits, flat = [], []
    xml_hits = rsrc_hits = total_bytes = 0
    for i, ((path, _), (fam, data, digest)) in enumerate(zip(entries, loaded)):
        by_family[fam] += 1
        total_bytes += len(data)
        if fam == "rsrc-binary":
            try:
                _, parsed = rsrcread.parse(data)
            except rsrcread.Refusal as refusal:
                result["family"], result["sha256"], result["size"] = fam, digest, len(data)
                return _file_refusal(result, i, path, refusal.reason, refusal.message, len(data))
        else:
            scratch = xmlread.new_result(command, path)
            parsed, refused = xmlread.parse_xml_bytes(scratch, data)
            if parsed is None:
                result["family"], result["sha256"], result["size"] = fam, digest, len(data)
                result["gap"] = scratch["gap"]
                return _file_refusal(result, i, path, scratch["reason"], scratch["message"],
                                     len(data))
        hits = scan_file(fam, data, parsed, want, ignore_case)
        if hits:
            if fam == "rsrc-binary":
                rsrc_hits += len(hits)
            else:
                xml_hits += len(hits)
            file_hits.append({"file_index": i, "path": path, "family": fam, "size": len(data),
                              "sha256": digest, "hits": len(hits)})
            flat.extend((i, path, fam, hit) for hit in hits)

    page = [_rsrc_entry(i, path, hit) if fam == "rsrc-binary" else _xml_entry(i, path, fam, hit)
            for i, path, fam, hit in flat[offset:offset + limit]]
    total = len(flat)
    result["path"] = None
    result["references"] = {
        "name": name,
        "ignore_case": ignore_case,
        "rules": list(RULES),
        "manifest": info,
        "summary": {"files": len(entries), "bytes": total_bytes, "by_family": by_family,
                    "files_with_hits": len(file_hits), "hits": total, "xml_hits": xml_hits,
                    "rsrc_hits": rsrc_hits},
        "files": file_hits,
        "hits": {"total_entries": total, "offset": offset, "limit": limit,
                 "returned": len(page),
                 "next_offset": offset + len(page) if offset + len(page) < total else None,
                 "entries": page},
        "note": NOTE,
    }
    result["status"] = "read"
    result["message"] = "declared-reference index listed; see limits"
    return result, EXIT_OK
