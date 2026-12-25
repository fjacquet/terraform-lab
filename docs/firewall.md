# Firewall

Generated from `catalogue.yaml` and `ports.yaml` by `uv run scripts/generate_docs.py`. Do not edit.

A server gets the rules of its kind and those of its role. A rule exists only when both sides are in the demo.
Sources: `me` is `allowed_ips`, `world` everyone, `vpc` the demo network, any other name a role or a kind of server.
Everything may go out: installations download a lot.

## Rules every server of a kind gets

| To | From | Port | Why |
|---|---|---|---|
| `linux` | `me` | tcp/22 | [SSH](https://man.openbsd.org/sshd) |
| `linux` | `guacamole` | tcp/22 | [SSH](https://man.openbsd.org/sshd) |
| `windows` | `me` | tcp/22 | [SSH](https://man.openbsd.org/sshd) |
| `windows` | `me` | tcp/3389 | [Remote desktop](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `me` | tcp/5986 | [Windows remote management over TLS](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `guacamole` | tcp/22 | [SSH](https://man.openbsd.org/sshd) |
| `windows` | `guacamole` | tcp/3389 | [Remote desktop](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `guacamole` | tcp/5986 | [Windows remote management over TLS](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `mgmt` | tcp/135 | [Finds the port of a Windows service, RPC](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `mgmt` | tcp/445 | [Windows file sharing and remote administration](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `mgmt` | tcp/3389 | [Remote desktop](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `mgmt` | tcp/5985-5986 | [Windows remote management](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `mgmt` | tcp/49152-65535 | [Ports Windows services pick when they start, RPC](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `wac` | tcp/445 | [Windows file sharing and remote administration](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `windows` | `wac` | tcp/5985-5986 | [Windows remote management](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `domain` | `domain` | icmp | [Ping, used by Windows to choose a domain controller](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `domain` | `domain` | tcp/135 | [Finds the port of a Windows service, RPC](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `domain` | `domain` | tcp/445 | [Windows file sharing and remote administration](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `domain` | `domain` | tcp/49152-65535 | [Ports Windows services pick when they start, RPC](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `simpana-client` | `simpana` | tcp/22 | [SSH](https://man.openbsd.org/sshd) |
| `simpana-client` | `simpana` | tcp/135 | [Finds the port of a Windows service, RPC](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `simpana-client` | `simpana` | tcp/445 | [Windows file sharing and remote administration](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `simpana-client` | `simpana` | tcp/8400 | [Commvault data](https://documentation.commvault.com/fujitsu/11.44/software/port_requirements_for_commvault.html) |
| `simpana-client` | `simpana` | tcp/8403 | [Commvault data and control](https://documentation.commvault.com/fujitsu/11.44/software/port_requirements_for_commvault.html) |
| `simpana-client` | `simpana` | tcp/49152-65535 | [Ports Windows services pick when they start, RPC](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `nbu-client` | `nbu` | tcp/22 | [SSH](https://man.openbsd.org/sshd) |
| `nbu-client` | `nbu` | tcp/1556 | [NetBackup services, both ways](https://docs.cohesity.com/docs/netbackup/11.1/80731497-171082245-0/v124789527-171082245) |
| `nbu-client` | `nbu` | tcp/13724 | [NetBackup network service](https://docs.cohesity.com/docs/netbackup/11.1/80731497-171082245-0/v124789527-171082245) |

## Rules of each role

| To | From | Port | Why |
|---|---|---|---|
| `adfs` | `domain` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `adfs` | `mgmt` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `da` | `me` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `dc` | `domain` | tcp/53 | [Names](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | udp/53 | [Names](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | tcp/88 | [Kerberos](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | udp/88 | [Kerberos](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | udp/123 | [Time](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | tcp/389 | [Directory, LDAP](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | udp/389 | [Directory, LDAP](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | tcp/464 | [Kerberos password change](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | udp/464 | [Kerberos password change](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | tcp/636 | [Directory over TLS](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | tcp/3268-3269 | [Directory of the whole forest](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/config-firewall-for-ad-domains-and-trusts) |
| `dc` | `domain` | tcp/9389 | [Active Directory from PowerShell](https://learn.microsoft.com/en-us/troubleshoot/windows-server/active-directory/specify-server-port-active-directory-powershell-cmdlet) |
| `dhcp` | `domain` | udp/67 | [Address requests](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `dhcp` | `dhcp` | tcp/647 | [Two DHCP servers sharing addresses](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `exchange` | `vpc` | tcp/25 | [Mail between servers](https://learn.microsoft.com/en-us/exchange/plan-and-deploy/deployment-ref/network-ports) |
| `exchange` | `vpc` | tcp/587 | [Mail from applications](https://learn.microsoft.com/en-us/exchange/plan-and-deploy/deployment-ref/network-ports) |
| `exchange` | `guacamole` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `exchange` | `domain` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `exchange` | `domain` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `exchange` | `mgmt` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `glpi` | `guacamole` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `glpi` | `windows` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `guacamole` | `me` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `guacamole` | `world` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `hpc-login` | `me` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `hpc-login` | `world` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `ipam` | `domain` | tcp/48885 | [IPAM console](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2012-R2-and-2012/jj878342(v=ws.11)) |
| `ipam` | `mgmt` | tcp/48885 | [IPAM console](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2012-R2-and-2012/jj878342(v=ws.11)) |
| `nbu` | `guacamole` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `nbu` | `mgmt` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `nbu` | `nbu-client` | tcp/1556 | [NetBackup services, both ways](https://docs.cohesity.com/docs/netbackup/11.1/80731497-171082245-0/v124789527-171082245) |
| `nbu` | `nbu-client` | tcp/10082 | [NetBackup deduplication engine](https://docs.cohesity.com/docs/netbackup/11.1/80731497-171082245-0/v124789758-171082245) |
| `nbu` | `nbu-client` | tcp/10102 | [NetBackup deduplication manager](https://docs.cohesity.com/docs/netbackup/11.1/80731497-171082245-0/v124789758-171082245) |
| `nbu` | `nbu-client` | tcp/13724 | [NetBackup network service](https://docs.cohesity.com/docs/netbackup/11.1/80731497-171082245-0/v124789527-171082245) |
| `nps` | `vpc` | udp/1812-1813 | [RADIUS](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `oracle` | `vpc` | tcp/1521 | [Oracle](https://www.oracle.com/database/free/get-started/) |
| `pki-crl` | `vpc` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `pki-ndes` | `vpc` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `rdsh` | `domain` | tcp/3389 | [Remote desktop](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `redis` | `vpc` | tcp/6379 | [Redis](https://redis.io/docs/latest/operate/oss_and_stack/management/security/) |
| `sharepoint` | `guacamole` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `sharepoint` | `domain` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `sharepoint` | `mgmt` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `sharepoint` | `mgmt` | tcp/2016 | [SharePoint administration page, port chosen in sharepoint.yml](https://learn.microsoft.com/en-us/powershell/module/sharepoint-server/new-spcentraladministration) |
| `simpana` | `guacamole` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `simpana` | `mgmt` | tcp/80 | [Web pages and certificate checks](https://letsencrypt.org/docs/challenge-types/) |
| `simpana` | `mgmt` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `simpana` | `mgmt` | tcp/8401 | [Commvault console](https://documentation.commvault.com/fujitsu/11.44/software/port_requirements_for_commvault.html) |
| `simpana` | `simpana-client` | tcp/8400 | [Commvault data](https://documentation.commvault.com/fujitsu/11.44/software/port_requirements_for_commvault.html) |
| `simpana` | `simpana-client` | tcp/8403 | [Commvault data and control](https://documentation.commvault.com/fujitsu/11.44/software/port_requirements_for_commvault.html) |
| `sofs` | `sofs` | tcp/3343 | [Cluster, node joining](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `sofs` | `sofs` | udp/3343 | [Cluster heartbeat](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `sql` | `sharepoint` | tcp/1433 | [SQL Server](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `sql` | `mgmt` | tcp/1433 | [SQL Server](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `sql` | `sql` | tcp/5022 | [SQL Server copies kept in step](https://learn.microsoft.com/en-us/sql/database-engine/availability-groups/windows/prereqs-restrictions-recommendations-always-on-availability) |
| `vault` | `vpc` | tcp/8200 | [Vault](https://developer.hashicorp.com/vault/docs/configuration/listener/tcp) |
| `wac` | `guacamole` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `wac` | `mgmt` | tcp/443 | [Secure web pages](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `wds` | `vpc` | udp/67 | [Address requests](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `wds` | `vpc` | udp/69 | [Network start, file transfer](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/cc732918(v=ws.10)) |
| `wds` | `vpc` | udp/4011 | [Network start](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/cc732918(v=ws.10)) |
| `wds` | `vpc` | tcp/135 | [Finds the port of a Windows service, RPC](https://learn.microsoft.com/en-us/troubleshoot/windows-server/networking/service-overview-and-network-port-requirements) |
| `wds` | `vpc` | tcp/5040 | [Windows deployment](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/cc732918(v=ws.10)) |
| `wds` | `vpc` | udp/64001-65000 | [Network start, sending images](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/cc732918(v=ws.10)) |
| `wsus` | `windows` | tcp/8530-8531 | [Windows updates](https://learn.microsoft.com/en-us/windows-server/administration/windows-server-update-services/deploy/2-configure-wsus) |

## Pairs where every port is open

| To | From | Why |
|---|---|---|
| `hpc-login` | `hpc-login` | [Slurm and MPI choose their ports for each job, NFS and the time service come on top](https://slurm.schedmd.com/network.html) |
| `hpc-compute` | `hpc-login` | [Slurm and MPI choose their ports for each job, NFS and the time service come on top](https://slurm.schedmd.com/network.html) |
| `hpc-login` | `hpc-compute` | [Slurm and MPI choose their ports for each job, NFS and the time service come on top](https://slurm.schedmd.com/network.html) |
| `hpc-compute` | `hpc-compute` | [Slurm and MPI choose their ports for each job, NFS and the time service come on top](https://slurm.schedmd.com/network.html) |
| `exchange` | `exchange` | [Microsoft does not support any restriction between Exchange servers and domain controllers](https://learn.microsoft.com/en-us/exchange/plan-and-deploy/deployment-ref/network-ports) |
| `exchange` | `dc` | [Microsoft does not support any restriction between Exchange servers and domain controllers](https://learn.microsoft.com/en-us/exchange/plan-and-deploy/deployment-ref/network-ports) |
| `dc` | `exchange` | [Microsoft does not support any restriction between Exchange servers and domain controllers](https://learn.microsoft.com/en-us/exchange/plan-and-deploy/deployment-ref/network-ports) |
