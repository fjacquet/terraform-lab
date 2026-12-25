# Groups first and empty, rules afterwards and by name: no role depends on another one.
locals {
  ports = yamldecode(file("${path.module}/../ports.yaml")).ports

  server_groups = {
    for role, entry in local.catalogue : role => concat(
      [role, entry.os],
      contains(local.domain_roles, role) ? ["domain"] : [],
      [for backup in local.backups : "${backup}-client" if backup != role && contains(local.backup_clients, role)],
    )
  }

  groups       = toset(flatten(values(local.server_groups)))
  group_rules  = merge({ for role, entry in local.catalogue : role => entry.ports }, local.shared)
  source_cidrs = { me = var.allowed_ips, vpc = [local.vpc_cidr], world = ["0.0.0.0/0"] }

  # A source is a list of ranges, or a group. A group that is not in this demo gives no rule.
  rules = flatten([
    for group in local.groups : [
      for source, ports in local.group_rules[group] : [
        for port in ports : [
          for cidr in try(local.source_cidrs[source], contains(local.groups, source) ? [""] : []) : {
            group    = group
            source   = source
            cidr     = cidr
            port     = port
            protocol = port == "all" ? "-1" : split("/", port)[0]
            range    = try(split("-", split("/", port)[1]), [])
          }
        ]
      ]
    ]
  ])
}

resource "aws_security_group" "this" {
  for_each = local.groups

  name_prefix = "${local.name}-${each.key}-"
  description = "Demo ${local.name}: ${each.key}"
  vpc_id      = aws_vpc.main.id

  tags = { Name = "${local.name}-${each.key}" }

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_vpc_security_group_egress_rule" "all" {
  for_each = local.groups

  security_group_id = aws_security_group.this[each.key].id
  description       = "Everything out"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

# EFA traffic is only allowed by a rule that names a group: a range, even 0.0.0.0/0, does not cover it.
# https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/efa-start.html
resource "aws_vpc_security_group_egress_rule" "efa" {
  for_each = toset([for role, entry in local.catalogue : role if entry.efa])

  security_group_id            = aws_security_group.this[each.key].id
  description                  = "EFA between the servers of the role"
  referenced_security_group_id = aws_security_group.this[each.key].id
  ip_protocol                  = "-1"
}

resource "aws_vpc_security_group_ingress_rule" "this" {
  for_each = { for rule in local.rules : "${rule.group}|${rule.source}|${rule.port}|${rule.cidr}" => rule }

  security_group_id            = aws_security_group.this[each.value.group].id
  description                  = "${try(local.ports[each.value.port].what, "Everything")}, from ${each.value.source}"
  cidr_ipv4                    = each.value.cidr == "" ? null : each.value.cidr
  referenced_security_group_id = each.value.cidr == "" ? aws_security_group.this[each.value.source].id : null
  ip_protocol                  = each.value.protocol
  # icmp: type 8, code 0, which is ping.
  from_port = each.value.protocol == "icmp" ? 8 : try(tonumber(each.value.range[0]), null)
  to_port   = each.value.protocol == "icmp" ? 0 : try(tonumber(reverse(each.value.range)[0]), null)
}
