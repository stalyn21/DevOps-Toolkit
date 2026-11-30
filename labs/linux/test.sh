#!/usr/bin/env bash
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"

check "runs as a regular user" on linux test "$(on linux id -u)" = 1000
for tool in curl dig ip jq lsof ps ss strace tree; do
  check "$tool is available" on linux sh -c "command -v $tool"
done
check "the home folder is writable" on linux sh -c 'touch ~/.probe && rm ~/.probe'
refuse "the system cannot be modified" "Permission denied" on linux touch /etc/probe
check "memory is limited to 256 MiB" on linux grep -qx 268435456 /sys/fs/cgroup/memory.max
finish
