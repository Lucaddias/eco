#!/usr/bin/env bash
# Full pipeline: all experiments (resumable), then the summary. Detached-friendly.
cd "$(dirname "$0")/.."
./scripts/run_all.sh
./scripts/run_more.sh
.venv/bin/python scripts/summarize.py > results/logs/summary.log 2>&1
echo "=== pipeline finished $(date)"
