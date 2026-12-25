#!/usr/bin/env bash
# Run on the login node as ubuntu: launch /shared/hello with plain srun (MpiDefault=pmix).
# Compiles it first if missing or older than hello.c; needs mpi/hello.c in ../mpi (repo layout) or next to this script.
set -euo pipefail

d=$(cd "$(dirname "$0")" && pwd)
src=$d/hello.c; [ -f "$src" ] || src=$d/../mpi/hello.c
if [ ! -x /shared/hello ] || [ "$src" -nt /shared/hello ]; then
  mpicc -o /shared/hello "$src"
fi
NODES=${NODES:-$(sinfo -h -N -o %n | sort -u | wc -l)}
exec srun -N"$NODES" --ntasks-per-node=2 /shared/hello
