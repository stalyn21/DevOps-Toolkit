FROM grafana/loki:3.7.11 AS loki
FROM grafana/logcli:3.7.11 AS logcli

FROM grafana/alloy:v1.22.0
USER root
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends bash-completion ca-certificates curl jq less nano procps python3 \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --create-home --uid 1100 --shell /bin/bash dev \
  && install -d -o dev -g dev /home/dev/work /logs
COPY --from=loki /usr/bin/loki /usr/local/bin/
COPY --from=logcli /usr/bin/logcli /usr/local/bin/
COPY writer.py /opt/writer.py
COPY exercises /opt/exercises
COPY exercise /usr/local/bin/exercise
COPY verify.py loki.yml /opt/
ENV LOKI_ADDR=http://loki:3100
USER dev
WORKDIR /home/dev
ENTRYPOINT []
CMD ["sleep", "infinity"]
