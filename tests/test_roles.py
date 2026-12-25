"""Rules for every upgraded Ansible role and playbook. A role is upgraded once .ansible-lint stops excluding it."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from aws import ANSIBLE, inventory, play, tasks_in

EXCLUDED = {
    path.rstrip("/").removeprefix("roles/")
    for path in yaml.safe_load((ANSIBLE / ".ansible-lint").read_text())["exclude_paths"]
}
ROLES = sorted(
    folder.name
    for folder in (ANSIBLE / "roles").iterdir()
    if folder.is_dir() and folder.name not in EXCLUDED
)
PLAYBOOKS = sorted(
    path.relative_to(ANSIBLE) for path in (ANSIBLE / "playbooks").glob("*.yml")
)

# Stops an unattended build, or expects a password somewhere else than in demo_password.
FORBIDDEN = re.compile(
    r"Get-Credential|Read-Host|aws_secret|Get-SECSecretValue|pause:", re.IGNORECASE
)
# password: something that is neither a variable nor a setting such as on_create.
LITERAL = re.compile(
    r"^\s*-?\s*\w*(password|secret|passwd)\s*[:=]\s*['\"]?(?!\s*$|\{\{|\$|true|false|yes|no|on_create|always|set-by-environment)[^\s'\"]",
    re.IGNORECASE | re.MULTILINE,
)


def sources(role):
    return {
        path: path.read_text()
        for part in ("tasks", "defaults", "vars", "templates", "files", "handlers")
        for path in (ANSIBLE / "roles" / role / part).rglob("*")
        if path.is_file() and path.suffix in {".yml", ".j2", ".ps1", ".sh"}
    }


@pytest.mark.parametrize("role", ROLES)
def test_role_is_unattended_and_has_no_password_of_its_own(role):
    found = {
        str(path.relative_to(ANSIBLE)): match.group().strip()
        for path, text in sources(role).items()
        for match in (FORBIDDEN.search(text), LITERAL.search(text))
        if match
    }
    assert not found


@pytest.mark.parametrize("role", ROLES)
def test_role_has_no_generated_boilerplate(role):
    folder = ANSIBLE / "roles" / role
    assert not [
        name
        for name in (".travis.yml", "tests", "molecule")
        if (folder / name).exists()
    ]


@pytest.mark.parametrize("playbook", PLAYBOOKS, ids=str)
def test_playbook_parses(tmp_path, playbook):
    done = subprocess.run(
        [
            str(Path(sys.executable).parent / "ansible-playbook"),
            "--syntax-check",
            "-i",
            str(inventory(tmp_path)),
            str(playbook),
        ],
        cwd=ANSIBLE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr


WAVES = {
    1: ("guacamole", "dc"),
    2: ("mgmt", "wac", "fs", "sql", "glpi", "vault", "redis", "bsd"),
    3: (
        "pki-rca",
        "pki-ica",
        "pki-crl",
        "pki-ndes",
        "adfs",
        "nps",
        "dhcp",
        "ipam",
        "rdsh",
        "wsus",
        "wds",
        "da",
        "sofs",
    ),
    4: ("exchange", "sharepoint", "simpana", "nbu", "oracle"),
}


@pytest.mark.parametrize("role", [role for wave in WAVES.values() for role in wave])
def test_catalogue_role_is_ready(role):
    playbook = (ANSIBLE / f"playbooks/{role}.yml").read_text()
    included = re.findall(r"include_tasks: (\S+)", playbook)
    text = playbook + "".join(
        (ANSIBLE / "playbooks" / name).read_text() for name in included
    )
    # A build that says "ready" has asked the service itself.
    assert "until:" in text or "failed_when:" in text


SCRIPTS = {
    f"{path.relative_to(ANSIBLE)}:{index}": script
    for path in sorted(
        [
            *(ANSIBLE / "playbooks").glob("*.yml"),
            *(ANSIBLE / "playbooks/tasks").glob("*.yml"),
            *(
                p
                for role in ROLES
                for p in (ANSIBLE / "roles" / role / "tasks").glob("*.yml")
            ),
        ]
    )
    for index, script in enumerate(
        task["ansible.windows.win_powershell"]["script"]
        for task in tasks_in(yaml.safe_load(path.read_text()))
        if "ansible.windows.win_powershell" in task
    )
}


def test_scripts_take_values_as_parameters():
    # A value pasted into a script by {{ }} breaks on the first quote or dollar.
    assert not [name for name, script in SCRIPTS.items() if "{{" in script]


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="needs PowerShell")
def test_scripts_parse(tmp_path):
    (tmp_path / "scripts.json").write_text(json.dumps(SCRIPTS))
    check = f"""
      $scripts = Get-Content '{tmp_path}/scripts.json' -Raw | ConvertFrom-Json -AsHashtable
      foreach ($name in $scripts.Keys) {{
        $errors = $null
        [void][System.Management.Automation.Language.Parser]::ParseInput($scripts[$name], [ref]$null, [ref]$errors)
        foreach ($e in $errors) {{ "$name line $($e.Extent.StartLineNumber): $($e.Message)" }}
      }}"""
    done = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", check],
        capture_output=True,
        text=True,
        check=True,
    )
    assert len(SCRIPTS) > 5
    assert not done.stdout.strip(), done.stdout


def test_every_playbook_uses_only_upgraded_roles():
    used = {
        name
        for path in PLAYBOOKS
        for name in re.findall(
            r"(?:^\s+- (?:role: )?|name: )(\w+)$",
            (ANSIBLE / path).read_text(),
            re.MULTILINE,
        )
    }
    assert not used & EXCLUDED


@pytest.mark.parametrize("playbook", PLAYBOOKS, ids=str)
def test_playbook_remembers_nothing_for_the_next_one(playbook):
    # `demo build` runs each playbook on its own: a fact set in one is gone in the next.
    assert "set_fact" not in (ANSIBLE / playbook).read_text()


def test_servers_outside_the_domain_get_a_name_in_it(tmp_path):
    tasks = yaml.safe_load(
        (ANSIBLE / "roles/win_domain_pdc/tasks/main.yml").read_text()
    )
    names = next(
        t["vars"] for t in tasks if "win_domain_pdc_names" in t.get("vars", {})
    )
    out = tmp_path / "names"
    copy = {"dest": str(out), "content": "{{ win_domain_pdc_names | to_json }}"}
    play(tmp_path, "dc[0]", [{"ansible.builtin.copy": copy}], vars=names)
    assert dict(json.loads(out.read_text())) == {
        "guacamole-0": "10.0.11.5",
        "bastion": "10.0.11.5",
        "redis-0": "10.0.51.6",
        "mgmt-0": "10.0.11.8",
        "login": "10.0.0.9",
        "c1": "10.0.0.8",
    }


# Long installations: the vendor's own files appear early, so they do not prove that it ended.
@pytest.mark.parametrize(
    ("file", "command"),
    [
        ("exchange.yml", "Setup.exe {{ exchange_terms }}"),
        ("wsus.yml", "WsusUtil.exe postinstall"),
        ("simpana.yml", "simpana_script.files[0].path"),
        ("tasks/commvault_windows.yml", "Setup.exe /silent"),
        ("tasks/commvault_windows.yml", "win_unzip"),
        ("nbu.yml", "win_unzip"),
    ],
)
def test_interrupted_installation_is_started_again(file, command):
    tasks = [
        task
        for task in tasks_in(yaml.safe_load((ANSIBLE / "playbooks" / file).read_text()))
        if "name" in task and not {"hosts", "tasks", "block"} & set(task)
    ]
    index = next(i for i, task in enumerate(tasks) if command in str(task))
    marker = next(
        node["creates"] for node in tasks_in(tasks[index]) if "creates" in node
    )
    # A file of ours, written once the command succeeded.
    after = tasks[index + 1]
    module = after.get("ansible.windows.win_copy") or after.get("ansible.builtin.copy")
    assert marker.endswith(".done") and module["dest"] == marker


def test_sharepoint_prerequisites_run_until_nothing_is_left():
    book = yaml.safe_load((ANSIBLE / "playbooks/sharepoint.yml").read_text())[0]
    loop = next(t for t in book["tasks"] if "sharepoint_needs.yml" in str(t))
    assert len(loop["loop"]) >= 3
    names = [task["name"] for task in book["tasks"]]
    done = book["tasks"][names.index(loop["name"]) + 1]["ansible.builtin.assert"]
    # 1001: a pending restart blocked it, nothing more was installed.
    assert done["that"] == "sharepoint_needs.rc | default(0) == 0"


def test_ssh_restarts_before_anything_else_can_fail():
    tasks = yaml.safe_load(
        (ANSIBLE / "roles/linux_demo_user/tasks/main.yml").read_text()
    )
    assert tasks[-1]["ansible.builtin.meta"] == "flush_handlers"


def test_windows_only_answers_once_it_has_its_name():
    script = (ANSIBLE.parent / "tf/templates/windows.ps1.tftpl").read_text()
    lines = [line for line in script.splitlines() if "5986" in line]
    # The rule is made at the next start, by a task: nothing answers before the restart that gives the name.
    assert lines and all("-Argument" in line for line in lines)
    assert script.index("Register-ScheduledTask") < script.index("Rename-Computer")


def test_stopped_server_is_not_replaced():
    # The mocked provider cannot show it: AWS takes the public address back when a server stops, and the provider then
    # wants a new server.
    module = (ANSIBLE.parent / "tf/modules/ec2-instance/main.tf").read_text()
    ignored = re.search(r"ignore_changes = \[(.*?)\]", module)
    assert ignored and "associate_public_ip_address" in ignored[1]


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="needs PowerShell")
def test_boot_script_parses(tmp_path):
    script = (ANSIBLE.parent / "tf/templates/windows.ps1.tftpl").read_text()
    script = script.replace("<powershell>", "").replace("</powershell>", "")
    opening = re.search(r'-Argument "-NoProfile -Command (.*)"', script)
    assert opening
    for index, text in enumerate((script, opening[1])):
        file = tmp_path / f"{index}.ps1"
        file.write_text(text)
        check = f"""$errors = $null
          [void][System.Management.Automation.Language.Parser]::ParseFile('{file}', [ref]$null, [ref]$errors)
          $errors | ForEach-Object {{ $_.Message }}"""
        done = subprocess.run(
            ["pwsh", "-NoProfile", "-Command", check],
            capture_output=True,
            text=True,
            check=True,
        )
        assert not done.stdout.strip(), done.stdout
