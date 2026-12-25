<!-- roles: adfs -->

# Single sign-on: AD FS

## What it shows

One login for applications inside and outside the company, with the accounts of the domain. Many customers have it and plan to move to Microsoft Entra ID.

## Settings

```hcl
roles = { adfs = 1, dc = 1, mgmt = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Federation service | `adfs-0` | asks for the login, then vouches for the person |
| Name `adfs.ez-lab.xyz` | the domain | what applications know |
| Account `svc-adfs` | the domain | runs the service |
| Certificate | `adfs-0` | self-signed |

## Open it

*Server Manager, Tools, AD FS Management* on `adfs-0`, as `EZLAB\Administrator`.

## Exercises

### 1. Read what the service says about itself

From a member of the domain, open `https://adfs.ez-lab.xyz/FederationMetadata/2007-06/FederationMetadata.xml` and accept the certificate. An application only needs this address to trust the service.

### 2. Log in

```powershell
Set-AdfsProperties -EnableIdPInitiatedSignonPage $true
```

Open `https://adfs.ez-lab.xyz/adfs/ls/idpinitiatedsignon` and log in as an ordinary user of the domain.

### 3. Declare an application

```powershell
Add-AdfsRelyingPartyTrust -Name 'Sample application' -Identifier https://sample.ez-lab.xyz -SamlEndpoint (New-AdfsSamlEndpoint -Binding POST -Protocol SAMLAssertionConsumer -Uri https://sample.ez-lab.xyz/saml) -AccessControlPolicyName 'Permit everyone'
```

It now appears in the list of the login page. In *Edit claim issuance policy*, choose what the application learns about the person: address, groups.

### 4. Prepare the move

`Get-AdfsRelyingPartyTrust | Select-Object Name, Identifier, Enabled`: this list is the first page of a migration project.

## Operate it

| What | Command |
|---|---|
| Service | `Get-Service adfssrv` |
| Certificates and their end | `Get-AdfsCertificate` |
| Refused logins | *Event Viewer, Applications and Services Logs, AD FS, Admin* |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `adfs` | windows | t3.medium | 50 GB | - | dc, guacamole | `ansible/playbooks/adfs.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The farm is created | `Get-AdfsProperties | Select-Object HostName` | to verify |
| 2 | The metadata can be read | exercise 1 | to verify |
| 3 | A user logs in | exercise 2 | to verify |
| 4 | The service returns after a restart | `Restart-Computer`, then exercise 1 | to verify |

## Limits

- One server: a second one is not added to the farm by the kit.
- Not reachable from outside: there is no Web Application Proxy.
