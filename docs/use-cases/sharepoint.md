<!-- roles: sharepoint -->

# Document sharing: SharePoint

## What it shows

Sites, documents edited by several people, versions and search, on servers the customer owns. The Subscription Edition is the only one Microsoft still develops.

## Settings

```hcl
roles                  = { sharepoint = 1 }
installers             = { sharepoint = "SharePointSE.iso" }
sharepoint_product_key = "XXXXX-XXXXX-XXXXX-XXXXX-XXXXX" # a trial key works
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Farm on one server | `sharepoint-0` | pages, services and search |
| Databases `SP_*` | `sql-0` | content and configuration |
| Administration | port 2016 | a separate site |
| First site *demo* | `sharepoint-0` | a team site, created by the build |
| Traefik | `guacamole-0` | publishes it with a real certificate |

## Open it

The address *sharepoint* printed by `build`, as `EZLAB\Administrator`. Administration: `http://sharepoint-0.ez-lab.xyz:2016` on the server.

## Exercises

### 1. Work on a document together

In *Documents*, upload a file. Give a second user access (*Share*). Each opens it: SharePoint shows who is there.

### 2. Go back in time

Change the document twice, then *Version history*: read an old version, restore it.

### 3. Build a list

*New, List*, *Issue tracker*: columns, colours, a view by person. No code.

### 4. Create a site from the command line

On the server, as administrator:

```powershell
New-SPSite -Url http://sharepoint-0.ez-lab.xyz/sites/finance -OwnerAlias EZLAB\Administrator -Name Finance -Template STS#3
Get-SPSite
```

### 5. Delete and recover

Delete the document, then the recycle bin, then the second recycle bin that only the owner of the site sees.

## Operate it

| What | Command |
|---|---|
| Services | `Get-Service SPTimerV4, W3SVC` |
| Health | administration site, *Monitoring, Review problems and solutions* |
| Logs | `C:\Program Files\Common Files\microsoft shared\Web Server Extensions\16\LOGS` |
| Restart the pages | `iisreset` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `sharepoint` | windows | m7i.xlarge | 100 GB | - | dc, sql, guacamole | `ansible/playbooks/sharepoint.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The prerequisites install without the Internet links being refused | the output of the build | to verify |
| 2 | The farm exists | `Get-SPFarm` | to verify |
| 3 | The site answers inside and through its public name | both addresses | to verify |
| 4 | Links in the pages use the public name | follow one | to verify |
| 5 | SQL Server holds the databases | `SELECT name FROM sys.databases` on `sql-0` | to verify |

## Limits

- One server for everything, with one account: fine for a demo, never for a company.
- No Office in the browser: it needs another server.
