FROM otel/opentelemetry-collector-contrib:0.166.0 AS collector
FROM grafana/tempo:3.1.1 AS tempo

FROM python:3.13-slim
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends bash-completion ca-certificates curl jq less nano procps \
  && rm -rf /var/lib/apt/lists/* \
  && pip install --no-cache-dir opentelemetry-sdk==1.45.3 opentelemetry-exporter-otlp-proto-http==1.45.3 \
  && useradd --create-home --uid 1000 --shell /bin/bash dev \
  && install -d -o dev -g dev /home/dev/work
COPY --from=collector /otelcol-contrib /usr/local/bin/otelcol
COPY --from=tempo /tempo /usr/local/bin/tempo
COPY store.py verify.py receiver.yml tempo.yml /opt/
COPY exercises /opt/exercises
COPY exercise /usr/local/bin/exercise
ENV PYTHONDONTWRITEBYTECODE=1
USER 1000
WORKDIR /home/dev
CMD ["sleep", "infinity"]
