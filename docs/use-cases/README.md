# Use cases

Generated from the pages of this folder by `uv run scripts/generate_docs.py`. Do not edit.

Every page has the same sections: what it shows, the settings to copy, the pieces, how to open it, exercises from the
simplest to the hardest, how to operate it, a reference, the points to verify and the limits. The accounts are the same
everywhere, see [accounts](../accounts.md).

| Use case | Roles | What it shows |
|---|---|---|
| [Active Directory](active-directory.md) | `dc` | A Windows domain ready to use: names, accounts, policies, and servers that joined by themselves |
| [Certificate authority: PKI](certificates.md) | `pki-rca`, `pki-ica`, `pki-crl`, `pki-ndes` | A company issues its own certificates, with a root authority kept apart, an issuing authority in the domain, and a published revocation list |
| [Backup: Commvault](commvault.md) | `simpana` | The same promise with another product: one console, plans instead of schedules, and a restore from the browser |
| [Address distribution: DHCP](dhcp.md) | `dhcp` | A DHCP server authorised in the domain, its ranges, options and reservations, and two servers that share the work |
| [Remote access without a VPN client: DirectAccess](directaccess.md) | `da` | Portable computers of the domain reach the company as soon as they are online, without anything to start |
| [Mail: Exchange Server](exchange.md) | `exchange` | Mail, calendars and contacts on servers the customer owns, with the current version, the Subscription Edition |
| [Failover cluster](failover-cluster.md) | `sofs` | A share that stays open while one of its servers goes down, without any shared disk array |
| [Single sign-on: AD FS](federation.md) | `adfs` | One login for applications inside and outside the company, with the accounts of the domain |
| [File server](file-server.md) | `fs` | Shared folders that only show people what they can open, encrypted on the way, on a disk that removes duplicates |
| [Another system: FreeBSD](freebsd.md) | `bsd` | The kit is not limited to Windows and Linux: a third system comes from the same settings file |
| [Helpdesk and inventory: GLPI](glpi.md) | `glpi` | Tickets, equipment, contracts and knowledge in one open source tool, widely used in French-speaking companies |
| [One entrance for everything: Guacamole](guacamole.md) | `guacamole` | One web page gives access to every server, Windows or Linux, from any browser |
| [Computing cluster: Slurm and MPI](hpc.md) | `hpc-login`, `hpc-compute` | Several machines behave as one: people submit work, the cluster decides where it runs |
| [Genome sequencing on the cluster](hpc-genomics.md) | - | A real medical pipeline: from the reads of a sequencer to the list of variants, checked against a reference truth |
| [Computing cluster on Dell machines](hpc-physical.md) | - | The same cluster on the customer's own machines: Dell PowerEdge servers, PowerScale storage over RDMA, and SONiC switches |
| [Address management: IPAM](ipam.md) | `ipam` | An inventory of addresses, ranges, name and DHCP servers of the company, without a spreadsheet |
| [Management server](management-server.md) | `mgmt` | A Windows desktop with every tool, the place an administrator works from |
| [Backup: NetBackup](netbackup.md) | `nbu` | One server protects every other server of the demo, Windows and Linux |
| [Network access control: RADIUS](network-policy.md) | `nps` | One place decides who may use the Wi-Fi, the VPN or the switches, with the accounts of the domain |
| [Database: Oracle](oracle.md) | `oracle` | An Oracle database ready in one command, with the free edition: the same engine as the paid one, within limits |
| [In-memory data: Redis](redis.md) | `redis` | Answers in microseconds: sessions, counters, queues and caches |
| [Shared Windows desktops: RDS](remote-desktop.md) | `rdsh` | Several people work on one Windows server, each in their own session |
| [Document sharing: SharePoint](sharepoint.md) | `sharepoint` | Sites, documents edited by several people, versions and search, on servers the customer owns |
| [Database: SQL Server](sql-server.md) | `sql` | SQL Server 2025 on Windows Server 2025, ready to use, reachable only by the servers that need it |
| [Secrets: Vault](vault.md) | `vault` | Passwords and keys leave the configuration files for a safe that knows who asked for what, and can create short-lived ones |
| [Windows Admin Center](windows-admin-center.md) | `wac` | Windows servers managed from a browser: performance, updates, disks, events, PowerShell |
| [Installing computers over the network: WDS](windows-deployment.md) | `wds` | How companies installed hundreds of computers from the network, and why they are leaving this method |
| [Windows updates: WSUS](windows-updates.md) | `wsus` | The company decides which updates are installed, when, and on which group of servers |
