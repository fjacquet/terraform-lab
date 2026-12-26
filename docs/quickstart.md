# Quick start

From nothing to a running demo, then back to nothing.

## 1. Prepare your computer, once

```bash
brew install opentofu uv awscli
brew install gnu-tar            # only for HPC demos: some monitoring archives are unpacked on your computer
aws configure                   # access to your AWS account
ls ~/.ssh/id_ed25519.pub        # an SSH key; create one with ssh-keygen -t ed25519
uv sync                         # in this folder: installs the demo command and Ansible
```

- Another AWS profile than `default` goes in the settings as `aws_profile`.
- Another key goes in as `ssh_public_key_path`. The private key must be in the same folder, without `.pub`.

Not sure what is missing? This looks at the tools, the key and the access to AWS, and gives the command that fixes each
point. It needs nothing but `bash`, and only reads:

```bash
scripts/doctor.sh
```

## 2. Describe the demo

```bash
cp demos/example.tfvars demos/acme.tfvars
curl https://checkip.amazonaws.com        # your address, for allowed_ips
```

Edit `demos/acme.tfvars`. The smallest useful file:

```hcl
customer    = "acme"
owner       = "fjacquet"
expires     = "2027-12-31"
allowed_ips = ["203.0.113.4/32"]

roles = { sql = 1 }
```

SQL Server needs a domain, so Active Directory comes along. The servers are private, so Guacamole comes along too: it is
the way in. [Roles](roles.md) lists what each role brings.

## 3. Look before you pay

```bash
scripts/doctor.sh acme        # are the servers and the quota available at AWS?
uv run demo validate acme
```

This reads the settings, refuses what cannot work, and shows every resource that would be created. It creates nothing.

## 4. Build

```bash
uv run demo build acme
```

What happens, in order:

1. Ansible collections are installed on your computer.
2. The settings are checked: your address, the roles, the vendor files in S3.
3. OpenTofu shows its plan and asks. Answer `yes`; `--yes` on the command line skips the question.
4. Servers, network, firewall and names are created.
5. Every server is waited for, then gets its base installation.
6. Each role is installed in order, and must answer before the next one starts.
7. The addresses to open are printed.

```text
Ready:
  Guacamole: https://guacamole.203-0-113-10.sslip.io/guacamole/
  Password everywhere: demo_password (default in tf/variables.tf)
```

## 5. Use it

Open the Guacamole address and log in as `demo` with the demo password. Every server of the demo is already in the list.
[Use cases](use-cases/README.md) say what to show, step by step.

## 6. Destroy

```bash
uv run demo destroy acme
```

**AWS bills the servers until you do.** The `expires` date is only a label: nothing is removed automatically.

## Good to know

- Run `build` again after changing the settings, or after a failure: it continues where it stopped. It never replaces a
  running server because a newer image came out.
- Removing a role from the settings and building again removes its servers.
- Several demos can exist at the same time, one file each.
- The name `physical` is reserved for the [Dell cluster](use-cases/hpc-physical.md).
