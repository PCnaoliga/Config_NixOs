"""Testes isolados: nao alteram rede, monitores ou firewall do host."""

import contextlib
import configparser
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch


SOURCE = Path(os.environ.get("TABLET_MONITOR_SOURCE", Path(__file__).with_name("tablet_monitor.py")))
SPEC = importlib.util.spec_from_file_location("tablet_monitor", SOURCE)
tm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tm)

CONFIG = {
    "resolution": "1280x800", "refreshRate": 60, "maxFps": 30,
    "port": 5900, "position": "right", "primaryOutput": "eDP-1",
    "outputName": "tablet", "remoteInput": False, "renderCursor": True,
    "disableResizing": True, "authenticationConfig": None, "interfaceName": "tablet0",
    "usbVendor": "1782", "usbProduct": "5d20",
    "profileUuid": "11d12ed0-4670-4b7e-b17b-906e443c46e8",
}
PRIMARY = {
    "name": "eDP-1", "enabled": True, "scale": 1,
    "position": {"x": 0, "y": 0}, "transform": "normal",
    "modes": [{"width": 1920, "height": 1080, "current": True}],
}
NETWORK = {
    "name": "tablet0", "driver": "rndis_host", "device": "/sys/usb/3-3:1.0",
    "usb": "/sys/usb/3-3", "ip": "192.168.177.187",
}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.root.chmod(0o700)
        self.config_path = self.root / "config.json"
        self.config_path.write_text(json.dumps(CONFIG))
        self.env = patch.dict(os.environ, {"XDG_RUNTIME_DIR": str(self.root)})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.tool = tm.TabletMonitor(self.config_path)


class DetectionTests(Base):
    @unittest.skipUnless(os.environ.get("TABLET_MONITOR_NETWORK_PROFILE"), "perfil gerado disponivel no build Nix")
    def test_real_networkmanager_accepts_generated_profile_and_priority(self):
        profile = Path(os.environ["TABLET_MONITOR_NETWORK_PROFILE"]).read_text()
        normalized = subprocess.run(
            [os.environ["TABLET_MONITOR_NMCLI"], "--offline", "connection", "modify",
             "connection.id", "tablet-monitor"],
            input=profile, text=True, capture_output=True, check=True,
        )
        parsed = configparser.ConfigParser(interpolation=None)
        parsed.read_string(normalized.stdout)
        original = configparser.ConfigParser(interpolation=None)
        original.read_string(profile)
        self.assertEqual(parsed["connection"]["autoconnect-priority"], "999")
        self.assertEqual(parsed["connection"]["interface-name"], original["connection"]["interface-name"])
        self.assertEqual(parsed["ipv4"]["method"], "auto")
        for key in ("never-default", "ignore-auto-dns", "ignore-auto-routes"):
            self.assertEqual(parsed["ipv4"][key], "true")
        self.assertEqual(parsed["ipv6"]["method"], "disabled")
        self.assertEqual(parsed["ipv6"]["never-default"], "true")

    def test_usb_network_follows_parent_not_name(self):
        usb = self.root / "usb" / "3-7"
        usb.mkdir(parents=True)
        (usb / "idVendor").write_text("1782\n")
        (usb / "idProduct").write_text("5d20\n")
        device = usb / "3-7:1.0"
        device.mkdir()
        driver = self.root / "drivers" / "rndis_host"
        driver.mkdir(parents=True)
        (device / "driver").symlink_to(driver)
        interface = self.root / "net" / "enp999u7"
        interface.mkdir(parents=True)
        (interface / "device").symlink_to(device)
        found = tm.usb_interfaces(self.root / "net", "1782", "5d20")
        self.assertEqual(found[0]["name"], "enp999u7")
        self.assertEqual(found[0]["driver"], "rndis_host")
        self.assertEqual(tm.usb_interfaces(self.root / "net", "1782", "4001"), [])

    def test_mtp_distinguished_from_rndis(self):
        usb = self.root / "devices"
        device = usb / "3-3"
        device.mkdir(parents=True)
        (device / "idVendor").write_text("1782")
        (device / "idProduct").write_text("4001")
        self.assertEqual(tm.usb_devices(usb, "1782"), [("3-3", "4001")])

    def test_ipv4_dynamic(self):
        for address in ("192.168.33.166", "192.168.177.187"):
            data = [{"addr_info": [{"family": "inet", "scope": "global", "local": address}]}]
            self.assertEqual(tm.ipv4_address(data), address)

    def test_missing_or_multiple_ip_rejected(self):
        for addresses in ([], [{"addr_info": [
            {"family": "inet", "scope": "global", "local": ip}
            for ip in ("192.168.1.2", "192.168.2.3")
        ]}]):
            with self.assertRaises(tm.MonitorError):
                tm.ipv4_address(addresses)

    def test_link_local_rejected(self):
        with self.assertRaises(tm.MonitorError):
            tm.ipv4_address([{"addr_info": [
                {"family": "inet", "scope": "global", "local": "169.254.1.2"},
            ]}])

    def test_default_route_rejected(self):
        with patch.object(self.tool, "network", return_value=NETWORK), patch.object(
            self.tool, "routes", return_value=[{"dst": "default", "dev": "tablet0", "metric": 9999}],
        ):
            with self.assertRaisesRegex(tm.MonitorError, "rota padrao"):
                self.tool.safe_network()

    def test_unapplied_rename_rejected(self):
        with patch.object(self.tool, "network", return_value={**NETWORK, "name": "enp0u3"}):
            with self.assertRaisesRegex(tm.MonitorError, "configuracao declarativa"):
                self.tool.safe_network()

    def test_correct_profile_without_default_route(self):
        with patch.object(self.tool, "network", return_value=NETWORK), patch.object(
            self.tool, "routes", return_value=[{"dst": "default", "dev": "wlp63s0"}],
        ), patch.object(tm, "run", side_effect=[
            f"tablet-monitor\n{CONFIG['profileUuid']}\n", "yes\nyes\nyes\nyes\nyes\ndisabled\n",
        ]):
            self.assertEqual(self.tool.safe_network(), NETWORK)

    def test_foreign_profile_rejected(self):
        with patch.object(self.tool, "network", return_value=NETWORK), patch.object(
            self.tool, "routes", return_value=[],
        ), patch.object(tm, "run", return_value="Conexao cabeada 2"):
            with self.assertRaisesRegex(tm.MonitorError, "perfil NetworkManager"):
                self.tool.safe_network()

    def test_modified_dns_protection_rejected(self):
        with patch.object(self.tool, "network", return_value=NETWORK), patch.object(
            self.tool, "routes", return_value=[],
        ), patch.object(tm, "run", side_effect=[
            f"tablet-monitor\n{CONFIG['profileUuid']}\n", "yes\nyes\nno\nyes\nyes\ndisabled\n",
        ]):
            with self.assertRaisesRegex(tm.MonitorError, "Perfil USB foi alterado"):
                self.tool.safe_network()

    def test_multiple_usb_interfaces_rejected(self):
        with patch.object(tm, "usb_interfaces", return_value=[NETWORK, NETWORK]):
            with self.assertRaisesRegex(tm.MonitorError, "Mais de uma"):
                self.tool.network()

    def test_without_tablet(self):
        with patch.object(tm, "usb_interfaces", return_value=[]):
            with self.assertRaisesRegex(tm.MonitorError, "ancoragem USB"):
                self.tool.network()


class GeometryTests(unittest.TestCase):
    def test_native_resolution(self):
        self.assertEqual(tm.right_position([PRIMARY], "eDP-1", "tablet", "1280x800"), (1920, 0))

    def test_scale_position_rotation(self):
        primary = {**PRIMARY, "scale": 1.5, "position": {"x": -100, "y": 20}, "transform": "90"}
        self.assertEqual(tm.right_position([primary], "eDP-1", "tablet", "1280x800"), (620, 20))

    def test_overlap_preserves_existing_monitor(self):
        other = {
            **PRIMARY, "name": "HDMI-A-2", "position": {"x": 1920, "y": 0},
            "modes": [{"width": 2560, "height": 1440, "current": True}],
        }
        outputs = [PRIMARY, other]
        original = json.loads(json.dumps(outputs))
        self.assertEqual(tm.right_position(outputs, "eDP-1", "tablet", "1280x800"), (4480, 0))
        self.assertEqual(outputs, original)

    def test_multiple_monitors_independent_of_output_order(self):
        hdmi = {**PRIMARY, "name": "HDMI-A-2", "position": {"x": 1920, "y": 0}}
        displayport = {**PRIMARY, "name": "DP-1", "position": {"x": 3840, "y": 0}}
        for outputs in ([displayport, PRIMARY, hdmi], [hdmi, displayport, PRIMARY]):
            with self.subTest(order=[o["name"] for o in outputs]):
                self.assertEqual(
                    tm.right_position(outputs, "eDP-1", "tablet", "1280x800"), (5760, 0),
                )

    def test_available_gap_is_not_skipped(self):
        other = {**PRIMARY, "name": "HDMI-A-2", "position": {"x": 4000, "y": 0}}
        self.assertEqual(
            tm.right_position([PRIMARY, other], "eDP-1", "tablet", "1280x800"), (1920, 0),
        )

    def test_monitors_above_below_and_left_do_not_block(self):
        others = [
            {**PRIMARY, "name": "left", "position": {"x": -1920, "y": 0}},
            {**PRIMARY, "name": "above", "position": {"x": 1920, "y": -1080}},
            {**PRIMARY, "name": "below", "position": {"x": 1920, "y": 800}},
        ]
        self.assertEqual(
            tm.right_position([PRIMARY, *others], "eDP-1", "tablet", "1280x800"), (1920, 0),
        )

    def test_tablet_height_is_considered(self):
        below = {**PRIMARY, "name": "HDMI-A-2", "position": {"x": 1920, "y": 1080}}
        self.assertEqual(
            tm.right_position([PRIMARY, below], "eDP-1", "tablet", "1280x1600"), (3840, 0),
        )

    def test_disabled_and_virtual_outputs_are_ignored(self):
        disabled = {
            **PRIMARY, "name": "HDMI-A-2", "position": {"x": 1920, "y": 0}, "enabled": False,
        }
        virtual = {**PRIMARY, "name": "tablet", "position": {"x": 1920, "y": 0}}
        self.assertEqual(
            tm.right_position([PRIMARY, disabled, virtual], "eDP-1", "tablet", "1280x800"),
            (1920, 0),
        )

    def test_other_monitor_scale_rotation_and_fractional_rounding(self):
        for transform, scale, expected_x in [
            ("normal", 1.5, 3627), ("90", 1, 3360), ("flipped-270", 1.5, 2880),
        ]:
            with self.subTest(transform=transform, scale=scale):
                other = {
                    **PRIMARY, "name": "HDMI-A-2", "position": {"x": 1920, "y": 0},
                    "scale": scale, "transform": transform,
                    "modes": [{"width": 2560, "height": 1440, "current": True}],
                }
                self.assertEqual(
                    tm.right_position([PRIMARY, other], "eDP-1", "tablet", "1280x800"),
                    (expected_x, 0),
                )

    def test_negative_primary_origin(self):
        primary = {**PRIMARY, "position": {"x": -1920, "y": -100}}
        other = {**PRIMARY, "name": "HDMI-A-2", "position": {"x": 0, "y": -100}}
        self.assertEqual(
            tm.right_position([primary, other], "eDP-1", "tablet", "1280x800"), (1920, -100),
        )

    def test_missing_main_output(self):
        with self.assertRaises(tm.MonitorError):
            tm.right_position([], "eDP-1", "tablet", "1280x800")


class AuthenticationTests(Base):
    def auth_file(self, text):
        path = self.root / "private.conf"
        path.write_text(text)
        path.chmod(0o600)
        return path

    def test_no_auth_explicit(self):
        self.assertEqual(tm.authentication(None)[0], "enable_auth=false\n")

    def test_insecure_permissions_rejected(self):
        path = self.auth_file("password=never-echo-this\n")
        path.chmod(0o644)
        with self.assertRaisesRegex(tm.MonitorError, "0600") as error:
            tm.authentication(str(path))
        self.assertNotIn("never-echo-this", str(error.exception))

    def test_listener_in_secret_config_rejected(self):
        path = self.auth_file("address=0.0.0.0\n")
        with self.assertRaises(tm.MonitorError):
            tm.authentication(str(path))

    def test_auth_requires_encryption(self):
        path = self.auth_file("enable_auth=true\nusername=user\npassword=secret\n")
        with self.assertRaisesRegex(tm.MonitorError, "TLS"):
            tm.authentication(str(path))

    def test_rsa_relative_path_resolved_outside_store(self):
        key = self.root / "key.pem"
        key.write_text("test-only-not-a-real-key")
        key.chmod(0o600)
        path = self.auth_file(
            "enable_auth=true\nusername=user\npassword=secret\n"
            "use_relative_paths=true\nrsa_private_key_file=key.pem\n"
        )
        text, status = tm.authentication(str(path))
        self.assertIn(f"rsa_private_key_file={key}", text)
        self.assertIn("habilitada", status)

    def test_legacy_crypto_rejected(self):
        path = self.auth_file("enable_auth=true\nrelax_encryption=true\n")
        with self.assertRaisesRegex(tm.MonitorError, "legada"):
            tm.authentication(str(path))

    def test_store_symlink_rejected(self):
        path = self.auth_file("enable_auth=true\n")
        with patch.object(Path, "resolve", return_value=Path("/nix/store/fake-secret")):
            with self.assertRaisesRegex(tm.MonitorError, "Nix Store"):
                tm.authentication(str(path))


class OwnershipTests(Base):
    def test_identity_and_pidfd(self):
        child = subprocess.Popen(["sleep", "60"])
        self.addCleanup(lambda: child.poll() is None and child.kill())
        identity = tm.process_identity(child.pid)
        self.assertTrue(tm.is_ours(identity))
        self.assertFalse(tm.signal_owned({**identity, "start": "-1"}, signal.SIGTERM))
        self.assertIsNone(child.poll())
        self.assertTrue(tm.signal_owned(identity, signal.SIGTERM))
        child.wait(timeout=2)
        self.assertFalse(tm.is_ours(identity))

    def test_atomic_state_private(self):
        self.tool.prepare_runtime()
        tm.atomic_json(self.tool.state_path, {"ready": True})
        self.assertEqual(self.tool.state_path.stat().st_mode & 0o777, 0o600)
        self.assertTrue(self.tool.state()["ready"])

    def test_runtime_symlink_rejected(self):
        target = self.root / "other"
        target.mkdir()
        self.tool.runtime.symlink_to(target)
        with self.assertRaisesRegex(tm.MonitorError, "inseguro"):
            self.tool.prepare_runtime()

    def test_duplicate_lock_rejected(self):
        self.tool.prepare_runtime()
        with self.tool.lock("command.lock"):
            with self.assertRaises(tm.MonitorError), self.tool.lock("command.lock"):
                pass

    def test_preexisting_monitor_preserved(self):
        with patch.object(self.tool, "session", return_value=[]), patch.object(
            self.tool, "outputs", return_value=[PRIMARY, {"name": "tablet"}],
        ), patch.object(tm, "run") as command:
            with self.assertRaisesRegex(tm.MonitorError, "nao pertence"):
                self.tool.preflight()
            command.assert_not_called()

    def test_stop_without_state_preserves_everything(self):
        with patch.object(tm, "run") as command, contextlib.redirect_stdout(io.StringIO()):
            self.tool.stop()
        command.assert_not_called()

    def test_second_start_does_not_spawn(self):
        with patch.object(self.tool, "state", return_value={
            "supervisor": tm.process_identity(os.getpid()), "ip": "1.2.3.4", "port": 5900,
        }), patch.object(subprocess, "Popen") as spawn, contextlib.redirect_stdout(io.StringIO()):
            self.tool.start()
        spawn.assert_not_called()

    def test_cleanup_only_owned_output(self):
        self.tool.prepare_runtime()
        state = {
            "outputCreated": True, "session": [], "outputName": "tablet",
            "outputDescription": "Headless output 2",
        }
        with patch.object(self.tool, "session", return_value=[]), patch.object(
            self.tool, "outputs", return_value=[
                PRIMARY, {"name": "tablet", "description": "Headless output 2"},
            ],
        ), patch.object(tm, "run") as command:
            self.tool.cleanup(state)
        command.assert_called_once_with("umbriel", "output-destroy", "tablet")

    def test_replaced_output_preserved(self):
        self.tool.prepare_runtime()
        with patch.object(self.tool, "session", return_value=[]), patch.object(
            self.tool, "outputs", return_value=[{"name": "tablet", "description": "replacement"}],
        ), patch.object(tm, "run") as command:
            self.tool.cleanup({
                "outputCreated": True, "session": [], "outputName": "tablet",
                "outputDescription": "original",
            })
        command.assert_not_called()

    def test_new_session_monitor_preserved(self):
        self.tool.prepare_runtime()
        with patch.object(self.tool, "session", return_value=["new"]), patch.object(tm, "run") as command:
            self.tool.cleanup({"outputCreated": True, "session": ["old"]})
        command.assert_not_called()

    def test_busy_port(self):
        for address in ("127.0.0.1", "0.0.0.0"):
            for reusable in (False, True):
                with self.subTest(address=address, reusable=reusable), socket.socket() as listener:
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, int(reusable))
                    listener.bind((address, 0))
                    listener.listen()
                    self.tool.config["port"] = listener.getsockname()[1]
                    with self.assertRaisesRegex(tm.MonitorError, "indisponivel"):
                        self.tool.check_port("127.0.0.1")

    def test_port_reusable_immediately_after_connected_server_stops(self):
        # TCP real somente em loopback/porta efemera. O servidor fecha primeiro,
        # como no stop com AVNC conectado, para gerar TIME_WAIT no lado servidor.
        with socket.socket() as listener, socket.socket() as client:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            client.settimeout(2)
            client.connect(("127.0.0.1", port))
            accepted, _ = listener.accept()
            with accepted:
                accepted.settimeout(2)
                accepted.shutdown(socket.SHUT_WR)
                self.assertEqual(client.recv(1), b"")
                client.close()
                self.assertEqual(accepted.recv(1), b"")
            listener.close()

        time_wait = [
            line.split() for line in Path("/proc/net/tcp").read_text().splitlines()[1:]
            if int(line.split()[1].split(":")[1], 16) == port
            and line.split()[3] == "06"
        ]
        self.assertTrue(time_wait, "O teste deve reproduzir TIME_WAIT, sem servidor ativo.")
        self.tool.config["port"] = port
        self.tool.check_port("127.0.0.1")

    def test_preflight_no_writes_and_required_flags(self):
        with patch.object(self.tool, "session", return_value=[]), patch.object(
            self.tool, "outputs", return_value=[PRIMARY],
        ), patch.object(self.tool, "safe_network", return_value=NETWORK), patch.object(
            self.tool, "check_port",
        ), patch.object(tm, "run", return_value="--disable-input --render-cursor --disable-resizing"):
            result = self.tool.preflight()
        self.assertEqual(result[3], ["--disable-input", "--render-cursor", "--disable-resizing"])
        self.assertFalse(self.tool.runtime.exists())

    def test_unsupported_wayvnc_rejected(self):
        with patch.object(self.tool, "session", return_value=[]), patch.object(
            self.tool, "outputs", return_value=[PRIMARY],
        ), patch.object(self.tool, "safe_network", return_value=NETWORK), patch.object(
            self.tool, "check_port",
        ), patch.object(tm, "run", return_value="--disable-input"):
            with self.assertRaisesRegex(tm.MonitorError, "Versao"):
                self.tool.preflight()

    def test_help_no_runtime_files(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.tool.command("help"), 0)
        self.assertFalse(self.tool.runtime.exists())

    def test_supervisor_failure_after_create_cleans_up(self):
        self.tool.prepare_runtime()
        with patch.object(self.tool, "preflight", return_value=(
            [], NETWORK, (1920, 0), ["--disable-input"], "enable_auth=false\n", "desativada",
        )), patch.object(self.tool, "outputs", return_value=[{
            "name": "tablet", "description": "Headless test",
        }]), patch.object(self.tool, "session", return_value=[]), patch.object(
            self.tool, "notify",
        ), patch.object(tm.signal, "signal"), patch.object(tm, "run") as command:
            def fail_position(*args):
                if args[0] == "wlr-randr":
                    raise tm.MonitorError("simulated position failure")
                return ""
            command.side_effect = fail_position
            with self.assertRaisesRegex(tm.MonitorError, "simulated"), contextlib.redirect_stdout(io.StringIO()):
                self.tool._supervise()
        self.assertIn(
            unittest.mock.call("umbriel", "output-destroy", "tablet"), command.call_args_list,
        )
        self.assertFalse(self.tool.state_path.exists())
        self.assertFalse((self.tool.runtime / "wayvnc.conf").exists())

    def test_stop_recovers_orphan_without_killing_other_vnc_processes(self):
        self.tool.prepare_runtime()
        orphan = subprocess.Popen(["sleep", "60"])
        unrelated = subprocess.Popen(["sleep", "60"])
        for child in (orphan, unrelated):
            self.addCleanup(lambda child=child: child.poll() is None and child.kill())
        tm.atomic_json(self.tool.state_path, {
            "supervisor": {"pid": 99999999}, "wayvnc": tm.process_identity(orphan.pid),
            "outputCreated": False,
        })
        with contextlib.redirect_stdout(io.StringIO()):
            self.tool.stop()
        orphan.wait(timeout=2)
        self.assertIsNone(unrelated.poll())
        self.assertFalse(self.tool.state_path.exists())
        unrelated.terminate()
        unrelated.wait(timeout=2)

    def test_doctor_does_not_create_runtime(self):
        with patch.object(self.tool, "network", side_effect=tm.MonitorError("disconnected")), patch.object(
            self.tool, "session", side_effect=tm.MonitorError("no session"),
        ), patch.object(self.tool, "outputs", return_value=[]), patch.object(
            self.tool, "routes", return_value=[],
        ), patch.object(tm, "usb_devices", return_value=[]), patch.object(
            tm.shutil, "which", return_value="/fake/tool",
        ), patch.object(tm, "run", return_value=""), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.tool.doctor(), 1)
        self.assertFalse(self.tool.runtime.exists())


class SupervisorTests(Base):
    def simulate(self, mode):
        self.tool.prepare_runtime()
        child = MagicMock(pid=12345, returncode=7)
        child.poll.return_value = None
        event = MagicMock()
        event.is_set.return_value = False
        event.wait.return_value = mode == "normal-stop"
        listeners = (
            'LISTEN 0 128 192.168.177.187:5900 0.0.0.0:* '
            'users:(("wayvnc",pid=12345,fd=7))'
        )

        def command(*args):
            return listeners if args[0] == "ss" else ""

        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(self.tool, "preflight", return_value=(
                [], NETWORK, (1920, 0), ["--disable-input", "--render-cursor", "--disable-resizing"],
                "enable_auth=false\n", "desativada",
            )))
            stack.enter_context(patch.object(self.tool, "outputs", return_value=[{
                "name": "tablet", "description": "Headless test",
            }]))
            stack.enter_context(patch.object(self.tool, "session", return_value=[]))
            stack.enter_context(patch.object(self.tool, "notify"))
            network = stack.enter_context(patch.object(self.tool, "safe_network", return_value=NETWORK))
            if mode == "disconnect":
                network.side_effect = tm.MonitorError("disconnected")
            elif mode == "ip-change":
                network.return_value = {**NETWORK, "ip": "192.168.33.166"}
            elif mode == "wayvnc-crash":
                child.poll.side_effect = [None, 7, 7]
            stack.enter_context(patch.object(tm.threading, "Event", return_value=event))
            stack.enter_context(patch.object(tm.signal, "signal"))
            stack.enter_context(patch.object(tm, "process_identity", return_value={"pid": 12345}))
            stack.enter_context(patch.object(tm, "signal_owned", return_value=False))
            stack.enter_context(patch.object(tm, "is_ours", return_value=False))
            spawn = stack.enter_context(patch.object(tm.subprocess, "Popen", return_value=child))
            commands = stack.enter_context(patch.object(tm, "run", side_effect=command))
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            if mode == "normal-stop":
                self.tool._supervise()
            else:
                with self.assertRaises(tm.MonitorError):
                    self.tool._supervise()
            args = spawn.call_args.args[0]
            self.assertIn("--disable-input", args)
            self.assertIn("--render-cursor", args)
            self.assertIn("--disable-resizing", args)
            self.assertIn("--max-fps=30", args)
            self.assertEqual(args[-1], "192.168.177.187:5900")
            self.assertNotIn("0.0.0.0", args)
            self.assertIn(
                unittest.mock.call("umbriel", "output-destroy", "tablet"), commands.call_args_list,
            )
        self.assertFalse(self.tool.state_path.exists())
        self.assertFalse((self.tool.runtime / "wayvnc.conf").exists())
        child.wait.assert_called()

    def test_normal_stop_removes_resources(self):
        self.simulate("normal-stop")

    def test_disconnect_removes_resources(self):
        self.simulate("disconnect")

    def test_ip_change_removes_resources(self):
        self.simulate("ip-change")

    def test_wayvnc_crash_removes_resources(self):
        self.simulate("wayvnc-crash")


if __name__ == "__main__":
    unittest.main(verbosity=2)
