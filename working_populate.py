"""Load the editable, full-ID woodworking records."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent


def definition(**kwargs):
    root = Path(kwargs.get("root", ROOT / "config/part_details"))
    identity = kwargs["identity"]
    data = yaml.safe_load((root / identity / "working.yaml").read_bytes())
    required = {"drill_bit_size", "guide_size_diameter", "guide_depth", "collar_depth",
                "collar_diameter", "bevel_depth", "bevel_radius", "bit_clearance",
                "nut_side", "resolution", "set_screw_length"}
    if set(data) != required:
        raise ValueError(f"Check fields for {identity} {set(data) ^ required}")
    from working_oomp_populate import drill_guide
    part = drill_guide(**data)
    if identity != "_".join(part[f"taxonomy_{i}"] for i in range(1, 9)):
        raise ValueError(f"Size does not match the taxonomy of {identity}")
    return part


if __name__ == "__main__":
    import working_oomp_populate
    working_oomp_populate.main()
