FROM debian:13-slim AS tools
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends ca-certificates curl \
  && rm -rf /var/lib/apt/lists/* \
  && mkdir /out
WORKDIR /tmp
COPY fetch.sh .
RUN bash fetch.sh

FROM python:3.13-slim
# hadolint ignore=DL3008
RUN apt-get update \
  && apt-get install -y --no-install-recommends bash-completion curl git jq less nano openssl procps shellcheck \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --create-home --uid 1000 --shell /bin/bash dev \
  && install -d -o dev -g dev /home/dev/work
COPY --from=tools /out/ /usr/local/bin/
COPY verify.py /opt/verify.py
COPY exercises /opt/exercises
COPY exercise /usr/local/bin/exercise
ENV PYTHONDONTWRITEBYTECODE=1
USER 1000
WORKDIR /home/dev
CMD ["sleep", "infinity"]
