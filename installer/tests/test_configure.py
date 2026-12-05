import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import types
import unittest
from unittest.mock import call, patch


ROOT = Path(__file__).resolve().parents[2]


def load_installer():
    source = "installer/configure.py.in"
    rendered = subprocess.check_output(["scripts/render-config", source], cwd=ROOT, text=True)
    installer = types.ModuleType("installer_configure")
    installer.__file__ = str(ROOT / source)
    exec(compile(rendered, installer.__file__, "exec"), installer.__dict__)
    return installer


class DiskSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.installer = load_installer()

    def setUp(self):
        self.disk = {
            "name": "/dev/vda", "size": 32 * 1024**3, "log-sec": 512,
            "model": "Virtio", "serial": "example-private-serial",
            "ro": False, "rm": False, "mountpoints": [None],
        }

    def test_lists_eligible_disks_without_serials(self):
        zram = dict(self.disk, name="/dev/zram0", size=8 * 1024**3)
        occupied = dict(self.disk, name="/dev/vdb", children=[{"name": "/dev/vdb1"}])
        disks = {disk["name"]: disk for disk in (zram, occupied, self.disk)}
        stdout = io.StringIO()
        with (
            patch.object(self.installer, "get_disks", return_value=disks),
            patch.object(self.installer, "stat") as stat,
            patch.object(self.installer, "Path") as path,
            patch.object(self.installer, "run", return_value="") as run,
            patch("builtins.input", return_value="/dev/vda"),
            contextlib.redirect_stdout(stdout),
        ):
            stat.S_ISBLK.return_value = True
            block_dir = path.return_value.__truediv__.return_value
            block_dir.__truediv__.return_value.iterdir.return_value = ()
            self.assertEqual(self.installer.choose_disk(), self.disk)
        output = stdout.getvalue()
        self.assertIn("/dev/vda  32.0 GiB  Virtio", output)
        self.assertNotIn("/dev/zram0", output)
        self.assertNotIn("/dev/vdb", output)
        self.assertNotIn(self.disk["serial"], output)
        self.assertEqual(run.call_count, 2)

    def test_requires_exact_confirmation_after_displaying_layout(self):
        layout = self.installer.partition_layout(self.disk)
        with (
            patch("builtins.input", return_value="APAGAR /dev/vdb") as confirm,
            contextlib.redirect_stdout(io.StringIO()) as stdout,
        ):
            with self.assertRaisesRegex(ValueError, "Instalação cancelada"):
                self.installer.confirm_install(self.disk, layout)
            confirm.assert_called_once()
            self.assertIn("APAGAR /dev/vda", confirm.call_args.args[0])
        for text in ("/dev/vda", "GPT", "FAT32", "1024 MiB", "/boot", "BTRFS", "@home", "compress=zstd:1"):
            with self.subTest(text=text):
                self.assertIn(text, stdout.getvalue())
        with patch("builtins.input", return_value="APAGAR /dev/vda"), contextlib.redirect_stdout(io.StringIO()):
            self.installer.confirm_install(self.disk, layout)


class InstallDependencyTests(unittest.TestCase):
    def test_unsatisfied_dependency_stops_before_mounts_and_credentials(self):
        installer = load_installer()
        disk = {"name": "/dev/vda"}
        detail = ":: unable to satisfy dependency 'qt6-base=6.12.1' required by quickshell-link-os\n"
        failure = subprocess.CalledProcessError(1, "pacman", output=detail)
        with (
            TemporaryDirectory() as directory,
            patch.object(installer, "get_disks", return_value={disk["name"]: disk}),
            patch.object(installer, "validate_disk"),
            patch.object(installer, "wait_for_live_time_sync"),
            patch.object(installer, "credentials") as credentials,
            patch.object(installer, "run") as run,
            patch.object(installer.subprocess, "run", side_effect=failure) as resolve,
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()) as stderr,
        ):
            work = Path(directory)
            with self.assertRaisesRegex(ValueError, "não resolveram as dependências antes do particionamento"):
                installer.setup({}, disk, "tester", work)

            config = work / "pacman-preflight.conf"
            db = work / "db"
            pacman = ("pacman", "--config", config, "--dbpath", db)
            self.assertIn("SigLevel = Required TrustedOnly", config.read_text())
            self.assertIn(f"Server = {installer.LIVE_REPO.as_uri()}", config.read_text())
            run.assert_called_once_with(*pacman, "-Sy")
            resolve.assert_called_once_with(
                [*pacman, "-S", "--print", "--noconfirm", *installer.DISTRO_PACKAGES],
                check=True, text=True, stdout=subprocess.PIPE,
            )
            self.assertEqual(stderr.getvalue(), detail)
            credentials.assert_not_called()
            self.assertEqual(work.stat().st_mode & 0o777, 0o700)
            self.assertCountEqual(work.iterdir(), [config, db])


class TargetCleanupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.installer = load_installer()

    def test_stops_target_keyring_before_recursive_unmount(self):
        with TemporaryDirectory() as directory, patch.object(self.installer, "run") as run:
            target = Path(directory)
            keyring = target / "etc/pacman.d/gnupg"

            with self.subTest(keyring_exists=False):
                self.installer.unmount_target(target)
                run.assert_called_once_with("umount", "--recursive", target)
            run.reset_mock()
            with self.subTest(keyring_exists=True):
                keyring.mkdir(parents=True)
                self.installer.unmount_target(target)
                self.assertEqual(run.call_args_list, [
                    call("gpgconf", "--homedir", keyring, "--kill", "all"),
                    call("umount", "--recursive", target),
                ])

    def test_reports_partial_disk_only_after_archinstall_handoff(self):
        installer = self.installer
        disk = {"name": "/dev/vda"}
        for stage in ("credentials", "archinstall"):
            with self.subTest(stage=stage), TemporaryDirectory() as directory:
                root = Path(directory)
                work = root / "work"
                logdir = root / "archinstall"
                target = root / "target"
                work.mkdir()
                remap = {"/var/log/archinstall": logdir, "/mnt/distro-install": target}
                stdout = io.StringIO()
                stderr = io.StringIO()

                def interrupt_archinstall(*args, **kwargs):
                    if args[0] == "archinstall":
                        (work / "logs/install.log").write_text("pacstrap interrompido\n")
                        raise KeyboardInterrupt

                with (
                    patch.object(installer, "Path", side_effect=lambda value: remap.get(value, Path(value))),
                    patch.object(installer, "get_disks", return_value={disk["name"]: disk}),
                    patch.object(installer, "validate_disk"),
                    patch.object(installer, "wait_for_live_time_sync"),
                    patch.object(installer, "check_install_dependencies"),
                    patch.object(installer, "credentials", return_value={}) as credentials,
                    patch.object(installer, "run", side_effect=interrupt_archinstall) as run,
                    patch.object(
                        installer.subprocess, "run",
                        return_value=types.SimpleNamespace(returncode=0 if stage == "archinstall" else 1),
                    ),
                    patch.object(installer, "unmount_target") as unmount,
                    contextlib.redirect_stdout(stdout),
                    contextlib.redirect_stderr(stderr),
                ):
                    if stage == "credentials":
                        credentials.side_effect = KeyboardInterrupt
                    with self.assertRaises(KeyboardInterrupt):
                        installer.setup({}, disk, "tester", work)

                self.assertFalse((work / "user_credentials.json").exists())
                self.assertFalse(target.exists())
                self.assertIn(call("umount", logdir), run.call_args_list)
                self.assertNotIn("Instalação concluída", stdout.getvalue())
                logs = list(logdir.glob("install-*.log"))
                if stage == "archinstall":
                    unmount.assert_called_once_with(target)
                    self.assertIn("O disco virtual /dev/vda pode conter uma instalação parcial.", stderr.getvalue())
                    self.assertIn("novo disco virtual vazio", stderr.getvalue())
                    self.assertEqual(len(logs), 1)
                    self.assertEqual(logs[0].stat().st_mode & 0o777, 0o600)
                else:
                    unmount.assert_not_called()
                    self.assertEqual(stderr.getvalue(), "")
                    self.assertEqual(logs, [])


@unittest.skipUnless(importlib.util.find_spec("archinstall"), "Requires the Archinstall package")
class ArchinstallProfileTests(unittest.TestCase):
    def test_checks_bootloader_and_normalized_profile(self):
        from archinstall.lib.hardware import SysInfo
        from archinstall.lib.models.device import PartitionTable, SectorSize, Size, Unit

        installer = load_installer()
        profile = subprocess.check_output(
            ["scripts/render-config", "installer/user_configuration.json.in"], cwd=ROOT, text=True,
        )
        disk_path = Path("/dev/link-os-test")
        for sector in (512, 4096):
            with self.subTest(sector=sector):
                disk = {"name": str(disk_path), "size": 24 * 1024**3, "log-sec": sector}
                total_size = Size(disk["size"], Unit.B, SectorSize(sector, Unit.B))
                device = types.SimpleNamespace(device_info=types.SimpleNamespace(path=disk_path, total_size=total_size))
                discovery = types.SimpleNamespace(partition_table=PartitionTable.GPT, get_device={disk_path: device}.get)
                module = types.ModuleType("archinstall.lib.disk.device_handler")
                module.device_handler = discovery
                config = json.loads(profile)
                config["disk_config"] = installer.partition_layout(disk)
                config["hostname"] = "link-os-test"
                config["timezone"] = "America/Sao_Paulo"
                config["locale_config"].update(kb_layout="br-abnt2", sys_lang="pt_BR.UTF-8")
                with patch.dict(sys.modules, {module.__name__: module}):
                    with patch.object(SysInfo, "has_uefi", return_value=True):
                        installer.validate_profile(config)
                        with self.assertRaisesRegex(ValueError, "normalizou kernels"):
                            installer.validate_profile(dict(config, kernels=[]))
                    with patch.object(SysInfo, "has_uefi", return_value=False):
                        with self.assertRaisesRegex(ValueError, "Archinstall recusou o bootloader"):
                            installer.validate_profile(config)
