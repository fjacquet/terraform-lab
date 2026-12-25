<!-- roles: hpc-login, hpc-compute -->

# Computing cluster: Slurm and MPI

## What it shows

Several machines behave as one: people submit work, the cluster decides where it runs. The demo goes from the first command to a parallel program, and to containers.

## Settings

```hcl
roles = { hpc-compute = 5 } # the login node comes along; 20 nodes at most
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| `slurmctld` | `login` | the chief: receives the jobs, decides where they run, keeps the state |
| `slurmd` | every compute node | the worker: starts the tasks and answers to `slurmctld` |
| `munge` | every node | authentication: the same key everywhere proves who is speaking |
| NFS `/shared` | from `login` to the nodes | a common folder: a program or a result is visible everywhere |
| Partitions `debug` and `batch` | Slurm | two queues with the same nodes |
| Open MPI | every node | programs that run on several machines at once |
| Podman, Nextflow | nodes, `login` | containers without administrator rights, and pipelines |
| Prometheus, Grafana | `login` | measures and dashboards, behind Traefik |

The path of a job: `sbatch` or `srun` calls `slurmctld`, which chooses nodes; `slurmd` starts the tasks there; the output is written by the first node, in the folder of submission. Hence the rule of every exercise: **work in `/shared`**.

Every node has a public address and goes out directly: no NAT gateway to pay for. Only SSH from `allowed_ips` comes in; nodes talk freely to each other. Names are `login`, `c1`, `c2` and so on.

## Open it

```bash
ssh ubuntu@<login>      # printed by build
```

Grafana: the address printed by `build`, user `admin`, the demo password. Dashboard *HPC Cluster*. The numbers below describe five nodes of 4 cores.

## Exercises

### 1. See the cluster

```bash
sinfo                 # two partitions: debug (default, marked *) and batch
sinfo -N -l           # one line per node and per partition
scontrol show node c1 # CPUs=4, RealMemory=15564, State=IDLE
scontrol show config | grep -i -E 'ClusterName|SelectType|SlurmctldParameters'
```

The five nodes are in both partitions, so `sinfo -N` shows ten lines. `enable_configless` is what lets the nodes work without a configuration file.

### 2. Run commands with `srun`

```bash
srun hostname                           # one task, on a node Slurm chooses
srun -N5 hostname                       # one task per node: c1 to c5
srun -N5 --ntasks-per-node=2 hostname   # ten tasks
srun -w c3 hostname                     # a given node
srun --pty bash                         # a shell on a node; exit to leave
```

Watch `squeue` in a second terminal during `srun sleep 30`.

### 3. Submit a script with `sbatch`

```bash
cd /shared
cat > job.sh <<'JOB'
#!/bin/bash
#SBATCH --job-name=demo
#SBATCH --nodes=2
#SBATCH --ntasks-per-node=1
#SBATCH --output=demo-%j.out
srun hostname
JOB
sbatch job.sh      # Submitted batch job <id>
squeue
cat demo-<id>.out
```

Then try `-p batch`; `--time=00:01:00` with a longer `sleep`, the job is killed; `--array=1-5`, one job per value of `$SLURM_ARRAY_TASK_ID`; `--dependency=afterok:<id>`.

### 4. Manage the queue

```bash
squeue -u ubuntu
scontrol show job <id>
scancel <id>
sbatch --hold job.sh && scontrol release <id>
```

To see a job wait, submit `sbatch -N5 --ntasks-per-node=2 --wrap="sleep 120"` several times: once the CPUs are taken, the next ones stay `PD` with the reason `Resources`.

### 5. Lose a node

```bash
sudo scontrol update NodeName=c2 State=DRAIN Reason="test"
sinfo -R                                  # drained nodes and their reason
sudo scontrol update NodeName=c2 State=RESUME
```

For a real failure, on `c2`: `sudo systemctl stop slurmd`, then `sinfo` until it shows `down*`, then `start`. With `ReturnToService=2` the node comes back by itself. `RESUME` on a node already `idle` answers `Invalid node state specified`.

### 6. Run a parallel program

```bash
cd /shared
mpicc -o /shared/hello hello.c
sbatch --wait hello.sbatch
cat hello-<id>.out                       # ten lines: Hello from rank R of 10 on cN
```

Three ways to start it: `mpirun` inside `hello.sbatch`, which goes through Slurm; `srun --mpi=pmix -N5 --ntasks-per-node=2 /shared/hello`; and `/shared/run-hello.sh`, which needs no option because `MpiDefault=pmix`. There is no SSH between nodes, on purpose.

### 7. Run a pipeline with Nextflow

```bash
cd /shared/nextflow
nextflow run hello.nf                     # ten tasks, each prints its node
nextflow run hello-container.nf           # three tasks in an Ubuntu container
ls work/                                  # one folder per task
nextflow run hello.nf -resume             # only what changed
```

Each step becomes a Slurm job: watch `squeue`. If it complains about `tput: unknown terminal`, run `export TERM=xterm-256color`; only the display is concerned. For a realistic pipeline, see [genome sequencing](hpc-genomics.md).

### 8. Break it on purpose

- Stop `munge` **on the login**: every `srun` answers `Munge encode failed`, then the nodes become unavailable. `sudo systemctl restart munge` is enough.
- Stop `munge` **on a node**: only this node is affected.
- Edit `slurm.conf` on the login, then `sudo scontrol reconfigure`. Without `sudo`: `Invalid user id`.

### 9. Watch it work

In Grafana, *HPC Cluster*, during exercise 4: allocated CPUs, free nodes and waiting jobs move. Then drain a node and open the alerts of Prometheus, `ssh -L 9090:127.0.0.1:9090 ubuntu@<login>`, page *Alerts*: `SlurmNodeDownOrDrained` fires after five minutes.

## Operate it

Every day: the dashboard, the page *Alerts* of Prometheus, `sinfo` (a node `down` or `drain` needs somebody, `sinfo -R` says why), and the reports of Nextflow in `/shared/nextflow/reports/`. Nobody is notified: there is no Alertmanager.

| Piece | Where | Restart |
|---|---|---|
| Slurm controller | `login` | `sudo systemctl restart slurmctld` |
| Slurm on a node | node | `sudo systemctl restart slurmd`, then `sudo scontrol update nodename=<n> state=resume` |
| Authentication | everywhere | `sudo systemctl restart munge` |
| `/shared` | `login` | `sudo systemctl restart nfs-kernel-server` |
| Prometheus, Grafana | `login` | `sudo systemctl restart prometheus`, `grafana-server` |
| Measures of Slurm, of the nodes | `login`, everywhere | `sudo systemctl restart prometheus-slurm-exporter`, `node_exporter` |
| HTTPS | `login` | `sudo systemctl restart traefik` |

| Alert | Meaning | What to do |
|---|---|---|
| `InstanceDown` | something stopped answering for five minutes | `systemctl status` of the service |
| `NodeFilesystem...` | a disk fills up | `df -h`, clean `/shared` or the logs |
| `SlurmNodeDownOrDrained` | a node is out for five minutes | `sinfo -R`, repair, then `state=resume` |

Logs: `sudo journalctl -u slurmctld -e` on the login, `sudo journalctl -u slurmd -e` on a node, finished jobs in `/var/log/slurm/jobcomp.log`.

Everything at once: `bash /shared/validate.sh` on the login prints one `PASS` per check. `build` already runs it.

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `hpc-login` | ubuntu | m7a.xlarge | 100 GB | - | - | `ansible/hpc.yml` |
| `hpc-compute` | ubuntu | m7a.xlarge | 100 GB | - | hpc-login | `ansible/hpc.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

The order of `ansible/hpc.yml` matters:

1. **base**: accounts `munge` (1100) and `slurm` (1101) with the same numbers everywhere, before any package; `/etc/hosts`; time.
2. **munge**, before Slurm: the key is made once on the login, then copied.
3. **nfs**: server first, then the nodes.
4. **mpi**, before `slurmd`: it brings `libpmix`, which `slurmd` loads once when it starts.
5. **containers**, before Nextflow.
6. **slurm**: controller first; the nodes fetch their configuration from `login:6817`.
7. **nextflow**: Java 21, Nextflow pinned by checksum, examples in `/shared/nextflow`, the public training in `/shared/training`.
8. **monitoring**: `node_exporter` everywhere, Prometheus and Grafana on the login, listening on the login only; Traefik publishes Grafana.

Slurm: cluster `hpclab`, `CR_CPU`, memory declared at 95 % of what AWS announces, because `slurmd` detects less and would mark the node invalid. No `slurmdbd`, so `sacct` has no history.

Fast network (EFA): `efa_roles = ["hpc-compute"]` with `instance_types = { hpc-compute = "c5n.9xlarge" }`. One such node has 36 vCPUs: ask AWS for a larger quota first. Never run on a real cluster.

## Points to verify

Checked on AWS on 2026-10-25, **before** HPC joined this kit. The first build must confirm them again.

| # | Point | Check | Result in October |
|---|---|---|---|
| 1 | Names are set at boot | `hostname` on each node | OK |
| 2 | Memory detected and declared agree | `slurmd -C` on a node | OK: 15614 MB detected, 15564 declared |
| 3 | `mpirun` starts ten ranks on five nodes without SSH | `validate.sh` | OK, Open MPI 5.0.10 |
| 4 | `pmix` is available | `srun --mpi=list` | OK: `pmix_v5` |
| 5 | `/shared` is mounted as wanted | `findmnt /shared` on a node | OK: version 4.2, `nconnect=4` |
| 6 | Slurm sees every node | `sinfo -h -N -o %n \| sort -u \| wc -l` | OK: 5 |
| 7 | `srun` starts MPI programs without an option | `/shared/run-hello.sh` | OK |
| 8 | Containers run without administrator rights | `srun -N5 podman run --rm docker.io/library/alpine echo ok` | OK, Podman 5.7.0 |
| 9 | Nextflow starts ten jobs | `nextflow run hello.nf` | OK |
| 10 | A Nextflow task runs in a container | `nextflow run hello-container.nf` | OK; the image must contain `bash` |
| 11 | Every target of Prometheus answers | end of `build` | OK: 8 targets |
| 12 | Grafana answers over HTTPS | the address printed by `build` | OK, with a test certificate then; a real one now |
| 13 | The nodes have no web port open | `nc -vz -w 5 <node> 443` | OK |
| 14 | The alert on drained nodes fires | exercise 9 | OK, after five minutes |
| 15 | A second `build` changes almost nothing | the summary of Ansible | OK: 0 on the nodes, 2 on the login, from the Grafana role |

## Limits

- No accounting, quotas or priorities between teams: they need `slurmdbd` and a database.
- No web interface to submit jobs.
- Ordinary network and disks: AWS does not reproduce RDMA storage or fast switches. For that, see the [Dell cluster](hpc-physical.md).
- The dashboard *Slurm DashboardV2* has empty panels: per-job measures are not enabled.
- Six `m7a.xlarge` were about 1.67 dollars per hour in Frankfurt in October 2026, without disks and addresses. Check the price of your region.
