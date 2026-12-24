#!/bin/sh
set -eu
cd "$(dirname "$0")"
status=0
summary=$(./hemostat run sh -c '
  i=0
  while [ "$i" -lt 1000 ]; do
    echo "PASS test-$i"
    i=$((i + 1))
  done
  echo "AssertionError: expected 200, got 503" >&2
  echo "  at checkout.spec.ts:42:9" >&2
  echo "1000 passed, 1 failed"
  exit 1
') || status=$?
printf '%s\n' "$summary"
test "$status" = 1
id=${summary##* }
printf '\nRetrieve a precise range without rerunning the command\n'
./hemostat show "$id" --lines 1000:1002
