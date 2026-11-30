#!/usr/bin/env bash
# Copies a file atomically. Replace run() with your task.
set -Eeuo pipefail
shopt -s inherit_errexit

readonly LOCK=${LOCK:-${XDG_RUNTIME_DIR:-$HOME}/script.lock}

usage() { echo "Usage: ${0##*/} [--dry-run] SOURCE TARGET"; }
log() { printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" >&2; }
die() {
  log "error: $1"
  exit "${2:-1}"
}

tmp=
cleanup() { if [[ -n $tmp ]]; then rm -f -- "$tmp"; fi; }
trap cleanup EXIT
trap 'log "error: line $LINENO: $BASH_COMMAND"' ERR
trap 'exit 130' INT
trap 'exit 143' TERM

run() {
  local source=$1 target=$2
  # In the same folder, so that mv is atomic.
  tmp=$(mktemp -- "$target.XXXXXX")
  cat -- "$source" >"$tmp"
  mv -T -- "$tmp" "$target"
  tmp=
}

main() {
  local dry_run=0
  while (($#)); do
    case $1 in
      -h | --help)
        usage
        return
        ;;
      --dry-run) dry_run=1 ;;
      --)
        shift
        break
        ;;
      -*) die "unknown option: $1" 2 ;;
      *) break ;;
    esac
    shift
  done
  if (($# != 2)); then
    usage >&2
    exit 2
  fi
  [[ -f $1 && -r $1 ]] || die "cannot read: $1"

  exec 9>"$LOCK"
  flock -n 9 || die "another copy is running" 75

  if ((dry_run)); then
    log "would copy '$1' to '$2'"
    return
  fi
  run "$1" "$2"
  log "copied '$1' to '$2'"
}

main "$@"
