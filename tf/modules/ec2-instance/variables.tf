variable "demo" {
  type        = string
  description = "Prefix of every name."
}

variable "role" {
  type = string
}

variable "names" {
  type        = list(string)
  description = "One server per name."
}

variable "ami" {
  type = string
}

variable "instance_type" {
  type = string
}

variable "root_gb" {
  type = number
}

variable "disks" {
  type        = map(number)
  description = "Extra disks of each server: name to size in GB."
}

variable "public_ip" {
  type        = string
  description = "none, auto (changes when the server stops) or elastic (fixed)."
}

variable "efa" {
  type        = bool
  description = "EFA interface as primary interface, in one placement group."
}

variable "subnet_id" {
  type = string
}

variable "security_group_ids" {
  type = list(string)
}

variable "key_name" {
  type        = string
  description = "EC2 key pair, null for none."
}

variable "user_data" {
  type        = map(string)
  description = "Boot script of each server."
}
