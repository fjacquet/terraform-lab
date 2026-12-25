"""preflight.yml run for real with ansible-playbook on copies of the example physical inventory."""

import subprocess
import sys
from pathlib import Path

import pytest
from conftest import physical_inventory

ROOT = Path(__file__).resolve().parents[1]
ANSIBLE = ROOT / "ansible"
VAULT = (
    "vault_idrac_user: root\nvault_idrac_password: pw1\nvault_idrac_monitor_user: m\nvault_idrac_monitor_password: mp\nvault_sonic_admin_password: pw2\n"
    "vault_onefs_api_password: pw3\nvault_grafana_admin_password: pw5\nvault_pxe_identity_password_hash: pw4\n"
)


@pytest.fixture
def inv(tmp_path):
    physical_inventory(tmp_path / "inv")
    return tmp_path / "inv"


def preflight(inventory, *extra, full=False):
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        "preflight.yml",
        "-i",
        str(inventory),
    ]
    if not full:
        # skip the S3248 reachability play: nothing answers in tests
        cmd += ["--skip-tags", "switches"]
    result = subprocess.run(
        [*cmd, *extra], cwd=ANSIBLE, capture_output=True, text=True, check=False
    )
    return result.returncode, result.stdout + result.stderr


def with_secrets(inv):
    """Real-looking vault values, and the ISO URL and SHA256 the example inventory leaves as CHANGE_ME."""
    (inv / "group_vars" / "all" / "vault.yml").write_text(VAULT)
    main = inv / "group_vars" / "all" / "main.yml"
    main.write_text(
        main.read_text()
        .replace("pxe_iso_url: CHANGE_ME", "pxe_iso_url: http://x/y.iso")
        .replace("pxe_iso_sha256: CHANGE_ME", "pxe_iso_sha256: abc")
    )


def edit(path, old, new):
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new, 1))


def test_complete_inventory_passes(inv):
    with_secrets(inv)
    code, out = preflight(inv / "hosts.yml")
    assert code == 0, out


def test_example_vault_placeholders_are_refused(inv):
    code, out = preflight(inv / "hosts.yml")
    assert code != 0 and "CHANGE_ME" in out


def test_missing_idrac_ip_names_the_node(inv):
    with_secrets(inv)
    edit(inv / "hosts.yml", "          idrac_ip: 10.20.100.13\n", "")
    code, out = preflight(inv / "hosts.yml")
    assert code != 0 and "c3" in out and "idrac_ip" in out


def test_duplicate_mac_is_refused(inv):
    with_secrets(inv)
    edit(inv / "hosts.yml", '"02:00:00:00:00:02"', '"02:00:00:00:00:01"')
    code, out = preflight(inv / "hosts.yml")
    assert code != 0 and "duplicate mgmt_mac" in out


def test_ip_outside_management_subnet_is_refused(inv):
    with_secrets(inv)
    edit(inv / "hosts.yml", "private_ip: 10.20.0.13", "private_ip: 10.99.0.13")
    code, out = preflight(inv / "hosts.yml")
    assert code != 0 and "outside" in out and "c3" in out


@pytest.mark.parametrize("platform", ["foo", "extra"])
def test_unknown_platform_is_refused(inv, platform):
    with_secrets(inv)
    if platform == "foo":
        edit(
            inv / "group_vars" / "all" / "main.yml",
            "platform: physical",
            "platform: foo",
        )
        code, out = preflight(inv / "hosts.yml")
    else:
        code, out = preflight(inv / "hosts.yml", "-e", "platform=foo")
    assert code != 0 and "platform must be aws or physical" in out


def test_missing_platform_is_refused(inv):
    with_secrets(inv)
    edit(inv / "group_vars" / "all" / "main.yml", "platform: physical\n", "")
    code, out = preflight(inv / "hosts.yml")
    assert code != 0 and "platform must be aws or physical" in out


def test_aws_inventory_needs_no_vault(tmp_path):
    ini = tmp_path / "inventory.ini"
    ini.write_text(
        "[login]\nlogin private_ip=10.0.0.10\n\n[compute]\nc1 private_ip=10.0.0.11\n\n[all:vars]\nplatform=aws\ncluster_cidr=10.0.0.0/24\n"
    )
    code, out = preflight(ini)
    assert code == 0, out


def test_unreachable_switch_is_refused(inv):
    with_secrets(inv)
    edit(inv / "hosts.yml", "ansible_host: 10.20.0.2", "ansible_host: 192.0.2.1")
    code, out = preflight(inv / "hosts.yml", full=True)
    assert code != 0 and "s3248" in out


def test_playbook_all_vars_never_collide_with_an_inventory():
    """ansible/group_vars/all.yml (rank 5) beats inventory group_vars/all (rank 4) and file vars (rank 3)."""
    import yaml

    common = set(yaml.safe_load((ANSIBLE / "group_vars" / "all.yml").read_text()))
    physical = set(
        yaml.safe_load(
            (ANSIBLE / "inventory/physical/group_vars/all/main.yml").read_text()
        )
    )
    aws = set(
        yaml.safe_load((ANSIBLE / "inventory/aws/group_vars/all.yml").read_text())
    )
    assert common
    assert not common & physical
    assert not common & aws


def test_grafana_password_that_would_be_cut_short_is_refused(inv):
    with_secrets(inv)
    edit(inv / "group_vars/all/vault.yml", "password: pw5", 'password: "pw#5"')
    code, out = preflight(inv / "hosts.yml")
    assert code != 0 and "starts a comment" in out
    assert "pw#5" not in out
