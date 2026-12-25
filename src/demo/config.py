"""What a demo is, where it lives, and what is wrong with it. Pure functions, except the last three."""

import ipaddress
import shutil
import urllib.request
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

CHECKIP_URL = "https://checkip.amazonaws.com"
PHYSICAL = "physical"


class DemoError(Exception):
    """Something the user has to fix: shown without a traceback, exit code 2."""


@dataclass(frozen=True)
class Demo:
    name: str
    root: Path
    vault_password_file: Path | None = None

    @property
    def physical(self) -> bool:
        return self.name == PHYSICAL

    @property
    def tfvars(self) -> str:
        """Seen from tf/, where OpenTofu runs."""
        return f"../demos/{self.name}.tfvars"

    @property
    def inventory(self) -> str:
        """Seen from ansible/, where the playbooks run."""
        return (
            "inventory/physical/hosts.yml"
            if self.physical
            else f"inventory/aws/{self.name}.yml"
        )

    @property
    def known_hosts(self) -> Path:
        return self.root / f"ansible/.known_hosts-{self.name}"


def available(root: Path) -> tuple[str, ...]:
    return tuple(
        sorted(p.stem for p in (root / "demos").glob("*.tfvars") if p.stem != "example")
    )


def load(name: str, root: Path, vault_password_file: Path | None = None) -> Demo:
    if name != PHYSICAL and name not in available(root):
        raise DemoError(
            f"no demo called {name}. Available: {', '.join(available(root)) or 'none'}, {PHYSICAL}. "
            f"To make one, copy demos/example.tfvars to demos/{name}.tfvars"
        )
    if vault_password_file is not None and not vault_password_file.is_file():
        raise DemoError(f"vault password file not found: {vault_password_file}")
    return Demo(name, root, vault_password_file)


def not_ready(playbooks: dict[str, str], ansible: Path) -> tuple[str, ...]:
    """Roles of the catalogue whose playbook is not written yet."""
    return tuple(
        sorted(
            role for role, path in playbooks.items() if not (ansible / path).is_file()
        )
    )


def allowed(address: str, ranges: Iterable[str]) -> bool:
    return any(
        ipaddress.ip_address(address) in ipaddress.ip_network(cidr, strict=False)
        for cidr in ranges
    )


def built_password(demo: Demo) -> str | None:
    """The password the servers of this demo were created with, None before the first build."""
    inventory = demo.root / "ansible" / demo.inventory
    if not inventory.is_file():
        return None
    return yaml.safe_load(inventory.read_text())["all"]["vars"]["demo_password"]


def refusals(
    settings: dict, ansible: Path, address: str | None, password: str | None
) -> tuple[str, ...]:
    """Reasons to stop before anything is created."""
    roles = not_ready(settings["playbooks"], ansible)
    ranges = ", ".join(settings["allowed_ips"])
    return (
        *(
            [f"not upgraded yet: {', '.join(roles)}. See docs/roles.md"]
            if roles
            else []
        ),
        *(
            [f"your public address is {address}, but allowed_ips only has {ranges}"]
            if address and not allowed(address, settings["allowed_ips"])
            else []
        ),
        *(
            [
                "demo_password changed, but Windows servers keep the first one: destroy the demo first"
            ]
            if password not in (None, settings["demo_password"])
            else []
        ),
    )


def warnings(settings: dict, address: str | None, today: date) -> tuple[str, ...]:
    return (
        *([] if address else ["your public address could not be checked"]),
        *(
            [f"this demo expired on {settings['expires']}"]
            if date.fromisoformat(settings["expires"]) < today
            else []
        ),
    )


def repo_root() -> Path:
    """The repository holding tf/ and ansible/: an editable install first, then upward from the current directory."""
    starts = (Path(__file__).resolve().parents[2], Path.cwd().resolve())
    found = next(
        (
            folder
            for start in starts
            for folder in (start, *start.parents)
            if (folder / "tf").is_dir() and (folder / "ansible").is_dir()
        ),
        None,
    )
    if found is None:
        raise DemoError("cannot find the repository (a folder with tf/ and ansible/)")
    return found


def public_ip() -> str | None:
    """Our address as AWS sees it, None when it cannot be known."""
    try:
        with urllib.request.urlopen(CHECKIP_URL, timeout=10) as response:
            return ipaddress.IPv4Address(response.read().decode().strip()).compressed
    except OSError, ValueError:
        return None


def missing_tools(tools: Iterable[str]) -> tuple[str, ...]:
    return tuple(tool for tool in tools if shutil.which(tool) is None)
