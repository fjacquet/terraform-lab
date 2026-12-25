# Everything a settings file (demos/<name>.tfvars) can contain.

variable "customer" {
  type        = string
  description = "Customer the demo is for: lower-case letters, digits and dashes."

  validation {
    condition     = can(regex("^[a-z0-9-]{1,20}$", var.customer))
    error_message = "customer must be 1 to 20 lower-case letters, digits or dashes."
  }
}

variable "owner" {
  type        = string
  description = "Who answers for this demo (tag)."
}

variable "expires" {
  type        = string
  description = "Date after which the demo should be gone, YYYY-MM-DD. A tag only: nothing is destroyed automatically."

  validation {
    condition     = can(formatdate("YYYY", "${var.expires}T00:00:00Z"))
    error_message = "expires must be a date, YYYY-MM-DD."
  }
}

variable "allowed_ips" {
  type        = list(string)
  description = "IPv4 ranges that can reach the demo, for example [\"203.0.113.4/32\"]."

  # Prefix of 16 or longer: no huge slice of the Internet can reach a server.
  validation {
    condition = length(var.allowed_ips) > 0 && alltrue([
      for cidr in var.allowed_ips :
      can(regex("^[0-9.]+/[0-9]+$", cidr)) && can(cidrnetmask(cidr)) && try(tonumber(split("/", cidr)[1]), 0) >= 16
    ])
    error_message = "allowed_ips needs at least one IPv4 range with a prefix of /16 or longer, for example 203.0.113.4/32."
  }
}

variable "roles" {
  type        = map(number)
  default     = {}
  description = "Role to number of servers. What a role needs comes along."

  validation {
    condition     = alltrue([for role in keys(var.roles) : contains(keys(local.described), role)])
    error_message = "Unknown role: ${join(", ", setsubtract(keys(var.roles), keys(local.described)))}. See docs/roles.md."
  }

  validation {
    condition     = lookup(var.roles, "hpc-login", 0) == 0 || lookup(var.roles, "hpc-compute", 0) > 0
    error_message = "hpc-login does nothing alone: ask for hpc-compute, the login comes along."
  }

  validation {
    condition     = lookup(var.roles, "sofs", 0) != 1
    error_message = "sofs is a cluster: ask for 2 or 3 servers."
  }

  validation {
    condition     = alltrue([for count in values(var.roles) : count >= 0 && floor(count) == count])
    error_message = "The number of servers of a role must be a whole number, 0 or more."
  }

  validation {
    condition = alltrue([
      for role, count in var.roles : count <= try(length(local.described[role].names), count)
    ])
    error_message = join(" ", [
      for role, count in var.roles : "${role} is limited to ${length(local.described[role].names)} servers."
      if count > try(length(local.described[role].names), count)
    ])
  }
}

variable "instance_types" {
  type        = map(string)
  default     = {}
  description = "Role to EC2 instance type, instead of the one in the catalogue."

  validation {
    condition     = alltrue([for role in keys(var.instance_types) : contains(keys(local.described), role)])
    error_message = "instance_types names a role that is not in the catalogue."
  }
}

variable "disk_sizes" {
  type        = map(map(number))
  default     = {}
  description = "Role to disk to size in GB, instead of the catalogue. The system disk is called root."

  validation {
    condition = alltrue(flatten([
      for role, disks in var.disk_sizes : [
        for disk, size in disks :
        contains(concat(["root"], keys(try(local.described[role].disks, {}))), disk) && size >= 8 && size <= 16384
      ]
    ]))
    error_message = "disk_sizes accepts root and the disks of the role in the catalogue, from 8 to 16384 GB."
  }
}

variable "images" {
  type        = map(string)
  default     = {}
  description = "Role to image key of versions.yaml, instead of the one in the catalogue."

  validation {
    condition     = alltrue([for image in values(var.images) : contains(keys(local.versions.images), image)])
    error_message = "images must use the image keys of versions.yaml."
  }
}

variable "efa_roles" {
  type        = set(string)
  default     = []
  description = "Roles whose servers get an EFA interface in one placement group. Set their type in instance_types."

  # Types without GPU that support EFA: keeps the bill in check.
  validation {
    condition = alltrue([
      for role in var.efa_roles :
      contains(["c5n.9xlarge", "c5n.18xlarge", "m5zn.12xlarge"], lookup(var.instance_types, role, ""))
    ])
    error_message = "A role in efa_roles needs instance_types set to c5n.9xlarge, c5n.18xlarge or m5zn.12xlarge."
  }
}

variable "demo_password" {
  type        = string
  default     = "NotS0S3cr3t!"
  description = "The one password of the demo. Public in git: use it nowhere else."

  # These characters mean something in the Windows boot script, the inventory, systemd (% and \) or Grafana (# and ;).
  # Windows refuses an account whose password has fewer than three kinds of characters.
  validation {
    condition = length([
      for kind in ["[a-z]", "[A-Z]", "[0-9]", "[^a-zA-Z0-9]"] : kind if can(regex(kind, var.demo_password))
    ]) >= 3
    error_message = "demo_password needs three of: lower case, upper case, digit, other character."
  }

  validation {
    condition     = length(var.demo_password) >= 12 && !can(regex("['\"$` %\\\\#;]", var.demo_password))
    error_message = "demo_password needs 12 characters or more, without quotes, spaces, $, %, #, ;, backticks or backslashes."
  }
}

variable "ssh_public_key_path" {
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
  description = "SSH public key installed on the Linux servers, Ed25519 or RSA. The private key is the same path without .pub."

  validation {
    condition     = endswith(var.ssh_public_key_path, ".pub") && fileexists(pathexpand(var.ssh_public_key_path))
    error_message = "ssh_public_key_path must be an existing .pub file."
  }
}

variable "aws_region" {
  type    = string
  default = "eu-west-1"
}

variable "aws_profile" {
  type    = string
  default = "default"
}

variable "dns_suffix" {
  type        = string
  default     = "ez-lab.xyz"
  description = "Private DNS zone and Active Directory domain."
}

variable "public_dns_id" {
  type        = string
  default     = ""
  description = "Existing public Route 53 zone, referenced only. Empty: no public DNS names."
}

variable "create_buckets" {
  type        = bool
  default     = false
  description = "Create the install, backup and logs S3 buckets."
}

variable "installers" {
  type        = map(string)
  default     = {}
  description = "Product to file in installers_bucket, for products only the vendor's customers can download."

  validation {
    condition     = length(setsubtract(local.needed_installers, keys(var.installers))) == 0
    error_message = "Set installers for: ${join(", ", setsubtract(local.needed_installers, keys(var.installers)))}. See docs/prepare-a-demo.md."
  }
}

variable "installers_bucket" {
  type        = string
  default     = "installers-fja"
  description = "Private S3 bucket holding the installers."
}

variable "sharepoint_product_key" {
  type        = string
  default     = ""
  description = "SharePoint does not install without one, trial keys included."

  validation {
    condition     = !contains(keys(local.roles), "sharepoint") || can(regex("^([A-Z0-9]{5}-){4}[A-Z0-9]{5}$", var.sharepoint_product_key))
    error_message = "sharepoint needs sharepoint_product_key, five groups of five characters."
  }
}

variable "tailscale_authkey" {
  type        = string
  default     = ""
  sensitive   = true
  description = "HPC only: Tailscale key for the login server. Empty: no Tailscale."
}

variable "letsencrypt_staging" {
  type        = bool
  default     = false
  description = "Test certificates, which browsers warn about. Only useful when Let's Encrypt refuses more real ones."
}
