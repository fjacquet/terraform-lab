"""dashboards.yml copies the platform's dashboards with their folders (the role's own copy fails on ansible-core 2.19+)."""

import getpass
import grp
import os
import subprocess
import sys
from pathlib import Path

import pytest

ANSIBLE = Path(__file__).resolve().parents[1] / "ansible"


def _copy(tmp_path, platform):
    inventory = tmp_path / "hosts.ini"
    inventory.write_text(
        f"[login]\nlogin ansible_connection=local ansible_become=false\n"
        f"[all:vars]\nplatform={platform}\nansible_python_interpreter={sys.executable}\n"
    )
    dest = tmp_path / "dashboards"
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        "dashboards.yml",
        "-i",
        str(inventory),
        "-e",
        f"monitoring_dashboards_dest={dest}",
        "-e",
        f"monitoring_dashboards_owner={getpass.getuser()}",
        "-e",
        f"monitoring_dashboards_group={grp.getgrgid(os.getgid()).gr_name}",
    ]
    result = subprocess.run(
        cmd, cwd=ANSIBLE, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return dest


@pytest.mark.parametrize(
    "platform, folders",
    [("aws", {"Cluster"}), ("physical", {"Cluster", "iDRAC", "PowerScale"})],
)
def test_the_platform_folders_arrive_with_their_dashboards(tmp_path, platform, folders):
    dest = _copy(tmp_path, platform)
    assert {p.name for p in dest.iterdir() if p.is_dir()} == folders
    assert (dest / "Cluster/hpc-cluster.json").is_file()
    assert (oct(dest.stat().st_mode & 0o777)) == "0o755"
