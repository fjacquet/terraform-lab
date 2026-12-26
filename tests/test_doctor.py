"""scripts/doctor.sh supposes nothing: it runs on a computer that has nothing, and says how to fix each point."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

AWS = """#!/bin/bash
case "$*" in
  *get-caller-identity*) echo user ;;
  *get-service-quota*) echo {quota}.0 ;;
  *describe-instance-types*) echo 8 ;;
  *describe-instance-type-offerings*) echo {offered} ;;
esac
"""
# OpenTofu warns on the standard output before it answers.
TOFU = """#!/bin/bash
printf 'Warning: Due to the problems above\\n"m8i.2xlarge=2"\\n'
"""


@pytest.fixture
def computer(tmp_path):
    """A copy of the script in an empty repository, and a computer with only the basic commands."""
    for folder in ("scripts", "demos", "tf/.terraform", ".venv/bin", "bin", ".ssh"):
        (tmp_path / folder).mkdir(parents=True)
    shutil.copy(ROOT / "scripts/doctor.sh", tmp_path / "scripts")

    def program(name, text="#!/bin/bash\n"):
        file = tmp_path / name
        file.write_text(text)
        file.chmod(0o755)

    def run(*args):
        return subprocess.run(
            ["/bin/bash", str(tmp_path / "scripts/doctor.sh"), *args],
            env={"PATH": f"{tmp_path}/bin{os.pathsep}/usr/bin:/bin", "HOME": str(tmp_path)},
            capture_output=True,
            text=True,
            check=False,
        )  # fmt: skip

    def ready(quota=64, offered="m8i.2xlarge"):
        for name in ("bin/uv", ".venv/bin/demo", "bin/ssh", "bin/gtar", "bin/az"):
            program(name)
        program("bin/tofu", TOFU)
        program("bin/aws", AWS.format(quota=quota, offered=offered))
        (tmp_path / ".ssh/id_ed25519").touch()
        (tmp_path / ".ssh/id_ed25519.pub").touch()
        (tmp_path / "demos/acme.tfvars").write_text('allowed_ips = ["203.0.113.4/32"]')

    return tmp_path, run, ready


def test_a_bare_computer_gets_a_fix_for_everything(computer):
    _, run, _ = computer
    done = run("acme")
    assert done.returncode == 1 and not done.stderr
    lines = done.stdout.splitlines()
    missing = [i for i, line in enumerate(lines) if line.startswith("MISSING")]
    assert len(missing) >= 4
    assert all("fix: " in lines[i + 1] for i in missing)


def test_a_ready_computer(computer):
    _, run, ready = computer
    ready()
    done = run("acme")
    assert done.returncode == 0, done.stdout
    assert "2 x m8i.2xlarge" in done.stdout and "MISSING" not in done.stdout
    assert "uv run demo validate acme" in done.stdout


@pytest.mark.parametrize(
    ("world", "message"),
    [({"quota": 8}, "needs 16 processors"), ({"offered": ""}, "m8i.2xlarge in")],
)
def test_what_aws_cannot_give_is_said_before_the_build(computer, world, message):
    _, run, ready = computer
    ready(**world)
    done = run("acme")
    assert done.returncode == 1 and message in done.stdout


def test_forgotten_value(computer):
    folder, run, ready = computer
    ready()
    (folder / "demos/acme.tfvars").write_text('allowed_ips = ["CHANGE_ME/32"]')
    assert "CHANGE_ME" in run("acme").stdout


def test_it_only_reads():
    text = (ROOT / "scripts/doctor.sh").read_text()
    asked = re.findall(r"\bask (?:sts|ec2|service-quotas) (\S+)", text)
    assert len(asked) == 4
    assert all(name.startswith(("get-", "describe-")) for name in asked)


@pytest.mark.parametrize("value", ["/32", "203.0.113.4", "home"])
def test_address_that_is_not_one(computer, value):
    folder, run, ready = computer
    ready()
    (folder / "demos/acme.tfvars").write_text(f'allowed_ips = ["{value}"]')
    done = run("acme")
    assert done.returncode == 1 and "MISSING  allowed_ips" in done.stdout
