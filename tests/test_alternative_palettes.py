"""Validate alternative palettes without changing the active desktop theme."""

import colorsys
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / "modules/home/theme"
NAMES = (
    "Nord-PC", "DarkCrimson", "ForestHarmony", "MagicalNightSky",
    "BlueLagoon", "SunnyBeachDay", "MonochromeChic",
)


def rgb(color):
    return tuple(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))


def luminance(color):
    return sum(
        (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) * w
        for x, w in zip(rgb(color), (.2126, .7152, .0722))
    )


def contrast(a, b):
    low, high = sorted((luminance(a), luminance(b)))
    return (high + .05) / (low + .05)


class AlternativePaletteTests(unittest.TestCase):
    def test_existing_favorite_lists_use_alternatives_without_duplicates(self):
        modules = {
            "nord": ("Nord-PC", "nord", 31),
            "dark-crimson": ("DarkCrimson", "dark", 55),
            "floresta": ("ForestHarmony", "floresta", 38),
            "lilas": ("MagicalNightSky", "lilas", 25),
            "oceano": ("BlueLagoon", "oceano", 74),
            "por-do-sol": ("SunnyBeachDay", "por-do-sol", 38),
            "outros": ("MonochromeChic", "outros", 19),
        }
        total = 0
        for module, (palette, listing, count) in modules.items():
            source = (THEMES / f"{module}.nix").read_text()
            self.assertEqual(re.findall(r'custom_palette\s*=\s*"([^"]+)"', source),
                             [palette + "-Alt"])
            self.assertIn(f"./{palette}.json", source)
            names = json.loads((THEMES / f"{listing}-wallpapers.json").read_text())
            self.assertEqual(len(names), count)
            self.assertEqual(len(set(names)), count)
            total += len(names)
        self.assertEqual(total, 280)

    def test_all_seven_are_separate_dark_palettes_with_the_same_schema(self):
        backgrounds, containers = set(), set()
        for name in NAMES:
            original = json.loads((THEMES / f"{name}.json").read_text())
            alternate = json.loads((THEMES / f"{name}-Alt.json").read_text())
            self.assertEqual(alternate["version"], 2)
            self.assertIn("alternativa", alternate["base"])
            self.assertNotIn("light", alternate)
            self.assertEqual(set(original["dark"]), set(alternate["dark"]))
            for data in (original["dark"], alternate["dark"]):
                self.assertNotIn(data["surface"], backgrounds)
                self.assertNotIn(data["surface_container"], containers)
                backgrounds.add(data["surface"])
                containers.add(data["surface_container"])
            for key in ("normal", "bright"):
                self.assertEqual(set(original["dark"]["terminal"][key]),
                                 set(alternate["dark"]["terminal"][key]))

    def test_all_text_pairs_and_terminal_colors_are_readable(self):
        for name in NAMES:
            with self.subTest(palette=name):
                data = json.loads((THEMES / f"{name}-Alt.json").read_text())["dark"]
                for fg, bg in (
                    ("on_primary", "primary"), ("on_secondary", "secondary"),
                    ("on_tertiary", "tertiary"), ("on_error", "error"),
                    ("on_surface", "surface"), ("on_surface", "surface_container"),
                    ("on_surface_variant", "surface_container"), ("on_hover", "hover"),
                ):
                    self.assertGreaterEqual(contrast(data[fg], data[bg]), 4.5,
                                            (name, fg, bg))
                self.assertGreaterEqual(contrast(data["on_surface"], data["surface"]), 7)
                self.assertGreaterEqual(contrast(data["primary"], data["surface"]), 3)
                terminal = data["terminal"]
                self.assertGreaterEqual(contrast(terminal["foreground"], terminal["background"]), 7)
                self.assertGreaterEqual(contrast(terminal["cursor_text"], terminal["cursor"]), 4.5)
                self.assertGreaterEqual(contrast(terminal["selection_fg"], terminal["selection_bg"]), 4.5)
                for role in ("red", "green", "yellow", "blue", "magenta", "cyan", "white"):
                    self.assertGreaterEqual(contrast(terminal["normal"][role], terminal["background"]), 4.5)
                for value in data.values():
                    if isinstance(value, str):
                        self.assertRegex(value, r"^#[0-9A-F]{6}$")

    def test_alternatives_keep_the_original_color_families(self):
        for name in NAMES:
            with self.subTest(palette=name):
                original = json.loads((THEMES / f"{name}.json").read_text())["dark"]
                alternate = json.loads((THEMES / f"{name}-Alt.json").read_text())["dark"]
                a, b = (colorsys.rgb_to_hls(*rgb(d["primary"]))[0]
                        for d in (original, alternate))
                hue_distance = min(abs(a - b), 1 - abs(a - b))
                self.assertLess(hue_distance, .10, (name, "familia do destaque"))
                self.assertLess(luminance(alternate["surface"]), .06)
                self.assertTrue(all(
                    abs(a - b) < .18
                    for a, b in zip(rgb(original["surface"]), rgb(alternate["surface"]))
                ), (name, "fundo distante do perfil original"))

    def test_module_only_registers_palettes_and_does_not_select_or_reassign(self):
        module = (THEMES / "alternatives.nix").read_text()
        for name in NAMES:
            self.assertIn(f'"{name}-Alt"', module)
        self.assertIn("xdg.configFile", module)
        self.assertNotIn("programs.noctalia.settings", module)
        self.assertNotIn("wallpaper.favorite", module)
        self.assertNotIn("home.activation", module)
        self.assertIn("./theme/alternatives.nix",
                      (THEMES.parent / "default.nix").read_text())


if __name__ == "__main__":
    unittest.main()
