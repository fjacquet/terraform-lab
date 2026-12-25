# One entrance for every web page: Traefik on the server of guacamole, with a Let's Encrypt certificate per page.
locals {
  # sslip.io answers <anything>.<ip-with-dashes>.sslip.io with that address: no DNS zone needed.
  pages_domain = var.public_dns_id != "" ? "${local.name}.${var.dns_suffix}" : "${replace(coalesce(local.bastion_ip, "0.0.0.0"), ".", "-")}.sslip.io"

  pages = [
    for role, entry in local.catalogue : {
      name = role
      host = "${role}.${local.pages_domain}"
      url  = "${entry.web[0]}://${role == "guacamole" ? "127.0.0.1" : module.servers[role].servers[0].private_ip}:${entry.web[1]}"
    } if entry.web != null
  ]
}

resource "aws_route53_record" "pages" {
  for_each = var.public_dns_id == "" ? toset([]) : toset([for role, entry in local.catalogue : role if entry.web != null])

  zone_id = var.public_dns_id
  name    = "${each.key}.${local.name}.${var.dns_suffix}"
  type    = "A"
  ttl     = 60
  records = [local.bastion_ip]
}
