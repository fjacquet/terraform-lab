"""Which hosts each play of hpc.yml touches on the physical inventory (nothing is connected to)."""

import json
import re
import subprocess
import sys
from pathlib import Path

import jinja2
from conftest import PHYSICAL_HOSTS

ANSIBLE = Path(__file__).resolve().parents[1] / "ansible"
NODES = {"login", *(f"c{i}" for i in range(1, 9))}


def plays():
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        "hpc.yml",
        "--list-hosts",
        "-i",
        str(PHYSICAL_HOSTS),
    ]
    out = subprocess.run(cmd, cwd=ANSIBLE, capture_output=True, text=True, check=True)
    result, current = [], None
    for line in out.stdout.splitlines():
        if match := re.match(r"\s+play #\d+ \((.+?)\): (.+?)\s+TAGS", line):
            current = {"pattern": match[1], "name": match[2], "hosts": []}
            result.append(current)
        elif current is not None and re.fullmatch(r"\s{6}\S+", line):
            current["hosts"].append(line.strip())
    return result


def test_node_plays_never_reach_a_switch_or_the_onefs_node():
    # The physical inventory also holds the switches (httpapi) and f710-1 (local connection, i.e. the controller).
    # The final validation has one play for f710-1 on purpose: it names that group.
    node_plays = [
        play
        for play in plays()
        if play["pattern"] != "localhost"
        and not play["pattern"].startswith(("switches", "onefs"))
    ]
    assert node_plays
    for play in node_plays:
        assert set(play["hosts"]) <= NODES, (
            f"{play['name']} reaches {set(play['hosts']) - NODES}"
        )


def _inventory():
    cmd = [
        str(Path(sys.executable).parent / "ansible-inventory"),
        "-i",
        str(PHYSICAL_HOSTS),
        "--list",
    ]
    out = subprocess.run(cmd, cwd=ANSIBLE, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)["_meta"]["hostvars"]


def test_every_management_address_is_unique():
    # Preflight checks the MAC addresses only: two machines on one address would not be caught.
    addresses = [vars_["ansible_host"] for vars_ in _inventory().values()]
    assert len(addresses) == len(set(addresses))


def test_etc_hosts_template_renders_with_the_physical_inventory():
    # hosts.j2 reads private_ip, which the switches and the OneFS node do not have.
    hostvars = _inventory()
    template = (ANSIBLE / "roles/base/templates/hosts.j2").read_text()
    groups = {
        "login": ["login"],
        "compute": [f"c{i}" for i in range(1, 9)],
    }
    text = (
        jinja2.Environment(undefined=jinja2.StrictUndefined)
        .from_string(template)
        .render(groups=groups, hostvars=hostvars)
    )
    assert "c8" in text and "fe-sw-a" not in text


def test_tailscale_play_reaches_only_the_login():
    play = next(p for p in plays() if "Tailscale" in p["name"])
    assert play["hosts"] == ["login"]


def test_nodes_restart_before_they_mount_the_storage():
    # The restart loads the DOCA drivers and brings the rails up: /shared needs both.
    names = [play["name"] for play in plays()]
    order = [names.index(name) for name in (
        "Physical rails (MTU, addresses, QoS, IRQ)", "Physical nodes that wait for a restart",
        "Physical reboot if needed", "Physical /shared (NFS over RDMA)",
    )]  # fmt: skip
    assert order == sorted(order)
