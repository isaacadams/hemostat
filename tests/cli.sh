#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HEMOSTAT_DIR="$tmp/private logs"
umask 022

status=0
output=$(./hemostat run -- sh -c '
    printf "%s\n" "$1"
    echo "error: missing file" >&2
    echo "error: missing file" >&2
    echo ok
    echo ok
    echo done
    exit 27
' _ 'literal $HOME; echo bad') || status=$?
test "$status" = 27
id=${output##* }
test "$(printf '%s\n' "$output" | grep -c 'error: missing file')" = 1
printf '%s\n' 'literal $HOME; echo bad' 'error: missing file' 'error: missing file' ok ok done > "$tmp/expected"
./hemostat show "$id" > "$tmp/actual"
cmp "$tmp/expected" "$tmp/actual"
test "$(./hemostat show "$id" --lines 6:6)" = '6 | done'
test "$(./hemostat search "$id" missing)" = "$(./hemostat show "$id" --errors)"
test "$(./hemostat search "$id" missing | wc -l)" -eq 2
test "$(ls -ld "$HEMOSTAT_DIR" | cut -c1-10)" = drwx------
test "$(ls -l "$HEMOSTAT_DIR/$id" | cut -c1-10)" = -rw-------
if ./hemostat show ../../secret 2>/dev/null; then exit 1; fi
if ./hemostat show "$id" --lines 5:2 2>/dev/null; then exit 1; fi
if ./hemostat search "$id" unrelated; then exit 1; fi

output=$(./hemostat run printf 'abc\000\377')
./hemostat show "${output##* }" > "$tmp/actual"
printf 'abc\000\377' > "$tmp/expected"
cmp "$tmp/expected" "$tmp/actual"

# An oversized log skips the preview. The full file remains available.
output=$(./hemostat run sh -c 'dd if=/dev/zero bs=1048576 count=17 2>/dev/null' 2>&1)
test "$(./hemostat show "${output##* }" | wc -c)" -eq 17825792
status=0
./hemostat run /nonexistent/hemostat-test >/dev/null || status=$?
test "$status" = 127
chmod 755 "$HEMOSTAT_DIR"
if ./hemostat run true 2>/dev/null; then exit 1; fi
echo 'Hemostat CLI checks passed'
