"""Render each palette with Noctalia and validate includes using Umbriel."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / "modules/home/theme"
TEMPLATE = THEMES / "umbriel-borders.toml"
PALETTES = (
    "Nord-PC", "DarkCrimson", "ForestHarmony", "MagicalNightSky",
    "BlueLagoon", "SunnyBeachDay", "MonochromeChic",
)
PALETTES += tuple(name + "-Alt" for name in PALETTES)


@unittest.skipUnless(shutil.which("noctalia") and shutil.which("umbriel"),
                     "Noctalia and Umbriel are required for native validation")
class WindowBorderThemeTests(unittest.TestCase):
    def validate(self, path):
        result = subprocess.run(
            ["umbriel", "config", "validate", "-c", str(path)],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_each_palette_changes_only_focused_border(self):
        with tempfile.TemporaryDirectory(prefix="window-border-theme-") as tmp:
            root = Path(tmp)
            border = root / "noctalia-borders.toml"
            config = root / "config.toml"
            config.write_text(
                '[include.optional]\nfiles = ["noctalia-borders.toml"]\n'
                '[layout]\ngap = 6\n'
            )
            for name in PALETTES:
                with self.subTest(palette=name):
                    source = THEMES / f"{name}.json"
                    result = subprocess.run(
                        [
                            "noctalia", "theme", "--theme-json", str(source),
                            "--dark", "--render", f"{TEMPLATE}:{border}",
                            "-o", str(root / "tokens.json"),
                        ],
                        capture_output=True, text=True, timeout=20,
                    )
                    self.assertEqual(
                        result.returncode, 0, result.stdout + result.stderr
                    )
                    expected = json.loads(source.read_text())["dark"]["primary"]
                    if name == "DarkCrimson-Alt":
                        self.assertEqual(expected, "#A34862")  # Paleta intacta.
                        expected = "#720926"  # Somente a borda usa o bordo original.
                    rendered = tomllib.loads(border.read_text())
                    self.assertEqual(
                        rendered,
                        {"colors": {"border": {"focused": expected.lower() + "FF"}}},
                    )
                    self.validate(config)

    def test_missing_optional_theme_is_valid(self):
        with tempfile.TemporaryDirectory(prefix="window-border-missing-") as tmp:
            config = Path(tmp) / "config.toml"
            config.write_text(
                '[include.optional]\nfiles = ["not-generated-yet.toml"]\n'
                '[layout]\ngap = 6\n'
            )
            self.validate(config)


if __name__ == "__main__":
    unittest.main()
