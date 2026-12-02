FROM debian:13-slim
# The package must not create a cluster as root: the entrypoint creates it as dev.
# hadolint ignore=DL3008
RUN mkdir -p /etc/postgresql-common \
  && echo 'create_main_cluster = false' > /etc/postgresql-common/createcluster.conf \
  && apt-get update \
  && apt-get install -y --no-install-recommends bash-completion curl jq less nano nginx-light postgresql-17 procps python3 python3-psycopg shellcheck \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --create-home --uid 1000 --shell /bin/bash dev \
  && install -d -o dev -g dev /home/dev/work /home/dev/data
COPY entrypoint.sh /usr/local/bin/entrypoint
COPY verify.py /opt/verify.py
COPY exercises /opt/exercises
COPY exercise /usr/local/bin/exercise
ENV PATH=/usr/lib/postgresql/17/bin:$PATH PGHOST=/tmp PGDATABASE=shop PYTHONDONTWRITEBYTECODE=1 TZ=UTC LANG=C.UTF-8
USER 1000
WORKDIR /home/dev
CMD ["entrypoint"]
