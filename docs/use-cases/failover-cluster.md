<!-- roles: sofs -->

# Failover cluster

## What it shows

Several servers answer as one, and the group survives the loss of a member. It is the base of highly available Windows services.

## Settings

```hcl
roles = { sofs = 3 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Nodes | `sofs-0`, `sofs-1`, ... | members of the cluster |
| Cluster `sofs` | the domain | one name that answers with the addresses of the nodes |
| Local disk | `D:` on each node | not shared: AWS gives each disk to one server |

## Open it

*Failover Cluster Manager* on `sofs-0`, as `EZLAB\Administrator`.

## Exercises

### 1. Look at the members

```powershell
Get-Cluster
Get-ClusterNode
Get-ClusterGroup
```

### 2. Lose a node

On `sofs-0`, watch: `while ($true) { Get-ClusterNode; Start-Sleep 2; '--' }`. Stop `sofs-2` in the AWS console: its state becomes *Down*, the cluster keeps working. Start it: it comes back by itself.

### 3. Take a node out for maintenance

```powershell
Suspend-ClusterNode sofs-1 -Drain
Get-ClusterNode
Resume-ClusterNode sofs-1 -Failback Immediate
```

### 4. Understand the vote

`Get-ClusterQuorum`, then `Get-ClusterNode | Select-Object Name, State, NodeWeight, DynamicWeight`. Ask what happens with two nodes when they stop seeing each other: neither side has the majority, which is why a witness exists.

### 5. Ask Windows for its opinion

`Test-Cluster -Include Inventory, Network, 'System Configuration'` writes a report. The warnings are the ones a customer would have to answer.

## Operate it

| What | Command |
|---|---|
| Service | `Get-Service ClusSvc` |
| Events | `Get-ClusterLog -Destination C:\installers -TimeSpan 15` |
| Force the start after losing the majority | `Start-ClusterNode -FixQuorum` on one node |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `sofs` | windows | t3.medium | 50 GB | cache 100 GB | dc, guacamole | `ansible/playbooks/sofs.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | Every node is *Up* | `Get-ClusterNode` | to verify |
| 2 | The name `sofs` resolves to the nodes | `Resolve-DnsName sofs.ez-lab.xyz` | to verify |
| 3 | The cluster survives a node | exercise 2 | to verify |
| 4 | A node returns after a restart | `Restart-Computer`, then `Get-ClusterNode` | to verify |

## Limits

- No shared storage, so no Storage Spaces Direct and no scale-out file share.
- Ask for three nodes: with two and no witness, losing one can stop the cluster.
