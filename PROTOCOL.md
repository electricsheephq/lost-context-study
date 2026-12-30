# Field study of context-management failures in agent harnesses: protocol v1

Written and committed before any report was labelled. What had been seen by then: the size of each repository's
frame, its closed and merged-fix counts, and five random titles per repository (used to write the eligibility rule).

**Question.** When agent harnesses lose, repeat, hide or mangle what an agent has seen, what goes wrong, does anybody
get told, and which checkable rule would have caught it? Does keeping a complete record remove the problem or move it?

**It is not a benchmark.** No tasks, no scores of systems, no ranking. Report counts depend on how many users a
project has and who files, so no rate per user and no "system X is worse" claim is made.

## Study 1: reports
- **Repositories (11).** Harnesses: Claude Code, Codex CLI, OpenClaw, Hermes Agent, OpenCode, Pi, Gemini CLI, Cline,
  Goose. Context engines that keep a complete record: LCM-X (ours), lossless-claw (we contribute to it).
- **Frame.** Public issues, created 2024-01-01 to 2026-12-24, whose title matches one of 15 terms (compaction,
  compact, compacted, compacting, autocompact, context compression, lost context, context lost, lost messages,
  messages lost, conversation history, session history, message history, duplicate messages, context window). Pull
  requests are excluded. Author logins are never stored.
- **Sample.** 100 reports per repository, drawn with seed 20261225 from the frame sorted by number. A labeller sees
  the title, the body (first 6,000 characters) and the first six comments (1,200 characters each), without the
  repository's name in the header.
- **Eligible:** the report describes a malfunction somebody observed, or shows from code or a reproduction, in
  compaction, storage of the conversation, or rebuilding of what the model sees. **Not eligible:** feature requests,
  questions, documentation, display-only layout, unrelated matches, too little text to tell.

### Labels (one value each; "not stated" is always allowed)
1. **Failure class** (the main thing that went wrong, not its cause or its consequence)
   - `gone`: content is missing from the durable record itself
   - `dropped_by_summary`: compaction ran as designed and its summary left out or distorted something needed
   - `hidden`: content is still stored, but the model or the user is not shown it (resume, undo, branch, view assembly)
   - `repeated`: content is stored or shown twice, or stale content comes back as if new
   - `malformed`: the rebuilt prompt is invalid or mis-ordered or mis-attributed (for example a split tool pair)
   - `no_progress`: compaction is needed but does not run, fails, hangs, loops or frees nothing
   - `needless`: compaction runs when it is not needed, too early or too often
   - `misaccounted`: size or window is computed wrongly, with no other failure described
   - `behaviour`: after a compaction the agent acts wrongly (old task again, ignored rule, unapproved action)
   - `cost_wait`: the complaint is only cost or waiting time
   - `other`
2. **Trigger:** automatic compaction, manual compaction, resume or restart, undo or edit, branch or fork, crash or
   kill, several sessions or subagents at once, model or provider switch, large tool output or attachment, upgrade,
   other, not stated.
3. **Notice:** `error_shown`, `silent` (the report says or shows that nothing told the user or agent, or it was found
   only by later behaviour or by inspecting files), `not_stated`.
4. **Still on disk:** for reports where content was missing from view: `yes`, `no`, `not_stated`, `not_applicable`.
5. **Consequence, worst stated:** `wrong_action`, `session_unusable`, `work_lost_or_redone`, `money_or_time`,
   `confusion_only`, `not_stated`.
6. **First rule broken**, from the contract below, or `none`.

### The contract (eight rules a harness could check while running)
- **R1 kept once:** a message shown to the user or the model is durably stored before the turn is acknowledged.
- **R2 not repeated:** replaying, retrying or resuming adds no unmarked second copy.
- **R3 accounted view:** whatever is stored but left out of the prompt is named there, with a way to open it.
- **R4 well formed:** the prompt sent is valid for the provider: pairs intact, order and roles kept.
- **R5 progress:** a compaction that is needed ends within a bound and makes the prompt smaller, or says it could not.
- **R6 standing rules:** instructions still in force reach the prompt word for word after compaction.
- **R7 same record, same view:** resume, undo, branch and restart show exactly what the record implies.
- **R8 true size:** the counted size and the window agree with the provider's, and compaction starts only on them.

### Labelling
Two models label every report separately (Claude Opus 5.6 and Claude Sonnet), from the same instructions and
blind to each other. A third call, blind to who said what, settles each disagreement. A model from another family
(Gemini) labels a random 150 of the reports; that agreement is reported beside the main one. Agreement is raw
percentage and Cohen's kappa per label. A blind sheet of 60 reports is prepared for a person; until a person has
filled it in, the paper says that no person has checked the labels.

### Analysis
Shares are over eligible reports, per repository, then averaged with equal weight per repository; 95% intervals from
10,000 bootstrap draws of reports within repositories. Frame-weighted shares are given as a check. The two
complete-record engines are compared with the nine harnesses descriptively only: our own agents file most LCM-X
reports, so the difference may be in the filing. LCM-X is also left out in a sensitivity run.

**What we expect** (written down so that it can be wrong): (E1) at least half of eligible reports describe a silent
failure; (E2) in the complete-record engines the main classes are not `gone` or `dropped_by_summary`; (E3) in at least
a quarter of reports of content missing from view the content was still on disk; (E4) at least 70% of eligible reports
break one of the eight rules.

## Study 2: what the projects check today
For the ten projects with public source (Claude Code's is not), at the latest full release on 2026-12-24: for each
rule, is there a mechanism that enforces or checks it at run time, and is there an automated test of it? Each "yes"
needs a file, a line and a quoted line of code; a script checks that the quote is there. "Not found" is not "absent".

## Conflict of interest
We make LCM-X, contribute to lossless-claw, and build plugins for Hermes Agent.

## Changes to this protocol
Any change is dated here with its reason, and says whether labels had been seen.

1. 2026-12-25T06:14Z, labelling running, no label read. The search terms can drive the mix of failures (a search for "lost
   messages" finds losses). Added: failure classes and silence are also reported separately for reports matched only by
   compaction terms and reports matched only by history terms.
2. Same time, clarification: labellers see no repository name in the header, but report text often names the product,
   so the labelling is blind to the other labeller and not to the project.
3. Same time, clarification: the unit is a report, not a distinct bug; several reports can describe one bug.
4. Same time, clarification: intervals resample each repository's count of positive reports (a binomial draw at the observed share), which is
   the same as drawing reports with replacement within the repository.

5. 2026-12-25T06:20Z, AFTER the first results were read. Bug fix: search phrases were stored with quotation marks, so "context
   window" was wrongly counted as a history term in the split of change 1. No other result uses the split.
6. Same time, after results. Expectation E1 failed: 45% of eligible reports describe a silent failure, not half or more.
   The split between stalled compactions (mostly loud) and missing or repeated content (mostly silent) was noticed in
   the results and is reported as exploratory, not as a prediction.
7. Same time, after results. Added check: a separate reader must give an exact quote from the report for each failure,
   notice and on-disk label, or say there is none; a script looks for the quote in the text the labellers saw. Shares
   are recomputed with unsupported notice and on-disk labels set to "not stated". The same reader also records whether
   the failure was met in use or found by reading or testing code, because our own agents file many LCM-X reports.
8. 2026-12-25T06:23Z, after results. Study 2's "partial" was common and says little. Added six exact yes/no questions for the same
   ten releases, each answered by two readers who do not see each other: does the prompt after compaction say that
   messages were removed (Q1), how many or which (Q2), and how to open them (Q3); is stored compared with shown and a
   mismatch reported (Q4); is a failed compaction shown to the user (Q5); is the new size checked (Q6). Disagreements
   are settled by reading the cited code.
9. 2026-12-25T06:24Z, after results. The quote check found no supporting text for 136 of 327 "silent" labels (the labellers inferred
   silence because no error was mentioned), and for 3 of 258 "error shown" labels. The paper's main comparison now
   counts only notice and on-disk labels with a quote that a script found in the report; the rest count as "not
   stated". The shares as first labelled are given beside it.
10. Correction to the text above: "our own agents file most LCM-X reports" was an assumption. In the sample, 36 of 82
   eligible LCM-X reports carry an agent mark; 60 of 82 were found by reading or testing code.
11. 2026-12-25T06:27Z. Deviation found after the results: the harness gave every labelling agent an advisor tool backed by another model
   (Claude Fable 5.2). Labeller A never used it; labeller B received advice in 11 of 55 batches and the tie-breaker in
   2. tools/advisor_use.py recomputes agreement and the main counts on the 42 batches without advice: unchanged.
12. 2026-12-25T06:30Z, after results and after an independent review. The review showed that "no progress" mixes attempts that fail
   (which normally raise an error) with compactions that never start, hang, loop or free nothing. Added: two labellers,
   blind to each other and to the notice label, give each no-progress report a mechanism; for each report with a
   quoted error they also say whether the provider or the harness raised it. Disputes go to a third call. Labellers
   are told not to use the advisor tool. The headline is rewritten to whatever this shows.
13. 2026-12-25T06:33Z. Flaw in change 12, found after its labels were read: the header of each report listed the questions to answer
   and so revealed which reports had a quoted error. The mechanism labels are redone for all 287 reports with a neutral
   header by two new labelling runs; the paper uses only the redone labels. The first set is kept for comparison.
14. 2026-12-25T07:54Z, after results. The blind sheet of 60 reports goes to a model of another company (Gemini 4 Carbon) and not to a
   person, by the author's decision. The paper keeps saying that no person has checked the labels. The sheet holds only six
   reports of missing or repeated content, so the same model also labels, blind, all 451 reports in the three compared groups
   (490 reports with the sheet, tools/carbon_pack.py). It sees the instructions the first labellers had, the mechanism
   definitions and the quote rule, and none of our labels. A script checks its quotes; without a found quote its notice
   counts as not stated. Written before any reply was read:
   (a) main test: in OUR groups, with ITS notice labels, equal weight per repository, an error is shown less often for missing or
       repeated content than for stalls that were not failed attempts, and the 95% interval of the gap excludes zero.
       If not, the abstract and the title claim are withdrawn or rewritten.
   (b) the same with ITS classes and mechanisms within these 490 reports, which are not a random sample.
   (c) agreement (percent and kappa) with our final labels, for the sheet and for the 451; notice below kappa 0.6 is reported as weak.
   Limits known now: another variant of the same family labelled 150 of the reports before, it works from our definitions, and
   the same model reviewed the draft in another conversation and so argued against this claim before.
15. 2026-12-25T08:00Z, after results. A test on projects that nobody here has sampled. The comparison in the paper came from its own data;
   this asks whether it holds elsewhere. Repositories, chosen by the author for size and kind before any of their reports was
   sampled or labelled: pingdotgg/t3code (a control layer over other agents that keeps its own copy of the conversation), QwenLM/qwen-code,
   Kilo-Org/kilocode, github/copilot-cli. Seen before this was written: their star counts, how many titles match, and about 25
   titles of t3code issues. Same terms, dates, seed, 100 reports each (all if there are fewer), same text limits, same
   instructions, two blind labellers and a tie-breaker, the quote check and the mechanism labels as in changes 12 and 13. Labellers
   are told not to use the advisor tool. The four are never mixed into the first sample's numbers.
   **Prediction (main test):** averaged over the four with equal weight, an error is shown less often in reports of missing or repeated
   content than in reports of stalls other than failed attempts, and the 95% bootstrap interval of the gap excludes zero.
   Second: less often than for failed attempts, same rule. Third: the share for missing or repeated content is at most 25%.
   Holds = the interval excludes zero in the predicted direction. Unclear = it includes zero. Fails = it excludes zero the other way.
   All three outcomes are reported in the abstract. With about 60 reports per group a gap of 22 points would be found about
   four times in five, so "unclear" is a real possibility. Also reported: each project alone, and the four without t3code,
   which passes on the errors of the agents below it.
16. 2026-12-25T08:00Z, after results, exploratory. tools/time_trend.py splits each repository's eligible reports at its median date and
   compares the shares. Nothing was predicted. More reports over time say nothing about more failures.
17. 2026-12-25T08:01Z, before any label of the four new projects exists; the sample is drawn. Two scorecard reviews asked for these readings, for both samples:
   without reports matched only by "context window" (the words occur in error messages, so the search may favour stalls with an
   error); only reports that state either answer; lost content alone (gone, hidden, dropped) and repeated content apart; without
   faults on the screen only (first sample). The main test of change 15 stays as written, t3code included. Both reviewers would
   leave t3code out, since the agent below it may be at fault, so the result without it stands beside the main one.
   Qwen Code and Kilo Code are said to descend from projects in the first sample: related, not independent.
18. 2026-12-25T08:23Z, after results and after two further scorecard reviews, both of which found the same flaw: most errors in the stalls that
   were not failed attempts were raised by the model provider (30 of 53), so the gap may say who catches a failure and not how
   harnesses treat it. Added, in tools/who_raised.py, with the labels of change 12 for the first sample: the share of each group in
   which the HARNESS raised an error, and the share in which the PROVIDER did, equal weight per repository, bootstrap interval, and
   the gap in each. The reviewers' pooled arithmetic (harness 14% against at most 10%) was seen before this was written. For the four new projects
   nobody has labelled who raised the errors: two blind labellers and a tie-breaker do it for every report with a quoted error,
   with the definitions of change 12. Reading fixed now: if the interval of the harness-only gap includes zero, the paper says that
   harnesses are about equally quiet on both and that the provider makes the difference, in the abstract, the contributions and the
   conclusion, and no sentence says that harnesses announce stalls more often than lost content. The provider-only gap is reported beside it.
   Also added, with the kinds of fault of Study 3 (two labellers): the main comparison without screen-only reports, and restricted to
   faults of the prompt or the record.
19. 2026-12-25T08:25Z, after results. Two reviews say that reports of one bug are counted as independent. One reader per repository (Claude Opus 5.6) gets the
   compared reports of that repository (first sample and the four new projects), without any label, and groups those that describe the same
   underlying bug. The main comparison (any error, harness only, provider only) is then given with one report per bug (a group counts
   once, with the mean of its reports), and with whole groups resampled within each repository. A group whose reports fall into different
   failure groups counts once in each. If the gap in any error no longer excludes zero in this reading, the abstract says so.
   Also corrected: the first cross-check by Gemini covered 150 reports and all were answered, but the agreement had been computed when 90
   answers were in; tab-agree now uses all 150 (notice kappa 0.72, not 0.75).
20. 2026-12-25T09:07Z, clarification for readers of the data; no label and no number of the paper changes. (a) Codes used in the data that are described
   only in words above. Trigger: auto_compaction, manual_compaction, resume_restart, undo_edit, branch_fork, crash_kill, concurrency (several
   sessions or subagents at once), model_switch, large_output, upgrade, other, not_stated. Stall mechanism: attempt_failed, never_started,
   hung, looped, freed_too_little, unclear. Who raised the error: harness, provider, other, unclear. Where it was found: met_in_use,
   found_by_inspection_or_test, not_stated. (b) The tie-breaker could choose a value that neither labeller gave; it did so once (F0492).
   (c) time_trend.py printed 0 for "closed with a merged fix linked" because it read the field in the wrong form; the paper never used it.
21. 2026-12-30T02:13Z, after results. A third company. An OpenAI model (GPT-6.2 Sol, high effort) labels the same 490 reports blind that
   Gemini 4 Carbon labelled under change 14: the same packets, instructions and definitions, no tools, no network, none of our labels and
   none of Carbon's. The same script checks its quotes; without a found quote its notice counts as not stated. Before any reply was read:
   (a) main test: in OUR groups with ITS notice labels, equal weight per repository, the 95% interval of the gap between stalls that were
       not failed attempts and missing or repeated content excludes zero, with fewer errors for content. If not, the abstract says so
       and the claim is weakened to what all companies' labels support.
   (b) the same with ITS groups. (c) agreement with our final labels and with Carbon's; notice below kappa 0.6 is reported as weak.
   (d) a vote: notice as at least two of the three companies give it (ours, Carbon, Sol), in our groups, same rule.
   All four are reported whatever they show. A packet that fails or is refused is sent once more unchanged; what is still missing is
   counted and left out, and named. Limits known now: it works from our definitions, and all three may share a habit.
22. 2026-12-30T02:30Z, after results. Two reviews of the draft (one of them by a model of the third company, in another conversation) pointed out that
   the relabelling of changes 14 and 21 saw only reports that our labellers had put into the three groups, so it could take reports out and
   bring none in. The third company's model (GPT-6.2 Sol, high effort) therefore labels everything else as well: the 610 reports of the
   first sample it has not seen and all 400 of the new projects, with the same instructions, blind as before. In a second pass it says who
   raised each error for which its own quote was found (the instructions of change 18). Fixed before any packet was sent:
   (a) its own labels alone, from eligibility to groups, equal weight per repository: the 95% interval of the gap between the other stalls and
       missing or repeated content excludes zero, with fewer errors for content, in the first sample; and the same in the new projects.
   (b) with its own sources: the gap for errors of the harness and for errors of the provider, both samples.
   (c) how many reports enter and leave each group against our labels.
   All are reported whatever they show. If (a) fails in the first sample, the main claim is weakened in title and abstract.
23. 2026-12-30T02:34Z, after results. The paper reported how a model of the drafting company read a random sample of the quotes (34 of the 81 behind "silent" for
    missing or repeated content, 40 of the 255 behind "error shown"); its verdicts were not saved, so that reading is withdrawn. Two models of
    the other companies (Gemini 4 Carbon, GPT-6.2 Sol) now read ALL 336 quotes, each alone, the quote only, in random order. For "silent":
    outright (says that there was no error, warning or notice, or calls the loss silent) | by_effect (shows that it was found through later
    behaviour or by inspecting files or code) | no (does not support that nobody was told). For "error shown": yes (shows an error, warning,
    refusal or other message that somebody saw) | no. Reported: both readings, and how often the two agree. Fixed before either was sent.
24. 2026-12-30T02:53Z, after results, asked for by the last review. tools/quote_support.py repeats the main comparison counting an error only if the readers
    of change 23 accept its quote: both readers, gap 22 points (13 to 31). Exploratory; nothing was fixed beforehand.
25. 2026-12-30T07:52Z, after results, asked for by a last review from the LCM-X project. Exploratory; the reviewer's counts were seen before this was written. tools/stall_kinds.py
   (a) splits the stalls that were not failed attempts into never started, freed too little, and hung or looped, with the sources of change 18 and, pooled, the labels of
   the two other companies; (b) repeats the comparison without the 89 eligible reports filed from our own GitHub account (results/filed-by-us.json, read from GitHub on
   30 December 2026: 78 of 82 in LCM-X, 11 of 80 in lossless-claw). Before, the paper said only that at least 33 of the 82 were filed by our agents, which was true and misleading.
   Recounted: 33 of the 78 carry an issue label for agents and 31 the agents' mark in the text, 43 one or the other. How the 36 in change 10 was counted is not recorded; the paper uses the 43.
   Three model readers and Gemini 4 Carbon then checked the changed passages; the split of the four new projects does not follow the first sample for "freed too little", and the paper says so.
