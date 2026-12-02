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
fetch kubectl 9a1b55af2795b25dd288dbef62387db9b5530087ab918d28c6ad067f2e3cb07c \
  https://dl.k8s.io/release/v1.37.3/bin/linux/amd64/kubectl
fetch helm.tar.gz d1c0278d46beab79582d7e50f5b3dc206944ba8e577cde618513fd07daa53983 \
  https://get.helm.sh/helm-v4.3.2-linux-amd64.tar.gz
tar -xzf helm.tar.gz --strip-components=1 linux-amd64/helm
bin=${1:-/usr/local/bin}
if [[ -w $bin ]]; then install kind kubectl helm "$bin"; else sudo install kind kubectl helm "$bin"; fi
