# Lost context rarely raises an error: data and code

Labels, protocol and scripts for a field study of 1,500 public bug reports about AI agent harnesses (the programs that run coding agents), and a small runtime check that accounts for every stored message when a prompt is rebuilt.

**The question:** when an agent's harness loses, repeats or fails to compact its context, is anybody told?

| Somebody was shown an error | Compaction tried and failed | Compaction never ran or did not help | Content missing or repeated |
|---|---|---|---|
| by anyone | 78% | 36% | 14% |
| by the harness | 41% | 14% | 10% |
| by the model provider | 37% | 21% | 4% |

First sample: 1,100 reports from eleven repositories, 729 of them about a failure of context management; equal weight per repository. A test on 400 reports from four more repositories was predicted beforehand and gave the same order (70%, 42%, 17%).

## Recompute the numbers

```bash
./reproduce.sh
```

Python 3.12 or later, no packages, no network, about ten seconds.

## What is here

| Path | What it is |
|---|---|
| `data/first/reports.csv`, `data/new/reports.csv` | One row per report: issue link, final labels, whether a quote backed them, a one-line reason. Start here |
| `data/*/labels-first-labeller.json`, `labels-second-labeller.json` | What each labeller said before disputes were settled |
| `data/first/labels-gemini-150.json`, `labels-gemini-carbon.json` | Labels by a second company's models, made without seeing ours |
| `data/*/frame/` | Every issue number that matched the search terms (the samples were drawn from these) |
| `data/*/key.json`, `data/*/out/` | The same labels in the form the scripts read |
| `PROTOCOL.md` | The rules, with every change, its time and whether results were known |
| `prompts/` | The instructions the labelling models received |
| `check/accounting.py` | The check. `watch_lcmx.py` and `watch_hermes.py` connect it to two systems; `test_accounting.py` needs pytest |
| `CHECK-PLAN.md`, `results/README-check.md` | The plan of the check's tests, and where their numbers come from |
| `results/` | Saved outputs, the reading of ten projects' source code, the fixed bugs that were used |
| `tools/` | Scripts. The ones in `reproduce.sh` run from this repository alone |

## What is not here

- **The text of the issues.** It belongs to the people who wrote it. The links lead to it. `results/content-kinds.json` holds quotes of at most about 25 words.
- **A way to rerun every step.** `collect.py`, `sample.py`, `analyse.py`, `told.py`, `mech.py`, `carbon_labels.py`, `new_result.py`, `fig_who.py` and the bug runs in `check/` need the issue text, other intermediate files or checkouts of the systems. They are here to be read. Paths that start with `WORK` were folders on our machine.

## Know before you use it

- **No person has checked the labels.** They come from language models: Claude Opus 5.6 and Claude Sonnet 5.6, with a tie-breaker, and Gemini 4 as a cross-check. If you label some of the reports yourself, please open an issue with your result, above all if it differs.
- **Reports are not failure rates.** They depend on who uses a project and who files.
- **We make one of the systems studied** (LCM-X), contribute to another (lossless-claw) and build plug-ins for a third (Hermes Agent).
- **If a label about your project is wrong,** open an issue with its number and we will correct it.

## When things were written down

The study was developed in a private repository. These are its commit times (UTC, 25 December 2026). They cannot be verified from here.

| Time | What was committed |
|---|---|
| 06:09 | Protocol, before any labelling |
| 06:39 | Plan of the check, before any of its code |
| 06:41 | The check, before any bug was looked at |
| 07:54 | Rule for reading the second company's labels, before any reply |
| 08:01 | Prediction for the four new projects, before their reports were collected |
| 08:23 | Rule for reading who raised the error, after two reviews had pointed to the problem and before our own computation |

## Licence

Code: MIT. Labels, protocol and results: CC BY 4.0. See `LICENSE`.
