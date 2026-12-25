# Access and accounts

There is one password everywhere: `demo_password`. Its default is in `tf/variables.tf`; a settings file can change it.

## Accounts

| Where | User |
|---|---|
| Guacamole | `demo` |
| Windows servers | `ansible` or `Administrator` |
| Windows, as administrator of the domain | `EZLAB\Administrator` |
| Linux servers, through Guacamole | `demo` |
| Linux servers, with your SSH key | `admin` (Debian), `ec2-user` (Red Hat, FreeBSD), `ubuntu` (HPC) |
| SQL Server | `sa` |
| GLPI | `glpi` (administrator), `tech`, `normal`, `post-only` |
| Vault | no user: the demo password is the token |
| NetBackup | `demo` |
| Commvault | the account you chose in its package |
| Grafana (HPC) | `admin` |

`EZLAB` comes from `dns_suffix`: `ez-lab.xyz` becomes `EZLAB`.

## Getting in

`build` prints the addresses at the end. To see them again:

```bash
tofu -chdir=tf workspace select acme && tofu -chdir=tf output access
```

- **Web pages** open in your browser over HTTPS, from an address in `allowed_ips`.
- **Servers** open in [Guacamole](use-cases/guacamole.md): a desktop for Windows, a terminal for Linux.
- **From your own terminal**, a private Linux server is reached through the one of Guacamole:

```bash
ssh -J admin@<bastion_ip> admin@<private address>
```
