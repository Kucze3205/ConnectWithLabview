"""Locate one XML element's text by its byte span, splice it, verify the result.

The document is never re-serialized: offsets come from `xml.parsers.expat`
byte indices of the input itself, and only the target text bytes are replaced.
"""
import re
import xml.etree.ElementTree as ET
from xml.parsers import expat

INT_TEXT = re.compile(r"-?[0-9]+")


class Refusal(Exception):
    """A failed precondition; `reason` is the documented reason code."""

    def __init__(self, reason, message):
        super().__init__(message)
        self.reason = reason
        self.message = message


class Document:
    """An ElementTree view of `data` with the byte span of every element."""

    def __init__(self, data):
        self.data = data
        self.encoding = None
        self._spans = {}
        parser = expat.ParserCreate()
        builder = ET.TreeBuilder()
        stack = []

        def start(tag, attrs):
            stack.append((builder.start(tag, attrs), parser.CurrentByteIndex))

        def end(tag):
            elem, start_index = stack.pop()
            builder.end(tag)
            self._spans[id(elem)] = (start_index, parser.CurrentByteIndex)

        def xml_decl(version, encoding, standalone):
            self.encoding = encoding

        parser.StartElementHandler = start
        parser.EndElementHandler = end
        parser.CharacterDataHandler = builder.data
        parser.XmlDeclHandler = xml_decl
        try:
            parser.Parse(data, True)
        except expat.ExpatError as exc:
            raise Refusal("not-well-formed", f"XML is not well-formed: {exc}") from None
        self.root = builder.close()

    def text_span(self, elem):
        """Byte span [start, end) between the start tag and the end tag, or None
        for an empty-element tag."""
        start, end = self._spans[id(elem)]
        close = _start_tag_end(self.data, start)
        if self.data[close - 2:close] == b"/>":
            return None
        return close, end

    def find(self, locator):
        try:
            return self.root.findall(locator)
        except (SyntaxError, KeyError, ValueError, TypeError) as exc:
            raise Refusal("locator-invalid",
                          f"locator is not a valid ElementTree path relative to the root: {exc}"
                          ) from None


def _start_tag_end(data, start):
    """Offset just past the `>` closing the start tag at `start`, skipping quoted values."""
    quote = None
    for i in range(start + 1, len(data)):
        c = data[i]
        if quote:
            if c == quote:
                quote = None
        elif c in b"\"'":
            quote = c
        elif c == ord(">"):
            return i + 1
    raise Refusal("not-well-formed", "unterminated start tag")


class Target:
    """The checked target: its text span and the root version declaration."""

    def __init__(self, start, end, text, lvversion):
        self.start, self.end, self.text, self.lvversion = start, end, text, lvversion


def check_root(doc):
    """Root precondition: tag `Project`, `Type="Project"` and an `LVVersion` attribute."""
    if doc.encoding is not None and doc.encoding.lower() not in ("utf-8", "utf8"):
        raise Refusal("text-encoding-unsupported",
                      f"declared encoding {doc.encoding!r} is not UTF-8; byte splice refused")
    root = doc.root
    if root.tag != "Project" or root.get("Type") != "Project":
        raise Refusal("root-precondition",
                      f"root is <{root.tag} Type={root.get('Type')!r}>, "
                      "expected <Project Type=\"Project\">")
    lvversion = root.get("LVVersion")
    if lvversion is None:
        raise Refusal("unknown-save-version",
                      "root has no LVVersion declaration: limitation-unknown-save-version "
                      "(benchmark/writing/method.json:863)")
    return lvversion


def find_int_property(data, locator, expect_text):
    """Check every precondition and return the Target. Raises Refusal."""
    doc = Document(data)
    lvversion = check_root(doc)
    matches = doc.find(locator)
    if len(matches) != 1:
        raise Refusal("locator-count", f"locator matched {len(matches)} elements, expected 1")
    elem = matches[0]
    if elem.tag != "Property" or elem.get("Type") != "Int":
        raise Refusal("property-precondition",
                      f"target is <{elem.tag} Type={elem.get('Type')!r}>, "
                      "expected <Property Type=\"Int\">")
    if len(elem):
        raise Refusal("property-precondition", f"target has {len(elem)} child elements")
    text = elem.text or ""
    if text != expect_text:
        raise Refusal("property-precondition",
                      f"target text is {text!r}, expected {expect_text!r}")
    span = doc.text_span(elem)
    raw = b"" if span is None else data[span[0]:span[1]]
    if span is None or raw != expect_text.encode("utf-8"):
        raise Refusal("text-encoding-unsupported",
                      f"raw bytes {raw!r} differ from the text {text!r} "
                      "(entity, CDATA, comment or empty-element tag)")
    return Target(span[0], span[1], text, lvversion)


def check_new_int_text(new_text):
    if not INT_TEXT.fullmatch(new_text):
        raise Refusal("new-text-invalid", f"new text {new_text!r} is not -?[0-9]+ for Type=\"Int\"")


def splice(data, start, end, new):
    """Replace data[start:end] with `new`; every other byte is kept."""
    return data[:start] + new + data[end:]


def verify(original, result, target, new, locator, new_text):
    """Check `result` against `original` independently of how it was produced.

    Returns a dict of named checks; all must be True.
    """
    start, end = target.start, target.end
    checks = {
        "size": len(result) == len(original) - (end - start) + len(new),
        "bytes_before_span": result[:start] == original[:start],
        "spliced_span": result[start:start + len(new)] == new,
        "bytes_after_span": result[start + len(new):] == original[end:],
        "locator_unique_with_new_text": False,
        "lvversion_unchanged": False,
    }
    try:
        doc = Document(result)
        checks["lvversion_unchanged"] = check_root(doc) == target.lvversion
        matches = doc.find(locator)
        if len(matches) == 1 and (matches[0].text or "") == new_text:
            span = doc.text_span(matches[0])
            checks["locator_unique_with_new_text"] = span == (start, start + len(new))
    except Refusal:
        pass
    return checks
