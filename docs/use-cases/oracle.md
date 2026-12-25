<!-- roles: oracle -->

# Database: Oracle

## What it shows

An Oracle database ready in one command, with the free edition: the same engine as the paid one, within limits.

## Settings

```hcl
roles = { oracle = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Oracle AI Database 26ai Free | `oracle-0` | installed from Oracle's own packages, without a licence |
| Container `FREE`, database `FREEPDB1` | `oracle-0` | the application database is `FREEPDB1` |
| Listener | port 1521 | receives the connections |
| Disk | `/opt/oracle` | separate from the system |

## Open it

`oracle-0` in Guacamole, as `demo`:

```bash
sudo su - oracle
. oraenv <<< FREE
sqlplus / as sysdba
```

## Exercises

### 1. First questions

```sql
SELECT banner_full FROM v$version;
SHOW PDBS
ALTER SESSION SET CONTAINER = FREEPDB1;
```

### 2. A schema and a table

```sql
CREATE USER shop IDENTIFIED BY "Shop_2027!" QUOTA UNLIMITED ON users;
GRANT CREATE SESSION, CREATE TABLE TO shop;
CREATE TABLE shop.orders AS SELECT LEVEL AS id, ROUND(DBMS_RANDOM.VALUE(1, 1000), 2) AS amount FROM dual CONNECT BY LEVEL <= 100000;
SELECT COUNT(*), SUM(amount) FROM shop.orders;
```

### 3. Connect as an application

```bash
sqlplus shop@//oracle-0.ez-lab.xyz:1521/FREEPDB1
```

### 4. Read the past

```sql
DELETE FROM shop.orders WHERE amount > 500;
COMMIT;
SELECT COUNT(*) FROM shop.orders AS OF TIMESTAMP SYSTIMESTAMP - INTERVAL '5' MINUTE;
```

If it answers that the definition has changed, the table is younger than five minutes: use a shorter interval.

## Operate it

| What | Command |
|---|---|
| Service | `sudo systemctl status oracle-free-26ai` |
| Listener | `lsnrctl status`, as `oracle` |
| Messages of the database | `/opt/oracle/diag/rdbms/free/FREE/trace/alert_FREE.log` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `oracle` | rhel | m7i.xlarge | 80 GB | u01 100 GB | guacamole | `ansible/playbooks/oracle.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The packages install on Red Hat Enterprise Linux 10 | the output of the build | to verify |
| 2 | The database uses its own disk | `df -h /opt/oracle` | to verify |
| 3 | The listener answers from another server | exercise 3 | to verify |
| 4 | It starts with the server | restart, then exercise 1 | to verify |

## Limits

- Free edition: 12 GB of data, 2 GB of memory and 2 processors at most.
- No Enterprise Manager and no copy on a second server.
