# Choosing a backup server also installs its clients on the other servers.
locals {
  backups = [for backup in ["simpana", "nbu"] : backup if contains(keys(local.roles), backup)]

  # HPC (Ubuntu) and FreeBSD get no client.
  backup_clients = [for role, entry in local.catalogue : role if !contains(["ubuntu", "freebsd"], entry.image)]

  # Files the vendors only give to their customers: those of the chosen roles, then the clients of the backup server.
  needed_installers = concat(
    [for role in keys(local.roles) : role if try(local.described[role].installer, false)],
    flatten([
      for backup in local.backups : distinct([
        for role in local.backup_clients : "${backup}-${local.catalogue[role].os}" if role != backup
      ])
    ]),
  )
}
