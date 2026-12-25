locals {
  vpc_cidr       = "10.0.0.0/16"
  subnet_numbers = { hpc = 0, web = 1, mgmt = 11, backup = 41, back = 51 }
  public_subnets = ["hpc", "mgmt"]

  used_subnets = toset([for role in values(local.catalogue) : role.subnet])
  # Private servers go out through the NAT gateway, which sits in mgmt.
  has_private = length(setsubtract(local.used_subnets, local.public_subnets)) > 0
  subnets     = setunion(local.used_subnets, local.has_private ? ["mgmt"] : [])
}

resource "aws_vpc" "main" {
  cidr_block           = local.vpc_cidr
  enable_dns_hostnames = true

  tags = { Name = local.name }
}

resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = { Name = local.name }
}

resource "aws_subnet" "this" {
  for_each = local.subnets

  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(local.vpc_cidr, 8, local.subnet_numbers[each.key])
  availability_zone = "${var.aws_region}a"

  tags = { Name = "${local.name}-${each.key}" }
}

resource "aws_eip" "nat" {
  count = local.has_private ? 1 : 0

  domain     = "vpc"
  depends_on = [aws_internet_gateway.main]

  tags = { Name = "${local.name}-nat" }
}

resource "aws_nat_gateway" "this" {
  count = local.has_private ? 1 : 0

  allocation_id = aws_eip.nat[0].id
  subnet_id     = aws_subnet.this["mgmt"].id
  depends_on    = [aws_internet_gateway.main]

  tags = { Name = local.name }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }

  tags = { Name = "${local.name}-public" }
}

resource "aws_route_table" "private" {
  count = local.has_private ? 1 : 0

  vpc_id = aws_vpc.main.id

  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.this[0].id
  }

  tags = { Name = "${local.name}-private" }
}

resource "aws_route_table_association" "this" {
  for_each = local.subnets

  subnet_id      = aws_subnet.this[each.key].id
  route_table_id = contains(local.public_subnets, each.key) ? aws_route_table.public.id : aws_route_table.private[0].id
}

# Free, and keeps installer downloads from S3 off the NAT gateway.
resource "aws_vpc_endpoint" "s3" {
  count = local.has_private ? 1 : 0

  vpc_id          = aws_vpc.main.id
  service_name    = "com.amazonaws.${var.aws_region}.s3"
  route_table_ids = [aws_route_table.private[0].id]

  tags = { Name = "${local.name}-s3" }
}
