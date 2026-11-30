"""Validate SVG safety, palette, accessibility, and local Markdown references."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PALETTE = {"#1D71B8", "#36A9D1", "#FCFCEE", "#E3E3D3", "#313234"}


def validate():
    errors = []
    svgs = list(ROOT.glob("assets/**/*.svg")) + list(ROOT.glob("profile/*.svg"))
    referenced = set()
    for markdown in ROOT.rglob("*.md"):
        source = markdown.read_text(encoding="utf-8")
        refs = re.findall(r'(?:src|srcset|href)="([^"\s]+)"', source)
        refs += re.findall(r'\]\(([^\s)]+)\)', source)
        for ref in refs:
            if urlsplit(ref).scheme or ref.startswith("#"):
                continue
            path = (markdown.parent / unquote(ref.split("#")[0])).resolve()
            if not path.is_relative_to(ROOT):
                errors.append(f"Reference escapes repository: {markdown.name}: {ref}")
            elif not path.is_file():
                errors.append(f"Missing reference: {markdown.name}: {ref}")
            else:
                referenced.add(path)
    for path in svgs:
        source = path.read_text(encoding="utf-8")
        try:
            root = ET.fromstring(source)
        except ET.ParseError as error:
            errors.append(f"Invalid XML: {path.name}: {error}")
            continue
        ids = [node.get("id") for node in root.iter() if node.get("id")]
        if len(ids) != len(set(ids)):
            errors.append(f"Duplicate SVG ids: {path.name}")
        if not root.get("viewBox") or not root.get("width") or not root.get("height"):
            errors.append(f"Missing intrinsic SVG dimensions: {path.name}")
        if not any(node.tag.endswith("title") for node in root):
            errors.append(f"Missing accessible title: {path.name}")
        if root.get("role") != "img":
            errors.append(f"Missing image role: {path.name}")
        for match in re.finditer(r"#[0-9A-Fa-f]{6}\b", source):
            if match.group().upper() not in PALETTE:
                errors.append(f"Outside palette: {path.name}: {match.group()}")
        for node in root.iter():
            tag = node.tag.rsplit("}", 1)[-1]
            if tag in {"script", "foreignObject", "image", "animate", "animateTransform"}:
                errors.append(f"Unsupported/remote/animated element: {path.name}: {tag}")
            for name, value in node.attrib.items():
                if name.rsplit("}", 1)[-1].startswith("on"):
                    errors.append(f"Event handler in SVG: {path.name}")
                if name.rsplit("}", 1)[-1] in {"href", "src"} and not value.startswith("#"):
                    errors.append(f"External SVG resource: {path.name}")
        if path.resolve() not in referenced:
            errors.append(f"Unreferenced SVG: {path.relative_to(ROOT)}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"PASS: {len(svgs)} SVGs; palette, XML, safety, accessibility, and all local references.")


if __name__ == "__main__":
    validate()
