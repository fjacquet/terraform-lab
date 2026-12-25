# Prepare a demo

One file per demo, `demos/<name>.tfvars`. It is ignored by git because it names a customer. Only write what differs from
the defaults. `tf/variables.tf` is the reference: it holds the exact rules of each setting.

## Settings

### Required

| Setting | Example | Meaning |
|---|---|---|
| `customer` | `"acme"` | Lower-case letters, digits and dashes. A label on everything that is created |
| `owner` | `"fjacquet"` | Who answers for this demo. A label |
| `expires` | `"2027-12-31"` | When it should be gone. A label: nothing happens on that day, `build` only warns afterwards |
| `allowed_ips` | `["203.0.113.4/32"]` | Who can reach the demo. IPv4 ranges, `/16` or smaller |

### What the demo contains

| Setting | Example | Meaning |
|---|---|---|
| `roles` | `{ sql = 1, dc = 2 }` | Role to number of servers. What a role needs comes along |
| `instance_types` | `{ sql = "m7i.xlarge" }` | Another size of server |
| `disk_sizes` | `{ nbu = { backups = 200, root = 120 } }` | Disk sizes in GB. `root` is the system disk |
| `images` | `{ glpi = "ubuntu" }` | Another system, among the keys of `versions.yaml` |
| `installers` | `{ exchange = "ExchangeSE.iso" }` | Vendor files, [see below](#products-that-need-a-vendor-file) |
| `sharepoint_product_key` | `"XXXXX-..."` | SharePoint does not install without one. A trial key works |
| `efa_roles` | `["hpc-compute"]` | Fast HPC network, with a matching `instance_types` |
| `create_buckets` | `true` | Three empty S3 buckets for the demo, removed with it |

### Access and names

| Setting | Default | Meaning |
|---|---|---|
| `demo_password` | in `tf/variables.tf` | The one password. 12 characters or more, three kinds among lower case, upper case, digits and others, without quotes, spaces, backticks, backslashes or `$ % # ;`. It cannot change once the demo is built |
| `ssh_public_key_path` | `~/.ssh/id_ed25519.pub` | Ed25519 or RSA key for the Linux servers |
| `dns_suffix` | `ez-lab.xyz` | Private DNS zone and Active Directory domain. The short name of the domain is its first part, cut at 15 characters |
| `public_dns_id` | none | Your own public Route 53 zone. Pages become `glpi.<demo>.<zone>` instead of `glpi.<ip>.sslip.io`. Its name can differ from `dns_suffix` |
| `letsencrypt_staging` | `false` | Test certificates, if Let's Encrypt refuses more real ones |
| `tailscale_authkey` | empty | HPC only: reach the login server through your Tailscale network |
| `aws_region`, `aws_profile` | `eu-west-1`, `default` | Where, and with which AWS access |
| `installers_bucket` | `installers-fja` | S3 bucket holding the vendor files |

## Examples

**Windows infrastructure.** Two domain controllers, a file server and SQL Server.

```hcl
roles = { dc = 2, fs = 1, sql = 1 }
```

**Certificates.** The enrolment server brings the whole chain: issuing authority, revocation list, root authority, domain.

```hcl
roles = { pki-ndes = 1 }
```

**HPC only.** Three compute nodes. The login node comes along; there is no Guacamole and no NAT gateway to pay for.

```hcl
roles = { hpc-compute = 3 }
```

**Linux applications.** `mgmt` gives a Windows desktop inside the demo, handy to browse from.

```hcl
roles = { glpi = 1, vault = 1, mgmt = 1 }
```

**Backup.** See [NetBackup](use-cases/netbackup.md) or [Commvault](use-cases/commvault.md) for the files to provide.

```hcl
roles      = { nbu = 1, sql = 1, redis = 1 }
installers = {
  nbu         = "NetBackup_11.1_LinuxR_x86_64.tar.gz"
  nbu-linux   = "NetBackup_11.1_CLIENTS2.tar.gz"
  nbu-windows = "NetBackup_11.1_Win.zip"
}
```

**A bigger and longer demo, in your own DNS zone.**

```hcl
roles          = { exchange = 1, sharepoint = 1 }
instance_types = { sharepoint = "m7i.2xlarge" }
disk_sizes     = { exchange = { root = 300 } }
public_dns_id  = "Z0123456789ABCDEFGHIJ"
installers     = { exchange = "ExchangeServerSE.iso", sharepoint = "SharePointSE.iso" }

sharepoint_product_key = "XXXXX-XXXXX-XXXXX-XXXXX-XXXXX"
```

## Products that need a vendor file

These vendors only give their software to customers. Upload the file to your bucket, then name it in `installers`:

```bash
aws s3 cp ExchangeServerSE.iso s3://installers-fja/
```

`build` checks that every file is there before creating anything. The servers download it with a link that your own AWS
access signs for one hour: they have no access to AWS themselves.

| `installers` key | File | Licence |
|---|---|---|
| `exchange` | ISO of Exchange Server Subscription Edition | Installs as a trial, without a key |
| `sharepoint` | ISO of SharePoint Server Subscription Edition | `sharepoint_product_key` |
| `nbu`, `nbu-linux`, `nbu-windows` | See [NetBackup](use-cases/netbackup.md) | Installs as an evaluation |
| `simpana`, `simpana-linux`, `simpana-windows` | See [Commvault](use-cases/commvault.md) | Inside the package |

Oracle, SQL Server, GLPI, Vault, Redis and Guacamole need nothing from you. The licence of SQL Server Standard is billed
by AWS with the server. Oracle is the free edition: 12 GB of data at most.

## Before an important demo

- **Quota.** AWS limits the vCPUs of an account per region. A default HPC node has 4 vCPUs, so five nodes and the login
  use 24. Check *Service Quotas, EC2, Running On-Demand Standard instances* in your region. An increase takes time.
- **Cost.** Servers, disks, public addresses and the NAT gateway are billed by the hour. `validate` lists them; the
  [AWS calculator](https://calculator.aws/) prices them.
- **Time.** Build the day before. Domain controllers restart several times, and Exchange, SharePoint and the backup
  servers are long installations.
- **Address.** If you present from another network, add its address to `allowed_ips` and run `build` again.
- **Rehearse.** Do the exercises of the [use cases](use-cases/README.md) you will show, on the demo you will show.

## A scenario that works for most customers

Thirty minutes, with `roles = { dc = 2, fs = 1, sql = 1, mgmt = 1 }`:

1. **Settings file.** Show it: this is the whole demo.
2. **[Guacamole](use-cases/guacamole.md).** One page, every server.
3. **[Active Directory](use-cases/active-directory.md).** The servers that joined by themselves. Create a user for the
   customer.
4. **[File server](use-cases/file-server.md).** Log in as that user: what they see, and what they do not.
5. **[SQL Server](use-cases/sql-server.md).** Query it from the management server, then be refused from elsewhere.
6. **Failure.** Stop a controller, and keep working.
7. **Change.** Add a role to the settings and run `validate`: the plan only shows the new servers.
8. **The end.** `destroy`, and nothing is left to pay.
