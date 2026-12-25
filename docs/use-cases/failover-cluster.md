<!-- roles: sofs -->

# Failover cluster

## What it shows

A share that stays open while one of its servers goes down, without any shared disk array. Storage Spaces Direct turns the local disks of the servers into one storage, and every file has a copy on several of them. The same technology is inside Azure Local and Windows clusters on Dell servers.

## Settings

```hcl
roles = { sofs = 3 }
```

Two or three servers: Microsoft allows no more in virtual machines.

## The pieces

| Piece | Where | Role |
|---|---|---|
| Nodes | `sofs-0`, `sofs-1`, `sofs-2` | members of the cluster, two disks of 100 GB each |
| Cluster `sofs` | the domain | one name that answers with the addresses of the nodes |
| Pool `sofs` | all the disks together | the common storage |
| Volume `files` | `C:\ClusterStorage\files` on every node | 50 GB, one copy per server |
| File server `files` | every node at once | the share `\\files.ez-lab.xyz\shared` |
| Witness | `\\dc-0\witness` | the vote that decides when the servers no longer see each other |

## Open it

- The share: `\\files.ez-lab.xyz\shared` from any server of the domain, for example `dc-0`.
- The cluster: *Failover Cluster Manager* on `sofs-0`, as `EZLAB\Administrator`.

## Exercises

### 1. Look at the storage

On `sofs-0`:

```powershell
Get-ClusterNode
Get-PhysicalDisk -CanPool $false | Sort-Object DeviceId | Format-Table FriendlyName, SerialNumber, Size, Usage
Get-VirtualDisk | Format-Table FriendlyName, ResiliencySettingName, NumberOfDataCopies, HealthStatus
```

Expected: three nodes *Up*, six disks of 100 GB, and the volume `files` *Mirror*, *Healthy*, with three data copies.

### 2. Lose a server while a file is written

On `dc-0`, write a line every second and leave it running:

```powershell
while ($true) { Get-Date -Format T | Add-Content \\files.ez-lab.xyz\shared\live.txt; Get-Content \\files.ez-lab.xyz\shared\live.txt -Tail 1; Start-Sleep 1 }
```

Stop `sofs-2` in the AWS console. Expected: the clock may pause, then goes on without an error. Note how long: it is the figure a customer asks for. On `sofs-0`, `Get-ClusterNode` shows `sofs-2` *Down* and `Get-VirtualDisk` shows *Warning*, *Degraded*: a copy is missing, no file is.

### 3. Watch it repair itself

Start `sofs-2` again, then on `sofs-0`:

```powershell
while (Get-StorageJob | Where-Object JobState -NE 'Completed') { Get-StorageJob | Format-Table Name, PercentComplete, BytesTotal; Start-Sleep 5 }
Get-VirtualDisk
```

Expected: a *Repair* job, then *Healthy*. Only what changed meanwhile is copied.

### 4. Take a server out for maintenance

```powershell
Suspend-ClusterNode sofs-1 -Drain
Get-ClusterNode
Resume-ClusterNode sofs-1 -Failback Immediate
```

Expected: `sofs-1` *Paused*, then *Up*, and the clock of exercise 2 never stops. Wait until `Get-StorageJob` is empty before the next server: this is how a cluster is updated during the day.

### 5. Understand the vote

```powershell
Get-ClusterQuorum
Get-ClusterNode | Select-Object Name, State, NodeWeight, DynamicWeight
```

Ask what happens with two servers that stop seeing each other. Neither has the majority, so the witness on `dc-0` gives its vote to one of them.

### 6. Ask Windows for its opinion

`Test-Cluster -Include 'Storage Spaces Direct', Inventory, Network, 'System Configuration'` writes a report. The warnings are the ones a customer would have to answer.

## Operate it

| What | Command |
|---|---|
| Service | `Get-Service ClusSvc` |
| Health of the storage | `Get-StorageSubSystem Clus* \| Get-StorageHealthReport` |
| What is wrong | `Get-StorageSubSystem Clus* \| Debug-StorageSubSystem` |
| Repairs in progress | `Get-StorageJob` |
| Events | `Get-ClusterLog -Destination C:\installers -TimeSpan 15` |
| Force the start after losing the majority | `Start-ClusterNode -FixQuorum` on one node |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `sofs` | windows | m7i.large | 50 GB | pool1 100 GB, pool2 100 GB | dc, guacamole | `ansible/playbooks/sofs.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | Every node is *Up* | `Get-ClusterNode` | to verify |
| 2 | Windows accepts the EBS disks in the pool | exercise 1 | to verify; AWS describes it with Windows Server 2022, the kit uses 2025 |
| 3 | The names `sofs` and `files` lead to the nodes | `Resolve-DnsName files.ez-lab.xyz` | to verify |
| 4 | The share survives the loss of a server | exercise 2 | to verify, note the length of the pause |
| 5 | The storage repairs itself | exercise 3 | to verify |
| 6 | The witness is used | `Get-ClusterQuorum` shows *File Share Witness* | to verify |

## Limits

- Going from two servers to three adds room, but the volume keeps its two copies. Build with three to show three copies.
- The copies travel over the ordinary network. On Dell servers they use RDMA, which is much faster: do not present speeds measured here.
- Every server is in the same AWS zone. AWS also describes [a cluster across three zones](https://aws.amazon.com/blogs/modernizing-with-aws/how-to-deploy-a-sql-server-failover-cluster-instance-across-three-availability-zones-using-storage-spaces-direct/).
- Do not start this cluster from snapshots of its disks: Microsoft does not support it.

The idea of this page comes from the [hands-on labs of Dell for Azure Local](https://github.com/DellGEOS/AzureLocalHOLs).
