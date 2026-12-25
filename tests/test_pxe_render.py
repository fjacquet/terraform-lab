"""PXE templates rendered locally from the example inventory with a stand-in vault (no machine is touched)."""

import subprocess
import sys
from pathlib import Path

import jinja2
import yaml
from conftest import physical_inventory

ROOT = Path(__file__).resolve().parents[1]
ANSIBLE = ROOT / "ansible"
PXE = ANSIBLE / "roles" / "pxe"

PLAYBOOK = """---
- hosts: login
  connection: local
  gather_facts: false
  vars_files: [{defaults}, {pxe_vars}]
  tasks:
    - ansible.builtin.template: {{src: {pxe}/templates/dnsmasq.conf.j2, dest: {out}/dnsmasq.conf, mode: "0644"}}
    - ansible.builtin.template: {{src: {pxe}/templates/nginx-pxe.conf.j2, dest: {out}/nginx.conf, mode: "0644"}}
- hosts: compute
  connection: local
  gather_facts: false
  vars_files: [{defaults}, {pxe_vars}]
  tasks:
    - ansible.builtin.template: {{src: {pxe}/templates/grub.cfg.j2, dest: "{out}/{{{{ inventory_hostname }}}}.grub.cfg", mode: "0644"}}
      vars: {{pxe_node: "{{{{ inventory_hostname }}}}"}}
    - ansible.builtin.template: {{src: {pxe}/templates/user-data.j2, dest: "{out}/{{{{ inventory_hostname }}}}.user-data", mode: "0644"}}
      vars: {{pxe_node: "{{{{ inventory_hostname }}}}"}}
"""


def render(tmp_path, *, mutate=None):
    inv = tmp_path / "inv"
    physical_inventory(inv)
    (inv / "group_vars" / "all" / "vault.yml").write_text(
        "vault_idrac_user: r\nvault_idrac_password: p\nvault_idrac_monitor_user: m\nvault_idrac_monitor_password: mp\nvault_sonic_admin_password: s\n"
        "vault_onefs_api_password: o\nvault_grafana_admin_password: g\nvault_pxe_identity_password_hash: $6$hash\n"
    )
    if mutate:
        mutate(inv / "hosts.yml")
    key = tmp_path / "key.pub"
    key.write_text("ssh-ed25519 AAAA test\n")
    out = tmp_path / "out"
    out.mkdir()
    playbook = tmp_path / "render.yml"
    playbook.write_text(
        PLAYBOOK.format(
            defaults=PXE / "defaults/main.yml",
            pxe_vars=PXE / "vars/main.yml",
            pxe=PXE,
            out=out,
        )
    )
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        str(playbook),
        "-i",
        str(inv / "hosts.yml"),
        "-e",
        f"pxe_ssh_public_key_file={key}",
    ]
    result = subprocess.run(
        cmd, cwd=ANSIBLE, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return out


def test_dnsmasq_serves_static_leases_and_the_installer_only_to_flagged_nodes(tmp_path):
    conf = (render(tmp_path) / "dnsmasq.conf").read_text()
    assert (
        conf.count("dhcp-host=") == 8
        and "dhcp-range=10.20.0.0,static,255.255.255.0" in conf
    )
    assert "dhcp-host=02:00:00:00:00:01,set:install,10.20.0.11,c1" in conf
    assert (
        conf.count("dhcp-boot=") == 1
        and "dhcp-boot=tag:install,tag:efi64,grubnetx64.efi.signed" in conf
    )


def test_a_node_without_install_gets_a_lease_but_never_the_installer(tmp_path):
    def unflag(hosts):
        text = hosts.read_text()
        # c3 only: its install flag is the third one in the file
        head, _, tail = text.partition("        c3:")
        tail = tail.replace("install: true", "install: false", 1)
        hosts.write_text(head + "        c3:" + tail)

    out = render(tmp_path, mutate=unflag)
    conf = (out / "dnsmasq.conf").read_text()
    assert "dhcp-host=02:00:00:00:00:03,10.20.0.13,c3" in conf
    assert "set:install,10.20.0.13" not in conf


def test_grub_entry_escapes_the_semicolon_and_points_at_the_node_seed(tmp_path):
    grub = (render(tmp_path) / "c2.grub.cfg").read_text()
    assert (
        "autoinstall ds=nocloud-net\\;s=http://10.20.0.10:8090/autoinstall/c2/" in grub
    )


def test_user_data_is_valid_yaml_with_the_node_identity_and_static_network(tmp_path):
    data = yaml.safe_load((render(tmp_path) / "c2.user-data").read_text())[
        "autoinstall"
    ]
    assert data["identity"]["hostname"] == "c2" and data["ssh"]["allow-pw"] is False
    mgmt = data["network"]["ethernets"]["mgmt0"]
    assert mgmt["match"]["macaddress"] == "02:00:00:00:00:02" and mgmt["addresses"] == [
        "10.20.0.12/24"
    ]
    assert data["storage"]["layout"]["name"] == "lvm" and data["shutdown"] == "reboot"


def test_ansible_can_become_root_on_a_new_node(tmp_path):
    data = yaml.safe_load((render(tmp_path) / "c2.user-data").read_text())[
        "autoinstall"
    ]
    commands = "\n".join(data["late-commands"])
    assert "ubuntu ALL=(ALL) NOPASSWD:ALL" in commands
    assert "chmod 440 /target/etc/sudoers.d/" in commands


def test_mac_without_letters_needs_no_second_file():
    tasks = yaml.safe_load((PXE / "tasks/main.yml").read_text())
    link = next(
        t for t in tasks if t.get("ansible.builtin.file", {}).get("state") == "link"
    )
    holds = jinja2.Environment().compile_expression(link["when"])
    nodes = {
        "digits": {"mgmt_mac": "02:00:00:00:00:01"},
        "letters": {"mgmt_mac": "02:AB:00:00:00:01"},
    }
    assert [holds(item=name, hostvars=nodes) for name in nodes] == [False, True]


def test_installation_files_leave_port_80_to_the_https_entrance(tmp_path):
    out = render(tmp_path)
    assert "listen 10.20.0.10:8090;" in (out / "nginx.conf").read_text()
    grub = (out / "c2.grub.cfg").read_text()
    assert grub.count("http://10.20.0.10:8090/") == 2 and "10.20.0.10/" not in grub
    default = next(
        t for t in yaml.safe_load((PXE / "tasks/main.yml").read_text())
        if "sites-enabled/default" in str(t)
    )  # fmt: skip
    assert default["ansible.builtin.file"]["state"] == "absent"
