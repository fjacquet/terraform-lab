<!-- roles: bsd -->

# Another system: FreeBSD

## What it shows

The kit is not limited to Windows and Linux: a third system comes from the same settings file. FreeBSD is behind many firewalls and storage products.

## Settings

```hcl
roles = { bsd = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| FreeBSD 15 | `bsd-0` | the newest release of the branch when it was built |

## Open it

`bsd-0` in Guacamole, as `demo`, or `ssh ec2-user@` through the bastion.

## Exercises

### 1. See where you are

```sh
freebsd-version
uname -a
sysctl hw.model hw.physmem
```

### 2. Travel in time with ZFS

```sh
sudo zfs list
sudo zfs create zroot/demo
echo first | sudo tee /zroot/demo/file
sudo zfs snapshot zroot/demo@before
echo second | sudo tee /zroot/demo/file
sudo zfs rollback zroot/demo@before
cat /zroot/demo/file
```

### 3. Isolate a program

```sh
sudo jail -c name=box path=/ host.hostname=box ip4=inherit command=/bin/sh -c 'hostname; ps aux | head'
```

A jail sees its own name and its own processes: containers existed here in 2000.

### 4. Install something

`sudo pkg install -y nginx`, `sudo sysrc nginx_enable=YES`, `sudo service nginx start`, then `curl -I http://localhost`.

## Operate it

| What | Command |
|---|---|
| Services | `service -e` |
| Logs | `/var/log/messages` |
| Updates | `sudo pkg upgrade`, `sudo freebsd-update fetch install` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `bsd` | freebsd | t3.micro | 50 GB | - | guacamole | `ansible/playbooks/bsd.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The first connection works as `ec2-user` | the first step of the build | to verify |
| 2 | Administrator rights work for Ansible | the step *Demo user* | to verify |
| 3 | The password of `demo` works through Guacamole | the list of connections | to verify |
| 4 | The disk uses ZFS under the name `zroot` | `zpool list` | to verify |

## Limits

- No product is installed on it: it is a starting point.
- No backup client.
