#!/usr/bin/env bash
# Every linter and formatter, side by side. `lint.sh --fix` formats first.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
. scripts/parallel.sh

if [ "${1:-}" = --fix ]; then
  uv run ruff check --quiet --fix src tests scripts
  uv run ruff format --quiet src tests scripts
  tofu fmt -recursive tf >/dev/null
  tofu fmt demos >/dev/null
fi

ansible() { (cd ansible && ANSIBLE_DEPRECATION_WARNINGS=false uv run ansible-lint -q); }

check ruff uv run ruff check src tests scripts &
check ruff-format uv run ruff format --check src tests scripts &
check yamllint uv run yamllint --strict . &
check ansible-lint ansible &
check tofu-fmt tofu fmt -check -recursive tf &
check tofu-fmt-demos tofu fmt -check demos &
check tofu-validate tofu -chdir=tf validate -no-color &
check shellcheck shellcheck -x scripts/*.sh mpi/hello.sbatch &
report lint
