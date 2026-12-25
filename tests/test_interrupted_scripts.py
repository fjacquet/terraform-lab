"""A long Windows script that stops halfway is finished by the next build, whatever the step it stopped at.

The scripts run here in PowerShell with stand-ins for the Windows commands: each remembers it was called, and one of
them fails the first time.
"""

import json
import shutil
import subprocess

import pytest
import yaml
from aws import ANSIBLE, tasks_in

pytestmark = pytest.mark.skipif(shutil.which("pwsh") is None, reason="needs PowerShell")

# Name of the step: what it leaves behind.
FARM = {
    "New-SPConfigurationDatabase": "farm", "Install-SPHelpCollection": "", "Initialize-SPResourceSecurity": "",
    "Install-SPService": "", "Install-SPFeature": "", "New-SPCentralAdministration": "admin",
    "Install-SPApplicationContent": "", "New-SPWebApplication": "web", "New-SPSite": "site",
    "New-SPAlternateURL": "",
}  # fmt: skip
IPAM = {
    "Invoke-IpamServerProvisioning": "database", "Invoke-IpamGpoProvisioning": "policies",
    "Set-IpamConfiguration": "method", "Add-IpamDiscoveryDomain": "domain",
}  # fmt: skip
ROOT_CA = {
    "Install-AdcsCertificationAuthority": "authority", "Add-CACrlDistributionPoint": "",
    "Add-CAAuthorityInformationAccess": "", "Restart-Service": "", "certutil.exe": "",
}  # fmt: skip
CLUSTER_STORAGE = {
    "Set-ClusterQuorum": "witness", "Enable-ClusterStorageSpacesDirect": "pool", "Set-StorageHealthSetting": "",
    "New-Volume": "volume", "Add-ClusterScaleOutFileServerRole": "server",
}  # fmt: skip
# How the scripts look at what exists. SharePoint and IPAM refuse to create the same thing twice.
READERS = """
function Import-Module {} ; function Start-Sleep {}
function Test-Path { param($Path) $has.ContainsKey("file $Path") }
function New-Item { param($Path, $ItemType, [switch]$Force) $has["file $Path"] = $true }
function Get-SPFarm { if ($has.farm) { 'farm' } }
function Get-SPWebApplication { param([switch]$IncludeCentralAdministration)
  if ($has.admin -and $IncludeCentralAdministration) { [pscustomobject]@{ IsAdministrationWebApplication = $true } }
  if ($has.web) { [pscustomobject]@{ IsAdministrationWebApplication = $false } } }
function Get-SPSite { if ($has.site) { 'site' } }
function New-SPManagedAccount { 'account' } ; function Get-SPManagedAccount { 'account' }
function New-SPAuthenticationProvider { 'provider' }
function Get-SPAlternateURL { }
function Get-GPO { if ($has.policies) { 1..3 | ForEach-Object { [pscustomobject]@{ DisplayName = "EZIPAM_$_" } } } }
function Get-IpamConfiguration { if (-not $has.database) { Write-Error 'no database' ; return }
  [pscustomobject]@{ ProvisioningMethod = $(if ($has.method) { 'Automatic' } else { 'Manual' }) } }
function Get-IpamDiscoveryDomain { if ($has.domain) { [pscustomobject]@{ Name = 'ez-lab.xyz' } } }
function Get-ItemProperty { [pscustomobject]@{ Active = $(if ($has.authority) { 'EZLAB-ROOT' }) } }
function Get-CACrlDistributionPoint {} ; function Remove-CACrlDistributionPoint {}
function Get-ClusterQuorum { [pscustomobject]@{ QuorumResource = $(if ($has.witness) { 'File Share Witness' }) } }
function Get-ClusterStorageSpacesDirect { [pscustomobject]@{ State = $(if ($has.pool) { 'Enabled' } else { 'Disabled' }) } }
function Get-StorageSubSystem { 'Clustered Windows Storage on sofs' }
function Get-VirtualDisk { if ($has.volume) { 'files' } }
function Get-ClusterGroup { if ($has.server) { 'files' } }
function Get-CAAuthorityInformationAccess {} ; function Remove-CAAuthorityInformationAccess {}
"""
CASES = {
    "sharepoint": (FARM, {"Password": "x", "Account": "a", "Url": "u", "Public": "p", "Sql": "s"}),
    "ipam": (IPAM, {"Domain": "ez-lab.xyz", "Prefix": "EZIPAM"}),
    "sofs": (CLUSTER_STORAGE, {"Witness": "w", "VolumeGB": 50}),
    "pki-rca": (ROOT_CA, {"Name": "EZLAB-ROOT", "Url": "http://pki"}),
}  # fmt: skip


def script_of(playbook, first_step):
    book = yaml.safe_load((ANSIBLE / f"playbooks/{playbook}.yml").read_text())
    return next(
        task["ansible.windows.win_powershell"]["script"]
        for task in tasks_in(book)
        if first_step in str(task.get("ansible.windows.win_powershell", ""))
    )


def run_twice(tmp_path, script, steps, parameters, broken):
    """What was called in the second run, after a first one that stopped at the broken step, and in a third."""
    stand_ins = "\n".join(
        f"function {name} {{ $calls.Add('{name}')\n"
        f"  if ($broken -eq '{name}') {{ throw 'stopped' }}\n"
        + (
            f"  if ($has['{leaves}']) {{ throw '{leaves} exists already' }}\n  $has['{leaves}'] = $true\n"
            if leaves
            else ""
        )
        + "}"
        for name, leaves in steps.items()
    )
    (tmp_path / "script.ps1").write_text(script)
    (tmp_path / "parameters.json").write_text(json.dumps(parameters))
    harness = f"""
      $ErrorActionPreference = 'Stop'
      $has = @{{}} ; $calls = [Collections.Generic.List[string]]::new()
      {READERS}
      {stand_ins}
      $parameters = Get-Content '{tmp_path}/parameters.json' -Raw | ConvertFrom-Json -AsHashtable
      $script = [scriptblock]::Create((Get-Content '{tmp_path}/script.ps1' -Raw))
      $runs = foreach ($broken in '{broken}', '', '') {{
        $calls.Clear() ; $failed = ''
        $Ansible = [pscustomobject]@{{ Changed = $false; Result = $null }}
        try {{ & $script @parameters | Out-Null }} catch {{ $failed = "$_" }}
        [pscustomobject]@{{ calls = @($calls); failed = $failed; changed = [bool]$Ansible.Changed }}
      }}
      ConvertTo-Json @($runs) -Depth 4"""
    done = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", harness],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout)


@pytest.mark.parametrize(
    ("playbook", "broken"),
    [(playbook, step) for playbook, (steps, _) in CASES.items() for step in steps],
)
def test_next_build_finishes_the_work(tmp_path, playbook, broken):
    steps, parameters = CASES[playbook]
    script = script_of(playbook, next(iter(steps)))
    first, second, third = run_twice(tmp_path, script, steps, parameters, broken)
    assert first["failed"] == "stopped"
    names = [*steps]
    assert not second["failed"], second["failed"]
    assert set(names[names.index(broken) :]) <= set(second["calls"])
    assert not third["failed"]
    # Their stand-ins never remember.
    assert set(third["calls"]) <= {"New-SPAlternateURL", "Set-StorageHealthSetting"}
    assert third["changed"] == ("New-SPAlternateURL" in third["calls"])


@pytest.mark.parametrize(
    ("members", "expected"),
    [
        ([], ["create sofs-0 sofs-1 sofs-2"]),
        (["sofs-0", "sofs-1"], ["add sofs-2"]),
        (["sofs-0", "sofs-1", "sofs-2"], []),
    ],
)
def test_new_servers_join_the_cluster(members, expected):
    script = script_of("sofs", "New-Cluster")
    present = ", ".join(f"'{name}'" for name in members)
    harness = f"""
      $ErrorActionPreference = 'Stop'
      $members = @({present}) ; $did = [Collections.Generic.List[string]]::new()
      function Get-Service {{ [pscustomobject]@{{ Status = $(if ($members) {{ 'Running' }} else {{ 'Stopped' }}) }} }}
      function Get-ClusterNode {{ $members | ForEach-Object {{ [pscustomobject]@{{ Name = $_ }} }} }}
      function New-Cluster {{ param($Name, $Node, [switch]$NoStorage, $AdministrativeAccessPoint, $ManagementPointNetworkType)
        $did.Add("create $Node") }}
      function Add-ClusterNode {{ param($Name, [switch]$NoStorage) $did.Add("add $Name") }}
      $Ansible = [pscustomobject]@{{ Changed = $false }}
      & {{ {script} }} -Nodes 'sofs-0', 'sofs-1', 'sofs-2'
      ConvertTo-Json @{{ did = @($did); changed = [bool]$Ansible.Changed }}"""
    done = subprocess.run(
        ["pwsh", "-NoProfile", "-Command", harness],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(done.stdout) == {"did": expected, "changed": bool(expected)}
