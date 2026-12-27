from pathlib import Path

from oomp_populate_helper import build_oomp_id, write_extras
from working_populate import definition

from webserver.config_app import TAXONOMY_FIELD_COUNT, taxonomy_key
from webserver.services.source_writer import load_manual_options
from webserver.services.taxonomy_builder import slugify


def manual_part(option, index):
    part = dict(option)
    keys = [taxonomy_key(level) for level in range(1, TAXONOMY_FIELD_COUNT + 1)]
    # Taxonomy segments become folder names in write_extras.
    for key in keys:
        if part.get(key):
            part[key] = slugify(part[key])

    if not any(part.get(key) for key in keys):
        if part.get("type_name") == "hole_cover":
            segments = ["oobb", "part", "hole_cover"]
            for field in ("diameter", "depth", "hole_top_diameter"):
                if part.get(field) is not None:
                    segments.append(f"{slugify(part[field])}_mm_{field}")
        else:
            segments = ["manual", f"entry_{index}"]
        part.update(zip(keys, segments))

    if part.get("type_name") == "hole_cover":
        part.setdefault("oobb_type", "hole_cover")
    return part


def drill_guide(**kwargs):
    drill_bit_size = kwargs.get("drill_bit_size", 2)
    guide_size_diameter = kwargs.get("guide_size_diameter", 6)
    guide_depth = kwargs.get("guide_depth", 6)
    collar_diameter = kwargs.get("collar_diameter", 20)
    collar_depth = kwargs.get("collar_depth", 10)
    bevel_depth = kwargs.get("bevel_depth", 0.5)
    bevel_radius = kwargs.get("bevel_radius", 0.5)
    bit_clearance = kwargs.get("bit_clearance", 0.2)  # Diametral, 3dpr only.
    nut_side = kwargs.get("nut_side", "right")
    resolution = kwargs.get("resolution", 128)
    set_screw_length = kwargs.get("set_screw_length", 8)

    return {
        "oobb_type": "drill_guide",
        "drill_bit_size": drill_bit_size,
        "guide_size_diameter": guide_size_diameter,
        "guide_depth": guide_depth,
        "collar_diameter": collar_diameter,
        "collar_depth": collar_depth,
        "bevel_depth": bevel_depth,
        "bevel_radius": bevel_radius,
        "bit_clearance": bit_clearance,
        "nut_side": nut_side,
        "thickness": guide_depth + collar_depth,
        "modes": ["3dpr", "true"],
        "resolution": resolution,
        "set_screw_length": set_screw_length,
        "stl_only": True,
        "taxonomy_1": "oobb",
        "taxonomy_2": "tool",
        "taxonomy_3": "wood_working",
        "taxonomy_4": "drill",
        "taxonomy_5": "guide",
        "taxonomy_6": f"{drill_bit_size:g}_mm".replace(".", "_"),
        "taxonomy_7": f"{guide_size_diameter:g}_mm".replace(".", "_"),
        "taxonomy_8": f"{guide_depth:g}_mm".replace(".", "_"),
    }


def define_assembly(**kwargs):
    bit = kwargs.get("drill_bit_size", 2)
    collar = kwargs.get("collar_diameter", 20)
    length = kwargs.get("set_screw_length", 8)
    side = kwargs.get("nut_side", "right")
    offset = (collar + bit) / 4
    contact = bit / 2
    if not offset + 1.2 < contact + length < collar / 2:
        raise ValueError("Choose a recessed set screw that spans the full nut at shank contact")
    if length not in (4, 5, 6, 8, 10, 12, 14, 16, 18, 20):
        raise ValueError("Check the set screw against the OOMP catalogue")
    direction = -1 if side == "right" else 1
    inventory = {
        "guide": {
            "name": f"{bit:g} mm drill guide",
            "quantity": 1,
            "index": 1,
        },
        "nut": {
            "name": "M3 hex nut",
            "quantity": 1,
            "id": "hardware_nut_m3",
            "bip_39_4_word_underscore": "nasty_dog_guess_horse",
            "catalogue": "oomlout_oomp_version_1_messy",
        },
        "shank": {
            "name": f"{bit:g} mm bit shank",
            "quantity": 1,
            "id": f"reference_drill_shank_{bit:g}_mm".replace(".", "_"),
            "catalogue": "project",
        },
        "screw": {
            "name": f"M3 × {length:g} mm hex socket set screw",
            "quantity": 1,
            "id": f"hardware_screw_grub_hex_head_black_m3_diameter_{length:g}_mm_length",
            "catalogue": "oomp_hardware_screw_version_5",
        },
    }
    steps = []
    steps.append({
        "title": "Identify the openings",
        "action": "Rest the collar on its broad face. Find the rectangular nut slot beside the round screw hole.",
        "add": ["guide"],
    })
    steps.append({
        "title": "Slide the nut in sideways",
        "action": "Keep two flats parallel to the bed. Slide the M3 nut into the slot until its thread lines up with the round hole.",
        "add": ["nut"],
        "move": {"nut": [0, direction * 1.35 * (collar / 2 + 7), 0]},
    })
    steps.append({
        "title": "Check the centre bore",
        "action": f"Hold the nut in place. With the bit loose on the bench, slide its smooth {bit:g} mm shank through the centre bore. Stop if it binds.",
        "add": ["shank"],
        "move": {"shank": [0, 0, kwargs.get("thickness", 16) + 6]},
    })
    steps.append({
        "title": "Check screw reach",
        "action": f"Start the M3 × {length:g} mm set screw through the round hole, socket facing out. Turn by hand until it touches the shank. Check that the nut stays seated.",
        "add": ["screw"],
        "move": {"screw": [1.35 * (collar / 2 + 5), 0, 0]},
    })
    style = {
        "page_mm": [297, 210],
        "columns": 2,
        "rows": 2,
        "margin_mm": 6,
        "gutter_mm": 4,
        "border": "000000",
        "border_radius_mm": 3,
        "border_width_pt": 3,
        "component_border_width_pt": 1.1,
        "thumbnail_height_mm": 8.5,
        "quantity_shift_mm": 1,
        "font_body_pt": 7,
        "font_code_pt": 6.4,
        "font_url_prefix_pt": 4.8,
        "quantity_pt": 5.8,
    }
    return {
        "inventory": inventory,
        "steps": steps,
        "style": style,
    }


def declared_parts(**kwargs):
    ddict_parts = []
    ddict_parts.append(definition(identity="oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm"))
    return ddict_parts


def main(**kwargs):
    ddict_parts = declared_parts(**kwargs)

    options = load_manual_options(Path("working_manual.yaml"))
    for index, option in enumerate(options, start=1):
        ddict_parts.append(manual_part(option, index))

    seen = set()
    for part in ddict_parts:
        if part.get("oobb_type") == "drill_guide":
            identity = "_".join(part[f"taxonomy_{i}"] for i in range(1, 9))
            if identity in seen:
                raise ValueError(f"Duplicate drill guide {identity}")
            seen.add(identity)
        if part.get("oobb_type"):
            details = {"run_scad": True, "run_solidcraft": False}
            details.update({key: value for key, value in part.items() if key != "oobb_details"})
            details.update(part.get("oobb_details", {}))
            part["oobb_details"] = details
            if details["oobb_type"] == "drill_guide":
                part["assembly_details"] = define_assembly(**details)

    import working_oomp_populate_extra_detail
    working_oomp_populate_extra_detail.main(extras=ddict_parts)
    write_extras(ddict_parts)


if __name__ == "__main__":
    main()
