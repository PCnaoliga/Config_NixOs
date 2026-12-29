"""Test the real Fish profile selector with fake commands, without GUI changes."""

import errno
import os
from pathlib import Path
import pty
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BODY = ROOT / "modules/home/fastfetch-profile.fish"
PROFILES = {
    "custom MonochromeChic": "Finn_outros.jpeg",
    "custom BlueLagoon": "Linux_oceam",
    "custom SunnyBeachDay": "Okarum_sol",
    "custom ForestHarmony": "OTGW_florest",
    "custom Nord-PC": "Pinguin_nord.jpeg",
    "custom MagicalNightSky": "Punpun Onodera_lilas.jpeg",
    "custom DarkCrimson": "Snoopy_dark.jpeg",
    "builtin Nord": "Pinguin_nord.jpeg",
}
PROFILES.update({
    key + "-Alt": image for key, image in list(PROFILES.items())
    if key.startswith("custom ")
})


class FastfetchProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="fastfetch-profiles-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.home = self.root / "home with spaces"
        self.images = self.home / "Imagens/fotosTerminal"
        self.images.mkdir(parents=True)
        for name in set(PROFILES.values()):
            (self.images / name).write_bytes(b"test image placeholder")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        (self.bin / "timeout").symlink_to(shutil.which("timeout"))
        self.capture = self.root / "arguments"
        self.queries = self.root / "queries"
        self.write_command(
            "fastfetch",
            'printf "%s\\0" "$@" > "$TEST_CAPTURE"\n'
            'exit "${TEST_FASTFETCH_STATUS:-0}"\n',
        )
        self.write_command(
            "noctalia",
            'printf "query\\n" >> "$TEST_QUERIES"\n'
            'printf "%s\\n" "${TEST_SCHEME-custom ForestHarmony}"\n'
            'exit "${TEST_NOCTALIA_STATUS:-0}"\n',
        )

    def write_command(self, name, text):
        path = self.bin / name
        path.write_text(f"#!{shutil.which('sh')}\n{text}")
        path.chmod(0o755)

    def run_selector(self, scheme="custom ForestHarmony", *, arguments="",
                     interactive=True, tty=True, **changes):
        env = os.environ.copy()
        for key in ("KITTY_PID", "KITTY_WINDOW_ID", "SSH_CONNECTION", "SSH_TTY"):
            env.pop(key, None)
        env.update(
            HOME=str(self.home),
            XDG_CONFIG_HOME=str(self.home / ".config"),
            TERM="xterm-kitty",
            KITTY_PID="123",
            KITTY_WINDOW_ID="1",
            TEST_SCHEME=scheme,
            TEST_CAPTURE=str(self.capture),
            TEST_QUERIES=str(self.queries),
            PATH=str(self.bin),
        )
        for key, value in changes.items():
            if value is None:
                env.pop(key, None)
            else:
                env[key] = value
        script = f"function fastfetch\n{BODY.read_text()}\nend\nfastfetch {arguments}"
        command = [shutil.which("fish"), "--no-config"]
        if interactive:
            command.append("--interactive")
        command += ["--command", script]
        if tty:
            master, slave = pty.openpty()
            try:
                result = subprocess.run(
                    command, env=env, stdin=subprocess.DEVNULL,
                    stdout=slave, stderr=slave, timeout=10,
                )
                os.close(slave)
                slave = None
                output = bytearray()
                while True:
                    try:
                        data = os.read(master, 65536)
                    except OSError as error:
                        if error.errno == errno.EIO:
                            break
                        raise
                    if not data:
                        break
                    output.extend(data)
                self.assertNotIn("Unknown command", output.decode(errors="replace"))
            finally:
                if slave is not None:
                    os.close(slave)
                os.close(master)
        else:
            result = subprocess.run(
                command, env=env, stdin=subprocess.DEVNULL,
                capture_output=True, timeout=10,
            )
        args = self.capture.read_bytes().split(b"\0")
        if args and args[-1] == b"":
            args.pop()
        # POSIX printf emits one empty field when called with no arguments.
        if args == [b""]:
            args = []
        return result.returncode, [arg.decode() for arg in args]

    def assert_fallback(self, **changes):
        status, args = self.run_selector(**changes)
        self.assertEqual(status, 0)
        self.assertEqual(args, [])

    def test_each_palette_selects_its_image(self):
        for scheme, filename in PROFILES.items():
            with self.subTest(scheme=scheme):
                status, args = self.run_selector(scheme)
                self.assertEqual(status, 0)
                self.assertEqual(
                    args, ["--logo-type", "kitty", "--logo", str(self.images / filename)]
                )

    def test_missing_image_falls_back(self):
        (self.images / "OTGW_florest").unlink()
        self.assert_fallback()

    def test_unknown_palette_falls_back(self):
        self.assert_fallback(scheme="builtin Dracula")

    def test_failed_noctalia_falls_back(self):
        self.assert_fallback(TEST_NOCTALIA_STATUS="1")

    def test_empty_or_multiline_response_falls_back(self):
        self.assert_fallback(scheme="")
        self.assert_fallback(scheme="custom ForestHarmony\nunexpected line")

    def test_missing_noctalia_falls_back(self):
        (self.bin / "noctalia").unlink()
        self.assert_fallback()

    def test_explicit_options_bypass_automatic_selection(self):
        cases = {
            '--logo "my logo.png"': ["--logo", "my logo.png"],
            "--logo=none": ["--logo=none"],
            "--logo-type builtin": ["--logo-type", "builtin"],
            '-c "custom config.jsonc"': ["-c", "custom config.jsonc"],
            "--config=custom.jsonc": ["--config=custom.jsonc"],
            "--format json": ["--format", "json"],
            "--help": ["--help"],
            "--version": ["--version"],
            "--list-logos": ["--list-logos"],
        }
        for command, expected in cases.items():
            with self.subTest(command=command):
                status, args = self.run_selector(arguments=command)
                self.assertEqual(status, 0)
                self.assertEqual(args, expected)
                self.assertFalse(self.queries.exists())

    def test_other_options_are_forwarded(self):
        status, args = self.run_selector(arguments="--logo-width 20")
        self.assertEqual(status, 0)
        self.assertEqual(args[-2:], ["--logo-width", "20"])
        self.assertIn(str(self.images / "OTGW_florest"), args)

    def test_other_terminal_does_not_query_noctalia(self):
        self.assert_fallback(KITTY_PID=None, KITTY_WINDOW_ID=None)
        self.assertFalse(self.queries.exists())

    def test_ssh_does_not_query_noctalia(self):
        self.assert_fallback(SSH_CONNECTION="test")
        self.assert_fallback(SSH_TTY="/dev/pts/99")
        self.assertFalse(self.queries.exists())

    def test_noninteractive_and_redirected_output_bypass_selection(self):
        self.assert_fallback(interactive=False)
        self.assert_fallback(tty=False)
        self.assertFalse(self.queries.exists())

    def test_fastfetch_exit_status_is_preserved(self):
        status, _ = self.run_selector(TEST_FASTFETCH_STATUS="7")
        self.assertEqual(status, 7)
        status, _ = self.run_selector(tty=False, TEST_FASTFETCH_STATUS="9")
        self.assertEqual(status, 9)


if __name__ == "__main__":
    unittest.main()
