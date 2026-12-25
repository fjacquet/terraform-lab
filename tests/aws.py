"""A sample of the inventory OpenTofu writes, and a way to play tasks on it without connecting to anything."""

import os
import subprocess
import sys
from pathlib import Path

import yaml

ANSIBLE = Path(__file__).resolve().parents[1] / "ansible"
# Characters that break XML, YAML or a shell when somebody forgets to quote.
PASSWORD = "Pa&ss<word>!12"
SHAPE = {"vcpus": 4, "threads": 1, "memory_mb": 16384, "efa": False, "disks": {}}


def server(
    public: str | None,
    private: str,
    user: str = "admin",
    subnet: str = "10.0.51.0/24",
    aliases: tuple[str, ...] = (),
) -> dict:
    return SHAPE | {
        "ansible_host": public or private,
        "private_ip": private,
        "ansible_user": user,
        "subnet_cidr": subnet,
        "aliases": list(aliases),
    }


HPC = "10.0.0.0/24"
HOSTS = {
    "guacamole": {
        "guacamole-0": server("198.51.100.9", "10.0.11.5", aliases=("bastion",))
    },
    "redis": {"redis-0": server(None, "10.0.51.6")},
    "dc": {
        "dc-0": server(None, "10.0.51.7", "ansible"),
        "dc-1": server(None, "10.0.51.9", "ansible"),
    },
    "sql": {"sql-0": server(None, "10.0.51.10", "ansible")},
    "mgmt": {"mgmt-0": server("198.51.100.8", "10.0.11.8", "ansible")},
    "login": {"login": server("198.51.100.7", "10.0.0.9", "ubuntu", HPC)},
    "compute": {"c1": server("198.51.100.6", "10.0.0.8", "ubuntu", HPC)},
}
PARENTS = {
    "linux": ("guacamole", "redis", "login", "compute"),
    "windows": ("dc", "sql", "mgmt"),
    "domain": ("dc", "sql"),
    "backup_clients": ("guacamole", "redis", "dc", "sql", "mgmt"),
}
INVENTORY = {
    "all": {
        "vars": {
            "platform": "aws",
            "demo_name": "acme",
            "demo_password": PASSWORD,
            "dns_suffix": "ez-lab.xyz",
            "bastion_ip": "198.51.100.9",
            "ssh_private_key": "/keys/demo",
            "aws_profile": "default",
            "installers_bucket": "vendor-files",
            "installers_files": {},
            "sharepoint_product_key": "",
            "letsencrypt_staging": False,
            "vault_tailscale_authkey": "",
            "web_pages": [
                {
                    "name": "guacamole",
                    "host": "guacamole.198-51-100-9.sslip.io",
                    "url": "http://127.0.0.1:8080",
                }
            ],
        },
        "children": {group: {"hosts": hosts} for group, hosts in HOSTS.items()}
        | {
            parent: {"children": {group: {} for group in groups}}
            for parent, groups in PARENTS.items()
        },
    }
}


def tasks_in(node):
    """Every mapping of a YAML document, blocks included."""
    if isinstance(node, dict):
        yield node
    children = (
        node.values()
        if isinstance(node, dict)
        else node
        if isinstance(node, list)
        else ()
    )
    for child in children:
        yield from tasks_in(child)


def inventory(folder: Path) -> Path:
    """The sample next to the real group_vars, as `demo build` leaves it."""
    (folder / "group_vars").symlink_to(ANSIBLE / "inventory/aws/group_vars")
    path = folder / "acme.yml"
    path.write_text(yaml.safe_dump(INVENTORY))
    return path


def play(
    folder: Path, hosts: str, tasks: list[dict], vars: dict | None = None, **keywords
) -> str:
    """Run the tasks on this machine with the variables of the given hosts."""
    book = folder / "play.yml"
    local = {
        "ansible_connection": "local",
        "ansible_python_interpreter": sys.executable,
        "ansible_become": False,
    }
    book.write_text(
        yaml.safe_dump(
            [
                {
                    "hosts": hosts,
                    "gather_facts": False,
                    "vars": local | (vars or {}),
                    "tasks": tasks,
                    **keywords,
                }
            ]
        )
    )
    done = subprocess.run(
        [
            str(Path(sys.executable).parent / "ansible-playbook"),
            "-i",
            str(inventory(folder)),
            str(book),
        ],
        cwd=ANSIBLE,
        env=os.environ | {"ANSIBLE_ROLES_PATH": str(ANSIBLE / "roles")},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout
