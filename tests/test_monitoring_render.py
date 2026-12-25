"""Prometheus configuration and monitoring variables rendered locally (no machine is touched)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from conftest import PHYSICAL_HOSTS

ROOT = Path(__file__).resolve().parents[1]
ANSIBLE = ROOT / "ansible"
PROMETHEUS = (
    ANSIBLE / "collections/ansible_collections/prometheus/prometheus/roles/prometheus"
)

PLAYBOOK = """---
- hosts: login
  connection: local
  gather_facts: false
  vars_files:
    - {defaults}
    - {monitoring}
  tasks:
    - ansible.builtin.template:
        src: {template}
        dest: {out}/prometheus.yml
        mode: "0644"
    - ansible.builtin.copy:
        dest: {out}/vars.json
        mode: "0644"
        content: "{{{{ {{'listen': node_exporter_web_listen_address, 'grafana_addr': grafana_ini.server.http_addr, 'password_length': monitoring_grafana_admin_password | length}} | to_json }}}}"
"""
AWS_INVENTORY = """---
all:
  vars:
    platform: aws
  children:
    login:
      hosts:
        login:
          private_ip: 10.0.0.10
    compute:
      hosts:
        c1: {private_ip: 10.0.0.11}
        c2: {private_ip: 10.0.0.12}
        c3: {private_ip: 10.0.0.13}
        c4: {private_ip: 10.0.0.14}
        c5: {private_ip: 10.0.0.15}
"""


@pytest.fixture(autouse=True)
def collections_installed():
    assert PROMETHEUS.is_dir(), (
        "collections missing: run `hpc build` or scripts/check.sh, which install ansible/requirements.yml"
    )


def render(tmp_path, inventory):
    playbook = tmp_path / "render.yml"
    playbook.write_text(
        PLAYBOOK.format(
            defaults=PROMETHEUS / "defaults/main.yml",
            monitoring=ANSIBLE / "monitoring.yml",
            template=PROMETHEUS / "templates/prometheus.yml.j2",
            out=tmp_path,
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
    config = yaml.safe_load((tmp_path / "prometheus.yml").read_text())
    return config, json.loads((tmp_path / "vars.json").read_text())


def jobs(config):
    return {job["job_name"]: job for job in config["scrape_configs"]}


def node_targets(config):
    return [
        target
        for group in jobs(config)["node"]["static_configs"]
        for target in group["targets"]
    ]


def test_aws_scrapes_the_six_nodes_and_nothing_is_published(tmp_path):
    inventory = tmp_path / "aws.yml"
    inventory.write_text(AWS_INVENTORY)
    config, variables = render(tmp_path, inventory)
    assert node_targets(config) == [
        "login:9100",
        "c1:9100",
        "c2:9100",
        "c3:9100",
        "c4:9100",
        "c5:9100",
    ]
    assert jobs(config)["prometheus"]["static_configs"][0]["targets"] == [
        "127.0.0.1:9090"
    ]
    assert jobs(config)["slurm"]["static_configs"][0]["targets"] == ["127.0.0.1:9092"]
    assert variables["grafana_addr"] == "127.0.0.1"
    assert variables["listen"] == "10.0.0.10:9100"
    # AWS has no vault: the password is generated, not empty and not a placeholder.
    assert variables["password_length"] == 24


def test_physical_scrapes_the_nine_nodes(tmp_path):
    config, _ = render(tmp_path, PHYSICAL_HOSTS)
    targets = node_targets(config)
    assert targets[0] == "login:9100" and len(targets) == 9
    assert targets[1:] == [f"c{i}:9100" for i in range(1, 9)]


TRAEFIK = ANSIBLE / "roles/traefik"
TRAEFIK_PLAYBOOK = """---
- hosts: login
  connection: local
  gather_facts: false
  vars_files:
    - {defaults}
  tasks:
    - ansible.builtin.template:
        src: {templates}/{name}.j2
        dest: {out}/{name}
        mode: "0644"
"""


def render_traefik(tmp_path, name, email=""):
    inventory = tmp_path / "aws.yml"
    inventory.write_text(AWS_INVENTORY)
    playbook = tmp_path / f"{name}.yml"
    playbook.write_text(
        TRAEFIK_PLAYBOOK.format(
            defaults=TRAEFIK / "defaults/main.yml",
            templates=TRAEFIK / "templates",
            name=name,
            out=tmp_path,
        )
    )
    # Extra vars: the role defaults are loaded as vars_files, which would win over the play's own vars.
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        str(playbook),
        "-i",
        str(inventory),
        "-e",
        "traefik_domain=3-120-1-2.sslip.io",
        "-e",
        f"traefik_acme_email={email}",
    ]
    result = subprocess.run(
        cmd, cwd=ANSIBLE, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return (tmp_path / name).read_text()


def test_traefik_static_uses_the_http_challenge_and_no_dashboard(tmp_path):
    config = yaml.safe_load(render_traefik(tmp_path, "traefik.yml"))
    acme = config["certificatesResolvers"]["letsencrypt"]["acme"]
    assert acme["httpChallenge"] == {"entryPoint": "web"}
    assert "email" not in acme  # nothing is sent to the CA unless asked
    assert config["entryPoints"]["web"]["http"]["redirections"]["entryPoint"] == {
        "to": "websecure",
        "scheme": "https",
    }
    assert "api" not in config  # the dashboard stays off
    assert config["global"]["sendAnonymousUsage"] is False


def test_traefik_email_is_written_only_when_set(tmp_path):
    config = yaml.safe_load(
        render_traefik(tmp_path, "traefik.yml", email="ops@example.org")
    )
    assert config["certificatesResolvers"]["letsencrypt"]["acme"]["email"] == (
        "ops@example.org"
    )


def test_traefik_routes_the_name_to_grafana_on_loopback(tmp_path):
    config = yaml.safe_load(render_traefik(tmp_path, "dynamic.yml"))
    router = config["http"]["routers"]["grafana"]
    assert router["rule"] == "Host(`3-120-1-2.sslip.io`)"
    assert router["entryPoints"] == ["websecure"]
    url = config["http"]["services"]["grafana"]["loadBalancer"]["servers"][0]["url"]
    assert url == "http://127.0.0.1:3000"


SLURM_EXPORTER = ANSIBLE / "roles/slurm_exporter"
UNIT_PLAYBOOK = """---
- hosts: login
  connection: local
  gather_facts: false
  vars_files:
    - {defaults}
  tasks:
    - ansible.builtin.template:
        src: {template}
        dest: {out}/unit
        mode: "0644"
"""


def test_slurm_exporter_unit_runs_unprivileged_on_loopback_without_slurmdbd_collectors(
    tmp_path,
):
    inventory = tmp_path / "aws.yml"
    inventory.write_text(AWS_INVENTORY)
    playbook = tmp_path / "unit.yml"
    playbook.write_text(
        UNIT_PLAYBOOK.format(
            defaults=SLURM_EXPORTER / "defaults/main.yml",
            template=SLURM_EXPORTER / "templates/prometheus-slurm-exporter.service.j2",
            out=tmp_path,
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
    unit = (tmp_path / "unit").read_text()
    assert "User=slurm-exp" in unit
    exec_start = next(
        line for line in unit.splitlines() if line.startswith("ExecStart")
    )
    assert "-web.listen-address=127.0.0.1:9092" in exec_start
    assert "-slurm.cli-fallback" in exec_start  # not Slurm's --json output
    assert (
        "-slurm.collect-diags" in exec_start
    )  # the dashboard reads slurm_rpc_* and slurm_diag_*
    assert "collect-limits" not in exec_start  # sacctmgr needs slurmdbd, off by default


def test_dashboards_are_pinned_and_use_a_platform_folder():
    monitoring = yaml.safe_load((ANSIBLE / "monitoring.yml").read_text())
    dashboards = {d["dashboard_id"]: d for d in monitoring["grafana_dashboards"]}
    assert set(dashboards) == {1860, 19835}
    assert all(
        "revision_id" in d and d["datasource"] == "Prometheus"
        for d in dashboards.values()
    )
    assert monitoring["monitoring_dashboards_dir"].endswith(
        "/files/dashboards/{{ platform }}"
    )
    # The role's own copy of a folder fails on ansible-core 2.19+ (its loop yields a string): dashboards.yml copies it.
    assert "grafana_dashboards_dir" not in monitoring
    assert monitoring["grafana_provisioning_dashboards_from_file_structure"] is True
