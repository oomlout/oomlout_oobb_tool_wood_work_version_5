"""Render production STLs with the shared OOBB studio and publish fit notes."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

import oobb
import yaml


def main(**kwargs):
    parts_folder = Path(kwargs.get("parts_folder", "parts")).resolve()
    part_filter = kwargs.get("filter", "")
    blender = kwargs.get("blender", os.environ.get("BLENDER_EXE", "blender"))
    renderer = Path(oobb.__file__).parent / "presentation/scripts/render_catalogue.py"

    ddict_jobs = []
    for path in sorted(parts_folder.glob("*/working.yaml")):
        part = yaml.safe_load(path.read_text(encoding="utf-8"))
        details = part.get("oobb_details", {})
        if details.get("oobb_type") != "drill_guide" or not details.get("run_scad", True):
            continue
        if part_filter not in part["id"]:
            continue
        ddict_jobs.append({
            "key": part["id"],
            "source": str(path.parent / "3dpr.stl"),
            "directory": str(path.parent),
        })

    if not ddict_jobs:
        return
    with tempfile.TemporaryDirectory() as folder:
        manifest = Path(folder) / "jobs.json"
        manifest.write_text(json.dumps(ddict_jobs), encoding="utf-8")
        subprocess.run([blender, "--background", "--factory-startup", "--python-exit-code", "1",
                        "--python", str(renderer), "--", str(manifest)], check=True)

    for job in ddict_jobs:
        folder = Path(job["directory"])
        part = yaml.safe_load((folder / "working.yaml").read_text(encoding="utf-8"))
        write_guide_readme(folder=folder, part_id=part["id"], **part["oobb_details"])


def write_guide_readme(**kwargs):
    folder = kwargs["folder"]
    part_id = kwargs["part_id"]
    bit = kwargs["drill_bit_size"]
    bore = bit + kwargs["bit_clearance"]
    diameter = kwargs["guide_size_diameter"]
    depth = kwargs["guide_depth"]
    collar = kwargs["collar_diameter"]
    height = kwargs["collar_depth"]
    bevel_depth = kwargs.get("bevel_depth", 0.5)
    bevel_radius = kwargs.get("bevel_radius", 0.5)

    text = f"""# Drill guide for a {bit:g} mm bit

The guide measures Ø{diameter:g} × {depth:g} mm below a Ø{collar:g} × {height:g} mm collar.
The last {bevel_depth:g} mm of the guide tapers to Ø{diameter - 2 * bevel_radius:g} mm at the tip.
Overall length is {depth + height:g} mm.

[![Guide in print orientation](angle.png)](top.png)

## Print

Print [3dpr.stl](3dpr.stl) with the broad collar face on the bed.
The {bore:g} mm through-bore allows {(bore - bit) / 2:g} mm per side.
The [nominal model](true.scad) has a {bit:g} mm bore. Both fits are untested in plastic.

## Fit the set screw

1. Slide an M3 hex nut into the rectangular opening with its flats against the two long walls.
2. Align its threaded hole with the round side opening and start the M3 set screw.
3. Check that the screw reaches the bit through the nut and that the nut stays seated.

## Part record

<code>{part_id}</code>

[Print CAD](3dpr.scad) · [Nominal STL](true.stl) · [OOMP record](working.yaml)

AI-generated CAD images and instructions. Errors possible.
"""
    (folder / "README.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
