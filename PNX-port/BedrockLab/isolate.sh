#!/usr/bin/env bash
# Execute a test command in a private network namespace. No host-network fallback.
set -euo pipefail
if [ "$#" -eq 0 ]; then echo 'No test command supplied' >&2; exit 2; fi
uid=$(id -u); gid=$(id -g)
sudo --preserve-env=PATH,RUNNER_TEMP,GITHUB_WORKSPACE unshare --net --fork sh -eu -c '
  ip link set lo up
  interfaces=$(ip -o link show | cut -d: -f2 | tr -d " ")
  test "$interfaces" = lo
  test -z "$(ip -4 route show)"
  uid=$1; gid=$2; shift 2
  exec setpriv --reuid "$uid" --regid "$gid" --init-groups "$@"
' sh "$uid" "$gid" "$@"
