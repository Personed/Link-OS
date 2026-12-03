"""Collect the makepkg source declarations as structured release metadata."""
import json
from pathlib import Path
import sys

info = {}
for path in sorted(Path(sys.argv[1]).iterdir()):
    fields = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        field, separator, value = line.strip().partition(" = ")
        if separator:
            fields.setdefault(field, []).append(value)
    info[path.name] = fields

json.dump(info, sys.stdout, indent=2, sort_keys=True)
print()
