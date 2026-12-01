"""Fail CI when generated container images are not digest-pinned."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
FILES = [
    ROOT / "{{ cookiecutter.project_slug }}/docker-compose.yml",
    ROOT / "{{ cookiecutter.project_slug }}/docker/production/Dockerfile",
    ROOT / "{{ cookiecutter.project_slug }}/docker/develop/Dockerfile",
]
IMAGE_LINE = re.compile(r"^\s*image:\s*(\S+)")
FROM_LINE = re.compile(r"^\s*FROM\s+(\S+)", re.IGNORECASE)
DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")

errors = []
for path in FILES:
    for line_number, line in enumerate(path.read_text().splitlines(), start=1):
        match = IMAGE_LINE.match(line) or FROM_LINE.match(line)
        if match and not DIGEST.search(match.group(1)):
            errors.append(f"{path.relative_to(ROOT)}:{line_number}: {match.group(1)}")

if errors:
    raise SystemExit(
        "Container images must be pinned by immutable sha256 digest:\n"
        + "\n".join(errors)
    )

print("All generated Docker image references are digest-pinned.")
