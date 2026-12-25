"""Templates of the physical roles rendered locally from the example inventory (no machine is touched)."""

import re
import subprocess
import sys
from pathlib import Path

import jinja2
import pytest
import yaml
from conftest import PHYSICAL_HOSTS

ROOT = Path(__file__).resolve().parents[1]
ANSIBLE = ROOT / "ansible"
ROLES = ANSIBLE / "roles"

PLAYBOOK = """---
- hosts: login:compute
  connection: local
  gather_facts: false
  vars_files:
    - {rails_defaults}
    - {slurm_node_defaults}
  tasks:
{tasks}
"""
TASK = """    - ansible.builtin.template:
        src: {src}
        dest: {out}/{{{{ inventory_hostname }}}}.{name}
        mode: "0644"
"""
TEMPLATES = [
    ("rails/templates/hpc-nic-tune.sh.j2", "tune.sh"),
    ("rails/templates/hpc-nic-tune.service.j2", "tune.service"),
    ("rails/templates/netplan-hpc.yaml.j2", "netplan.yaml"),
    ("slurm_node/templates/hpc-node-check.sh.j2", "check.sh"),
    ("slurm_node/templates/90-hpc-check.sh.j2", "prolog.sh"),
    ("slurm_node/templates/task_prolog.sh.j2", "taskprolog.sh"),
]


def render(tmp_path):
    tasks = "".join(
        TASK.format(src=ROLES / src, out=tmp_path, name=name) for src, name in TEMPLATES
    )
    playbook = tmp_path / "render.yml"
    playbook.write_text(
        PLAYBOOK.format(
            tasks=tasks,
            rails_defaults=ROLES / "rails/defaults/main.yml",
            slurm_node_defaults=ROLES / "slurm_node/defaults/main.yml",
        )
    )
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        str(playbook),
        "-i",
        str(PHYSICAL_HOSTS),
    ]
    result = subprocess.run(
        cmd, cwd=ANSIBLE, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_templates_render_and_scripts_are_valid_bash(tmp_path):
    render(tmp_path)
    for script in ("tune.sh", "check.sh", "prolog.sh", "taskprolog.sh"):
        for host in ("c1", "c8", "login"):
            path = tmp_path / f"{host}.{script}"
            assert path.is_file()
            assert (
                subprocess.run(["bash", "-n", str(path)], check=False).returncode == 0
            ), path


def test_compute_gets_both_rails_and_the_login_none_of_the_roce_qos(tmp_path):
    render(tmp_path)
    compute = (tmp_path / "c1.tune.sh").read_text()
    assert (
        "ens1f0np0" in compute and "ens2f0np0" in compute and "try mlnx_qos" in compute
    )
    login = (tmp_path / "login.tune.sh").read_text()
    assert "try mlnx_qos" not in login and "rdma_cm/" not in login


def test_netplan_never_leaves_dhcp_or_router_advertisements(tmp_path):
    render(tmp_path)
    for host in ("c1", "login"):
        netplan = (tmp_path / f"{host}.netplan.yaml").read_text()
        assert (
            "dhcp4: false" in netplan
            and "accept-ra: false" in netplan
            and "mtu: 9000" in netplan
        )


def test_taskprolog_points_data_dir_at_the_one_shared_mount_and_keeps_the_user_traffic_class(
    tmp_path,
):
    render(tmp_path)
    taskprolog = (tmp_path / "c1.taskprolog.sh").read_text()
    assert 'echo "export DATA_DIR=/shared"' in taskprolog
    assert "/mnt/data" not in taskprolog
    assert 'if [ -z "${UCX_IB_TRAFFIC_CLASS:-}" ]' in taskprolog


def test_health_check_requires_only_the_shared_mount_that_a_role_really_mounts(
    tmp_path,
):
    # The check drains a node when a mount is missing: it must not ask for a path that no role creates.
    render(tmp_path)
    check = (tmp_path / "c1.check.sh").read_text()
    assert "/shared not mounted" in check and "proto=rdma" in check
    assert "/mnt/data" not in check
    inventory = PHYSICAL_HOSTS.parent.rglob("*.yml")
    assert not [p for p in inventory if "mount_point" in p.read_text()]


def test_slurm_node_shared_mount_is_the_one_nfs_rdma_mounts():
    node = yaml.safe_load((ROLES / "slurm_node/defaults/main.yml").read_text())
    rdma = yaml.safe_load((ROLES / "nfs_rdma/defaults/main.yml").read_text())
    assert node["slurm_node_shared_mount"] == rdma["nfs_rdma_mount_point"]


def test_prolog_drains_with_a_reason_and_uses_the_node_name(tmp_path):
    render(tmp_path)
    prolog = (tmp_path / "c1.prolog.sh").read_text()
    assert (
        "SLURMD_NODENAME" in prolog and "state=drain" in prolog and "exit 1" in prolog
    )


@pytest.mark.parametrize(
    ("installed", "package", "accepted"),
    [
        ("linux-image-generic installed", "doca-ofed-generic", True),
        (
            "linux-image-generic-hwe-26.04 installed",
            "doca-ofed-generic-hwe-26.04",
            True,
        ),
        ("linux-image-generic-hwe-26.04 installed", "doca-ofed-generic", False),
        ("linux-image-generic installed", "doca-ofed-generic-hwe-26.04", False),
        ("linux-image-generic-hwe-26.04 config-files", "doca-ofed-generic", True),
    ],
)
def test_kernel_flavor_comes_from_the_package_not_from_uname(
    installed, package, accepted
):
    tasks = yaml.safe_load((ANSIBLE / "roles/host_base/tasks/main.yml").read_text())
    check = next(t for t in tasks if t["name"] == "Kernel flavor matches doca_package")
    environment = jinja2.Environment()
    environment.tests["search"] = lambda text, pattern: bool(re.search(pattern, text))
    holds = environment.compile_expression(check["ansible.builtin.assert"]["that"])
    assert (
        holds(
            doca_package=package,
            ansible_facts={"kernel": "7.0.0-31-generic"},
            host_base_kernels={"stdout": f"{installed}\n"},
        )
        == accepted
    )
