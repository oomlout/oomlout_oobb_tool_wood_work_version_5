<!-- oobb-wood:start -->
# Build the OOBB woodworking tools

<!-- workshop:start -->
## Recreate the featured design

[Design](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/README.md) · [Part notes](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/README_AI.md) · [Edit inputs](config/part_details/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/working.yaml) · [Resolved record](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/working.yaml) · [Populated record](parts_source/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/working.yaml)

Full ID `oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm`

Input | Value
---|---
`drill_bit_size` | `2`
`guide_size_diameter` | `6`
`guide_depth` | `6`
`collar_diameter` | `20`
`collar_depth` | `10`
`bevel_depth` | `0.5`
`bevel_radius` | `0.5`
`bit_clearance` | `0.2`
`nut_side` | `right`
`resolution` | `128`
`set_screw_length` | `8`

Run from the repository root with Python 3.12 and OpenSCAD on PATH. The output goes to `build/recreate/` under this ID. This exports the committed geometry. Use the source workflow below after changing parameters.

```python
from pathlib import Path
import subprocess
import shutil

part = Path("parts") / "oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm"
output = Path("build") / "recreate" / part.name
output.mkdir(parents=True, exist_ok=True)
cad = shutil.which("openscad")
if not cad:
    raise FileNotFoundError("OpenSCAD")
files = ['3dpr.scad', 'part_1/3dpr.scad']
for name in files:
    dst = output / Path(name).with_suffix(".stl")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([cad, "-o", str(dst), str(part / name)], check=True)
    assert dst.stat().st_size > 84, dst
```

To rebuild from the editable definition, run `python action_make_all.py --filter oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm` from the repository root. This updates published files and can also refresh shared indexes.

**Check the result** — Check the 16 mm overall height, 2.2 mm bore and nut slot. The M3 × 8 mm set screw needs to reach the bit. Check the bore on a stationary bit and the fit of the side nut. The guide projects 6 mm above the 10 mm collar.

[Layout SCAD](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/3dpr.scad) · [Layout STL](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/3dpr.stl) · [Printer project](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/working.3mf) · [Plate assignments](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/plates.yaml) · [Assembly PDF](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/assembly/assembly_instructions.pdf) · [First of 1 indexed pieces](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/part_1/)

## Rebuild the documentation

Edit the full-ID YAML in `config/part_details/` and preserve its taxonomy.

Edit [working_ai.yaml](working_ai.yaml) for descriptions, links and individual design notes. The [templates](showcase/templates/) control the layout. Install the documentation dependencies with `python -m pip install -r showcase/requirements.txt`.

Each design has its own `parts/<full-id>/README_AI.md`. Run `python working_showcase.py` to refresh the workshop sections and `python working_showcase.py --check` to detect drift. Run `python working_showcase.py --render` to rebuild the [Blender scene](showcase/workshop.blend).
<!-- workshop:end -->

- [2 mm bit / 6 × 6 mm guide](config/part_details/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/working.yaml)

Edit a linked YAML file for the dimensions in millimetres. To add a size, copy its folder and change the last three fields of the folder ID to match the bit diameter, guide diameter and projection, in that order. Use underscores for decimal points. Append a call to `definition(identity="...")` in [declared_parts](working_oomp_populate.py). Keep a single entry per ID, since collar, bevel, clearance, screw length and nut side share that ID.

The M3 side slot is mirrored by changing `nut_side` from right to left. The side screw enters along the same axis in both versions. The bore allowance applies to diameter. Choose a screw that passes through both faces of the nut and stays below the collar rim at contact.

## Rebuild

Use Python 3.11 or later with project_base, [OOBB v5](https://github.com/oomlout/oomlout_oobb_version_5), OOMP, Roboclick and their SVG helpers importable. Put OpenSCAD with CGAL and Blender on PATH. Set `BLENDER_EXE` and `BAMBU_STUDIO_EXE` for other installations.

```powershell
python -m pip install -r components/print_profiles/requirements.txt
python -m pip install PyYAML numpy trimesh rtree manifold3d Pillow reportlab svglib PyMuPDF playwright
python -m playwright install chromium
python action_make_all.py --slice
python -m unittest discover -s tests
python working_verify.py --require-slice --scad
python action_check_viewers.py
```

Run `python action_make_all.py` to generate everything without running Bambu Studio. The drill guide uses OpenSCAD for both fits. Its native SolidCraft recipe is disabled. Use `python action_generate_readmes.py` to refresh the Markdown from current outputs. The build replaces content inside the generated markers. Keep handwritten notes outside them.

## Stages

1. [Populate](working_populate.py) reads the selected definitions. [The recipe](working_oomp_populate.py) declares the printed sizes, parts and four assembly steps. [OOMP](working_oomp.py) materialises every full-ID record from parts_source into parts.
2. [CAD](working_scad.py) reads each resolved working.yaml. OpenSCAD produces the nominal and printable meshes. The print mesh also appears under navigation_oobb. [Studio views](working_presentation.py) use the shared OOBB renderer.
3. [Print projects](working_3mf.py) use the OOBB P1S writer and template. A filtered build refreshes the part project only. The [combined plate list](output/main/README.md) is generated on a full build.
4. [Fit checks](working_fit.py) use the production STL, a simplified hex nut, a socket screw and a short shank. The geometry checks include each insertion path and the seated volumes. [Assembly](working_assembly.py) renders those same solids with Blender and publishes the [OOBB booklet](https://github.com/oomlout/oomlout_oobb_version_5/blob/main/ASSEMBLY_INSTRUCTIONS_GUIDE.md), CSV, offline viewer and indexed piece. The PDF links directly to GitHub. The shank uses a local reference ID. Short codes require a separate index refresh.

The nominal model and the printable model have different bore and screw clearances. [Geometry tests](tests/test_drill_guide.py) build the original and a mirrored size in a temporary directory. No physical fit, thread engagement or retention in motion has been verified.
<!-- oobb-wood:end -->
