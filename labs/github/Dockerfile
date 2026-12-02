FROM rhysd/actionlint:1.7.12 AS actionlint

FROM python:3.13-slim
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends less shellcheck vim-tiny \
  && rm -rf /var/lib/apt/lists/* \
  && pip install --no-cache-dir zizmor==1.33.1 \
  && useradd --create-home --uid 1000 --shell /bin/bash dev
COPY --from=actionlint /usr/local/bin/actionlint /usr/local/bin/actionlint
COPY workflows /opt/workflows
COPY exercise /usr/local/bin/exercise
COPY entrypoint.sh /entrypoint.sh
USER 1000
WORKDIR /home/dev
ENTRYPOINT ["/entrypoint.sh"]
