FROM debian:13-slim
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends bash-completion ca-certificates curl jq less nano vim-tiny \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --create-home --uid 1000 --shell /bin/bash dev \
  && install -d -o dev -g dev /home/dev/work
COPY exercises /opt/exercises
COPY exercise /usr/local/bin/exercise
USER 1000
WORKDIR /home/dev
CMD ["sleep", "infinity"]
