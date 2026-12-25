<!-- roles: glpi -->

# Helpdesk and inventory: GLPI

## What it shows

Tickets, equipment, contracts and knowledge in one open source tool, widely used in French-speaking companies.

## Settings

```hcl
roles = { glpi = 1, dc = 1, mgmt = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| `glpi` container | `glpi-0` | the application, official image |
| `glpi-db` container | `glpi-0` | MariaDB |
| Volumes `glpi` and `glpi-db` | `glpi-0` | keep files and data across updates |
| Traefik | `guacamole-0` | publishes the page with a real certificate |

## Open it

The address *glpi* printed by `build`. Users `glpi`, `tech`, `normal` and `post-only`, all with the demo password.

## Exercises

### 1. The life of a ticket

As `post-only`, create a ticket: *My screen is broken*. As `tech`, take it, answer, solve it. As `post-only`, accept the solution.

### 2. Use the accounts of the domain

As `glpi`: *Setup, Authentication, LDAP directories*. Server `dc-0.ez-lab.xyz`, base `DC=ez-lab,DC=xyz`, account `EZLAB\Administrator`, login field `samaccountname`. *Test*, then import a user.

> The firewall refuses this today: `glpi-0` is not in the domain. Add `glpi: [tcp/389]` to the ports of `dc` in `catalogue.yaml`, and build again. It is also a good way to show how the kit opens a port.

### 3. Inventory a server

As `glpi`: *Administration, Inventory*, enable it. On `mgmt-0`:

```powershell
choco install glpi-agent -y --install-arguments="'SERVER=http://glpi-0.ez-lab.xyz/ RUNNOW=1'"
```

The server appears in *Assets, Computers*, with its software.

### 4. Count

*Tools, Reports*, and the dashboard: tickets by category, by technician, by month.

## Operate it

| What | Command on `glpi-0` |
|---|---|
| Status | `systemctl status glpi glpi-db` |
| Logs | `sudo journalctl -u glpi -e` |
| Restart | `sudo systemctl restart glpi` |
| Copy of the data | `sudo podman exec glpi-db sh -c 'mariadb-dump -uroot -p"$MARIADB_ROOT_PASSWORD" glpi' > glpi.sql` |
| New version | change it in `versions.yaml`, then `build`: GLPI updates its database itself |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `glpi` | debian | t3.medium | 80 GB | - | guacamole | `ansible/playbooks/glpi.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | GLPI installs its database at the first start | the page asks for a login, not for an installation | to verify |
| 2 | The four accounts have the demo password | log in with each | to verify |
| 3 | Data survives a restart | restart both services, see the ticket again | to verify |
| 4 | An agent reports | exercise 3 | to verify |

## Limits

- No mail: tickets do not send notifications.
- Between Traefik and GLPI, traffic is HTTP inside the demo network.
