<!-- roles:  -->

# Computing cluster on Dell machines

## What it shows

The same cluster on the customer's own machines: Dell PowerEdge servers, PowerScale storage over RDMA, and SONiC switches. The same Ansible code installs both. **It has never run on hardware**: the machines had not been delivered.

## Settings

```hcl
# nothing in demos/: "physical" is a reserved name
```

What describes the machines is in `ansible/inventory/physical/`: addresses, interfaces, output of `slurmd -C`. The values there are **examples**. Secrets go in `ansible/vault.yml`, copied from `ansible/vault.example.yml` and encrypted with `ansible-vault encrypt`.

## The pieces

| Piece | Where | Role |
|---|---|---|
| 8 PowerEdge servers and a login | racks | Slurm, MPI, containers, Nextflow, as on AWS |
| ConnectX-7 cards | each server | two fast networks, called rails |
| 4 PowerScale F710 | storage | `/shared` over NFS and RDMA |
| SONiC switches | front, back, management | VLANs, redundancy, RoCE |
| PXE server | `login` | installs Ubuntu over the network |
| iDRAC and PowerScale exporters | `login` | measures of the hardware in Grafana |

## Open it

```bash
uv run demo validate physical --vault-password-file <file>
uv run demo build physical --vault-password-file <file>
```

## Exercises

### 1. Check the description

`validate` refuses while a value is still `CHANGE_ME`, a network card address appears twice, or the management switch does not answer.

### 2. Install one machine

In the inventory, set `install: true` on one node only. `build` starts it from the network, once, and only if it is off **and** unreachable. **Set it back to `false` afterwards**, or it could be installed again. To install a running node again, also set `install: true`, then `--reinstall <node>`. `build` waits until the new system answers, up to an hour.

### 3. Look at the switches without touching them

As long as `sonic_mgmt_apply`, `sonic_front_apply` and `sonic_back_apply` are false, Ansible only shows what it would change. Read it with the network team, then enable one, starting with management. A copy of the configuration is written in `backup/` before each change.

### 4. Check the fast network

`validate.yml`, at the end of `build`, reads on each node the speed of the cards (32 GT/s, 16 lanes), the packet size (9000) and the state of the RDMA ports.

### 5. Do everything else

The exercises of the [computing cluster](hpc.md) are the same. Read the number of nodes with `sinfo -N -l`.

## Operate it

Nothing restarts by itself: machines only reboot with `hpc_allow_reboot: true`, one at a time.

After the first installation of the NVIDIA drivers a reboot is needed before `/shared` can be mounted. Without `hpc_allow_reboot`, `build` stops there and names the machines: reboot them, then build again.

| Alert | Meaning | What to do |
|---|---|---|
| `IdracSystemWarning`, `IdracSystemCritical` | a server reports a fault | open its iDRAC, read the hardware log |
| `ServerPoweredOff` | off for five minutes | start it from the iDRAC |
| `PowerScaleUnreachable` | the storage API does not answer | account, certificate, management network |
| `PowerScaleNodeDegraded` | a storage node is read-only, leaving, or lost a power supply | `isi status` |

Restart the exporters with `sudo systemctl restart idrac_exporter` and `pscale_exporter`.

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

| Role | Where | What it does |
|---|---|---|
| `pxe` | login | addresses, start files and automatic installation |
| `host_base` | everywhere | kernel settings, processor at full speed, kernel version held |
| `doca` | everywhere | NVIDIA drivers; checks the firmware, never changes it |
| `rails` | everywhere | addresses, packet size and tuning of the fast cards |
| `nfs_rdma` | everywhere | `/shared` from PowerScale |
| `slurm_node` | nodes | health checks before each job; a sick node leaves by itself |
| `onefs_check` | PowerScale | read-only checks through its API |
| `sonic_mgmt`, `sonic_front`, `sonic_back` | switches | network configuration |
| `idrac_exporter`, `pscale_exporter` | login | measures, with read-only accounts |
| `host_reboot` | everywhere | the only place where machines restart |

Remote access through Tailscale: put `vault_tailscale_authkey` in the vault. Empty, it is skipped.

## Points to verify

| # | Point | Check | Result |
|---|---|---|---|
| 1 | Cards run at full speed | `validate.yml` | to verify |
| 2 | Packets of 9000 bytes on the rails | `validate.yml` | to verify |
| 3 | RDMA ports are active | `validate.yml`, `rdma link` | to verify |
| 4 | `/shared` uses RDMA | `findmnt /shared` shows `proto=rdma` | to verify |
| 5 | RDMA is on at the storage | role `onefs_check` | to verify |
| 6 | The declared processors and memory are right | `slurmd -C` on a node | to verify, the values are examples |
| 7 | Reserved cores are respected | `scontrol show node c1` | to verify |
| 8 | Speed of each rail and of the storage | `ib_write_bw`, `fio` | to measure, no threshold written |
| 9 | Exporters reach the iDRACs and the storage | Prometheus, *Targets* | to verify |
| 10 | The dashboards of the hardware fill up | Grafana, folders *iDRAC* and *PowerScale* | to verify |
| 11 | Slurm, MPI, containers and Nextflow work | `bash /shared/validate.sh` | to verify |
| 12 | Tailscale installs on Ubuntu 26.04 | `tailscale status` | to verify |

## Limits

Known gaps with Dell's performance guide, left as they are until something can be measured:

- One mount of `/shared`, to one storage node, through one rail. The guide wants two.
- The quality of service of the switches is only partly written.
- The bandwidth tests of the guide are not automated.
- The check before each job does not read the network pause counters.
- Versions of the NVIDIA driver and of the BIOS are not held.
