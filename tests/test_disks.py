"""Linux data disks: smallest first, never the system disk, never a disk already in use."""

import json

import yaml
from aws import ANSIBLE, play

GB = 1024**3
LSBLK = {
    "blockdevices": [
        {
            "path": "/dev/nvme0n1",
            "size": 80 * GB,
            "type": "disk",
            "fstype": None,
            "children": [{}],
        },
        {"path": "/dev/nvme1n1", "size": 500 * GB, "type": "disk", "fstype": None},
        {"path": "/dev/nvme2n1", "size": 50 * GB, "type": "disk", "fstype": None},
        {"path": "/dev/nvme3n1", "size": 9 * GB, "type": "disk", "fstype": "xfs"},
        {"path": "/dev/zram0", "size": 8 * GB, "type": "disk", "fstype": "swap"},
    ]
}


def test_new_disks_in_order(tmp_path):
    tasks = yaml.safe_load(
        (ANSIBLE / "roles/linux_data_disks/tasks/main.yml").read_text()
    )
    new = next(t["vars"] for t in tasks if "linux_data_disks_new" in t.get("vars", {}))
    out = tmp_path / "disks"
    copy = {"dest": str(out), "content": "{{ linux_data_disks_new | to_json }}"}
    known = {
        "linux_data_disks_found": {"stdout": json.dumps(LSBLK)},
        "linux_data_disks_mounts": ["/usr/openv", "/backups"],
    }
    play(tmp_path, "redis", [{"ansible.builtin.copy": copy}], vars=known | new)
    assert json.loads(out.read_text()) == [
        ["/dev/nvme2n1", "/usr/openv"],
        ["/dev/nvme1n1", "/backups"],
    ]
