# Decisions

The full designs are in `docs/superpowers/specs/`.

- **One catalogue.** On the AWS side every role is the same thing: servers, firewall rules, names, sometimes disks. So
  `catalogue.yaml` describes them as data and one mechanism creates them. It is YAML because OpenTofu, the `demo`
  command and the documentation all read it.
- **`needs` instead of special cases.** SQL brings Active Directory the same way compute nodes bring their login.
- **Firewall groups first, rules afterwards, by name.** Roles never depend on each other, so any of them can be left out.
- **One password, known in advance.** A demo must be fluent. It is acceptable only because `allowed_ips` is mandatory
  and refuses wide ranges. Only port 80 of the two entrances, Guacamole and
  the HPC login, is open to everyone: Let's Encrypt checks the names there.
- **Let's Encrypt everywhere, through one entrance.** Traefik, on the server of Guacamole, publishes every web page with
  its own certificate, private servers included. Names come from `sslip.io`, which turns an address into a name, or from
  your own zone. The HPC login has the same Traefik for Grafana, because an HPC demo has no Guacamole. Two exceptions:
  ADFS, used from inside the domain only, and the Windows certificate authorities, which are what they demonstrate.
- **Guacamole is the way in.** Servers sit in private subnets; Guacamole's server is also the SSH and SOCKS bastion.
  It runs as two containers with a generated connection file: no database to install or lose.
- **Vendor files are downloaded with a signed link.** Your own AWS access signs it for one hour, so servers need no
  rights on AWS at all.
- **Applications run in containers** where the vendor publishes an official one (GLPI, Vault, Redis, Guacamole). One
  Ansible role runs them all. Vault runs in development mode: opened with the demo password, empty after a restart.
- **Each port has a reason and a reference.** Reviewed against the documentation of the vendors on 2026-12-25; the ports of
  2021 were partly wrong. `ports.yaml` holds both, the AWS console shows them, and a test refuses anything else. `all` is
  only accepted where a vendor asks for it: HPC nodes, and Exchange with its domain controllers.
- **Backup is open in both directions**, between the backup server and every other server of the demo, including what it
  needs to send its agent. Nothing exists when no backup role is chosen.
- **One firewall.** The Windows firewall is off: AWS firewall groups, described in the catalogue, decide alone.
- **RHEL 9 for NetBackup.** Its vendor's support for RHEL 10 could not be confirmed on 2026-12-25; everything else uses 10.
- **Nothing is replaced behind your back.** Running servers ignore newer images. New builds always take the newest one.
- **Versions have an end date.** `versions.yaml` gives the end of support of each. A test fails six months before, and
  runs monthly on GitHub, so that a long sleep does not go unnoticed again.
- **One availability zone, IPv4 only.** Simpler and cheaper; nobody demonstrates an AWS outage with this kit.
- **HPC is part of the catalogue.** It came from a separate project, `hpc-demo`. The physical Dell platform uses
  the same playbooks: `uv run demo build physical`.
- **HPC sets the standard of the documentation.** Every use case has the same sections as the cluster has, down to the
  points to verify. A test refuses a role without its page.
- **Zensical for the site.** MkDocs has had no release since August 2024 and its Material theme ends in May 2027.
  Zensical comes from the same authors and reads the same `mkdocs.yml`.
- **Offline tests only, for now.** AWS deployments were postponed on 2026-12-25. Until one has run, nothing here is
  proven on real servers.
