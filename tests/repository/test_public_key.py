import pathlib
import runpy
import shutil
import subprocess
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]


@unittest.skipUnless(shutil.which("gpg"), "GnuPG is required")
class PublicKeyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = tempfile.TemporaryDirectory()
        cls.addClassCleanup(fixture.cleanup)
        cls.directory = pathlib.Path(fixture.name)
        cls.signer = cls.directory / "signer"
        cls.signer.mkdir(mode=0o700)
        if gpgconf := shutil.which("gpgconf"):
            cls.addClassCleanup(subprocess.run, [
                gpgconf, "--homedir", str(cls.signer), "--kill", "gpg-agent",
            ], check=False, capture_output=True)

        cls.gpg("--quick-generate-key", "Repository Test Key <test@invalid>", "ed25519", "cert", "1d")
        records = cls.gpg("--with-colons", "--list-keys").decode().splitlines()
        cls.fingerprint = next(record.split(":")[9] for record in records if record.startswith("fpr:"))
        cls.gpg("--quick-add-key", cls.fingerprint, "ed25519", "sign", "1d")

        public = cls.gpg("--armor", "--export", cls.fingerprint)
        secret = cls.gpg("--armor", "--export-secret-keys", cls.fingerprint)
        cls.public = cls.directory / "public.asc"
        cls.mixed = cls.directory / "mixed.asc"
        cls.public.write_bytes(public)
        cls.mixed.write_bytes(public + secret)
        cls.import_release_key = staticmethod(runpy.run_path(str(ROOT / "scripts/prepare-release"))["import_key"])

    @classmethod
    def gpg(cls, *args):
        return subprocess.run([
            "gpg", "--batch", "--homedir", str(cls.signer),
            "--pinentry-mode", "loopback", "--passphrase", "", *args,
        ], check=True, capture_output=True).stdout

    def inspect_build_key(self, key, verifier):
        return subprocess.run([
            "bash", "-c", 'source scripts/lib/common.sh; fingerprint_of "$1" "$2"',
            "public-key-test", str(key), verifier,
        ], cwd=ROOT, capture_output=True, text=True)

    def test_build_accepts_public_signing_subkey(self):
        with tempfile.TemporaryDirectory() as verifier:
            result = self.inspect_build_key(self.public, verifier)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), self.fingerprint)

    def test_build_rejects_input_containing_secret_material(self):
        with tempfile.TemporaryDirectory() as verifier:
            result = self.inspect_build_key(self.mixed, verifier)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_release_accepts_public_signing_subkey(self):
        with tempfile.TemporaryDirectory() as verifier:
            self.import_release_key(pathlib.Path(verifier), self.public, self.fingerprint)

    def test_release_rejects_input_containing_secret_material(self):
        with tempfile.TemporaryDirectory() as verifier:
            with self.assertRaisesRegex(ValueError, "material privado"):
                self.import_release_key(pathlib.Path(verifier), self.mixed, self.fingerprint)
