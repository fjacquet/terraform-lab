"""Validate, build or destroy a customer demo described in demos/<name>.tfvars.

The functions below only describe steps. run() and capture() are the only places an external command is started.
"""

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Iterable
from contextlib import nullcontext
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from demo import config
from demo.config import Demo, DemoError
from demo.tunnel import tunnel

# What OpenTofu makes of a settings file, read without contacting AWS.
SETTINGS = (
    "jsonencode({ allowed_ips = var.allowed_ips, expires = var.expires, "
    "playbooks = { for role, entry in local.catalogue : role => entry.playbook }, "
    "installers = [for product in local.needed_installers : var.installers[product]], "
    "installers_bucket = var.installers_bucket, aws_profile = var.aws_profile })"
)


@dataclass(frozen=True)
class Step:
    cmd: tuple[str, ...]
    cwd: Path
    env: tuple[tuple[str, str], ...] = ()


def run(step: Step) -> int:
    return subprocess.run(
        step.cmd, cwd=step.cwd, env=os.environ | dict(step.env), check=False
    ).returncode


def capture(step: Step, stdin: str = "") -> str:
    done = subprocess.run(
        step.cmd,
        cwd=step.cwd,
        env=os.environ | dict(step.env),
        input=stdin,
        stdout=subprocess.PIPE,
        text=True,
        check=False,
    )
    if done.returncode:
        raise DemoError(f"{' '.join(step.cmd[:3])} failed, see above")
    return done.stdout


def run_all(steps: Iterable[Step]) -> int:
    """The first exit code that is not zero, and nothing after it."""
    return next((code for code in map(run, steps) if code), 0)


def tofu(demo: Demo, *args: str) -> Step:
    """In the workspace of the demo, created if needed. The selected one is shared by every terminal."""
    return Step(("tofu", *args), demo.root / "tf", (("TF_WORKSPACE", demo.name),))


def beside_python(tool: str) -> str:
    """ansible-* sits next to this interpreter, also after `uv tool install`."""
    return str(Path(sys.executable).parent / tool)


def playbook(demo: Demo, path: str, *extra: str) -> Step:
    # On AWS the secrets of the physical platform would replace the demo password.
    vault = demo.vault_password_file if demo.physical else None
    secrets = demo.physical and (demo.root / "ansible/vault.yml").is_file()
    return Step(
        (
            beside_python("ansible-playbook"),
            path,
            *("-i", demo.inventory),
            *(("--vault-password-file", str(vault)) if vault else ()),
            *(("-e", "@vault.yml") if secrets else ()),
            *extra,
        ),
        demo.root / "ansible",
    )


def collections(demo: Demo) -> Step:
    """ansible/collections is git-ignored: a fresh clone has none, and playbooks that use them do not even parse."""
    return Step(
        (
            beside_python("ansible-galaxy"),
            *("collection", "install", "-r", "requirements.yml", "-p", "collections"),
        ),
        demo.root / "ansible",
    )


def init(demo: Demo) -> tuple[Step, ...]:
    return () if (demo.root / "tf/.terraform").is_dir() else (tofu(demo, "init"),)


def existing_workspace(demo: Demo) -> Step:
    """Fails when the demo was never built. OpenTofu refuses TF_WORKSPACE for this one."""
    return Step(("tofu", "workspace", "select", demo.name), demo.root / "tf")


def approve(yes: bool) -> tuple[str, ...]:
    """Without --yes, OpenTofu shows its plan and asks."""
    return ("-auto-approve",) if yes else ()


def look_for_installers(demo: Demo, settings: dict) -> tuple[Step, ...]:
    """Fails while nothing is created yet, rather than an hour into the build."""
    return tuple(
        Step(
            (
                *("aws", "--profile", settings["aws_profile"], "s3api", "head-object"),
                *("--bucket", settings["installers_bucket"], "--key", file),
                *("--query", "ContentLength"),
            ),
            demo.root,
        )
        for file in settings["installers"]
    )


def checked_settings(demo: Demo) -> dict:
    answer = capture(tofu(demo, "console", f"-var-file={demo.tfvars}"), SETTINGS)
    # Refused settings: OpenTofu explains, answers no JSON, and ends with 0 all the same.
    try:
        settings = json.loads(json.loads(answer))
    except ValueError:
        raise DemoError(
            f"the settings in demos/{demo.name}.tfvars are refused, see above"
        ) from None
    address = config.public_ip()
    for warning in config.warnings(settings, address, date.today()):
        print(f"warning: {warning}", file=sys.stderr)
    if refusals := config.refusals(settings, demo.root / "ansible", address):
        raise DemoError("; ".join(refusals))
    return settings


def outputs(demo: Demo) -> dict:
    raw = json.loads(capture(tofu(demo, "output", "-json")))
    return {name: output["value"] for name, output in raw.items()}


def configure(demo: Demo) -> int:
    """Run the playbooks of the chosen roles, then say where to go."""
    out = outputs(demo)
    way_in = (
        tunnel(out["bastion_ip"], out["ssh_private_key"], demo.known_hosts)
        if out["needs_tunnel"]
        else nullcontext()
    )
    with way_in as port:
        extra = ("-e", f"tunnel_port={port}") if port else ()
        code = run_all(
            playbook(demo, path, *extra)
            for path in ("playbooks/base.yml", *out["playbooks"])
        )
    if code == 0:
        print(
            "\n".join(
                [
                    "",
                    "Ready:",
                    *(f"  {what}: {where}" for what, where in out["access"].items()),
                ]
            )
        )
        print("  Password everywhere: demo_password (default in tf/variables.tf)")
    return code


def validate(demo: Demo) -> int:
    if demo.physical:
        return run(playbook(demo, "preflight.yml"))
    if code := run_all(init(demo)):
        return code
    checked_settings(demo)
    return run_all(
        (
            tofu(demo, "validate"),
            tofu(demo, "plan", f"-var-file={demo.tfvars}"),
        )
    )


def build(demo: Demo, yes: bool, reinstall: str | None) -> int:
    if demo.physical:
        extra = ("-e", f"reinstall={reinstall}") if reinstall else ()
        return run_all(
            (
                collections(demo),
                playbook(demo, "bootstrap.yml", *extra),
                playbook(demo, "hpc.yml"),
            )
        )
    if reinstall:
        raise DemoError("--reinstall only applies to the physical platform")
    if code := run_all((*init(demo), collections(demo))):
        return code
    settings = checked_settings(demo)
    return run_all(
        (
            *look_for_installers(demo, settings),
            tofu(demo, "apply", *approve(yes), f"-var-file={demo.tfvars}"),
        )
    ) or configure(demo)


def destroy(demo: Demo, yes: bool) -> int:
    if demo.physical:
        raise DemoError("nothing to destroy on the physical platform")
    code = run_all(
        (
            *init(demo),
            existing_workspace(demo),
            tofu(demo, "destroy", *approve(yes), f"-var-file={demo.tfvars}"),
        )
    )
    if code == 0:
        # AWS gives the same addresses again to other servers.
        demo.known_hosts.unlink(missing_ok=True)
    return code


def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="demo", description=(__doc__ or "").splitlines()[0]
    )
    commands = parser.add_subparsers(dest="command", required=True)
    parsers = {
        verb: commands.add_parser(verb, help=text)
        for verb, text in {
            "validate": "check the settings and show what would be created",
            "build": "create the servers, then install the chosen roles",
            "destroy": "remove everything the demo created",
        }.items()
    }
    for verb, sub in parsers.items():
        sub.add_argument("name", help="demos/<name>.tfvars, or physical")
        sub.add_argument("--vault-password-file", type=Path, help="physical only")
        if verb != "validate":
            sub.add_argument("--yes", action="store_true", help="do not ask")
    parsers["build"].add_argument(
        "--reinstall", metavar="NODE", help="physical: install this node again"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    try:
        demo = config.load(args.name, config.repo_root(), args.vault_password_file)
        tools = () if demo.physical else ("tofu", "ssh", "aws")
        if missing := config.missing_tools(tools):
            raise DemoError(f"not installed: {', '.join(missing)}")
        match args.command:
            case "validate":
                return validate(demo)
            case "build":
                return build(demo, args.yes, args.reinstall)
            case _:
                return destroy(demo, args.yes)
    except (DemoError, TimeoutError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
