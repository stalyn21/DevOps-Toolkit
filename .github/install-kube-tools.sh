#!/usr/bin/env bash
# The exact versions the lab is tested with, verified by checksum.
set -euo pipefail

dir=$(mktemp -d)
cd "$dir"
fetch() { # fetch <file> <sha256> <url>
  curl -fsSL --retry 3 -o "$1" "$3"
  echo "$2  $1" | sha256sum --check --quiet
}
fetch kind aee6151561422756b764a4ae28e7f44cda5af5a9eead3cc9985112b1de8d8e0d \
  https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64
fetch kubectl c04487523e7aa7d1493f7808174c899db93d7a9cf57531420cd76b9bd415f8f4 \
  https://dl.k8s.io/release/v1.37.2/bin/linux/amd64/kubectl
fetch helm.tar.gz 86584a54def73570558f66f5111cc53dfed56689637ae32c1201205d494f54fb \
  https://get.helm.sh/helm-v4.3.0-linux-amd64.tar.gz
tar -xzf helm.tar.gz --strip-components=1 linux-amd64/helm
bin=${1:-/usr/local/bin}
if [[ -w $bin ]]; then install kind kubectl helm "$bin"; else sudo install kind kubectl helm "$bin"; fi
