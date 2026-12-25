# Offline: the aws provider is mocked, nothing reaches AWS. Run: tofu -chdir=tf test
mock_provider "aws" {
  mock_data "aws_ec2_instance_type" {
    defaults = {
      default_vcpus            = 4
      default_cores            = 4
      default_threads_per_core = 1
      memory_size              = 16384
      efa_supported            = false
    }
  }
  mock_data "aws_route53_zone" {
    defaults = { name = "ez-lab.xyz" }
  }
}

# No file is written, even by an apply.
mock_provider "local" {}

variables {
  customer            = "acme"
  owner               = "test"
  expires             = "2027-12-31"
  allowed_ips         = ["203.0.113.7/32"]
  ssh_public_key_path = "../tests/fixtures/id.pub"

  # Files the vendors only give to their customers.
  installers = {
    exchange = "ex.iso", sharepoint = "sp.iso"
    nbu      = "nbu.tar.gz", nbu-linux = "clients2.tar.gz", nbu-windows = "win.zip"
    simpana  = "cv.zip", simpana-linux = "cv.tar", simpana-windows = "cvwin.zip"
  }
  sharepoint_product_key = "AAAAA-BBBBB-CCCCC-DDDDD-EEEEE"
}

run "empty" {
  command = plan

  assert {
    condition     = length(module.servers) == 0
    error_message = "no role, no server"
  }
}

run "names" {
  command = plan

  variables {
    roles = { hpc-compute = 2, dhcp = 1 }
  }

  assert {
    condition     = toset(flatten([for role in module.servers : [for server in role.servers : server.name]])) == toset(["login", "c1", "c2", "dhcp-0", "dc-0", "guacamole-0"])
    error_message = "server names"
  }
}

run "disks" {
  command = plan

  variables {
    roles = { nbu = 1 }
  }

  assert {
    condition     = module.servers["nbu"].disks == { "nbu-0/backups" = 500, "nbu-0/openv" = 50 }
    error_message = "disks of the catalogue"
  }
}

run "disk_sizes" {
  command = plan

  variables {
    roles      = { nbu = 1 }
    disk_sizes = { nbu = { backups = 200, root = 120 } }
  }

  assert {
    condition     = module.servers["nbu"].disks == { "nbu-0/backups" = 200, "nbu-0/openv" = 50 }
    error_message = "only the given disk changes"
  }

  assert {
    condition     = module.servers["nbu"].root_gb == 120
    error_message = "system disk"
  }
}

run "hpc_root_disk" {
  command = plan

  variables {
    roles = { hpc-compute = 1 }
  }

  assert {
    condition     = module.servers["hpc-login"].root_gb == 100 && module.servers["hpc-compute"].root_gb == 100
    error_message = "the WGS data needs 100 GB"
  }
}

run "size_override" {
  command = plan

  variables {
    roles          = { sql = 1 }
    instance_types = { sql = "m7i.xlarge" }
  }

  assert {
    condition     = module.servers["sql"].servers[0].instance_type == "m7i.xlarge" && module.servers["dc"].servers[0].instance_type == "t3.medium"
    error_message = "only sql changes"
  }
}

run "public_ips" {
  command = plan

  variables {
    roles = { sql = 1, mgmt = 1, hpc-compute = 2 }
  }

  assert {
    condition     = toset([for role, servers in module.servers : role if servers.elastic_ips > 0]) == toset(["guacamole", "mgmt", "hpc-login"])
    error_message = "fixed public addresses"
  }

  assert {
    condition     = alltrue([for server in module.servers["sql"].servers : server.public_ip == null])
    error_message = "sql is private"
  }

  assert {
    condition     = module.servers["hpc-compute"].public && !module.servers["sql"].public
    error_message = "compute nodes reach the package mirrors directly"
  }
}

run "efa_off" {
  command = plan

  variables {
    roles = { hpc-compute = 2 }
  }

  assert {
    condition     = module.servers["hpc-compute"].efa_interfaces == 0
    error_message = "no EFA unless asked"
  }
}

run "efa_on" {
  command = apply

  variables {
    roles          = { hpc-compute = 2 }
    efa_roles      = ["hpc-compute"]
    instance_types = { hpc-compute = "c5n.9xlarge" }
  }

  override_data {
    target = module.servers["hpc-compute"].data.aws_ec2_instance_type.this
    values = {
      default_vcpus            = 36
      default_cores            = 18
      default_threads_per_core = 2
      memory_size              = 98304
      efa_supported            = true
    }
  }

  assert {
    condition     = module.servers["hpc-compute"].efa_interfaces == 2 && module.servers["hpc-compute"].elastic_ips == 2
    error_message = "each EFA node has its interface and a public address"
  }

  assert {
    condition     = length(aws_vpc_security_group_egress_rule.efa) == 1 && alltrue([for rule in aws_vpc_security_group_egress_rule.efa : rule.referenced_security_group_id == rule.security_group_id && rule.ip_protocol == "-1"])
    error_message = "EFA traffic only leaves towards a named group, never towards a range"
  }

  assert {
    condition     = module.servers["hpc-login"].servers[0].instance_type == "m7a.xlarge"
    error_message = "the login keeps its type"
  }
}

run "public_dns_off" {
  command = plan

  variables {
    roles = { guacamole = 1 }
  }

  assert {
    condition     = length(aws_route53_record.public) == 0
    error_message = "no public name without a public zone"
  }
}

run "public_dns_on" {
  command = plan

  variables {
    roles         = { guacamole = 1 }
    public_dns_id = "Z123"
  }

  assert {
    condition     = toset([for record in aws_route53_record.public : record.name]) == toset(["guacamole-0.default.ez-lab.xyz", "bastion.default.ez-lab.xyz"])
    error_message = "public names carry the demo name"
  }

  assert {
    condition     = alltrue([for record in aws_route53_record.public : record.zone_id == "Z123"])
    error_message = "the existing zone is used"
  }
}

run "private_dns" {
  command = plan

  variables {
    roles = { pki-crl = 1 }
  }

  assert {
    condition     = length(setintersection([for record in aws_route53_record.private : record.name], ["pki.ez-lab.xyz", "pki-crl-0.ez-lab.xyz"])) == 2
    error_message = "servers and aliases"
  }
}

run "windows_boot" {
  command = plan

  variables {
    roles = { dc = 1 }
  }

  assert {
    condition     = strcontains(local.user_data["dc"]["dc-0"], "dc-0") && strcontains(local.user_data["dc"]["dc-0"], var.demo_password)
    error_message = "name and password are passed in"
  }

  assert {
    condition     = !strcontains(local.user_data["dc"]["dc-0"], "169.254.169.254") && !can(regex("https?://", lower(local.user_data["dc"]["dc-0"])))
    error_message = "nothing is downloaded at boot"
  }
}

run "ssh_key" {
  command = plan

  variables {
    roles               = { dc = 1 }
    ssh_public_key_path = "../tests/fixtures/id.pub"
  }

  assert {
    condition     = module.servers["dc"].key_name == null && module.servers["guacamole"].key_name == "default"
    error_message = "Windows gets the demo password, not an SSH key: EC2 restricts key types there"
  }
}

run "linux_boot" {
  command = plan

  variables {
    roles = { hpc-compute = 1 }
  }

  assert {
    condition     = yamldecode(local.user_data["hpc-compute"]["c1"]).hostname == "c1"
    error_message = "cloud-init sets the name"
  }
}

run "buckets_off" {
  command = plan

  variables {
    roles = { dc = 1 }
  }

  assert {
    condition     = length(aws_s3_bucket.this) == 0
    error_message = "no bucket by default"
  }
}

run "buckets_on" {
  command = plan

  variables {
    create_buckets = true
  }

  assert {
    condition     = length(aws_s3_bucket.this) == 3 && alltrue([for bucket in aws_s3_bucket.this : bucket.force_destroy])
    error_message = "three buckets that destroy can remove"
  }
}
