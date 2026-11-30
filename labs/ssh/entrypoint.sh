#!/bin/sh
set -eu

if [ "$ROLE" = client ]; then
  exec sleep infinity
fi

# Host keys live in a volume: they survive restarts, as on a real server.
[ -f /hostkeys/ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C "$ROLE" -f /hostkeys/ed25519
mkdir -p /run/sshd
cp "/etc/ssh/roles/$ROLE.conf" /etc/ssh/sshd_config.d/20-role.conf
/usr/sbin/sshd -t -o HostKey=/hostkeys/ed25519
exec /usr/sbin/sshd -D -e -o HostKey=/hostkeys/ed25519
