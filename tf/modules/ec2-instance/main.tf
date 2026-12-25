# The servers of one role: instances, extra disks, public addresses, EFA.
locals {
  servers = toset(var.names)
  efa     = var.efa ? local.servers : toset([])
  # An interface created apart gets no automatic public address, so EFA servers need a fixed one.
  elastic = var.public_ip == "elastic" || var.efa ? local.servers : toset([])

  disks = merge([
    for server in var.names : {
      # Letters follow the alphabetical order of the disk names: f, g, h...
      for index, disk in keys(var.disks) : "${server}/${disk}" => {
        server = server
        size   = var.disks[disk]
        device = "/dev/sd${substr("fghijklmnop", index, 1)}"
      }
    }
  ]...)
}

data "aws_ec2_instance_type" "this" {
  instance_type = var.instance_type

  lifecycle {
    postcondition {
      condition     = !var.efa || self.efa_supported
      error_message = "${var.instance_type} does not support EFA."
    }
  }
}

resource "aws_instance" "this" {
  for_each = local.servers

  ami                         = var.ami
  instance_type               = var.instance_type
  key_name                    = var.key_name
  user_data                   = var.user_data[each.key]
  placement_group             = var.efa ? aws_placement_group.efa[0].name : null
  subnet_id                   = var.efa ? null : var.subnet_id
  vpc_security_group_ids      = var.efa ? null : var.security_group_ids
  associate_public_ip_address = var.efa ? null : var.public_ip != "none"

  dynamic "primary_network_interface" {
    for_each = var.efa ? [aws_network_interface.efa[each.key].id] : []
    content {
      network_interface_id = primary_network_interface.value
    }
  }

  metadata_options {
    http_tokens = "required"
  }

  root_block_device {
    encrypted   = true
    volume_type = "gp3"
    volume_size = var.root_gb
  }

  tags = { Name = "${var.demo}-${each.key}", Role = var.role }

  # A newer vendor image or boot script must not make a later build replace a running server. Nor must a server that was
  # only stopped: it has no public address any more, and the provider would want a new one.
  lifecycle {
    ignore_changes = [ami, user_data, associate_public_ip_address]
  }
}

resource "aws_ebs_volume" "this" {
  for_each = local.disks

  availability_zone = aws_instance.this[each.value.server].availability_zone
  size              = each.value.size
  type              = "gp3"
  encrypted         = true

  tags = { Name = "${var.demo}-${each.key}", Role = var.role }
}

resource "aws_volume_attachment" "this" {
  for_each = local.disks

  device_name = each.value.device
  volume_id   = aws_ebs_volume.this[each.key].id
  instance_id = aws_instance.this[each.value.server].id
  # A mounted disk would otherwise block the destroy.
  stop_instance_before_detaching = true
}

resource "aws_eip" "this" {
  for_each = local.elastic

  domain            = "vpc"
  instance          = var.efa ? null : aws_instance.this[each.key].id
  network_interface = var.efa ? aws_network_interface.efa[each.key].id : null

  tags = { Name = "${var.demo}-${each.key}" }
}

resource "aws_placement_group" "efa" {
  count = var.efa ? 1 : 0

  name     = "${var.demo}-${var.role}-efa"
  strategy = "cluster"
}

resource "aws_network_interface" "efa" {
  for_each = local.efa

  subnet_id       = var.subnet_id
  security_groups = var.security_group_ids
  interface_type  = "efa"

  tags = { Name = "${var.demo}-${each.key}-efa" }
}
