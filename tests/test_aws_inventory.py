"""ansible/inventory/aws: generic host variables become what the roles expect."""

import json

import pytest
from aws import ANSIBLE, PASSWORD, play

WANTED = (
    "cluster_cidr", "slurm_cpus", "slurm_threads_per_core", "slurm_real_memory", "aws_efa", "traefik_domain",
    "ansible_ssh_common_args", "ansible_ssh_private_key_file", "ansible_password", "ansible_psrp_proxy", "ansible_port",
)  # fmt: skip


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    """The variables of each host, as a playbook sees them."""
    folder = tmp_path_factory.mktemp("aws")
    pick = ", ".join(f"'{name}': {name} | default(none)" for name in WANTED)
    copy = {
        "dest": f"{folder}/{{{{ inventory_hostname }}}}.json",
        "content": "{{ {" + pick + "} | to_json }}",
    }
    play(folder, "all", [{"ansible.builtin.copy": copy}])
    return {path.stem: json.loads(path.read_text()) for path in folder.glob("*.json")}


@pytest.mark.parametrize("host", ["login", "c1"])
def test_slurm_shape(seen, host):
    # 5 % below the AWS figure: slurmd detects less and marks the node INVALID otherwise.
    expected = {
        "cluster_cidr": "10.0.0.0/24",
        "slurm_cpus": 4,
        "slurm_threads_per_core": 1,
        "slurm_real_memory": 15564,
        "aws_efa": False,
        "traefik_domain": "198-51-100-7.sslip.io",
    }
    assert seen[host].items() >= expected.items()


def test_private_linux_goes_through_the_bastion(seen):
    private, public = (
        seen[host]["ansible_ssh_common_args"] for host in ("redis-0", "guacamole-0")
    )
    assert "admin@198.51.100.9" in private and "ProxyCommand" in private
    assert "ProxyCommand" not in public
    assert private.count("-i /keys/demo") == 1
    assert seen["redis-0"]["ansible_ssh_private_key_file"] == "/keys/demo"
    known_hosts = f"UserKnownHostsFile={ANSIBLE}/.known_hosts-acme"
    assert private.count(known_hosts) == 2 and known_hosts in public


def test_long_domain_gets_a_valid_short_name(tmp_path):
    copy = {"dest": str(tmp_path / "name"), "content": "{{ domain_netbios_name }}"}
    play(
        tmp_path,
        "dc[0]",
        [{"ansible.builtin.copy": copy}],
        vars={"dns_suffix": "customer-demonstration.lab"},
    )
    # Windows accepts 15 characters.
    assert (tmp_path / "name").read_text() == "CUSTOMERDEMONST"


def test_windows(seen):
    assert seen["dc-0"]["ansible_port"] == seen["mgmt-0"]["ansible_port"] == 5986
    assert seen["dc-0"]["ansible_password"] == PASSWORD
    # 1234 is for a tunnel opened by hand: the demo command gives its own port.
    assert seen["dc-0"]["ansible_psrp_proxy"] == "socks5h://localhost:1234"
    assert not seen["mgmt-0"]["ansible_psrp_proxy"]
