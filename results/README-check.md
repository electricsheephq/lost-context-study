# Where the numbers of Study 3 come from
- bugs: bugs-lcmx-first.json (first adapter), bugs-lcmx-v2-paired.json (after one correction; ranks 30, 34 and 47 could not be judged), fixed-bugs-selected.json (selection; field said_anything_before_fix, read as "nothing about the problem" for 27 of 31: all but LCM-X 34, 42, 46 and Hermes 21)
- what is said after a fix: after-fix-alarms-judged.json (rank 34 left out of the counts because the bug could not be judged)
- kinds and planted faults: content-kinds.json, planted.json (check/plant.py)
- runs without faults: check/real_sessions.py seeds 101-145; check/clean_lcmx.py seeds 100-311, 400-611, 700-907 (adapter and stand-in were corrected on these); held out, twelve each from 1100, 1200, 1300, 1400, 1500, 1600, 1700, 1800 and 1900 (108 sessions)
- cost: check/cost.py
- Hermes Agent bugs: bugs-hermes-paired.json (field "not judged" gives the reason for the five that do not count), CHECK-PLAN.md change 8
- Hermes Agent without faults: hermes-clean.json. Seeds 1 to 32 were run before the last edit of the adapter and gave the same result again with the frozen one; seeds 101 to 164 are the held-out sessions (CHECK-PLAN.md changes 7 and 9)
- plain count: count-planted.json, count-bugs-lcmx.json, count-bugs-hermes.json, count-clean.json (check/count_only.py, CHECK-PLAN.md changes 10 and 12)
