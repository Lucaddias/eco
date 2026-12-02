#!/usr/bin/env bash
# Second batch: E6 stress test and E7 context biasing (resumable).
set -e
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
for e in "stress" "stressgold" "lint" "context --n 20" "sizes --n 20" "minilangs --n 20"; do
  echo "=== $e $(date)"; $PY -u scripts/run_experiments.py $e 2>&1 | grep --line-buffered -E "^\[|Error|Traceback|line [0-9]"
done
echo "=== done $(date)"
