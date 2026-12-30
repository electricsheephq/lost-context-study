# Study 3: a check that accounts for every stored message

Written before any checker code and before any fault was run. Changes are added at the end with a date and a reason.

## Question
The reports (study 1) say that missing and repeated content seldom raises an error. Would a small check, run each
time a harness rebuilds the prompt, turn these failures into errors? At what price in false alarms, time and code?

## The check
A pure function over four inputs: the stored messages, the outgoing prompt, the coverage the harness declares
(which stored messages each summary stands for, and which were left out for a named reason), and the window size.
Every stored message must be exactly one of: shown, covered by a summary that is itself shown, or left out for a
declared reason. Every message in the prompt must be stored, a declared summary, or declared as injected.
Three levels, reported apart, because they ask more and more of a harness:
- L1 stored messages and prompt only (nothing declared);
- L2 with declared coverage;
- L3 with a count of messages taken in, made before storage.

It does not read what a summary says. A fact lost inside a summary passes. A message that never reached the harness
passes. Both are stated as limits, not discovered afterwards.

## Systems
- Hermes Agent v1.1.0 (064c0c9d) with its built-in compressor. The source reading in study 2 uses v1.1.1; the local
  copy is one patch older.
- LCM-X v0.34.2 (4b375124), the authors' own engine, in the same host.
No model is called: a stub writes the summaries. Sessions are synthetic and seeded. No user data.

## Test A (main): real bugs that were fixed
Fixed bugs from the history of both projects in which content went missing, came back twice, was hidden, or left the
prompt malformed, and whose fix came with a test. Selection by a written rule, by readers who do not see the checker;
every candidate that is dropped is listed with the reason. For each: run the scenario of the fix's own test on the
code before the fix and after it.
- caught: the check fires before the fix and is quiet after it;
- missed: quiet on both; false: fires after the fix.
Also recorded: did the code before the fix say anything itself (error, warning, log line)?

## Test B: planted faults
Fault kinds come from the reports on missing and repeated content, written by readers who do not see the checker.
Two labellers then assign every such report to a kind, so detection can be weighted by how often a kind occurs in the
field. Planting a fault and finding it is partly circular; Test B maps the limits of the check and is not its proof.

## Test C: false alarms and cost
Sessions without faults, including lawful edits: undo, branch, resume, rewind, a changed model, an oversized result.
False alarms per rebuild; added time per rebuild at 100, 1,000 and 10,000 stored messages; lines of code.

## Test D: open bugs in our own engine
Run the check on LCM-X v0.34.2 as shipped. What it finds that is not yet known is reported, fixed on a branch, and
the tests are run again. Fixes are reported apart from the first result.

## Expectations, written before the runs
1. Test A: the check at L2 catches at least 60% of the fixed bugs; L1 less than half of what L2 catches.
2. The code before the fix said nothing itself in at least 70% of them.
3. Test C: at most 1 false alarm per 100 rebuilds after the adapters are finished.
4. The check misses all faults inside summaries and, below L3, all messages that were never stored.

## What would count against the idea
Fewer than half of the fixed bugs caught at L2; or more than 5 false alarms per 100 rebuilds; or an adapter that has
to know a bug in order to catch it. Any of these is reported as the result.

## Changes
1. 2026-12-25, before any bug was run. How the check is attached: a pytest plug-in wraps the function that returns the
   rebuilt prompt and runs the check after every call, so each fixed bug is judged by the scenario of its own fix's
   test and no bug gets code of its own. Adapters may be adjusted only until runs without faults are quiet, using
   generated sessions and tests outside the bug set. After the first bug is run, any adapter change is logged here and
   both results are reported.
2. The main test uses the first 75 (LCM-X) and 80 (Hermes) of 150 and 194 candidate commits, in an order drawn by a
   script with a fixed seed.
3. 2026-12-25, before any bug was run. (a) The list of 31 fixed bugs (19 LCM-X, 12 Hermes, from 155 candidates read) was
   seen, with kinds and test names, before the LCM-X adapter was finished; the core check was frozen earlier (83fb15f).
   (b) The adapter now also checks ordinary turns, where the host's own list is the prompt, and counts messages at the
   door (level 3). (c) Changes made to quiet runs without faults: a message that LCM-X shortened and labelled with its
   stored id counts as shown; messages taken back by an undo are declared by the host. (d) An early version of the
   generator kept a field that Hermes drops when it reloads a session; it made LCM-X store messages twice. The real
   agent does not send that shape, so those alarms were an error of the generator and are not counted as a finding.
4. 2026-12-25, after the first bug results. (a) First result, kept in results/bugs-lcmx-first.json: "caught" as defined
   above (speaks before, quiet after) in 3 of the 16 LCM-X bugs that could be judged. (b) The adapter was corrected once
   for shapes seen in those runs (joined messages, separators, rows of another session); second result 5 of 16,
   results/bugs-lcmx-v2-paired.json. (c) Added after seeing (a): a paired comparison, more problems before the fix than
   after it at the same point of the same test (12 of 16), and whether the bug's own kind is named (9 of 16). (d) Three
   bugs could not be judged: rank 30 (its test needs the git history), 34 (its test passes before the fix), 47 (the test
   loads the engine in a way the watcher does not reach). (e) What the check still says after a fix was judged by two
   readers from the code, results/after-fix-alarms-judged.json.
5. 2026-12-25. Test C: the stand-in host was corrected three times (a field Hermes drops at reload; the agent is rebuilt
   after an undo; the engine is told when a compaction is adopted). Seeds 1100 to 1911 (twelve from each hundred, 108 sessions; first written here as 1100 to 1712) were never used before and were
   run once with the adapter frozen (watch_lcmx.py as committed with this change).
6. 2026-12-25. Level 1 was expected to find less than half of what level 2 finds. It separates 10 of 12. Wrong.
7. 2026-12-25T09:03Z, after the Hermes bug results. The 32 fault-free Hermes sessions had been run at 07:17 to 07:20Z, before the last edit of the
   Hermes adapter (07:21Z) and its freeze (07:27Z). They are rerun with the frozen adapter (seeds 1 to 32), and 64 sessions with new seeds
   (101 to 164) are run once. The new ones are the fair test: every alarm in them is reported, with the number of sessions that raise one,
   and each distinct cause is judged from the code. As in the LCM-X test, one alarm per 100 checks was the allowance.
8. 2026-12-25T09:05Z, Hermes bugs, how they were judged and what went wrong. (a) Judged: 7 of 12 (4, 16, 41, 50, 51, 54, 68). Not judged:
   14 (its test passes before the fix), 19 (its test file cannot be imported with the old code), 21, 24 and 36 (the faulty step
   never runs on a watched function). This grouping was made after the results were known, by two readers working apart.
   Over all 12, the counts are the same: 1 caught, 3 with more reports before the fix. (b) Bugs 16 and 24 share one test.
   (c) The runs were meant to have no network. Five bug runs (4 before and after, 19 after, 68 before and after) fetched a public list of models
   from a model provider's site. No model was called. The fault-free sessions had the network blocked.
9. 2026-12-25T12:33Z, result of change 7. Seeds 1 to 32 with the frozen adapter: 4,559 checks, 28 spoke, as before. Seeds 101 to 164: 9,376
   checks (8,800 writes, 311 compactions, 265 reads), 5 spoke, in five sessions. Each was replayed: a tool result whose call sits in the
   message that carries the earlier summary is neither in the new prompt nor in the text given to the summarizer, while the call is
   (NousResearch/hermes-agent issue 123625). No false alarm at level 2. Level 1 spoke twice more, in one session (seed 122), not looked into.
   Host note: about 8% of turns report a high token count, so compactions follow each other sooner than in normal use.
10. 2026-12-30T02:14Z, after all other results. A baseline: a plain count, without matching any message. It speaks when the number of messages in the
    prompt differs from stored minus covered by a summary in the prompt minus left out for a declared reason, or when the count at the door
    differs from the stored count (that part is the same as in the check). It gets the same declarations as level 2. It runs beside the check on
    the same inputs: the planted faults, the fixed bugs of both systems (before and after the fix, same tests), and the held-out
    fault-free sessions of both systems. Reported: planted faults found, bugs caught by the plan's rule and with more statements before
    the fix, and statements in fault-free sessions. Expected before running it: it finds most planted faults, because most change a
    count; it cannot say which message, and it is blind to a loss and a repeat in the same prompt. If it does as well as the check, the
    paper says so and recommends the count as the first step.
11. 2026-12-30T02:14Z. The two level-1 statements in Hermes seed 122 were looked into: a request that a compaction had archived. Level 1 does not
    read archive marks, level 2 does. No defect.
12. 2026-12-30T02:23Z, result of change 10. Planted faults: 985 fresh prompts, nine kinds, both found all. LCM-X bugs: both caught 13, 42, 46, 58, 72 and
    had more statements before the fix in the same 12. Hermes bugs: the check caught 16, the count 16 and 54; more before the fix in 4, 16
    and 54 for both. Held-out LCM-X sessions: without undo both spoke in the same 32 of 3,441 comparisons; with undo the count spoke in 786
    of 1,821 and the check in none, because the adapter declares undone messages by role and text. Hermes, the 64 held-out sessions run again:
    both spoke in the same 5 of 576 comparisons. In 16 of these 64 a compaction came one step earlier or later than on 25 December; the five
    statements were the same ones. The LCM-X reruns were identical to the first runs. As expected, except that the count did not do
    worse on any bug.
