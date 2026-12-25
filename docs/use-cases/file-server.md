<!-- roles: fs -->

# File server

## What it shows

Shared folders that only show people what they can open, encrypted on the way, on a disk that removes duplicates. A good place to delete a file and restore it.

## Settings

```hcl
roles = { fs = 1, mgmt = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Share `samples` | `fs-0`, `D:\samples` | read for the domain, full control for its administrators |
| Data disk | `D:` | separate from the system |
| Deduplication | `fs-0` | installed, to enable on a volume |
| DFS, quotas, Work Folders | `fs-0` | installed, to configure during the demo |

## Open it

`\\fs-0.ez-lab.xyz\samples` from any server of the domain, or `fs-0` itself in Guacamole.

## Exercises

### 1. Share and read

On `fs-0`, as `EZLAB\Administrator`:

```powershell
1..50 | ForEach-Object { "Report $_" | Set-Content "D:\samples\report-$_.txt" }
```

From another server, open the share as an ordinary user of the domain: the files can be read, not changed.

### 2. Hide what is not allowed

```powershell
New-Item D:\samples\finance -ItemType Directory
icacls D:\samples\finance /inheritance:r /grant 'EZLAB\Domain Admins:(OI)(CI)F'
```

An ordinary user does not even see the folder.

### 3. Prove the encryption

On the client, while the share is open: `Get-SmbConnection | Select-Object ServerName, ShareName, Dialect, Encrypted`.

### 4. Remove duplicates

```powershell
Enable-DedupVolume D: -UsageType Default
Set-DedupVolume D: -MinimumFileAgeDays 0
1..20 | ForEach-Object { Copy-Item C:\Windows\explorer.exe "D:\samples\copy-$_.exe" }
Start-DedupJob D: -Type Optimization -Wait
Get-DedupStatus D: | Select-Object SavedSpace, OptimizedFilesCount
```

### 5. One name for several servers

With `fs = 2`, in *DFS Management*, create a namespace `\\ez-lab.xyz\files` with a folder that points to both servers. Users keep the same path when a server changes.

### 6. Set a limit

In *File Server Resource Manager*, set a quota of 100 MB on `D:\samples`, then copy a larger file: Windows refuses.

## Operate it

| What | Command |
|---|---|
| Shares | `Get-SmbShare` |
| Who is connected | `Get-SmbSession`, `Get-SmbOpenFile` |
| Service | `Get-Service LanmanServer` |
| Space | `Get-Volume D` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `fs` | windows | t3.medium | 50 GB | data 100 GB | dc, guacamole | `ansible/playbooks/fs.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The share exists and is encrypted | `Get-SmbShare samples | Select-Object EncryptData` | to verify |
| 2 | The data disk is `D:` with the size asked for | `Get-Volume D` | to verify |
| 3 | An ordinary user reads but cannot write | exercise 1 | to verify |
| 4 | Hidden folders stay hidden | exercise 2 | to verify |

## Limits

- Two file servers do not copy each other's data until DFS replication is configured.
- Automatic shares such as `C$` are off, except when Commvault or a cluster needs them.
