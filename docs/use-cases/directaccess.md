<!-- roles: da -->

# Remote access without a VPN client: DirectAccess

## What it shows

Portable computers of the domain reach the company as soon as they are online, without anything to start. Microsoft has deprecated it: the subject is moving to Always On VPN.

## Settings

```hcl
roles = { da = 1, dc = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Remote access server | `da-0` | receives the computers on port 443 |
| Two group policies | the domain | configure the server and the clients |
| Windows firewall | `da-0` | on, contrary to the other servers: DirectAccess requires it |

## Open it

*Server Manager, Tools, Remote Access Management* on `da-0`, as `EZLAB\Administrator`.

## Exercises

### 1. Look at the health

`Get-RemoteAccessHealth | Select-Object Component, HealthState`. Read it with the customer: each line is something to maintain.

### 2. See what the domain received

On `dc-0`, *Group Policy Management*: *DirectAccess Clients* and *DirectAccess Server*. Open the report of the first one.

### 3. Look at a client's side

On a member of the domain, `Get-DAConnectionStatus` and `Get-DnsClientNrptPolicy` show how it would decide which names go through the company.

### 4. Tell the migration

Put the two side by side: DirectAccess needs the Enterprise edition and IPv6 inside; Always On VPN is configured per user or device, works with other systems and with conditional access.

## Operate it

| What | Command |
|---|---|
| Services | `Get-Service RaMgmtSvc, IKEEXT, iphlpsvc` |
| Configuration | `Get-RemoteAccess`, `Get-DAServer` |
| Remove it | `Uninstall-RemoteAccess -Force` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `da` | windows | t3.medium | 50 GB | - | dc, guacamole | `ansible/playbooks/da.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The configuration is accepted with one network card | `(Get-RemoteAccess).DAStatus` is `Installed` | to verify |
| 2 | Ansible still reaches the server with its firewall on | a second `build` | to verify |
| 3 | Every component is healthy | exercise 1 | to verify |
| 4 | The policies exist | exercise 2 | to verify |

## Limits

- No portable computer connects from outside in this demo.
- Clients would need the public name, a trusted certificate and the Enterprise edition.
