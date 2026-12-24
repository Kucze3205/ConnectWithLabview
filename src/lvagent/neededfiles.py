"""`find-needed-files`: the files that a project, library, class or VI needs, directly and through
other files, from the paths they store.

Contract: docs/research/0337-reading-slice37-measurements.md. The decoders are those of the other
readers; this module walks and resolves. Files are opened for reading only.
"""
import functools
import hashlib
import os
import re
import stat

from lvagent import classdata, linkinfo, refindex, rsrcread, typedefusers, xmlread

SUFFIXES = typedefusers.RSRC_SUFFIXES + typedefusers.XML_SUFFIXES
# a stored path may continue into such a file: the file itself is what is needed
CONTAINERS = typedefusers.RSRC_SUFFIXES + (".lvclass", ".lvlib")
TYPES_NOT_READ = (".xctl", ".xnode", ".lvlibp", ".llb")
CONDITIONAL_IDENTS = ("H2CC", "V2CC")
STATES = ("missing", "undecided", "in tree", "LabVIEW")
MAX_FILES, MAX_TOTAL = refindex.MAX_FILES, refindex.MAX_TOTAL
MAX_ENTRIES = typedefusers.MAX_ENTRIES
MAX_ROWS = 10000
DEFAULT_LIMIT, MAX_LIMIT = typedefusers.DEFAULT_LIMIT, typedefusers.MAX_LIMIT
MAX_SHOWN = typedefusers.MAX_UNDECIDED
_DRIVE = re.compile(r"[A-Za-z]:\Z")
LIMITS = (
    "No LabVIEW was run. Only stored references are followed: item URLs, the parent class and "
    "containing library of .lvproj, .lvlib and .lvclass files and the link records of .vi, .vim, "
    ".vit, .ctl and .ctt files. The LabVIEW installation behind `LabVIEW` rows is not checked. Not "
    "read: the contents of VINS blocks (embedded VIs), paths in class private data, VITS tags, "
    "links with a name and no path, output paths of build specifications, friends. Each file is "
    "read once with no snapshot across files: a later change shows as a hash mismatch in the next "
    "command. For what names a file, use find-declared-references.")

_Refused = typedefusers._Refused


def _is_token(part):
    return len(part) > 2 and part.startswith("<") and part.endswith(">")


def _at_locator(chain, leaf):
    """The `read-xml-values` command of the element `chain` = `(parent chain, step)`."""
    steps = []
    while chain:
        chain, step = chain
        steps.append(step)
    return {"command": "read-xml-values", "locator": "/" + "/".join(reversed(steps)) + leaf}


# A reference is `(kind, value, stored, how)`: kind "LabVIEW" (value: the path), "undecided"
# (value: the reason) or "path" (value: the parts, None for one step up); `how()` gives the command
# that shows it, built only for a row so that a deeply nested file stays cheap.

def _url(url, how):
    parts = url.split("/")
    if _is_token(parts[0]):
        return "LabVIEW", url, url, how
    if parts[0] == "" and len(parts) > 1 and _is_token(parts[1]):
        return "LabVIEW", url[1:], url, how
    if parts[0] == "" or _DRIVE.match(parts[0]):
        return "undecided", "absolute path of the saving computer", url, how
    if parts[0] != "..":
        return "undecided", "no leading parent step", url, how
    return "path", [None if p == ".." else p for p in parts if p not in ("", ".")], url, how


def _link(ptype, parts, how):
    stored = "/".join(parts)
    if ptype == 2:
        return "undecided", "not a path", stored, how
    if _is_token(parts[0]):
        return "LabVIEW", stored, stored, how
    if ptype != 1:
        return "undecided", "absolute path of the saving computer", stored, how
    if parts[0] != "":
        return "undecided", "no leading parent step", stored, how
    return "path", [p or None for p in parts], stored, how


class _Facts:
    def __init__(self):
        self.refs, self.kinds = [], set()
        self.friends = self.builds = self.no_path = 0


def _entries(raw, blocks, facts):
    """The linker entries of the RSRC bytes `raw`, in the order of `read-link-entries`."""
    major = linkinfo._save_major(raw, blocks)
    for block in blocks:
        if block["type"] not in linkinfo.BLOCKS:
            continue
        payload = raw[block["offset"]:block["offset"] + block["length"]]
        _ident, _count, entries, unparsed, other = linkinfo.decode_block(payload, major)
        if unparsed or other:  # `other`: PTH1 and PTH2 paths, counted and not decoded
            facts.kinds.add("link-path-unparsed")
        yield from entries


def _binary(data, facts):
    _, blocks = rsrcread.parse(data)
    if any(block["type"] == "VINS" for block in blocks):
        facts.kinds.add("embedded-vi")
    for at, (_start, _length, ident, _n, paths) in enumerate(_entries(data, blocks, facts)):
        used = [(ptype, parts) for _, ptype, parts in paths if ptype == 2 or any(parts)]
        if not used:
            if ident in CONDITIONAL_IDENTS:
                facts.no_path += 1
            else:
                facts.kinds.add("link-without-path")
        how = functools.partial(dict, command="read-link-entries", offset=at)
        facts.refs.extend(_link(ptype, parts, how) for ptype, parts in used)


def _private_data(root, facts):
    """Name a class whose private data control stores paths of its own."""
    try:
        stored = classdata.stored_control(root)
        if stored is None:
            return
        inner = stored[3]
        _, blocks = rsrcread.parse(inner)
        if any(block["type"] == "VINS" for block in blocks):
            facts.kinds.add("embedded-vi")
        for *_, paths in _entries(inner, blocks, facts):
            if any(any(parts) for _, _, parts in paths):
                facts.kinds.add("private-data-paths")
            elif all(parts != [""] for _, _, parts in paths):  # [""] is the class file itself
                facts.kinds.add("link-without-path")
    except rsrcread.Refusal:
        facts.kinds.add("private-data-unread")


def _xml(data, filename, facts):
    result = xmlread.new_result("find-needed-files", filename)
    root, refused = xmlread.parse_xml_bytes(result, data)
    if refused:
        raise rsrcread.Refusal(refused[0]["reason"], refused[0]["message"])
    stack = [(root, (None, root.tag), 0)]
    while stack:  # document order
        node, chain, depth = stack.pop()
        url = node.get("URL")
        if node.tag == "Item":
            kind = node.get("Type", "")
            if kind == "Build":
                facts.builds += 1
                continue
            if kind.startswith("Friended"):
                facts.friends += 1
                continue
            if kind == "Folder":
                if url is not None:
                    facts.kinds.add("folder-url")
            elif url and not (kind == "Class Private Data" and "/" not in url):
                facts.refs.append(_url(url, functools.partial(_at_locator, chain, "/@URL")))
        elif (depth == 1 and node.tag == "Property" and node.text
              and node.get("Name") == "NI.Lib.ContainingLibPath"):
            facts.refs.append(_url(node.text, functools.partial(_at_locator, chain, "/text()")))
        elif (depth == 1 and node.tag == "Property" and node.text
              and node.get("Name") == "NI.LVClass.ParentClassLinkInfo"):
            facts.kinds.add("parent-class-link")
        counts, children = {}, []
        for child in node:
            counts[child.tag] = counts.get(child.tag, 0) + 1
            children.append((child, (chain, f"{child.tag}[{counts[child.tag]}]"), depth + 1))
        stack.extend(reversed(children))
    if refindex.fold(filename).endswith(".lvclass"):
        _private_data(root, facts)


def _facts(data, path):
    facts = _Facts()
    filename = path.rsplit("/", 1)[-1]
    if refindex.fold(filename).endswith(typedefusers.XML_SUFFIXES):
        _xml(data, filename, facts)
    else:
        _binary(data, facts)
    return facts


class _Tree:
    """Stored paths against the folders under ROOT; only folders on a path are listed, once."""

    def __init__(self, root):
        self.root, self.listed, self.entries = root, {}, 0

    def listing(self, parts):
        """`({name: kind}, {folded name: names})` of a folder, None when it cannot be listed."""
        key = "/".join(parts)
        if key in self.listed:
            return self.listed[key]
        names, folded = {}, {}
        try:
            with os.scandir(os.path.join(self.root, key) if key else self.root) as listing:
                for entry in listing:
                    self.entries += 1
                    if self.entries > MAX_ENTRIES:
                        raise _Refused("too-many-entries", f"over {MAX_ENTRIES} directory entries")
                    names[entry.name] = ("link" if entry.is_symlink() else
                                         "dir" if entry.is_dir(follow_symlinks=False) else
                                         "file" if entry.is_file(follow_symlinks=False) else
                                         "other")
                    folded.setdefault(refindex.fold(entry.name), []).append(entry.name)
            self.listed[key] = names, folded
        except OSError:
            self.listed[key] = None
        return self.listed[key]

    def resolve(self, source, steps, stored):
        """`(state, reason, path, case differs)` of the `steps` stored in the file `source`."""
        def undecided(reason):
            return "undecided", reason, stored, False

        wanted = source.split("/")  # the first step up removes the file name
        for step in steps:
            if step is not None:
                wanted.append(step)
            elif wanted:
                wanted.pop()
            else:
                return undecided("outside the root")
        disk, differs = [], False
        for i, name in enumerate(wanted):
            listing = self.listing(disk)
            if listing is None:
                return undecided("unreadable folder")
            names, folded = listing
            if name not in names:
                same = folded.get(refindex.fold(name), [])
                if not same:
                    return "missing", None, "/".join(disk + wanted[i:]), False
                if len(same) > 1:
                    return undecided("several names differ only in case")
                name, differs = same[0], True
            disk.append(name)
            kind = names[name]
            if kind == "dir":
                continue
            if kind == "link":
                return undecided("symbolic link")
            if kind != "file":
                return undecided("not a regular file")
            if i + 1 < len(wanted) and not refindex.fold(name).endswith(CONTAINERS):
                return undecided("inside an archive")
            return "in tree", None, "/".join(disk), differs
        return undecided("a folder, not a file")


def _capped(rows):
    shown = rows[:MAX_SHOWN]
    return {"total": len(rows), "returned": len(shown), "rows": shown}


def _walk(root, subject, offset, limit):
    tree = _Tree(root)
    rows, not_decoded, not_read = {}, {}, {}
    files_read = bytes_read = friends = builds = no_path = 0
    subject_sha = None
    level, distance = [(subject, None)], 0
    while level:
        found = []
        for path, row in sorted(level, key=lambda item: os.fsencode(item[0])):
            if files_read >= MAX_FILES:
                raise _Refused("too-many-files", f"over {MAX_FILES} files")
            try:
                data = typedefusers._read(os.path.join(root, path))
                files_read += 1
                bytes_read += len(data)
                if bytes_read > MAX_TOTAL:
                    raise _Refused("total-too-large", f"the files are over {MAX_TOTAL} bytes")
                sha256 = hashlib.sha256(data).hexdigest()
                if row is None:
                    subject_sha = sha256
                else:
                    row["sha256"] = sha256
                facts = _facts(data, path)
            except rsrcread.Refusal as refusal:
                if row is None:
                    raise _Refused(refusal.reason, refusal.message)
                not_read[path] = refusal.reason
                continue
            except _Refused:
                raise
            except Exception:  # the file is named as unread, the search goes on
                if row is None:
                    raise _Refused("internal", "the subject could not be decoded")
                not_read[path] = "internal"
                continue
            friends, builds = friends + facts.friends, builds + facts.builds
            no_path += facts.no_path
            if facts.kinds:
                not_decoded.setdefault(path, set()).update(facts.kinds)
            for kind, value, stored, how in facts.refs:
                reason, differs = None, False
                if kind == "path":
                    state, reason, target, differs = tree.resolve(path, value, stored)
                elif kind == "LabVIEW":
                    state, target = kind, value
                else:
                    state, reason, target = kind, value, stored
                if state in ("in tree", "missing") and target in (path, subject):
                    continue
                key = state, refindex.fold(target) if state == "LabVIEW" else target
                need = rows.get(key)
                if need is None:
                    need = rows[key] = {
                        "path": target, "state": state, "reason": reason,
                        "distance": distance + 1, "sha256": None,
                        "needed_by": {"path": path, "sha256": sha256, **how()},
                        "needed_by_total": set(), "stored": stored, "case_differs": False}
                    if len(rows) > MAX_ROWS:
                        raise _Refused("too-many-rows", f"over {MAX_ROWS} needed files")
                    if state == "in tree":
                        folded = refindex.fold(target)
                        if folded.endswith(SUFFIXES):
                            found.append((target, need))
                        elif folded.endswith(TYPES_NOT_READ):
                            not_decoded.setdefault(target, set()).add("type-not-read")
                elif state == "LabVIEW":
                    need["path"] = min(need["path"], target, key=os.fsencode)
                need["case_differs"] = need["case_differs"] or differs
                need["needed_by_total"].add(path)
        level, distance = found, distance + 1

    ordered = sorted(rows.values(), key=lambda r: (
        STATES.index(r["state"]), r["distance"], os.fsencode(r["path"])))
    counts = {state: {"total": 0, "direct": 0} for state in STATES}
    for need in ordered:
        need["needed_by_total"] = len(need["needed_by_total"])
        counts[need["state"]]["total"] += 1
        counts[need["state"]]["direct"] += need["distance"] == 1
    shown = ordered[offset:offset + limit]
    end = offset + len(shown)
    return {
        "subject": {"path": subject, "sha256": subject_sha},
        "complete": not not_decoded and not not_read,
        "files_read": files_read, "bytes_read": bytes_read, "counts": counts,
        "total_rows": len(ordered), "offset": offset, "limit": limit, "returned": len(shown),
        "next_offset": end if end < len(ordered) else None, "rows": shown,
        "not_decoded": _capped([{"path": path, "kinds": sorted(not_decoded[path])}
                                for path in sorted(not_decoded, key=os.fsencode)]),
        "not_read": _capped([{"path": path, "reason": not_read[path]}
                             for path in sorted(not_read, key=os.fsencode)]),
        "not_followed": {"friends": friends, "build_specifications": builds,
                         "links_without_path": no_path},
    }


def new_needed_result(command, path=None):
    """The `find-typedef-users` envelope with `needed_files` in place of `typedef_users`."""
    result = {("needed_files" if key == "typedef_users" else key): value
              for key, value in typedefusers.new_users_result(command, path).items()}
    result["limits"] = LIMITS
    return result


def _is_regular(root, parts):
    """Whether `parts` under `root` lead to a regular file through real folders only."""
    path = root
    for i, part in enumerate(parts):
        path = os.path.join(path, part)
        try:
            mode = os.lstat(path).st_mode
        except (OSError, ValueError):
            return False
        is_kind = stat.S_ISREG if i + 1 == len(parts) else stat.S_ISDIR
        if not part or not is_kind(mode):
            return False
    return bool(parts)


def find_needed_files(command, folder, subject, offset=0, limit=DEFAULT_LIMIT):
    """Run `find-needed-files` for `subject`, a path relative to `folder`."""
    result = new_needed_result(command, folder)

    def refuse(reason, message, code):
        return typedefusers._finish(result, reason, message, code)

    parts = [part for part in subject.split("/") if part != "."]
    if subject.startswith("/") or ".." in parts:
        return refuse("usage", "SUBJECT is a path relative to ROOT, without `..`",
                      refindex.EXIT_ERROR)
    plain = folder.rstrip("/") or folder[:1]  # a trailing slash would follow a symlink
    try:
        is_folder = stat.S_ISDIR(os.lstat(plain).st_mode)
    except OSError:
        is_folder = False
    if not is_folder:
        return refuse("path-not-directory", "ROOT is not a directory (a symlink is refused)",
                      refindex.EXIT_ERROR)
    if not _is_regular(plain, parts):
        return refuse("path-not-regular-file",
                      "SUBJECT is not a regular file under ROOT (a symlink is refused)",
                      refindex.EXIT_ERROR)
    if not refindex.fold(parts[-1]).endswith(SUFFIXES):
        return refuse("unsupported-family", "SUBJECT must end " + " ".join(SUFFIXES),
                      refindex.EXIT_UNSUPPORTED)
    try:
        result["needed_files"] = _walk(plain, "/".join(parts), offset, limit)
    except _Refused as refused:
        return refuse(refused.reason, refused.message, refindex.EXIT_REFUSED)
    result["status"] = "read"
    result["message"] = "needed files listed as stored; see complete, not_read and limits"
    return result, refindex.EXIT_OK
