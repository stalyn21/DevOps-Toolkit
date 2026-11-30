FROM debian:13-slim
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    bash-completion iproute2 less netcat-openbsd openssh-client openssh-server vim-tiny \
  && rm -rf /var/lib/apt/lists/* /etc/ssh/ssh_host_* \
  && useradd --create-home --uid 1000 --shell /bin/bash dev \
  && usermod --password '*' dev \
  && install -d -o dev -g dev -m 755 /authorized \
  && install -d -o dev -g dev -m 700 /home/dev/.ssh /home/dev/ca \
  && ssh-keygen -q -k -f /authorized/revoked.krl \
  && chown dev:dev /authorized/revoked.krl
COPY sshd_common.conf /etc/ssh/sshd_config.d/10-common.conf
COPY roles /etc/ssh/roles
COPY entrypoint.sh /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
