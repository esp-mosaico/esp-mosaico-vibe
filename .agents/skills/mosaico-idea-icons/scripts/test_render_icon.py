#!/usr/bin/env python3
"""Check export geometry, accepted fills, deterministic output and overwrite guard."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
import render_icon as icon


class IconExportTests(unittest.TestCase):
    def test_polyline_fill_matches_svg_contract(self):
        spec = {"id": "fill-check", "shapes": [{"type": "polyline",
            "points": [[24, 24], [84, 24], [54, 84]], "fill": "paper", "stroke": "none"}]}
        icon.validate(spec)
        self.assertIn('fill="#F0F2F1"', icon.svg(spec))
        self.assertEqual(icon.png(spec, 108).getpixel((54, 45)), (240, 242, 241, 255))

    def test_invalid_shapes_fail_before_export(self):
        base = {"id": "safe", "shapes": [{"type": "circle", "cx": 54, "cy": 54, "r": 30}]}
        cases = [[], {**base, "id": "../outside"}, {**base, "accent": "pink"},
                 {**base, "shapes": []}, {**base, "shapes": ["circle"]}]
        for patch in ({"cx": float("nan")}, {"r": -3}, {"r": 54},
                      {"width": 0}, {"fill": "url(remote)"}, {"type": "image"}):
            spec = copy.deepcopy(base)
            spec["shapes"][0].update(patch)
            cases.append(spec)
        for spec in cases:
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                icon.validate(spec)

    def test_exports_and_guard(self):
        script = Path(__file__).with_name("render_icon.py")
        example = script.parents[1] / "assets/examples/focus-timer.json"
        with tempfile.TemporaryDirectory(prefix="mosaico-icon-test-") as td:
            out = Path(td) / "first"
            command = [sys.executable, str(script), str(example), "--out", str(out),
                       "--sizes", "56,64,96,108,512"]
            subprocess.run(command, check=True, capture_output=True)
            before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}
            refused = subprocess.run(command, capture_output=True)
            self.assertEqual(refused.returncode, 2)
            self.assertEqual(before, {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()})
            subprocess.run(command + ["--overwrite"], check=True, capture_output=True)
            self.assertEqual(before, {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()})
            manifest = json.loads((out / "focus-timer-manifest.json").read_text())
            for name, expected in manifest["files_sha256"].items():
                self.assertEqual(before[name], expected)
            for n in (56, 64, 96, 108, 512):
                p = out / f"focus-timer-{n}.png"
                if n == 64:
                    self.assertLessEqual(p.stat().st_size, 65536)
                with Image.open(p) as image:
                    self.assertEqual(image.size, (n, n))
                    self.assertEqual(image.mode, "RGBA")
                    for xy in ((0, 0), (n-1, 0), (0, n-1), (n-1, n-1)):
                        self.assertEqual(image.getpixel(xy)[3], 0)
                    self.assertEqual(image.getpixel((n//2, 0)), (32, 35, 38, 255))


if __name__ == "__main__":
    unittest.main()
