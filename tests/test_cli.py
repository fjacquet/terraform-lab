"""The demo command: what it runs, in which order, and what it refuses. No external command is started."""

import json
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from demo import cli, config

SETTINGS = {
    "allowed_ips": ["203.0.113.7/32"],
    "expires": "2099-01-01",
    "playbooks": {"guacamole": "playbooks/guacamole.yml", "dc": "playbooks/dc.yml"},
    "installers": [],
    "installers_bucket": "vendor-files",
    "aws_profile": "lab",
}
OUTPUTS = {
    "playbooks": ["playbooks/guacamole.yml", "playbooks/dc.yml"],
    "bastion_ip": "198.51.100.9",
    "needs_tunnel": True,
    "ssh_private_key": "/keys/demo",
    "access": {"Guacamole": "http://198.51.100.9:8080/guacamole/"},
}


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A repository with one demo, a fake outside world, and the list of what was run."""
    for name in ("tf/.terraform", "demos", "ansible/playbooks"):
        (tmp_path / name).mkdir(parents=True)
    for name in (
        "demos/acme.tfvars",
        "demos/example.tfvars",
        "ansible/playbooks/guacamole.yml",
        "ansible/playbooks/dc.yml",
        "ansible/hpc.yml",
    ):
        (tmp_path / name).touch()
    world = SimpleNamespace(
        path=tmp_path,
        ran=[],
        workspaces={},
        fail=None,
        settings=SETTINGS,
        outputs=OUTPUTS,
        ip="203.0.113.7",
        tunnels=[],
    )

    def run(step):
        line = " ".join([Path(step.cmd[0]).name, *step.cmd[1:]])
        world.ran.append(line)
        world.workspaces[line] = dict(step.env).get("TF_WORKSPACE")
        return 1 if world.fail and world.fail in line else 0

    def capture(step, stdin=""):
        world.workspaces[" ".join(step.cmd[:2])] = dict(step.env).get("TF_WORKSPACE")
        return json.dumps(
            json.dumps(world.settings)
            if "console" in step.cmd
            else {k: {"value": v} for k, v in world.outputs.items()}
        )

    @contextmanager
    def tunnel(bastion_ip, private_key, known_hosts):
        world.tunnels.append(f"open {bastion_ip} {private_key}")
        try:
            yield 4321
        finally:
            world.tunnels.append("close")

    monkeypatch.setattr(config, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(config, "public_ip", lambda: world.ip)
    monkeypatch.setattr(config, "missing_tools", lambda tools: ())
    monkeypatch.setattr(cli, "run", run)
    monkeypatch.setattr(cli, "capture", capture)
    monkeypatch.setattr(cli, "tunnel", tunnel)
    return world


def position(repo, text):
    return next(i for i, line in enumerate(repo.ran) if text in line)


def test_build_order(repo):
    assert cli.main(["build", "acme"]) == 0
    order = [
        "ansible-galaxy collection install",
        "tofu apply",
        "playbooks/base.yml",
        "playbooks/guacamole.yml",
        "playbooks/dc.yml",
    ]
    assert [position(repo, text) for text in order] == sorted(
        position(repo, text) for text in order
    )
    assert len(repo.ran) == len(order)


def test_build_uses_the_demo_file_and_inventory(repo):
    cli.main(["build", "acme", "--yes"])
    apply = repo.ran[position(repo, "tofu apply")]
    assert "-var-file=../demos/acme.tfvars" in apply and "-auto-approve" in apply
    assert "-i inventory/aws/acme.yml" in repo.ran[-1]


def test_without_yes_tofu_asks(repo):
    cli.main(["build", "acme"])
    assert "-auto-approve" not in repo.ran[position(repo, "tofu apply")]


def test_first_run_initialises_tofu(repo):
    (repo.path / "tf/.terraform").rmdir()
    cli.main(["build", "acme"])
    assert position(repo, "tofu init") < position(repo, "tofu apply")


@pytest.mark.parametrize("failing", ["ansible-galaxy", "tofu apply", "base.yml"])
def test_build_stops_at_first_failure(repo, failing):
    repo.fail = failing
    assert cli.main(["build", "acme"]) == 1
    assert failing in repo.ran[-1]


def test_validate_creates_nothing(repo):
    assert cli.main(["validate", "acme"]) == 0
    assert any("tofu plan" in line for line in repo.ran)
    assert not any("apply" in line or "ansible" in line for line in repo.ran)


@pytest.mark.parametrize("verb", ["validate", "build"])
def test_role_without_playbook_is_refused_before_anything_is_created(
    repo, capsys, verb
):
    repo.settings = SETTINGS | {"playbooks": {"sql": "playbooks/sql.yml"}}
    assert cli.main([verb, "acme"]) == 2
    assert "sql" in capsys.readouterr().err
    assert not any("apply" in line or "plan" in line for line in repo.ran)


@pytest.mark.parametrize("verb", ["validate", "build", "destroy"])
def test_unknown_demo_is_refused(repo, capsys, verb):
    assert cli.main([verb, "acmee"]) == 2
    error = capsys.readouterr().err
    assert "acmee" in error and "acme" in error.replace("acmee", "")
    assert "example" not in error.split("To make one")[0]
    assert not repo.ran


def test_example_cannot_be_built(repo):
    assert cli.main(["build", "example"]) == 2


def test_destroy_never_creates_a_workspace(repo):
    repo.fail = "workspace select"
    assert cli.main(["destroy", "acme"]) == 1
    assert repo.ran == ["tofu workspace select acme"]


def test_destroy_removes_known_hosts(repo):
    known_hosts = repo.path / "ansible/.known_hosts-acme"
    known_hosts.touch()
    repo.fail = "tofu destroy"
    assert cli.main(["destroy", "acme"]) == 1 and known_hosts.exists()
    repo.fail = None
    assert cli.main(["destroy", "acme"]) == 0 and not known_hosts.exists()


def test_build_refuses_when_my_ip_is_not_allowed(repo, capsys):
    repo.ip = "198.51.100.9"
    assert cli.main(["build", "acme"]) == 2
    error = capsys.readouterr().err
    assert "198.51.100.9" in error and "203.0.113.7/32" in error
    assert not any("apply" in line for line in repo.ran)


def test_ip_detection_failure_does_not_block(repo, capsys):
    repo.ip = None
    assert cli.main(["build", "acme"]) == 0
    assert "public address" in capsys.readouterr().err


def test_expired_demo_warns(repo, capsys):
    repo.settings = SETTINGS | {"expires": "2020-01-01"}
    assert cli.main(["build", "acme"]) == 0
    assert "2020-01-01" in capsys.readouterr().err


def test_tunnel_only_when_needed(repo):
    cli.main(["build", "acme"])
    assert repo.tunnels == ["open 198.51.100.9 /keys/demo", "close"]
    repo.tunnels.clear()
    repo.outputs = OUTPUTS | {"needs_tunnel": False}
    cli.main(["build", "acme"])
    assert not repo.tunnels


def test_tunnel_closes_when_a_playbook_fails(repo):
    repo.fail = "dc.yml"
    assert cli.main(["build", "acme"]) == 1
    assert repo.tunnels[-1] == "close"


def test_build_prints_access(repo, capsys):
    cli.main(["build", "acme"])
    assert "http://198.51.100.9:8080/guacamole/" in capsys.readouterr().out


def test_vault_reaches_every_physical_playbook_and_no_aws_one(repo, tmp_path):
    (repo.path / "ansible/vault.yml").touch()
    secret = tmp_path / "pass"
    secret.touch()
    cli.main(["build", "acme", "--vault-password-file", str(secret)])
    assert not any("vault" in line for line in repo.ran)
    repo.ran.clear()
    cli.main(["build", "physical", "--vault-password-file", str(secret)])
    playbooks = [line for line in repo.ran if line.startswith("ansible-playbook")]
    assert playbooks and all(
        "-e @vault.yml" in line and str(secret) in line for line in playbooks
    )


def test_physical_runs_no_tofu(repo):
    assert cli.main(["build", "physical", "--reinstall", "c3"]) == 0
    assert not any(line.startswith("tofu") for line in repo.ran)
    bootstrap, site = repo.ran[-2:]
    assert "bootstrap.yml" in bootstrap and "reinstall=c3" in bootstrap
    assert "hpc.yml" in site and "-i inventory/physical/hosts.yml" in site


def test_physical_validate_runs_preflight(repo):
    assert cli.main(["validate", "physical"]) == 0
    assert len(repo.ran) == 1 and "preflight.yml" in repo.ran[0]


def test_reinstall_is_physical_only(repo):
    assert cli.main(["build", "acme", "--reinstall", "c3"]) == 2
    assert not repo.ran


def test_destroy_physical_is_refused(repo):
    assert cli.main(["destroy", "physical"]) == 2
    assert not repo.ran


def test_missing_tools_are_reported(repo, monkeypatch, capsys):
    monkeypatch.setattr(config, "missing_tools", lambda tools: ("tofu",))
    assert cli.main(["build", "acme"]) == 2
    assert "tofu" in capsys.readouterr().err


def test_real_tunnel_retries_then_always_closes(monkeypatch):
    """The first ssh dies (server still booting), the second listens."""
    from demo import tunnel as real

    started, stopped = [], []

    def start(cmd):
        started.append(cmd)
        alive = len(started) > 1
        return SimpleNamespace(
            poll=lambda: None if alive else 255,
            terminate=lambda: stopped.append(1),
            wait=lambda: 0,
        )

    monkeypatch.setattr(real, "start", start)
    monkeypatch.setattr(real, "listening", lambda port: len(started) > 1)
    monkeypatch.setattr(real, "free_port", lambda: 4321)
    monkeypatch.setattr(real, "pause", lambda: None)
    with (
        pytest.raises(RuntimeError, match="playbook"),
        real.tunnel("198.51.100.9", "/keys/demo", Path("/x/known")),
    ):
        raise RuntimeError("playbook")
    assert len(started) == 2 and len(stopped) == 2
    assert started[0][started[0].index("-i") + 1] == "/keys/demo"
    assert (
        started[0][started[0].index("-D") + 1] == "4321"
        and "admin@198.51.100.9" in started[0]
        and "UserKnownHostsFile=/x/known" in started[0]
    )


@pytest.mark.parametrize(("code", "created"), [(0, True), (1, False)])
def test_installers_are_looked_for_before_anything_is_created(repo, code, created):
    repo.settings = SETTINGS | {"installers": ["ex.iso"]}
    repo.fail = "head-object" if code else None
    assert cli.main(["build", "acme"]) == code
    look = repo.ran[position(repo, "head-object")]
    assert "--profile lab" in look
    assert "--bucket vendor-files" in look and "--key ex.iso" in look
    assert any("apply" in line for line in repo.ran) == created


def test_two_demos_never_share_a_tunnel(repo):
    from demo import tunnel as real

    assert len({real.free_port() for _ in range(5)}) > 1
    cli.main(["build", "acme"])
    playbooks = [line for line in repo.ran if line.startswith("ansible-playbook")]
    assert playbooks and all("-e tunnel_port=4321" in line for line in playbooks)


@pytest.mark.parametrize("verb", ["validate", "build", "destroy"])
def test_opentofu_never_depends_on_the_workspace_selected_by_another_demo(repo, verb):
    assert cli.main([verb, "acme"]) == 0
    seen = {
        line: name
        for line, name in repo.workspaces.items()
        if line.startswith(
            ("tofu plan", "tofu apply", "tofu destroy", "tofu output", "tofu console")
        )
    }
    assert seen and set(seen.values()) == {"acme"}


def test_the_workspace_reaches_the_command(tmp_path):
    step = cli.Step(
        ("sh", "-c", "echo $TF_WORKSPACE"), tmp_path, (("TF_WORKSPACE", "acme"),)
    )
    assert cli.capture(step).strip() == "acme"


def test_relative_vault_file_is_found_from_the_folder_of_ansible(repo, monkeypatch):
    monkeypatch.chdir(repo.path)
    (repo.path / "secret").touch()
    assert cli.main(["build", "physical", "--vault-password-file", "secret"]) == 0
    assert f"--vault-password-file {repo.path.resolve()}/secret" in repo.ran[-1]


@pytest.mark.parametrize(
    "answer", ["", "Warning: Due to the problems above\n(unknown)\n"]
)
def test_refused_settings_end_without_a_traceback(repo, monkeypatch, capsys, answer):
    # OpenTofu explains the refusal on the error output, answers no JSON, and still ends with 0.
    monkeypatch.setattr(cli, "capture", lambda step, stdin="": answer)
    assert cli.main(["validate", "acme"]) == 2
    assert "settings" in capsys.readouterr().err
