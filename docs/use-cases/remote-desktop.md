<!-- roles: rdsh -->

# Shared Windows desktops: RDS

## What it shows

Several people work on one Windows server, each in their own session. It is the simplest way to publish an old application.

## Settings

```hcl
roles = { rdsh = 1, dc = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Session host | `rdsh-0` | opens many sessions, contrary to an ordinary server limited to two |
| Access | *Remote Desktop Users* | every user of the domain |
| Licence | none | Windows allows 120 days without a licence server |

## Open it

`rdsh-0` with a remote desktop client, from a member of the domain or from `mgmt-0`, as any user of the domain.

## Exercises

### 1. Three people at once

Create two users ([Active Directory](active-directory.md), exercise 2). Open one session for each. As administrator, *Task Manager, Users* shows who uses what.

### 2. Help somebody

```powershell
quser
mstsc /shadow:<session> /control
```

The user accepts, and both see the same screen.

### 3. Share fairly

Start a heavy load in one session. Windows shares the processor between sessions: the others stay usable. Show it in *Task Manager*.

### 4. Close properly

`logoff <session>` ends one session. `change logon /drain` refuses new ones before maintenance, `change logon /enable` opens again.

## Operate it

| What | Command |
|---|---|
| Sessions | `quser` |
| Service | `Get-Service TermService` |
| Install an application for everybody | `change user /install`, install, `change user /execute` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `rdsh` | windows | m7i.xlarge | 250 GB | - | dc, guacamole | `ansible/playbooks/rdsh.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The server is in application mode | `(Get-CimInstance -Namespace root/cimv2/TerminalServices Win32_TerminalServiceSetting).TerminalServerMode` is 1 | to verify |
| 2 | More than two sessions open | exercise 1 | to verify |
| 3 | An ordinary user can log in | exercise 1 | to verify |

## Limits

- No web portal, no gateway, no connection broker: one server, direct connections.
- After 120 days without licences, sessions are refused.
