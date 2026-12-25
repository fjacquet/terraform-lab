<!-- roles: sql -->

# Database: SQL Server

## What it shows

SQL Server 2025 on Windows Server 2025, ready to use, reachable only by the servers that need it.

## Settings

```hcl
roles = { sql = 1, mgmt = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| SQL Server Standard | `sql-0` | part of the AWS image, licence billed with the server |
| Login `sa` | `sql-0` | enabled, with the demo password |
| *Domain Admins* | the domain | administrators of the database too |
| Firewall | AWS | port 1433 only for `mgmt` and SharePoint |

## Open it

Management Studio on `mgmt-0`: server `sql-0.ez-lab.xyz`, user `sa`, *Trust server certificate*.

## Exercises

### 1. First question

```sql
SELECT @@VERSION, @@SERVERNAME, SUSER_SNAME();
```

### 2. A database and some data

```sql
CREATE DATABASE shop;
GO
USE shop;
CREATE TABLE orders (id int IDENTITY PRIMARY KEY, customer nvarchar(50), amount decimal(10, 2), placed datetime2 DEFAULT SYSDATETIME());
INSERT INTO orders (customer, amount)
SELECT CONCAT('Customer ', value % 500), RAND(CHECKSUM(NEWID())) * 1000 FROM GENERATE_SERIES(1, 200000);
SELECT TOP 5 customer, SUM(amount) AS total FROM orders GROUP BY customer ORDER BY total DESC;
```

### 3. Make a slow question fast

Show the execution plan (`Ctrl+M`) of `SELECT * FROM orders WHERE customer = 'Customer 42'`. Add `CREATE INDEX by_customer ON orders (customer) INCLUDE (amount, placed);` and compare.

### 4. Lose data, get it back

```sql
BACKUP DATABASE shop TO DISK = 'shop.bak' WITH INIT;
DELETE FROM shop.dbo.orders;
USE master;
RESTORE DATABASE shop FROM DISK = 'shop.bak' WITH REPLACE;
SELECT COUNT(*) FROM shop.dbo.orders;
```

### 5. Be refused

From a server that is not in the list, such as a file server: `Test-NetConnection sql-0.ez-lab.xyz -Port 1433` fails. Then show the rule and its reason in the AWS console.

## Operate it

| What | Command |
|---|---|
| Services | `Get-Service MSSQLSERVER, SQLSERVERAGENT` |
| Log | `C:\Program Files\Microsoft SQL Server\MSSQL*\MSSQL\Log\ERRORLOG` |
| Who is connected | `EXEC sp_who2` |

To open the database to another role, add it to the ports of `sql` in `catalogue.yaml`.

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `sql` | sql | m7i.large | 80 GB | - | dc, guacamole | `ansible/playbooks/sql.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | `sa` logs in over the network | exercise 1 from `mgmt-0` | to verify |
| 2 | The server knows its new name | `SELECT @@SERVERNAME` is `sql-0` | to verify |
| 3 | Domain administrators are administrators | log in as `EZLAB\Administrator` | to verify |
| 4 | Other servers are refused | exercise 5 | to verify |

## Limits

- Data is on the system disk.
- Two servers are two databases: no availability group is configured, though port 5022 is open between them.
