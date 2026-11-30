# shellcheck shell=bash
# Helpers shared by the lab tests.
LAB_DIR=$(cd "$(dirname "${BASH_SOURCE[1]}")" && pwd)
passed=0
failed=0

on() {
  local service=$1
  shift
  docker compose -p "$LAB_COMPOSE_PROJECT" -f "$LAB_DIR/compose.yml" exec -T "$service" "$@" </dev/null
}

report() {
  if [[ $1 == ok ]]; then
    passed=$((passed + 1))
    echo "  ok    $2"
  else
    failed=$((failed + 1))
    echo "  FAIL  $2"
    printf '          %s\n' "${3:-}"
  fi
}

# check <description> <command...>: the command must succeed.
check() {
  local description=$1 output
  shift
  if output=$("$@" 2>&1); then report ok "$description"; else report fail "$description" "$output"; fi
}

# refuse <description> <text> <command...>: it must fail, and for the expected reason.
refuse() {
  local description=$1 text=$2 output
  shift 2
  if output=$("$@" 2>&1); then
    report fail "$description" "the command succeeded"
  elif [[ $output != *"$text"* ]]; then
    report fail "$description" "expected '$text', got: $output"
  else
    report ok "$description"
  fi
}

finish() {
  echo "  $passed passed, $failed failed"
  ((failed == 0))
}
