"""Guard the size record, hardware choice and build-time documentation checks."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import yaml

from working_navigation import publish
from working_oomp_populate import define_assembly
from working_populate import ROOT, definition


class GuidePublicationTests(unittest.TestCase):
    def test_require_id_to_match_dimensions(self):
        key = "oobb_tool_wood_working_drill_guide_2_mm_6_mm_6_mm"
        content = yaml.safe_load((ROOT / "config/part_details" / key / "working.yaml").read_bytes())
        with TemporaryDirectory() as temp:
            path = Path(temp) / key / "working.yaml"
            path.parent.mkdir()
            content["guide_depth"] = 7
            path.write_text(yaml.safe_dump(content))
            with self.assertRaisesRegex(ValueError, "taxonomy"):
                definition(identity=key, root=temp)

    def test_screw_must_engage_nut_and_recess(self):
        for length in (5, 10):
            with self.subTest(length=length), self.assertRaisesRegex(ValueError, "recessed"):
                define_assembly(set_screw_length=length)
        self.assertIn("_8_mm_length", define_assembly()["inventory"]["screw"]["id"])

    def test_steps_follow_nut_opening(self):
        for side, sign in (("right", -1), ("left", 1)):
            recipe = define_assembly(nut_side=side)
            steps = recipe["steps"]
            x, y, z = steps[1]["move"]["nut"]
            self.assertEqual((x, z), (0, 0))
            self.assertGreater(y * sign, 10)
            self.assertEqual([s["add"][0] for s in steps], ["guide", "nut", "shank", "screw"])

    def test_missing_link_fails_before_replacing_notes(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            page = folder / "README.md"
            publish(page, "generated")
            page.write_text("personal notes\n" + page.read_text(encoding="utf-8"), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Missing link"):
                publish(page, "[PDF](missing.pdf)")
            publish(page, "updated")
            self.assertTrue(page.read_text(encoding="utf-8").startswith("personal notes\n"))
