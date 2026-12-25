<!-- roles: exchange -->

# Mail: Exchange Server

## What it shows

Mail, calendars and contacts on servers the customer owns, with the current version, the Subscription Edition. It is the comparison point for a move to Microsoft 365.

## Settings

```hcl
roles      = { exchange = 1 }
installers = { exchange = "ExchangeServerSE.iso" }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Mailbox server | `exchange-0` | everything: mail, databases, web pages |
| Organisation `EZLAB` | the domain | Exchange stores its configuration there |
| Traefik | `guacamole-0` | publishes the web pages with a real certificate |

## Open it

The address *exchange* printed by `build`, then `/owa` for mail and `/ecp` for administration, as `EZLAB\Administrator`. Commands: *Exchange Management Shell* on `exchange-0`.

## Exercises

### 1. Two mailboxes, one message

```powershell
$password = Read-Host -AsSecureString
New-Mailbox -Name 'Ada Martin' -UserPrincipalName ada@ez-lab.xyz -Password $password
New-Mailbox -Name 'Leo Favre' -UserPrincipalName leo@ez-lab.xyz -Password $password
```

Log in to `/owa` as each, and write to the other.

### 2. Follow a message

`Get-MessageTrackingLog -Sender ada@ez-lab.xyz | Select-Object Timestamp, EventId, Recipients`

### 3. Share a calendar

In `/owa`, as Ada, share the calendar with Leo, then invite him to a meeting.

### 4. Write a rule for the company

```powershell
New-TransportRule 'Legal notice' -ApplyHtmlDisclaimerText '<p>Demo message</p>' -ApplyHtmlDisclaimerLocation Append
```

Send again: the notice is there.

### 5. Find a deleted message

Delete a message, empty the bin, then *Recover items deleted from this folder*.

## Operate it

| What | Command |
|---|---|
| Services | `Test-ServiceHealth` |
| Queues | `Get-Queue` |
| Databases | `Get-MailboxDatabase -Status | Select-Object Name, Mounted, DatabaseSize` |
| Logs of the installation | `C:\ExchangeSetupLogs\ExchangeSetup.log` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `exchange` | windows | m7i.xlarge | 150 GB | - | dc, guacamole | `ansible/playbooks/exchange.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The schema and the domain are prepared | `Get-OrganizationConfig` | to verify |
| 2 | Every service runs | `Test-ServiceHealth` | to verify |
| 3 | The web page answers through its public name | `/owa` | to verify |
| 4 | A message goes from one mailbox to another | exercise 1 | to verify |
| 5 | The build continues if it stopped in the middle | run it again after an interruption | to verify |

## Limits

- No mail leaves the demo, and none enters: there is no public record for it.
- Outlook on a computer needs the public name in the addresses of the services, which the kit does not configure.
- Memory is below what Microsoft recommends: enough for a few mailboxes.
