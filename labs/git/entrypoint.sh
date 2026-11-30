#!/bin/sh
set -eu

if [ "$ROLE" = client ]; then
  mkdir -p ~/.ssh ~/work
  chmod 700 ~/.ssh
  [ -f ~/.ssh/id_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C lab -f ~/.ssh/id_ed25519
  cp ~/.ssh/id_ed25519.pub /authorized/authorized_keys
  # Verified through a volume instead of the network.
  echo "server $(cat /hostkeys/ed25519.pub)" > ~/.ssh/known_hosts
  touch /tmp/ready
  exec sleep infinity
fi

[ -f /hostkeys/ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C server -f /hostkeys/ed25519
for name in playground wrong-branch diverged revert secret; do
  [ -d "/srv/git/$name.git" ] || setpriv --reuid=1000 --regid=1000 --clear-groups \
    git init -q --bare "/srv/git/$name.git"
done
mkdir -p /run/sshd
exec /usr/sbin/sshd -D -e -o HostKey=/hostkeys/ed25519
