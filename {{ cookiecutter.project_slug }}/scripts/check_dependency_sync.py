"""Check that pip requirement files match the dependency declarations in pyproject.toml."""

import re
import sys
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def normalize_name(name: str) -> str:
    """Normalize a distribution name according to PEP 503."""
    return re.sub(r"[-_.]+", "-", name).lower()


def normalize_specifier(specifier: str) -> str:
    """Normalize Poetry's bare exact versions to pip's exact-version syntax."""
    specifier = specifier.strip()
    if not specifier:
        return ""
    if specifier[0].isdigit():
        return f"=={specifier}"
    return specifier


def parse_requirement_file(path: Path) -> dict[str, str]:
    """Read rendered requirement lines and return normalized name/specifier pairs."""
    requirements = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)(.*)", line)
        if not match:
            raise ValueError(f"Unsupported requirement line in {path}: {line}")
        name, specifier = match.groups()
        requirements[normalize_name(name)] = normalize_specifier(specifier)
    return requirements


def parse_poetry_dependencies(dependencies: dict) -> dict[str, str]:
    """Read a Poetry dependency group, excluding the Python runtime constraint."""
    parsed = {}
    for name, value in dependencies.items():
        if name == "python":
            continue
        if isinstance(value, str):
            specifier = value
        elif isinstance(value, dict):
            specifier = value.get("version", "")
        else:
            raise ValueError(f"Unsupported Poetry dependency declaration: {name}={value!r}")
        parsed[normalize_name(name)] = normalize_specifier(specifier)
    return parsed


def assert_same_dependencies(label: str, expected: dict, actual: dict) -> None:
    """Fail with a readable diff when dependency manifests diverge."""
    if expected == actual:
        print(f"{label}: synchronized ({len(expected)} dependencies)")
        return

    missing = sorted(set(expected) - set(actual))
    unexpected = sorted(set(actual) - set(expected))
    mismatched = sorted(
        name for name in set(expected) & set(actual) if expected[name] != actual[name]
    )
    details = [f"{label} dependency manifests are out of sync."]
    if missing:
        details.append(f"Missing from requirements: {missing}")
    if unexpected:
        details.append(f"Missing from pyproject: {unexpected}")
    if mismatched:
        details.append(
            "Version mismatches: "
            + repr({name: (expected[name], actual[name]) for name in mismatched})
        )
    raise SystemExit("\n".join(details))


def main() -> None:
    """Compare runtime, development, test, and production dependency declarations."""
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    poetry = pyproject["tool"]["poetry"]

    assert_same_dependencies(
        "Runtime",
        parse_poetry_dependencies(poetry.get("dependencies", {})),
        parse_requirement_file(ROOT / "requirements" / "base.txt"),
    )

    development = {}
    for group in ("dev", "test"):
        development.update(
            parse_poetry_dependencies(
                poetry.get("group", {}).get(group, {}).get("dependencies", {})
            )
        )
    assert_same_dependencies(
        "Development and test",
        development,
        parse_requirement_file(ROOT / "requirements" / "develop.txt"),
    )

    production = parse_poetry_dependencies(
        poetry.get("group", {}).get("production", {}).get("dependencies", {})
    )
    assert_same_dependencies(
        "Production",
        production,
        parse_requirement_file(ROOT / "requirements" / "production.txt"),
    )


if __name__ == "__main__":
    main()
