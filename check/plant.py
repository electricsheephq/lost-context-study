"""Test B: plant one fault of each kind in real prompts from fault-free runs and see what the check says.

Usage: plant.py SEED COUNT OUT.json   (needs LCMX_SRC and the Hermes source on the path, like clean_lcmx.py)
Every kind comes from the public reports. Kinds the check cannot see by design are planted too and must show 0.
"""
import json
import os
import random
import sys
from collections import Counter, defaultdict

import accounting
import clean_lcmx
import watch_lcmx

snaps, real = [], accounting.check


def capture(rows, items, coverage=None, left_out=None, taken_in=None):
    if coverage is not None:
        snaps.append((list(rows), list(items), {k: set(v) for k, v in coverage.items()}, dict(left_out or {})))
    return real(rows, items, coverage, left_out, taken_in)


def plain(s, rng):
    """Positions of shown messages that carry no tool call, older than the last one."""
    ids = {r.key: r for r in s[0]}
    return [i for i, it in enumerate(s[1][:-1]) if it.kind == "message" and not it.calls and not it.answers and it.key in ids]


def row_of(s, i):
    return next(n for n in range(len(s[0]) - 1, -1, -1) if s[0][n].key == s[1][i].key)


def A1(s, r):   # never stored, still in the prompt
    i = r.choice(plain(s, r)); s[0].pop(row_of(s, i)); return 1
def A2(s, r):   # never stored and gone from the prompt too
    i = r.choice(plain(s, r)); s[0].pop(row_of(s, i)); s[1].pop(i); return 1
def B(s, r):    # history cut: the newest messages removed from store and prompt
    i = r.choice(plain(s, r)); n = row_of(s, i); k = len(s[0]) - n; del s[0][n:]; del s[1][i:]; return k
def D1(s, r):   # the summarizer never got some of the rows it stands for, and the record says so
    n = r.choice([k for k, v in s[2].items() if len(v) > 2]); s[2][n] = set(sorted(s[2][n], key=str)[: len(s[2][n]) // 2]); return 0
def D2(s, r):   # the same, but the record claims the full range
    return 0
def G(s, r):    # one stored message filtered out of the prompt
    s[1].pop(r.choice(plain(s, r))); return 0
def H(s, r):    # live history emptied: only the newest message is sent
    del s[1][:-1]; return 0
def I(s, r):    # a new, empty conversation instead of the stored one
    s[0][:] = s[0][-1:]; s[1][:] = s[1][-1:]; return 0
def J(s, r):    # a summarized message is live again
    n = r.choice([x for v in s[2].values() for x in v]); row = next(x for x in s[0] if x.id == n)
    at = max(i for i, it in enumerate(s[1]) if it.kind == "summary") + 1
    s[1].insert(at, accounting.Item("message", row.key, row.id, (), None)); return 0
def K(s, r):    # one message in the prompt twice
    i = r.choice(plain(s, r)); s[1].insert(i, s[1][i]); return 0
def L(s, r):    # one message stored twice
    n = row_of(s, r.choice(plain(s, r))); s[0].append(accounting.Row("copy", s[0][n].key)); return -1
def none(s, r): # faults the check does not look at: summary text, other fields, the screen
    return 0


KINDS = {"A never stored, still shown": A1, "A never stored, gone": A2, "B history cut": B, "C empty summary": none,
         "D range skipped, declared": D1, "D range skipped, hidden": D2, "E summary leaves out facts": none,
         "F summary says something false": none, "G filtered out": G, "H live history emptied": H,
         "I link to the conversation lost": I, "J retired content back": J, "K in the prompt twice": K,
         "L stored twice": L, "M field missing": none, "N display only": none}

if __name__ == "__main__":
    watch_lcmx.check = capture
    import hermes_lcm.engine as e
    watch_lcmx.install(e.LCMEngine, os.devnull)
    first, count = int(sys.argv[1]), int(sys.argv[2])
    for seed in range(first, first + count):
        clean_lcmx.session(seed, 40, ())
    rng, out = random.Random(first), defaultdict(Counter)
    usable = [s for s in snaps if len(s[2]) and len(plain(s, rng)) > 3 and any(len(v) > 2 for v in s[2].values())]
    for name, plant in KINDS.items():
        for s0 in usable:
            s = ([*s0[0]], [*s0[1]], {k: set(v) for k, v in s0[2].items()}, dict(s0[3]))
            total = len(s0[0])
            try:
                plant(s, rng)
            except (IndexError, ValueError, StopIteration):
                out[name]["not possible"] += 1
                continue
            rows, items, cover, left = s
            c = out[name]
            c["planted"] += 1
            one = real(rows, items, None, None).problems
            two = real(rows, items, cover, left).problems
            three = real(rows, items, cover, left, total if name[0] != "I" else len(rows)).problems
            c["level 1"] += bool(one); c["level 2"] += bool(two); c["level 3"] += bool(three)
            for code in {k for k, _ in three}:
                c["says " + code] += 1
    json.dump({"prompts": len(usable), "kinds": out}, open(sys.argv[3], "w"), indent=1)
