"""Shared catalogue paths and selection for the three build stages."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

ROOT = Path(__file__).resolve().parent
PROJECT_URL = "https://github.com/oomlout/oomlout_oobb_tool_wood_work_version_5"
VIEWER_ROOT = "https://oomlout.github.io/oomlout_oobb_tool_wood_work_version_5/parts"


def viewer_url(folder):
    return f"{VIEWER_ROOT}/{folder.name}/assembly/assembly_instructions.html"


def records(**kwargs):
    root = Path(kwargs.get("root", ROOT))
    selected = kwargs.get("filter", "")
    found = False
    for source in sorted((root / "parts_source").glob("*/working.yaml")):
        folder = root / "parts" / source.parent.name
        if selected not in folder.name:
            continue
        part = yaml.safe_load((folder / "working.yaml").read_bytes())
        details = part.get("oobb_details", {})
        if details.get("oobb_type") != "drill_guide" or not details.get("run_scad", True):
            continue
        if part["id"] != folder.name:
            raise ValueError(f"Incorrect materialised ID at {folder}")
        found = True
        yield folder, part
    if not found:
        raise ValueError(f"No drill guide matches {selected!r}")


def title(part):
    d = part["oobb_details"]
    return f"{d['drill_bit_size']:g} mm bit / {d['guide_size_diameter']:g} × {d['guide_depth']:g} mm guide"


def write_file(path, content):
    data = content.encode("utf-8") if isinstance(content, str) else content
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_bytes() == data:
        return
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
