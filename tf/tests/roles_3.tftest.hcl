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

run "dhcp" {
  command = plan

  variables {
    roles = { dhcp = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}

run "ipam" {
  command = plan

  variables {
    roles = { ipam = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}

run "wac" {
  command = plan

  variables {
    roles = { wac = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}

run "da" {
  command = plan

  variables {
    roles = { da = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}

run "pki_crl" {
  command = plan

  variables {
    roles = { pki-crl = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}

run "rdsh" {
  command = plan

  variables {
    roles = { rdsh = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}

run "exchange" {
  command = plan

  variables {
    roles = { exchange = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}

run "vault" {
  command = plan

  variables {
    roles = { vault = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}

run "simpana" {
  command = plan

  variables {
    roles = { simpana = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}

run "hpc_compute" {
  command = plan

  variables {
    roles = { hpc-compute = 1 }
  }

  assert {
    condition     = length(flatten([for role in module.servers : role.servers])) == sum(values(local.roles))
    error_message = "one server per selected role"
  }
}
