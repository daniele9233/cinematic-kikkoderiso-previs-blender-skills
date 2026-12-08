"""Tests for regressions in the story clock and declarative preset loader."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from shot_spec import PRESETS, resolve_spec
from timing import apply_speed_ramp, sync_animation_clock


class StoryClockTests(unittest.TestCase):
    def test_linear_clock(self):
        clock = sync_animation_clock(1, 241)
        self.assertAlmostEqual(clock(61), 0.25)
        self.assertEqual(clock(1), 0)
        self.assertEqual(clock(241), 1)

    def test_ramp_and_hold(self):
        ramp = apply_speed_ramp([(0, 0), (0.25, 0.55), (0.5, 0.55), (1, 1)])
        self.assertAlmostEqual(ramp(0.35), 0.55)
        samples = [ramp(i / 1000) for i in range(1001)]
        self.assertTrue(all(b >= a - 1e-12 for a, b in zip(samples, samples[1:])))
        self.assertGreater(ramp(0.20), 0.20)

    def test_reject_reversal(self):
        with self.assertRaisesRegex(ValueError, "backward"):
            apply_speed_ramp([(0, 0), (0.3, 0.8), (0.6, 0.5), (1, 1)])


class PresetTests(unittest.TestCase):
    def test_all_presets_resolve(self):
        for name in PRESETS:
            with self.subTest(preset=name):
                spec = resolve_spec(name)
                self.assertEqual(spec["frames"] % 8, 1)
                self.assertEqual(spec["fps"], 24)

    def test_path_replaces_orbit_while_aim_is_inherited(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "shot.json"
            path.write_text(json.dumps({"preset": "mirrorless", "camera": {
                "path": [[1, 0, 1], [1, 1, 1]]
            }}), encoding="utf-8")
            camera = resolve_spec(source=path)["camera"]
        self.assertIn("path", camera)
        self.assertIn("aim", camera)
        self.assertNotIn("orbit", camera)


if __name__ == "__main__":
    unittest.main()
