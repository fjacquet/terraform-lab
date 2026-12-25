<!-- roles: ipam -->

# Address management: IPAM

## What it shows

An inventory of addresses, ranges, name and DHCP servers of the company, without a spreadsheet. It is the feature many customers do not know they already own.

## Settings

```hcl
roles = { ipam = 1, dhcp = 1, dc = 2 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| IPAM | `ipam-0` | collects and shows |
| Internal database | `ipam-0` | keeps the inventory and its history |
| Policies `EZIPAM_*` | the domain | open the DNS, DHCP and domain servers to IPAM |

## Open it

*Server Manager, IPAM* on `ipam-0`, as `EZLAB\Administrator`.

## Exercises

### 1. Discover the servers

In the overview, *Start server discovery*, then *Select or add servers*. The controllers and `dhcp-0` appear. Set each to *Managed*.

On each of them: `gpupdate /force`. Then *Retrieve all server data*.

### 2. See the ranges

*IP address space, IP address ranges*: the `demo` range of the DHCP server, with its use.

### 3. Find a free address

Select the range, *Find and allocate available IP address*, and reserve it: IPAM can write the DHCP reservation and the DNS record at the same time.

### 4. Ask who had an address

*Event catalog, IP address tracking*: search by address, by computer or by user. This is the question security teams ask.

## Operate it

| What | Command |
|---|---|
| Configuration | `Get-IpamConfiguration` |
| Managed servers | `Get-IpamServerInventory` |
| Collection tasks | *Task Scheduler, Microsoft, Windows, IPAM* |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `ipam` | windows | t3.medium | 50 GB | - | dc, guacamole | `ansible/playbooks/ipam.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The configuration is *Automatic* | `Get-IpamConfiguration` | to verify |
| 2 | The policies exist | `Get-GPO -All` on `dc-0`, names starting with `EZIPAM` | to verify |
| 3 | Servers become *Unblocked* | exercise 1 | to verify |
| 4 | The range of DHCP is visible | exercise 2 | to verify |

## Limits

- Microsoft has announced that the internal database of Windows will leave a future version; a full SQL Server can replace it.
- The equipment of other vendors is not seen.
