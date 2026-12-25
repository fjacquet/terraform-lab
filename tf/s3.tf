# Optional buckets of a demo. Encrypted and private by default at AWS; destroy removes them with their content.
resource "aws_s3_bucket" "this" {
  for_each = var.create_buckets ? toset(["install", "backup", "logs"]) : []

  bucket_prefix = "${local.name}-${each.key}-"
  force_destroy = true
}
