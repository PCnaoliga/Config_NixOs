"""Validate the custom Obsidian snippet without launching or editing a vault."""

import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / "modules/home/theme"
SPEC = importlib.util.spec_from_file_location(
    "obsidian_renderer", THEMES / "render-obsidian-css.py"
)
RENDERER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RENDERER)
PALETTES = (
    "Nord-PC", "DarkCrimson", "ForestHarmony", "MagicalNightSky",
    "BlueLagoon", "SunnyBeachDay", "MonochromeChic",
)
PALETTES += tuple(name + "-Alt" for name in PALETTES)


def payload(name):
    mode = json.loads((THEMES / f"{name}.json").read_text())["dark"]
    result = {"version": 1}
    for key in ("surface", "surface_container", "on_surface",
                "primary", "secondary", "error"):
        result[key] = mode[key]
    for key in ("red", "green", "yellow", "blue", "purple", "cyan"):
        result[key] = mode["terminal"]["normal"]["magenta" if key == "purple" else key]
    return result


class ObsidianColorTests(unittest.TestCase):
    def test_all_seven_profiles_are_readable(self):
        for name in PALETTES:
            with self.subTest(palette=name):
                data = payload(name)
                colors = RENDERER.build_colors(data)
                self.assertEqual(colors["accent"], data["primary"].upper())
                for background in ("bg", "sidebar", "panel", "raised", "tag", "active"):
                    self.assertGreaterEqual(
                        RENDERER.contrast(colors["foreground"], colors[background]), 7
                    )
                    for foreground in ("muted", "link", "link_hover", "secondary",
                                       "error", "red", "green", "yellow",
                                       "blue", "purple", "cyan"):
                        self.assertGreaterEqual(
                            RENDERER.contrast(colors[foreground], colors[background]),
                            4.5, (name, foreground, background),
                        )
                for background in ("selection", "highlight"):
                    self.assertGreaterEqual(
                        RENDERER.contrast(colors["foreground"], colors[background]), 4.5
                    )
                for background in ("accent", "accent_hover"):
                    self.assertGreaterEqual(
                        RENDERER.contrast(colors["on_accent"], colors[background]), 4.5
                    )

    def test_snippet_contains_only_scoped_color_variables(self):
        for name in PALETTES:
            with self.subTest(palette=name):
                css = RENDERER.render(payload(name))
                self.assertTrue(css.startswith(RENDERER.HEADER))
                self.assertEqual(css.count("{"), 1)
                self.assertEqual(css.count("}"), 1)
                self.assertIn("body.theme-dark {", css)
                self.assertNotIn("{{", css)
                declarations = css.split("{", 1)[1].split("}", 1)[0].strip().splitlines()
                for line in declarations:
                    self.assertRegex(
                        line.strip(),
                        r"^--[a-z0-9_-]+: (#[0-9A-F]{6}|[0-9., %]+)( !important)?;$",
                    )
                self.assertNotRegex(
                    css, r"--(?:font|line-height|file-line-width|size|radius|spacing)"
                )
                self.assertIn("--h1-color:", css)
                self.assertIn("--dark0:", css)  # Another Nord compatibility.
                self.assertIn("--frost1:", css)

    def test_dark_minimal_keeps_burgundy_without_dark_links(self):
        colors = RENDERER.build_colors(payload("DarkCrimson"))
        self.assertEqual(colors["accent"], "#720926")
        self.assertNotEqual(colors["link"], colors["accent"])
        self.assertGreaterEqual(
            RENDERER.contrast(colors["link"], colors["bg"]), 4.5
        )

    def test_invalid_input_is_rejected(self):
        data = payload("Nord-PC")
        for invalid in ({}, {**data, "version": 99},
                        {**data, "primary": "red; color: white"},
                        {**data, "surface": None}):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    RENDERER.render(invalid)

    def test_generated_file_is_idempotent_and_keeps_permissions(self):
        with tempfile.TemporaryDirectory(prefix="obsidian-css-") as tmp:
            path = Path(tmp) / "snippets/pc-paletas.css"
            css = RENDERER.render(payload("Nord-PC"))
            self.assertTrue(RENDERER.write_css(path, css))
            stamp = path.stat().st_mtime_ns
            self.assertFalse(RENDERER.write_css(path, css))
            self.assertEqual(path.stat().st_mtime_ns, stamp)
            path.chmod(0o600)
            self.assertTrue(
                RENDERER.write_css(path, RENDERER.render(payload("BlueLagoon")))
            )
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_foreign_file_and_symlink_are_not_overwritten(self):
        with tempfile.TemporaryDirectory(prefix="obsidian-css-protect-") as tmp:
            path = Path(tmp) / "custom.css"
            original = "/* User work */ body { color: red; }\n"
            path.write_text(original)
            with self.assertRaises(ValueError):
                RENDERER.write_css(path, RENDERER.render(payload("Nord-PC")))
            self.assertEqual(path.read_text(), original)
            link = Path(tmp) / "pc-paletas.css"
            link.symlink_to(path)
            with self.assertRaises(ValueError):
                RENDERER.write_css(link, RENDERER.render(payload("Nord-PC")))
            self.assertEqual(path.read_text(), original)

    @unittest.skipUnless(shutil.which("noctalia"), "Noctalia CLI is required")
    def test_native_template_pipeline_for_all_profiles(self):
        with tempfile.TemporaryDirectory(prefix="obsidian-native-colors-") as tmp:
            root = Path(tmp)
            for name in PALETTES:
                with self.subTest(palette=name):
                    output = root / f"{name}.json"
                    result = subprocess.run(
                        [
                            "noctalia", "theme", "--theme-json",
                            str(THEMES / f"{name}.json"), "--dark",
                            "--render", f"{THEMES / 'obsidian-colors.json'}:{output}",
                            "-o", str(root / "tokens.json"),
                        ],
                        capture_output=True, text=True, timeout=20,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    native = json.loads(output.read_text())
                    expected = payload(name)
                    self.assertEqual(native["version"], 1)
                    for key in RENDERER.ROLES:
                        self.assertEqual(native[key].lower(), expected[key].lower())
                    self.assertTrue(RENDERER.render(native).startswith(RENDERER.HEADER))


if __name__ == "__main__":
    unittest.main()
