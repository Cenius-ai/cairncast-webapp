#!/usr/bin/env bash
# CairnCast demo - exercises the tool end to end, non-interactively.
# Runs against a temporary log so your real ~/.cairncast is never touched.
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
DEMO_HOME="${CAIRNCAST_HOME:-$(mktemp -d "${TMPDIR:-/tmp}/cairncast-demo.XXXXXX")}"
export CAIRNCAST_HOME="$DEMO_HOME"

say() { printf '\n$ %s\n' "$*"; }
run() { say "cairncast $*"; "$PYTHON" cairncast.py "$@"; }
try() {
  # run a command that is expected to report an error and show its exit code
  set +e
  "$@"
  local status=$?
  set -e
  printf '(exit %s)\n' "$status"
}

printf '===== CairnCast demo =====\n'
printf 'demo log: %s/builds.json\n' "$CAIRNCAST_HOME"

say "cairncast --help"
"$PYTHON" cairncast.py --help

run --version
run list

printf '\n===== seed five example builds =====\n'
say "python3 seed.py"
"$PYTHON" seed.py

run list
run show 4

printf '\n===== log a build by answering the prompts (piped stdin) =====\n'
say "printf '<answers>' | cairncast add"
printf 'Driftwood cairn\n7\nStacked against the dune fence, three stones reused from yesterday\n14\n21\nw\n' \
  | "$PYTHON" cairncast.py add

printf '\n===== log a build without prompts, using flags =====\n'
run add --name "Slate triangle" --stones 3 --notes "Three slate plates, one point of contact each" \
  --wind 18 --gust 26 --direction SE

printf '\n===== rate, re-rate and inspect =====\n'
run rate 5 3
run rate 5 5
run list
run show 7

printf '\n===== delete: cancel, then confirm with --yes =====\n'
say "printf 'n' | cairncast delete 6"
printf 'n\n' | "$PYTHON" cairncast.py delete 6
run delete 6 --yes
run list

printf '\n===== error handling (usage error, validation error, broken log) =====\n'
try "$PYTHON" cairncast.py frobnicate
try "$PYTHON" cairncast.py rate 1 9
try "$PYTHON" cairncast.py show 99

BROKEN_HOME="$(mktemp -d "${TMPDIR:-/tmp}/cairncast-broken.XXXXXX")"
printf '{"version": 1, "builds": [' > "$BROKEN_HOME/builds.json"
say "CAIRNCAST_HOME=$BROKEN_HOME cairncast list"
CAIRNCAST_HOME="$BROKEN_HOME" "$PYTHON" cairncast.py list && status=0 || status=$?
printf '(exit %s)\n' "$status"

printf '\ndemo complete - the temporary log lives at %s\n' "$CAIRNCAST_HOME"
