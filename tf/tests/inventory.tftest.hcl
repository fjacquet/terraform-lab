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

run "hpc" {
  command = apply

  variables {
    roles = { hpc-compute = 2 }
  }

  assert {
    condition     = keys(yamldecode(local_file.inventory.content).all.children.login.hosts) == ["login"] && keys(yamldecode(local_file.inventory.content).all.children.compute.hosts) == ["c1", "c2"]
    error_message = "Slurm finds its groups and names"
  }

  assert {
    condition     = yamldecode(local_file.inventory.content).all.children.compute.hosts["c1"].vcpus == 4 && yamldecode(local_file.inventory.content).all.children.compute.hosts["c1"].threads == 1 && yamldecode(local_file.inventory.content).all.children.compute.hosts["c1"].memory_mb == 16384
    error_message = "the shape comes from AWS"
  }

  assert {
    condition     = yamldecode(local_file.inventory.content).all.children.compute.hosts["c1"].subnet_cidr == "10.0.0.0/24" && yamldecode(local_file.inventory.content).all.children.login.hosts["login"].ansible_user == "ubuntu"
    error_message = "host variables"
  }

  assert {
    condition     = yamldecode(local_file.inventory.content).all.children.compute.hosts["c1"].ansible_host == module.servers["hpc-compute"].servers[0].public_ip
    error_message = "a public server is reached directly"
  }

  assert {
    condition     = yamldecode(local_file.inventory.content).all.vars.platform == "aws" && yamldecode(local_file.inventory.content).all.vars.demo_password == var.demo_password
    error_message = "global variables"
  }

  assert {
    condition     = yamldecode(local_file.inventory.content).all.vars.ssh_private_key == abspath("../tests/fixtures/id")
    error_message = "the private key goes with the chosen public key"
  }

  assert {
    condition     = output.playbooks == tolist(["hpc.yml"])
    error_message = "login and compute share one playbook"
  }

  assert {
    condition     = output.bastion_ip == null && !output.needs_tunnel
    error_message = "no bastion in an HPC-only demo"
  }

  assert {
    condition     = output.access["Grafana"] == "https://${replace(module.servers["hpc-login"].servers[0].public_ip, ".", "-")}.sslip.io"
    error_message = "where to open Grafana"
  }
}

run "sql" {
  command = apply

  variables {
    roles = { sql = 1 }
  }

  assert {
    condition     = output.playbooks == tolist(["playbooks/guacamole.yml", "playbooks/dc.yml", "playbooks/sql.yml"])
    error_message = "catalogue order"
  }

  assert {
    condition     = module.servers["sql"].servers[0].name == "sql-0"
    error_message = "server names"
  }

  assert {
    condition     = output.needs_tunnel && output.bastion_ip == module.servers["guacamole"].servers[0].public_ip
    error_message = "private Windows servers are reached through the bastion"
  }

  assert {
    condition     = toset(keys(yamldecode(local_file.inventory.content).all.children.domain.children)) == toset(["dc", "sql"]) && toset(keys(yamldecode(local_file.inventory.content).all.children.windows.children)) == toset(["dc", "sql"]) && keys(yamldecode(local_file.inventory.content).all.children.linux.children) == ["guacamole"]
    error_message = "parent groups"
  }

  assert {
    condition     = yamldecode(local_file.inventory.content).all.children.sql.hosts["sql-0"].ansible_host == module.servers["sql"].servers[0].private_ip
    error_message = "a private server is reached by its private address"
  }

  assert {
    condition     = yamldecode(local_file.inventory.content).all.children.guacamole.hosts["guacamole-0"].aliases == ["bastion"] && length(yamldecode(local_file.inventory.content).all.children.sql.hosts["sql-0"].aliases) == 0
    error_message = "aliases go to the name server of the domain"
  }

  assert {
    condition     = output.access["Guacamole"] == "https://guacamole.${replace(module.servers["guacamole"].servers[0].public_ip, ".", "-")}.sslip.io/guacamole/"
    error_message = "where to open Guacamole"
  }
}

run "web" {
  command = apply

  variables {
    roles = { glpi = 1, wac = 1 }
  }

  assert {
    condition     = toset([for page in local.pages : page.name]) == toset(["guacamole", "glpi", "wac"])
    error_message = "every web page goes through the one entrance"
  }

  assert {
    condition     = one([for page in local.pages : page.url if page.name == "glpi"]) == "http://${module.servers["glpi"].servers[0].private_ip}:80"
    error_message = "to the private server"
  }

  assert {
    condition     = toset([for page in yamldecode(local_file.inventory.content).all.vars.web_pages : page.host]) == toset([for page in local.pages : page.host]) && yamldecode(local_file.inventory.content).all.vars.letsencrypt_staging == false
    error_message = "Ansible receives the pages and the kind of certificate"
  }

  assert {
    condition     = output.access["wac"] == "https://wac.${replace(output.bastion_ip, ".", "-")}.sslip.io/"
    error_message = "under a public name with a certificate"
  }
}

run "web_in_own_zone" {
  command = apply

  variables {
    roles         = { glpi = 1 }
    public_dns_id = "Z123"
  }

  # Not the name of the Windows domain.
  override_data {
    target = data.aws_route53_zone.public[0]
    values = { name = "customer.com" }
  }

  assert {
    condition     = output.access["glpi"] == "https://glpi.default.customer.com/"
    error_message = "own zone rather than sslip.io"
  }

  assert {
    condition     = one([for record in values(aws_route53_record.pages) : one(record.records) if record.name == "glpi.default.customer.com"]) == output.bastion_ip
    error_message = "its name leads to the entrance"
  }
}

run "disks" {
  command = apply

  variables {
    roles = { nbu = 1 }
  }

  assert {
    condition     = yamldecode(local_file.inventory.content).all.children.nbu.hosts["nbu-0"].disks == { for disk, volume in module.servers["nbu"].servers[0].disks : disk => volume } && keys(module.servers["nbu"].servers[0].disks) == ["backups", "openv"]
    error_message = "each disk is known by its volume, never by its size"
  }
}

run "empty" {
  command = plan

  assert {
    condition     = length(output.playbooks) == 0 && length(output.access) == 0 && output.bastion_ip == null
    error_message = "an empty demo plans"
  }
}
