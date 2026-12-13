from pathlib import Path

from oomp_populate_helper import build_oomp_id, write_extras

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


def main(**kwargs):
    ddict_parts = []
    ddict_parts.append(drill_guide(drill_bit_size=2, guide_size_diameter=6, guide_depth=6))

    options = load_manual_options(Path("working_manual.yaml"))
    for index, option in enumerate(options, start=1):
        ddict_parts.append(manual_part(option, index))

    for part in ddict_parts:
        if part.get("oobb_type"):
            details = {"run_scad": True, "run_solidcraft": False}
            details.update({key: value for key, value in part.items() if key != "oobb_details"})
            details.update(part.get("oobb_details", {}))
            part["oobb_details"] = details

    import working_oomp_populate_extra_detail
    working_oomp_populate_extra_detail.main(extras=ddict_parts)
    write_extras(ddict_parts)


if __name__ == "__main__":
    main()
