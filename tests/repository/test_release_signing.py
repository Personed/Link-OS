import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
REPO_URL = "https://packages.example.org/distro/x86_64"
TAG = "v0.1.0"


@unittest.skipUnless(shutil.which("gpg"), "GnuPG is required")
class ReleaseSigningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        root = Path(scratch.name)
        cls.repository_home, cls.repository_fingerprint = cls.make_key(root / "repository")
        cls.artifact_home, cls.artifact_fingerprint = cls.make_key(root / "artifacts")
        cls.repository = root / "repo" / "x86_64"
        cls.repository.mkdir(parents=True)
        cls.repository_key = cls.repository / "repository.asc"
        cls.artifact_key = root / "artifacts.asc"
        cls.repository_key.write_bytes(cls.gpg(cls.repository_home, "--armor", "--export"))
        cls.artifact_key.write_bytes(cls.gpg(cls.artifact_home, "--armor", "--export"))
        cls.package_name = "sample-1-1-any.pkg.tar.zst"
        for name in (cls.package_name, "distro.db", "distro.files"):
            path = cls.repository / name
            path.write_text(name, encoding="ascii")
            cls.gpg(cls.repository_home, "--detach-sign", str(path))
        for name, content in (
            ("source-info.json", "{}"), ("reused-packages.txt", ""), ("package-build-tools.txt", "fixture\n"),
        ):
            (cls.repository.parent / name).write_text(content, encoding="ascii")
        cls.iso = root / "iso"
        cls.iso.mkdir()
        for name in ("sample.iso", "packages.txt", "iso-build-tools.txt"):
            (cls.iso / name).write_text("fixture\n", encoding="ascii")
        cls.commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        xorriso = root / "xorriso"
        xorriso.write_text("#!/bin/sh\necho 'El Torito boot img : 1 UEFI y fixture'\n", encoding="ascii")
        xorriso.chmod(0o700)
        cls.path = f"{root}:{os.environ['PATH']}"
        cls.bundle = root / "bundle"
        cls.prepare_bundle(cls.bundle, separated=True)

    @classmethod
    def make_key(cls, home):
        home.mkdir(mode=0o700)
        if gpgconf := shutil.which("gpgconf"):
            cls.addClassCleanup(subprocess.run, [gpgconf, "--homedir", str(home), "--kill", "gpg-agent"],
                                check=False, capture_output=True)
        cls.gpg(home, "--quick-generate-key", f"{home.name} <{home.name}@invalid>", "ed25519", "sign", "1d")
        records = cls.gpg(home, "--with-colons", "--list-keys").decode().splitlines()
        return home, next(record.split(":")[9] for record in records if record.startswith("fpr:"))

    @staticmethod
    def gpg(home, *arguments):
        return subprocess.run([
            "gpg", "--batch", "--homedir", str(home), "--pinentry-mode", "loopback", "--passphrase", "",
            *arguments,
        ], check=True, capture_output=True).stdout

    @classmethod
    def prepare_bundle(cls, output, separated):
        home = cls.artifact_home if separated else cls.repository_home
        key_file, fingerprint = (cls.artifact_key.name, cls.artifact_fingerprint) if separated else (
            cls.repository_key.name, cls.repository_fingerprint,
        )
        command = [str(ROOT / "scripts/prepare-release"), "--key-file", key_file, "--fingerprint", fingerprint,
                   "prepare", "--iso", str(cls.iso), "--repo", str(cls.repository), "--output", str(output),
                   "--repo-name", "distro", "--repo-url", REPO_URL, "--tag", TAG]
        if separated:
            command.extend(("--artifact-public-key", cls.artifact_key.name, "--repository-key-file",
                            cls.repository_key.name, "--repository-fingerprint", cls.repository_fingerprint))
        result = subprocess.run(command, cwd=cls.artifact_key.parent,
                                env={**os.environ, "GNUPGHOME": str(home), "PATH": cls.path},
                                capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr)

    def verify_bundle(self, bundle, *arguments, separated=True):
        if separated:
            key_file, fingerprint = self.artifact_key.name, self.artifact_fingerprint
            repository = ["--repository-key-file", self.repository_key.name,
                          "--repository-fingerprint", self.repository_fingerprint]
        else:
            key_file, fingerprint = self.repository_key.name, self.repository_fingerprint
            repository = []
        return subprocess.run([
            str(ROOT / "scripts/prepare-release"), "--key-file", key_file, "--fingerprint", fingerprint,
            "verify", str(bundle), "--internal", *repository, *arguments,
        ], capture_output=True, text=True)

    def test_split_bundle_verifies_both_public_keys(self):
        result = self.verify_bundle(self.bundle, "--expected-tag", TAG, "--expected-commit", self.commit)
        self.assertEqual(result.returncode, 0, result.stderr)
        metadata = json.loads((self.bundle / "build-info.json").read_text())
        self.assertEqual(metadata["signing_fingerprint"], self.artifact_fingerprint)
        self.assertEqual(metadata["repository_signing_fingerprint"], self.repository_fingerprint)

    def test_legacy_single_key_bundle_still_verifies(self):
        with tempfile.TemporaryDirectory() as scratch:
            bundle = Path(scratch) / "bundle"
            self.prepare_bundle(bundle, separated=False)
            result = self.verify_bundle(bundle, separated=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_split_bundle_rejects_equal_fingerprints_and_wrong_ref(self):
        for arguments, message in (
            (("--repository-fingerprint", self.artifact_fingerprint), "fingerprints distintos"),
            (("--expected-tag", "v0.2.0"), "tag assinada difere"),
            (("--expected-commit", "0" * 40), "commit assinado difere"),
        ):
            with self.subTest(message=message):
                result = self.verify_bundle(self.bundle, *arguments)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    @unittest.skipUnless(shutil.which("gpgv"), "gpgv is required by repository publication")
    def test_publish_rejects_artifact_key_signing_a_pacman_package(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            bundle = root / "bundle"
            shutil.copytree(self.bundle, bundle)
            package = self.repository / self.package_name
            wrong_signature = root / f"{self.package_name}.sig"
            self.gpg(self.artifact_home, "--output", str(wrong_signature), "--detach-sign", str(package))
            archive = bundle / "pacman-repo.tar"
            with tarfile.open(archive, "w") as tar:
                for path in self.repository.iterdir():
                    tar.add(wrong_signature if path.name == wrong_signature.name else path, arcname=path.name)
            metadata_path = bundle / "build-info.json"
            metadata = json.loads(metadata_path.read_text())
            with archive.open("rb") as stream:
                metadata["repository_archive_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            manifest = bundle / "SHA256SUMS"
            names = [line.split("  ", 1)[1] for line in manifest.read_text().splitlines()]
            manifest.write_text("".join(
                f"{hashlib.sha256((bundle / name).read_bytes()).hexdigest()}  {name}\n" for name in names
            ), encoding="ascii")
            self.gpg(self.artifact_home, "--yes", "--detach-sign", str(manifest))
            aws = root / "aws"
            aws.write_text("#!/bin/sh\necho unexpected-aws-call >&2\nexit 1\n", encoding="ascii")
            aws.chmod(0o700)
            result = subprocess.run([
                str(ROOT / "scripts/release-repo"), "--repo-url", REPO_URL, "--key-file", self.repository_key.name,
                "publish", str(bundle), "--artifact-key-file", self.artifact_key.name,
                "--artifact-fingerprint", self.artifact_fingerprint, "--repo-name", "distro",
                "--bucket", "example", "--prefix", "distro/x86_64",
            ], env={**os.environ, "PATH": f"{root}:{os.environ['PATH']}",
                    "DISTRO_SIGNING_FINGERPRINT": self.repository_fingerprint}, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Assinaturas e checksums verificados", result.stdout)
        self.assertIn("gpgv", result.stderr)
        self.assertNotIn("unexpected-aws-call", result.stderr)
