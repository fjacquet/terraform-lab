# terraform-lab

Customer demos on AWS from one settings file: Active Directory and Windows servers, Linux applications, backup, and an
HPC cluster. OpenTofu creates the servers, Ansible installs them, one command does both.

```bash
cp demos/example.tfvars demos/acme.tfvars   # pick the roles, set your IP address
uv run demo validate acme                   # shows what would be created
uv run demo build acme                      # creates and installs everything
uv run demo destroy acme                    # removes everything
```

`acme` is only an example: use the name of your customer.

> **Not verified on AWS yet.** The current version passes every offline check, but has not been deployed. Run a build
> before showing it to a customer, and read [what is still uncertain](troubleshooting.md#not-proven-yet).

> **A demo kit, not production.** Every server shares one password that is public in this repository. Access is limited
> to the addresses in `allowed_ips`: never open it wider, and use that password nowhere else.

## Documentation

| Page | Answers |
|---|---|
| [Quick start](quickstart.md) | How do I get a first demo running? |
| [Prepare a demo](prepare-a-demo.md) | What can I change for a customer? |
| [Use cases](use-cases/README.md) | What can I show, step by step? One page each, from Active Directory to HPC |
| [Access and accounts](accounts.md) | Where do I log in, and as whom? |
| [Troubleshooting](troubleshooting.md) | Something went wrong: what now? |
| [Roles](roles.md) | What can a demo contain? |
| [Firewall](firewall.md) | Who may talk to whom, and why? |
| [How it works](how-it-works.md) | How is it built, and how do I add a role? |
| [Decisions](decisions.md) | Why is it built this way? |

To read it as a site: `uv run --group docs zensical serve`.

[MIT](https://github.com/fjacquet/terraform-lab/blob/master/LICENSE)
