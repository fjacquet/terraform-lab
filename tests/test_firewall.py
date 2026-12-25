"""Who may talk to whom: only what each product needs, each port with its reason and its reference."""

from itertools import product
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
FILE = yaml.safe_load((ROOT / "catalogue.yaml").read_text())
ROLES, SHARED = FILE["roles"], FILE["shared_firewalls"]
PATH = ROOT / "ports.yaml"
PORTS = (
    yaml.safe_load(PATH.read_text())
    if PATH.is_file()
    else {"ports": {}, "everything": []}
)
IMAGES = yaml.safe_load((ROOT / "versions.yaml").read_text())["images"]
RULES = {role: entry.get("ports", {}) for role, entry in ROLES.items()} | SHARED


def needs(role: str) -> set[str]:
    direct = set(ROLES[role].get("needs", []))
    return direct.union(*map(needs, direct))


def groups(role: str) -> set[str]:
    """The firewall groups of a server when every role is in the demo, as tf/firewall.tf gives them."""
    return {
        role,
        IMAGES[ROLES[role]["image"]]["os"],
        *(["domain"] if role == "dc" or "dc" in needs(role) else []),
        *(
            f"{backup}-client"
            for backup in ("simpana", "nbu")
            if backup != role and ROLES[role]["image"] not in ("ubuntu", "freebsd")
        ),
    }


def covers(item: str, wanted: str) -> bool:
    if item == "all" or item == wanted:
        return True
    if "/" not in item or "/" not in wanted:
        return False
    (kind, span), (protocol, port) = item.split("/"), wanted.split("/")
    low, high = (int(span.split("-")[0]), int(span.split("-")[-1]))
    return kind == protocol and low <= int(port) <= high


def allowed(source: str, target: str, port: str) -> bool:
    """source: a role, or me, world, vpc."""
    origins = {source, "vpc", *groups(source)} if source in ROLES else {source}
    return any(
        covers(item, port)
        for group, origin in product(groups(target), origins)
        for item in RULES[group].get(origin, [])
    )


def test_every_port_has_a_reason_and_a_reference():
    used = {i for rules in RULES.values() for items in rules.values() for i in items}
    assert used - {"all"} == set(PORTS["ports"])
    assert all(
        entry["what"] and entry["source"].startswith("https://")
        for entry in PORTS["ports"].values()
    )


def test_everything_is_open_only_where_a_vendor_asks_for_it():
    used = {
        (source, target)
        for target, rules in RULES.items()
        for source, items in rules.items()
        if "all" in items
    }
    justified = {(e["from"], e["to"]): e for e in PORTS["everything"]}
    assert used == set(justified)
    assert all(
        e["why"] and e["source"].startswith("https://") for e in justified.values()
    )


# What a demo breaks without.
NEEDED = [
    ("me", "guacamole", "tcp/443"),
    ("world", "guacamole", "tcp/80"),
    ("guacamole", "sql", "tcp/3389"),
    ("guacamole", "sql", "tcp/5986"),
    ("guacamole", "redis", "tcp/22"),
    ("pki-ndes", "dc", "tcp/9389"),  # creating accounts goes through AD web services
    ("adfs", "dc", "tcp/9389"),
    ("sql", "dc", "udp/88"),
    ("sql", "dc", "tcp/53"),
    ("sharepoint", "sql", "tcp/1433"),
    ("exchange", "dc", "tcp/3268"),
    ("pki-ndes", "pki-ica", "tcp/135"),
    ("pki-ica", "pki-crl", "tcp/80"),
    ("sofs", "sofs", "udp/3343"),
    ("fs", "fs", "tcp/445"),
    ("wac", "dc", "tcp/5985"),
    ("mgmt", "sql", "tcp/1433"),
    ("mgmt", "fs", "tcp/445"),
    ("dc", "wsus", "tcp/8530"),
    ("sql", "glpi", "tcp/80"),
    ("ipam", "dhcp", "tcp/49200"),
    ("hpc-compute", "hpc-login", "tcp/6817"),
    ("hpc-login", "hpc-compute", "tcp/50000"),
    ("me", "da", "tcp/443"),
]
BACKUP = [
    *[(c, "simpana", p) for c in ("sql", "redis") for p in ("tcp/8400", "tcp/8403")],
    *[("simpana", c, p) for c in ("sql", "redis") for p in ("tcp/8400", "tcp/8403")],
    ("simpana", "sql", "tcp/445"),  # sending the agent to Windows
    ("simpana", "sql", "tcp/135"),
    ("simpana", "redis", "tcp/22"),  # and to Linux
    *[(c, "nbu", p) for c in ("sql", "redis") for p in ("tcp/1556", "tcp/13724")],
    *[("nbu", c, p) for c in ("sql", "redis") for p in ("tcp/1556", "tcp/13724")],
    ("sql", "nbu", "tcp/10082"),  # deduplication on the client
    ("sql", "nbu", "tcp/10102"),
    ("nbu", "redis", "tcp/22"),
    ("guacamole", "nbu", "tcp/443"),
    ("guacamole", "simpana", "tcp/443"),
]
REFUSED = [
    ("nbu", "hpc-login", "tcp/1556"),  # no agent there
    ("redis", "sql", "tcp/1433"),
    ("redis", "dc", "tcp/389"),
    ("glpi", "vault", "tcp/22"),
    ("world", "guacamole", "tcp/443"),
    ("world", "da", "tcp/443"),
    ("vpc", "nbu", "tcp/22"),
    ("vpc", "da", "tcp/445"),
    ("redis", "exchange", "tcp/135"),
    ("sql", "simpana", "tcp/3389"),
    ("hpc-login", "dc", "tcp/445"),
]


@pytest.mark.parametrize("flow", NEEDED + BACKUP, ids="-".join)
def test_needed(flow):
    assert allowed(*flow)


@pytest.mark.parametrize("flow", REFUSED, ids="-".join)
def test_refused(flow):
    assert not allowed(*flow)


@pytest.mark.parametrize(
    "role", [r for r, e in ROLES.items() if "web" in e and r != "guacamole"]
)
def test_the_entrance_reaches_every_web_page(role):
    assert allowed("guacamole", role, f"tcp/{ROLES[role]['web'].split(':')[1]}")
