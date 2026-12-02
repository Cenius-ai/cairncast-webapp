#!/usr/bin/env bash
# CairnCast setup: install the test dependency and the `cairncast` console script.
# Installs project-level Python packages only, then EXITS. It never starts anything
# and never touches your real log.
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"

echo "==> upgrading pip, setuptools and wheel"
"$PYTHON" -m pip install --upgrade pip setuptools wheel \
  || echo "warning: could not upgrade pip/setuptools/wheel (offline?) - continuing with what is installed" >&2

echo "==> installing project dependencies"
"$PYTHON" -m pip install -r requirements.txt

echo "==> installing the cairncast console script (editable, no build isolation needed)"
"$PYTHON" -m pip install --no-build-isolation --no-deps -e .

echo "==> import self-check"
"$PYTHON" -c 'import cairncast; print("cairncast", cairncast.__version__, "imports cleanly")'

cat <<'DONE'

Setup complete. CairnCast needs no database and no config file: an empty log is
created on your first `cairncast add`.

  run it        cairncast --help        (or: python3 cairncast.py --help)
  demo          bash demo.sh            (seeds a temporary log and records a full run)
  sample data   python3 seed.py         (adds five example builds to your log)
  tests         python3 -m pytest
DONE
