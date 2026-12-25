#!/usr/bin/env bash
# Run on the login node as ubuntu.
# Part 2 expects mpi/hello.c and mpi/hello.sbatch in ../mpi (repo layout) or next to this script
# (copy all three files to the login); job output lands in /shared.
set -euo pipefail

fail() { echo "FAIL: $*" >&2; exit 1; }
NODES=${NODES:-$(sinfo -h -N -o %n | sort -u | wc -l || true)}
[ "$NODES" -gt 0 ] || fail "sinfo sees no node (is slurmctld up?)"
expect() { # name expected actual
  [ "$3" = "$2" ] || fail "$1: expected $2, got $3"
  echo "PASS: $1 = $3"
}

part1() {
  expect "idle nodes" "$NODES" "$(sinfo -h -t idle -N -o %n | sort -u | wc -l)"
  local hosts; hosts=$(srun -N"$NODES" --ntasks-per-node=2 hostname) || fail "srun hostname"
  expect "distinct hostnames" "$NODES" "$(sort -u <<<"$hosts" | wc -l)"
  expect "tasks (2 per node)" "$((NODES * 2))" "$(wc -l <<<"$hosts")"
}

part2() {
  local d src sb out jobout sbatch_out ranks_re='^Hello from rank [0-9]+ of '$((NODES * 2))' on c[0-9]+$'
  d=$(cd "$(dirname "$0")" && pwd)
  src=$d/hello.c; [ -f "$src" ] || src=$d/../mpi/hello.c
  sb=$d/hello.sbatch; [ -f "$sb" ] || sb=$d/../mpi/hello.sbatch
  [ -f "$src" ] && [ -f "$sb" ] || fail "hello.c / hello.sbatch not found"

  # Submit from /shared: sbatch writes hello-N.out on the first node, in the submission directory, which must be shared.
  cd /shared
  mpicc -o /shared/hello "$src" || fail "mpicc compile"
  echo "PASS: mpicc compiled /shared/hello"

  echo "--- srun --mpi=list"; out=$(srun --mpi=list 2>&1 || true); echo "$out"

  # sbatch --wait prints "Submitted batch job N"; the output file is named hello-N.out
  sbatch_out=$(sbatch --wait -N"$NODES" "$sb") || {
    jobout=hello-$(echo "$sbatch_out" | awk '/Submitted batch job/ {print $4}').out
    [ -f "$jobout" ] && tail -n 20 "$jobout" >&2
    fail "sbatch job failed (see hello-*.out / slurm-*.out in $PWD)"
  }
  jobout=hello-$(echo "$sbatch_out" | awk '/Submitted batch job/ {print $4}').out
  [ -s "$jobout" ] || fail "sbatch output $jobout missing or empty"
  expect "sbatch ranks" "$((NODES * 2))" "$(grep -cE "$ranks_re" "$jobout" || true)"
  expect "sbatch distinct hosts" "$NODES" "$(grep -E "$ranks_re" "$jobout" | awk '{print $NF}' | sort -u | wc -l | tr -d ' ')"

  # MpiDefault=pmix in slurm.conf: no --mpi flag needed
  plain=$(srun -N"$NODES" --ntasks-per-node=2 /shared/hello) || fail "plain srun failed"
  expect "plain srun ranks" "$((NODES * 2))" "$(echo "$plain" | grep -cE "$ranks_re" || true)"

  if grep -qw pmix <<<"$out"; then
    out=$(srun --mpi=pmix -N"$NODES" --ntasks-per-node=2 /shared/hello) || fail "srun --mpi=pmix failed"
    expect "srun pmix ranks" "$((NODES * 2))" "$(echo "$out" | grep -cE "$ranks_re" || true)"
    expect "srun pmix distinct hosts" "$NODES" "$(echo "$out" | grep -E "$ranks_re" | awk '{print $NF}' | sort -u | wc -l | tr -d ' ')"
  else
    echo "NOTE: pmix not listed by srun --mpi=list; only the mpirun-in-sbatch path was tested"
  fi
}

part3() {
  # rootless Podman on every compute node (Nextflow containers); needs linger + subuid, see the containers role
  local n; n=$(srun -N"$NODES" podman info --format '{{.Host.Security.Rootless}}' | grep -c true || true)
  expect "rootless podman nodes" "$NODES" "$n"
}

part4() {
  # Nextflow on the login submits one Slurm job per task (executor in /shared/nextflow/nextflow.config)
  local out marker; marker=$(mktemp)
  [ -d /shared/nextflow ] || fail "/shared/nextflow missing (nextflow role not applied?)"
  cd /shared/nextflow
  out=$(TERM=xterm-256color nextflow run hello.nf -ansi-log false 2>&1) || { echo "$out" >&2; fail "nextflow run hello.nf"; }
  expect "nextflow tasks" 10 "$(grep -cE '^task [0-9]+ on c[0-9]+$' <<<"$out" || true)"
  out=$(TERM=xterm-256color nextflow run hello-container.nf -ansi-log false 2>&1) || { echo "$out" >&2; fail "nextflow run hello-container.nf"; }
  expect "nextflow container tasks" 3 "$(grep -cE '^task [0-9]+ in container [0-9a-f]+: ' <<<"$out" || true)"
  # One trace file per run, written to /shared/nextflow/reports by nextflow.config
  expect "nextflow trace files (2 runs)" 2 "$(find /shared/nextflow/reports -name 'trace-*.txt' -newer "$marker" | wc -l | tr -d ' ')"
  rm -f "$marker"
  # WGS demo: shipped and syntactically valid. Not run here: 3 minutes of download plus about 14 minutes of pipeline on AWS (see docs/wgs.md).
  expect "wgs files shipped (wgs.nf wgs-arrow.py wgs-data.sh)" 3 "$(find /shared/nextflow -maxdepth 1 \( -name wgs.nf -o -name wgs-arrow.py -o -name wgs-data.sh \) | wc -l | tr -d ' ')"
  nextflow lint wgs.nf >/dev/null 2>&1 || fail "nextflow lint wgs.nf"
  echo "PASS: nextflow lint wgs.nf"
}

part5() {
  # The mpi role runs on the login too and installs /opt/amazon/efa only with aws_efa: look here. A probe with srun would
  # leave a FAILED job in the Slurm history (and in the Grafana job panels) on every cluster without EFA.
  if [ ! -x /opt/amazon/efa/bin/fi_info ]; then
    echo "NOTE: no EFA on the compute nodes, EFA check skipped"
    return 0
  fi
  local n; n=$(srun -N"$NODES" /opt/amazon/efa/bin/fi_info -p efa -t FI_EP_RDM | grep -c 'provider: efa' || true)
  expect "efa providers (fi_info -p efa)" "$NODES" "$n"
}

part1
part2
part3
part4
part5
