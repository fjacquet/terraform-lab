"""iDRAC and PowerScale exporters, their Prometheus jobs and their dashboards, rendered or checked locally."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml
from conftest import PHYSICAL_HOSTS

ROOT = Path(__file__).resolve().parents[1]
ANSIBLE = ROOT / "ansible"
ROLES = ANSIBLE / "roles"
DASHBOARDS = ANSIBLE / "files/dashboards"
PHYSICAL = PHYSICAL_HOSTS

PLAYBOOK = """---
- hosts: login
  connection: local
  gather_facts: false
  vars_files:
    - {defaults}
  tasks:
    - ansible.builtin.template:
        src: {template}
        dest: {out}
        mode: "0600"
"""


def render(tmp_path, role, template):
    out = tmp_path / template.removesuffix(".j2")
    playbook = tmp_path / "play.yml"
    playbook.write_text(
        PLAYBOOK.format(
            defaults=ROLES / role / "defaults/main.yml",
            template=ROLES / role / "templates" / template,
            out=out,
        )
    )
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        str(playbook),
        "-i",
        str(PHYSICAL),
    ]
    result = subprocess.run(
        cmd, cwd=ANSIBLE, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return out.read_text()


def test_idrac_config_listens_on_loopback_and_holds_no_credential(tmp_path):
    config = render(tmp_path, "idrac_exporter", "idrac.yml.j2")
    parsed = yaml.safe_load(config)
    assert parsed["address"] == "127.0.0.1" and parsed["port"] == 9348
    assert parsed["timeout"] == 50 and parsed["hosts"]["default"]["verify"] is False
    assert "CHANGE_ME" not in config and "vault_" not in config


def test_idrac_credentials_come_from_the_monitoring_account_not_the_boot_account(
    tmp_path,
):
    env = render(tmp_path, "idrac_exporter", "idrac_exporter.env.j2")
    # The example vault holds CHANGE_ME for both; the monitoring variables are the ones that must be read.
    assert re.search(r"^CONFIG_DEFAULT_USERNAME=.+$", env, re.MULTILINE)
    assert re.search(r"^CONFIG_DEFAULT_PASSWORD=.+$", env, re.MULTILINE)
    text = (ANSIBLE / "inventory/physical/group_vars/all/main.yml").read_text()
    assert 'idrac_monitor_user: "{{ vault_idrac_monitor_user }}"' in text
    template = (ROLES / "idrac_exporter/templates/idrac_exporter.env.j2").read_text()
    assert re.search(r"\bidrac_user\b", template) is None


def test_pscale_config_keeps_the_password_out_and_the_env_file_points_at_the_onefs_node(
    tmp_path,
):
    config = render(tmp_path, "pscale_exporter", "config.yaml.j2")
    parsed = yaml.safe_load(config)
    assert (
        parsed["server"]["host"] == "127.0.0.1" and parsed["server"]["port"] == "9444"
    )
    assert parsed["clusters"][0]["password"] == "${PSCALE1_PASSWORD}"
    env = render(tmp_path, "pscale_exporter", "pscale.env.j2")
    assert (
        "PSCALE1_HOSTNAME=10.20.0.31" in env
    )  # the onefs host of the example inventory
    assert "PSCALE1_SKIP_CERTIFICATE=true" in env


def test_services_are_unprivileged_and_read_secrets_from_an_environment_file(tmp_path):
    for role, template, user in [
        ("idrac_exporter", "idrac_exporter.service.j2", "idrac-exp"),
        ("pscale_exporter", "pscale_exporter.service.j2", "pscale"),
    ]:
        unit = render(tmp_path, role, template)
        assert f"User={user}" in unit and "EnvironmentFile=" in unit
        assert "NoNewPrivileges=true" in unit and "ProtectSystem=strict" in unit


def test_prometheus_jobs_exist_on_physical_only(tmp_path):
    monitoring = yaml.safe_load((ANSIBLE / "monitoring.yml").read_text())
    physical = {
        job["job_name"]: job for job in monitoring["monitoring_scrape_physical"]
    }
    assert set(physical) == {"idrac", "powerscale"}
    idrac = physical["idrac"]
    assert idrac["scrape_timeout"] == "55s" and idrac["scrape_interval"] == "60s"
    replacement = [r for r in idrac["relabel_configs"] if "replacement" in r]
    assert replacement[0]["replacement"] == "127.0.0.1:9348"
    assert {"idrac", "powerscale"}.isdisjoint(
        {job["job_name"] for job in monitoring["monitoring_scrape_common"]}
    )


def test_dashboards_match_their_provenance_and_read_the_datasource_variable():
    provenance = (DASHBOARDS / "PROVENANCE.md").read_text()
    # The cluster dashboard is ours, not copied from an exporter repository: it has no provenance.
    files = [
        f
        for f in sorted((DASHBOARDS / "physical").rglob("*.json"))
        if f.parent.name != "Cluster"
    ]
    assert len(files) == 8
    for file in files:
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        assert digest in provenance, f"{file.name} differs from the pinned commit"
        dashboard = json.loads(file.read_text())
        variables = [
            v["name"]
            for v in dashboard.get("templating", {}).get("list", [])
            if v.get("type") == "datasource"
        ]
        assert variables == ["datasource"], file.name


def test_cluster_dashboard_is_the_same_on_both_platforms_and_reads_the_datasource_variable():
    # The grafana role reads one folder per platform: the file is in both, and a copy that drifts is caught here.
    aws = (DASHBOARDS / "aws/Cluster/hpc-cluster.json").read_text()
    assert aws == (DASHBOARDS / "physical/Cluster/hpc-cluster.json").read_text()
    dashboard = json.loads(aws)
    variables = [
        v["name"]
        for v in dashboard["templating"]["list"]
        if v.get("type") == "datasource"
    ]
    assert variables == ["datasource"]
    # CPU counts and percentages never share a panel (the 19835 "CPU alloc" panel mixed them).
    units = {
        p["title"]: p["fieldConfig"]["defaults"]["unit"] for p in dashboard["panels"]
    }
    assert units["CPU allouées"] == "short"
    assert units["CPU allouées, en pourcentage"] == "percent"


def test_aws_has_only_the_cluster_dashboard_which_has_no_exporter_of_its_own():
    assert [p.name for p in (DASHBOARDS / "aws").rglob("*.json")] == [
        "hpc-cluster.json"
    ]
