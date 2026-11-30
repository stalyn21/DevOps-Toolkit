FROM debian:13-slim
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    bash-completion ca-certificates curl dnsutils iproute2 iputils-ping jq less lsof \
    netcat-openbsd procps strace tree vim-tiny \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --create-home --uid 1000 --shell /bin/bash dev
USER dev
WORKDIR /home/dev
CMD ["sleep", "infinity"]
