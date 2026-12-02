import keyword
import re
import sys

project_slug = "{{ cookiecutter.project_slug }}"

if not re.fullmatch(r"[a-z][a-z0-9_]*", project_slug):
    print(
        "Error: project_slug must be a valid lowercase Python package name "
        "(start with a letter; use only lowercase letters, digits, and underscores).",
        file=sys.stderr,
    )
    raise SystemExit(1)

if keyword.iskeyword(project_slug):
    print(
        f"Error: project_slug {project_slug!r} is a reserved Python keyword.",
        file=sys.stderr,
    )
    raise SystemExit(1)
