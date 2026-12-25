# Troubleshooting

First rule: **run `build` again**. It continues where it stopped, and many failures are only a server that was not ready.

## Before anything is created

| Message | Meaning | What to do |
|---|---|---|
| `no demo called ...` | no such file in `demos/` | check the spelling; the message lists what exists |
| `your public address is ..., but allowed_ips only has ...` | your address changed, or a VPN is on | update `allowed_ips` |
| `your public address could not be checked` | only a warning | check your connection |
| `this demo expired on ...` | only a warning | change `expires`, or destroy the demo |
| `Unknown role: ...` | a typing error in `roles` | see [roles](roles.md) |
| `hpc-login does nothing alone` | the login was asked for without compute nodes | ask for `hpc-compute` |
| `Set installers for: ...` | a product needs a vendor file | see [vendor files](prepare-a-demo.md#products-that-need-a-vendor-file) |
| `Not Found` or `404` with `HeadObject` | the file is not in the bucket | check its name and `installers_bucket` |
| `not installed: ...` | `tofu`, `ssh` or `aws` is missing | `brew install opentofu awscli` |

## While AWS creates the servers

| Message | Meaning | What to do |
|---|---|---|
| `VcpuLimitExceeded` | the quota of the account is reached | fewer or smaller servers, or ask AWS for more |
| `AddressLimitExceeded` | five fixed public addresses per region by default | destroy an old demo, or ask AWS for more |
| `InsufficientInstanceCapacity` | AWS has no such server left there | try later, another `instance_types`, or another region |
| `Unsupported` with an instance type | this type does not exist in zone `a` of the region | another `instance_types` |
| `Your query returned no results` for an image | the vendor removed or renamed it | update its name in `versions.yaml` |
| `ExpiredToken`, `no valid credential sources` | your AWS session ended | log in again |

## While the servers are installed

Ansible prints the server and the step that failed. In the kit, every playbook ends by asking its service whether it
works, so a failure is usually near the end of the last lines.

**Every server is unreachable.** Your address probably changed during the build. Run it again: it checks.

**One Windows server is unreachable.** Its start script may have failed. In the AWS console, *Actions, Monitor and
troubleshoot, Get instance screenshot*. The log is on the server, in `C:\ProgramData\Amazon\EC2Launch\log\agent.log`.

**`cannot open a tunnel through admin@...`** The server of Guacamole does not answer. Look at it in the AWS console.

**`demo_password changed`.** Windows servers get their password at their first start only. Put the first one back, or destroy
the demo and build it again.

**A single role fails again and again.** Run only its playbook, with details:

```bash
cd ansible
uv run ansible-playbook -i inventory/aws/acme.yml playbooks/redis.yml -v
```

For a private Windows server, first open the way in, in another terminal. The address is `bastion_ip` in
`tofu -chdir=tf output`:

```bash
ssh -N -D 1234 admin@<bastion_ip>
```

## Web pages and certificates

**The browser times out.** Your address is not in `allowed_ips`.

**The certificate is not valid.** Let's Encrypt has not delivered it yet, or refused. On the server of the page
(`guacamole-0`, or `login` for HPC):

```bash
sudo journalctl -u traefik -e
```

- `rateLimited`: too many certificates. Set `letsencrypt_staging = true`, build again, and accept the warning of the
  browser. Remove it a week later.
- `Timeout during connect`: port 80 is not reachable from the Internet. The firewall opens it; look for a network rule of
  your AWS account.

**The page answers `Bad Gateway`.** Traefik works, the application behind it does not. Open its server in Guacamole. For
an application in a container:

```bash
sudo systemctl status glpi          # or vault, redis, guacamole, guacd
sudo journalctl -u glpi -e
```

## Active Directory

**A server cannot join.** It must use the first domain controller for names: `ipconfig /all` should show the address of
`dc-0`. Then `Test-NetConnection dc-0.ez-lab.xyz -Port 389`.

**A name does not resolve.** Servers in the domain ask `dc-0`, the others ask AWS. Names of new Linux servers reach
Active Directory when `dc.yml` runs, so at the next `build`.

## Backup clients

See [NetBackup](use-cases/netbackup.md) and [Commvault](use-cases/commvault.md). For a NetBackup certificate, on the client:

| System | Command |
|---|---|
| Linux | `sudo /usr/openv/netbackup/bin/nbcertcmd -getCertificate` |
| Windows | `"C:\Program Files\Cohesity NetBackup\NetBackup\bin\nbcertcmd" -getCertificate` |

On the server, `sudo /usr/openv/netbackup/bin/admincmd/bptestbpcd -client redis-0.ez-lab.xyz -verbose` shows where the
connection stops.

## Destroying

**`destroy` fails halfway.** Run it again. AWS sometimes needs a few minutes to release network interfaces.

**The settings file is gone.** Write it again with the same name and the four required settings, then destroy: OpenTofu
remembers what it created, in `tf/terraform.tfstate.d/<name>/`. **Never delete that folder while a demo exists.**

**Is anything left?** Everything carries the label `Demo`:

```bash
aws resourcegroupstaggingapi get-resources --tag-filters Key=Demo,Values=acme
```

Servers terminated less than an hour ago can still be listed.

## Not proven yet

No role has been installed on a real server by this version. The offline checks cannot see these points, the most
uncertain first:

1. **NetBackup**: the login that creates the token, the installation script on Debian, and its web page on port 443.
2. **Commvault**: the silent installation of the agent on Linux, and the names of the services.
3. **DirectAccess**, with one network card behind the address translation of AWS.
4. **The `sofs` cluster**: whether Windows Server 2025 takes the disks of AWS in its storage pool, and its names, which answer
   with the addresses of the nodes.
5. **SharePoint and Exchange**, long installations with many prerequisites.
6. **Windows Admin Center**: the port used by the current package.
7. **WSUS**: the exact names of the products to synchronise.

Each [use case](use-cases/README.md) has its own list, *Points to verify*. Write the result there.
