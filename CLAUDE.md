# CLAUDE.md

Customer demo kit. Start with `README.md`; the why is in `docs/decisions.md`.

- `scripts/check.sh` must end with `all OK` before a change is done. It never contacts AWS.
- Never run `demo build`, `demo destroy` or `tofu apply` without the owner's go-ahead for that run: it costs money.
- KISS, DRY, functional Python, everything through `uv`. One mechanism: a new role is an entry in `catalogue.yaml` and a
  playbook, never a new OpenTofu module.
- Shared Ansible roles do the repetitive part: `win_features`, `win_data_disks`, `linux_data_disks`, `container_apps`,
  `installers`. `tests/test_roles.py` holds the rules every role and playbook follows.
- `demo build` runs each playbook on its own: a fact set in one is gone in the next.
- Check module names, package names and vendor syntax in current documentation before writing them.
- Do not touch `stash/` or `OLD/`.

## Traps

- OpenTofu has no recursion: `tf/catalogue.tf` follows `needs` in four passes. A longer chain fails `tests/test_catalogue.py`.
- An AWS interface accepts five firewall groups, and a server can reach exactly five.
- A server in a public subnet without `public_ip` has no way out: only private subnets use the NAT gateway.
- `ansible/inventory/aws/group_vars/` translates generic host variables into the names the HPC roles use. A variable set
  in `ansible/group_vars/all.yml` beats every inventory, the physical one included.
- Ansible on HPC nodes: never `become_user:` an unprivileged user, `remote_tmp` belongs to `ubuntu` and the module fails.
- `ansible/hpc.yml` play order is load-bearing: munge key, NFS server, Open MPI, then Slurm.
- A failed `srun` can leave nodes in `comp`: restart `slurmd`, then `scontrol update` the node `down` and `resume`.
- Open MPI 5 counts physical cores, not threads: use a type with real cores such as `m7a`.
