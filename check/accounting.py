"""Account for every stored message each time a prompt is rebuilt.

Pure function, standard library only, no knowledge of any product. An adapter turns a harness's own data into
Rows (what is stored) and Items (what is about to be sent) and, if the harness can, declares its coverage.
"""
from __future__ import annotations
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass, field


def key(role, content, calls=(), answers=None):
    """Content identity, for harnesses whose outgoing messages carry no stored id."""
    text = content if isinstance(content, str) else json.dumps(content, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(json.dumps([role, text, list(calls), answers], ensure_ascii=False).encode()).hexdigest()[:24]


@dataclass(frozen=True)
class Row:                      # one stored message, in stored order
    id: object
    key: str
    calls: tuple = ()           # ids of the tool calls it makes
    answers: str | None = None  # id of the tool call it answers


@dataclass(frozen=True)
class Item:                     # one message of the outgoing prompt
    kind: str                   # "message", "summary" or "injected"
    key: str = ""
    id: object = None           # stored id, or the summary's id
    calls: tuple = ()
    answers: str | None = None


@dataclass
class Report:
    problems: list = field(default_factory=list)   # (code, detail)
    shown: int = 0
    covered: int = 0
    left_out: int = 0

    def codes(self):
        return sorted({c for c, _ in self.problems})


def check(rows, items, coverage=None, left_out=None, taken_in=None):
    """coverage: {summary id: stored ids}; left_out: {stored id: reason}; taken_in: messages counted at the door.

    Without coverage (level 1) a summary is assumed to stand for the messages directly beside it, so only a hole
    elsewhere can be reported as missing.
    """
    rep = Report()
    bad = lambda code, detail: rep.problems.append((code, detail))
    left_out = left_out or {}
    place = {r.id: n for n, r in enumerate(rows)}
    if len(place) != len(rows):
        bad("stored_id_twice", len(rows) - len(place))
    if taken_in is not None and taken_in != len(rows):
        bad("never_stored" if taken_in > len(rows) else "stored_twice", taken_in - len(rows))

    # 1. Match prompt messages to stored ones, newest first: by id, else by content in order.
    free = defaultdict(list)
    for n, r in enumerate(rows):
        free[r.key].append(n)
    seen, at, below = {}, [None] * len(items), len(rows)
    for i in range(len(items) - 1, -1, -1):
        it = items[i]
        if it.kind != "message":
            continue
        n = place.get(it.id) if it.id is not None else None
        if n is None and it.id is None:
            stack = free.get(it.key, [])
            pick = next((j for j in range(len(stack) - 1, -1, -1) if stack[j] < below), len(stack) - 1)
            n = stack.pop(pick) if stack else None
        if n is None:
            bad("shown_twice" if it.key in free else "not_stored", i)
            continue
        if n in seen:
            bad("shown_twice", rows[n].id)
        if n > below:
            bad("out_of_order", rows[n].id)
        seen[n], at[i], below = i, n, n
    rep.shown = len(seen)

    # 2. Every stored message is shown, covered by a summary in the prompt, or left out for a stated reason.
    present = [it.id for it in items if it.kind == "summary"]
    if len(set(present)) != len(present):
        bad("summary_twice", len(present) - len(set(present)))
    covered = set()
    if coverage is not None:
        for s in dict.fromkeys(present):
            if s not in coverage:
                bad("summary_without_source", s)
                continue
            for rid in coverage[s]:
                if rid not in place:
                    bad("source_not_stored", rid)
                else:
                    covered.add(place[rid])
        for n in sorted(covered & set(seen)):
            bad("shown_and_summarized", rows[n].id)
    gone = [n for n, r in enumerate(rows) if n not in seen and n not in covered and r.id not in left_out]
    if coverage is None and present:
        beside = _beside_summaries(items, at, len(rows))
        gone = [n for n in gone if n not in beside]
    for n in gone:
        bad("missing", rows[n].id)
    rep.covered = len(covered)
    rep.left_out = sum(r.id in left_out for r in rows)

    # 3. Tool calls and their results stay together, in order.
    open_calls = {}
    for i, it in enumerate(items):
        if it.answers is not None:
            if it.answers not in open_calls:
                bad("result_without_call", it.answers)
            else:
                open_calls.pop(it.answers)
        elif open_calls and it.kind == "message":
            for c in open_calls:
                bad("call_without_result", c)
            open_calls = {}
        open_calls.update(dict.fromkeys(it.calls, i))
    return rep                  # calls still open at the end are the ones about to run


def _beside_summaries(items, at, total):
    """Stored positions that a summary without declared sources may stand for."""
    after, low = [total] * len(items), total
    for i in range(len(items) - 1, -1, -1):
        after[i] = low
        low = low if at[i] is None else min(low, at[i])
    ok, high = set(), -1
    for i, it in enumerate(items):
        high = high if at[i] is None else max(high, at[i])
        if it.kind == "summary":
            ok.update(range(high + 1, after[i]))
    return ok
