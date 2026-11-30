#!/usr/bin/env bash
# Each workflow must fail as delivered, and pass once solved. It uses a temporary folder.
# shellcheck disable=SC2016 # the commands are expanded inside the container
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"

T=$(on github mktemp -d)
trap 'on github rm -rf "${T:?}"' EXIT
run() { on github bash -euo pipefail -c "cd $T && $1"; }
run 'cp /opt/workflows/*.yml .'

exercise() {
  local file=$1 reason=$2 solution=$3
  refuse "$file: the problem is detected" "$reason" run "exercise $file"
  check "$file: the solution is accepted" run "$solution && exercise $file"
}

check "the real work folder is writable" on github sh -c 'test -w /home/dev/work/1-injection.yml'
exercise 1-injection.yml "potentially untrusted" \
  'sed -i "s/echo .*/echo \"New issue: \$TITLE\"/; \$a\        env:\n          TITLE: \${{ github.event.issue.title }}" 1-injection.yml'
exercise 2-permissions.yml "excessive-permissions" \
  'sed -i "s/    permissions: write-all/    permissions:\n      contents: read/" 2-permissions.yml'
exercise 3-unpinned.yml "unpinned-uses" \
  'sed -i "s/@v3/@0123456789abcdef0123456789abcdef01234567 # v3/" 3-unpinned.yml'
exercise 4-untrusted-checkout.yml "dangerous-triggers" \
  'sed -i "s/pull_request_target/pull_request/; /ref:/d; /env:/d; /TOKEN:/d" 4-untrusted-checkout.yml'
exercise 5-errors.yml "biuld" \
  'sed -i "s/biuld/build/; s/id: version/id: meta/" 5-errors.yml'
refuse "fixing only one mistake is not enough" "meta" \
  run 'sed "s/biuld/build/" /opt/workflows/5-errors.yml > half.yml && exercise half.yml'
refuse "the lab has no internet access" "unreachable" \
  run "python3 -c 'import socket; socket.create_connection((\"1.1.1.1\", 443), 3)'"
finish
