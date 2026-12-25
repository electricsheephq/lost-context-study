"""Pytest plug-in: account for every stored message after each LCM-X prompt rebuild.

Reads only the SQLite file and the outgoing messages; uses none of the engine's own matching code.
Writes one JSON line per rebuild to $CONTEXT_CHECK_LOG. Never changes a result and never fails a test.
"""
import json
import os
import re
import sqlite3
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from accounting import Item, Row, check, key  # noqa: E402

HEAD = re.compile(r"\[(?:Recent|Session Arc|Durable|Depth-\d+) Summary \(d\d+, node (\d+)\)\]\n")
TAIL = re.compile(r"\[Expand for details:[^\n]*(?:\]|$)")
MADE = ("[Current user objective preserved", "[LCM overflow recovery]", "<relevant-memories>", "[LCM ",
        "[Your active task list was preserved", "[Result from earlier conversation")
SHORT = re.compile(r"is stored verbatim as store id (\d+)")   # a shortened message names its stored original
RANGE = re.compile(r"store ids?\s+(\d+)(?:\s*(?:-|to|\.\.|–)\s*(\d+))?")


def text_of(content):
    if isinstance(content, list):
        return "\n".join(p.get("text", "") if isinstance(p, dict) and "text" in p else json.dumps(p, sort_keys=True)
                         for p in content)
    return content if isinstance(content, str) else "" if content is None else json.dumps(content, sort_keys=True)


def call_ids(calls):
    calls = json.loads(calls) if isinstance(calls, str) and calls else calls
    return tuple(str(c.get("id")) for c in calls or () if isinstance(c, dict) and c.get("id"))


def split(text):
    """Summary node ids in a message, and what is left when the summaries are taken out."""
    nodes, rest, pos = [], [], 0
    for m in HEAD.finditer(text):
        if m.start() < pos:
            continue
        end = TAIL.search(text, m.end())
        rest.append(text[pos:m.start()])
        nodes.append(int(m.group(1)))
        pos = end.end() if end else len(text)
    rest.append(text[pos:])
    left = re.sub(r"^(?:\s*---(?:\s+|$))+|(?:(?:^|\s+)---\s*)+$", "", "".join(rest)).strip() if nodes else text.strip()
    return nodes, left


def leaves(db, node, depth=0):
    row = db.execute("SELECT source_ids, source_type FROM summary_nodes WHERE node_id=?", (node,)).fetchone()
    if not row or depth > 40:
        return set()
    ids = [int(i) for i in json.loads(row[0] or "[]")]
    return set(ids) if row[1] == "messages" else set().union(*(leaves(db, i, depth + 1) for i in ids), set())


undone = {}                         # per store and session: messages the host itself took back (undo)
intake, last_list = {}, {}          # per store and session: messages counted at the door, and the host's last list


def mark(m):
    """The host's own identity for a message, or its content when the host gives none."""
    if m.get("tool_call_id"):
        return ("call", str(m["tool_call_id"]))
    return ("uid", m["message_uid"]) if m.get("message_uid") else ("text", key(m.get("role"), text_of(m.get("content")).strip()))


def own(m):
    """Is this a message of the conversation, and not something made by a compaction?"""
    nodes, left = split(text_of(m.get("content")))
    return m.get("role") != "system" and not nodes and (left or m.get("tool_calls")) and not left.startswith(MADE)


def arrive(where, messages):
    """Count what the host hands over that was not in its list before. Text the host repeats counts as new."""
    now = Counter(mark(m) for m in messages if own(m))
    seen, prev = intake.setdefault(where, {}), last_list.get(where, Counter())
    for m in messages:
        if own(m):
            k, t = mark(m), key(m.get("role"), text_of(m.get("content")).strip())
            fresh = 1 if k[0] != "text" else now[k] - prev[k]
            seen.setdefault(k, [t, 0])
            seen[k][1] = 1 if k[0] != "text" else seen[k][1] + max(0, fresh)
            if k[0] == "text":
                prev = prev + Counter({k: max(0, fresh)})
    last_list[where] = now


def account(path, session, before, after):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5)
    try:
        raw = db.execute("SELECT store_id, role, content, tool_call_id, tool_calls FROM messages WHERE session_id=? "
                         "AND role != 'system' ORDER BY store_id", (session,)).fetchall()
        rows = [Row(i, key(r, (c or "").strip(), (), a or None), call_ids(t), a or None) for i, r, c, a, t in raw]
        mine, by_call = {r.id for r in rows}, {}
        for r in rows:
            if r.answers:
                by_call.setdefault(r.answers, []).append(r.id)
        items, coverage, left_out, source = [], {}, {}, []
        keys, texts = {r.key for r in rows}, {}
        for i, r, c, a, t in raw:
            if (c or "").strip() and not a:
                texts.setdefault((r, c.strip().split("\n\n", 1)[0]), []).append(c.strip())
        abroad = lambda role, t: db.execute("SELECT 1 FROM messages WHERE session_id!=? AND role=? AND trim(content)=? LIMIT 1",
                                            (session, role, t)).fetchone()

        def parts(role, text):
            """The host joins neighbouring messages of one role with a blank line; take them apart again."""
            out = []
            while text:
                hit = max((t for t in texts.get((role, text.split("\n\n", 1)[0]), ())
                           if text == t or text.startswith(t + "\n\n")), key=len, default=None)
                if hit is None:
                    return out + [text]
                out.append(hit)
                text = text[len(hit):].strip()
            return out
        everywhere = lambda i: db.execute("SELECT 1 FROM messages WHERE store_id=?", (i,)).fetchone()
        for m in after:
            role, body, answers = m.get("role"), text_of(m.get("content")), m.get("tool_call_id") or None
            for a, b in RANGE.findall(body) if "[LCM survival fit" in body else ():
                left_out.update((i, "survival fit") for i in range(int(a), int(b or a) + 1) if i in mine)
            if role == "system":
                continue
            nodes, left = split(body) if role != "tool" else ([], body.strip())
            for n in nodes:
                items.append(Item("summary", id=n))
                source.append(("summary", ""))
                got = leaves(db, n)
                if got:
                    coverage[n] = {i for i in got if i in mine or not everywhere(i)}
            calls = call_ids(m.get("tool_calls"))
            if left.startswith(MADE):
                items.append(Item("injected", calls=calls, answers=answers))
                source.append((role, left))
            elif left and not answers and key(role, left, (), None) not in keys and (len(parts(role, left)) > 1 or abroad(role, left)):
                for k, t in enumerate(parts(role, left)):
                    kind = "message" if key(role, t, (), None) in keys or not abroad(role, t) else "injected"
                    items.append(Item(kind, key(role, t, (), None), None, calls if k == 0 else ()))
                    source.append((role, t))
            elif left or calls or not nodes:
                note = SHORT.search(body) or SHORT.search(json.dumps(m.get("tool_calls") or ""))
                same = [int(note.group(1))] if note and int(note.group(1)) in mine else by_call.get(answers, []) if answers else []
                items.append(Item("message", key(role, left, (), answers), same[0] if len(same) == 1 else None,
                                  calls, answers))
                source.append((role, left))
        try:
            left_out.update((i, "copy") for i, in db.execute(
                "SELECT store_id FROM lcm_message_copy WHERE copy_of IS NOT NULL") if i in mine)
        except sqlite3.Error:
            pass
        for t in undone.get((path, session), ()):
            left_out.update((r.id, "undone") for r in rows if (("call", r.answers) if r.answers else r.key) == t)
        report = check(rows, items, coverage, left_out)
        plain = check(rows, items, None, {i: w for i, w in left_out.items() if w == "undone"})
        came, kept = Counter(), Counter(("call", r.answers) if r.answers else r.key for r in rows)
        for k, (t, n) in intake.get((path, session), {}).items():
            came[k if k[0] == "call" else t] += n
        twice = sum(kept[k] - n for k, n in came.items() if n and kept[k] > n)
        door = Counter()
        for m in before:
            nodes, left = split(text_of(m.get("content")))
            if m.get("role") != "system" and not nodes and left and not left.startswith(MADE):
                for t in [left] if m.get("tool_call_id") or key(m.get("role"), left) in keys else parts(m.get("role"), left):
                    if not (key(m.get("role"), t) not in keys and abroad(m.get("role"), t)):
                        door[("call", m["tool_call_id"]) if m.get("tool_call_id") else key(m.get("role"), t)] += 1
        door.subtract(kept)
        lost = sum(n for n in door.values() if n > 0)
        said = {}
        for code, where_ in report.problems:
            if code in ("not_stored", "shown_twice") and isinstance(where_, int) and where_ < len(source):
                t = source[where_]
                said.setdefault(code, []).append([t[0], len(t[1]), t[1][:110], t[1][-60:]])
        report.said = {k: v[:3] for k, v in said.items()}
        return report, plain, lost, twice, len(rows)
    finally:
        db.close()


def install(engine_class, log):
    """Check after every compaction and after every ordinary turn (where the host's own list is the prompt)."""
    depth = [0]
    where = lambda self: (str(getattr(getattr(self, "_config", None), "database_path", "") or getattr(self, "_context_check_path", "") or ""), getattr(self, "_session_id", None))
    dicts = lambda ms: [m for m in ms if isinstance(m, dict)] if isinstance(ms, (list, tuple)) else []

    def look(self, at, before, after):
        note = {"test": os.environ.get("PYTEST_CURRENT_TEST", ""), "at": at, "rows": 0}
        try:
            path, session = where(self)
            if session and path and os.path.exists(path) and isinstance(after, (list, tuple)):
                began = time.perf_counter()
                rep, plain, lost, twice, n = account(path, session, before, dicts(after))
                note.update(rows=n, ms=round(1000 * (time.perf_counter() - began), 2), session=str(session)[:40],
                            status=str(getattr(self, "_last_compression_status", "")), shown=rep.shown,
                            covered=rep.covered, left_out=rep.left_out, level1=plain.problems[:40],
                            level2=rep.problems[:40], counts=dict(Counter(k for k, _ in rep.problems)),
                            counts1=dict(Counter(k for k, _ in plain.problems)), said=rep.said, never_stored=lost, stored_twice=twice)
            else:
                note["skipped"] = "no session, store or list"
        except Exception as exc:                    # the watcher must never disturb the test
            note["watcher_error"] = f"{type(exc).__name__}: {exc}"[:200]
        with open(log, "a") as f:
            f.write(json.dumps(note, default=str) + "\n")

    def wrap(name, at):
        inner = getattr(engine_class, name)

        def wrapped(self, messages, *args, **kwargs):
            if depth[0]:
                return inner(self, messages, *args, **kwargs)
            before, key_ = [dict(m) for m in dicts(messages)], where(self)
            arrive(key_, before)
            depth[0] += 1
            try:
                result = inner(self, messages, *args, **kwargs)
            finally:
                depth[0] -= 1
            sent = result if at == "compaction" else messages
            if isinstance(sent, list) and at == "compaction":
                last_list[key_] = Counter(mark(m) for m in dicts(sent) if own(m))
            look(self, at, before, sent)
            return result

        wrapped.__wrapped__ = inner
        setattr(engine_class, name, wrapped)

    engine_class._context_check = True
    wrap("compress", "compaction")
    for name in ("ingest", "_ingest_messages"):
        if hasattr(engine_class, name):
            wrap(name, "turn")


def attach():
    log, module = os.environ.get("CONTEXT_CHECK_LOG"), sys.modules.get("hermes_lcm.engine")
    if log and module and not getattr(module.LCMEngine, "_context_check", False):
        install(module.LCMEngine, log)


def pytest_runtest_setup(item):
    if "hermes_lcm" in sys.modules and "hermes_lcm.engine" not in sys.modules:
        try:
            __import__("hermes_lcm.engine")
        except Exception:
            pass
    attach()


def pytest_runtest_call(item):
    attach()
