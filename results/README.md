# Saved outputs

| File | What it holds | Made by |
|---|---|---|
| `who-raised.json`, `error-source.json` | Main table: errors by who raised them; the label for each error | `tools/who_raised.py`; labels |
| `review-checks.json` | The same comparison under other readings | `tools/review_checks.py` |
| `one-per-bug.json`, `same-bug-groups.json` | The comparison with one report per bug; which reports describe the same bug | `tools/one_per_bug.py`; labels |
| `time-trend.txt` | Change over time | `tools/time_trend.py` |
| `told.json`, `mech.json` | Shares who were told, by kind of stall, with variants | `tools/told.py`, `tools/mech.py` |
| `results.json`, `numbers.json` | Shares of every label, agreement between labellers; the same as used in the text | `tools/analyse.py` |
| `loud_silent.json` | **Replaced.** An earlier comparison that put all stalls in one group (287 reports) | |
| `carbon-agreement.json`, `gemini-150-agreement.json` | Agreement with the other company's labels | `tools/carbon_labels.py` |
| `content-kinds.json` | Kind of fault behind each report of missing or repeated content, two labellers, short quotes | labels |
| `evidence-status.json` | Whether a supporting passage was found | labels |
| `source-rules.json`, `six-questions.json` | Reading of ten projects' source code | labels |
| `new-projects/` | The same for the four new projects | |
| `fixed-bugs-selected.json`, `bugs-*.json`, `after-fix-alarms-judged.json`, `planted.json`, `hermes-clean.json` | Tests of the check, see `README-check.md` | `check/` |
