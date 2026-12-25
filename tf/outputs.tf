output "playbooks" {
  description = "Playbooks of this demo, in the order of the catalogue."
  value       = distinct([for item in sort([for role in values(local.catalogue) : format("%03d|%s", role.order, role.playbook)]) : split("|", item)[1]])
}

output "bastion_ip" {
  description = "Public address of the server that leads to the private ones, null when there is none."
  value       = local.bastion_ip
}

output "needs_tunnel" {
  description = "True when a Windows server has no public address."
  value       = anytrue([for role in values(local.catalogue) : role.os == "windows" && role.public_ip == "none"])
}

output "access" {
  description = "What to open during the demo."
  value = merge(
    { for page in local.pages : page.name => "https://${page.host}/" if page.name != "guacamole" },
    { for page in local.pages : "Guacamole" => "https://${page.host}/guacamole/" if page.name == "guacamole" },
    { for ip in compact([try(module.servers["hpc-login"].servers[0].public_ip, null)]) : "Grafana" => "https://${replace(ip, ".", "-")}.sslip.io" },
    { for ip in compact([try(module.servers["hpc-login"].servers[0].public_ip, null)]) : "HPC login" => "ssh ubuntu@${ip}" },
  )
}

output "ssh_private_key" {
  description = "Path of the private key, never its content."
  value       = local.ssh_private_key
}
