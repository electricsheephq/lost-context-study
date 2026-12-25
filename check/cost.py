"""Test C, cost: time of one check at three sizes, core alone and with the LCM-X adapter's reads. Median of 30."""
import statistics
import sys
import time

from accounting import Item, Row, check, key

for n in (100, 1000, 10000):
    rows = [Row(i, key("user" if i % 2 else "assistant", f"message {i} " + "x" * 400)) for i in range(n)]
    tail, per = 60, 30
    cover = {f"s{k}": range(k * per, min((k + 1) * per, n - tail)) for k in range((n - tail + per - 1) // per)}
    items = [Item("summary", id=s) for s in cover] + [Item("message", r.key) for r in rows[-tail:]]
    t = []
    for _ in range(30):
        a = time.perf_counter()
        r = check(rows, items, cover, {}, n)
        t.append((time.perf_counter() - a) * 1000)
    assert not r.problems, r.problems[:3]
    print(n, "messages", round(statistics.median(t), 2), "ms core")
