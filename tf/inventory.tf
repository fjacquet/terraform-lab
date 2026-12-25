# The Ansible inventory, for every role: one group per role, plus linux, windows and domain.
locals {
  bastion_ip = try(module.servers["guacamole"].servers[0].public_ip, null)

  role_hosts = {
    for role, entry in local.catalogue : entry.group => {
      hosts = {
        for index, server in module.servers[role].servers : server.name => {
          aliases      = index == 0 ? entry.aliases : []
          ansible_host = coalesce(server.public_ip, server.private_ip)
          ansible_user = entry.user
          private_ip   = server.private_ip
          subnet_cidr  = aws_subnet.this[entry.subnet].cidr_block
          vcpus        = module.servers[role].shape.vcpus
          threads      = module.servers[role].shape.threads
          memory_mb    = module.servers[role].shape.memory_mb
          efa          = entry.efa
          disks        = server.disks
        }
      }
    }
  }

  parent_groups = {
    linux          = [for role, entry in local.catalogue : entry.group if entry.os == "linux"]
    windows        = [for role, entry in local.catalogue : entry.group if entry.os == "windows"]
    backup_clients = [for role in local.backup_clients : local.catalogue[role].group]
    domain         = [for role in local.domain_roles : local.catalogue[role].group]
  }
}

resource "local_file" "inventory" {
  filename        = "${path.module}/../ansible/inventory/aws/${local.name}.yml"
  file_permission = "0600"

  content = yamlencode({
    all = {
      vars = {
        platform               = "aws"
        demo_name              = local.name
        demo_password          = var.demo_password
        dns_suffix             = var.dns_suffix
        bastion_ip             = local.bastion_ip
        ssh_private_key        = local.ssh_private_key
        aws_profile            = var.aws_profile
        installers_bucket      = var.installers_bucket
        installers_files       = var.installers
        sharepoint_product_key = var.sharepoint_product_key
        web_pages              = local.pages
        letsencrypt_staging    = var.letsencrypt_staging
        # This name, because ansible/group_vars/all.yml beats every inventory.
        vault_tailscale_authkey = var.tailscale_authkey
      }
      children = merge(
        local.role_hosts,
        { for parent, groups in local.parent_groups : parent => { children = { for group in groups : group => {} } } },
      )
    }
  })
}
