# How it works

## From a settings file to a demo

```mermaid
flowchart LR
  S["demos/acme.tfvars"] --> T
  C["catalogue.yaml"] --> T
  V["versions.yaml"] --> T
  P["ports.yaml"] --> T
  T["OpenTofu, tf/"] -->|"servers, network, firewall, names"| A[("AWS")]
  T -->|"inventory"| N["Ansible, ansible/"]
  N -->|"through Guacamole's server"| A
  D["uv run demo"] --> T
  D --> N
```

1. **`catalogue.yaml`** describes every role as data: system, size, disks, ports, what it needs, in which order.
2. **OpenTofu** reads the settings, adds what the chosen roles need, and creates everything with one mechanism.
3. It writes an **inventory**: the list of servers, by role, for Ansible.
4. The **`demo`** command runs the playbook of each chosen role, in order. Each ends by asking its service whether it works.

## On AWS

```mermaid
flowchart TB
  You(("you")) -->|"443"| G
  LE(("Let's Encrypt")) -->|"80"| G
  subgraph VPC["demo network 10.0.0.0/16"]
    subgraph mgmt["public: mgmt"]
      G["guacamole: web entrance and bastion"]
      NAT["NAT gateway"]
    end
    subgraph private["private: back, web, backup"]
      W["Windows and Linux servers"]
    end
    subgraph hpc["public: hpc"]
      L["login"] --- N["c1, c2, ..."]
    end
    G -->|"RDP, SSH, web pages"| W
    W -->|"downloads"| NAT
  end
  You -->|"22, 443"| L
  LE -->|"80"| L
```

- Private subnets and the NAT gateway only exist when a role uses them.
- Each server gets firewall rules for what it is and for its role. A rule exists only when both sides are in the demo:
  [firewall](firewall.md).
- Everything carries the labels `Demo`, `Customer`, `Owner` and `Expires`.
- Each demo has its own memory in OpenTofu, called a workspace, and its own tunnel: you can build two at
  the same time, they never touch each other.

## Where things are

| Path | Content |
|---|---|
| `catalogue.yaml`, `versions.yaml`, `ports.yaml` | the data: roles, versions with their end of support, ports with their reason |
| `demos/` | one settings file per demo, ignored by git except the example |
| `tf/` | OpenTofu: `catalogue.tf` resolves the roles, then one file per subject |
| `ansible/playbooks/` | one playbook per role |
| `ansible/roles/` | what several playbooks share |
| `src/demo/` | the command |
| `tests/`, `tf/tests/` | offline tests, nothing reaches AWS |
| `docs/use-cases/` | one page per use case |

## Shared Ansible roles

| Role | Use it for |
|---|---|
| `win_features` | install Windows features and restart if needed |
| `win_data_disks`, `linux_data_disks` | prepare the extra disks of the catalogue, found by their AWS volume |
| `container_apps` | run a list of containers as services |
| `installers` | download a vendor file from S3 |
| `traefik` | publish web pages with certificates |

## Add a role

Example: Memcached in a container.

1. **Describe it** in `catalogue.yaml`:

    ```yaml
    memcached: {image: debian, needs: [guacamole], order: 40, ports: {vpc: [tcp/11211]}}
    ```

2. **Give the reason of its port** in `ports.yaml`, and its version with its end of support in `versions.yaml`.
3. **Install it**, in `ansible/playbooks/memcached.yml`. The last task asks the service itself, with `until` or
   `failed_when`.
4. **Document it**, in `docs/use-cases/memcached.md`, with the sections of the other pages and `<!-- roles: memcached -->`
   on the first line.
5. **Generate and check**:

    ```bash
    uv run scripts/generate_docs.py
    scripts/lint.sh --fix
    scripts/check.sh
    ```

The tests refuse a port without a reason, a playbook that checks nothing, a script that asks a question, a password
written in the code, and a role without its page.

## Read this documentation as a site

```bash
uv run --group docs zensical serve
```

It opens on `http://localhost:8000`, on your computer only.
