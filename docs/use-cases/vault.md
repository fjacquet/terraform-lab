<!-- roles: vault -->

# Secrets: Vault

## What it shows

Passwords and keys leave the configuration files for a safe that knows who asked for what, and can create short-lived ones.

## Settings

```hcl
roles = { vault = 1, redis = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| `vault` container | `vault-0` | official image, development mode |
| Token | the demo password | full rights |
| Traefik | `guacamole-0` | publishes the page with a real certificate |

## Open it

The address *vault* printed by `build`, method *Token*, the demo password. Commands on `vault-0`:

```bash
sudo podman exec -it -e VAULT_ADDR=http://127.0.0.1:8200 vault sh
vault login
```

## Exercises

### 1. Keep a secret

```bash
vault kv put secret/shop user=app password=first
vault kv put secret/shop user=app password=second
vault kv get secret/shop
vault kv get -version=1 secret/shop
```

### 2. Give only what is needed

```bash
vault policy write shop - <<'POLICY'
path "secret/data/shop" { capabilities = ["read"] }
POLICY
vault token create -policy=shop -ttl=10m
```

Log in with this token in the page: it reads one secret, and nothing else.

### 3. Encrypt without holding the key

```bash
vault secrets enable transit
vault write -f transit/keys/orders
vault write transit/encrypt/orders plaintext=$(echo -n 'card 1234' | base64)
```

The application stores the result; only Vault can read it back.

### 4. Know who asked

```bash
vault audit enable file file_path=stdout
```

Read a secret, then on the server `sudo journalctl -u vault -e`: who, what, when.

### 5. Take everything back

`vault token revoke <token>`: the access of exercise 2 ends at once.

## Operate it

| What | Command |
|---|---|
| Status | `systemctl status vault`, `vault status` in the container |
| Logs | `sudo journalctl -u vault -e` |
| Start again from nothing | `sudo systemctl restart vault` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `vault` | debian | t3.medium | 80 GB | - | guacamole | `ansible/playbooks/vault.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The demo password opens it | log in to the page | to verify |
| 2 | A limited token is refused elsewhere | exercise 2 | to verify |
| 3 | The page works through its public name | the address printed by `build` | to verify |

## Limits

- **Development mode**: one server, unlocked at once, everything in memory. A restart empties it. Say so before the customer asks.
- The ceremony of keys and the storage of a real installation are not shown.
