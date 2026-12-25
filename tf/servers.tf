data "aws_ami" "this" {
  for_each = toset([for role in values(local.catalogue) : role.image])

  most_recent = true
  owners      = [local.versions.images[each.key].owner]

  filter {
    name   = "name"
    values = [local.versions.images[each.key].name]
  }

  filter {
    name   = "architecture"
    values = ["x86_64"]
  }
}

locals {
  ssh_public_key  = pathexpand(var.ssh_public_key_path)
  ssh_private_key = abspath(trimsuffix(local.ssh_public_key, ".pub"))
}

resource "aws_key_pair" "main" {
  key_name   = local.name
  public_key = file(local.ssh_public_key)
}

locals {
  boot_scripts = {
    windows = "${path.module}/templates/windows.ps1.tftpl"
    linux   = "${path.module}/templates/linux.yaml.tftpl"
  }

  user_data = {
    for role, entry in local.catalogue : role => {
      for name in entry.names : name => templatefile(local.boot_scripts[entry.os], { name = name, password = var.demo_password })
    }
  }
}

# Windows takes its password at its first start only. Made before the servers: it also counts when a first build stopped halfway.
resource "terraform_data" "first_password" {
  input = var.demo_password

  lifecycle {
    ignore_changes = [input]

    postcondition {
      condition     = self.output == var.demo_password
      error_message = "demo_password changed, but Windows servers keep the first one. Put it back, or destroy the demo first."
    }
  }
}

module "servers" {
  source   = "./modules/ec2-instance"
  for_each = local.catalogue

  demo               = local.name
  role               = each.key
  names              = each.value.names
  ami                = data.aws_ami.this[each.value.image].id
  instance_type      = each.value.size
  root_gb            = each.value.root_gb
  disks              = each.value.disks
  public_ip          = each.value.public_ip
  efa                = each.value.efa
  subnet_id          = aws_subnet.this[each.value.subnet].id
  security_group_ids = [for group in local.server_groups[each.key] : aws_security_group.this[group].id]
  # Windows is reached with the demo password: EC2 restricts the key types it accepts there.
  key_name  = each.value.os == "linux" ? aws_key_pair.main.key_name : null
  user_data = local.user_data[each.key]

  # Boot scripts and package installs need the way out; on destroy, it goes last.
  depends_on = [aws_route_table_association.this, aws_vpc_security_group_egress_rule.all, terraform_data.first_password]
}
