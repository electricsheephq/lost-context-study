# Where the numbers of Study 3 come from
- bugs: bugs-lcmx-first.json (first adapter), bugs-lcmx-v2-paired.json (after one correction; ranks 30, 34 and 47 could not be judged), fixed-bugs-selected.json (selection; field said_anything_before_fix, read as "nothing about the problem" for 27 of 31: all but LCM-X 34, 42, 46 and Hermes 21)
- what is said after a fix: after-fix-alarms-judged.json (rank 34 left out of the counts because the bug could not be judged)
- kinds and planted faults: content-kinds.json, planted.json (check/plant.py)
- runs without faults: check/real_sessions.py seeds 101-145; check/clean_lcmx.py seeds 100-311, 400-611, 700-907 (adapter and stand-in were corrected on these); held out 1100-1311, 1400-1611, 1700-1911
- cost: check/cost.py
