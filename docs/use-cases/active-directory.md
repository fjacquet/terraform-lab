<!-- roles: dc -->

# Active Directory

## What it shows

A Windows domain ready to use: names, accounts, policies, and servers that joined by themselves. With two controllers, it survives the loss of one.

## Settings

```hcl
roles = { dc = 2, fs = 1, mgmt = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Forest and domain | `dc-0` | created first, named after `dns_suffix` |
| Second controller | `dc-1` | a full copy, added after the first |
| DNS | every controller | names of the domain, and of the servers outside it |
| Members | every Windows role that needs the domain | joined during the build |
| Recycle bin | the forest | restores deleted accounts |

`EZLAB` is the short name when `dns_suffix` is `ez-lab.xyz`. Windows LAPS is prepared in the directory but not enabled: it would give each server its own password.

## Open it

`dc-0` in Guacamole, as `EZLAB\Administrator`. *Server Manager, Tools*.

## Exercises

### 1. Look around

```powershell
Get-ADDomain | Select-Object DNSRoot, DomainMode, PDCEmulator
Get-ADDomainController -Filter * | Select-Object Name, IPv4Address
Get-ADComputer -Filter * | Select-Object Name
```

Every Windows server that joined is listed.

### 2. Create a person and a group

```powershell
$password = Read-Host -AsSecureString
New-ADUser -Name 'Ada Martin' -SamAccountName ada -AccountPassword $password -Enabled $true
New-ADGroup -Name Finance -GroupScope Global
Add-ADGroupMember Finance ada
```

Open `fs-0` as `EZLAB\ada`: the account works everywhere at once.

### 3. Delete by mistake, restore

```powershell
Remove-ADUser ada -Confirm:$false
Get-ADObject -Filter 'samAccountName -eq "ada"' -IncludeDeletedObjects | Restore-ADObject
Get-ADPrincipalGroupMembership ada
```

The account returns with its password and its groups.

### 4. Apply a policy

In *Group Policy Management*, create a policy on the domain that sets a logon message: *Computer Configuration, Policies, Windows Settings, Security Settings, Local Policies, Security Options, Interactive logon*. Then on `fs-0`: `gpupdate /force`, and log in again.

### 5. Lose a controller

Stop `dc-0` in the AWS console. On `dc-1`, `Get-ADDomain -Server dc-1` still answers and new accounts can be created. Members use `dc-0` for names: point one to `dc-1` before logging in there.

```powershell
Set-DnsClientServerAddress -InterfaceAlias (Get-NetAdapter | Select-Object -First 1).Name -ServerAddresses <address of dc-1>
```

Start `dc-0` again, then check the copies: `repadmin /replsummary`.

## Operate it

| What | Command on a controller |
|---|---|
| Health | `dcdiag /q` (says nothing when all is well) |
| Copies between controllers | `repadmin /replsummary` |
| Services | `Get-Service NTDS, DNS, Kdc, Netlogon, ADWS` |
| Logs | *Event Viewer, Applications and Services Logs, Directory Service* |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `dc` | windows | t3.medium | 50 GB | - | guacamole | `ansible/playbooks/dc.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The forest is created and named after `dns_suffix` | `Get-ADDomain` on `dc-0` | to verify |
| 2 | The second controller holds a copy | `repadmin /replsummary` | to verify |
| 3 | Members joined | `Get-ADComputer -Filter *` | to verify |
| 4 | Linux servers have a name in the domain | `Resolve-DnsName guacamole-0.ez-lab.xyz` on a member | to verify |
| 5 | The recycle bin is on | `(Get-ADOptionalFeature -Filter 'Name -like "Recycle*"').EnabledScopes` | to verify |
| 6 | A second `build` changes nothing | the summary of Ansible shows `changed=0` on `dc-0` | to verify |

## Limits

- Members only know the first controller for names.
- One site, one domain, no trust with another forest.
