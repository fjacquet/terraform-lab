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

run "empty" {
  command = plan

  assert {
    condition     = length(aws_subnet.this) == 0 && length(aws_nat_gateway.this) == 0
    error_message = "an empty demo has no subnet and no NAT"
  }

  assert {
    condition     = aws_vpc.main.cidr_block == "10.0.0.0/16"
    error_message = "one VPC"
  }
}

run "hpc_only" {
  command = plan

  variables {
    roles = { hpc-compute = 3 }
  }

  assert {
    condition     = { for name, subnet in aws_subnet.this : name => subnet.cidr_block } == { hpc = "10.0.0.0/24" }
    error_message = "HPC keeps its subnet"
  }

  assert {
    condition     = length(aws_nat_gateway.this) == 0
    error_message = "an HPC-only demo does not pay for NAT"
  }
}

run "sql" {
  command = plan

  variables {
    roles = { sql = 1 }
  }

  assert {
    condition     = { for name, subnet in aws_subnet.this : name => subnet.cidr_block } == { back = "10.0.51.0/24", mgmt = "10.0.11.0/24" }
    error_message = "private servers and the public subnet that serves them"
  }

  assert {
    condition     = length(aws_nat_gateway.this) == 1
    error_message = "private servers need NAT"
  }
}

run "sql_and_hpc" {
  command = plan

  variables {
    roles = { sql = 1, hpc-compute = 1 }
  }

  assert {
    condition     = toset(keys(aws_subnet.this)) == toset(["back", "mgmt", "hpc"])
    error_message = "both live in one VPC"
  }
}
