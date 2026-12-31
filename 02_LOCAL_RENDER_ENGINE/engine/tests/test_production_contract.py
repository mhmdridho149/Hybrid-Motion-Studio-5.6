import json
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "engine" / "scripts"
ASSETS = ROOT / "engine" / "assets"
sys.path.insert(0, str(SCRIPTS))
import rencana


class ProductionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = json.loads((SCRIPTS / "scene_plan.contoh.json").read_text(encoding="utf-8"))

    def test_release_52_example_is_valid(self):
        errors, warnings = rencana.validasi(self.plan)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_release_mismatch_is_rejected(self):
        plan = dict(self.plan)
        plan["version"] = "5.1"
        errors, _ = rencana.validasi(plan)
        self.assertTrue(any("version" in e for e in errors))

    def test_mode_a_b_c_are_present(self):
        modes = {x.get("mode_visual") for x in self.plan["adegan"]}
        self.assertTrue({"A", "B", "C"}.issubset(modes))

    def test_all_bundled_svg_files_are_well_formed(self):
        svg_files = list((ASSETS / "icons").glob("*.svg")) + list((ASSETS / "svg-kit").glob("*.svg"))
        self.assertGreaterEqual(len(svg_files), 60)
        for path in svg_files:
            with self.subTest(svg=path.name):
                ET.parse(path)

    def test_procedural_sfx_pack_has_eleven_files(self):
        files = list((ASSETS / "sfx").glob("*.wav"))
        self.assertGreaterEqual(len(files), 11)


if __name__ == "__main__":
    unittest.main(verbosity=2)
