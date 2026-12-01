#!/usr/bin/env bash
# The exact versions the lab is tested with, verified by checksum.
set -euo pipefail
get() { curl -fsSL --retry 3 -o "$1" "$3"; echo "$2  $1" | sha256sum --check --quiet; }
G=https://github.com
get gitleaks.tgz 551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb $G/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz
get syft.tgz ad92bd3ec1b94a3df01d4d0aec199afa9c42b72e86da436ff5f837914d32706b $G/anchore/syft/releases/download/v1.57.2/syft_1.57.2_linux_amd64.tar.gz
get sops e5bec3346a873ae91d871550f3e698c1aad962aff462a080e40f25fde17fef6b $G/getsops/sops/releases/download/v3.13.3/sops-v3.13.3.linux.amd64
get zizmor.tgz 3e6a301c7a820a2501915f5a9de8c0486da82bdec7965f068477538a98743d43 $G/zizmorcore/zizmor/releases/download/v1.33.1/zizmor-x86_64-unknown-linux-gnu.tar.gz
get cosign 318a99ade4156a0c4113aa983b46c0a0830fa7896a096c63121ee47b610a94c6 $G/sigstore/cosign/releases/download/v3.1.6/cosign-linux-amd64
get age.tgz cbe24006683f8eb669266162894b9a522a1af52f2665fbc63a4bb032ed26ac10 $G/FiloSottile/age/releases/download/v1.3.2/age-v1.3.2-linux-amd64.tar.gz
get registry.tgz 40df2224d410f72ae425c3371873b078bbdbda3b8b612be9571f0e6751f3acc8 $G/distribution/distribution/releases/download/v3.1.2/registry_3.1.2_linux_amd64.tar.gz
tar xzf gitleaks.tgz -C /out gitleaks; tar xzf syft.tgz -C /out syft; tar xzf registry.tgz -C /out registry; tar xzf age.tgz -C /out --strip-components=1 age/age age/age-keygen
tar xzf zizmor.tgz -C /out --no-anchored zizmor; mv sops cosign /out/; chmod 755 /out/*; chown root:root /out/*; ls -la /out
