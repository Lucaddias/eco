#!/usr/bin/env bash
# Runs every experiment in sequence (resumable). ~4-5 h on an M-series Mac.
set -e
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
for e in "voices --n 50" "noise --n 30" "speed --n 30" "autolang --n 30" "int4 --n 30"; do
  echo "=== $e $(date)"; $PY -u scripts/run_experiments.py $e 2>&1 | grep --line-buffered -E "^\[|Error|Traceback|line [0-9]"
done
echo "=== done $(date)"
