output "servers" {
  description = "Servers in the order of their names. public_ip is null for a private server."
  value = [
    for name in var.names : {
      name          = name
      instance_type = aws_instance.this[name].instance_type
      private_ip    = var.efa ? aws_network_interface.efa[name].private_ip : aws_instance.this[name].private_ip
      public_ip = (
        contains(local.elastic, name) ? aws_eip.this[name].public_ip :
        var.public_ip == "auto" ? aws_instance.this[name].public_ip : null
      )
      disks = { for disk in keys(var.disks) : disk => aws_ebs_volume.this["${name}/${disk}"].id }
    }
  ]
}

output "shape" {
  description = "Size of one server, as AWS describes the type."
  value = {
    vcpus     = data.aws_ec2_instance_type.this.default_vcpus
    threads   = data.aws_ec2_instance_type.this.default_threads_per_core
    memory_mb = data.aws_ec2_instance_type.this.memory_size
  }
}

output "disks" {
  value = { for name, volume in aws_ebs_volume.this : name => volume.size }
}

output "root_gb" {
  value = var.root_gb
}

output "public" {
  value = var.public_ip != "none"
}

output "elastic_ips" {
  value = length(aws_eip.this)
}

output "efa_interfaces" {
  value = length(aws_network_interface.efa)
}

output "images" {
  value = { for name, instance in aws_instance.this : name => instance.ami }
}

output "key_name" {
  value = var.key_name
}
