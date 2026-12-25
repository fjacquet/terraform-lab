<!-- roles: guacamole -->

# One entrance for everything: Guacamole

## What it shows

One web page gives access to every server, Windows or Linux, from any browser. Nothing is installed on the visitor's computer, and nothing but this page is exposed.

## Settings

```hcl
roles = { guacamole = 1, redis = 1, mgmt = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Traefik | `guacamole-0` | receives every web page of the demo over HTTPS, with a Let's Encrypt certificate for each |
| `guacamole` container | `guacamole-0` | the web page and the list of connections |
| `guacd` container | `guacamole-0` | speaks RDP and SSH to the servers |
| `user-mapping.xml` | `/etc/guacamole` | the user `demo` and one connection per server, written by Ansible |
| SSH and SOCKS | `guacamole-0` | the way Ansible itself reaches the private servers |

The path of a session: browser, Traefik on port 443, `guacamole` on port 8080 of the server only, `guacd`, then RDP or SSH to the private address of the target.

## Open it

The address *Guacamole* printed by `build`. User `demo`, the demo password.

## Exercises

### 1. See every server

Log in. The home page lists every server of the demo. Open `mgmt-0` for a Windows desktop, then `redis-0` for a terminal.

### 2. Move text between the two sides

In a session, press `Ctrl+Alt+Shift` (`Ctrl+Cmd+Shift` on a Mac). A panel opens: paste text in *Clipboard*, close the panel, and paste in the session.

### 3. Keep two sessions alive

Open a server, go back to the home page with the panel, open another. The first one stays connected, shown as a thumbnail at the bottom right.

### 4. Prove that nothing else is open

From your computer, with the address of `redis-0` taken from the inventory:

```bash
grep -A8 'redis-0' ansible/inventory/aws/<demo>.yml
nc -vz -w 5 <private address> 22       # fails: a private address
nc -vz -w 5 <guacamole address> 8080   # fails: only Traefik is published
```

### 5. Break it, then repair it

On `guacamole-0`: `sudo systemctl stop guacd`. New sessions fail while the page still works. `sudo systemctl start guacd` repairs it.

## Operate it

| Piece | Status | Logs | Restart |
|---|---|---|---|
| Web page | `systemctl status guacamole` | `sudo journalctl -u guacamole -e` | `sudo systemctl restart guacamole` |
| Proxy | `systemctl status guacd` | `sudo journalctl -u guacd -e` | `sudo systemctl restart guacd` |
| HTTPS entrance | `systemctl status traefik` | `sudo journalctl -u traefik -e` | `sudo systemctl restart traefik` |

After adding a server to the demo, `build` rewrites the list. Guacamole reads it again by itself: log out and in.

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `guacamole` | debian | t3.medium | 80 GB | - | - | `ansible/playbooks/guacamole.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

- Versions of the containers: `versions.yaml`. Units: `/etc/containers/systemd/`.
- Certificates and their key: `/var/lib/traefik/acme.json`.

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The page answers over HTTPS with a real certificate | `curl -I https://guacamole.<ip>.sslip.io/guacamole/` from an allowed address | to verify |
| 2 | Port 443 is closed to others | the same command from another network | to verify |
| 3 | A Windows session opens | `mgmt-0` in the list | to verify |
| 4 | A Linux session opens with the password | `redis-0` in the list | to verify |
| 5 | The clipboard works both ways | exercise 2 | to verify |

## Limits

- One user, one password, no recording of sessions and no second factor. Guacamole can do all three with a database.
- The connection file is a method its authors recommend for tests, not for production.
