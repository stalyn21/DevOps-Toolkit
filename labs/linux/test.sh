#!/usr/bin/env bash
# Solves every scenario in a separate container, so your work is not touched. Each one is
# also checked before solving it: the verification must fail.
# shellcheck disable=SC2016 # the commands are expanded inside the container
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"

check "runs as a regular user" test "$(on linux id -u)" = 1000
for tool in curl dig ip jq lsof ps shellcheck ss strace tree; do
  check "$tool is available" on linux sh -c "command -v $tool"
done
check "the home folder is writable" on linux sh -c 'touch ~/.probe && rm ~/.probe'
refuse "the system cannot be modified" "Permission denied" on linux touch /etc/probe
check "memory is limited to 256 MiB" on linux grep -qx 268435456 /sys/fs/cgroup/memory.max

C=$(docker compose -p "$LAB_COMPOSE_PROJECT" -f "$LAB_DIR/compose.yml" run -d --rm linux)
trap 'docker rm -f "$C" >/dev/null 2>&1 || true' EXIT
# The home is another one too, because the volume is shared.
docker exec "$C" mkdir /tmp/home
run() { docker exec -e HOME=/tmp/home "$C" bash -euo pipefail -c "cd ~ && $1" </dev/null; }

solve() {
  local name=$1 reason=$2 commands=$3
  check "$name: starts" run "scenario start $name"
  refuse "$name: is not solved at the beginning" "$reason" run "scenario check $name"
  check "$name: the solution works" run "cd ~/work/$name && { $commands
  } && scenario check $name"
  run "scenario stop $name"
}

GOOD_BACKUP='cat > backup.sh <<"EOF"
#!/usr/bin/env bash
set -euo pipefail
(($# == 2)) || exit 2
tmp=$(mktemp "$2.XXXXXX")
trap "rm -f -- \"\$tmp\"" EXIT
tar -C "$1" -cf - . | gzip > "$tmp"
mv -- "$tmp" "$2"
EOF'
solve disk-full "still too full" 'rm /mnt/disk/logs/.archive/app.log.1'
solve deleted-file "still too full" './service restart'
solve inodes "too many files" 'find /mnt/spool/sessions -type f -delete'
solve port "does not answer on port 8080" \
  'kill "$(lsof -t -iTCP:8080 -sTCP:LISTEN)" && sleep 0.5 && ./service start'
solve zombie "stops" 'sed -i "s/^    children += 1/    os.waitpid(pid, 0)/" worker.py && ./service restart'
solve memory "still running" 'sleep 2; kill "$(ps -C python3 -o pid= --sort=-rss | head -n 1)"; sleep 0.5'
solve cpu "still running" 'sleep 2; kill "$(ps -C python3 -o pid= --sort=-pcpu | head -n 1)"; sleep 0.5'
solve dns "is not 10.20.0.15" 'sed -i s/tset/test/ hosts && kill -HUP "$(cat .pid)" && sleep 0.5'
solve permissions "run.sh fails" 'chmod 700 app/config app/data app/run.sh && chmod 600 app/config/key.pem'
solve script "valid tar.gz" "$GOOD_BACKUP"
solve cron "fails from cron" 'sed -i "2i set -eu\ncd \"\$(dirname \"\$0\")\"\nPATH=\$PWD/tools:\$PATH" report.sh'
solve logs "does not exist" \
  'awk "\$9 ~ /^5/ { n[\$1]++ } END { for (ip in n) print n[ip], ip }" access.log | sort -rn | head -n 1 | cut -d" " -f2 > answer.txt'

# Solutions that look right, but are not.
bad() {
  local description=$1 name=$2 reason=$3 commands=$4
  run "scenario restart $name" >/dev/null
  refuse "$description" "$reason" run "cd ~/work/$name && { $commands
  } >/dev/null 2>&1; scenario check $name"
  run "scenario stop $name"
}
bad "disk-full: deleting the database is detected" disk-full "database" 'find /mnt/disk -type f -delete; mkdir -p /mnt/disk/db'
bad "deleted-file: only stopping the service is detected" deleted-file "does not answer" './service stop'
bad "inodes: deleting the mail is detected" inodes "mail was lost" 'find /mnt/spool -type f -delete'
bad "port: stopping everything is detected" port "8081" 'pkill python3; sleep 0.5; ./service start'
bad "zombie: only restarting is detected" zombie "stops" './service restart'
bad "zombie: removing the limit is detected" zombie "zombies" 'sed -i "s/= 30/= 100/" worker.py; ./service restart'
bad "zombie: stopping the worker is detected" zombie "not running" './service stop'
bad "memory: stopping every worker is detected" memory "healthy worker" 'pkill python3; sleep 0.5'
bad "cpu: kill -9 is detected" cpu "save its state" \
  'sleep 2; kill -9 "$(ps -C python3 -o pid= --sort=-pcpu | head -n 1)"; sleep 0.5'
bad "dns: pointing the alias directly is detected" dns "backend.lab.test" 'echo "10.20.0.15 api.lab.test" >> hosts; ./service restart'
bad "dns: breaking another name is detected" dns "www.lab.test" 'echo "10.20.0.15 backend.lab.test" > hosts; ./service restart'
bad "permissions: chmod 777 is detected" permissions "everyone" 'chmod -R 777 app'
bad "permissions: a readable key is detected" permissions "key can be read" 'chmod -R 755 app'
bad "script: set -e without pipefail is detected" script "cannot be read" \
  "$GOOD_BACKUP"$'\n''sed -i "s/set -euo pipefail/set -eu/" backup.sh'
bad "script: writing directly to the backup is detected" script "previous backup" \
  "$GOOD_BACKUP"$'\n''sed -i "/mktemp/c tmp=\$2" backup.sh; sed -i "/trap/d; /^mv/d" backup.sh'
bad "script: partial files are detected" script "left files" "$GOOD_BACKUP"$'\n''sed -i /trap/d backup.sh'
bad "script: losing hidden files is detected" script ".hidden" \
  "$GOOD_BACKUP"$'\n''sed -i "/^tar/c (cd \"\$1\" && tar -cf - *) | gzip > \"\$tmp\"" backup.sh'
bad "cron: changing like-cron is detected" cron "fails from cron" 'printf "#!/bin/sh\n./report.sh\n" > like-cron'
bad "cron: a fixed result is detected" cron "does not have the total" \
  'printf "#!/bin/bash\ncd \${0%%/*}\nmkdir -p out; echo 35 > out/report.txt\n" > report.sh'
bad "logs: the address with the most requests is detected" logs "not the address" 'echo 192.0.2.10 > answer.txt'
refuse "start does not overwrite your work" "already exists" run "scenario start logs"
refuse "unknown scenarios are rejected" "unknown scenario" run "scenario start ../x"
finish
