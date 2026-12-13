"""Build against empty parts folders so stale CAD cannot satisfy these checks."""
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import trimesh
import yaml

import working
import working_oomp_populate as populate
import working_scad


def crossings(mesh, origin, direction):
    hits, _, _ = mesh.ray.intersects_location([origin], [direction])
    return sorted(point @ direction for point in hits)


class DrillGuideTests(unittest.TestCase):
    def test_materialise_and_export_two_sizes(self):
        variant = populate.drill_guide(drill_bit_size=2.5, guide_size_diameter=8,
                                       guide_depth=9, nut_side="left")
        with TemporaryDirectory() as folder, chdir(folder), \
                patch.object(working_scad, "__file__", str(Path(folder) / "working_scad.py")), \
                patch.object(populate, "load_manual_options", return_value=[variant]):
            working.run(run_oomp_populate=True, run_oomp=True, run_scad=True, generate_stl=True)
            base = Path("parts/oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm")
            alternate = Path("parts/oobb_tool_wood_working_drill_guide_2_5_mm_8_mm_9_mm")
            self.assertEqual(set(Path("parts").iterdir()), {base, alternate})
            for part in (base, alternate):
                metadata = yaml.safe_load((part / "working.yaml").read_text())
                self.assertEqual(metadata["id"], part.name)
                leaf = Path("navigation_oobb", *(metadata[f"taxonomy_{n}"] for n in range(1, 9)))
                self.assertEqual((part / "3dpr.stl").read_bytes(), (leaf / "3dpr.stl").read_bytes())

            for mode, bore, screw in (("true", 2, 3), ("3dpr", 2.2, 3.6)):
                mesh = trimesh.load_mesh(base / f"{mode}.stl")
                self.assertTrue(mesh.is_volume)
                self.assertEqual(mesh.body_count, 1)
                np.testing.assert_allclose(mesh.extents, [20, 20, 16], atol=0.001)
                np.testing.assert_allclose(crossings(mesh, [0, 0, 14], [1, 0, 0]),
                                           [bore / 2, 3], atol=0.001)
                np.testing.assert_allclose(crossings(mesh, [0, 0, 15.75], [1, 0, 0]),
                                           [bore / 2, 2.75], atol=0.001)
                for z, radius in ((15.5, 3), (16, 2.5)):
                    ring = mesh.vertices[np.isclose(mesh.vertices[:, 2], z), :2]
                    self.assertAlmostEqual(np.linalg.norm(ring, axis=1).max(), radius, places=3)
                np.testing.assert_allclose(crossings(mesh, [-1.5, 0, -1], [0, 0, 1]),
                                           [0, 16], atol=0.001)
                np.testing.assert_allclose(crossings(mesh, [-4, 0, -1], [0, 0, 1]),
                                           [0, 10], atol=0.001)
                np.testing.assert_allclose(crossings(mesh, [8.5, 0, 0], [0, 0, 1]),
                                           [0, 5 - screw / 2, 5 + screw / 2, 10], atol=0.001)
                self.assertEqual(crossings(mesh, [0, 0, 5], [1, 0, 0]), [])
                self.assertEqual(crossings(mesh, [0, 0, -1], [0, 0, 1]), [])
                self.assertTrue(mesh.contains([[-5, 0, 5]])[0])

            # The slot admits the M3 flats and blocks the corners at 30 degrees.
            slot = crossings(mesh, [5.5, -6, 0], [0, 0, 1])
            self.assertGreater(slot[2] - slot[1], 5.5)
            self.assertLess(slot[2] - slot[1], 6.34)
            self.assertEqual(crossings(mesh, [5.5, 0, 5], [0, -1, 0]), [])
            self.assertTrue(mesh.contains([[5.5, 5, 5]])[0])
            other = trimesh.load_mesh(alternate / "3dpr.stl")
            self.assertTrue(other.is_volume)
            np.testing.assert_allclose(crossings(other, [0, 0, 18], [1, 0, 0]),
                                       [1.35, 4], atol=0.001)
            self.assertEqual(crossings(other, [5.625, 0, 5], [0, 1, 0]), [])
            self.assertTrue(other.contains([[5.625, -5, 5]])[0])

    def test_reject_impossible_fits(self):
        with self.assertRaises(ValueError):
            working_scad.get_drill_guide({}, drill_bit_size=6)
        with self.assertRaises(ValueError):
            working_scad.get_drill_guide({}, collar_depth=5)
        with self.assertRaises(ValueError):
            working_scad.get_drill_guide({}, bevel_radius=2)
        with self.assertRaises(ValueError):
            working_scad.get_drill_guide({}, bevel_depth=7)
