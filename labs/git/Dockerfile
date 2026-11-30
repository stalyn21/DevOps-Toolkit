FROM debian:13-slim
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    bash-completion git git-filter-repo less netcat-openbsd openssh-client openssh-server vim-tiny \
  && rm -rf /var/lib/apt/lists/* /etc/ssh/ssh_host_* \
  && useradd --create-home --uid 1000 --shell /bin/bash dev \
  && useradd --non-unique --uid 1000 --gid 1000 --create-home --home-dir /srv/git \
    --shell /usr/bin/git-shell git \
  && usermod --password '*' git \
  && install -d -o dev -g dev -m 755 /authorized /home/dev/work
COPY sshd.conf /etc/ssh/sshd_config.d/10-lab.conf
COPY gitconfig /etc/gitconfig
COPY scenario /usr/local/bin/scenario
COPY entrypoint.sh /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
