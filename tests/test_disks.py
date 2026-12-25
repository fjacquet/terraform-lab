"""Data disks are found by the number of their AWS volume, whatever their size, their order, or an interrupted run."""

import json
import shutil
import subprocess

import pytest
import yaml
from aws import ANSIBLE, play

LSBLK = {
    "blockdevices": [
        {"path": "/dev/nvme0n1", "serial": "vol0root"},
        # Local disk of types such as m6id: erased when the server stops.
        {"path": "/dev/nvme1n1", "serial": "AWS123"},
        {"path": "/dev/nvme2n1", "serial": "vol0aaa"},
        {"path": "/dev/nvme3n1", "serial": "vol0bbb"},
        {"path": "/dev/zram0", "serial": None},
    ]
}


def test_each_volume_gets_its_folder(tmp_path):
    tasks = yaml.safe_load(
        (ANSIBLE / "roles/linux_data_disks/tasks/main.yml").read_text()
    )
    pairs = next(
        t["vars"] for t in tasks if "linux_data_disks_pairs" in t.get("vars", {})
    )
    out = tmp_path / "disks"
    copy = {"dest": str(out), "content": "{{ linux_data_disks_pairs | to_json }}"}
    known = {
        "linux_data_disks_found": {"stdout": json.dumps(LSBLK)},
        "linux_data_disks_mounts": {"openv": "/usr/openv", "backups": "/backups"},
        "disks": {"backups": "vol-0aaa", "openv": "vol-0bbb"},
    }
    play(tmp_path, "redis", [{"ansible.builtin.copy": copy}], vars=known | pairs)
    assert dict(map(reversed, json.loads(out.read_text()))) == {
        "/usr/openv": "/dev/nvme3n1",
        "/backups": "/dev/nvme2n1",
    }


def test_playbooks_only_name_disks_of_the_catalogue():
    roles = yaml.safe_load((ANSIBLE.parent / "catalogue.yaml").read_text())["roles"]
    for role in ("nbu", "oracle"):
        play_vars = yaml.safe_load((ANSIBLE / f"playbooks/{role}.yml").read_text())[0]
        assert set(play_vars["vars"]["linux_data_disks_mounts"]) == set(
            roles[role]["disks"]
        )


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="needs PowerShell")
@pytest.mark.parametrize(
    ("done", "letter", "steps"),
    [
        (0, "", ["initialize 2", "partition D", "format D"]),
        (1, "", ["partition D", "format D"]),
        (2, "D", ["format D"]),
        (3, "D", []),
        # Formatted by somebody else, under another letter.
        (3, "F", ["letter D"]),
    ],
)
def test_windows_volume_gets_its_letter(done, letter, steps):
    script = yaml.safe_load(
        (ANSIBLE / "roles/win_data_disks/tasks/main.yml").read_text()
    )[0]["ansible.windows.win_powershell"]["script"]
    harness = f"""
      $ErrorActionPreference = 'Stop'
      $did = [Collections.Generic.List[string]]::new()
      $global:done = {done} ; $global:letter = '{letter}'
      function Disk($Number, $Serial, $Style) {{
        [pscustomobject]@{{ Number = $Number; SerialNumber = $Serial; IsOffline = $false; PartitionStyle = $Style }} }}
      function Get-Disk {{
        Disk 0 'vol0root_00000001.' 'GPT'
        Disk 1 'AWS123_00000001.' 'RAW'
        Disk 2 'vol0aaa_00000001.' $(if ($global:done -ge 1) {{ 'GPT' }} else {{ 'RAW' }}) }}
      function Initialize-Disk {{ param([Parameter(ValueFromPipeline)]$Disk, $PartitionStyle)
        process {{ $did.Add("initialize $($Disk.Number)"); $global:done = 1 }} }}
      function Get-Partition {{ param([Parameter(ValueFromPipeline)]$Disk)
        process {{ if ($global:done -ge 2) {{ [pscustomobject]@{{ Type = 'Basic'; DriveLetter = $global:letter }} }} }} }}
      function New-Partition {{ param([Parameter(ValueFromPipeline)]$Disk, [switch]$UseMaximumSize, $DriveLetter)
        process {{ $did.Add("partition $DriveLetter"); $global:done = 2; $global:letter = $DriveLetter }} }}
      function Set-Partition {{ param([Parameter(ValueFromPipeline)]$Partition, $NewDriveLetter)
        process {{ $did.Add("letter $NewDriveLetter"); $global:letter = $NewDriveLetter }} }}
      function Get-Volume {{ param($DriveLetter)
        [pscustomobject]@{{ FileSystem = $(if ($global:done -ge 3) {{ 'NTFS' }} else {{ '' }}) }} }}
      function Format-Volume {{ param($DriveLetter, $FileSystem, [switch]$Confirm)
        $did.Add("format $DriveLetter"); $global:done = 3 }}
      $Ansible = [pscustomobject]@{{ Changed = $false }}
      & {{ {script} }} -Volumes 'vol-0aaa'
      ConvertTo-Json @{{ did = @($did); changed = [bool]$Ansible.Changed }}"""
    run = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", harness],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(run.stdout) == {"did": steps, "changed": bool(steps)}
