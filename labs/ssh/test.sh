#!/usr/bin/env bash
# Checks every claim of the SSH lab. It works in temporary folders and restores the
# shared files, so it does not touch the keys you created.
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"

T=$(on client mktemp -d)
run() { on client bash -c "cd $T && $1"; }

restore() {
  on client bash -c "for f in authorized_keys user_ca.pub revoked.krl; do
    if [ -e $T/backup/\$f ]; then cp -p $T/backup/\$f /authorized/\$f; else rm -f /authorized/\$f; fi
  done; rm -rf $T"
}
run 'mkdir backup && cp -p /authorized/* backup/'
trap restore EXIT

# The host keys are read through Docker, a channel independent from the network.
for host in bastion server; do
  key=$(on "$host" cat /hostkeys/ed25519.pub)
  run "echo '$host $key' >> known_hosts"
done

run 'ssh-keygen -q -t ed25519 -N "" -f id && ssh-keygen -q -t ed25519 -N "" -f other'
run 'cat > config <<EOF
Host *
  User dev
  BatchMode yes
  ConnectTimeout 5
  IdentitiesOnly yes
  IdentityFile none
  StrictHostKeyChecking yes
  UserKnownHostsFile '"$T"'/known_hosts
Host server
  ProxyCommand ssh -F '"$T"'/config -i '"$T"'/id -W %h:%p bastion
EOF
cp id.pub /authorized/authorized_keys; chmod 600 /authorized/authorized_keys'

SSH="ssh -F config"

check "the real home is writable" on client test -w /home/dev/.ssh -a -w /home/dev/ca -a -w /authorized
check "the key reaches the server through the bastion" run "$SSH -i id server hostname | grep -qx server"
refuse "an unknown key is rejected" "Permission denied (publickey)" run "$SSH -i other server true"
refuse "passwords are disabled" "Permission denied (publickey)" \
  run "$SSH -o PubkeyAuthentication=no -o PreferredAuthentications=password,keyboard-interactive bastion true"
refuse "root cannot log in" "Permission denied (publickey)" run "$SSH -i id root@bastion true"
refuse "the bastion has no shell" "This account is currently not available" run "$SSH -i id bastion true"
refuse "the server is not reachable without the bastion" "" run "timeout 4 nc -z server 22"
refuse "the bastion only forwards to the server" "administratively prohibited" \
  run "$SSH -i id -W localhost:22 bastion"
refuse "the server does not forward ports" "administratively prohibited" run "$SSH -i id -W localhost:22 server"

run 'ssh-keygen -q -t rsa -b 2048 -N "" -f rsa2048; ssh-keygen -q -t rsa -b 4096 -N "" -f rsa4096
  cat rsa2048.pub rsa4096.pub >> /authorized/authorized_keys'
refuse "RSA 2048 is rejected" "Permission denied (publickey)" run "$SSH -i rsa2048 server true"
check "RSA 4096 is accepted" run "$SSH -i rsa4096 server true"

run 'cp id open && chmod 644 open'
refuse "a readable private key is ignored" "UNPROTECTED PRIVATE KEY FILE" run "$SSH -i open server true"
run 'chmod 666 /authorized/authorized_keys'
refuse "a writable authorized_keys is ignored" "Permission denied (publickey)" run "$SSH -i id server true"
run 'chmod 600 /authorized/authorized_keys'

run 'awk "/^server/ {next} {print}" known_hosts > unknown'
refuse "an unknown host is rejected" "Host key verification failed" \
  run "$SSH -i id -o UserKnownHostsFile=unknown server true"
run 'cp unknown changed && { printf "server "; cat other.pub; } >> changed'
refuse "a changed host key is rejected" "REMOTE HOST IDENTIFICATION HAS CHANGED" \
  run "$SSH -i id -o UserKnownHostsFile=changed server true"

run '(printf "restrict,command=\"echo forced\" "; cat other.pub) >> /authorized/authorized_keys'
check "a forced command replaces the requested one" run "$SSH -i other server id | grep -qx forced"

run 'ssh-keygen -q -t ed25519 -N "" -f ca && cp ca.pub /authorized/user_ca.pub
  ssh-keygen -q -t ed25519 -N "" -f cert && ssh-keygen -q -s ca -I ana -n dev -V +5m -z 1 cert.pub'
check "a valid certificate is accepted" run "$SSH -i cert server true"
for case in "expired:-n dev -V -2h:-1h" "principal:-n other -V +5m"; do
  run "ssh-keygen -q -t ed25519 -N '' -f ${case%%:*} && ssh-keygen -q -s ca -I x ${case#*:} ${case%%:*}.pub"
  refuse "a certificate with invalid ${case%%:*} is rejected" "Permission denied (publickey)" \
    run "$SSH -i ${case%%:*} server true"
done
run 'ssh-keygen -q -s other -I x -n dev -V +5m -z 9 rsa4096.pub && sed -i "/ssh-rsa/d" /authorized/authorized_keys'
refuse "a certificate from another CA is rejected" "Permission denied (publickey)" run "$SSH -i rsa4096 server true"
run 'ssh-keygen -q -k -u -f /authorized/revoked.krl -s ca.pub - <<< "serial: 1"'
refuse "a revoked certificate is rejected" "Permission denied (publickey)" run "$SSH -i cert server true"
check "other keys still work after a revocation" run "$SSH -i id server true"

finish
