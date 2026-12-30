# Reports of Lost Context Rarely Mention an Error: data and code

Labels, protocol and scripts for a field study of 1,500 public GitHub issues about AI agent harnesses (the programs that run coding agents), and a small runtime check that accounts for every stored message when a prompt is rebuilt. The paper is not out yet; its link will go here.

**The question.** A long conversation does not fit into a model's context window, so the harness shortens it (*compaction*). When that goes wrong, is anybody told?

Share of reports in which somebody was shown an error:

| | Compaction tried and failed (128 reports) | Compaction never ran or did not help (149) | Content missing or repeated (174) |
|---|---|---|---|
| any error | 78% | 36% | 14% |
| raised by the harness, for example "compaction failed" | 41% | 14% | 10% |
| raised by the model provider, for example "prompt is too long" | 37% | 21% | 4% |

How to read it:

- First sample: 1,100 issues from eleven repositories, 729 of them about a failure of context management. The table covers 451 of these; the other 278 are other kinds of failure. Each repository has equal weight.
- **Most of the difference between the second and third column comes from the provider's errors.** For errors the harness raises itself, the gap is 4 points and its 95% interval includes zero.
- **The 36% comes mostly from compactions that never started:** an error was shown in 43 of those 90 reports, in 8 of 35 where too little was freed, and in 2 of 24 where the compaction hung or looped.
- **78 of the 82 LCM-X reports and 11 of the 80 lossless-claw reports were filed from our own account.** Without these 89 the first row reads 77%, 35%, 15%.
- Reports that do not say whether there was an error count as "no error". Among those that do say, the first row reads 89%, 60% and 22%.
- Second sample: 400 issues from four more repositories, 222 of them about such a failure. The order was predicted beforehand and held: 70%, 42%, 17%.
- **A model of another company (OpenAI) labelled all 1,500 issues on its own.** With its labels alone the first row reads 79%, 40%, 14% (134, 152 and 203 reports) and the gap between the last two is 26 points (95% interval 17 to 36); in the second sample 68%, 40%, 19%, a gap of 22 (5 to 38).
- A model of Google (the second company in the files below; OpenAI is the third) labelled the 451 reports of the table: 72%, 35%, 12%.

## Recompute the numbers

```bash
./reproduce.sh
```

Python 3.12 or later, no packages, no network, about fifteen seconds. The first block it prints, lines "any error", "harness raised it" and "provider raised it", is the table above.

## What is here

| Path | What it is |
|---|---|
| `data/first/reports.csv`, `data/new/reports.csv` | One row per issue, with its link and final labels. Start here |
| `data/*/labels-first-labeller.json`, `labels-second-labeller.json` | Labels before disputes were settled. First: Claude Opus 5.6. Second: Claude Sonnet 5.6 |
| `data/first/labels-gemini-150.json`, `labels-gemini-carbon.json`, `data/*/labels-openai-sol.json` | Labels by the models of two other companies (Gemini 4 Neon and Carbon, GPT-6.2 Sol), made without seeing ours: 150 issues; the 451 of the table and a random sheet; all issues of both samples |
| `data/*/key.json` | Repository, number, dates, state and linked merged pull requests of each issue |
| `data/*/frame/` | Every issue number that matched the search terms. The samples were drawn from these |
| `data/*/out/` | The final labels in the form the scripts read. `reproduce.sh` also writes its results here |
| `PROTOCOL.md` | The rules and the meaning of every label, with each change, its time and whether results were known |
| `prompts/` | The instructions the labelling models received |
| `check/` | The check (`accounting.py`), the code that connects it to two systems (`watch_lcmx.py`, `watch_hermes.py`) and its tests (`test_accounting.py`, needs pytest) |
| `CHECK-PLAN.md` | The plan of the check's tests, with changes |
| `results/` | Saved outputs, see `results/README.md` |
| `tools/` | Scripts of the field study |

### Columns of reports.csv

- `eligible`: whether the issue is about a failure of context management. If not, the label cells are blank. `not_applicable` means something else: the label makes no sense for this kind of failure.
- `failure_class`, `stall_mechanism`: the three columns of the table are `attempt_failed`; `never_started`, `hung`, `looped` or `freed_too_little`; and the classes `gone`, `dropped_by_summary`, `hidden` or `repeated`.
- `notice`: what the user was told. The table counts `error_shown` only if `notice_quote_found` is `found`.
- `failure_quote_found`, `notice_quote_found`, `on_disk_quote_found`: whether a passage of the issue was found that supports the label. The other labels were not checked this way.
- `reason`: the **first labeller's** one-line reason. Where the final label differs, it may argue for another one.

## What is not here

- **The text of the issues.** It belongs to the people who wrote it. The links lead to it. `results/content-kinds.json` holds quotes of at most 25 words.
- **A way to rerun every step.** Some scripts need the issue text, other intermediate files or checkouts of the systems, and are here to be read: `collect.py`, `sample.py`, `analyse.py`, `told.py`, `mech.py`, `carbon_labels.py` and `new_result.py` in `tools/`, and in `check/` everything except `accounting.py`, `cost.py` and `test_accounting.py`. Paths that start with `WORK` were folders on our machine.
- **Our private repository.** `PROTOCOL.md` and `CHECK-PLAN.md` name a few scripts, tables and commit ids that exist only there.

## Know before you use it

- **No person has checked the labels.** They come from language models. If you label some of the issues yourself, please open an issue here with your result, above all if it differs.
- **Reports are not failure rates.** They depend on who uses a project and who files.
- **We make one of the systems studied** (LCM-X), contribute to another (lossless-claw) and build plug-ins for a third (Hermes Agent).
- **The check is not ready to use as an alarm.** By the rule we had set, it caught 5 of 16 past bugs of LCM-X (3 with the first version of its adapter) and 1 of 7 of Hermes Agent. A plain count of messages, given the same facts, did as well except where an undo was declared by text (`check/count_only.py`): stored, minus summarized, minus left out on purpose, must equal shown.
- **If a label about your project is wrong,** open an issue here with its number and we will correct it.

## When things were written down

The study was developed in a private repository. These are its commit times (UTC; 25 December 2026 unless a date is given). They cannot be verified from here.

| Time | What was committed |
|---|---|
| 06:09 | Protocol, before any labelling |
| 06:39 | Plan of the check, before any of its code |
| 06:41 | The check, before any bug was run |
| 07:54 | Rule for reading the second company's labels, before any reply |
| 08:01 | Prediction for the four new projects. Collection of their issues started right after it. We had seen how many titles matched, and about 25 titles from one of the four |
| 08:23 | Rule for reading who raised the error, after two reviews had pointed to the problem and before our own computation |
| 30 December, 02:13 | Rule for reading the third company's labels, before any reply |
| 30 December, 02:14 | Rule for the plain count, before running it |
| 30 December, 02:30 | Rule for labelling all issues with the third company's model, before any packet was sent |

## Licence

Code: MIT. Labels, protocol and results: CC BY 4.0. See `LICENSE`.
