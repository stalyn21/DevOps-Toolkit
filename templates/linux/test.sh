#!/usr/bin/env bash
# Checks the templates. The units are validated in a temporary folder, and not installed.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
dir=$(mktemp -d)
trap 'rm -rf "${dir:?}"' EXIT
export LOCK="$dir/lock"
failures=0

check() {
  local description=$1 expected=$2 code=0
  shift 2
  "$@" >/dev/null 2>&1 || code=$?
  if ((code == expected)); then
    echo "  ok    $description"
  else
    echo "  FAIL  $description (code $code)"
    failures=$((failures + 1))
  fi
}

root="$dir/root"
mkdir -p "$root/etc/systemd/system" "$root/opt/app/bin" "$root/etc/app"
install -m 755 /dev/null "$root/opt/app/bin/app"
install -m 755 /dev/null "$root/opt/app/bin/backup"
cp ./*.service ./*.timer "$root/etc/systemd/system/"
# The targets and users that the units refer to.
for target in sysinit basic shutdown network-online network multi-user timers time-set time-sync; do
  echo "[Unit]" >"$root/etc/systemd/system/$target.target"
done
for unit in app.service backup.service backup.timer; do
  # Unknown options are only warnings, so any output is a failure.
  output=$(systemd-analyze verify --root="$root" --recursive-errors=no --man=no "/etc/systemd/system/$unit" 2>&1) ||
    output="failed: $output"
  check "$unit is valid" 0 test -z "$output"
  if [[ -n $output ]]; then echo "$output"; fi
done
check "app.service has a low exposure" 0 \
  systemd-analyze security --offline=true --threshold=20 --root="$root" /etc/systemd/system/app.service

mkdir "$dir/a folder"
echo content >"$dir/a folder/source"
check "script: copies, with spaces" 0 ./script.sh "$dir/a folder/source" "$dir/a folder/target"
check "script: the copy is equal" 0 cmp "$dir/a folder/source" "$dir/a folder/target"
check "script: leaves no partial files" 0 test "$(find "$dir/a folder" -type f | wc -l)" = 2
check "script: fails without arguments" 2 ./script.sh
check "script: fails with unknown options" 2 ./script.sh --other a b
check "script: fails if the source does not exist" 1 ./script.sh "$dir/missing" "$dir/target"
check "script: fails if the target folder does not exist" 1 ./script.sh "$dir/a folder/source" "$dir/no/target"
mkdir "$dir/partial" "$dir/partial/folder"
# This file exists and is readable, but reading it returns an error.
check "script: fails if the copy fails" 1 ./script.sh /proc/self/mem "$dir/partial/target"
check "script: a failure leaves no partial files" 0 test -z "$(find "$dir/partial" -type f)"
check "script: does not write into a folder" 1 ./script.sh "$dir/a folder/source" "$dir/partial/folder"
check "script: --dry-run works" 0 ./script.sh --dry-run "$dir/a folder/source" "$dir/dry"
check "script: --dry-run changes nothing" 0 test ! -e "$dir/dry"
check "script: does not run twice at once" 75 flock "$LOCK" ./script.sh "$dir/a folder/source" "$dir/target"
((failures == 0))
