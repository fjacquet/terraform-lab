<!-- roles: nbu -->

# Backup: NetBackup

## What it shows

One server protects every other server of the demo, Windows and Linux. The customer deletes a file and gets it back in front of you.

## Settings

```hcl
roles      = { nbu = 1, fs = 1, redis = 1 }
installers = {
  nbu         = "NetBackup_11.1_LinuxR_x86_64.tar.gz"
  nbu-linux   = "NetBackup_11.1_CLIENTS2.tar.gz"
  nbu-windows = "NetBackup_11.1_Win.zip"
}
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Primary server | `nbu-0`, Red Hat Enterprise Linux 9 | catalogue, schedules, web page; it also writes the backups |
| Client | every Windows, Debian and Red Hat server | reads and restores files |
| Certificates | `nbu-0` | each client receives one, with a token valid for one day |
| `/usr/openv` | 50 GB disk | the product and its catalogue |
| `/backups` | 500 GB disk | the backups |

The files come from the Cohesity support portal. `nbu-windows` is a **zip** of the Windows package, with its `x64` folder and `silentclient.cmd`. `nbu-linux` is always needed, because Guacamole is a Linux client. HPC nodes and FreeBSD get no client.

## Open it

The address *nbu* printed by `build`, as `demo`, type *unixpwd*, domain `nbu-0.ez-lab.xyz`.

## Exercises

### 1. See the clients

On `nbu-0`:

```bash
sudo /usr/openv/netbackup/bin/admincmd/bptestbpcd -client fs-0.ez-lab.xyz -verbose
sudo /usr/openv/netbackup/bin/nbcertcmd -listCertDetails
```

### 2. Give it a place to write

`sudo mkdir -p /backups/simple` on `nbu-0`. In the page, *Storage, Storage configuration*, add a *BasicDisk* unit named `simple` on this folder.

### 3. Protect a server

*Protection, Policies*, add `windows-files`: type *MS-Windows*, storage `simple`, a full schedule, the client `fs-0.ez-lab.xyz`, the folder `D:\samples`. Start it with *Manual backup* and follow it in *Activity monitor*.

For a Linux server, the type is *Standard* and the folder, for example, `/etc`.

### 4. Lose a file, restore it

Delete a file of `D:\samples` on `fs-0`. In the page, *Recovery, Regular recovery*: the client, the date, the file. Restore it where it was, and open it.

### 5. Only what changed

Add an *incremental* schedule to the policy, change one file, run it: compare the size and the time with the full one.

### 6. Lose a whole folder, elsewhere

Restore `D:\samples` of `fs-0` to another client, to show a recovery on a different server.

## Operate it

| What | Command on `nbu-0` |
|---|---|
| Services | `sudo /usr/openv/netbackup/bin/bpps -x` |
| Stop, start | `sudo /usr/openv/netbackup/bin/bp.kill_all`, `sudo /usr/openv/netbackup/bin/bp.start_all` |
| Last jobs | `sudo /usr/openv/netbackup/bin/admincmd/bpdbjobs -report -most_columns` |
| What an error number means | `sudo /usr/openv/netbackup/bin/admincmd/bperror -S <number>` |

A new certificate for a client: `nbcertcmd -getCertificate` on it, in `/usr/openv/netbackup/bin` or `C:\Program Files\Cohesity NetBackup\NetBackup\bin`.

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `nbu` | rhel9 | m7i.xlarge | 80 GB | backups 500 GB, openv 50 GB | guacamole | `ansible/playbooks/nbu.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

What `build` does: installs the server with the evaluation licence, gives `demo` the administrator role, reads the fingerprint of its certificate authority, creates a token, installs each client with both, then opens a connection from the server to every client. It fails if one does not answer.

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The packages install in the documented order | the output of the build | to verify |
| 2 | `demo` can log in from the command line and create a token | the step *Create a token for the clients*; the most uncertain one | to verify |
| 3 | The script installs a Debian client without asking anything | the step *Install it* on `guacamole-0` | to verify |
| 4 | The silent installation works on Windows | the step *Install it* on `fs-0` | to verify |
| 5 | The server reaches every client | the last step of the build | to verify |
| 6 | The web page answers on port 443 | the address printed by `build` | to verify |
| 7 | Red Hat Enterprise Linux 10 is accepted as a client | add `oracle = 1` | to verify |

## Limits

- The evaluation licence ends after a limited time.
- The page follows the version you provide: some menus may have another name.
- Databases are not protected as such: only files, until you configure an agent for SQL Server or Oracle.
