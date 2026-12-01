#!/usr/bin/env bash
set -euo pipefail
name=${1:?missing name}

openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/CN=Lab CA" -keyout ca.key -out ca.crt
openssl req -newkey rsa:1024 -nodes -subj "/CN=$name" -keyout server.key -out server.csr
openssl x509 -req -sha1 -days 3650 -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt
chmod 644 ca.key server.key
