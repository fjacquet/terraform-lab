# The one mechanism: read the catalogue, add what the chosen roles need, fill in the defaults.
locals {
  name      = terraform.workspace
  versions  = yamldecode(file("${path.module}/../versions.yaml"))
  file      = yamldecode(file("${path.module}/../catalogue.yaml"))
  described = local.file.roles
  shared    = { for name, rules in local.file.shared_firewalls : name => { for source, ports in rules : source => tolist(ports) } }

  # OpenTofu has no recursion: one pass per level of needs. tests/test_catalogue.py checks that four are enough.
  wanted = [for role, count in var.roles : role if count > 0]
  pass1  = distinct(concat(local.wanted, flatten([for role in local.wanted : try(local.described[role].needs, [])])))
  pass2  = distinct(concat(local.pass1, flatten([for role in local.pass1 : try(local.described[role].needs, [])])))
  pass3  = distinct(concat(local.pass2, flatten([for role in local.pass2 : try(local.described[role].needs, [])])))
  pass4  = distinct(concat(local.pass3, flatten([for role in local.pass3 : try(local.described[role].needs, [])])))

  roles = tomap({ for role in local.pass4 : role => max(1, lookup(var.roles, role, 0)) })

  # Same trick downwards: a role is in the domain when it is dc, or needs a role that is.
  domain1      = [for role in keys(local.roles) : role if role == "dc" || contains(try(local.described[role].needs, []), "dc")]
  domain_roles = [for role in keys(local.roles) : role if contains(local.domain1, role) || length(setintersection(try(local.described[role].needs, []), local.domain1)) > 0]

  catalogue = {
    for role, count in local.roles : role => {
      count     = count
      image     = lookup(var.images, role, local.described[role].image)
      os        = local.versions.images[lookup(var.images, role, local.described[role].image)].os
      user      = local.versions.images[lookup(var.images, role, local.described[role].image)].user
      subnet    = try(local.described[role].subnet, "back")
      size      = lookup(var.instance_types, role, try(local.described[role].size, "t3.medium"))
      root_gb   = try(var.disk_sizes[role].root, local.described[role].root_gb, 50)
      disks     = { for disk, size in try(local.described[role].disks, {}) : disk => try(var.disk_sizes[role][disk], size) }
      public_ip = try(local.described[role].public_ip, "none")
      names     = slice(try(local.described[role].names, [for i in range(count) : "${role}-${i}"]), 0, count)
      aliases   = try(tolist(local.described[role].aliases), tolist([]))
      group     = try(local.described[role].group, replace(role, "-", "_"))
      order     = local.described[role].order
      playbook  = try(local.described[role].playbook, "playbooks/${role}.yml")
      ports     = { for source, ports in try(local.described[role].ports, {}) : source => tolist(ports) }
      web       = try(split(":", local.described[role].web), null)
      efa       = contains(var.efa_roles, role)
    }
  }
}
