#!/usr/bin/env python3
"""Confere o contrato do distroctl doctor usando o binário de release."""
import json
import platform
import re
import subprocess
import sys

EXIT_CODES = {"healthy": 0, "not_applicable": 0, "problem": 1, "unavailable": 3}
HUMAN_STATES = r"saudável|não aplicável|problema|indisponível"


def main():
    command = [
        "cargo", "run", "--quiet", "--release", "--locked", "--offline",
        "--manifest-path", sys.argv[1], "--", "doctor",
    ]

    def doctor(*arguments):
        return subprocess.run(
            [*command, *arguments], capture_output=True, encoding="utf-8", timeout=30,
        )

    structured = doctor("--json")
    assert structured.returncode in EXIT_CODES.values(), structured.stderr
    report = json.loads(structured.stdout)
    assert report["schema_version"] == 1, report
    assert structured.returncode == EXIT_CODES[report["status"]], report
    checks = report["checks"]
    by_id = {check["id"]: check for check in checks}
    assert len(by_id) == len(checks), "IDs de checagem repetidos"
    assert all(check["status"] in EXIT_CODES for check in checks), checks
    distribution = platform.freedesktop_os_release()["ID"]
    assert by_id["os"]["detail"].endswith(f"(ID={distribution})"), by_id["os"]
    assert by_id["kernel"]["detail"].startswith(f"{platform.release()} ("), by_id["kernel"]

    human = doctor()
    assert human.returncode in EXIT_CODES.values(), human.stderr
    labels = re.findall(rf"^(.+?) \[(?:{HUMAN_STATES})\] ", human.stdout, re.MULTILINE)
    assert labels == [check["label"] for check in checks], human.stdout

    invalid = doctor("--invalid")
    assert (invalid.returncode, invalid.stdout) == (2, ""), invalid
    assert "distroctl doctor [--json]" in invalid.stderr, invalid.stderr
    print(f"distroctl doctor: esquema 1, {len(checks)} checagens e códigos de saída verificados.")


if __name__ == "__main__":
    main()
