<!-- roles: redis -->

# In-memory data: Redis

## What it shows

Answers in microseconds: sessions, counters, queues and caches. The difference with a classic database is visible in one command.

## Settings

```hcl
roles = { redis = 2 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| `redis` container | `redis-0` | official image, protected by the demo password |
| Volume `redis` | `redis-0` | every write is also logged on disk |

## Open it

`redis-0` in Guacamole, as `demo`, then `sudo podman exec -it redis redis-cli`. The password is already known inside the container.

## Exercises

### 1. Write and read

```text
SET greeting "hello" EX 30
GET greeting
TTL greeting
```

Wait 30 seconds: the value has expired by itself.

### 2. Count without errors

`INCR visits` from two terminals at once: no visit is lost. Then a ranking:

```text
ZADD scores 120 ada 95 leo 140 mia
ZRANGE scores 0 -1 REV WITHSCORES
```

### 3. Measure

```bash
sudo podman exec redis redis-benchmark -a '<demo password>' -q -n 100000 -t set,get
```

### 4. Restart without loss

`sudo systemctl restart redis`, then `GET visits`: still there.

### 5. Follow another server

On `redis-1`:

```text
CONFIG SET masterauth <demo password>
REPLICAOF redis-0.ez-lab.xyz 6379
INFO replication
```

Write on `redis-0`, read on `redis-1`.

## Operate it

| What | Command |
|---|---|
| Status | `systemctl status redis` |
| Logs | `sudo journalctl -u redis -e` |
| Use of the memory | `INFO memory` in `redis-cli` |
| See every command live | `MONITOR` in `redis-cli` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `redis` | debian | t3.medium | 80 GB | - | guacamole | `ansible/playbooks/redis.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | It asks for the password from another server | `redis-cli -h redis-0.ez-lab.xyz PING` answers `NOAUTH` | to verify |
| 2 | Data survives a restart | exercise 4 | to verify |
| 3 | A second server follows the first | exercise 5 | to verify |

## Limits

- No TLS and no automatic change of leader.
- `redis-1` forgets that it follows after a restart: the command is not written in the configuration.
