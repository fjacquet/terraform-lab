<!-- roles: dhcp -->

# Address distribution: DHCP

## What it shows

A DHCP server authorised in the domain, its ranges, options and reservations, and two servers that share the work. It shows the administration of the service, not the distribution itself.

## Settings

```hcl
roles = { dhcp = 2 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| DHCP service | `dhcp-0`, `dhcp-1` | answers on UDP 67 |
| Authorisation | the domain | an unauthorised Windows DHCP server does not start serving |
| Range `demo` | every DHCP server | 192.168.200.50 to 200, with name server and router |

## Open it

*Server Manager, Tools, DHCP* on `dhcp-0`, as `EZLAB\Administrator`.

## Exercises

### 1. Look at the range

```powershell
Get-DhcpServerInDC
Get-DhcpServerv4Scope
Get-DhcpServerv4OptionValue -ScopeId 192.168.200.0
```

### 2. Reserve an address

```powershell
Add-DhcpServerv4Reservation -ScopeId 192.168.200.0 -IPAddress 192.168.200.60 -ClientId 00-11-22-33-44-55 -Name printer
Get-DhcpServerv4Reservation -ScopeId 192.168.200.0
```

### 3. Change an option for everybody

`Set-DhcpServerv4OptionValue -ScopeId 192.168.200.0 -DnsServer 192.168.200.2`, then show that one setting reaches every future client.

### 4. Two servers for one range

Remove the range from `dhcp-1`, then create the relation from `dhcp-0`:

```powershell
Remove-DhcpServerv4Scope -ComputerName dhcp-1 -ScopeId 192.168.200.0 -Force
Add-DhcpServerv4Failover -Name pair -PartnerServer dhcp-1.ez-lab.xyz -ScopeId 192.168.200.0 -LoadBalancePercent 50 -SharedSecret demo
Get-DhcpServerv4Failover
```

## Operate it

| What | Command |
|---|---|
| Service | `Get-Service DHCPServer` |
| Use of the ranges | `Get-DhcpServerv4ScopeStatistics` |
| Daily log | `C:\Windows\System32\dhcp\DhcpSrvLog-*.log` |
| Copy of the configuration | `Export-DhcpServer -File C:\installers\dhcp.xml` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `dhcp` | windows | t3.medium | 50 GB | - | dc, guacamole | `ansible/playbooks/dhcp.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The server is authorised | `Get-DhcpServerInDC` | to verify |
| 2 | The range exists with its options | exercise 1 | to verify |
| 3 | The service runs after a restart | `Get-Service DHCPServer` | to verify |
| 4 | The pair is *Normal* | `Get-DhcpServerv4Failover` | to verify |

## Limits

- AWS answers DHCP on its own networks and does not carry these requests: no client will receive an address.
- The `demo` range is made up. It does not exist in the demo network.
