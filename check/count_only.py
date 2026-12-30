"""A plain count beside the check (CHECK-PLAN change 10). To use it, save accounting.py as accounting_frozen.py and this file as accounting.py; the verdict of the check is passed through unchanged and COUNT_LOG names the file for the counts."""
import json, os
from accounting_frozen import *  # noqa: F401,F403
from accounting_frozen import _beside_summaries, check as frozen  # noqa: F401


def plain_count(rows, items, coverage=None, left_out=None):
    """Messages in the prompt minus messages that should be there. Counts only; nothing is matched."""
    ids = {r.id for r in rows}
    away = set(left_out or ()) & ids
    for s in {it.id for it in items if it.kind == "summary"}:
        away |= set((coverage or {}).get(s, ())) & ids
    return sum(it.kind == "message" for it in items) - (len(rows) - len(away))


def check(rows, items, coverage=None, left_out=None, taken_in=None):
    rows, items = list(rows), list(items)
    rep = frozen(rows, items, coverage, left_out, taken_in)
    if os.environ.get("COUNT_LOG") and coverage is not None:
        with open(os.environ["COUNT_LOG"], "a") as f:
            f.write(json.dumps({"test": os.environ.get("PYTEST_CURRENT_TEST"), "off": plain_count(rows, items, coverage, left_out), "problems": len(rep.problems), "codes": rep.codes(), "prompt": len(items)}) + "\n")
    return rep
