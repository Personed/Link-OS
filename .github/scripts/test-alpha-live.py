#!/usr/bin/env python3
"""Boot a development ISO by UEFI and inspect the live console in QEMU."""

import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time


PROBE_SCRIPT = """set -eu
uefi=no
live=no
if test -d /sys/firmware/efi; then uefi=yes; fi
if test -f /etc/distro/live; then live=yes; fi
filesystem=$(findmnt -nro FSTYPE --mountpoint /run/archiso/bootmnt) || filesystem=absent
installer=$(pacman --config /dev/null -Q distro-installer) || installer=absent
printf 'user=%s\\nkernel=%s\\nfilesystem=%s\\nuefi=%s\\nlive=%s\\ninstaller=%s\\n' \\
    "$(id -un)" "$(uname -r)" "$filesystem" "$uefi" "$live" "$installer" |
    curl -fsS --max-time 10 --data-binary @- {url}
"""


def probe_url(server):
    return f"http://10.0.2.2:{server.server_port}/probe"


class ProbeHandler(BaseHTTPRequestHandler):
    timeout = 3

    def do_GET(self):
        if self.path != "/probe":
            self.send_error(404)
            return
        payload = PROBE_SCRIPT.format(url=probe_url(self.server)).encode("ascii")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=us-ascii")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        if self.path != "/probe":
            self.send_error(404)
            return
        length = self.headers.get("Content-Length", "")
        if not re.fullmatch(r"[1-9][0-9]{0,2}", length) or int(length) > 512:
            self.send_error(400)
            return
        payload = self.rfile.read(int(length))
        if len(payload) != int(length):
            self.send_error(400)
            return
        self.server.report = payload
        self.send_response(204)
        self.end_headers()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Monitor:
    def __init__(self, connection):
        self.connection = connection
        self.stream = connection.makefile("rw", encoding="utf-8")
        self.read()
        self.command("qmp_capabilities")

    def read(self):
        line = self.stream.readline()
        if not line:
            raise RuntimeError("O QEMU encerrou a conexão QMP.")
        return json.loads(line)

    def command(self, name, **arguments):
        self.stream.write(json.dumps({"execute": name, "arguments": arguments}) + "\n")
        self.stream.flush()
        while True:
            event = self.read()
            if "error" in event:
                raise RuntimeError(event["error"])
            if "return" in event:
                return event["return"]

    def key(self, name):
        result = self.command("human-monitor-command", **{"command-line": f"sendkey {name} 40"})
        if result:
            raise RuntimeError(f"QEMU recusou a tecla {name}: {result}")

    def type_command(self, line):
        translation = {" ": "spc", "-": "minus", "/": "slash", ".": "dot", ":": "shift-semicolon",
                       "|": "shift-backslash"}
        for char in line:
            self.key(translation.get(char, char))
            time.sleep(0.08)
        self.key("ret")


def capture(monitor, path):
    monitor.command("screendump", filename=str(path))
    return subprocess.check_output(
        ["tesseract", str(path), "stdout", "--psm", "6"],
        text=True, stderr=subprocess.DEVNULL,
    )


def start_vm(iso, output, disk, socket_path):
    firmware = Path("/usr/share/OVMF")
    code = firmware / "OVMF_CODE_4M.fd"
    template = firmware / "OVMF_VARS_4M.fd"
    for image in (code, template):
        if not image.is_file():
            raise FileNotFoundError(f"Firmware OVMF de 4 MiB ausente: {image}")
    variables = output / "OVMF_VARS.fd"
    shutil.copyfile(template, variables)
    with (output / "qemu.log").open("w") as log:
        return subprocess.Popen([
            "qemu-system-x86_64", "-machine", "q35,accel=kvm:tcg", "-m", "4096", "-smp", "2",
            "-drive", f"if=pflash,unit=0,format=raw,readonly=on,file={code}",
            "-drive", f"if=pflash,unit=1,format=raw,file={variables}",
            "-boot", "order=d", "-cdrom", str(iso),
            "-drive", f"if=virtio,format=qcow2,readonly=on,file={disk}",
            "-nic", "user,model=virtio-net-pci", "-vga", "virtio", "-display", "none",
            "-serial", f"file:{output / 'serial.log'}",
            "-qmp", f"unix:{socket_path},server=on,wait=off",
        ], stdout=log, stderr=subprocess.STDOUT)


def connect_qmp(vm, socket_path, log_path):
    deadline = time.monotonic() + 25
    while vm.poll() is None and time.monotonic() < deadline:
        connection = socket.socket(socket.AF_UNIX)
        connection.settimeout(10)
        try:
            connection.connect(str(socket_path))
        except (FileNotFoundError, ConnectionRefusedError):
            connection.close()
            time.sleep(0.25)
        except OSError:
            connection.close()
            raise
        else:
            return connection
    status = vm.poll()
    reason = "prazo esgotado" if status is None else f"QEMU encerrou com código {status}"
    details = log_path.read_text(errors="replace").strip()
    raise RuntimeError(f"QMP indisponível: {reason}. Consulte {log_path}.\n{details}")


def select_live_entry(vm, monitor, serial_log):
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline and vm.poll() is None:
        if serial_log.is_file() and b"distro Live (x86_64, UEFI)" in serial_log.read_bytes():
            monitor.key("ret")
            print("Menu UEFI detectado. Selecionada a entrada live padrão.", flush=True)
            return
        time.sleep(0.5)
    raise RuntimeError("A entrada live não apareceu no menu UEFI. Confira serial.log e qemu.log.")


def wait_for_live(vm, monitor, output):
    deadline = time.monotonic() + 330
    while time.monotonic() < deadline and vm.poll() is None:
        time.sleep(5)
        contents = capture(monitor, output / "live-console.ppm")
        (output / "live-console.txt").write_text(contents, encoding="utf-8")
        text = "".join(contents.lower().split())
        if "live@distro-live" in text or "distro-livelogin:live" in text:
            return
        if "rebootintofirmwareinterface" not in text:
            monitor.key("ctrl-alt-f2")
    raise RuntimeError("O console do usuário live não apareceu.")


def receive_live_report(vm, monitor, server, output):
    for _ in range(3):
        monitor.key("ctrl-alt-f2")
        monitor.key("ctrl-c")
        monitor.type_command(f"curl -fs --max-time 10 {probe_url(server)} | sh")
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline and vm.poll() is None:
            server.handle_request()
            if server.report is not None:
                text = server.report.decode("ascii", errors="replace")
                (output / "live-probe.txt").write_text(text, encoding="utf-8")
                print(text, end="", flush=True)
                if not re.fullmatch(
                    r"user=live\nkernel=[0-9][A-Za-z0-9._-]*-zen\nfilesystem=iso9660\n"
                    r"uefi=yes\nlive=yes\ninstaller=distro-installer [^\s]+\n", text,
                ):
                    raise RuntimeError("O relatório do convidado não confirmou o live UEFI, a ISO9660 e o kernel Zen.")
                return
    raise RuntimeError("O usuário live não devolveu a sondagem no canal virtual. Confira as capturas e o log do QEMU.")


def check_live(iso, output):
    output.mkdir(parents=True)
    disk = output / "blank.qcow2"
    subprocess.run(["qemu-img", "create", "-f", "qcow2", str(disk), "32G"], check=True)
    before = digest(disk)
    socket_path = output / "qmp.sock"
    with HTTPServer(("127.0.0.1", 0), ProbeHandler) as server:
        server.timeout = 1
        server.report = None
        vm = start_vm(iso, output, disk, socket_path)
        try:
            with connect_qmp(vm, socket_path, output / "qemu.log") as connection:
                monitor = Monitor(connection)
                select_live_entry(vm, monitor, output / "serial.log")
                wait_for_live(vm, monitor, output)
                receive_live_report(vm, monitor, server, output)
                monitor.command("quit")
            if vm.wait(timeout=10) != 0:
                raise RuntimeError("O QEMU encerrou com falha depois da sondagem live.")
        finally:
            if vm.poll() is None:
                vm.terminate()
                vm.wait(timeout=10)
            socket_path.unlink(missing_ok=True)
            if digest(disk) != before:
                raise RuntimeError("O disco virtual anexado em leitura mudou.")
            print(f"Disco descartável preservado com SHA-256 {before}.", flush=True)


if __name__ == "__main__":
    iso, output = map(lambda arg: Path(arg).resolve(), sys.argv[1:])
    check_live(iso, output)
