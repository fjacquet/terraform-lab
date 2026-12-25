<!-- roles: nps -->

# Network access control: RADIUS

## What it shows

One place decides who may use the Wi-Fi, the VPN or the switches, with the accounts of the domain. Windows calls it Network Policy Server.

## Settings

```hcl
roles = { nps = 1, mgmt = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| NPS service | `nps-0` | answers RADIUS on UDP 1812 and 1813 |
| Client `demo` | `nps-0` | accepts equipment of the demo network |
| Group *RAS and IAS Servers* | the domain | lets NPS read the accounts |
| Shared secret | both sides | the demo password |

## Open it

*Server Manager, Tools, Network Policy Server* on `nps-0`, as `EZLAB\Administrator`.

## Exercises

### 1. Look at the equipment allowed to ask

`Get-NpsRadiusClient` shows `demo`, for the whole demo network. In real life there is one entry per switch or access point.

### 2. Write a policy

In *Policies, Network Policies*, add one named *Staff*: condition *Windows Groups, Domain Users*; permission *Access granted*; authentication *PAP* for the next exercise only, because the test tool uses it.

### 3. Ask from a Linux server

On a Debian server of the demo:

```bash
sudo apt install -y freeradius-utils
radtest ada '<password of ada>' nps-0.ez-lab.xyz 0 '<demo password>'
```

`Access-Accept` or `Access-Reject`: try a wrong password, then an account outside the group.

### 4. Read the decision

On `nps-0`, *Event Viewer, Custom Views, Server Roles, Network Policy and Access Services*. Event 6272 is a yes, 6273 a no, with its reason.

## Operate it

| What | Command |
|---|---|
| Service | `Get-Service IAS` |
| Copy of the configuration | `Export-NpsConfiguration -Path C:\installers\nps.xml` (contains the secrets) |
| Restore it | `Import-NpsConfiguration -Path C:\installers\nps.xml` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `nps` | windows | t3.medium | 50 GB | - | dc, guacamole | `ansible/playbooks/nps.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The service runs | `Get-Service IAS` | to verify |
| 2 | NPS is in its group | `Get-ADGroupMember 'RAS and IAS Servers'` on `dc-0` | to verify |
| 3 | A request is accepted, another refused | exercise 3 | to verify |
| 4 | The reason is logged | exercise 4 | to verify |

## Limits

- No real equipment asks: `radtest` plays its part.
- PAP is for the test only. Certificates need the [certificate authority](certificates.md).
