<!-- roles: pki-rca, pki-ica, pki-crl, pki-ndes -->

# Certificate authority: PKI

## What it shows

A company issues its own certificates, with a root authority kept apart, an issuing authority in the domain, and a published revocation list. Requesting, using and revoking a certificate takes a few minutes in front of the customer.

## Settings

```hcl
# pki-ndes brings the three others, the domain and Guacamole
roles = { pki-ndes = 1, fs = 1 }
```

## The pieces

| Piece | Where | Role |
|---|---|---|
| Root authority `EZLAB-ROOT` | `pki-rca-0`, outside the domain | signs the issuing authority, then rests; valid 20 years |
| Issuing authority `EZLAB-ISSUING` | `pki-ica-0`, in the domain | signs every other certificate |
| Publication | `pki-crl-0`, `http://pki.ez-lab.xyz/pki/` | certificates and revocation lists anybody can check |
| Device enrolment | `pki-ndes-0` | certificates for equipment without a domain account |

The order of the build is the order of trust: root, publication, issuing authority, enrolment.

## Open it

*Server Manager, Tools, Certification Authority* on `pki-ica-0`, as `EZLAB\Administrator`.

## Exercises

### 1. Follow the chain

On any member of the domain:

```powershell
Get-ChildItem Cert:\LocalMachine\Root | Where-Object Subject -like '*EZLAB*'
certutil -ping -config pki-ica-0.ez-lab.xyz\EZLAB-ISSUING
```

The root is already trusted everywhere: the domain distributed it.

### 2. Request a certificate

On `pki-ica-0`, publish the template: `Add-CATemplate -Name WebServer -Force`. In *Certificate Templates*, allow *Domain Computers* to enrol. Then on `fs-0`, as administrator:

```powershell
Get-Certificate -Template WebServer -DnsName fs-0.ez-lab.xyz -SubjectName CN=fs-0.ez-lab.xyz -CertStoreLocation Cert:\LocalMachine\My
```

### 3. Use it

```powershell
Install-WindowsFeature Web-Server
New-WebBinding -Name 'Default Web Site' -Protocol https -Port 443
$certificate = Get-ChildItem Cert:\LocalMachine\My | Where-Object Subject -like 'CN=fs-0*' | Select-Object -First 1
(Get-WebBinding -Protocol https).AddSslCertificate($certificate.Thumbprint, 'My')
```

From another member: `Invoke-WebRequest https://fs-0.ez-lab.xyz -UseBasicParsing` works without any warning.

### 4. Revoke it

In the console, *Issued Certificates*, *Revoke*. Then *Revoked Certificates, All Tasks, Publish*. On the client, check again: `certutil -verify -urlfetch <file.cer>`.

### 5. Switch the root off

`Stop-Computer` on `pki-rca-0`. Everything keeps working. This is the point of two levels: the most precious key is not on the network.

### 6. Serve a device

Open `http://pki-ndes-0.ez-lab.xyz/certsrv/mscep_admin/` on `pki-ndes-0`: a one-time password for one piece of equipment.

## Operate it

| What | Command |
|---|---|
| Service | `Get-Service CertSvc` on each authority |
| Health of the whole | `pkiview.msc` on `pki-ica-0` |
| Publish the list now | `certutil -crl` |
| Copy of the authority | `Backup-CARoleService -Path C:\installers\ca -Password (Read-Host -AsSecureString)` |

## Reference

<!-- facts -->
| Role | System | Type | System disk | Other disks | Comes with | Playbook |
|---|---|---|---|---|---|---|
| `pki-rca` | windows | t3.medium | 50 GB | - | guacamole | `ansible/playbooks/pki-rca.yml` |
| `pki-ica` | windows | t3.medium | 50 GB | - | dc, pki-crl, guacamole, pki-rca | `ansible/playbooks/pki-ica.yml` |
| `pki-crl` | windows | t3.medium | 50 GB | - | pki-rca, guacamole | `ansible/playbooks/pki-crl.yml` |
| `pki-ndes` | windows | t3.medium | 50 GB | - | dc, pki-ica, guacamole, pki-crl, pki-rca | `ansible/playbooks/pki-ndes.yml` |
<!-- /facts -->

Open ports and their reasons: [firewall](../firewall.md).

The root publishes its list every 20 years, so that it can stay off. The list of the issuing authority follows the default of Windows, one week.

## Points to verify

Nothing here has run on a real server yet. Replay each check on the first build, and write the result.

| # | Point | Check | Result |
|---|---|---|---|
| 1 | The root is configured, not only installed | `certutil -ping` on `pki-rca-0` | to verify |
| 2 | The revocation list can be downloaded | `curl http://pki.ez-lab.xyz/pki/EZLAB-ROOT.crl` from any server | to verify |
| 3 | The issuing authority is signed by the root and runs | `certutil -verify` on its certificate | to verify |
| 4 | A member obtains a certificate | exercise 2 | to verify |
| 5 | The enrolment page answers | `http://pki-ndes-0.ez-lab.xyz/certsrv/mscep/mscep.dll` | to verify |
| 6 | A second `build` does not create a second authority | the summary of Ansible shows `changed=0` | to verify |

## Limits

- Keys are in software, not in a hardware module.
- The issuing authority publishes its own list in the directory only, not on the web server.
- These certificates are trusted inside the domain. The pages opened from outside use Let's Encrypt.
