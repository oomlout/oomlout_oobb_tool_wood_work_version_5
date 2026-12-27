"""Document the current print projects and the matching assembly book."""
import json
import os
from pathlib import Path
import re

from guide_catalogue import ROOT, records, title, viewer_url, write_file

NOTICE = "AI-generated CAD images and instructions. Errors possible."
LIMIT = ("This is a static fit check with a loose bit. Physical fit, thread engagement and "
         "retention during rotation have not been tested.")
START = "<!-- oobb-wood:start -->"
END = "<!-- oobb-wood:end -->"


def publish(path, text):
    previous = path.read_text(encoding="utf-8") if path.is_file() else ""
    block = f"{START}\n{text.strip()}\n{END}\n"
    if START in previous:
        before, rest = previous.split(START, 1)
        _, after = rest.split(END, 1)
        block = before + block + after.removeprefix("\n")
    for link in re.findall(r'(?:\]\(|src=")([^)"]+)', block):
        if link.startswith(("https:", "http:", "#")):
            continue
        target = path.parent / link.split("#")[0]
        if not target.exists() or (target.is_file() and not target.stat().st_size):
            raise ValueError(f"Missing link {link} from {path}")
    write_file(path, block)


def downloads(folder, prefix):
    base = prefix + "assembly/"
    return (f"[Open viewer]({viewer_url(folder)}) · "
            f"[Offline assembly guide (HTML)]({base}assembly_instructions.html) · "
            f"[Full assembly guide (PDF)]({base}assembly_instructions.pdf) · "
            f"[Parts list (CSV)]({base}parts.csv)")


def description(d):
    return (f"The Ø{d['guide_size_diameter']:g} mm guide projects {d['guide_depth']:g} mm from a "
            f"Ø{d['collar_diameter']:g} × {d['collar_depth']:g} mm collar. "
            f"The final {d['bevel_depth']:g} mm tapers to Ø{d['guide_size_diameter']-2*d['bevel_radius']:g} mm. "
            f"The overall length is {d['thickness']:g} mm.")


def part_readme(folder, part):
    d = part["oobb_details"]
    assembly = folder / "assembly"
    guide = json.loads((assembly / "assembly_manifest.json").read_bytes())
    items = guide["parts"]
    piece = items["guide"]
    bore = d["drill_bit_size"] + d["bit_clearance"]
    recess = (d["collar_diameter"] - d["drill_bit_size"]) / 2 - d["set_screw_length"]
    text = f"""# Drill guide for a {d['drill_bit_size']:g} mm bit

{description(d)}

**{title(part)}** · {downloads(folder, "")}

[Editable P1S project](working.3mf) · [Print STL](3dpr.stl) · [Print settings](plates.yaml) · [Rebuild notes](README_AI.md)

[![Assembled and exploded drill guide](3dpr_presentation.png)](assembly/assembly_instructions.pdf)

## 3D Print

Print one guide at 100% with the broad face of the collar on the bed. Clear support material from the centre bore, side slot and screw hole. The print bore is Ø{bore:g} mm, allowing {d['bit_clearance']/2:g} mm per side. The [nominal STL](true.stl) and [nominal OpenSCAD](true.scad) have a Ø{d['drill_bit_size']:g} mm bore.

[Print orientation](angle.png) · [Top view](top.png) · [Print OpenSCAD](3dpr.scad) · [Part record](working.yaml)

## Parts

[Complete print project](working.3mf) · [All hardware and project references](assembly/parts.csv)

| Piece | Name | Plate | Code | Files |
| --- | --- | --- | --- | --- |
| [<img src="part_1/3dpr.png" width="130" alt="Guide and integral collar">](part_1/) | [{piece['name']}](part_1/) | 1 | [{piece['md5_6_alpha']}]({piece['short_url']}) | [SCAD](part_1/3dpr.scad) · [STL](part_1/3dpr.stl) |

Supply one [M3 hex nut]({items['nut']['identity_source']}), one [{items['screw']['name']}]({items['screw']['identity_source']}) and a loose bit with a smooth {d['drill_bit_size']:g} mm shank. The grey cylinder represents the shank. The short codes depend on the separate OOMP redirect index.

## Assembly

{LIMIT}

"""
    for step in guide["steps"]:
        key, = step["add"]
        item = items[key]
        url = "part_1/" if key == "guide" else item["identity_source"]
        text += f"### {step['number']}. {step['title']}\n\n{step['action']}\n\n"
        text += f"[{item['name']}]({url})"
        if key == "guide":
            text += " · [STL](part_1/3dpr.stl) · [SCAD](part_1/3dpr.scad)"
        text += f"\n\n<img src=\"assembly/cards/{step['key']}.png\" width=\"480\" alt=\"{step['title']}\">\n\n"
    text += f"""At contact, the socket end sits {recess:g} mm inside the outside radius of the collar in the model. The screw and nut are simplified for illustration.

{NOTICE}"""
    definition = ROOT / "config/part_details" / folder.name / "working.yaml"
    source = definition if definition.is_file() else ROOT / "working_manual.yaml"
    publish(folder / "README_AI.md", f"""# Rebuild this guide

[Edit dimensions](../../{source.relative_to(ROOT).as_posix()}) · [Assembly recipe](../../working_oomp_populate.py) · [Measured intersections](assembly/assembly_manifest.json)

Run `python action_make_all.py --filter {folder.name} --slice` from the repository root. Use the unfiltered build to update the combined project and catalogue.

{LIMIT}""")
    publish(folder / "README.md", text)
    leaf = ROOT.joinpath("navigation_oobb", *(part[f"taxonomy_{i}"] for i in range(1, 9)))
    prefix = Path(os.path.relpath(folder, leaf)).as_posix() + "/"
    publish(leaf / "README.md", f"""# {title(part)}

[Print STL](3dpr.stl) · [3MF]({prefix}working.3mf) · [Assembly and files]({prefix}) · {downloads(folder, prefix)}

[![Drill guide]({prefix}studio_thumbnail.png)]({prefix})""")


def main(**kwargs):
    selected = kwargs.get("filter", "")
    guides = list(records(filter=selected))
    for folder, part in guides:
        part_readme(folder, part)
    if selected:
        return
    first, example = guides[0]
    table = "| Size | Assembly | Print |\n| --- | --- | --- |\n"
    definitions = []
    for folder, part in guides:
        prefix = f"parts/{folder.name}/"
        table += (f"| [{title(part)}]({prefix}) | {downloads(folder, prefix)} | "
                  f"[3MF]({prefix}working.3mf) · [STL]({prefix}3dpr.stl) |\n")
        source = f"config/part_details/{folder.name}/working.yaml"
        if not (ROOT / source).is_file():
            source = "working_manual.yaml"
        definitions.append(f"- [{title(part)}]({source})")
    template = (ROOT / "source_file/build_notes.md.j2").read_text(encoding="utf-8")
    publish(ROOT / "README_AI.md", template.replace("{{ definitions }}", "\n".join(definitions)))
    publish(ROOT / "README.md", f"""# OOBB woodworking tools

This drill guide fits around a smooth bit shank. A captive M3 nut slides in from the side of the printed collar. A set screw reaches the shank through the adjacent round hole.

{table}
[![Drill guide assembled and exploded](parts/{first.name}/3dpr_presentation.png)](parts/{first.name}/)

{description(example["oobb_details"])}

## 3D Print

[Combined P1S project](output/main/working.3mf) · [Plate list](output/main/README.md) · [Browse by size](navigation_oobb/oobb/tool/wood_working/drill/guide/)

Print one piece per guide with the broad face of the collar down. The editable project uses a Bambu Lab P1S, 0.4 mm nozzle, PLA and 0.2 mm layers. For other printers use the print STL and your own profile.

## Assembly

Open the size link above for the illustrated sequence. Slide the nut in with its flats parallel to the bed. Check that the bit slides through the bore before starting the screw through the round side hole.

{LIMIT}

[Edit a size and rebuild](README_AI.md) · [Assembly recipe](working_oomp_populate.py) · [Build entry point](action_make_all.py)

{NOTICE}
""")


if __name__ == "__main__":
    main()
