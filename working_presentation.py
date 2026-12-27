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
        raise ValueError(f"No drill guides match {part_filter!r}")
    with tempfile.TemporaryDirectory() as folder:
        manifest = Path(folder) / "jobs.json"
        manifest.write_text(json.dumps(ddict_jobs), encoding="utf-8")
        subprocess.run([blender, "--background", "--factory-startup", "--python-exit-code", "1",
                        "--python", str(renderer), "--", str(manifest)], check=True)

    from working_3mf import main as print_projects
    from working_assembly import main as assemble
    from working_navigation import main as document

    print_projects(**kwargs)
    assemble(**kwargs)
    document(**kwargs)


if __name__ == "__main__":
    main()
