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

run "nothing_selected" {
  command = plan

  assert {
    condition     = length(local.roles) == 0
    error_message = "no role by default"
  }
}

run "zero_is_not_selected" {
  command = plan

  variables {
    roles = { sql = 0 }
  }

  assert {
    condition     = length(local.roles) == 0
    error_message = "0 means not selected, needs included"
  }
}

run "sql_brings_the_domain" {
  command = plan

  variables {
    roles = { sql = 1 }
  }

  assert {
    condition     = local.roles == tomap({ sql = 1, dc = 1, guacamole = 1 })
    error_message = "sql needs dc, which needs guacamole"
  }
}

run "requested_count_wins" {
  command = plan

  variables {
    roles = { sql = 1, dc = 2 }
  }

  assert {
    condition     = local.roles.dc == 2
    error_message = "a need must not lower a requested count"
  }
}

run "deep_chain" {
  command = plan

  variables {
    roles = { pki-ndes = 1 }
  }

  assert {
    condition     = toset(keys(local.roles)) == toset(["pki-ndes", "pki-ica", "pki-crl", "pki-rca", "dc", "guacamole"])
    error_message = "every level of needs is followed"
  }
}

run "compute_brings_login" {
  command = plan

  variables {
    roles = { hpc-compute = 3 }
  }

  assert {
    condition     = local.roles == tomap({ hpc-compute = 3, hpc-login = 1 })
    error_message = "compute nodes need their login"
  }
}

run "missing_installer" {
  command = plan

  variables {
    roles      = { exchange = 1 }
    installers = {}
  }

  expect_failures = [var.installers]
}

run "missing_linux_client" {
  command = plan

  variables {
    roles      = { nbu = 1 }
    installers = { nbu = "a" }
  }

  expect_failures = [var.installers]
}

run "no_windows_client_needed" {
  command = plan

  variables {
    roles      = { nbu = 1 }
    installers = { nbu = "a", nbu-linux = "b" }
  }

  assert {
    condition     = toset(local.needed_installers) == toset(["nbu", "nbu-linux"])
    error_message = "guacamole is the only client"
  }
}

run "missing_windows_client" {
  command = plan

  variables {
    roles      = { nbu = 1, dc = 1 }
    installers = { nbu = "a", nbu-linux = "b" }
  }

  expect_failures = [var.installers]
}

run "hpc_has_no_backup_client" {
  command = plan

  variables {
    roles = { nbu = 1, hpc-compute = 1, bsd = 1 }
  }

  assert {
    condition     = toset(local.backup_clients) == toset(["guacamole", "nbu"])
    error_message = "no agent on Ubuntu nor FreeBSD"
  }
}

run "installer_of_an_unselected_role" {
  command = plan

  variables {
    roles      = { oracle = 1 }
    installers = {}
  }

  assert {
    condition     = local.roles.oracle == 1
    error_message = "only selected roles need their file"
  }
}

run "sharepoint_without_key" {
  command = plan

  variables {
    roles                  = { sharepoint = 1 }
    sharepoint_product_key = ""
  }

  expect_failures = [var.sharepoint_product_key]
}

run "unknown_role" {
  command = plan

  variables {
    roles = { sqll = 1 }
  }

  expect_failures = [var.roles]
}

run "fraction" {
  command = plan

  variables {
    roles = { sql = 1.5 }
  }

  expect_failures = [var.roles]
}

run "too_many_compute" {
  command = plan

  variables {
    roles = { hpc-compute = 21 }
  }

  expect_failures = [var.roles]
}

run "two_logins" {
  command = plan

  variables {
    roles = { hpc-login = 2, hpc-compute = 1 }
  }

  expect_failures = [var.roles]
}

run "login_alone" {
  command = plan

  variables {
    roles = { hpc-login = 1 }
  }

  expect_failures = [var.roles]
}

run "weak_password" {
  command = plan

  variables {
    demo_password = "aaaaaaaaaaaaaa"
  }

  expect_failures = [var.demo_password]
}

run "cidr_slash_16" {
  command = plan

  variables {
    allowed_ips = ["198.51.0.0/16"]
  }
}

run "cidr_open_to_the_world" {
  command = plan

  variables {
    allowed_ips = ["0.0.0.0/0"]
  }

  expect_failures = [var.allowed_ips]
}

run "cidr_slash_8" {
  command = plan

  variables {
    allowed_ips = ["10.0.0.0/8"]
  }

  expect_failures = [var.allowed_ips]
}

run "cidr_ipv6" {
  command = plan

  variables {
    allowed_ips = ["2001:db8::/32"]
  }

  expect_failures = [var.allowed_ips]
}

run "cidr_garbage" {
  command = plan

  variables {
    allowed_ips = ["not-a-cidr"]
  }

  expect_failures = [var.allowed_ips]
}

run "cidr_empty_list" {
  command = plan

  variables {
    allowed_ips = []
  }

  expect_failures = [var.allowed_ips]
}

run "tiny_disk" {
  command = plan

  variables {
    disk_sizes = { hpc-login = { root = 4 } }
  }

  expect_failures = [var.disk_sizes]
}

run "unknown_disk" {
  command = plan

  variables {
    disk_sizes = { nbu = { backup = 200 } }
  }

  expect_failures = [var.disk_sizes]
}

run "gpu_efa" {
  command = plan

  variables {
    efa_roles      = ["hpc-compute"]
    instance_types = { hpc-compute = "p5.48xlarge" }
  }

  expect_failures = [var.efa_roles]
}

run "bad_customer" {
  command = plan

  variables {
    customer = "Acme Corp"
  }

  expect_failures = [var.customer]
}

run "bad_expiry" {
  command = plan

  variables {
    expires = "next week"
  }

  expect_failures = [var.expires]
}

run "password_breaking_the_boot_script" {
  command = plan

  variables {
    demo_password = "it's-a-long-one"
  }

  expect_failures = [var.demo_password]
}

run "password_with_percent" {
  command = plan

  variables {
    demo_password = "Secret%Host123"
  }

  expect_failures = [var.demo_password]
}

run "password_with_backslash" {
  command = plan

  variables {
    demo_password = "Secret\\Host123"
  }

  expect_failures = [var.demo_password]
}

run "password_with_hash" {
  command = plan

  variables {
    demo_password = "Secret#Host123"
  }

  expect_failures = [var.demo_password]
}

run "password_with_semicolon" {
  command = plan

  variables {
    demo_password = "Secret;Host123"
  }

  expect_failures = [var.demo_password]
}

# Storage Spaces Direct in virtual machines: two or three servers.
run "cluster_of_one" {
  command = plan

  variables {
    roles = { sofs = 1 }
  }

  expect_failures = [var.roles]
}

run "cluster_of_four" {
  command = plan

  variables {
    roles = { sofs = 4 }
  }

  expect_failures = [var.roles]
}

run "cluster_of_three" {
  command = plan

  variables {
    roles = { sofs = 3 }
  }

  assert {
    condition     = length(module.servers["sofs"].disks) == 6
    error_message = "two disks for the pool in each server"
  }
}
