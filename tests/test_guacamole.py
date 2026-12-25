"""Guacamole opens every server of the demo, with nothing to type but the demo password."""

from xml.etree import ElementTree

import pytest
from aws import ANSIBLE, HOSTS, PARENTS, PASSWORD, play

ROLE = ANSIBLE / "roles/debian_guacamole"


def render(folder, name):
    task = {
        "ansible.builtin.template": {
            "src": str(ROLE / "templates" / name),
            "dest": str(folder / "out"),
        }
    }
    play(folder, "guacamole", [task])
    return (folder / "out").read_text()


@pytest.fixture(scope="module")
def connections(tmp_path_factory):
    user = ElementTree.fromstring(
        render(tmp_path_factory.mktemp("xml"), "user-mapping.xml.j2")
    ).find("authorize")
    assert (user.get("username"), user.get("password")) == ("demo", PASSWORD)
    return {
        c.get("name"): (
            c.findtext("protocol"),
            {p.get("name"): p.text for p in c.findall("param")},
        )
        for c in user.findall("connection")
    }


def names(parent):
    return {host for group in PARENTS[parent] for host in HOSTS[group]}


@pytest.mark.parametrize(
    ("parent", "protocol", "user"),
    [("windows", "rdp", "ansible"), ("linux", "ssh", "demo")],
)
def test_every_server_has_its_connection(connections, parent, protocol, user):
    private = {
        host: entry["private_ip"]
        for hosts in HOSTS.values()
        for host, entry in hosts.items()
    }
    assert {n for n, (p, _) in connections.items() if p == protocol} == names(parent)
    for name in names(parent):
        params = connections[name][1]
        assert params["hostname"] == private[name]
        assert (params["username"], params["password"]) == (user, PASSWORD)
