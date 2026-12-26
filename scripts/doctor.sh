#!/usr/bin/env bash
# What is missing to build a demo? Needs nothing but bash, changes nothing, creates nothing, costs nothing.
# Usage: scripts/doctor.sh [demo]. With a demo, also looks whether AWS has its servers and enough quota.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
demo=${1:-}
missing=0

ok() { printf 'OK       %s\n' "$1"; }
note() { printf 'NOTE     %s\n' "$1"; }
bad() {
  printf 'MISSING  %s\n         fix: %s\n' "$1" "$2"
  missing=$((missing + 1))
}
have() { command -v "$1" >/dev/null 2>&1; }
tool() { if have "$1"; then ok "$1"; else bad "$1, $2" "$3"; fi; }

echo "== This computer"
tool uv "runs the demo command and Ansible" "brew install uv"
tool tofu "creates the servers (OpenTofu)" "brew install opentofu"
tool aws "talks to AWS" "brew install awscli"
tool ssh "reaches the Linux servers" "install OpenSSH"
case "$(tar --version 2>/dev/null)$(gtar --version 2>/dev/null)" in
  *GNU*) ok "GNU tar" ;;
  *) note "GNU tar is absent, only HPC demos need it: brew install gnu-tar" ;;
esac
if [ -x .venv/bin/demo ]; then ok "demo command installed"; else bad "demo command" "uv sync"; fi

setting() { sed -nE "s/^[[:space:]]*$1[[:space:]]*=[[:space:]]*\"([^\"]*)\".*/\1/p" "demos/$demo.tfvars" 2>/dev/null; }
key=$(setting ssh_public_key_path)
key=${key:-$HOME/.ssh/id_ed25519.pub}
key=${key/#\~/$HOME}
if [ -f "$key" ] && [ -f "${key%.pub}" ]; then ok "SSH key $key"; else bad "SSH key $key and its private half" "ssh-keygen -t ed25519"; fi

if [ -n "$demo" ]; then
  if [ ! -f "demos/$demo.tfvars" ]; then
    bad "demos/$demo.tfvars" "cp demos/example.tfvars demos/$demo.tfvars"
  elif grep -q CHANGE_ME "demos/$demo.tfvars"; then
    bad "a value is still CHANGE_ME in demos/$demo.tfvars" "for allowed_ips: curl https://checkip.amazonaws.com"
  elif ! grep -Eq '^[[:space:]]*allowed_ips[[:space:]]*=.*"([0-9]{1,3}\.){3}[0-9]{1,3}/[0-9]+"' "demos/$demo.tfvars"; then
    bad "allowed_ips in demos/$demo.tfvars has no address such as 203.0.113.4/32" "curl https://checkip.amazonaws.com"
  else
    ok "demos/$demo.tfvars"
  fi
fi

echo "== AWS"
profile=$(setting aws_profile)
region=$(setting aws_region)
region=${region:-eu-west-1}
ask() { aws --profile "${profile:-default}" --region "$region" --cli-connect-timeout 10 --output text "$@" 2>/dev/null; }
if ! have aws; then
  note "not looked at: aws is not installed"
elif ! ask sts get-caller-identity >/dev/null; then
  bad "access to AWS with the profile ${profile:-default}" "aws configure, or aws sso login"
else
  ok "logged in, region $region"
  # Standard on-demand servers, in processors: https://docs.aws.amazon.com/ec2/latest/instancetypes/ec2-instance-quotas.html
  quota=$(ask service-quotas get-service-quota --service-code ec2 --quota-code L-1216C47A --query Quota.Value)
  quota=${quota%.*}
  if [ -n "$quota" ]; then ok "quota: $quota processors at the same time, those already running included"; else note "quota unknown: this account may not read it"; fi
  if [ -n "$demo" ] && [ -f "demos/$demo.tfvars" ] && have tofu && [ -d tf/.terraform ]; then
    # The last line only: warnings come before the answer.
    # shellcheck disable=SC2016 # OpenTofu reads these ${ }, not the shell
    sizes=$(echo 'join(" ", [for role in values(local.catalogue) : "${role.size}=${role.count}"])' |
      TF_WORKSPACE=$demo tofu -chdir=tf console -var-file="../demos/$demo.tfvars" 2>/dev/null | tail -1 | tr -d '"')
    [ -n "$sizes" ] || note "servers not looked at: the settings cannot be read yet, uv run demo validate $demo says why"
    total=0
    for entry in $sizes; do
      type=${entry%=*}
      cpus=$(ask ec2 describe-instance-types --instance-types "$type" --query 'InstanceTypes[0].VCpuInfo.DefaultVCpus')
      # The kit builds in the first zone of the region.
      if [ -n "$(ask ec2 describe-instance-type-offerings --location-type availability-zone \
        --filters "Name=instance-type,Values=$type" "Name=location,Values=${region}a" --query 'InstanceTypeOfferings[].InstanceType')" ]; then
        ok "${entry#*=} x $type, $cpus processors each, offered in ${region}a"
        total=$((total + cpus * ${entry#*=}))
      else
        bad "$type in ${region}a" "another type in instance_types, or another aws_region"
      fi
    done
    if [ -n "$quota" ] && [ "$total" -gt "$quota" ]; then
      bad "quota: this demo needs $total processors, the account may use $quota" "ask AWS for more in Service Quotas, EC2"
    fi
  elif [ -n "$demo" ]; then
    note "servers of the demo not looked at yet: fix the points above, then tofu -chdir=tf init"
  fi
fi

echo "== Azure, only for a future Azure Local"
if ! have az; then
  note "az is not installed: brew install azure-cli"
elif [ "$(az account show --query state --output tsv 2>/dev/null)" = Enabled ]; then
  ok "logged in, subscription enabled"
else
  note "not logged in, or no enabled subscription: az login"
fi

echo
if [ "$missing" -eq 0 ]; then
  echo "Ready${demo:+. Next, still without creating anything: uv run demo validate $demo}"
else
  echo "$missing to fix"
  exit 1
fi
