#!/usr/bin/env python3
"""Boot a development ISO by UEFI and inspect the live console in QEMU."""

import hashlib
import json
from pathlib import Path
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
        return json.loads(self.stream.readline())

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


iso, output = map(lambda arg: Path(arg).resolve(), sys.argv[1:])
output.mkdir(parents=True)
firmware = Path("/usr/share/OVMF/OVMF_CODE_4M.fd")
disk = output / "blank.qcow2"
subprocess.run(["qemu-img", "create", "-f", "qcow2", str(disk), "32G"], check=True)
before = digest(disk)
socket_path = output / "qmp.sock"
with (output / "qemu.log").open("w") as log:
    vm = subprocess.Popen([
        "qemu-system-x86_64", "-machine", "q35,accel=kvm:tcg", "-m", "4096", "-smp", "2",
        "-bios", str(firmware), "-boot", "order=d", "-cdrom", str(iso),
        "-drive", f"if=virtio,format=qcow2,readonly=on,file={disk}",
        "-nic", "user,model=virtio-net-pci", "-vga", "virtio", "-display", "none",
        "-serial", f"file:{output / 'serial.log'}",
        "-qmp", f"unix:{socket_path},server=on,wait=off",
    ], stdout=log, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + 25
        while not socket_path.exists() and time.monotonic() < deadline and vm.poll() is None:
            time.sleep(0.25)
        with socket.socket(socket.AF_UNIX) as connection:
            connection.settimeout(10)
            connection.connect(str(socket_path))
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
