"""Generate a pairwise covering set of valid Cookiecutter configurations."""
from pathlib import Path
import subprocess
import sys
import tempfile

from allpairspy import AllPairs

ROOT = Path(__file__).resolve().parents[2]
PARAMETERS = {
    "database_engine": ["sqlite", "postgresql", "mysql", "sqlserver"],
    "use_drf": ["y", "n"],
    "use_swagger": ["y", "n"],
    "use_docker": ["y", "n"],
    "use_celery": ["y", "n"],
    "use_sentry": ["n", "y"],
    "cloud_storage": ["none", "s3", "silo", "gcloud", "azure"],
    "celery_broker": ["redis", "rabbitmq"],
}
NAMES = list(PARAMETERS)


def valid_partial_configuration(values):
    current = dict(zip(NAMES, values))
    if current.get("use_drf") == "n" and current.get("use_swagger") == "y":
        return False
    if current.get("cloud_storage") == "silo" and current.get("use_docker") == "n":
        return False
    return True


with tempfile.TemporaryDirectory(prefix="cookiecutter-pairwise-") as temporary:
    output = Path(temporary)
    combinations = list(AllPairs(list(PARAMETERS.values()), filter_func=valid_partial_configuration))
    for index, values in enumerate(combinations):
        configuration = dict(zip(NAMES, values))
        slug = f"pairwise_{index:03d}"
        arguments = [
            sys.executable,
            "-m",
            "cookiecutter",
            "--no-input",
            ".",
            "--output-dir",
            str(output),
            f"project_name=Pairwise {index:03d}",
            f"project_slug={slug}",
            "author_name=CI",
            *(f"{name}={value}" for name, value in configuration.items()),
        ]
        subprocess.run(arguments, cwd=ROOT, check=True)
        generated = output / slug
        if not (generated / ".env").is_file():
            raise SystemExit(f"{slug}: post-generation hook did not create .env")
        subprocess.run(
            [sys.executable, "scripts/check_dependency_sync.py"],
            cwd=generated,
            check=True,
        )
        if configuration["use_docker"] == "y":
            subprocess.run(["docker", "compose", "config", "--quiet"], cwd=generated, check=True)
        print(f"Validated {slug}: {configuration}")

print(f"Validated {len(combinations)} pairwise configurations.")
