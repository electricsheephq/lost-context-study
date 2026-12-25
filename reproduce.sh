#!/usr/bin/env bash
# Recomputes the main numbers from the labels in data/. Needs Python 3.12 or later, no packages, no network. About ten seconds.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
"$PY" -c 'import sys; sys.exit("Python 3.12 or later is needed") if sys.version_info < (3, 12) else None'
echo "== Tables 4 and 6: who raised the error (first sample, then the four new projects)"
"$PY" tools/who_raised.py data/first results
"$PY" tools/who_raised.py data/new results/new-projects results/new-projects/error-source.json
echo "== Table 4 and Section 4.3: further readings"
"$PY" tools/review_checks.py data/first results
"$PY" tools/review_checks.py data/new results/new-projects
echo "== Section 8: one report per bug"
"$PY" tools/one_per_bug.py data/first results/error-source.json results/same-bug-groups.json
"$PY" tools/one_per_bug.py data/new results/new-projects/error-source.json results/new-projects/same-bug-groups.json
echo "== Section 4.3: stricter interval and permutation test"
"$PY" tools/small_tests.py
echo "== Section 9: change over time"
"$PY" tools/time_trend.py data/first
