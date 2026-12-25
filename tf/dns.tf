locals {
  # Every server and alias, with the addresses it answers to. An alias points to the first server of its role.
  dns_names = merge([
    for role, entry in local.catalogue : merge(
      { for index, name in entry.names : name => { role = role, index = index } },
      { for alias in entry.aliases : alias => { role = role, index = 0 } },
    )
  ]...)
}

# force_destroy: Windows servers may have registered names of their own.
resource "aws_route53_zone" "private" {
  count = local.has_private ? 1 : 0

  name          = var.dns_suffix
  force_destroy = true

  vpc {
    vpc_id = aws_vpc.main.id
  }
}

resource "aws_route53_record" "private" {
  for_each = local.has_private ? local.dns_names : {}

  zone_id = aws_route53_zone.private[0].zone_id
  name    = "${each.key}.${var.dns_suffix}"
  type    = "A"
  ttl     = 300
  records = [module.servers[each.value.role].servers[each.value.index].private_ip]
}

# Its name can differ from dns_suffix, which is also the Windows domain.
data "aws_route53_zone" "public" {
  count = var.public_dns_id == "" ? 0 : 1

  zone_id = var.public_dns_id
}

locals {
  public_domain = one([for zone in data.aws_route53_zone.public : "${local.name}.${trimsuffix(zone.name, ".")}"])
}

# The public zone is never managed here, only referenced. The demo name keeps two demos apart.
resource "aws_route53_record" "public" {
  for_each = var.public_dns_id == "" ? {} : {
    for name, target in local.dns_names : name => target if local.catalogue[target.role].public_ip != "none"
  }

  zone_id = var.public_dns_id
  name    = "${each.key}.${local.public_domain}"
  type    = "A"
  ttl     = 300
  records = [module.servers[each.value.role].servers[each.value.index].public_ip]
}
