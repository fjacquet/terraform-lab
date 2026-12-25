<!-- roles: wsus -->

# Windows updates: WSUS

## What it shows

The company decides which updates are installed, when, and on which group of servers. Microsoft no longer develops it but still supports it, which makes it a migration subject.

## Settings

```hcl
roles = { wsus = 1, dc = 1, fs = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| WSUS | `wsus-0` | catalogue, approvals and reports |
| Internal database | `wsus-0` | keeps them |
| Content | `D:\WSUS` | the updates, downloaded once approved |
| Groups *Servers* and *Workstations* | `wsus-0` | targets of the approvals |

## Open it

*Server Manager, Tools, Windows Server Update Services* on `wsus-0`, as `Administrator`. **Build the day before**: the first synchronisation takes hours.

## Exercises

### 1. Follow the synchronisation

```powershell
$subscription = (Get-WsusServer).GetSubscription()
$subscription.GetSynchronizationStatus()
$subscription.GetSynchronizationProgress()
```

### 2. Send servers to WSUS

On `dc-0`:

```powershell
$key = 'HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate'
New-GPO WSUS | New-GPLink -Target (Get-ADDomain).DistinguishedName
Set-GPRegistryValue WSUS -Key $key -ValueName WUServer -Type String -Value http://wsus-0.ez-lab.xyz:8530
Set-GPRegistryValue WSUS -Key $key -ValueName WUStatusServer -Type String -Value http://wsus-0.ez-lab.xyz:8530
Set-GPRegistryValue WSUS -Key "$key\AU" -ValueName UseWUServer -Type DWord -Value 1
```

On `fs-0`: `gpupdate /force`, then `(New-Object -ComObject Microsoft.Update.AutoUpdate).DetectNow()`. It appears in *Computers, Unassigned*.

### 3. Approve for one group

Move `fs-0` to *Servers*. Choose an update, *Approve*, only for *Servers*. Its files are now downloaded, not before.

### 4. Report

*Reports, Computer status summary*: who is up to date, who is not.

## Operate it

| What | Command |
|---|---|
| Services | `Get-Service WsusService, W3SVC` |
| Clean up | `Invoke-WsusServerCleanup -CleanupObsoleteUpdates -CleanupUnneededContentFiles` |
| Health | `& 'C:\Program Files\Update Services\Tools\WsusUtil.exe' checkhealth`, then the *Application* log |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `wsus` | windows | m7i.xlarge | 100 GB | data 500 GB | guacamole | `ansible/playbooks/wsus.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The page of the service answers | `Invoke-WebRequest http://localhost:8530/selfupdate/wuident.cab -UseBasicParsing` | to verify |
| 2 | The products are the ones asked for | `(Get-WsusServer).GetSubscription().GetUpdateCategories().Title` | to verify |
| 3 | The first synchronisation succeeds | exercise 1 | to verify |
| 4 | A client reports | exercise 2 | to verify |

## Limits

- HTTP, not HTTPS: enough inside the demo, not for a company.
- Only two products are synchronised, Windows Server and SQL Server; the list is in `ansible/playbooks/wsus.yml`.
