# shellcheck shell=bash
# Sourced by lint.sh and check.sh: run checks side by side, then show only those that failed.
logs=$(mktemp -d)
trap 'rm -rf "$logs"' EXIT

# check <name> <command...>
check() { "${@:2}" >"$logs/$1" 2>&1 || touch "$logs/$1.failed"; }

# report <title>: wait for every check, exit code 1 if one failed
report() {
  local mark failed=0
  wait
  for mark in "$logs"/*.failed; do
    [ -e "$mark" ] || continue
    failed=1
    printf '\n== %s\n' "$(basename "$mark" .failed)"
    cat "${mark%.failed}"
  done
  [ "$failed" -eq 0 ] && echo "$1 OK"
}
