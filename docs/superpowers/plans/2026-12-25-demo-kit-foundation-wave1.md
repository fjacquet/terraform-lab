# Demo Kit: Foundation and Wave 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One command builds and destroys a customer demo described in one file, with HPC, Guacamole and Active Directory working on AWS.

**Architecture:** `catalogue.yaml` describes every role as data. OpenTofu (`tf/`) reads it, adds what the chosen roles need, and creates servers, firewall groups and DNS with one mechanism, then writes the Ansible inventory. The Python command `demo` runs OpenTofu, then the playbooks of the chosen roles in catalogue order.

**Tech Stack:** OpenTofu, AWS provider 6, Ansible, Python 3.14 with uv, pytest, `tofu test` with a mocked provider.

**Spec:** `docs/superpowers/specs/2026-12-25-opentofu-demo-kit-design.md`

**Scope:** spec "Order of work" steps 1 to 3, plus the cleanup of files this plan replaces. The catalogue contains all roles, so waves 2 to 4 are Ansible work only; each wave gets its own plan. Until then a role without an upgraded playbook is refused by `demo`.

## Global Constraints

- OpenTofu only, `required_version >= 1.10`; AWS provider `~> 6.0`; lock file committed.
- Committed code `7884692` is the reference for ports, disks, DNS names. Read it with `git show 7884692:<path>`.
- The public DNS zone is never created or destroyed; it is referenced by ID.
- `allowed_ips` has no default and refuses `0.0.0.0/0`. The only port open to everyone is 80 on `hpc-login`.
- One password, `demo_password`, for every server. Never random.
- No output, local or resource contains `placeholder`.
- An unselected role creates nothing.
- No product version leaves vendor support before 2027-12-31.
- No AWS deployment and no AWS call: Task 12 is deferred. The offline checks (mocked AWS, lint, pytest) still run; they do not use AWS.
- Do not modify `/Users/fjacquet/Projects/hpc-demo`, `stash/` or `old/`. Do not push.
- Verify vendor syntax, module names and image tags in current documentation before writing them (owner's rule).
- Prefix shell commands with `rtk` where the hook does not.
- Owner's coding rule: uv for everything Python, KISS, DRY, functional style. Python is pure functions over frozen dataclasses: one function turns a demo into the list of steps, one thin function runs them. No classes with behaviour, no mutated state, no global state.

## Decisions made here

- The catalogue is YAML, not HCL, so that OpenTofu, the command and the documentation generator read the same file.
- One availability zone, IPv4 only, gp3 disks everywhere. Committed `::/0` ingress rules are dropped; ingress from `0.0.0.0/0` becomes `me`.
- The refactor's `modules/ec2-instance` is kept and extended. `modules/security-group` is dropped: it ignores its `security_groups` argument, and a group is one resource.
- Servers in private subnets are reached through Guacamole's server, so private roles need `guacamole`.
- Guacamole runs as containers with a connection file generated from the inventory. The old installer relied on a shortened third-party URL and MySQL.
- Vault's committed port (6379) is a copy of Redis; it becomes 8200.
- `demo <verb> physical` is the reserved name for the Dell platform.

## Review Focus

1. The owner's IP changed since the settings file was written: `demo build` says so before creating anything, instead of hanging on SSH. (Task 8)
2. A misspelled demo name on `destroy`: refused, no empty workspace created, nothing reported as destroyed. (Task 8)
3. A newer vendor image appears between two builds: existing servers are not replaced. (Task 6)
4. More servers requested than the catalogue has names for: refused with the limit in the message. (Task 4)
5. AWS reuses an IP after destroy and build: no SSH host-key error. (Task 8)

## File Structure

```text
catalogue.yaml            every role, shared firewall sets
versions.yaml             images and products, end-of-support dates, sources
demos/example.tfvars      committed example; other demos are git-ignored
tf/versions.tf            OpenTofu, providers, default tags
tf/variables.tf           everything a settings file can contain
tf/catalogue.tf           reads the YAML, resolves needs, normalises fields
tf/network.tf             VPC, subnets on demand, NAT on demand
tf/firewall.tf            groups, then rules by name
tf/servers.tf             image lookups, one module call for all roles
tf/dns.tf  iam.tf  s3.tf  inventory.tf  outputs.tf
tf/modules/ec2-instance/  servers, disks, public IPs, EFA
tf/templates/             windows.ps1.tftpl, linux.yaml.tftpl
tf/tests/*.tftest.hcl     offline tests
src/demo/                 the command (from hpc-demo's src/hpc)
ansible/                  one configuration, all roles and playbooks
scripts/check.sh          every offline check
docs/                     quickstart, prepare-a-demo, roles (generated), decisions, hpc/
```

---

### Task 1: Save the refactor and open the working branch

**Files:** none changed; branches only.

- [ ] **Step 1: Check for secrets before committing the unfinished work**

Run: `gitleaks dir . --no-banner --redact`
Expected: only the three findings already listed in the spec. Anything else: stop and ask the owner.

- [ ] **Step 2: Commit the unfinished work on its own branch**

```bash
git switch -c wip/2025-refactor
git add -A -- . ':!stash' ':!.gemini_security' ':!.rtk' ':!.serena' ':!docs/superpowers'
git commit -m "wip: save the unfinished 2025 module refactor as is"
```

- [ ] **Step 3: Start the working branch from the committed code**

```bash
git switch -c feat/demo-kit 7884692
git add docs/superpowers
git commit -m "docs: demo kit design and plan"
```

- [ ] **Step 4: Verify**

Run: `git diff --stat 7884692 wip/2025-refactor | tail -1` and `git status --short`
Expected: about 90 or more files saved on the first branch; the second shows at most `stash` and the three tool folders.

### Task 2: Import hpc-demo and share one layout

**Files:**
- Import from `../hpc-demo`: `ansible/`, `tf/`, `src/`, `tests/`, `scripts/`, `mpi/`, `docs/` (to `docs/hpc/`), `pyproject.toml`, `uv.lock`, `.python-version`, `.shellcheckrc`, `.trivyignore`, `.gitleaks.toml`, `.yamllint`
- Move: `roles/*` to `ansible/roles/`, `playbooks/` to `ansible/playbooks/legacy/`
- Rename: `ansible/site.yml` to `ansible/hpc.yml`
- Delete: root `ansible.cfg`, `requirements.txt`, `requirements.yml`, `collections/`
- Modify: `ansible/.ansible-lint`, `ansible/ansible.cfg`, `.gitignore`, tests that name `site.yml`

**Interfaces:**
- Produces: `ansible/hpc.yml`, the imported Python tests, `scripts/check.sh` green.

- [ ] **Step 1: Import with history, then move files**

```bash
git subtree add --prefix=import-hpc ../hpc-demo main
```

Then `git mv` each item to its place above. Keep hpc-demo's version of any configuration file that exists on both sides. Merge the two `.gitignore` files. hpc-demo's `README.md` and `CLAUDE.md` go to `docs/hpc/`. `import-hpc/` must be gone at the end.

- [ ] **Step 2: Exclude lab roles that are not upgraded yet**

In `ansible/.ansible-lint` and `.yamllint`, exclude `playbooks/legacy/` and each imported lab role by name. A role leaves the list when it is upgraded. Set `roles_path = ./roles` in `ansible/ansible.cfg`.

- [ ] **Step 3: Verify nothing was lost**

Run: `uv sync && uv run pytest -q && tofu -chdir=tf init -backend=false && tofu -chdir=tf test && (cd ansible && uv run ansible-lint)`
Expected: all Python tests pass, `13 passed, 0 failed`, lint clean.
Run: `git log --oneline --follow ansible/roles/slurm/tasks/main.yml | wc -l`
Expected: more than 1. If `--follow` stops at the import, `git log <import merge>^2 -- ansible/roles/slurm` must show the history.

- [ ] **Step 4: Commit** `feat: import hpc-demo and share one Ansible layout`

### Task 3: Versions with end-of-support dates

**Files:**
- Create: `versions.yaml`, `tests/test_versions.py`

**Interfaces:**
- Produces: `versions.yaml` with `images.<key>: {owner, name, user, os, eol, source}` and `products.<key>: {version, eol, checked, source}`. Image keys: `windows`, `sql`, `debian`, `ubuntu`, `rhel`, `freebsd`. `os` is `windows` or `linux`.

- [ ] **Step 1: Write the failing tests**

```python
VERSIONS = yaml.safe_load((ROOT / "versions.yaml").read_text())
ENTRIES = {**VERSIONS["images"], **VERSIONS["products"]}

@pytest.mark.parametrize("name", ENTRIES)
def test_supported_through_2027_and_not_about_to_expire(name):
    entry = ENTRIES[name]
    assert entry["source"].startswith("https://")
    if entry.get("eol") is None:
        # No published end date: someone must have looked within a year.
        assert date.today() - entry["checked"] < timedelta(days=365)
        return
    assert entry["eol"] > date(2027, 12, 31)
    assert entry["eol"] - date.today() > timedelta(days=182)

def test_image_keys():
    assert set(VERSIONS["images"]) == {"windows", "sql", "debian", "ubuntu", "rhel", "freebsd"}
```

- [ ] **Step 2: Run** `uv run pytest tests/test_versions.py -q`. Expected: FAIL, file not found.

- [ ] **Step 3: Write `versions.yaml`**

Open each source and correct the date if the page differs.

| key | owner | name | user | eol | source |
|---|---|---|---|---|---|
| windows | 801119661308 | `Windows_Server-2025-English-Full-Base-*` | ansible | 2034-11-14 | learn.microsoft.com lifecycle, Windows Server 2025 |
| sql | 801119661308 | `Windows_Server-2025-English-Full-SQL_2025_Standard-*` | ansible | 2034-11-14 | same page; Windows ends before SQL Server 2025 |
| debian | 136693071363 | `debian-13-amd64-*` | admin | 2030-06-30 | wiki.debian.org/LTS |
| ubuntu | 099720109477 | `ubuntu/images/hvm-ssd-gp3/ubuntu-resolute-26.04-amd64-server-*` | ubuntu | 2031-04-30 | ubuntu.com/about/release-cycle |
| rhel | 309956199498 | `RHEL-10*_HVM-*-x86_64-*` | ec2-user | 2035-05-31 | access.redhat.com/support/policy/updates/errata |
| freebsd | 782442783595 | `FreeBSD 15.2-RELEASE-amd64 cloud-init ZFS` | freebsd | 2029-12-31 | freebsd.org/security (15 branch) |

`products` starts with `guacamole` alone. Use the newest stable Guacamole release, `eol: null`, `checked` today, source `https://guacamole.apache.org/releases/`.

- [ ] **Step 4: Run** the test. Expected: PASS.

- [ ] **Step 5: Commit** `feat: images and product versions with support dates`

### Task 4: The catalogue and the selection of roles

**Files:**
- Create: `catalogue.yaml`, `tf/catalogue.tf`, `tf/tests/selection.tftest.hcl`, `tests/test_catalogue.py`, `tests/fixtures/id.pub`, `demos/example.tfvars`
- Replace: `tf/variables.tf`, `tf/versions.tf`
- Delete: `tf/hpc.tftest.hcl`, `tf/instances.tf`, `tf/network.tf`, `tf/security.tf`, `tf/outputs.tf`, `tf/inventory.tpl` (their behaviour returns in Tasks 5 to 7; read them there with `git show`)

**Interfaces:**
- Produces, in `tf/catalogue.tf`:
  - `local.catalogue`: role name to object with every field below, defaults filled in.
  - `local.roles`: map of selected role to server count, needs included.
  - `local.domain_roles`: selected roles that are `dc` or need `dc`, directly or not.
  - `local.name`: `terraform.workspace`, prefix of every AWS name.
  - `local.shared`: the `shared_firewalls` map.
- Catalogue fields and defaults: `image` (required), `subnet` (`back`), `size` (`t3.medium`), `root_gb` (50), `disks` (`{}`), `public_ip` (false), `names` (null, meaning `<role>-<index>` from 0), `aliases` (`[]`), `group` (role with `-` replaced by `_`), `needs` (`[]`), `order` (required), `playbook` (`playbooks/<role>.yml`), `ports` (`{}`).
- `ports` maps a source to a list. Sources: `me` (allowed IPs), `vpc` (10.0.0.0/16), `world`, any role, any shared set. Items: `tcp/443`, `udp/137-138`, `icmp`, `all`.

- [ ] **Step 1: Write `tf/variables.tf`**

| variable | type | default | rule |
|---|---|---|---|
| customer | string | none | `^[a-z0-9-]{1,20}$` |
| owner | string | none | |
| expires | string | none | `YYYY-MM-DD` |
| allowed_ips | list(string) | none | not empty; IPv4 CIDR; prefix 16 or longer |
| roles | map(number) | `{}` | names exist in the catalogue; whole numbers, 0 or more; at most `length(names)` when `names` is set, limit in the message |
| instance_types | map(string) | `{}` | names exist in the catalogue |
| disk_sizes | map(map(number)) | `{}` | role, then disk name or `root`; 8 to 16384 |
| images | map(string) | `{}` | role to image key in `versions.yaml` |
| efa_roles | set(string) | `[]` | that role's type is `c5n.9xlarge`, `c5n.18xlarge` or `m5zn.12xlarge` |
| demo_password | string | the value in `git show 7884692:user_data/config-win.ps1` | 12 or more characters; no `'`, `"`, `$`, backtick or space |
| ssh_public_key_path | string | `~/.ssh/id_ed25519.pub` | |
| aws_region | string | `eu-west-1` | |
| aws_profile | string | `default` | |
| dns_suffix | string | `ez-lab.xyz` | |
| public_dns_id | string | `""` | empty means no public DNS names |
| create_buckets | bool | false | |

`tf/versions.tf`: hpc-demo's file with `required_version = ">= 1.10"` and default tags `Project = "terraform-lab"`, `Customer`, `Owner`, `Expires`, `Demo = terraform.workspace`.

- [ ] **Step 2: Write `catalogue.yaml`**

```yaml
shared_firewalls:
  linux:   {me: [tcp/22], guacamole: [tcp/22], vpc: [tcp/9090]}
  windows: {me: [tcp/22, tcp/3389, tcp/5986], guacamole: [tcp/22, tcp/3389, tcp/5986]}
  domain:
    domain: [icmp, tcp/53, udp/53, tcp/88, udp/88, udp/123, tcp/135, udp/137-138, tcp/139, tcp/389, udp/389,
             tcp/445, udp/445, tcp/464, udp/464, tcp/636, udp/636, udp/749, tcp/3268-3269, tcp/5985-5986, tcp/49152-65535]
    vpc: [tcp/62354]
  simpana-client: {vpc: [udp/137], simpana: [tcp/8400-8403]}
  nbu-client: {nbu: [all]}

roles:
  guacamole: {image: debian, subnet: mgmt, public_ip: true, root_gb: 80, aliases: [bastion], order: 10, ports: {me: [tcp/8080]}}
  dc:        {image: windows, needs: [guacamole], order: 20}

  dhcp:      {image: windows, needs: [dc], order: 30, ports: {dhcp: [udp/67, udp/2535, tcp/647]}}
  fs:        {image: windows, needs: [dc], order: 30, disks: {data: 100}}
  sofs:      {image: windows, needs: [dc], order: 30, disks: {cache: 100}, ports: {sofs: [all]}}
  ipam:      {image: windows, needs: [dc], order: 30, ports: {ipam: [tcp/80, tcp/443, udp/3702]}}
  nps:       {image: windows, needs: [dc], order: 30, ports: {nps: [udp/1645-1646, udp/1812-1813]}}
  mgmt:      {image: windows, needs: [guacamole], order: 30, subnet: mgmt, public_ip: true}
  wac:       {image: windows, needs: [guacamole], order: 30, ports: {vpc: [tcp/80, tcp/443, tcp/6516]}}
  wds:       {image: windows, needs: [dc], order: 30, root_gb: 250, ports: {vpc: [tcp/80, tcp/443, tcp/8530-8531]}}
  wsus:      {image: windows, needs: [guacamole], order: 30, size: m7i.xlarge, root_gb: 100, disks: {data: 500}, ports: {vpc: [tcp/80, tcp/443, tcp/8530-8531]}}
  da:        {image: windows, needs: [dc], order: 30, subnet: mgmt, ports: {vpc: [all]}}
  pki-rca:   {image: windows, needs: [guacamole], order: 31, ports: {pki-rca: [all]}}
  pki-ica:   {image: windows, needs: [dc, pki-rca], order: 32, ports: {pki-ica: [all]}}
  pki-crl:   {image: windows, needs: [guacamole], order: 32, aliases: [pki], ports: {pki-crl: [all]}}
  pki-ndes:  {image: windows, needs: [dc, pki-ica], order: 33, ports: {pki-ndes: [all]}}

  adfs:       {image: windows, needs: [dc], order: 40, subnet: web, ports: {vpc: [tcp/443]}}
  rdsh:       {image: windows, needs: [dc], order: 40, size: m7i.xlarge, root_gb: 250, ports: {domain: [tcp/80, tcp/443], rdsh: [all]}}
  sql:        {image: sql, needs: [dc], order: 40, size: m7i.large, root_gb: 80, ports: {vpc: [tcp/1433, tcp/5022]}}
  sharepoint: {image: windows, needs: [dc, sql], order: 41, subnet: web, size: m7i.xlarge, ports: {vpc: [tcp/80, tcp/443]}}
  exchange:
    {image: windows, needs: [dc], order: 41, size: m7i.large, root_gb: 100,
     ports: {vpc: [tcp/25, tcp/53, udp/53, udp/88, tcp/102, tcp/110, tcp/119, udp/123, tcp/135, udp/137-138, tcp/139, tcp/143, tcp/379, tcp/389,
                   udp/389, tcp/445, udp/445, tcp/465, tcp/522, tcp/563, tcp/636, tcp/691, tcp/993, tcp/995, tcp/3268-3269, tcp/5722, tcp/49152-65535]}}

  glpi:   {image: debian, needs: [guacamole], order: 40, root_gb: 80, ports: {vpc: [tcp/80, tcp/443]}}
  redis:  {image: debian, needs: [guacamole], order: 40, root_gb: 80, ports: {vpc: [tcp/6379]}}
  vault:  {image: debian, needs: [guacamole], order: 40, root_gb: 80, ports: {vpc: [tcp/8200]}}
  bsd:    {image: freebsd, needs: [guacamole], order: 40, size: t3.micro}
  oracle: {image: rhel, needs: [guacamole], order: 40, size: m7i.xlarge, root_gb: 80, disks: {u01: 100}, ports: {vpc: [tcp/1521, tcp/5500]}}
  simpana: {image: windows, needs: [guacamole], order: 45, subnet: backup, size: m7i.xlarge, root_gb: 80, disks: {data: 100, library: 500}, ports: {vpc: [tcp/3389, udp/137], simpana-client: [tcp/8400-8403]}}
  nbu:     {image: rhel, needs: [guacamole], order: 45, subnet: backup, size: m7i.xlarge, root_gb: 80, disks: {openv: 50, backups: 500}, ports: {vpc: [all]}}

  hpc-login:
    {image: ubuntu, subnet: hpc, public_ip: true, size: m7a.xlarge, root_gb: 100, names: [login], group: login, order: 50, playbook: hpc.yml,
     ports: {world: [tcp/80], me: [tcp/443], hpc-login: [all], hpc-compute: [all]}}
  hpc-compute:
    {image: ubuntu, subnet: hpc, public_ip: true, size: m7a.xlarge, root_gb: 100, needs: [hpc-login], group: compute, order: 50, playbook: hpc.yml,
     names: [c1, c2, c3, c4, c5, c6, c7, c8, c9, c10, c11, c12, c13, c14, c15, c16, c17, c18, c19, c20],
     ports: {hpc-login: [all], hpc-compute: [all]}}
```

- [ ] **Step 3: Write the failing tests**

`tests/test_catalogue.py`, over every role: `image` is a key of `versions.yaml`; each `needs` entry and each port source exists; `order` is greater than or equal to the order of every role it needs; port items match `^(icmp|all|(tcp|udp)/\d+(-\d+)?)$`; every hostname is 15 characters or fewer (Windows limit); the longest `needs` chain is 4 steps or fewer; only `hpc-login` uses `world`, and only for `tcp/80`.

`tf/tests/selection.tftest.hcl`, with `mock_provider "aws" {}`, `command = plan`, file-level variables `customer = "acme"`, `owner = "test"`, `expires = "2027-12-31"`, `allowed_ips = ["203.0.113.7/32"]`, `ssh_public_key_path = "../tests/fixtures/id.pub"`:

| run | variables | assertion |
|---|---|---|
| nothing_selected | `roles = {}` | `length(local.roles) == 0` |
| zero_is_not_selected | `{sql = 0}` | `length(local.roles) == 0` |
| sql_brings_the_domain | `{sql = 1}` | `local.roles == {sql=1, dc=1, guacamole=1}` |
| requested_count_wins | `{sql = 1, dc = 2}` | `local.roles.dc == 2` |
| deep_chain | `{pki-ndes = 1}` | keys are pki-ndes, pki-ica, pki-rca, dc, guacamole |
| compute_brings_login | `{hpc-compute = 3}` | `local.roles == {hpc-compute=3, hpc-login=1}` |
| unknown_role | `{sqll = 1}` | `expect_failures = [var.roles]` |
| too_many_compute | `{hpc-compute = 21}` | `expect_failures = [var.roles]` |
| two_logins | `{hpc-login = 2}` | `expect_failures = [var.roles]` |
| open_to_the_world | `allowed_ips = ["0.0.0.0/0"]` | `expect_failures = [var.allowed_ips]` |
| slash_8, ipv6, garbage, empty list | as named | `expect_failures = [var.allowed_ips]` |
| slash_16 | `["198.51.0.0/16"]` | plans |
| tiny_disk | `disk_sizes = {hpc-login = {root = 4}}` | `expect_failures = [var.disk_sizes]` |
| gpu_efa | `efa_roles = ["hpc-compute"]`, type `p5.48xlarge` | `expect_failures = [var.efa_roles]` |

- [ ] **Step 4: Run** `uv run pytest tests/test_catalogue.py -q` and `tofu -chdir=tf test`. Expected: FAIL.

- [ ] **Step 5: Write `tf/catalogue.tf`**

`yamldecode(file("${path.module}/../catalogue.yaml"))`, defaults filled with `try()`. OpenTofu has no recursion, so expand `needs` in a fixed number of passes:

```hcl
wanted = [for r, n in var.roles : r if n > 0]
pass1  = distinct(concat(local.wanted, flatten([for r in local.wanted : local.catalogue[r].needs])))
# pass2 to pass4: the same expression applied to the previous pass
roles  = { for r in local.pass4 : r => max(1, lookup(var.roles, r, 0)) }
```

- [ ] **Step 6: Run** both. Expected: PASS. Write `demos/example.tfvars` with the example from the spec, and git-ignore `demos/*` except that file.

- [ ] **Step 7: Commit** `feat: role catalogue and selection`

### Task 5: Network and firewall

**Files:**
- Create: `tf/network.tf`, `tf/firewall.tf`, `tf/tests/network.tftest.hcl`, `tf/tests/firewall.tftest.hcl`

**Interfaces:**
- Consumes: `local.catalogue`, `local.roles`, `local.domain_roles`, `local.shared`, `local.name`.
- Produces: `aws_vpc.main`, `aws_subnet.this[<subnet>]`, `aws_security_group.this[<role or shared set>]`, `local.server_groups[<role>]` (list of keys into `aws_security_group.this`).

- [ ] **Step 1: Write the failing tests**

`network.tftest.hcl`:

| run | roles | assertion |
|---|---|---|
| empty | `{}` | no subnet, no NAT gateway, one VPC |
| hpc_only | `{hpc-compute = 3}` | subnets are exactly `hpc` = 10.0.0.0/24; `length(aws_nat_gateway.this) == 0` |
| sql | `{sql = 1}` | subnets are `back` (10.0.51.0/24) and `mgmt` (10.0.11.0/24); one NAT gateway, placed in `mgmt` |
| both | `{sql = 1, hpc-compute = 1}` | subnets `back`, `mgmt`, `hpc` |

`firewall.tftest.hcl`:

| run | roles | assertion |
|---|---|---|
| only_selected | `{hpc-compute = 1}` | group keys are `hpc-login`, `hpc-compute`, `linux` |
| no_backup_groups | `{sql = 1}` | no key contains `simpana` or `nbu` |
| backup_clients | `{sql = 1, simpana = 1}` | every value of `local.server_groups` contains `simpana-client` |
| at_most_five | every role = 1 | each list in `local.server_groups` has 5 entries or fewer (AWS limit) |
| world_is_port_80 | every role = 1 | rules with `cidr_ipv4 == "0.0.0.0/0"` are exactly one, from port 80 to 80 |
| me | `{guacamole = 1}`, two allowed IPs | port 22 and port 8080 each have one rule per IP |
| unselected_source | `{hpc-login = 1}` | no rule refers to `guacamole`, and the plan succeeds |
| domain_members | `{sql = 1, wac = 1}` | `sql` and `dc` have `domain`; `wac` and `guacamole` do not |

- [ ] **Step 2: Run** `tofu -chdir=tf test`. Expected: FAIL.

- [ ] **Step 3: Implement the network**

VPC 10.0.0.0/16 without `prevent_destroy`, internet gateway, zone `<region>a`. Third octets: `hpc` 0, `web` 1, `mgmt` 11, `backup` 41, `back` 51. Public: `hpc`, `mgmt`. Subnets exist only for selected roles, plus `mgmt` when a private one exists. One NAT gateway and one S3 gateway endpoint exist only with a private subnet.

- [ ] **Step 4: Implement the firewall**

Groups first with `name_prefix = "${local.name}-<key>-"` and open egress, then `aws_vpc_security_group_ingress_rule` with `for_each` keyed `"<group>|<source>|<port>|<cidr>"`. Skip a rule whose source role or set is not in use. `server_groups` is the role itself, `windows` or `linux` by image, `domain` for `local.domain_roles`, and each backup client set when its backup role is selected.

- [ ] **Step 5: Run** the tests. Expected: PASS.

- [ ] **Step 6: Commit** `feat: network on demand and firewall rules by name`

### Task 6: Servers, disks, DNS

**Files:**
- Create: `tf/modules/ec2-instance/{main,variables,outputs}.tf` (start from `git show wip/2025-refactor:modules/ec2-instance/...`), `tf/servers.tf`, `tf/dns.tf`, `tf/iam.tf`, `tf/s3.tf`, `tf/templates/windows.ps1.tftpl`, `tf/templates/linux.yaml.tftpl`, `tf/tests/servers.tftest.hcl`
- Delete: root `*.tf`, `global/`, `microsoft/`, `unix/`, `policy_json/` except the S3 and assume-role policies (move to `tf/policies/`), `user_data/config-{linux.sh,win.ps1,sosh.ps1}`

**Interfaces:**
- Consumes: Tasks 4 and 5.
- Produces: `module.servers[<role>].servers`, a list of `{name, private_ip, public_ip, instance_type}`, `public_ip` null when there is none.

- [ ] **Step 1: Write the failing tests** (`servers.tftest.hcl`)

| run | assertion |
|---|---|
| each_role_alone: one run per catalogue role | plans; server count equals the sum of `local.roles` |
| empty | no servers |
| names | `{hpc-compute = 2, dhcp = 1}` gives `login`, `c1`, `c2`, `dhcp-0`, `dc-0`, `guacamole-0` |
| disks | `nbu` has volumes 50 and 500; with `disk_sizes = {nbu = {backups = 200}}` it has 50 and 200 |
| size_override | `instance_types = {sql = "m7i.xlarge"}` changes only `sql` |
| hardening | every instance: `http_tokens == "required"`, encrypted root |
| public_ips | `sql` has none; `guacamole`, `hpc-login` and `mgmt` have an Elastic IP; compute gets an automatic public IP |
| efa | the assertions of `efa_on` and `efa_type_without_efa_is_refused` in `git show HEAD~2:tf/hpc.tftest.hcl`, for `efa_roles = ["hpc-compute"]` (find the commit with `git log -- tf/hpc.tftest.hcl`) |
| public_dns_off | `public_dns_id = ""`: no public record |
| public_dns_on | records `guacamole-0.acme.ez-lab.xyz` and `bastion.acme.ez-lab.xyz`; no public zone resource |
| new_image_keeps_servers | first run `apply`; second run `plan` with the image lookup overridden to another ID: the instance keeps its first `ami` |
| windows_boot | rendered script contains `dc-0` and the password, and neither `169.254.169.254` nor `http` downloads |

- [ ] **Step 2: Run.** Expected: FAIL.

- [ ] **Step 3: Extend the module**

Inputs: `role`, `names`, `ami`, `instance_type`, `root_gb`, `disks`, `public_ip`, `elastic_ip`, `efa`, `subnet_id`, `security_group_ids`, `instance_profile`, `key_name`, `user_data` (list, one per server), `tags`. `for_each` by server name, so removing one server does not renumber others. `lifecycle { ignore_changes = [ami, user_data] }`. Tags `Name = "<workspace>-<name>"`, `Role`. EFA resources and the `efa_supported` postcondition come from hpc-demo's `instances.tf`.

- [ ] **Step 4: Write the boot templates**

`linux.yaml.tftpl`: `#cloud-config` with `hostname: ${name}`. `windows.ps1.tftpl`:

```powershell
<powershell>
$ErrorActionPreference = 'Stop'
$password = ConvertTo-SecureString '${password}' -AsPlainText -Force
New-LocalUser -Name ansible -Password $password -PasswordNeverExpires
Add-LocalGroupMember -Group Administrators -Member ansible
Set-LocalUser -Name Administrator -Password $password
Enable-PSRemoting -Force -SkipNetworkProfileCheck
$cert = New-SelfSignedCertificate -DnsName '${name}' -CertStoreLocation Cert:\LocalMachine\My
New-Item -Path WSMan:\localhost\Listener -Transport HTTPS -Address * -CertificateThumbPrint $cert.Thumbprint -Force
New-NetFirewallRule -DisplayName 'WinRM HTTPS' -Direction Inbound -Protocol TCP -LocalPort 5986 -Action Allow
Rename-Computer -NewName '${name}' -Force -Restart
</powershell>
```

- [ ] **Step 5: Write DNS, IAM and S3**

Private zone `dns_suffix` with `force_destroy = true`, created only when a role has a private subnet; one A record per server and per alias. Public records only with `public_dns_id`. One instance role per demo with the committed S3 policy only; the secrets and EC2 policies are not needed any more. `s3.tf` holds the refactor's three buckets, behind `create_buckets`, with `force_destroy = true`.

- [ ] **Step 6: Run** `tofu -chdir=tf fmt -check -recursive && tofu -chdir=tf validate && tofu -chdir=tf test`. Expected: PASS.
Run: `rg -i placeholder tf catalogue.yaml`. Expected: no result.

- [ ] **Step 7: Commit** `feat: create every role from the catalogue`

### Task 7: One inventory for Ansible

**Files:**
- Create: `tf/inventory.tf`, `tf/outputs.tf`, `tf/tests/inventory.tftest.hcl`, `ansible/inventory/aws/group_vars/{all,linux,windows}.yml`
- Modify: `ansible/preflight.yml`, `ansible/monitoring.yml`, `tests/test_preflight.py`, `tests/test_site_hosts.py`, `.gitignore`

**Interfaces:**
- Consumes: `module.servers`.
- Produces:
  - `local_file.inventory`, a YAML inventory at `ansible/inventory/aws/<workspace>.yml`: one group per catalogue `group`, plus parents `linux`, `windows`, `domain`. Host variables: `ansible_host`, `ansible_user`, `private_ip`, `subnet_cidr`, `vcpus`, `threads`, `memory_mb`, `efa`. Global variables: `platform: aws`, `demo_name`, `demo_password`, `dns_suffix`, `bastion_ip`.
  - Outputs: `playbooks` (list, ordered by `order`, no duplicates), `bastion_ip` (string or null), `needs_tunnel` (true when a Windows server has no public IP), `access` (map of label to URL).

- [ ] **Step 1: Write the failing tests** (decode the file with `yamldecode(local_file.inventory.content)`)

- `{hpc-compute = 2}`: groups `login` with `login`, `compute` with `c1`, `c2`; mocked type of 4 vCPU and 16384 MiB appears as `vcpus` 4 and `memory_mb` 16384; `playbooks == ["hpc.yml"]`; `bastion_ip == null`; `needs_tunnel == false`.
- `{sql = 1}`: `playbooks == ["playbooks/guacamole.yml", "playbooks/dc.yml", "playbooks/sql.yml"]`; `needs_tunnel == true`; `domain` contains `dc-0` and `sql-0`, not `guacamole-0`; `ansible_host` of `sql-0` is its private IP.
- `access` contains `http://<guacamole public IP>:8080/guacamole/` when Guacamole is selected, and the login's `https://<ip-dashed>.sslip.io` when HPC is.

- [ ] **Step 2: Run.** Expected: FAIL.

- [ ] **Step 3: Implement**, building the inventory with `yamlencode`. Instance shapes come from `data.aws_ec2_instance_type`, one per type in use.

- [ ] **Step 4: Write the group variables**

- `all.yml`, translating generic values to the names the HPC roles use: `cluster_cidr: "{{ subnet_cidr }}"`; `slurm_cpus`, `slurm_threads_per_core`, `slurm_real_memory` (95 % of `memory_mb`, rounded down) and `aws_efa`, each read from the first host of `compute`; `traefik_domain` from the login's `ansible_host`.
- `linux.yml`: `ansible_ssh_common_args` with `StrictHostKeyChecking=accept-new`, `UserKnownHostsFile={{ playbook_dir }}/../.known_hosts-{{ demo_name }}` (adjusted for playbooks at the `ansible/` root so both resolve to `ansible/.known_hosts-<demo>`), and a `ProxyCommand` through `bastion_ip` when `ansible_host == private_ip`.
- `windows.yml`: `psrp`, port 5986, `negotiate`, certificate check `ignore`, password `demo_password`, proxy `socks5h://localhost:1234` only when `ansible_host == private_ip`.

Physical inventory files stay unchanged.

- [ ] **Step 5: Adapt the HPC tests** that read `tf/inventory.tpl` or `inventory.ini` to a rendered sample in the new format. Each keeps its assertions.

- [ ] **Step 6: Run** `tofu -chdir=tf test && uv run pytest -q`. Expected: PASS.

- [ ] **Step 7: Commit** `feat: generate one Ansible inventory for every role`

### Task 8: The `demo` command

**Files:**
- Rename: `src/hpc/` to `src/demo/`; `pyproject.toml` name `terraform-lab`, script `demo = "demo.cli:main"`
- Modify: `src/demo/cli.py`, `src/demo/config.py`, `tests/test_cli.py`
- Delete: `hpc.example.toml`

**Interfaces:**
- Consumes: outputs `playbooks`, `bastion_ip`, `needs_tunnel`, `access`; `catalogue.yaml`.
- Produces:
  - `config.load(name: str) -> Demo` with `name: str`, `platform: str`, `tfvars: Path | None`
  - `config.check(demo: Demo) -> list[str]`
  - `cli.tunnel(bastion_ip: str, known_hosts: Path)`, a context manager around `ssh -N -D 1234`, retrying for 5 minutes and always closing
  - `cli.main(argv) -> int`; usage `demo validate|build|destroy <name> [--yes] [--vault-password-file F] [--reinstall NODE]`

- [ ] **Step 1: Rewrite the tests**, keeping the existing pattern of patching `cli.run`:

```python
def test_build_order(repo):            # collections, init, workspace, apply, base.yml, then each playbook, in output order
def test_build_stops_at_first_failure(repo):
def test_build_uses_the_demo_file(repo):       # -var-file=../demos/acme.tfvars, workspace select -or-create=true acme
def test_validate_creates_nothing(repo):       # only init, validate, plan; never apply or ansible
def test_role_without_playbook_is_refused_before_apply(repo):  # names the role; exit 2
def test_unknown_demo_is_refused(repo, verb):  # all three verbs; exit 2; lists available demos; no command run
def test_destroy_never_creates_a_workspace(repo):  # plain "workspace select acme"; its failure stops the run
def test_destroy_removes_known_hosts(repo):    # ansible/.known_hosts-acme is gone after success, kept after failure
def test_build_warns_when_my_ip_is_not_allowed(repo):  # detected 198.51.100.9, allowed 203.0.113.7/32: exit 2, both shown
def test_ip_detection_failure_does_not_block(repo):    # warning only
def test_expired_demo_warns(repo):             # expires in the past: warning, not an error
def test_tunnel_only_when_needed(repo):
def test_tunnel_closes_when_a_playbook_fails(repo):
def test_physical_runs_no_tofu(repo):          # bootstrap.yml then hpc.yml with inventory/physical/hosts.yml
def test_destroy_physical_is_refused(repo):
def test_build_prints_access(repo):            # every URL, the user and demo_password
```

- [ ] **Step 2: Run** `uv run pytest tests/test_cli.py -q`. Expected: FAIL.

- [ ] **Step 3: Implement.** Read `customer`, `allowed_ips`, `expires` and `roles` from the settings file with `tofu console` or a small HCL parser already in the lock file; do not write a parser. The default workspace is never used. Without `--yes`, OpenTofu asks before creating or destroying.

- [ ] **Step 4: Run.** Expected: PASS. Then `uv run demo validate nope`. Expected: exit 2 and the list of demos.

- [ ] **Step 5: Commit** `feat: one demo command for the whole kit`

### Task 9: Linux base and Guacamole

**Files:**
- Create: `ansible/playbooks/base.yml`, `ansible/playbooks/guacamole.yml`, `ansible/roles/debian_guacamole/templates/user-mapping.xml.j2`, `tests/test_guacamole_render.py`
- Modify: `ansible/roles/debian_server/tasks/main.yml`, `ansible/roles/debian_guacamole/`, `ansible/.ansible-lint`
- Delete: `ansible/playbooks/legacy/lab/configure-bastion.yml`, `ansible/playbooks/legacy/system/configure-linux.yml`

**Interfaces:**
- Consumes: inventory of Task 7, `versions.yaml` `products.guacamole`.
- Produces: `base.yml`, run first in every build; Guacamole on port 8080, user `demo`, password `demo_password`.

- [ ] **Step 1: Write the failing render test.** With an inventory of `guacamole-0`, `dc-0`, `sql-0`, `login`: the XML parses; there is one RDP connection per Windows server and one SSH connection per Linux server, using private IPs; a password containing `&` and `<` is escaped.

- [ ] **Step 2: Run.** Expected: FAIL.

- [ ] **Step 3: Implement**

- `base.yml`: wait for every host (`wait_for_connection`, 900 s), then `debian_server` on the Debian hosts and `win_server` on `windows`. HPC hosts keep their own `base` role.
- `debian_server`: use full module names; remove `fusioninventory-agent`, which Debian 13 does not ship.
- `debian_guacamole`: Podman containers `guacamole/guacd` and `guacamole/guacamole`, pinned to the version in `versions.yaml`, started by systemd, sharing a private network; only 8080 is published. Mount the generated file through `GUACAMOLE_HOME`. No database.
- `guacamole.yml` ends by checking that `/guacamole/` answers 200 and that logging in as `demo` through `/guacamole/api/tokens` succeeds.

- [ ] **Step 4: Run** the test and `cd ansible && uv run ansible-lint`, with both roles out of the exclusion list. Expected: PASS.

- [ ] **Step 5: Commit** `feat: Guacamole on Debian 13 with every demo server preconfigured`

### Task 10: Windows base and Active Directory

**Files:**
- Create: `ansible/playbooks/dc.yml`
- Modify: `ansible/roles/{win_server,win_domain_pdc,win_domain_odc,win_domain_member}/`, `ansible/requirements.yml`, `pyproject.toml` (add `pypsrp` and SOCKS support for `requests`), `ansible/.ansible-lint`
- Delete: `ansible/playbooks/legacy/system/configure-windows.yml`, `legacy/apps/configure_{pdc,odc}.yml`

**Interfaces:**
- Consumes: groups `windows`, `dc`, `domain`; `demo_password`, `dns_suffix`.
- Produces: domain `ez-lab.xyz` (from `dns_suffix`), NetBIOS name `EZLAB`; every other host of `domain` joined to it. Later playbooks can assume that.

- [ ] **Step 1: Write the failing test** `tests/test_windows_roles.py`: no file in these four roles contains `Get-Credential`, `aws_secret` or a literal password; every password variable resolves to `demo_password`; `ansible-playbook --syntax-check` passes for `base.yml` and `dc.yml`.

- [ ] **Step 2: Run.** Expected: FAIL.

- [ ] **Step 3: Implement**

- Pin `ansible.windows`, `community.windows`, `chocolatey.chocolatey` and `microsoft.ad` at their current versions. Domain modules now live in `microsoft.ad`; check each parameter in its documentation.
- `win_server`: keep its nine topics. Give each shell task a real changed/unchanged result. Replace `ignore_errors` on the tools with a per-item warning. Check that each feature and package still exists for Windows Server 2025; drop those that do not and name them in the commit message.
- `win_nbu_client` and `win_openssh` leave the base playbook; they return with waves 4 and 2.
- `dc.yml`: first host of `dc` creates the forest; further `dc` hosts are promoted; then other `domain` hosts use `dc-0`'s private IP for DNS and join. Reboot only when the module asks for it. Finish by checking `Get-ADDomain` on `dc-0` and domain membership on every member.

- [ ] **Step 4: Run** the test and `ansible-lint` with the four roles out of the exclusion list. Expected: PASS.

- [ ] **Step 5: Commit** `feat: Active Directory on Windows Server 2025`

### Task 11: Checks, automation, documentation, cleanup

**Files:**
- Modify: `scripts/check.sh`, `README.md`, `.pre-commit-config.yaml`
- Create: `.github/workflows/check.yml`, `.github/dependabot.yml`, `docs/{quickstart,prepare-a-demo,roles,decisions}.md`, `scripts/roles_doc.py`, `tests/test_roles_doc.py`, `CLAUDE.md`
- Delete: `.github/workflows/{build,terraform}.yml`, `.terraform-docs.yml`, `.tflint.hcl`, `.scannerwork/`, `.snyk`, `inventory/`

**Interfaces:**
- Produces: `scripts/roles_doc.py` prints `docs/roles.md` from `catalogue.yaml` and `versions.yaml`.

- [ ] **Step 1: Write the failing test:** `docs/roles.md` equals the script's output, has one row per role with image, what it brings, ports and status (`ready` when its playbook exists, otherwise `not upgraded yet`; add `not verified on AWS` until Task 12 has run), and marks `da`, `wsus`, `wds` as deprecated by Microsoft.

- [ ] **Step 2: Implement** the script, generate the page, run the test. Expected: PASS.

- [ ] **Step 3: Write the other pages**

- `quickstart.md`: tools, AWS profile, first demo, destroy.
- `prepare-a-demo.md`: every setting of `tf/variables.tf`, three worked examples (Windows, HPC, both), quota and cost warning.
- `decisions.md`: one paragraph per decision in the spec and in "Decisions made here".
- `README.md`: at most one page, pointing to these. `CLAUDE.md`: only what the code cannot tell.

- [ ] **Step 4: Automation.** `check.sh` covers the shared layout. `check.yml` runs it on pull requests, on pushes and monthly, with actions pinned by commit, read-only permissions and no AWS credentials. Dependabot covers uv, OpenTofu and GitHub Actions.

- [ ] **Step 5: Look at the three secret findings** in git history. Report to the owner whether each looks real, without printing its value.

- [ ] **Step 6: Run** `bash scripts/check.sh`. Expected: ends with `OK`.
Run: `rg -n 'terraform (init|plan|apply)|site\.yml|inventory\.ini' --glob '!docs/hpc/**' --glob '!docs/superpowers/**' --glob '!old/**'`. Expected: no result.

- [ ] **Step 7: Commit** `docs: new documentation, one check script, CI`

### Task 12: Prove it on AWS (DEFERRED by the owner, 2026-12-25)

**Do not run this task.** AWS is saturated at the moment, so the owner wants no AWS test. Execution of this plan ends with Task 11. Until the owner reopens this task, HPC, Guacamole and Active Directory are documented as "not verified on AWS", and the original hpc-demo is not archived.

**Each build below costs money. Ask the owner before each one, stating servers, region and an hourly estimate from the AWS price list.**

- [ ] **Step 1: Read-only checks.** AWS account for leftovers tagged `terraform-lab` or named `ezlab`; vCPU quota in eu-west-1; availability of `m7a.xlarge`, `m7i.large`, `m7i.xlarge` there. Report before building.

- [ ] **Step 2: HPC** with `roles = {hpc-compute = 2}`: `uv run demo build <name>`. Expected: `validate.yml` passes, no NAT gateway, Grafana answers. Run `build` again: no server replaced.

- [ ] **Step 3: Destroy** with `uv run demo destroy <name>`. Expected: no resource tagged `Demo=<name>` remains, disks and Elastic IPs included.

- [ ] **Step 4: Active Directory** with `roles = {dc = 2}`: Guacamole comes by itself; both controllers answer; an RDP session opens from the Guacamole page. Destroy and check as in Step 3.

- [ ] **Step 5: Record** results, versions and measured build times in `docs/decisions.md`. Tell the owner the original hpc-demo can be archived. Commit `docs: wave 1 verified on AWS`.
