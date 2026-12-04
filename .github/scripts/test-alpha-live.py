#!/usr/bin/env python3
"""Boot a development ISO by UEFI and inspect the live console in QEMU."""

import hashlib
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time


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
        self.command("human-monitor-command", **{"command-line": f"sendkey {name} 40"})

    def type_command(self, line):
        translation = {" ": "spc", "-": "minus", "/": "slash", ".": "dot"}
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


def check_live(iso, output):
    output.mkdir(parents=True)
    disk = output / "blank.qcow2"
    subprocess.run(["qemu-img", "create", "-f", "qcow2", str(disk), "32G"], check=True)
    before = digest(disk)
    socket_path = output / "qmp.sock"
    vm = start_vm(iso, output, disk, socket_path)
    try:
        with connect_qmp(vm, socket_path, output / "qemu.log") as connection:
            monitor = Monitor(connection)
            deadline = time.monotonic() + 330
            screenshot = output / "live-console.ppm"
            live = False
            while time.monotonic() < deadline and vm.poll() is None:
                contents = capture(monitor, screenshot)
                (output / "live-console.txt").write_text(contents, encoding="utf-8")
                collapsed = "".join(contents.lower().split())
                if "distro-live" in collapsed or ("distrolive" in collapsed and "senha" in collapsed):
                    live = True
                    break
                monitor.key("ctrl-alt-f2")
                time.sleep(8)
            if not live:
                raise RuntimeError("O login live não apareceu no console virtual.")
            monitor.type_command("findmnt /run/archiso/bootmnt")
            monitor.type_command("uname -r")
            time.sleep(3)
            contents = capture(monitor, screenshot)
            (output / "live-console.txt").write_text(contents, encoding="utf-8")
            print(contents, flush=True)
            folded = contents.lower().replace(" ", "")
            if "iso9660" not in folded or "-zen" not in folded:
                raise RuntimeError("A captura não confirmou a montagem ISO9660 e o kernel Zen.")
            monitor.command("quit")
        vm.wait(timeout=10)
    finally:
        if vm.poll() is None:
            vm.terminate()
            vm.wait(timeout=10)
        socket_path.unlink(missing_ok=True)
    if digest(disk) != before:
        raise RuntimeError("O disco virtual anexado em leitura mudou.")
    print(f"Disco descartável preservado com SHA-256 {before}.")


if __name__ == "__main__":
    iso, output = map(lambda arg: Path(arg).resolve(), sys.argv[1:])
    check_live(iso, output)
