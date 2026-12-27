<!-- oobb-wood:start -->
# Rebuild this guide

<!-- workshop:start -->
## Recreate this design

[Design](README.md) · [Edit inputs](../../config/part_details/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/working.yaml) · [Resolved record](working.yaml) · [Populated record](../../parts_source/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/working.yaml) · [Project workflow](../../README_AI.md)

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

[Layout SCAD](3dpr.scad) · [Layout STL](3dpr.stl) · [Printer project](working.3mf) · [Plate assignments](plates.yaml) · [Assembly PDF](assembly/assembly_instructions.pdf) · [First of 1 indexed pieces](part_1/)
<!-- workshop:end -->

[Edit dimensions](../../config/part_details/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/working.yaml) · [Assembly recipe](../../working_oomp_populate.py) · [Measured intersections](assembly/assembly_manifest.json)

Run `python action_make_all.py --filter oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm --slice` from the repository root. Use the unfiltered build to update the combined project and catalogue.

This is a static fit check with a loose bit. Physical fit, thread engagement and retention during rotation have not been tested.
<!-- oobb-wood:end -->
