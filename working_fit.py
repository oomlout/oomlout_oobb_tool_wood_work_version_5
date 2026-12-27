"""Fit the simplified hardware envelopes in the actual printable guide."""
from itertools import combinations

import numpy as np
import trimesh


def cylinder(radius, length, sides=96):
    return trimesh.creation.cylinder(radius=radius, height=length, sections=sides)


def radial(mesh):
    # Local Z becomes the screw axis. A hex vertex points along the slot.
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [0, 0, 1]))
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [0, 1, 0]))
    return mesh


def geometry(**kwargs):
    folder = kwargs["folder"]
    d = kwargs["part"]["oobb_details"]
    bit = d["drill_bit_size"]
    collar = d["collar_diameter"]
    z = d["collar_depth"] / 2
    x = (collar + bit) / 4
    height = d["thickness"]
    length = d["set_screw_length"]
    # 5.5 mm flats and 2.4 mm thickness. The thread is a clearance
    # cylinder here so pitch and thread tolerance are outside this check.
    nut = cylinder(5.5 / np.sqrt(3), 2.4, 6).difference(cylinder(1.55, 3), engine="manifold")
    socket = cylinder(1.5 / np.sqrt(3), 2, 6).apply_translation([0, 0, length / 2 - .6])
    screw = cylinder(1.5, length).difference(socket, engine="manifold")
    meshes = {
        "guide": trimesh.load_mesh(folder / "3dpr.stl"),
        "nut": radial(nut).apply_translation([x, 0, z]),
        "shank": cylinder(bit / 2, height + 6).apply_translation([0, 0, height / 2]),
        "screw": radial(screw).apply_translation([(bit + length) / 2, 0, z]),
    }
    if not all(m.is_volume and m.body_count == 1 for m in meshes.values()):
        raise ValueError("Expected four single closed solids")
    return meshes


def verify(**kwargs):
    meshes = kwargs["meshes"]
    steps = kwargs["steps"]
    checks = {}

    def clear(name, a, b):
        common = a.intersection(b, engine="manifold")
        volume = abs(common.volume) if len(common.faces) else 0.0
        if volume > 0.0001:
            raise ValueError(f"Interference at {name} ({volume:.4f} cubic mm)")
        checks[name] = round(float(volume), 6)

    for a, b in combinations(meshes, 2):
        clear(f"{a}_{b}", meshes[a], meshes[b])
    for step in steps:
        for key, move in step.get("move", {}).items():
            if key not in step["add"]:
                raise ValueError(f"Unexpected movement for {key}")
            # Check the complete translation using the convex hull of the
            # two end poses. This includes the socket and nut bore as solid.
            solid = meshes[key]
            start = solid.copy().apply_translation(move)
            sweep = trimesh.util.concatenate([start, solid]).convex_hull
            clear(key + "_path", sweep, meshes["guide"])
    if set(k for k in checks if k.endswith("_path")) != {"nut_path", "screw_path", "shank_path"}:
        raise ValueError("Incomplete insertion checks")
    tip, end = meshes["screw"].bounds[:, 0]
    if not np.isclose(tip, meshes["shank"].bounds[1, 0]) or not (
            meshes["nut"].bounds[1, 0] < end < meshes["guide"].bounds[1, 0]):
        raise ValueError("Check screw reach and recess")
    return checks
