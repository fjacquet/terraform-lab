<!-- roles: wac -->

# Windows Admin Center

## What it shows

Windows servers managed from a browser: performance, updates, disks, events, PowerShell. It replaces a dozen consoles, and needs nothing on the servers.

## Settings

```hcl
roles = { wac = 1, dc = 1, fs = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Gateway | `wac-0` | the web page, and the only machine that talks to the servers |
| Remote management | every Windows server | WinRM, already on |
| Traefik | `guacamole-0` | publishes the page with a real certificate |

## Open it

The address *wac* printed by `build`, as `Administrator` of `wac-0`.

## Exercises

### 1. Add servers

*Add, Servers*, `fs-0.ez-lab.xyz`, then the account `EZLAB\Administrator`. Do the same with `dc-0.ez-lab.xyz`.

### 2. Look at a server

Open `fs-0`: *Overview* moves live. Start a load in *PowerShell*, `1..4 | ForEach-Object { Start-Job { while ($true) {} } }`, and watch. Then `Get-Job | Remove-Job -Force`.

### 3. Do the work of four consoles

On `fs-0`: *Files and file sharing* to add a share, *Services* to restart one, *Events* to filter the errors of the day, *Updates* to list what is missing.

### 4. Show the script behind

At the top right, *View PowerShell scripts*: everything the page does can be automated.

## Operate it

| What | Command on `wac-0` |
|---|---|
| Service | `Get-Service *AdminCenter*` |
| Update | `choco upgrade windows-admin-center -y` |
| Extensions | in the page: *Settings, Extensions* |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `wac` | windows | t3.medium | 50 GB | - | guacamole | `ansible/playbooks/wac.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The page answers through its public name | the address printed by `build` | to verify |
| 2 | The current package listens on port 443 | `Get-NetTCPConnection -LocalPort 443 -State Listen` on `wac-0` | to verify |
| 3 | A server of the domain can be added | exercise 1 | to verify |
| 4 | PowerShell works in the page | exercise 2 | to verify |

## Limits

- `wac-0` is outside the domain: each server asks for an account.
- Links to Azure are visible but not configured.
