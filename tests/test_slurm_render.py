"""slurm.conf rendered locally for both platforms (no machine is touched)."""

import subprocess
import sys
from pathlib import Path

import jinja2
import yaml
from conftest import PHYSICAL_HOSTS

ROOT = Path(__file__).resolve().parents[1]
ANSIBLE = ROOT / "ansible"
SLURM = ANSIBLE / "roles/slurm"

PLAYBOOK = """---
- hosts: login
  connection: local
  gather_facts: false
  vars_files:
    - {defaults}
  tasks:
    - ansible.builtin.template:
        src: {src}
        dest: {out}
        mode: "0644"
"""
AWS_INVENTORY = """---
all:
  vars:
    platform: aws
  children:
    login:
      hosts:
        login:
    compute:
      hosts:
        c1: &c
          slurm_cpus: 4
          slurm_threads_per_core: 1
          slurm_real_memory: 15000
        c2: *c
        c3: *c
        c4: *c
        c5: *c
"""


def render(tmp_path, inventory, template="slurm.conf.j2"):
    out = tmp_path / template.removesuffix(".j2")
    playbook = tmp_path / "render.yml"
    playbook.write_text(
        PLAYBOOK.format(
            defaults=SLURM / "defaults/main.yml",
            src=SLURM / "templates" / template,
            out=out,
        )
    )
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        str(playbook),
        "-i",
        str(inventory),
    ]
    result = subprocess.run(
        cmd, cwd=ANSIBLE, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return out.read_text()


def test_aws_five_nodes(tmp_path):
    inventory = tmp_path / "aws.yml"
    inventory.write_text(AWS_INVENTORY)
    conf = render(tmp_path, inventory)
    assert "NodeName=c[1-5] CPUs=4 ThreadsPerCore=1 RealMemory=15000" in conf
    assert "TaskPlugin=task/none" in conf
    assert "MpiDefault=pmix" in conf


def test_physical_eight_nodes_with_cgroup(tmp_path):
    conf = render(tmp_path, PHYSICAL_HOSTS)
    assert (
        "NodeName=c[1-8] Sockets=2 CoresPerSocket=32 ThreadsPerCore=1 RealMemory=760000"
        in conf
    )
    assert "CpuSpecList=0,1,32,33" in conf
    assert "TaskPlugin=task/cgroup,task/affinity" in conf
    assert "HealthCheckProgram=/usr/local/sbin/hpc-node-check" in conf
    assert "MpiDefault=pmix" in conf


def test_cgroup_conf_constrains_cores_and_ram(tmp_path):
    conf = render(tmp_path, PHYSICAL_HOSTS, "cgroup.conf.j2")
    assert "ConstrainCores=yes" in conf
    assert "ConstrainRAMSpace=yes" in conf


def test_slurm_conf_paths_match_the_scripts_slurm_node_installs():
    slurm = yaml.safe_load((SLURM / "defaults/main.yml").read_text())
    node = yaml.safe_load((ANSIBLE / "roles/slurm_node/defaults/main.yml").read_text())
    assert slurm["slurm_prolog_glob"] == node["slurm_node_prolog_dir"] + "/*"
    assert slurm["slurm_task_prolog"] == node["slurm_node_task_prolog"]
    assert slurm["slurm_health_check_program"] == node["slurm_node_check_script"]


def test_nodes_restart_slurmd_when_the_configuration_of_the_controller_changes(
    tmp_path,
):
    task = yaml.safe_load((SLURM / "tasks/node.yml").read_text())[0]
    assert task["notify"] == "Restart slurmd"
    content = task["ansible.builtin.copy"]["content"]

    def options(checksum):
        login = {
            "slurm_controller_conf": {"checksum": checksum},
            "slurm_controller_cgroup": {"skipped": True},
        }
        return (
            jinja2.Environment()
            .from_string(content)
            .render(groups={"login": ["login"]}, hostvars={"login": login})
        )

    assert options("aaa") != options("bbb") and "--conf-server login:6817" in options(
        "aaa"
    )
    controller = (SLURM / "tasks/controller.yml").read_text()
    assert "register: slurm_controller_conf" in controller
    assert "register: slurm_controller_cgroup" in controller
