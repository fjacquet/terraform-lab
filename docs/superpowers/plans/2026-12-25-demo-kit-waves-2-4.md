# Demo Kit: Waves 2 to 4

Continues `2026-12-25-demo-kit-foundation-wave1.md`; same spec, constraints and rules. No AWS deployment.

**Shared Ansible roles, so that each catalogue role stays short**

| Role | Does |
|---|---|
| `container_apps` | runs a list of containers as systemd services (Guacamole, GLPI, Vault, Redis) |
| `win_features` | installs Windows features and restarts if needed |
| `win_data_disks` | formats the extra disks, smallest first: D:, E: |
| `installers` | fetches a vendor installer from S3 |

**Rules added to `tests/test_roles.py`:** every PowerShell script parses with `pwsh`; scripts take values through
`parameters`, never through `{{ }}`.

| Wave | Roles | Done when |
|---|---|---|
| 2 | mgmt, wac, fs, sql, glpi, vault, redis, bsd | playbook exists, ends by checking its service, all checks green |
| 3 | pki-rca, pki-ica, pki-crl, pki-ndes, adfs, nps, dhcp, ipam, rdsh, wsus, wds, da, sofs | same |
| 4 | exchange, sharepoint, simpana, nbu, oracle | same; the installer's file name is a setting, checked before anything is created |

After each wave: old Ansible roles it replaces are deleted, `docs/roles.md` regenerated, `scripts/check.sh` green, commit.
