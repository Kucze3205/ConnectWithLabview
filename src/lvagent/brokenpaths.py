"""`find-paths-broken-by-move`: the stored relative paths that stop leading to their file when one
file moves.

Contract: docs/research/0339-reading-slice40-measurements.md. Decoding and resolution are those of
`neededfiles`; the tree after the move exists only in memory. Files are opened for reading only.
"""
import hashlib
import os
import re
import stat

from lvagent import neededfiles, refindex, rsrcread, typedefusers

DEFAULT_LIMIT, MAX_LIMIT = typedefusers.DEFAULT_LIMIT, typedefusers.MAX_LIMIT
MAX_ROWS = neededfiles.MAX_ROWS
MAX_LOCATORS = typedefusers.MAX_NAMES
DIRECTIONS = ("to_moved", "inside")
# the only characters whose stored form in a URL is settled (C `url_after`)
_URL_SAFE = re.compile(r"[A-Za-z0-9 ._()&/-]*")
LIMITS = (
    "No file was moved and no LabVIEW was run. A row is a stored relative path that leads to a "
    "file now and would not lead to it after the move; what LabVIEW then does, including how it "
    "searches, is not checked. Only item URLs, the containing library path and link records are "
    "resolved. Paths of VITS tags and help paths, and relative paths of embedded VIs, are never "
    "resolved (those without a `<...>` token count in `unresolved`). Not searched: paths in class "
    "private data, a VINS block inside an embedded VI, paths inside other VITS values, names "
    "without a path, absolute paths, build specifications, friends, path constants and files of "
    "other kinds.")

_Refused = typedefusers._Refused


class _After(neededfiles._Tree):
    """The tree as it would be with the file `old` at `new` (both lists of parts)."""

    def __init__(self, root, old, new):
        super().__init__(root)
        self.old, self.new = old, new

    def listing(self, parts):
        base = super().listing(parts)
        depth = len(parts)
        drops = parts == self.old[:-1]
        adds = depth < len(self.new) and parts == self.new[:depth]
        unreadable = base is None and os.path.isdir(os.path.join(self.root, *parts))
        if unreadable or not (drops or adds):
            return base
        names = dict(base[0]) if base else {}  # the cached dictionaries stay as they are
        if drops:
            names.pop(self.old[-1], None)
        if adds:
            names[self.new[depth]] = "file" if depth + 1 == len(self.new) else "dir"
        folded = {}
        for name in names:
            folded.setdefault(refindex.fold(name), []).append(name)
        return names, folded


def _is_free(tree, old, new):
    """Whether `new` can take the file: absent, below real folders, no match by case alone."""
    for i, name in enumerate(new):
        listing = tree.listing(new[:i])
        if listing is None:
            return False
        names, folded = listing
        last = i + 1 == len(new)
        if name in names:
            if last or names[name] != "dir":
                return False
            continue
        own = old[-1] if last and new[:i] == old[:-1] else None
        return all(other == own for other in folded.get(refindex.fold(name), []))
    return False


def _url_after(source, steps, target, place, wanted):
    """The URL that leads from `place` to `wanted` as `steps` led from `source` to `target`."""
    walked = source.split("/")
    for step in steps:
        if step is None:
            walked.pop()
        else:
            walked.append(step)
    tail = walked[len(target.split("/")):]  # what goes on into a container file
    base, goal = place.split("/"), wanted.split("/")
    common = 0
    while common < min(len(base), len(goal)) - 1 and base[common] == goal[common]:
        common += 1
    url = "/".join([".."] * (len(base) - common) + goal[common:] + tail)
    return url if _URL_SAFE.fullmatch(url) else None


def _sweep(root, before, old, new, offset, limit):
    old_path, new_path = "/".join(old), "/".join(new)
    files, unread, skipped = typedefusers._walk(root)
    after = _After(root, old, new)
    rows, not_decoded, not_read, unresolved = {}, {}, dict(unread), {}
    already, undecided, case_only, old_sha = set(), set(), set(), None
    files_read = bytes_read = friends = builds = no_path = 0
    for source, path in files:
        moved = source == old_path
        try:
            data = typedefusers._read(path)
            files_read += 1
            bytes_read += len(data)
            facts = neededfiles._facts(data, source)
        except rsrcread.Refusal as refusal:
            if moved:
                raise _Refused(refusal.reason, refusal.message)
            not_read[source] = refusal.reason
            continue
        except Exception:  # the file is named as unread, the search goes on
            if moved:
                raise _Refused("internal", "OLD could not be decoded")
            not_read[source] = "internal"
            continue
        if bytes_read > typedefusers.MAX_TOTAL:
            raise _Refused("total-too-large",
                           f"the LabVIEW files are over {typedefusers.MAX_TOTAL} bytes")
        sha256 = hashlib.sha256(data).hexdigest()
        if moved:
            old_sha = sha256
        friends, builds = friends + facts.friends, builds + facts.builds
        no_path += facts.no_path
        if facts.kinds:
            not_decoded[source] = sorted(facts.kinds)
        place = new_path if moved else source
        for kind, value, stored, how in facts.refs:
            if kind == "undecided":
                unresolved[value] = unresolved.get(value, 0) + 1
            if kind != "path":
                continue
            state, reason, target, _ = before.resolve(source, value, stored)
            if state != "in tree":
                if state == "undecided":
                    unresolved[reason] = unresolved.get(reason, 0) + 1
                if moved and state == "missing":
                    already.add(stored)
                elif moved:  # it may lead to a file now, so the move may break it
                    undecided.add((stored, reason))
                continue
            if not moved and target != old_path:
                continue
            wanted = new_path if target == old_path else target
            state, reason, there, differs = after.resolve(place, value, stored)
            if state == "in tree" and there == wanted:
                if differs:
                    case_only.add((source, stored))
                continue
            row = rows.get((source, stored))
            if row is None:
                is_xml = source.lower().endswith(typedefusers.XML_SUFFIXES)
                row = rows[source, stored] = {
                    "direction": DIRECTIONS[moved], "file": source, "sha256": sha256,
                    "stored": stored, "locators": {}, "locators_total": 0, "before": target,
                    "after": {"state": state, "reason": reason,
                              "path": None if state == "undecided" else there},
                    "url_after": _url_after(source, value, target, place, wanted)
                    if is_xml else None}
                if len(rows) > MAX_ROWS:
                    raise _Refused("too-many-rows", f"over {MAX_ROWS} broken paths")
            locator = how()
            row["locators"].setdefault(tuple(locator.values()), locator)
    if old_sha is None and old_path.lower().endswith(neededfiles.SUFFIXES):
        raise _Refused(not_read.get(old_path, "unreadable"), "OLD could not be read")

    ordered = sorted(rows.values(), key=lambda r: (
        DIRECTIONS.index(r["direction"]), os.fsencode(r["file"]), os.fsencode(r["stored"])))
    counts = {name: sum(row["direction"] == name for row in ordered) for name in DIRECTIONS}
    shown = ordered[offset:offset + limit]
    for row in shown:
        row["locators_total"] = len(row["locators"])
        row["locators"] = list(row["locators"].values())[:MAX_LOCATORS]
    end = offset + len(shown)
    return {
        "moved": {"from": old_path, "to": new_path, "sha256": old_sha},
        "complete": not not_decoded and not not_read,
        "files_read": files_read, "bytes_read": bytes_read, "counts": counts,
        "total_rows": len(ordered), "offset": offset, "limit": limit, "returned": len(shown),
        "next_offset": end if end < len(ordered) else None, "rows": shown,
        "not_decoded": neededfiles._capped([{"path": path, "kinds": not_decoded[path]}
                                            for path in sorted(not_decoded, key=os.fsencode)]),
        "not_read": neededfiles._capped([{"path": path, "reason": not_read[path]}
                                         for path in sorted(not_read, key=os.fsencode)]),
        "already_broken": neededfiles._capped(sorted(already, key=os.fsencode)),
        "undecided_inside": neededfiles._capped([
            {"stored": stored, "reason": reason}
            for stored, reason in sorted(undecided, key=lambda pair: os.fsencode(pair[0]))]),
        "case_only": len(case_only),
        "unresolved": {reason: unresolved[reason] for reason in sorted(unresolved)},
        "not_followed": {"friends": friends, "build_specifications": builds,
                         "links_without_path": no_path},
        "skipped": skipped,
    }


def new_broken_result(command, path=None):
    """The `find-typedef-users` envelope with `broken_paths` in place of `typedef_users`."""
    result = {("broken_paths" if key == "typedef_users" else key): value
              for key, value in typedefusers.new_users_result(command, path).items()}
    result["limits"] = LIMITS
    return result


def find_paths_broken_by_move(command, folder, old, new, offset=0, limit=DEFAULT_LIMIT):
    """Run `find-paths-broken-by-move`; `old` and `new` are paths relative to `folder`."""
    result = new_broken_result(command, folder)

    def refuse(reason, message, code):
        return typedefusers._finish(result, reason, message, code)

    old_parts, new_parts = old.split("/"), new.split("/")
    if old == new or any(not part or part.startswith(".") for part in old_parts + new_parts):
        return refuse("usage", "OLD and NEW are two different paths relative to ROOT, without "
                               "empty parts and parts that start with `.`", refindex.EXIT_ERROR)
    plain = folder.rstrip("/") or folder[:1]  # a trailing slash would follow a symlink
    try:
        is_folder = stat.S_ISDIR(os.lstat(plain).st_mode)
    except OSError:
        is_folder = False
    if not is_folder:
        return refuse("path-not-directory", "ROOT is not a directory (a symlink is refused)",
                      refindex.EXIT_ERROR)
    if not neededfiles._is_regular(plain, old_parts):
        return refuse("path-not-regular-file",
                      "OLD is not a regular file under ROOT (a symlink is refused)",
                      refindex.EXIT_ERROR)
    if refindex.fold(old_parts[-1]).endswith(neededfiles.TYPES_NOT_READ):
        return refuse("unsupported-family",
                      "OLD must not end " + " ".join(neededfiles.TYPES_NOT_READ),
                      refindex.EXIT_UNSUPPORTED)
    before = neededfiles._Tree(plain)
    try:
        if not _is_free(before, old_parts, new_parts):
            return refuse("destination-not-free",
                          "NEW must not exist, its parents must be folders that can be listed and "
                          "no part may match an existing name only by case", refindex.EXIT_ERROR)
        result["broken_paths"] = _sweep(plain, before, old_parts, new_parts, offset, limit)
    except _Refused as refused:
        return refuse(refused.reason, refused.message, refindex.EXIT_REFUSED)
    result["status"] = "read"
    result["message"] = ("stored paths compared before and after the move; see complete, not_read "
                         "and limits")
    return result, refindex.EXIT_OK
