"""Exercise the real Fish hook in an isolated pseudo-terminal, without GUI apps."""

import errno
import os
from pathlib import Path
import pty
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "modules/home/fastfetch-on-kitty.fish"
MARKER = "__FASTFETCH_TEST__"
PRELUDE = f"function fastfetch; echo {MARKER}; end; "
SOURCE = 'source "$TEST_KITTY_HOOK"; '


class KittyFastfetchTests(unittest.TestCase):
    def run_hook(self, script=SOURCE, *, interactive=True, tty=True, **changes):
        env = os.environ.copy()
        for name in (
            "KITTY_PID", "KITTY_WINDOW_ID", "SSH_CONNECTION", "SSH_TTY",
            "__pc_fastfetch_kitty_window",
        ):
            env.pop(name, None)
        env.update(
            TERM="xterm-kitty", KITTY_PID="123", KITTY_WINDOW_ID="1",
            TEST_KITTY_HOOK=str(HOOK),
        )
        for name, value in changes.items():
            if value is None:
                env.pop(name, None)
            else:
                env[name] = value
        command = [shutil.which("fish"), "--no-config"]
        if interactive:
            command.append("--interactive")
        command += ["--command", PRELUDE + script + "true"]
        if not tty:
            result = subprocess.run(
                command, env=env, stdin=subprocess.DEVNULL,
                capture_output=True, timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.decode(errors="replace")
        master, slave = pty.openpty()
        try:
            result = subprocess.run(
                command, env=env, stdin=subprocess.DEVNULL,
                stdout=slave, stderr=slave, timeout=10,
            )
            os.close(slave)
            slave = None
            chunks = []
            while True:
                try:
                    data = os.read(master, 65536)
                except OSError as error:
                    if error.errno == errno.EIO:
                        break
                    raise
                if not data:
                    break
                chunks.append(data)
            output = b"".join(chunks).decode(errors="replace")
            self.assertEqual(result.returncode, 0, output)
            return output
        finally:
            if slave is not None:
                os.close(slave)
            os.close(master)

    def test_first_kitty_window_runs_once(self):
        self.assertEqual(self.run_hook().count(MARKER), 1)

    def test_sourcing_twice_does_not_repeat(self):
        self.assertEqual(self.run_hook(SOURCE * 2).count(MARKER), 1)

    def test_nested_fish_does_not_repeat(self):
        script = SOURCE + (
            f"fish --no-config --interactive --command "
            f"'function fastfetch; echo {MARKER}; end; "
            'source "$TEST_KITTY_HOOK"; true\'; '
        )
        self.assertEqual(self.run_hook(script).count(MARKER), 1)

    def test_new_window_gets_its_own_fetch(self):
        script = SOURCE + "set -gx KITTY_WINDOW_ID 2; " + SOURCE
        self.assertEqual(self.run_hook(script).count(MARKER), 2)

    def test_new_kitty_process_with_same_window_number_runs(self):
        self.assertEqual(
            self.run_hook(__pc_fastfetch_kitty_window="999:1").count(MARKER), 1
        )

    def test_other_terminal_does_not_run(self):
        self.assertNotIn(MARKER, self.run_hook(KITTY_PID=None, KITTY_WINDOW_ID=None))

    def test_ssh_does_not_run(self):
        self.assertNotIn(MARKER, self.run_hook(SSH_CONNECTION="test"))
        self.assertNotIn(MARKER, self.run_hook(SSH_TTY="/dev/pts/99"))

    def test_noninteractive_shell_does_not_run(self):
        self.assertNotIn(MARKER, self.run_hook(interactive=False))

    def test_redirected_output_does_not_run(self):
        self.assertNotIn(MARKER, self.run_hook(tty=False))


if __name__ == "__main__":
    unittest.main()
