# Copy to demos/<name>.tfvars, then: uv run demo build <name>
# Every setting: docs/prepare-a-demo.md. Every role: docs/roles.md.
customer    = "acme"
owner       = "fjacquet"
expires     = "2027-12-31"
allowed_ips = ["203.0.113.4/32"] # your public address: curl https://checkip.amazonaws.com

roles = {
  sql         = 1 # brings Active Directory and Guacamole
  hpc-compute = 3 # brings the HPC login
}

instance_types = {
  sql = "m7i.xlarge"
}
