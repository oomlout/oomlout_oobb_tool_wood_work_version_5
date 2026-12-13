# OOBB woodworking tools

The [first drill guide](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/) fits a nominal 2 mm bit.
Its 6 mm diameter guide projects 6 mm from a 20 mm diameter collar.
The last 0.5 mm tapers to a 5 mm diameter tip.
An M3 hex nut slides into the side slot. The slot grips the nut by its flats as the set screw turns.

[Print STL](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/3dpr.stl) ·
[Nominal STL](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/true.stl) ·
[Browse by size](navigation_oobb/oobb/tool/wood_working/drill/guide/)

[![Drill guide in print orientation](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/angle.png)](parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm/)

The collar is 10 mm tall. Print with its broad face on the bed.
The print bore is 2.2 mm, allowing 0.1 mm per side. The nominal bore is 2 mm.
Physical fit has not been tested.

## Add a size

Add one line inside `main` in [working_oomp_populate.py](working_oomp_populate.py).
For example, this creates a 3 mm bit variant with an 8 mm diameter guide and 9 mm projection.

```python
ddict_parts.append(drill_guide(drill_bit_size=3, guide_size_diameter=8, guide_depth=9))
```

The last three taxonomy fields always give bit diameter, guide diameter and guide depth in millimetres.
Optional arguments include `collar_depth`, `collar_diameter`, `bevel_depth` (axial),
`bevel_radius` (radial reduction), `bit_clearance` (total diameter allowance)
and `nut_side` (`"left"` or `"right"`). Use one entry per size because these options share its ID.

## Rebuild

From this folder run `python action_make_all.py`. The project_base pipeline writes
`parts_source/<id>/working.yaml`, materialises `parts/<id>/working.yaml`, then builds
the individual SCAD, STL, label, studio views and part notes. The navigation leaf
also carries a copy of the print STL. No AI session is needed.

Use the project_base Python environment with OOMP, OOBB v5, Roboclick and the SVG helpers
on the Python import path. Use an OpenSCAD build with `--backend CGAL` and Blender on PATH.
The shared OOBB checkout supplies the across-flats `oobb_nut` side clearance and the
catalogue renderer. The template's native launcher uses [solidcraft/config.json](solidcraft/config.json).
This guide uses OpenSCAD for both fits. For CAD alone run `python action_make_scad.py`.

Run `python -m unittest discover -s tests` with NumPy, trimesh and rtree installed.
The geometry tests build two sizes in a temporary folder and measure the exported meshes.

AI-generated CAD images and instructions. Errors possible.
