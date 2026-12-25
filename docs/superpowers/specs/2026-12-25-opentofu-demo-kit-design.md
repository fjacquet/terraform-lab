# terraform-lab: an OpenTofu demo kit

Status: approved by the owner on 2026-12-25.

Items marked **(call)** are choices made by the author of this document, not by the owner.

## Intent

terraform-lab is a component used to build customer demos. Everything must be adaptable per customer; only the hardest requirements are mandatory. The code must run on OpenTofu, in a modern layout, with current operating systems.

## Decided by the owner

- Make it 2027 ready: the demo is about 8 years old and has been asleep for a while.
- Upgrade the original logic, not only the versions. KISS and DRY: one mechanism, not two.
- Demos must be fluent: one known password, never a random one per demo.
- First choice was approach A (repair module by module). The owner then asked to upgrade the logic and rejected a mix of two mechanisms. Approach B, with HPC included, was approved on 2026-12-25.
- Upgrade every role, including the ones not used today.
- hpc-demo is merged into the logic of this project, with no exception: HPC servers are ordinary catalogue entries.
- Access is limited to the owner's IP addresses.
- Active Directory is deployed only when a chosen role needs it.
- Disk encryption is not a requirement: this is a demo.

## Goals

1. `tofu validate`, `tofu test` and `tofu plan` pass with AWS provider 6.
2. Every role that existed in the committed code creates real servers again. No placeholder IDs anywhere.
3. One settings file describes one customer demo.
4. An unselected role creates nothing, not even a firewall group.
5. One command builds a demo and one command destroys it completely.
6. 2027 ready: no selected product version leaves vendor support before the end of 2027, and the next long sleep is noticed early (see Staying current).

## Non-goals

- Production hardening, high availability, compliance.
- Rewriting the HPC Ansible code or running its physical Dell side, which has never run on hardware.
- Migrating existing deployed resources (see Constraints).

## Failure even if it "works"

- A demo that cannot be fully destroyed, or that destroys the public DNS zone.
- Management ports reachable from the whole internet.
- A plan that succeeds because a module returns fake values.

## Current state (measured 2026-12-25)

- Committed code: validates with OpenTofu on provider 3.x.
- With provider 6.x, validation reports one incompatibility in two places: `vpc = true` on `aws_eip` (`global/vpc`, `microsoft/mgmt`). It becomes `domain = "vpc"`. Plan-time differences are not measured yet.
- Uncommitted refactor: does not parse. With the syntax fixed in a scratch copy, about 10 further errors appear.
- Emptied modules, returning fake IDs only: `adfs`, `da`, `dhcp`, `mgmt`, `simpana`, `glpi`, `guacamole`.
- Converted modules that lost resources compared with the committed code:
  - No firewall group created by the module any more: `exchange`, `fs`, `nps`, `rdsh`, `sharepoint`, `sql`, `wac`, `wds`, `wsus`, `nbu`, `oracle`, `redis`, `vault`.
  - Data disks and attachments gone: `fs`, `wsus`, `oracle`, `nbu`.
- `adcs` is not converted. `workfolders` was already empty.
- The Debian 11 and FreeBSD 13.0 image lookups match nothing in eu-west-1, so Guacamole, the only role on by default, cannot deploy.
- The `rhel8` lookup selects a Windows Server 2019 image (affects `nbu` and `oracle`).
- RDP, SSH and WinRM accept connections from `0.0.0.0/0`.

## Constraints

- The committed code (`7884692`) is the reference for what each role must create: ports, disks, DNS records, tags.
- The public DNS zone is never created or destroyed by this project. It is referenced by ID, as decided in 2021.
- No local state file was found. Check the AWS account for leftover lab resources before the first apply.
- Each real deployment costs money and needs the owner's go-ahead.

- hpc-demo works today: deployed and validated on AWS in October 2026, 13 of 13 OpenTofu tests pass. The merge must not lose that.
- hpc-demo's documentation records a 32 vCPU account quota in eu-central-1. The default HPC cluster uses 24. Check the quota in the demo's region before combining HPC with other roles.

## Approaches considered

- **A. Repair module by module.** Least redesign, but keeps about 26 near-copies (`dhcp` and `nps` differ by a few lines).
- **B. One role catalogue (chosen).** One shared mechanism, each role described as data. On the AWS side every role is servers, firewall rules, DNS names and sometimes disks or a public IP; Exchange and SharePoint are no different from DHCP. Their complexity is in Ansible.
- **Mix of A and B.** Rejected by the owner: two mechanisms.
- **C. One project per demo.** Shared fixes must be repeated.

## Design

### Settings file (call)

One file per demo in `demos/<name>.tfvars`. Only differences from the defaults are written.

```hcl
customer    = "acme"
owner       = "fjacquet"
expires     = "2027-01-31"
allowed_ips = ["203.0.113.4/32"]

roles = {
  guacamole = 1
  sql       = 1
  hpc-compute = 3 # brings hpc-login automatically
}

instance_types = {
  sql = "m7i.xlarge"
}
```

- `roles` replaces `aws_number` and is merged over a default of zero for every role. An unknown role name is an error. Entries without a module (`etcd`, `workers`, `longhorn`, `rancher`, `opscenter`, `symv`) are dropped.
- `instance_types` and the existing disk sizes are merged over defaults in the same way.
- `allowed_ips` has no default. `0.0.0.0/0` is refused.
- `expires` is a tag only. Nothing is destroyed automatically.
- Real settings files are git-ignored because they name customers. `demos/example.tfvars` is committed.

### Mandatory core

Network, access limited to `allowed_ips`, tags for owner, customer and expiry, complete destroy. Everything else is optional.

- Remove `prevent_destroy` from the VPC.
- The new S3 module stays, off by default (call).
- Encryption stays on where the code already sets it, but nothing depends on it (call).

### One catalogue, one mechanism

Every role is one entry in a single file. The refactor's `modules/ec2-instance` and `modules/security-group` do the work for all of them.

```hcl
dhcp = {
  image  = "windows"
  subnet = "back"
  needs  = ["dc"]
  order  = 30
  ports  = [{ port = 67, protocol = "udp", from = "vpc" }]
}
simpana = {
  image = "windows"
  disks = { data = 500 }
  order = 40
}
hpc-login = {
  image     = "ubuntu"
  subnet    = "hpc"
  public_ip = true
  order     = 50
}
hpc-compute = {
  image  = "ubuntu"
  subnet = "hpc"
  names  = "c"
  needs  = ["hpc-login"]
  order  = 50
}
```

- Optional fields: size, disks, public IP, server names, extra DNS names, ports, needs, order, EFA networking. Nothing is added to this list unless an existing role or hpc-demo needs it.
- `adcs` becomes four entries: `pki-rca`, `pki-ica`, `pki-crl`, `pki-ndes`.
- The `microsoft/` and `unix/` folders disappear, with `modules/dependency-breaker` and all placeholders. `workfolders` never contained code and is dropped (call).
- Ports, disks, DNS names and tags are carried over from the committed code, role by role.

### Firewall groups without circular links

All firewall groups of the selected roles are created first and empty. Rules are added afterwards and refer to groups by name. No role depends on another, so the fake values are no longer needed. Backup client rules exist only when a backup role is selected, which removes the 18 hardwired Simpana links.

### HPC in the catalogue

- Two entries, `hpc-login` and `hpc-compute`, created by the same modules as every other role. There is no HPC module and no `hpc` settings block. Compute count, size and disk use the same settings as any role.
- hpc-demo's repository is imported with its history. Its Ansible roles, playbooks and tests join the shared folders (no role name clashes with the lab). `hpc/tf` is not kept: its content becomes the two entries.
- Servers keep the names Slurm expects: `login`, `c1`, `c2` and so on.
- Traffic is open between HPC servers, expressed as ordinary rules between the two roles. Port 80 on the login stays open to everyone for certificate renewal, as the owner decided in ADR 0012, as an ordinary rule of that entry.
- EFA is an optional field. It has never run on a real cluster, and that does not change here.
- The physical Dell platform uses the same playbooks with its own server list, as today. It creates nothing on AWS.
- hpc-demo's 13 OpenTofu tests are rewritten for the catalogue, keeping what each one protects. Its Python tests must stay green.
- The original repository stays untouched until the merged HPC demo has passed on AWS, then the owner archives it. Until that run, the merged version does not count as validated.

### One server list for Ansible (call)

OpenTofu writes the Ansible inventory for all roles, as hpc-demo does today, with one group per role. It replaces the lab's tag-based AWS lookup, so playbooks target `sql` instead of `tag_type_sql`. There is one Ansible configuration and one list of pinned collections.

### Network created on demand

The VPC and internet gateway always exist. Private subnets and the NAT gateway exist only when a selected role uses them, so an HPC-only demo does not pay for NAT.

### Active Directory on demand

This is not a special case: `needs` brings in any missing role, one server of it, for Active Directory and for the HPC login alike.

Starting list (call), to be confirmed against each role's playbook during its upgrade: `adfs`, `da`, `dhcp`, `exchange`, `fs`, `ipam`, `nps`, `pki-ica`, `pki-ndes`, `rdsh`, `sharepoint`, `sofs`, `sql`, `wds`.

### OpenTofu and AWS access

- `required_version` and provider versions are declared once at the root and as minimums in modules. AWS provider `~> 6.0`. The lock file is committed.
- `access_key` and `secret_key` variables are removed. Credentials come from an AWS profile.
- One OpenTofu workspace per demo, local state (call). The current `assume_role` block tied to workspaces is removed.
- Account-wide names (IAM, key pair) include the demo name, so two demos can coexist.

### Images

Verified in eu-west-1 on 2026-12-25.

| Today | Target |
|---|---|
| Windows Server 2016, 2019, 2022 | Windows Server 2025 |
| SQL Server 2017, 2019 | SQL Server 2025 on Windows Server 2025 |
| Debian 11 | Debian 13 |
| `rhel8` (actually Windows) | RHEL 10 |
| Amazon Linux 2 | Amazon Linux 2023 |
| FreeBSD 13.0 | FreeBSD 15.2 |

Rule: if a product's vendor does not support the target, use the newest version the vendor supports and record why next to the image. Check Exchange, SharePoint, Simpana, NetBackup and Oracle first. Images can be overridden in the settings file.

### Passwords and Windows start-up

- One demo password, `demo_password`, defined in one place with a known default and used by every server. A settings file can override it. It is replaced everywhere it is hardcoded today (`user_data/config-win.ps1`, two inventory files).
- It is public in git, which is acceptable only because access is limited to `allowed_ips`. It must not be used anywhere else.
- The Windows boot script is rewritten. Today it downloads `ConfigureRemotingForAnsible.ps1` from an address that returns 404, and reads instance metadata without the token that `http_tokens = "required"` demands. The new script sets up remote management with built-in commands and receives the server name from OpenTofu.

### Staying current (call)

- All image names and product versions live in one file, each with its end-of-support date and the source of that date.
- An offline test fails when a listed date is less than 6 months away.
- `demo build` stops before creating anything if an image lookup finds nothing. This is what silently broke Debian and FreeBSD.
- A monthly GitHub run repeats the offline checks, and Dependabot proposes provider and Python updates.

### Ansible

- Playbooks run in the catalogue's `order`: domain controller, domain members, then applications. Today they are launched in parallel.
- Every installation is unattended. `win_sql` currently stops to ask for credentials.
- Roles that do nothing or too little (`win_mgmt` is empty) are completed, or marked incomplete in the role list.
- Each role is upgraded together with its catalogue entry: current OS, supported product version, lint clean.
- `requirements.yml` and `requirements.txt` list only what is used, with pinned versions. Python runs through `uv`, as in hpc-demo.
- Technologies Microsoft has deprecated (DirectAccess, WSUS, parts of WDS, legacy LAPS) are still upgraded, because the owner asked for every role, and labelled as deprecated in the README (call). Replacing them with successors would be separate work. LAPS moves to the version built into Windows.
- `geerlingguy.certbot` is removed from `requirements.yml`: no playbook or role uses it.

### Commands (call)

hpc-demo's tested Python command is extended to the whole kit, instead of writing a Makefile as the June design planned:

```text
uv run demo validate acme
uv run demo build acme
uv run demo destroy acme
```

It selects the workspace, runs `tofu`, waits for servers to answer, then runs the playbooks of the selected roles. The readiness check and verification playbook from the June design (`2026-06-20-automation-testing-design.md`) are kept. Its Makefile and `rtk` commands are dropped.

### Checks

- Offline, on every change: format, validate, `tofu test` with a simulated AWS, `ansible-lint`, security scan, secret scan.
- `tofu test` covers: empty role list creates no servers; each role alone plans correctly; a role needing a domain brings one controller; `0.0.0.0/0` is refused; no output contains `placeholder`.
- GitHub workflows run the same checks with pinned actions. They never deploy.
- hpc-demo's `scripts/check.sh` becomes the single check script for the whole repository, and is what the GitHub workflow runs.
- `tofu test` also covers HPC alone (no NAT gateway, no Windows servers) and HPC combined with other roles.

### Documentation

The README and `docs/MODULE_DEVELOPMENT.md` are outdated or describe the abandoned layout. They are replaced by four short pages: quick start, preparing a customer demo, role list generated from the catalogue, reasons behind key decisions. Vendor documentation is checked for each role during its upgrade.

## Order of work

1. Save the uncommitted work as is on a branch. Nothing is lost if a later step goes wrong.
2. Foundation: provider 6, catalogue, firewall groups, Windows start-up, settings file, import of hpc-demo, tests, commands.
3. Wave 1: `hpc-login`, `hpc-compute`, `guacamole`, `dc`. HPC goes first: its Ansible side is known to work, so a failure points at the new core.
4. Wave 2: `mgmt`, `wac`, `fs`, `sql`, `glpi`, `vault`, `redis`, `bsd`.
5. Wave 3: `adcs`, `adfs`, `nps`, `dhcp`, `ipam`, `rdsh`, `wsus`, `wds`, `da`, `sofs`.
6. Wave 4: `exchange`, `sharepoint`, `simpana`, `nbu`, `oracle`. Needs installers and licences from the owner.
7. Cleanup: the `fix_*.sh`, `standardize_*.sh`, `backup_modules.sh`, `restore_modules.sh`, `comprehensive_fix.sh` and `disable_modules_for_validation.sh` scripts, `module_template/`, README.

Each wave ends with the offline checks green. Real builds on AWS are deferred by the owner (2026-12-25, AWS saturated); a role stays marked "not verified on AWS" until its build, verification and destroy have run.

## Also to check

- Three possible secrets in git history: two in `roles/win_chocolatey_server/tests/files/custom_web.config`, one in `post_setup/Install-guacamole.old`. If real, revoke them.

## Left to the builder

File layout, variable names not shown above, test organisation, order of roles inside a wave. Do not touch `stash/` or `old/`, nor the original hpc-demo repository.
