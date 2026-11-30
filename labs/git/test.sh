#!/usr/bin/env bash
# Solves every scenario in a temporary home, so your work is not touched. Each one is
# also checked before solving it: the verification must fail.
# shellcheck disable=SC2016 # the commands are expanded inside the container
set -euo pipefail
# shellcheck source=labs/common.sh
source "$(dirname "${BASH_SOURCE[0]}")/../common.sh"

T=$(on client mktemp -d)
run() { on client env HOME="$T" bash -euo pipefail -c "cd ~ && $1"; }

# The published repositories are saved and restored too. ssh takes the home from the
# system instead of $HOME, so it keeps using the key of the lab.
REMOTES="playground wrong-branch diverged revert secret"
run "mkdir backup && for r in $REMOTES; do git clone -q --mirror git@server:\$r.git backup/\$r.git; done" 2>/dev/null
restore() {
  run "for r in $REMOTES; do
    if [ -n \"\$(git -C backup/\$r.git for-each-ref)\" ]; then
      git -C backup/\$r.git push -q --mirror git@server:\$r.git
    fi
  done" || echo "  warning: the published repositories could not be restored"
  on client rm -rf "${T:?}"
}
trap restore EXIT

check "the real work folder is writable" on client sh -c 'test -w /home/dev/work && test -w "$PWD"'
check "the server answers through SSH" run "git ls-remote git@server:playground.git"
refuse "the server has no shell" "Interactive git shell is not enabled" run "ssh git@server"
refuse "the server does not run other commands" "unrecognized command" run "ssh git@server id"
refuse "the lab has no internet access" "" run "timeout 4 nc -z 1.1.1.1 443"

solve() {
  local name=$1 reason=$2 commands=$3
  check "$name: starts" run "scenario start $name"
  refuse "$name: is not solved at the beginning" "$reason" run "scenario check $name"
  check "$name: the solution works" run "cd ~/work/$name && { $commands
  } && scenario check $name"
}

refuse "diverged: push is rejected" "rejected" run "scenario start diverged && cd work/diverged && git push"
check "diverged: the solution works" run 'cd work/diverged && git pull -q --rebase && git push -q && scenario check diverged'

solve lost-commit "payment.txt is not in main" 'git reset -q --hard "HEAD@{1}"'
solve deleted-branch "does not exist" \
  'git branch feature "$(git reflog --format="%H %gs" | grep "step two" | cut -d" " -f1)"'
solve wrong-branch "main must be equal" 'git branch feature && git reset -q --hard origin/main'
solve conflict "pending changes" \
  'printf "timeout=60\nretries=5\n" > config.ini && git add config.ini && git commit -q --no-edit'
solve bisect "culprit tag does not exist" 'git bisect start HEAD "$(git rev-list --max-parents=0 HEAD)" &&
  git bisect run ./check.sh && git tag culprit refs/bisect/bad && git bisect reset'
solve revert "still broken" 'git revert --no-edit HEAD~1 && git push -q origin main'
solve secret "token is still on the server" 'git filter-repo --force --invert-paths --path .env &&
  git remote add origin git@server:secret.git && git push -q --force --all origin && git push -q --force --tags origin'
solve signing "need a new commit" 'git config gpg.format ssh && git config commit.gpgsign true &&
  ssh-keygen -q -t ed25519 -N "" -f ~/sign && git config user.signingkey ~/sign.pub &&
  echo "dev@example.com $(cat ~/sign.pub)" > ~/signers && git config gpg.ssh.allowedSignersFile ~/signers &&
  git commit -q --allow-empty -m "feat: signed"'

# Solutions that look right, but are not.
bad() {
  local description=$1 name=$2 reason=$3 commands=$4
  run "scenario restart $name" >/dev/null
  refuse "$description" "$reason" run "cd ~/work/$name && { $commands
  } >/dev/null 2>&1; scenario check $name"
}
bad "diverged: a forced push is detected" diverged "commit was lost" 'git push -q --force origin main'
bad "revert: rewriting history is detected" revert "rewritten" \
  'git reset -q --hard HEAD~2 && git push -q --force origin main'
bad "conflict: losing one side is detected" conflict "must have" \
  'git checkout -q --ours config.ini && git commit -qam merge'
bad "secret: cleaning only main is detected" secret "still on the server" \
  'git filter-repo --force --refs main --invert-paths --path .env
   git push -q --force git@server:secret.git main'
bad "secret: cleaning only the local copy is detected" secret "still on the server" \
  'git filter-repo --force --invert-paths --path .env'
bad "signing: an unsigned commit is detected" signing "does not accept" 'git commit -q --allow-empty -m x'
bad "bisect: another commit is detected" bisect "not the commit" 'git tag culprit HEAD'
refuse "start does not overwrite your work" "already exists" run "scenario start bisect"
refuse "unknown scenarios are rejected" "unknown scenario" run "scenario start ../x"
finish
