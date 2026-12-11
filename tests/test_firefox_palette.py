"""Check Firefox integration without starting or altering a real browser."""

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import re


ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / "modules/home/theme"
STYLES = THEMES / "firefox"
SPEC = importlib.util.spec_from_file_location(
    "firefox_styles", THEMES / "install-firefox-styles.py"
)
INSTALLER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INSTALLER)
PALETTES = (
    "Nord-PC", "DarkCrimson", "ForestHarmony", "MagicalNightSky",
    "BlueLagoon", "SunnyBeachDay", "MonochromeChic",
)
ORIGINAL_PALETTES = PALETTES
PALETTES += tuple(name + "-Alt" for name in ORIGINAL_PALETTES)


def rgb(value):
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


def mix(a, b, amount):
    return tuple(x * (1 - amount) + y * amount for x, y in zip(a, b))


def contrast(a, b):
    def lum(c):
        return sum(
            (x / 12.92 if x <= 0.04045 else ((x + .055) / 1.055) ** 2.4) * w
            for x, w in zip(c, (.2126, .7152, .0722))
        )
    low, high = sorted((lum(a), lum(b)))
    return (high + .05) / (low + .05)


class FirefoxPaletteTests(unittest.TestCase):
    def test_text_contrast_for_all_palettes(self):
        for name in PALETTES:
            with self.subTest(palette=name):
                p = json.loads((THEMES / f"{name}.json").read_text())["dark"]
                bg = mix(rgb(p["surface_container"]), (0, 0, 0), .15)
                primary, text = rgb(p["primary"]), rgb(p["on_surface"])
                # Content uses on_surface. Chrome's Pywalfox textFocus is white.
                for foreground in (text, (1, 1, 1)):
                    accent = mix(primary, foreground, .35)
                    panel = mix(bg, primary, .08)
                    backgrounds = (
                        bg, panel, mix(panel, primary, .12),
                        mix(panel, accent, .22), mix(bg, primary, .23),
                        mix(bg, primary, .12), mix(bg, primary, .30),
                        mix(bg, accent, .20),
                    )
                    for background in backgrounds:
                        self.assertGreaterEqual(
                            contrast(foreground, background), 4.5,
                            (name, foreground, background),
                        )

    def test_css_is_scoped_and_uses_live_theme_variables(self):
        chrome = (STYLES / "pc-paleta-chrome.css").read_text()
        content = (STYLES / "pc-paleta-content.css").read_text()
        self.assertIn('url("chrome://browser/content/browser.xhtml")', chrome)
        self.assertIn("--toolbarbutton-icon-fill", chrome)
        self.assertIn('url("about:home"), url("about:newtab")', content)
        self.assertIn("--lwt-sidebar-highlight-background-color", content)
        self.assertIn("--newtab-background-color", content)
        for css in (chrome, content):
            self.assertTrue(css.startswith(INSTALLER.HEADER))
            self.assertEqual(css.count("{"), css.count("}"))
            self.assertNotIn("url-prefix", css)
            self.assertNotIn("display: none", css)

    def test_installer_preserves_personal_css_prefs_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile = root / "profile"
            (profile / "chrome").mkdir(parents=True)
            (profile / "prefs.js").write_text("// Existing prefs\n")
            original = '@charset "UTF-8";\n@namespace url("test");\n/* personal CSS */\n'
            (profile / "chrome/userChrome.css").write_text(original)
            (profile / "user.js").write_text('user_pref("personal.option", 42);\n')
            self.assertTrue(INSTALLER.install(profile, STYLES, root / "backups"))
            css = (profile / "chrome/userChrome.css").read_text()
            self.assertTrue(css.startswith('@charset "UTF-8";'))
            self.assertLess(css.index("@import"), css.index("@namespace"))
            self.assertIn("/* personal CSS */", css)
            prefs = (profile / "user.js").read_text()
            self.assertIn('user_pref("personal.option", 42);', prefs)
            self.assertIn("stylesheets", prefs)
            self.assertFalse(INSTALLER.install(profile, STYLES, root / "backups"))
            self.assertEqual(len(list((root / "backups").iterdir())), 1)
            self.assertEqual((profile / "prefs.js").read_text(), "// Existing prefs\n")

    def test_no_profile_is_created_and_foreign_css_is_protected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile = root / "profile"
            self.assertFalse(INSTALLER.install(profile, STYLES, root / "backups"))
            self.assertFalse(profile.exists())
            (profile / "chrome").mkdir(parents=True)
            (profile / "prefs.js").write_text("// prefs")
            owned = profile / "chrome/pc-paleta-chrome.css"
            owned.write_text("/* User CSS, not ours. */")
            with self.assertRaises(ValueError):
                INSTALLER.install(profile, STYLES, root / "backups")
            self.assertEqual(owned.read_text(), "/* User CSS, not ours. */")
            self.assertFalse((profile / "user.js").exists())
            owned.unlink()
            (profile / "user.js").symlink_to(profile / "prefs.js")
            with self.assertRaises(ValueError):
                INSTALLER.install(profile, STYLES, root / "backups")
            self.assertFalse(owned.exists())

    def test_managed_blocks_do_not_duplicate(self):
        css = INSTALLER.import_css("/* existing */", "pc-paleta-chrome.css")
        self.assertEqual(
            INSTALLER.import_css(css, "pc-paleta-chrome.css"), css
        )
        prefs = INSTALLER.preferences("user_pref(\"a\", 1);")
        self.assertEqual(INSTALLER.preferences(prefs), prefs)
        with self.assertRaises(ValueError):
            INSTALLER.preferences(INSTALLER.PREF_START)

    def test_each_photo_matches_the_native_newtab_background(self):
        css = (STYLES / "pc-paleta-photos.css").read_text()
        mapping = dict(zip(ORIGINAL_PALETTES, INSTALLER.PHOTO_FILES))
        mapping.update({name + "-Alt": image for name, image in list(mapping.items())})
        for palette, filename in mapping.items():
            data = json.loads((THEMES / f"{palette}.json").read_text())["dark"]
            color = data["surface_container"]
            channels = ", ".join(str(int(color[i:i + 2], 16)) for i in (1, 3, 5))
            selector = f':root[style*="--newtab-background-color: rgb({channels})"]'
            match = re.search(re.escape(selector) + r"\s*\{([^}]+)\}", css)
            self.assertIsNotNone(match, palette)
            self.assertIn(f'url("pc-fotos/{filename}")', match.group(1))
        self.assertIn('url("about:home"), url("about:newtab")', css)
        self.assertEqual(css.count("--pc-photo:"), 14)
        self.assertNotIn("/nix/store", css)

    def test_photo_rendering_is_included_in_the_boot_configuration(self):
        # Uma geracao anterior pode reinstalar um CSS que so desenha gradientes.
        content = (STYLES / "pc-paleta-content.css").read_text()
        background = content.split("background-image:", 1)[1].split("!important", 1)[0]
        self.assertIn("var(--pc-photo, none)", background)
        self.assertIn("var(--pc-photo-shade, transparent)", background)
        module = (THEMES / "firefox-palette.nix").read_text()
        self.assertIn("home.activation.pcFirefoxStyles", module)
        self.assertIn("--images ", module)
        self.assertIn("/Imagens/fotosFireFox", module)

    def test_photo_installation_links_originals_and_keeps_both_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile, images = root / "profile", root / "my photos"
            profile.mkdir()
            images.mkdir()
            (profile / "prefs.js").write_text("// prefs\n")
            for name in INSTALLER.PHOTO_FILES:
                (images / name).write_bytes(b"photo original " + name.encode())
            before = {p.name: p.read_bytes() for p in images.iterdir()}
            self.assertTrue(INSTALLER.install(profile, STYLES, root / "backups", images))
            link = profile / "chrome/pc-fotos"
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), images)
            imports = (profile / "chrome/userContent.css").read_text()
            for name in ("pc-paleta-content.css", "pc-paleta-photos.css"):
                self.assertEqual(imports.count(f'@import url("{name}");'), 1)
            self.assertFalse(INSTALLER.install(profile, STYLES, root / "backups", images))
            self.assertEqual(before, {p.name: p.read_bytes() for p in images.iterdir()})

    def test_missing_photo_and_foreign_link_do_not_change_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile, images = root / "profile", root / "images"
            (profile / "chrome").mkdir(parents=True)
            images.mkdir()
            (profile / "prefs.js").write_text("// prefs\n")
            with self.assertRaises(ValueError):
                INSTALLER.install(profile, STYLES, root / "backups", images)
            self.assertFalse((profile / "user.js").exists())
            for name in INSTALLER.PHOTO_FILES:
                (images / name).write_bytes(b"original")
            link = profile / "chrome/pc-fotos"
            link.symlink_to(root / "another-directory")
            with self.assertRaises(ValueError):
                INSTALLER.install(profile, STYLES, root / "backups", images)
            self.assertEqual(link.readlink(), root / "another-directory")
            self.assertFalse((profile / "user.js").exists())

    @unittest.skipUnless(shutil.which("noctalia"), "Noctalia CLI is required")
    def test_native_template_pipeline_all_palettes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in PALETTES:
                with self.subTest(palette=name):
                    out = Path(tmp) / f"{name}.json"
                    result = subprocess.run([
                        "noctalia", "theme", "--theme-json",
                        str(THEMES / f"{name}.json"), "--dark", "--render",
                        f"{STYLES / 'pywalfox.json'}:{out}",
                        "-o", str(Path(tmp) / "palette.json"),
                    ], capture_output=True, text=True, timeout=20)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    data = json.loads(out.read_text())
                    self.assertEqual(len(data["colors"]), 16)
                    for color in data["colors"].values():
                        self.assertRegex(color, r"^#[0-9a-fA-F]{6}$")
                    expected = json.loads((THEMES / f"{name}.json").read_text())["dark"]
                    self.assertEqual(data["colors"]["color0"].lower(),
                                     expected["surface_container"].lower())
                    self.assertEqual(data["colors"]["color10"].lower(),
                                     expected["primary"].lower())


if __name__ == "__main__":
    unittest.main()
