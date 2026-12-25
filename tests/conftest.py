"""Tests never read the owner's vault.yml: they work on a copy of the physical inventory with a fake vault.

The fake vault is vault.example.yml with every CHANGE_ME replaced, so the tests keep working whether or not a real,
encrypted ansible/vault.yml exists.
"""

import atexit
import shutil
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "ansible/inventory/physical"


def physical_inventory(dest: Path) -> Path:
    """Copy the physical inventory to dest without any real vault, add a fake one, return its hosts.yml."""
    shutil.copytree(SOURCE, dest, ignore=shutil.ignore_patterns("vault.yml*"))
    example = (SOURCE.parent.parent / "vault.example.yml").read_text()
    (dest / "group_vars/all/vault.yml").write_text(
        example.replace("CHANGE_ME", "test-only")
    )
    return dest / "hosts.yml"


_workdir = Path(tempfile.mkdtemp(prefix="hpc-tests-"))
atexit.register(shutil.rmtree, _workdir, ignore_errors=True)
PHYSICAL_HOSTS = physical_inventory(_workdir / "physical")
