"""--check must never push to a switch, even when the *_apply flag is true."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

ANSIBLE = Path(__file__).resolve().parents[1] / "ansible"
ROLES = ["sonic_mgmt", "sonic_front", "sonic_back"]

PLAYBOOK = """---
- hosts: localhost
  connection: local
  gather_facts: false
  tasks:
    - ansible.builtin.command: touch {marker}
      changed_when: true
      check_mode: "{expression}"
"""


def run_with_check(tmp_path, expression):
    marker = tmp_path / "pushed"
    playbook = tmp_path / "play.yml"
    playbook.write_text(PLAYBOOK.format(marker=marker, expression=expression))
    cmd = [
        str(Path(sys.executable).parent / "ansible-playbook"),
        str(playbook),
        "--check",
        "-e",
        "apply=true",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    return marker.exists()


def test_the_old_expression_really_ran_under_check_when_the_flag_was_true(tmp_path):
    # Documents the defect: check_mode: false at task level wins over --check.
    assert run_with_check(tmp_path, "{{ not (apply | bool) }}") is True


def test_the_new_expression_stays_in_check_mode_under_check(tmp_path):
    assert (
        run_with_check(tmp_path, "{{ ansible_check_mode or not (apply | bool) }}")
        is False
    )


@pytest.mark.parametrize("role", ROLES)
def test_every_switch_task_that_sets_check_mode_looks_at_ansible_check_mode(role):
    text = (ANSIBLE / "roles" / role / "tasks/main.yml").read_text()
    expressions = re.findall(r"^\s+check_mode: (.+)$", text, re.MULTILINE)
    assert expressions
    for expression in expressions:
        assert "ansible_check_mode" in expression, expression
