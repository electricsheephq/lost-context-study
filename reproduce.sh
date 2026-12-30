#!/usr/bin/env bash
# Recomputes the main numbers from the labels in data/. Needs Python 3.12 or later, no packages, no network. About fifteen seconds.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
"$PY" -c 'import sys; sys.exit("Python 3.12 or later is needed; set PYTHON=/path/to/python3.12") if sys.version_info < (3, 12) else None'
echo "== Main table, first sample: who was shown an error, and who raised it"
"$PY" tools/who_raised.py data/first results
echo "== The same by majority of three companies"
"$PY" tools/vote.py data/first data/first/labels-gemini-carbon.json data/first/labels-openai-sol.json data/first/out/vote.json
echo "== The same with the labels of the third company alone, first sample, then new projects"
"$PY" tools/one_company.py data/first data/first/labels-openai-sol.json
"$PY" tools/one_company.py data/new data/new/labels-openai-sol.json
echo "== The same for the four new projects"
"$PY" tools/who_raised.py data/new results/new-projects results/new-projects/error-source.json
echo "== Other readings, first sample"
"$PY" tools/review_checks.py data/first results
echo "== Other readings, new projects"
"$PY" tools/review_checks.py data/new results/new-projects
echo "== One report per bug, first sample, then new projects"
"$PY" tools/one_per_bug.py data/first results/error-source.json results/same-bug-groups.json
"$PY" tools/one_per_bug.py data/new results/new-projects/error-source.json results/new-projects/same-bug-groups.json
echo "== New projects: stricter interval, one project left out at a time, permutation test"
"$PY" tools/small_tests.py
echo "== By kind of stall, and without the reports filed from our own account, first sample, then new projects"
"$PY" tools/stall_kinds.py data/first results/filed-by-us.json first results/error-source.json results/stall-kinds.json data/first/labels-gemini-carbon.json data/first/labels-openai-sol.json
"$PY" tools/stall_kinds.py data/new results/filed-by-us.json new results/new-projects/error-source.json results/new-projects/stall-kinds.json data/new/labels-openai-sol.json
echo "== Change over time, first sample"
"$PY" tools/time_trend.py data/first
