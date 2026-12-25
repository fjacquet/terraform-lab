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

run "first_build" {
  command = apply

  variables {
    roles = { guacamole = 1 }
  }
}

run "newer_image" {
  command = plan

  variables {
    roles = { guacamole = 1 }
  }

  override_data {
    target = data.aws_ami.this["debian"]
    values = {
      id = "ami-0123456789abcdef0"
    }
  }

  assert {
    condition     = module.servers["guacamole"].images["guacamole-0"] != "ami-0123456789abcdef0"
    error_message = "a newer vendor image must not replace running servers"
  }
}

# Windows servers get their password at their first start only.
run "other_password" {
  command = plan

  variables {
    roles         = { guacamole = 1 }
    demo_password = "An0therOne!!"
  }

  expect_failures = [terraform_data.first_password]
}
