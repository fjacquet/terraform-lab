<!-- roles: wds -->

# Installing computers over the network: WDS

## What it shows

How companies installed hundreds of computers from the network, and why they are leaving this method. The console, the images and the answers are real.

## Settings

```hcl
roles = { wds = 1, dc = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| WDS service | `wds-0` | answers computers that start from the network |
| Image store | `C:\RemoteInstall` | start and installation images |
| Deduplication | `wds-0` | images look alike and take little room |

## Open it

*Server Manager, Tools, Windows Deployment Services* on `wds-0`, as `EZLAB\Administrator`.

## Exercises

### 1. Look at the server

`wdsutil /Get-Server /Show:Config` shows that it answers every computer.

### 2. Add an image

With the ISO of a Windows version opened as `E:`:

```powershell
New-WdsInstallImageGroup -Name Servers
Import-WdsInstallImage -ImageGroup Servers -Path E:\sources\install.wim -ImageName 'Windows Server 2025 SERVERSTANDARD'
Get-WdsInstallImage
```

### 3. Register a computer in advance

`New-WdsClient -DeviceID 00-11-22-33-44-55 -DeviceName pc-001`: it will receive its name and its place in the domain.

### 4. Tell the end of the story

Import `E:\sources\boot.wim` as a start image. Microsoft blocks the installation of Windows 11 and recent servers with it. The start from the network and custom images still work; the replacements are Configuration Manager, Autopilot and Intune.

## Operate it

| What | Command |
|---|---|
| Service | `Get-Service WDSServer` |
| Refuse unknown computers | `wdsutil /Set-Server /AnswerClients:Known` |
| Events | *Event Viewer, Microsoft, Windows, Deployment-Services-Diagnostics* |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `wds` | windows | t3.medium | 250 GB | - | dc, guacamole | `ansible/playbooks/wds.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The store exists and the service runs | `wdsutil /Get-Server /Show:Config` | to verify |
| 2 | Every computer is answered | the same output, *Answer clients: Yes* | to verify |
| 3 | An image can be imported | exercise 2 | to verify |

## Limits

- Dell reports in its [labs](https://github.com/DellGEOS/AzureLocalHOLs/tree/main/admin-guides/03-DeployPhysicalServersWithMSLab) that machines refuse to start from WDS on Windows Server 2025, the version used here, and advises 2022. Microsoft does not confirm it, but has announced [the end of WDS](https://support.microsoft.com/en-us/help/5129631).
- No computer can start from the network on AWS: the last step is told, not shown.
- MDT, which the old lab used on top, was retired by Microsoft and is not installed.
