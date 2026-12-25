import pytest
from accounting import Item, Row, check, key


def rows(n, **over):
    return [over.get(f"r{i}") or Row(i, key("user", f"m{i}")) for i in range(n)]


def msg(r, by_id=True):
    return Item("message", r.key, r.id if by_id else None, r.calls, r.answers)


@pytest.mark.parametrize("by_id", [True, False])
def test_clean_and_faults(by_id):
    R = rows(10); V = [msg(r, by_id) for r in R]
    assert check(R, V).codes() == []
    assert check(R, V[:4] + V[5:]).problems == [("missing", 4)]
    assert "shown_twice" in check(R, V[:5] + V[4:]).codes()
    assert "out_of_order" in check(R, V[:3] + [V[4], V[3]] + V[5:]).codes()
    assert check(R, V + [Item("message", key("user", "x"))]).codes() == ["not_stored"]
    assert check(R, V + [Item("injected", key("user", "x"))]).codes() == []


def test_summary_levels():
    R = rows(10); S = Item("summary", id="s"); V = [msg(r) for r in R]
    assert check(R, [S] + V[6:]).codes() == []                                   # level 1 trusts the summary
    assert check(R, [S] + V[6:], {"s": range(6)}).codes() == []
    assert check(R, [S] + V[6:], {"s": range(5)}).problems == [("missing", 5)]   # level 2 does not
    assert check(R, [S] + V[6:], {"s": range(5)}, {5: "pruned"}).codes() == []
    assert check(R, [S] + V[5:], {"s": range(6)}).problems == [("shown_and_summarized", 5)]
    assert check(R, [S] + V[6:8] + V[9:]).problems == [("missing", 8)]           # a hole away from the summary
    assert check(R, V[6:], {"s": range(6)}).codes() == ["missing"]               # the summary itself is gone
    assert check(R, [S, S] + V[6:], {"s": range(6)}).codes() == ["summary_twice"]


def test_same_text_twice_is_not_a_fault():
    R = [Row(i, key("user", "ok")) for i in range(4)]; V = [msg(r, False) for r in R]
    assert check(R, V).codes() == []
    assert check(R, V[:3]).codes() == ["missing"]
    assert "shown_twice" in check(R, V + V[:1]).codes()


def test_pairs_and_door():
    a = Row(1, key("assistant", "", ["c"]), ("c",)); t = Row(2, key("tool", "out", (), "c"), (), "c"); u = Row(3, key("user", "next"))
    assert check([a, t, u], [msg(a), msg(t), msg(u)]).codes() == []
    assert "call_without_result" in check([a, t, u], [msg(a), msg(u)]).codes()
    assert "result_without_call" in check([a, t, u], [msg(t), msg(u)]).codes()
    assert check([a], [msg(a)]).codes() == []
    assert check([u], [msg(u)], taken_in=2).codes() == ["never_stored"]
    assert check([u], [msg(u)], taken_in=1).codes() == []
