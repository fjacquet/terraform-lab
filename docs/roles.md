# Roles

Generated from `catalogue.yaml` by `uv run scripts/generate_docs.py`. Do not edit.

- **Comes with**: roles added automatically.
- **Status**: *ready* means the installation is written and passes the offline checks. No role was verified on AWS yet.

| Role | System | Type | Comes with | Status |
|---|---|---|---|---|
| `adfs` | windows | t3.medium | dc, guacamole | ready |
| `bsd` | freebsd | t3.micro | guacamole | ready |
| `da` | windows | t3.medium | dc, guacamole | ready, deprecated by Microsoft |
| `dc` | windows | t3.medium | guacamole | ready |
| `dhcp` | windows | t3.medium | dc, guacamole | ready |
| `exchange` | windows | m7i.xlarge | dc, guacamole | ready, needs a vendor file |
| `fs` | windows | t3.medium | dc, guacamole | ready |
| `glpi` | debian | t3.medium | guacamole | ready |
| `guacamole` | debian | t3.medium | - | ready |
| `hpc-compute` | ubuntu | m7a.xlarge | hpc-login | ready |
| `hpc-login` | ubuntu | m7a.xlarge | - | ready |
| `ipam` | windows | t3.medium | dc, guacamole | ready |
| `mgmt` | windows | t3.medium | guacamole | ready |
| `nbu` | rhel9 | m7i.xlarge | guacamole | ready, needs a vendor file |
| `nps` | windows | t3.medium | dc, guacamole | ready |
| `oracle` | rhel | m7i.xlarge | guacamole | ready |
| `pki-crl` | windows | t3.medium | pki-rca, guacamole | ready |
| `pki-ica` | windows | t3.medium | dc, pki-crl, guacamole, pki-rca | ready |
| `pki-ndes` | windows | t3.medium | dc, pki-ica, guacamole, pki-crl, pki-rca | ready |
| `pki-rca` | windows | t3.medium | guacamole | ready |
| `rdsh` | windows | m7i.xlarge | dc, guacamole | ready |
| `redis` | debian | t3.medium | guacamole | ready |
| `sharepoint` | windows | m7i.xlarge | dc, sql, guacamole | ready, needs a vendor file |
| `simpana` | windows | m7i.xlarge | guacamole | ready, needs a vendor file |
| `sofs` | windows | t3.medium | dc, guacamole | ready |
| `sql` | sql | m7i.large | dc, guacamole | ready |
| `vault` | debian | t3.medium | guacamole | ready |
| `wac` | windows | t3.medium | guacamole | ready |
| `wds` | windows | t3.medium | dc, guacamole | ready, deprecated by Microsoft |
| `wsus` | windows | m7i.xlarge | guacamole | ready, deprecated by Microsoft |
