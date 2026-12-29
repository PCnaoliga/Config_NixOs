"""Segundo monitor Umbriel exclusivamente por USB/RNDIS, sem ADB."""

import argparse
import contextlib
import fcntl
import ipaddress
import json
import math
import os
from pathlib import Path
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time


class MonitorError(Exception):
    """Erro operacional que pode ser apresentado sem traceback."""


def run(*args, timeout=8):
    try:
        result = subprocess.run(
            args, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=timeout, check=False, env={**os.environ, "LC_ALL": "C"},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise MonitorError(f"Nao foi possivel executar {args[0]}: {exc}") from exc
    if result.returncode:
        raise MonitorError(f"{args[0]}: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout


def read_json(path):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return None


def atomic_json(path, data):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        try:
            json.dump(data, tmp)
            tmp.flush()
            os.fchmod(tmp.fileno(), 0o600)
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def usb_devices(root, vendor):
    found = []
    for path in sorted(root.iterdir()):
        try:
            if (path / "idVendor").read_text().strip() == vendor:
                found.append((path.name, (path / "idProduct").read_text().strip()))
        except (FileNotFoundError, NotADirectoryError):
            continue
    return found


def usb_interfaces(root, vendor, product):
    """Seguir os pais fisicos, nao o nome ou o MAC efemero da interface."""
    found = []
    for interface in sorted(root.iterdir()):
        device = (interface / "device").resolve()
        for parent in [device, *device.parents]:
            try:
                if (
                    (parent / "idVendor").read_text().strip() == vendor
                    and (parent / "idProduct").read_text().strip() == product
                ):
                    driver = (device / "driver").resolve().name
                    found.append({
                        "name": interface.name, "usb": str(parent),
                        "device": str(device), "driver": driver,
                    })
                    break
            except (FileNotFoundError, NotADirectoryError):
                continue
    return found


def ipv4_address(addresses):
    candidates = [
        address["local"]
        for link in addresses for address in link.get("addr_info", [])
        if address.get("family") == "inet" and address.get("scope") == "global"
        and not {"tentative", "dadfailed", "deprecated"}.intersection(address.get("flags", []))
        and not ipaddress.ip_address(address["local"]).is_link_local
    ]
    if len(candidates) != 1:
        raise MonitorError("A interface USB precisa de exatamente um IPv4 DHCP global.")
    return candidates[0]


def right_position(outputs, primary_name, virtual_name, resolution):
    primary = next(
        (o for o in outputs if o["name"] == primary_name and o.get("enabled")), None,
    )
    if not primary:
        raise MonitorError(f"Monitor principal {primary_name} nao esta habilitado.")
    mode = next((m for m in primary.get("modes", []) if m.get("current")), None)
    if not mode:
        raise MonitorError("Monitor principal sem modo atual.")
    width, height = mode["width"], mode["height"]
    if primary.get("transform", "normal") in ("90", "270", "flipped-90", "flipped-270"):
        width, height = height, width
    scale = primary.get("scale", 1)
    x = primary["position"]["x"] + math.floor(width / scale + 0.5)
    y = primary["position"]["y"]
    virtual_width, virtual_height = map(int, resolution.split("x"))
    occupied = []
    for other in outputs:
        if not other.get("enabled") or other["name"] in (primary_name, virtual_name):
            continue
        other_mode = next((m for m in other.get("modes", []) if m.get("current")), None)
        if not other_mode:
            continue
        ow, oh = other_mode["width"], other_mode["height"]
        if other.get("transform") in ("90", "270", "flipped-90", "flipped-270"):
            ow, oh = oh, ow
        ox, oy = other["position"]["x"], other["position"]["y"]
        other_scale = other.get("scale", 1)
        ow = math.floor(ow / other_scale + 0.5)
        oh = math.floor(oh / other_scale + 0.5)
        occupied.append((ox, oy, ow, oh))
    # Varrer da esquerda para a direita torna o resultado independente da ordem
    # do protocolo. Pular apenas retangulos colidentes, sem mover outras saidas.
    for ox, oy, ow, oh in sorted(occupied):
        if x < ox + ow and x + virtual_width > ox and y < oy + oh and y + virtual_height > oy:
            x = ox + ow
    return x, y


def process_identity(pid):
    try:
        root = Path(f"/proc/{pid}")
        # comm pode conter espacos e parenteses; starttime e o campo 22.
        fields = (root / "stat").read_text().rsplit(")", 1)[1].split()
        if fields[0] == "Z":
            return None
        return {
            "pid": pid, "uid": root.stat().st_uid, "start": fields[19],
            "command": (root / "cmdline").read_bytes().decode().split("\0")[:-1],
        }
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return None


def is_ours(identity):
    return bool(
        identity and identity.get("uid") == os.getuid()
        and process_identity(identity["pid"]) == identity
    )


def signal_owned(identity, sig):
    """pidfd fecha a janela de reutilizacao de PID entre conferir e sinalizar."""
    if not identity:
        return False
    try:
        fd = os.pidfd_open(identity["pid"])
    except ProcessLookupError:
        return False
    try:
        if not is_ours(identity):
            return False
        signal.pidfd_send_signal(fd, sig)
        return True
    except ProcessLookupError:
        return False
    finally:
        os.close(fd)


AUTH_KEYS = {
    "enable_auth", "username", "password", "enable_pam", "private_key_file",
    "certificate_file", "rsa_private_key_file", "use_relative_paths",
    "relax_encryption", "allow_broken_crypto",
}


def authentication(path):
    """Ler segredo apenas em runtime; nunca incluir conteudo nas mensagens."""
    if path is None:
        return "enable_auth=false\n", "desativada (somente enlace USB)"
    source = Path(path).resolve(strict=True)
    if source.is_relative_to("/nix/store"):
        raise MonitorError("Configuracao de autenticacao nao pode vir do Nix Store.")
    info = source.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise MonitorError("Configuracao de autenticacao deve pertencer ao usuario, com modo 0600.")
    values = {}
    for line in source.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not sep or key not in AUTH_KEYS or key in values:
            raise MonitorError("Configuracao privada possui chave invalida, repetida ou nao permitida.")
        values[key] = value
    if values.get("enable_auth") != "true":
        raise MonitorError("Configuracao privada precisa de enable_auth=true.")
    if values.get("relax_encryption", "false") != "false" or values.get("allow_broken_crypto", "false") != "false":
        raise MonitorError("Autenticacao sem criptografia/legada nao e permitida.")
    rsa = bool(values.get("rsa_private_key_file"))
    tls = bool(values.get("private_key_file") and values.get("certificate_file"))
    if not (rsa or tls):
        raise MonitorError("Autenticacao requer chave RSA-AES ou certificado e chave TLS.")
    if values.get("enable_pam") != "true" and not (
        values.get("username") and values.get("password")
    ):
        raise MonitorError("Autenticacao requer usuario/senha ou PAM.")
    for key in ("private_key_file", "rsa_private_key_file", "certificate_file"):
        if not values.get(key):
            continue
        original = Path(values[key])
        if not original.is_absolute():
            if values.get("use_relative_paths") != "true":
                raise MonitorError("Arquivos de autenticacao relativos requerem use_relative_paths=true.")
            original = source.parent / original
        resolved = original.resolve(strict=True)
        if key != "certificate_file":
            info = resolved.stat()
            if resolved.is_relative_to("/nix/store") or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise MonitorError("Chave privada deve ficar fora do Nix Store, com modo 0600.")
        values[key] = str(resolved)
    return "".join(f"{key}={value}\n" for key, value in values.items()), "habilitada (TLS/RSA-AES)"


class TabletMonitor:
    def __init__(self, config_path):
        self.config_path = str(Path(config_path).resolve())
        self.config = json.loads(Path(config_path).read_text())
        self.runtime_root = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
        self.runtime = self.runtime_root / "tablet-monitor"
        self.state_path = self.runtime / "state.json"

    def validate_runtime(self):
        for path in (self.runtime_root,):
            info = path.stat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise MonitorError("XDG_RUNTIME_DIR precisa ser um diretorio privado do usuario.")
        info = self.runtime.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise MonitorError("Diretorio tablet-monitor inseguro (esperado: diretorio proprio 0700).")

    def prepare_runtime(self):
        info = self.runtime_root.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise MonitorError("XDG_RUNTIME_DIR precisa ser um diretorio privado do usuario.")
        self.runtime.mkdir(mode=0o700, exist_ok=True)
        self.validate_runtime()

    @contextlib.contextmanager
    def lock(self, name):
        fd = os.open(self.runtime / name, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise MonitorError("Outra operacao tablet-monitor esta em andamento.") from exc
            yield
        finally:
            os.close(fd)

    def state(self):
        if self.state_path.exists():
            self.validate_runtime()
            info = self.state_path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise MonitorError("Arquivo de estado inseguro; esperado arquivo proprio privado.")
        return read_json(self.state_path)

    def outputs(self):
        return json.loads(run("wlr-randr", "--json"))

    def session(self):
        if not os.environ.get("WAYLAND_DISPLAY") or not os.environ.get("UMBRIEL_SOCKET"):
            raise MonitorError("Execute dentro da sessao Umbriel/Wayland.")
        sockets = [
            Path(os.environ["UMBRIEL_SOCKET"]),
            self.runtime_root / os.environ["WAYLAND_DISPLAY"],
        ]
        identity = []
        for path in sockets:
            info = path.stat()
            if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
                raise MonitorError("Socket grafico invalido ou pertencente a outro usuario.")
            identity.append([str(path), info.st_dev, info.st_ino])
        run("umbriel", "outputs")
        return identity

    def network(self):
        interfaces = usb_interfaces(
            Path("/sys/class/net"), self.config["usbVendor"], self.config["usbProduct"],
        )
        if not interfaces:
            raise MonitorError("Tablet sem rede RNDIS. Conecte o cabo e ative a ancoragem USB no Android.")
        if len(interfaces) != 1:
            raise MonitorError("Mais de uma interface USB compativel; desconecte o dispositivo excedente.")
        interface = interfaces[0]
        if interface["driver"] != "rndis_host":
            raise MonitorError("Interface USB nao esta usando o driver rndis_host esperado.")
        interface["ip"] = ipv4_address(json.loads(run(
            "ip", "-j", "-4", "address", "show", "dev", interface["name"],
        )))
        return interface

    def routes(self):
        return [
            route
            for family in ("-4", "-6")
            for route in json.loads(run("ip", "-j", family, "route", "show", "table", "all"))
        ]

    def safe_network(self):
        network = self.network()
        if network["name"] != self.config["interfaceName"]:
            raise MonitorError(
                f"Interface {network['name']} ainda sem a configuracao declarativa "
                f"({self.config['interfaceName']}). Aplique o modulo e reconecte o USB."
            )
        if any(
            r.get("dst") == "default" and r.get("dev") == network["name"]
            for r in self.routes()
        ):
            raise MonitorError("USB esta fornecendo rota padrao. Ative o perfil tablet-monitor sem rota padrao.")
        profile = run(
            "nmcli", "-g", "GENERAL.CONNECTION,GENERAL.CON-UUID",
            "device", "show", network["name"],
        ).splitlines()
        if profile != ["tablet-monitor", self.config["profileUuid"]]:
            raise MonitorError("Ative o perfil NetworkManager declarativo tablet-monitor para a interface USB.")
        protection = run(
            "nmcli", "-g",
            "ipv4.never-default,ipv6.never-default,ipv4.ignore-auto-dns,"
            "ipv6.ignore-auto-dns,ipv4.ignore-auto-routes,ipv6.method",
            "connection", "show", "uuid", self.config["profileUuid"],
        ).splitlines()
        if protection != ["yes", "yes", "yes", "yes", "yes", "disabled"]:
            raise MonitorError("Perfil USB foi alterado: requer DHCP sem rota padrao/DNS e IPv6 desativado.")
        return network

    def check_port(self, address):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                # Assim como o servidor, permitir reabrir apos conexoes em
                # TIME_WAIT. Sem SO_REUSEPORT: um listener ativo continua bloqueando.
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind((address, self.config["port"]))
        except OSError as exc:
            raise MonitorError(f"IPv4/porta VNC indisponivel em {address}:{self.config['port']}: {exc}") from exc

    def preflight(self):
        session = self.session()
        outputs = self.outputs()
        if any(o["name"] == self.config["outputName"] for o in outputs):
            raise MonitorError(
                f"Saida {self.config['outputName']} ja existe e nao pertence a ferramenta. "
                "Preservada; remova-a manualmente apenas depois de salvar/mover suas janelas."
            )
        position = right_position(
            outputs, self.config["primaryOutput"], self.config["outputName"], self.config["resolution"],
        )
        network = self.safe_network()
        self.check_port(network["ip"])
        if self.config["remoteInput"]:
            raise MonitorError("Entrada remota bloqueada: risco de interferencia na tecla Super.")
        help_text = run("wayvnc", "--help")
        flags = ["--disable-input"]
        if self.config["renderCursor"]:
            flags.append("--render-cursor")
        if self.config["disableResizing"]:
            flags.append("--disable-resizing")
        if any(flag not in help_text for flag in flags):
            raise MonitorError("Versao instalada do WayVNC nao suporta os parametros de seguranca.")
        auth, auth_status = authentication(self.config["authenticationConfig"])
        return session, network, position, flags, auth, auth_status

    def notify(self, message):
        try:
            run("notify-send", "-a", "Tablet Monitor", "-i", "video-display",
                "Tablet Monitor", message, timeout=3)
        except MonitorError:
            pass

    def cleanup(self, state):
        child = state.get("wayvnc")
        signal_owned(child, signal.SIGTERM)
        deadline = time.monotonic() + 4
        while is_ours(child) and time.monotonic() < deadline:
            time.sleep(0.05)
        if is_ours(child):
            signal_owned(child, signal.SIGKILL)
        if state.get("outputCreated"):
            try:
                same_session = self.session() == state["session"]
            except (MonitorError, OSError):
                same_session = False
            if same_session:
                output = next((o for o in self.outputs() if o["name"] == state["outputName"]), None)
                if output and output.get("description") == state.get("outputDescription"):
                    # Umbriel realoca workspaces/janelas no hot-unplug. Nao fechar clientes.
                    run("umbriel", "output-destroy", state["outputName"])
        for name in ("wayvnc.conf", "control.sock", "state.json"):
            (self.runtime / name).unlink(missing_ok=True)

    def start(self):
        state = self.state()
        if state and is_ours(state.get("supervisor")):
            print(f"Ja ativo. AVNC: {state.get('ip', '?')}:{state.get('port', '?')}")
            return
        if state:
            self.cleanup(state)
        # Verificar antes de criar qualquer processo ou saida.
        self.preflight()
        log_path = self.runtime / "last.log"
        fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as log:
            worker = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "--config", self.config_path, "_run"],
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True, close_fds=True,
            )
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            state = self.state()
            if state and state.get("ready") and state.get("supervisor", {}).get("pid") == worker.pid:
                print(f"Ativo. AVNC: {state['ip']}:{state['port']}")
                print(f"Autenticacao: {state['auth']}")
                return
            if worker.poll() is not None:
                raise MonitorError(f"Falha ao iniciar; consulte {log_path}.")
            time.sleep(0.1)
        signal_owned(process_identity(worker.pid), signal.SIGTERM)
        raise MonitorError(f"Tempo excedido ao iniciar; consulte {log_path}.")

    def stop(self):
        state = self.state()
        if not state:
            print("Inativo; nenhum processo ou monitor externo foi alterado.")
            return
        owner = state.get("supervisor")
        if signal_owned(owner, signal.SIGTERM):
            deadline = time.monotonic() + 15
            while is_ours(owner) and time.monotonic() < deadline:
                time.sleep(0.05)
            if is_ours(owner):
                raise MonitorError("Supervisor nao encerrou; preservando estado para diagnostico.")
        # Recuperar restos de um supervisor terminado inesperadamente.
        if self.state_path.exists():
            self.cleanup(state)
        print("Tablet Monitor encerrado.")

    def supervise(self):
        self.prepare_runtime()
        with self.lock("active.lock"):
            self._supervise()

    def _supervise(self):
        stop = threading.Event()
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sig, lambda _sig, _frame: stop.set())
        session, network, position, flags, auth, auth_status = self.preflight()
        state = {
            "supervisor": process_identity(os.getpid()), "session": session,
            "outputName": self.config["outputName"], "outputCreated": False,
            "interface": network["name"], "device": network["device"],
            "ip": network["ip"], "port": self.config["port"],
            "resolution": self.config["resolution"], "maxFps": self.config["maxFps"],
            "auth": auth_status, "ready": False,
        }
        atomic_json(self.state_path, state)
        child = None
        try:
            auth_path = self.runtime / "wayvnc.conf"
            fd = os.open(auth_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "w") as file:
                file.write(auth)
            run("umbriel", "output-create", state["outputName"],
                f"{self.config['resolution']}@{self.config['refreshRate']}")
            state["outputCreated"] = True
            output = next(o for o in self.outputs() if o["name"] == state["outputName"])
            state["outputDescription"] = output.get("description")
            atomic_json(self.state_path, state)
            run("wlr-randr", "--output", state["outputName"], "--scale", "1",
                "--pos", f"{position[0]},{position[1]}")
            child = subprocess.Popen([
                "wayvnc", "--config", str(auth_path),
                "--socket", str(self.runtime / "control.sock"),
                "--output", state["outputName"], f"--max-fps={self.config['maxFps']}",
                *flags, f"{network['ip']}:{self.config['port']}",
            ], stdin=subprocess.DEVNULL, close_fds=True)
            state["wayvnc"] = process_identity(child.pid)
            if not state["wayvnc"]:
                raise MonitorError("WayVNC encerrou antes de registrar sua identidade.")
            atomic_json(self.state_path, state)
            deadline = time.monotonic() + 7
            while not stop.is_set() and time.monotonic() < deadline:
                if child.poll() is not None:
                    raise MonitorError(f"WayVNC encerrou com codigo {child.returncode}.")
                listeners = run("ss", "-H", "-ltnp", f"sport = :{state['port']}")
                if any(
                    f"pid={child.pid}," in line
                    and line.split()[3] == f"{state['ip']}:{state['port']}"
                    for line in listeners.splitlines()
                ):
                    state["ready"] = True
                    atomic_json(self.state_path, state)
                    break
                stop.wait(0.1)
            if not state["ready"]:
                raise MonitorError("WayVNC nao confirmou escuta exclusiva no IPv4 USB.")
            print(f"AVNC: {state['ip']}:{state['port']}; autenticacao {auth_status}", flush=True)
            self.notify(f"AVNC: {state['ip']}:{state['port']}\nAutenticacao {auth_status}")
            while not stop.wait(1):
                if child.poll() is not None:
                    raise MonitorError(f"WayVNC encerrou com codigo {child.returncode}.")
                if self.session() != session:
                    raise MonitorError("Sessao grafica encerrada ou substituida.")
                current = self.safe_network()
                if any(current[key] != network[key] for key in ("name", "ip", "device")):
                    raise MonitorError("Rede USB desconectada ou IPv4 alterado; execute start novamente.")
                output = next((o for o in self.outputs() if o["name"] == state["outputName"]), None)
                if not output or output.get("description") != state.get("outputDescription"):
                    raise MonitorError("Monitor virtual removido ou substituido externamente.")
        except (MonitorError, OSError) as exc:
            print(f"Erro: {exc}", flush=True)
            self.notify(str(exc))
            raise
        finally:
            # Popen pertence exclusivamente a este supervisor; nunca pkill global.
            if child is not None:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait(timeout=2)
                else:
                    child.wait()
            self.cleanup(state)

    def status(self):
        state = self.state()
        active = bool(state and is_ours(state.get("supervisor")))
        devices = usb_devices(Path("/sys/bus/usb/devices"), self.config["usbVendor"])
        print("USB:", ", ".join(f"{self.config['usbVendor']}:{pid}" for _, pid in devices) or "desconectado")
        try:
            network = self.network()
            print(f"RNDIS: {network['name']} ({network['driver']})\nIPv4: {network['ip']}")
        except MonitorError as exc:
            network = None
            print(f"RNDIS/IPv4: {exc}")
        try:
            output = next((o for o in self.outputs() if o["name"] == self.config["outputName"]), None)
            print("Monitor:", "ativo" if output and output.get("enabled") else "inativo")
            if output and not active:
                print("Propriedade: saida externa ou estado residual; nao sera adotada.")
        except MonitorError as exc:
            print(f"Monitor: indisponivel ({exc})")
        print(f"Resolucao configurada: {self.config['resolution']}")
        print(f"FPS configurado: {self.config['maxFps']}\nPorta: {self.config['port']}")
        child_active = bool(state and is_ours(state.get("wayvnc")))
        print("WayVNC:", "ativo" if child_active else "inativo")
        print("Supervisor:", "ativo" if active else "inativo")
        print("Autenticacao:", state["auth"] if active else (
            "configuracao privada (a validar no start)" if self.config["authenticationConfig"]
            else "desativada (somente enlace USB)"
        ))
        if active:
            print(f"AVNC ativo: {state['ip']}:{state['port']}")
        elif network:
            print(f"AVNC quando iniciado: {network['ip']}:{self.config['port']}")
        print(f"Log da ultima execucao: {self.runtime / 'last.log'}")

    def doctor(self):
        failures = []

        def check(label, function):
            try:
                result = function()
                print(f"[OK] {label}: {result}")
                return result
            except (MonitorError, OSError, ValueError, KeyError) as exc:
                failures.append(label)
                print(f"[FALHA] {label}: {exc}")
                return None

        def dependencies():
            names = ["wayvnc", "wlr-randr", "ip", "ss", "lsusb", "udevadm", "nmcli", "umbriel", "notify-send"]
            missing = [name for name in names if not shutil.which(name)]
            if missing:
                raise MonitorError(", ".join(missing))
            return "todas disponiveis"

        check("Dependencias", dependencies)
        check("Versao WayVNC", lambda: run("wayvnc", "--version").strip())
        devices = check("Dispositivos USB do fabricante", lambda: usb_devices(
            Path("/sys/bus/usb/devices"), self.config["usbVendor"],
        ))
        if not devices:
            print("[INFO] Tablet desconectado ou VID diferente.")
        network = check("Rede USB / driver RNDIS / IPv4", self.network)
        check("Rotas IPv4/IPv6 (todas as tabelas)", self.routes)
        if network:
            check("Perfil e protecao de rota padrao", self.safe_network)
            check("Identificacao udev", lambda: run(
                "udevadm", "info", "--query=property", f"--path=/sys/class/net/{network['name']}",
            ).strip())
            check("Perfil NetworkManager", lambda: run(
                "nmcli", "-f", "GENERAL.CONNECTION,IP4.ADDRESS,IP4.GATEWAY,IP6.GATEWAY",
                "device", "show", network["name"],
            ).strip())
        check("Sessao Umbriel/Wayland", self.session)
        outputs = check("Monitores", self.outputs)
        if outputs is not None:
            print("[INFO] Monitor virtual:", "presente" if any(
                o["name"] == self.config["outputName"] for o in outputs
            ) else "ausente (normal quando inativo)")
        listeners = check("Escutas na porta VNC / processos duplicados", lambda: run(
            "ss", "-H", "-ltnp", f"sport = :{self.config['port']}",
        ).strip() or "nenhuma")
        state = self.state()
        if listeners and listeners != "nenhuma":
            own_pid = ((state or {}).get("wayvnc") or {}).get("pid")
            for line in listeners.splitlines():
                if not own_pid or f"pid={own_pid}," not in line:
                    print("[AVISO] Escuta nao pertencente a ferramenta; sera preservada.")
        elif network:
            check("Disponibilidade da porta", lambda: self.check_port(network["ip"]) or "livre")
        check("Autenticacao", lambda: authentication(self.config["authenticationConfig"])[1])
        check("Servico de firewall", lambda: run("systemctl", "is-active", "firewall.service").strip())
        print(
            "[INFO] Regras efetivas de firewall exigem leitura privilegiada; nao foram "
            "consideradas aprovadas. Conferir com sudo iptables-save (ou sudo nft list ruleset)."
        )
        print("[INFO] doctor nao modifica rede, firewall, monitor, arquivos ou processos.")
        return 1 if failures else 0

    def command(self, command):
        if command == "help":
            print(
                "tablet-monitor {start|stop|restart|toggle|status|doctor|help}\n"
                "USB/RNDIS apenas; entrada remota desativada. Nenhum autostart no login.\n"
                "start: requer modulo de rede ativo e saida virtual livre.\n"
                "stop: encerra somente recursos pertencentes a ferramenta.\n"
                "status/doctor: leitura sem alteracoes; doctor retorna 1 se houver falhas."
            )
            return 0
        if command == "status":
            self.status()
            return 0
        if command == "doctor":
            return self.doctor()
        if command == "_run":
            self.supervise()
            return 0
        self.prepare_runtime()
        with self.lock("command.lock"):
            if command in ("stop", "restart"):
                self.stop()
            if command in ("start", "restart"):
                self.start()
            if command == "toggle":
                state = self.state()
                if state and is_ours(state.get("supervisor")):
                    self.stop()
                else:
                    self.start()
        return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("command", choices=[
        "start", "stop", "restart", "toggle", "status", "doctor", "help", "_run",
    ], nargs="?", default="help")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        return TabletMonitor(args.config).command(args.command)
    except (MonitorError, OSError, ValueError, KeyError) as exc:
        print(f"tablet-monitor: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
