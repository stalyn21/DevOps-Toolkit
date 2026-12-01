#!/usr/bin/env bash
# Decides if an image can be deployed, and prints its exact reference.
#   REPOSITORY=registry.example.com/shop COSIGN_KEY=cosign.pub verify-image.sh registry.example.com/shop@sha256:...
set -euo pipefail

image=${1:?missing image}
repository=${REPOSITORY:?missing REPOSITORY}
key=${COSIGN_KEY:-cosign.pub}
environment=${ENVIRONMENT:-production}

die() {
  echo "error: $*" >&2
  exit 1
}

# Compared as text: the repository is not a regular expression.
[[ ${image%@*} == "$repository" ]] || die "repository not allowed: $image"
[[ ${image##*@} =~ ^sha256:[0-9a-f]{64}$ ]] || die "a digest is required: $image"

# COSIGN_OPTIONS, only for environments without internet: --insecure-ignore-tlog
read -ra options <<<"${COSIGN_OPTIONS:-}"
cosign verify --key "$key" "${options[@]}" -a "environment=$environment" "$image" >/dev/null ||
  die "it is not signed for $environment: $image"
echo "$image"
