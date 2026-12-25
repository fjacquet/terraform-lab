#!/usr/bin/env bash
# Everything that can be checked without AWS. Must end with "all OK" before a change is done.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
. scripts/parallel.sh

# A fresh clone has neither the providers nor the Ansible collections.
[ -d tf/.terraform ] || tofu -chdir=tf init -backend=false -input=false >/dev/null || exit 1
(cd ansible && uv run ansible-galaxy collection install -r requirements.yml -p collections >/dev/null) || exit 1

scripts/lint.sh || exit 1

for file in tf/tests/*.tftest.hcl; do
  check "tofu-$(basename "$file" .tftest.hcl)" tofu -chdir=tf test -no-color -filter="tests/$(basename "$file")" &
done
check pytest uv run pytest -q -n auto &
check trivy trivy config tf --skip-dirs tf/.terraform --severity HIGH,CRITICAL --exit-code 1 --ignorefile .trivyignore --quiet &
check gitleaks gitleaks git --no-banner --redact --log-opts=7884692..HEAD &
check osv-scanner osv-scanner scan source -L uv.lock &
report all
