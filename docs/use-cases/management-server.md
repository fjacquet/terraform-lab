<!-- roles: mgmt -->

# Management server

## What it shows

A Windows desktop with every tool, the place an administrator works from. It is also the most comfortable place to present from.

## Settings

```hcl
roles = { mgmt = 1, sql = 1, fs = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Windows administration tools | `mgmt-0` | consoles for every Windows role |
| SQL Server Management Studio | `mgmt-0` | reaches `sql-0` |
| PuTTY, WinSCP, mRemoteNG | `mgmt-0` | reach the Linux and Windows servers |
| Chrome | `mgmt-0` | pages that only exist inside the demo |
| Public address | AWS | direct remote desktop from `allowed_ips` |

## Open it

`mgmt-0` in Guacamole, or any remote desktop client to its public address, as `ansible`.

## Exercises

### 1. Manage a server without logging in to it

`mgmt-0` is outside the domain, so give the account each time:

```powershell
$admin = Get-Credential 'EZLAB\Administrator'
$options = New-PSSessionOption -SkipCACheck -SkipCNCheck
Invoke-Command -ComputerName fs-0.ez-lab.xyz -UseSSL -SessionOption $options -Credential $admin { Get-SmbShare }
```

### 2. Query SQL Server

Management Studio, server `sql-0.ez-lab.xyz`, user `sa`, *Trust server certificate*. Run `SELECT @@VERSION`.

### 3. Copy a file to Linux

WinSCP, SFTP, `guacamole-0.ez-lab.xyz`, user `demo`.

### 4. Compare with a direct connection

Connect once through Guacamole and once with your own client: same desktop, but the first leaves nothing open on the customer's side.

## Operate it

Update the tools with `choco upgrade all -y`. The list installed by the kit is at the top of `ansible/playbooks/mgmt.yml`: add yours there.

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `mgmt` | windows | t3.medium | 50 GB | - | guacamole | `ansible/playbooks/mgmt.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The tools are installed | `choco list` | to verify |
| 2 | Remote desktop answers from an allowed address | your own client | to verify |
| 3 | SQL Server is reached | exercise 2 | to verify |
| 4 | Remote commands work over TLS | exercise 1 | to verify |

## Limits

- It is not in the domain, on purpose: it can be shown before and after a domain exists.
- Its public address is a second way in. Remove the role when you do not need it.
