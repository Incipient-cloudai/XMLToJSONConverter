import xml.etree.ElementTree as ET
import json
from pathlib import Path


def strip_ns(tag: str) -> str:
    """Remove XML namespace prefix from a tag."""
    return tag.split("}", 1)[-1] if "}" in tag else tag


def xml_to_dict(element) -> dict:
    """Recursively convert an XML element to a dict."""
    tag = strip_ns(element.tag)
    node = {}

    for k, v in element.attrib.items():
        node[k] = v

    children = list(element)
    if children:
        child_dict = {}
        for child in children:
            child_tag, child_value = next(iter(xml_to_dict(child).items()))
            if child_tag in child_dict:
                if not isinstance(child_dict[child_tag], list):
                    child_dict[child_tag] = [child_dict[child_tag]]
                child_dict[child_tag].append(child_value)
            else:
                child_dict[child_tag] = child_value
        node.update(child_dict)

    text = (element.text or "").strip()
    if text:
        node["text"] = text

    return {tag: node}


def extract_all_field_names(xml_bytes: bytes) -> list[str]:
    """
    Parse the XML and return every unique field name found.
    Works by collecting all NAME attributes from any element — 
    this covers Informatica-style XMLs and most other formats too.
    """
    root = _parse(xml_bytes)
    names = set()

    for element in root.iter():
        # Collect NAME attributes (Informatica pattern)
        name = element.attrib.get("NAME")
        if name and name.strip():
            names.add(name.strip())

        # Also collect tag names themselves as a fallback
        # (useful for simpler XMLs that use tags instead of NAME attrs)
        tag = strip_ns(element.tag)
        if tag:
            names.add(tag)

    return sorted(names)


def convert_full(xml_bytes: bytes) -> dict:
    """Convert entire XML to JSON — no filtering."""
    root = _parse(xml_bytes)
    return xml_to_dict(root)


def convert_selected(xml_bytes: bytes, selected_fields: list[str]) -> dict:
    """
    Convert XML to JSON but only keep keys that are in selected_fields.
    Walks the full dict recursively and prunes everything else.
    """
    full = convert_full(xml_bytes)
    return _filter_dict(full, set(selected_fields))


def _filter_dict(obj, keep: set) -> dict | list | str | None:
    """Recursively keep only keys that are in the keep set."""
    if isinstance(obj, dict):
        result = {}
        for k, v in obj.items():
            if k in keep:
                result[k] = v
            else:
                # Still recurse — a child might have fields we want
                filtered = _filter_dict(v, keep)
                if filtered not in (None, {}, []):
                    result[k] = filtered
        return result or None

    if isinstance(obj, list):
        filtered = [_filter_dict(item, keep) for item in obj]
        filtered = [f for f in filtered if f not in (None, {}, [])]
        return filtered or None

    return obj


def _parse(xml_bytes: bytes):
    """Parse XML bytes, handling DOCTYPE and encoding issues."""
    import io
    # Strip DOCTYPE line which can cause issues with stdlib parser
    text = xml_bytes.decode("latin-1")
    cleaned = "\n".join(
        line for line in text.splitlines()
        if not line.strip().startswith("<!DOCTYPE")
    )
    return ET.parse(io.StringIO(cleaned)).getroot()