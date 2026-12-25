<!-- roles: simpana -->

# Backup: Commvault

## What it shows

The same promise with another product: one console, plans instead of schedules, and a restore from the browser. The role is still called `simpana`, its former name.

## Settings

```hcl
roles      = { simpana = 1, fs = 1, redis = 1 }
installers = {
  simpana         = "commvault-server.zip"
  simpana-windows = "commvault-windows.zip"
  simpana-linux   = "commvault-linux.tar"
}
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| CommServe, Web Server, Command Center | `simpana-0`, Windows Server 2025 | the brain and the page |
| MediaAgent | `simpana-0` | writes the backups |
| Agents | every Windows, Debian and Red Hat server | read and restore files |
| Disks | `D:` 100 GB, `E:` 500 GB | the product's data, the library |

Commvault installs silently from a **custom package**, which you build once with its download manager. Each contains its own answers:

- `simpana`: zip with `Setup.exe` and `install.xml`, for CommServe, Web Server, Command Center and MediaAgent.
- `simpana-windows`: zip with `Setup.exe` and `install.xml`, for the File System agent.
- `simpana-linux`: tar with `cvpkgadd`, for the File System agent.

In both agent packages, name the server `simpana-0.ez-lab.xyz` and give an account allowed to register clients. Otherwise the agents install but never appear.

## Open it

The address *simpana* printed by `build`, followed by `/commandcenter`, with the account chosen in the package.

## Exercises

### 1. See the clients

*Protect, File servers*: every server of the demo should be there. If one is missing, its package does not know the server.

### 2. First setup

Follow the guided setup: a disk library on `E:\`, then a plan with its frequency and its retention.

### 3. Protect a server

Assign the plan to `fs-0`, choose `D:\samples`, *Back up now*, and follow it in *Jobs*.

### 4. Lose a file, restore it

Delete a file on `fs-0`. *Restore*, browse to the date before, choose it, *Restore in place*. Open it.

### 5. Send the agent from the console

On `redis-0`, uninstall the agent. In the page, *Add server*, `redis-0.ez-lab.xyz`: the console installs it again. The firewall allows it from the backup server only.

## Operate it

| What | Command |
|---|---|
| Services on Windows | `Get-Service Gx*` |
| Services on Linux | `sudo commvault status` |
| Logs on Windows | `C:\Program Files\Commvault\ContentStore\Log Files` |
| Logs on Linux | `/var/log/commvault/Log_Files` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `simpana` | windows | m7i.xlarge | 80 GB | data 100 GB, library 500 GB | guacamole | `ansible/playbooks/simpana.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The server installs from the custom package | the output of the build | to verify |
| 2 | The names of its services are the expected ones | `Get-Service GxCVD*` | to verify |
| 3 | The Linux agent installs without asking anything | the step *Install it* on `guacamole-0` | to verify |
| 4 | Agents register by themselves | exercise 1 | to verify |
| 5 | The console can send an agent | exercise 5 | to verify |

## Limits

- `build` cannot check the registration of the agents: look at the list.
- Everything depends on packages you build: test them once before the demo.
- Databases are only protected as files.
