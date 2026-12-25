"""catalogue.yaml: every role is described the same way, and every name it uses exists."""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "catalogue.yaml"
CATALOGUE = yaml.safe_load(PATH.read_text()) if PATH.is_file() else {}
ROLES = CATALOGUE.get("roles", {})
SHARED = CATALOGUE.get("shared_firewalls", {})
IMAGES = yaml.safe_load((ROOT / "versions.yaml").read_text())["images"]

FIELDS = {
    "image", "subnet", "size", "root_gb", "disks", "public_ip", "names",
    "aliases", "group", "web", "installer", "needs", "order", "playbook", "ports",
}  # fmt: skip
SOURCES = {"me", "vpc", "world"} | set(ROLES) | set(SHARED)
PORT = re.compile(r"^(icmp|all|(tcp|udp)/\d+(-\d+)?)$")
# Passes written in tf/catalogue.tf: a longer chain would silently lose a role.
MAX_CHAIN = 5


def chain(role: str) -> int:
    return 1 + max(map(chain, ROLES[role].get("needs", [])), default=0)


def ports(rules: dict) -> list[str]:
    return [port for items in rules.values() for port in items]


def test_thirty_roles():
    assert len(ROLES) == 30


@pytest.mark.parametrize("role", ROLES)
def test_role_is_consistent(role):
    entry = ROLES[role]
    assert set(entry) <= FIELDS
    assert entry["image"] in IMAGES
    assert all(
        ROLES[need]["order"] <= entry["order"] for need in entry.get("needs", [])
    )
    assert set(entry.get("ports", {})) <= SOURCES
    assert all(map(PORT.match, ports(entry.get("ports", {}))))
    # A public subnet has no NAT: without a public address a server there is cut off.
    assert entry.get("public_ip", "none") in ("none", "auto", "elastic")
    assert ("public_ip" in entry) == (entry.get("subnet") in ("hpc", "mgmt"))
    # Windows refuses computer names over 15 characters.
    assert all(len(name) <= 15 for name in entry.get("names", [f"{role}-9"]))
    assert chain(role) <= MAX_CHAIN


@pytest.mark.parametrize("name", SHARED)
def test_shared_firewall_is_consistent(name):
    assert set(SHARED[name]) <= SOURCES
    assert all(map(PORT.match, ports(SHARED[name])))


def test_only_the_two_entrances_are_open_to_everyone_and_only_on_port_80():
    everyone = {
        name: rules["world"]
        for name, rules in (
            {role: entry.get("ports", {}) for role, entry in ROLES.items()} | SHARED
        ).items()
        if "world" in rules
    }
    assert everyone == {"guacamole": ["tcp/80"], "hpc-login": ["tcp/80"]}
