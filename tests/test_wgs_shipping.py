"""The nextflow role must ship the WGS files to /shared/nextflow and install what wgs-data.sh needs on the login."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
TASKS = yaml.safe_load((ROOT / "ansible/roles/nextflow/tasks/main.yml").read_text())
VALIDATE = (ROOT / "scripts/validate.sh").read_text()
FILES = ("wgs.nf", "wgs-arrow.py", "wgs-data.sh")


def task_named(fragment):
    return next(t for t in TASKS if fragment in t["name"])


def test_wgs_files_are_in_the_copy_loop_and_exist():
    loop = task_named("exercise pipeline")["loop"]
    for name in FILES:
        assert name in loop
        assert (ROOT / "ansible/roles/nextflow/files" / name).is_file()


def test_login_gets_samtools_for_wgs_data():
    packages = task_named("Install Java")["ansible.builtin.apt"]["name"]
    assert "samtools" in packages and "curl" in packages


def test_validate_checks_the_wgs_files_are_shipped():
    for name in FILES:
        assert name in VALIDATE
