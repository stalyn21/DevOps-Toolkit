FROM debian:13-slim
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    acl bash-completion bsdextrautils ca-certificates curl dnsmasq-base dnsutils e2fsprogs file iproute2 iputils-ping jq \
    less lsof netcat-openbsd procps psmisc python3 shellcheck strace tree vim-tiny \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --create-home --uid 1000 --shell /bin/bash dev \
  && install -d -o dev -g dev /home/dev/work
COPY scenarios /opt/scenarios
COPY scenario /usr/local/bin/scenario
USER 1000
WORKDIR /home/dev
CMD ["sleep", "infinity"]
