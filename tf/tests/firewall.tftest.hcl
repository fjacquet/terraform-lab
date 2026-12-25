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

run "only_selected" {
  command = plan

  variables {
    roles = { hpc-compute = 1 }
  }

  assert {
    condition     = toset(keys(aws_security_group.this)) == toset(["hpc-login", "hpc-compute", "linux"])
    error_message = "an unselected role has no firewall group"
  }
}

run "no_backup_groups" {
  command = plan

  variables {
    roles = { sql = 1 }
  }

  assert {
    condition     = !anytrue([for name in keys(aws_security_group.this) : strcontains(name, "simpana") || strcontains(name, "nbu")])
    error_message = "backup rules exist only with a backup role"
  }
}

run "backup_clients" {
  command = plan

  variables {
    roles = { sql = 1, simpana = 1 }
  }

  assert {
    condition     = alltrue([for role, groups in local.server_groups : contains(groups, "simpana-client") if role != "simpana"])
    error_message = "every other server is a client of the selected backup"
  }
}

run "every_role" {
  command = plan

  variables {
    roles = { guacamole = 1, dc = 1, dhcp = 1, fs = 1, sofs = 2, ipam = 1, nps = 1, mgmt = 1, wac = 1, wds = 1, wsus = 1, da = 1, pki-rca = 1, pki-ica = 1, pki-crl = 1, pki-ndes = 1, adfs = 1, rdsh = 1, sql = 1, sharepoint = 1, exchange = 1, glpi = 1, redis = 1, vault = 1, bsd = 1, oracle = 1, simpana = 1, nbu = 1, hpc-login = 1, hpc-compute = 1 }
  }

  assert {
    condition     = alltrue([for groups in values(local.server_groups) : length(groups) <= 5])
    error_message = "AWS allows five groups per interface"
  }

  assert {
    condition     = [for rule in values(aws_vpc_security_group_ingress_rule.this) : "${rule.ip_protocol}/${rule.from_port}-${rule.to_port}" if rule.cidr_ipv4 == "0.0.0.0/0"] == ["tcp/80-80", "tcp/80-80"]
    error_message = "only port 80 of the two entrances is open to everyone, for certificates"
  }

  assert {
    condition     = alltrue([for groups in [for name in keys(aws_security_group.this) : [for rule in local.rules : rule if rule.group == name]] : length(groups) <= 60])
    error_message = "AWS allows 60 rules per group"
  }
}

run "backup_skips_hpc" {
  command = plan

  variables {
    roles = { nbu = 1, hpc-compute = 1 }
  }

  assert {
    condition     = !contains(local.server_groups["hpc-compute"], "nbu-client") && contains(local.server_groups["guacamole"], "nbu-client")
    error_message = "only servers with an agent open its ports"
  }
}

run "me" {
  command = plan

  variables {
    roles       = { guacamole = 1 }
    allowed_ips = ["203.0.113.7/32", "198.51.100.0/24"]
  }

  assert {
    condition     = toset([for rule in values(aws_vpc_security_group_ingress_rule.this) : rule.cidr_ipv4 if rule.from_port == 22 && rule.cidr_ipv4 != null]) == toset(["203.0.113.7/32", "198.51.100.0/24"])
    error_message = "port 22 is open to each allowed address only"
  }

  assert {
    condition     = toset([for rule in values(aws_vpc_security_group_ingress_rule.this) : rule.cidr_ipv4 if rule.from_port == 443 && rule.cidr_ipv4 != null]) == toset(["203.0.113.7/32", "198.51.100.0/24"])
    error_message = "port 443 is open to each allowed address only"
  }
}

run "unselected_source" {
  command = plan

  variables {
    roles = { hpc-compute = 1 }
  }

  assert {
    condition     = !anytrue([for rule in local.rules : rule.source == "guacamole"])
    error_message = "a rule from an unselected role is skipped"
  }
}

run "domain_members" {
  command = plan

  variables {
    roles = { sql = 1, wac = 1 }
  }

  assert {
    condition     = toset([for role, groups in local.server_groups : role if contains(groups, "domain")]) == toset(["sql", "dc"])
    error_message = "only roles that need the domain are in it"
  }
}
