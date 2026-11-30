#!/usr/bin/env bash
# Solves every exercise with another prefix and folder, so your work is not touched.
# Each one is also checked before solving it: the verification must fail.
# shellcheck disable=SC2016 # the commands are expanded inside the exercises
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"

export DOCKER_LAB_PREFIX=toolkit-docker-test
BASE=$(mktemp -d)
export DOCKER_LAB_WORK="$BASE/work"
finalize() {
  "$LAB_DIR/run" reset || true
  # Resources of "someone else", created below to prove that reset does not touch them.
  docker rm -f toolkit-docker-neighbor >/dev/null 2>&1 || true
  docker volume rm toolkit-docker-neighbor >/dev/null 2>&1 || true
  rmdir "$BASE" 2>/dev/null || true
}
trap finalize EXIT
inventory() {
  docker ps -aq --no-trunc
  docker volume ls -q
  docker network ls -q --no-trunc
}
before=$(inventory | sort)
"$LAB_DIR/run" up >/dev/null
ex() { "$LAB_DIR/exercise" "$@"; }
edit() { (cd "$DOCKER_LAB_WORK/$1" && bash -euo pipefail -c "$2"); }

solve() {
  local name=$1 reason=$2 solution=$3
  ex restart "$name" >/dev/null
  refuse "$name: is not solved at the beginning" "$reason" ex check "$name"
  edit "$name" "$solution"
  check "$name: the solution works" ex check "$name"
}
bad() {
  local description=$1 name=$2 reason=$3 change=$4
  ex restart "$name" >/dev/null
  edit "$name" "$change"
  refuse "$name: $description" "$reason" ex check "$name"
}

solve big-image "too large" 'sed -i "1s/\$/ AS build/; /^CMD/d" Dockerfile
  printf "FROM alpine:3.23\nCOPY --from=build /usr/local/bin/hello /usr/local/bin/hello\nCMD [\"hello\"]\n" >> Dockerfile'
solve cache "installs the dependencies again" \
  'sed -i "s/^COPY . ./COPY install.sh requirements.txt .\//; s/^CMD/COPY app.sh .\n&/" Dockerfile'
solve secret "image history" 'sed -i "/^ARG/d; /^ENV/d; s/^RUN .*/RUN --mount=type=secret,id=token .\/download.sh \"\$(cat \/run\/secrets\/token)\" > data/" Dockerfile'
solve root "runs as root" 'sed -i "s/^CMD/RUN adduser -D -u 10001 app\nENV LOG_FILE=\/tmp\/app.log\nUSER app\n&/" Dockerfile'
solve signals "had to kill it" 'sed -i "s/^\/app\/app.sh/exec &/" entrypoint.sh'
solve memory "not ready" 'sed -i "s/mem_limit: 32m/mem_limit: 128m/" compose.yml'
solve startup "needs a healthcheck" 'cat > compose.yml <<EOF
services:
  app:
    image: postgres:17-alpine
    environment: { PGPASSWORD: example }
    command: ["psql", "-h", "db", "-U", "postgres", "-c", "SELECT 1"]
    depends_on:
      db: { condition: service_healthy }
  db:
    image: postgres:17-alpine
    environment: { POSTGRES_PASSWORD: example }
    healthcheck:
      test: ["CMD", "pg_isready", "-h", "127.0.0.1", "-U", "postgres"]
      interval: 1s
      retries: 30
EOF'
solve network "api does not reach db" 'sed -i "/8080/{n;s/\[front\]/[front, back]/}" compose.yml'
solve data "data was lost" 'printf "    volumes:\n      - data:/var/lib/postgresql/data\nvolumes:\n  data:\n" >> compose.yml'

bad "deleting the token afterwards is detected" secret "in a layer" \
  'sed -i "/^ARG/d; /^ENV/d; s/^RUN .*/RUN --mount=type=secret,id=token cp \/run\/secrets\/token t \&\& .\/download.sh \"\$(cat t)\" > data\nRUN rm t/" Dockerfile'
bad "only changing the user is not enough" root "read-only" 'sed -i "s/^CMD/USER nobody\n&/" Dockerfile'
bad "removing the limit is rejected" memory "not a solution" 'sed -i "/mem_/d" compose.yml'
bad "an excessive limit is rejected" memory "excessive" 'sed -i "s/mem_limit: 32m/mem_limit: 1g/" compose.yml'
bad "reducing the cache is rejected" memory "CACHE_MB" 'sed -i "s/CACHE_MB: 64/CACHE_MB: 8/" compose.yml'
bad "a shared network is rejected" network "must not reach" 'sed -i "s/\[front\]\|\[back\]/[front, back]/" compose.yml'
bad "publishing the database is rejected" network "publish ports" \
  'sed -i "/8080/{n;s/\[front\]/[front, back]/}; s/networks: \[back\]/networks: [back]\n    ports: [\"127.0.0.1::5432\"]/" compose.yml'
bad "waiting only for the start is rejected" startup "healthy database" \
  'printf "    healthcheck:\n      test: [\"CMD\", \"pg_isready\"]\n" >> compose.yml'
bad "a blind cache is rejected" cache "must install the dependencies again" \
  'printf "FROM alpine:3.23\nWORKDIR /app\nRUN cat /proc/sys/kernel/random/uuid > /dependencies.id\nCOPY . .\n" > Dockerfile'

refuse "start does not overwrite your work" "already exists" ex start data
refuse "unknown exercises are rejected" "unknown exercise" ex start ../x

# Same prefix, but without the identity of an exercise.
docker volume create toolkit-docker-neighbor >/dev/null
docker create --name toolkit-docker-neighbor -v toolkit-docker-neighbor:/v busybox:1.37 true >/dev/null
touch "$DOCKER_LAB_WORK/mine"
refuse "reset does not delete unknown files" "not empty" env LC_ALL=C "$LAB_DIR/run" reset
check "reset does not touch other containers" docker inspect toolkit-docker-neighbor
check "reset does not touch other volumes" docker volume inspect toolkit-docker-neighbor
rm -f "${DOCKER_LAB_WORK:?}/mine"
check "reset finishes" "$LAB_DIR/run" reset
left() { docker ps -aq --filter "name=toolkit-docker-test"; docker volume ls -q --filter "name=toolkit-docker-test"; docker network ls -q --filter "name=toolkit-docker-test"; docker images -q "toolkit-docker-test/*"; }
check "reset leaves nothing behind" test -z "$(left)"
docker rm -f toolkit-docker-neighbor >/dev/null
docker volume rm toolkit-docker-neighbor >/dev/null
check "your Docker is as it was before" test "$before" = "$(inventory | sort)"
refuse "an invalid prefix is rejected" "invalid prefix" env DOCKER_LAB_PREFIX=other "$LAB_DIR/run" reset
finish
