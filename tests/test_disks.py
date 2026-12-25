"""Linux data disks: smallest first, never the system disk or swap, and the same folder after an interrupted run."""

import json
import shutil
import subprocess

import pytest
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
        {"path": "/dev/zram0", "size": 8 * GB, "type": "disk", "fstype": "swap"},
    ]
}


@pytest.mark.parametrize("first_run_stopped", [False, True])
def test_each_disk_keeps_its_folder(tmp_path, first_run_stopped):
    found = json.loads(json.dumps(LSBLK))
    if first_run_stopped:
        found["blockdevices"][2]["fstype"] = "xfs"
    tasks = yaml.safe_load(
        (ANSIBLE / "roles/linux_data_disks/tasks/main.yml").read_text()
    )
    new = next(
        t["vars"] for t in tasks if "linux_data_disks_pairs" in t.get("vars", {})
    )
    out = tmp_path / "disks"
    copy = {"dest": str(out), "content": "{{ linux_data_disks_pairs | to_json }}"}
    known = {
        "linux_data_disks_found": {"stdout": json.dumps(found)},
        "linux_data_disks_mounts": ["/usr/openv", "/backups"],
    }
    play(tmp_path, "redis", [{"ansible.builtin.copy": copy}], vars=known | new)
    assert json.loads(out.read_text()) == [
        ["/dev/nvme2n1", "/usr/openv"],
        ["/dev/nvme1n1", "/backups"],
    ]


@pytest.mark.skipif(shutil.which("pwsh") is None, reason="needs PowerShell")
@pytest.mark.parametrize(
    "stopped_after", ["nothing", "initialize", "partition", "format"]
)
def test_windows_disk_is_finished_after_an_interrupted_run(stopped_after):
    script = yaml.safe_load(
        (ANSIBLE / "roles/win_data_disks/tasks/main.yml").read_text()
    )[0]["ansible.windows.win_powershell"]["script"]
    done = ["nothing", "initialize", "partition", "format"].index(stopped_after)
    harness = f"""
      $ErrorActionPreference = 'Stop'
      $did = [Collections.Generic.List[string]]::new()
      $global:done = {done}
      filter Set-Disk {{}}
      function Get-Disk {{
        [pscustomobject]@{{ Number = 0; Size = 1; IsBoot = $true; IsSystem = $true; IsOffline = $false; PartitionStyle = 'GPT' }}
        [pscustomobject]@{{ Number = 1; Size = 2; IsBoot = $false; IsSystem = $false; IsOffline = $false
          PartitionStyle = $(if ($global:done -ge 1) {{ 'GPT' }} else {{ 'RAW' }}) }} }}
      function Initialize-Disk {{ param([Parameter(ValueFromPipeline)]$Disk, $PartitionStyle, [switch]$PassThru)
        process {{ $did.Add("initialize $($Disk.Number)"); $global:done = 1; if ($PassThru) {{ $Disk }} }} }}
      function Get-Partition {{ param([Parameter(ValueFromPipeline)]$Disk, $DiskNumber)
        process {{ if ($global:done -ge 2) {{ [pscustomobject]@{{ Type = 'Basic' }} }} }} }}
      function New-Partition {{ param([Parameter(ValueFromPipeline)]$Disk, [switch]$UseMaximumSize, [switch]$AssignDriveLetter)
        process {{ $did.Add("partition $($Disk.Number)"); $global:done = 2; [pscustomobject]@{{ Type = 'Basic' }} }} }}
      function Get-Volume {{ param([Parameter(ValueFromPipeline)]$Partition)
        process {{ [pscustomobject]@{{ FileSystem = $(if ($global:done -ge 3) {{ 'NTFS' }} else {{ '' }}) }} }} }}
      function Format-Volume {{ param([Parameter(ValueFromPipeline)]$Volume, $FileSystem, [switch]$Confirm)
        process {{ $did.Add('format'); $global:done = 3 }} }}
      $Ansible = [pscustomobject]@{{ Changed = $false }}
      {script}
      ConvertTo-Json @{{ did = @($did); changed = [bool]$Ansible.Changed }}"""
    run = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", harness],
        capture_output=True,
        text=True,
        check=True,
    )
    answer = json.loads(run.stdout)
    assert answer["did"] == ["initialize 1", "partition 1", "format"][done:]
    assert answer["changed"] == (done < 3)
