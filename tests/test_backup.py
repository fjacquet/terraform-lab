"""Choosing a backup server also installs its clients, on Windows and Linux."""

import re

import pytest
import yaml
from aws import ANSIBLE, play

DOC = "https://docs.cohesity.com/docs/netbackup/11.1/27801100-170181151-0/"


def book(name):
    return yaml.safe_load((ANSIBLE / f"playbooks/{name}.yml").read_text())


def text(name):
    return (ANSIBLE / f"playbooks/{name}.yml").read_text()


@pytest.mark.parametrize("name", ["nbu", "simpana"])
def test_clients_are_installed_on_both_systems(name):
    hosts = [p["hosts"] for p in book(name)]
    assert f"backup_clients:&windows:!{name}" in hosts
    assert f"backup_clients:&linux:!{name}" in hosts


def test_netbackup_server_tries_every_client():
    last = book("nbu")[-1]
    assert last["hosts"] == "nbu"
    assert "bptestbpcd" in str(last) and "groups['backup_clients']" in str(last)


def test_netbackup_service_account_is_in_the_web_group_as_secondary():
    users = next(
        t["ansible.builtin.user"]
        for t in book("nbu")[0]["tasks"]
        if t.get("ansible.builtin.user", {}).get("name") == "nbsvc"
    )
    assert users["groups"] == ["nbwebgrp"] and "group" not in users


def test_undocumented_option_is_gone():
    assert "-answer_file" not in text("nbu")


CA = "SHA-256 Fingerprint : " + ":".join(["AB", "01"] * 16)


def test_fingerprint_and_token_are_read_from_the_answers_of_the_server(tmp_path):
    task_vars = next(p for p in book("nbu") if "nbu_fingerprint" in p.get("vars", {}))[
        "vars"
    ]
    known = {
        "nbu_ca": {
            "stdout": f"Subject Name : /CN=nbatd\nSHA-1 Fingerprint : 1\n{CA}\n"
        },
        "nbu_new_token": {"stdout": "Token ABCDEFGHIJKLMNOP created successfully."},
    }
    out = tmp_path / "out"
    content = "{{ nbu_fingerprint }} {{ nbu_token }}"
    play(tmp_path, "redis", [{"ansible.builtin.copy": {"dest": str(out), "content": content}}],
         vars={k: task_vars[k] for k in ("nbu_fingerprint", "nbu_token")} | known)  # fmt: skip
    fingerprint, token = out.read_text().split()
    assert fingerprint == CA.split(" : ")[1] and token == "ABCDEFGHIJKLMNOP"


def test_client_answer_file_has_every_required_option():
    for option in ("SERVER", "CLIENT_NAME", "MACHINE_ROLE", "CA_CERTIFICATE_FINGERPRINT",
                   "AUTHORIZATION_TOKEN", "ACCEPT_EULA", "PROCEED_WITH_INSTALL"):  # fmt: skip
        assert re.search(rf"^\s+{option}=", text("nbu"), re.MULTILINE)
    for option in ("APPLICATION_FOLDER", "CLIENT", "PRIMARYSERVER"):
        assert re.search(rf"^\s+{option}: ", text("nbu"), re.MULTILINE)
