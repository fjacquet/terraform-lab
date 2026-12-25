"""The install decision of bootstrap.yml fails closed: a silent probe is not proof that a disk is empty."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ANSIBLE = Path(__file__).resolve().parents[1] / "ansible"
DECISION = ANSIBLE / "tasks/bootstrap_decision.yml"

PLAYBOOK = """---
- hosts: localhost
  connection: local
  gather_facts: false
  vars:
    inventory_hostname: c1
  tasks:
    - ansible.builtin.include_tasks: {decision}
    - ansible.builtin.copy:
        content: "{{{{ bootstrap_install | bool | lower }}}}"
        dest: {out}
        mode: "0644"
"""

TIMEOUT = "ssh: connect to host 10.20.0.11 port 22: Connection timed out"
DENIED = "ubuntu@10.20.0.11: Permission denied (publickey)."
KEY_CHANGED = "WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!"


def probe(rc=0, stdout="", stderr=""):
    return {"rc": rc, "stdout": stdout, "stderr": stderr}


def decide(tmp_path, *, probe, power="", install=True, reinstall=""):
    out = tmp_path / "result"
    playbook = tmp_path / "play.yml"
    playbook.write_text(PLAYBOOK.format(decision=DECISION, out=out))
    variables = {
        "install": install,
        "reinstall": reinstall,
        "bootstrap_probe": probe,
        "bootstrap_power_state": power,
    }
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        str(playbook),
        "-e",
        json.dumps(variables),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        assert "refusing to install" in result.stdout + result.stderr, result.stdout
        return "refused"
    return out.read_text()


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        # Installed: it answers with its own hostname.
        ({"probe": probe(stdout="c1\n"), "power": "On"}, "false"),
        # Fresh: unreachable AND powered Off.
        ({"probe": probe(255, stderr=TIMEOUT), "power": "Off"}, "true"),
        # Unreachable but powered On: a running node with a network problem, or a fresh one nobody confirmed.
        ({"probe": probe(255, stderr=TIMEOUT), "power": "On"}, "refused"),
        # Unreachable, power state unknown (Redfish silent): refused.
        ({"probe": probe(255, stderr=TIMEOUT), "power": ""}, "refused"),
        # Something else answers (the installer environment, another machine).
        ({"probe": probe(stdout="ubuntu-server\n"), "power": "On"}, "refused"),
        # The node is up and refuses our key.
        ({"probe": probe(255, stderr=DENIED), "power": "On"}, "refused"),
        ({"probe": probe(255, stderr=DENIED), "power": "Off"}, "refused"),
        # Host key changed: a different machine, or a reinstalled one.
        ({"probe": probe(255, stderr=KEY_CHANGED), "power": "Off"}, "refused"),
        # Explicit override, whatever the node says.
        ({"probe": probe(stdout="c1\n"), "power": "On", "reinstall": "c1"}, "true"),
        (
            {"probe": probe(255, stderr=DENIED), "power": "On", "reinstall": "c1"},
            "true",
        ),
        # Override for another node does not apply.
        ({"probe": probe(stdout="c1\n"), "power": "On", "reinstall": "c2"}, "false"),
        # Not asked to install: nothing decided, nothing refused.
        ({"probe": probe(255, stderr=DENIED), "install": False}, "false"),
    ],
)
def test_decision_fails_closed(tmp_path, kwargs, expected):
    assert decide(tmp_path, **kwargs) == expected


@pytest.mark.parametrize(
    ("reinstall", "accepted"),
    [("", True), ("c1", True), ("c3", False), ("c9", False)],
)
def test_reinstall_of_a_node_not_marked_for_it_is_refused(
    tmp_path, reinstall, accepted
):
    playbook = tmp_path / "play.yml"
    playbook.write_text(
        "- hosts: localhost\n  gather_facts: false\n  tasks:\n"
        f"    - ansible.builtin.include_tasks: {ANSIBLE}/tasks/bootstrap_reinstall.yml\n"
    )
    hosts = tmp_path / "hosts.yml"
    hosts.write_text(
        "all: {children: {compute: {hosts: {c1: {install: true}, c3: {install: false}}}}}"
    )
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        *("-i", str(hosts), "-e", f"reinstall={reinstall}", str(playbook)),
    ]
    done = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert (done.returncode == 0) == accepted, done.stdout
    assert accepted or "install: true" in done.stdout


def test_bootstrap_ends_once_the_new_system_answers():
    play = yaml.safe_load((ANSIBLE / "bootstrap.yml").read_text())[-1]
    names = [task["name"] for task in play["tasks"]]
    # The system being replaced has the same name: wait until it is gone.
    assert names[-3:] == [
        "The old system is gone",
        "Forget the key of the old system",
        "The new system answers with its name",
    ]
    last = play["tasks"][-1]
    assert last["retries"] * last["delay"] >= 3600
    # The installer has its own temporary key: it must not be remembered.
    assert "UserKnownHostsFile=/dev/null" in last["ansible.builtin.command"]["argv"]
