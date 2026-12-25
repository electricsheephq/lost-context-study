"""Pytest plug-in: account for every stored message in Hermes Agent's built-in compressor and session store.

Three places are watched: ContextCompressor.compress (messages in, messages out), every write to the session store
(counted at the door, then read back from the file) and every read that resumes a session. Reads only the SQLite file
and the messages passed. Same log format as watch_lcmx.py. Never changes a result and never fails a test.
"""
import functools
import inspect
import json
import os
import re
import sqlite3
import sys
import threading
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from accounting import Item, Row, check, key  # noqa: E402

HANDOFF = ("[CONTEXT COMPACTION", "[CONTEXT SUMMARY]:")
END = "--- END OF CONTEXT SUMMARY"                       # the rest of its line belongs to the marker
PRIOR, BELOW = "[PRIOR CONTEXT", "[END OF PRIOR CONTEXT"  # a real message kept in front of the summary merged into it
RESTATED = re.compile(r"^\[STILL IN PROGRESS[^\]]*\]\s*")
MADE = ("[Your active task list was preserved", "Continue from the compressed conversation context above.")
APPEND = ("append_message", "append_messages_batch", "append", "append_batch", "append_delegation_delivery",
          "append_completion_note")
REWRITE = ("replace_messages", "replace_transcript", "archive_and_compact", "compact", "rewrite_pruned_rows")
MARK = ("rewind_to_message", "rewind_user_turn", "restore_rewound", "deactivate_message",
        "deactivate_messages_by_display_kind")
WRITERS = ("_generate_summary", "_build_static_fallback_summary")   # the second one works without a model
CLEAR = ("clear_messages", "clear_transcript")
READ = ("get_resume_conversations", "read_resume_conversations", "read_resume_with_prefix",
        "get_messages_as_conversation", "read_conversation")


def text_of(content):
    if isinstance(content, str) and content.startswith("\x00json:"):
        content = json.loads(content[6:])
    if isinstance(content, (list, tuple)):
        return "\n".join(p.get("text", "") if isinstance(p, dict) and "text" in p else json.dumps(p, sort_keys=True, default=str)
                         for p in content)
    return content if isinstance(content, str) else "" if content is None else json.dumps(content, sort_keys=True, default=str)


def call_ids(calls):
    calls = json.loads(calls) if isinstance(calls, str) and calls else calls
    return tuple(str(c.get("id") or c.get("call_id")) for c in calls or () if isinstance(c, dict) and (c.get("id") or c.get("call_id")))


def plain(m):
    """A message as a dict; the newer store passes records."""
    if isinstance(m, dict):
        return m
    if hasattr(m, "as_openai_message"):
        return m.as_openai_message()
    return {k: getattr(m, k, None) for k in ("role", "content", "tool_calls", "tool_call_id", "message_uid")}


def absorbed(m):
    got = m.get("_absorbed_message_uids") or m.get("absorbed_message_uids") or ()
    return [u for u in (json.loads(got) if isinstance(got, str) else got) if u]


def split(m):
    """(summary text or None, the real message's own text, restated request or None)."""
    text = text_of(m.get("content"))
    if not (m.get("_compressed_summary") or text.lstrip().startswith(HANDOFF) or (text.startswith(PRIOR) and BELOW in text)):
        hit = RESTATED.match(text)
        return None, "" if hit else text.strip(), text[hit.end():].strip() if hit else None
    before, after = "", ""
    if text.startswith(PRIOR) and BELOW in text:
        head, text = text.split(BELOW, 1)
        before, text = head.split("\n", 1)[-1].strip(), text.split("\n", 1)[-1]
    if END in text:
        text, rest = text.rsplit(END, 1)
        after = rest.split("---", 1)[-1].strip()
    hit = RESTATED.match(after)
    return text.strip(), before or ("" if hit else after), after[hit.end():].strip() if hit else None


def ident(role, text, calls, answers):
    """Content identity. A message without text is told apart by its calls."""
    return key(role, text.strip(), () if text.strip() else calls, answers)


def mark(role, content, answers, calls=()):
    """What the store keeps count of: a tool result by its call, any other message by its text."""
    return key("tool", "", (), answers) if answers else ident(role, text_of(content), call_ids(calls), None)


def judge(rows, items, coverage, left_out):
    """The check, with rows that share one id counted once and reported as such, not as missing."""
    one = {r.id: r for r in rows}
    rep = check([r for r in rows if one[r.id] is r], items, coverage, left_out)
    if len(one) != len(rows):
        rep.problems.insert(0, ("stored_id_twice", len(rows) - len(one)))
    return rep


# ---------------------------------------------------------------- the compressor
def account_compress(before, after, given, folded):
    """Rows are the messages handed in, items the list returned; `given` is what the summary writer received."""
    rows, left_out, uids, answers, old = [], {}, {}, Counter(), {}
    called = {c for m in before for c in call_ids(m.get("tool_calls"))}
    for m in before:
        answers[m.get("tool_call_id")] += 1
    for n, m in enumerate(before):
        role, ans, calls = m.get("role"), m.get("tool_call_id") or None, call_ids(m.get("tool_calls"))
        if role == "system":
            continue
        summary, own, again = split(m)
        if summary is not None:
            i = ("handoff", n)
            rows.append(Row(i, key("handoff", summary)))
            old[key("handoff", summary)] = i
        if summary is not None and not own and not calls and not ans and again is None:
            continue
        own = own or again or ""
        i = m.get("message_uid") or (("call", ans) if ans and answers[ans] == 1 else ("n", n))
        rows.append(Row(i, ident(role, own, calls, ans), calls, ans))
        uids[i] = n
        if not own and not calls and not ans:
            left_out[i] = "blank"
        if ans and ans not in called:
            left_out[i] = "result without a call when it was handed in"
    known, keys, items, source = {r.id for r in rows}, {r.key for r in rows}, [], []

    def find(m):
        ans = m.get("tool_call_id") or None
        for i in (m.get("message_uid"), ("call", ans)):
            if i in known:
                return i
        return None

    def add(kind, k="", i=None, calls=(), ans=None, role="", text=""):
        items.append(Item(kind, k, i, calls, ans))
        source.append((role, text))
    fresh, restated = [], []
    for n, m in enumerate(after):
        role, ans, calls = m.get("role"), m.get("tool_call_id") or None, call_ids(m.get("tool_calls"))
        if role == "system":
            continue
        summary, own, again = split(m)
        if summary is not None:
            k = key("handoff", summary)
            if k in old:
                add("message", k, None, role=role, text=summary)
            else:
                fresh.append(("summary", len(fresh)))
                add("summary", i=fresh[-1], role=role, text=summary)
        if own.startswith(MADE):
            add("injected", calls=calls, ans=ans, role=role, text=own)
        elif own or calls or ans or (summary is None and again is None):
            add("message", ident(role, own, calls, ans), find(m), calls, ans, role, own)
        if again is not None:                                # the host's label says: this is an earlier request, repeated
            i = find(m) if summary is None else next((u for u in absorbed(m) if u in known), None)
            restated.append((len(items), i, ident("user", again, (), None)))
            add("injected", role=role, text=again)
    shown = {it.id for it in items if it.kind == "message"} | {it.key for it in items if it.kind == "message"}
    for at, i, k in restated:                                # moved, unless the original is still there: then it is a second copy
        i = i if i is not None else next((r.id for r in reversed(rows) if r.key == k), None)
        row = next((r for r in rows if r.id == i), None)
        if row and (row.id in shown or row.key in shown):
            items[at] = Item("message", row.key, row.id)
        elif row:
            left_out[row.id] = "restated"
    if fresh and folded is not False:
        left_out.update((i, "folded into the next summary") for i in old.values())
    coverage = {} if given is not None or not fresh else None
    if fresh and given is not None:
        ids, by_key = set(), {}
        for r in rows:
            by_key.setdefault(r.key, []).append(r.id)
        for m in given:
            summary, own, again = split(m)
            if summary is not None and key("handoff", summary) in old:
                ids.add(old[key("handoff", summary)])
            own = own or again or ""
            i = find(m)
            same = by_key.get(ident(m.get("role"), own, call_ids(m.get("tool_calls")), m.get("tool_call_id") or None), [])
            i = i if i is not None else next((x for x in same if x not in ids), None)
            if i is not None:
                ids.add(i)
        coverage[fresh[0]] = ids - {i for i, w in left_out.items() if w == "restated"}
    return judge(rows, items, coverage, left_out), judge(rows, items, None, left_out), len(rows), source


# ---------------------------------------------------------------- the store
def table(path, session):
    """Every row of a session, oldest first; None when the session is not there."""
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5)
    try:
        have = {c[1] for c in db.execute("PRAGMA table_info(messages)")}
        cols = ["id", "role", "content", "tool_call_id", "tool_calls"] + [
            c if c in have else f"NULL AS {c}" for c in ("active", "compacted", "message_uid", "absorbed_message_uids", "_compressed_summary")]
        out = [dict(zip([c.split(" AS ")[-1] for c in cols], r)) for r in db.execute(
            f"SELECT {', '.join(cols)} FROM messages WHERE session_id=? ORDER BY id", (session,))]
        if not out and not db.execute("SELECT 1 FROM sessions WHERE id=?", (session,)).fetchone():
            return None
    finally:
        db.close()
    for r in out:
        r["mark"] = mark(r["role"], r["content"], r["tool_call_id"], r["tool_calls"])
        r["live"] = r["active"] is None or bool(r["active"])
    return out


class Door:
    """What was handed to the store for one session: each message with its uid, and how many live copies are due."""
    def __init__(self):
        self.came, self.due, self.top = [], Counter(), 0      # [(mark, uid)], {mark: live copies}, highest row id seen


doors, lock = {}, threading.RLock()


def before_write(where, rows):
    """Rows written by a path that is not watched are taken as handed in."""
    door = doors.setdefault(where, Door())
    for r in rows or ():
        if r["id"] > door.top:
            door.came.append((r["mark"], r["message_uid"]))
            door.due[r["mark"]] += bool(r["live"])
    return door, Counter(r["mark"] for r in rows or () if r["live"]), {r["message_uid"] for r in rows or () if r["live"] and r["message_uid"]}


def after_write(door, name, handed, live, uids, rows):
    """handed: [(mark, uid or None, already stored)]. Returns (never stored, stored twice, rows live)."""
    active = Counter(r["mark"] for r in rows if r["live"])
    if name in APPEND:
        for t, uid, stored in handed:
            if not stored and (uid is None or uid not in uids):
                door.came.append((t, uid))
                door.due[t] += 1
    elif name in REWRITE:
        listed, known = Counter(t for t, _, _ in handed), {u for _, u in door.came if u}
        for t, uid, stored in handed:
            if (uid not in known) if uid and live[t] < listed[t] else live[t] < listed[t]:
                door.came.append((t, uid))
        door.due = Counter({t: max(listed[t], min(live[t], door.due[t])) for t in set(listed) | set(live)})
    elif name == "restore_rewound":
        door.due = Counter(active)
    named = {r["message_uid"] for r in rows if r["message_uid"]} | {u for r in rows for u in absorbed(r)}
    claimed = {u for _, u in door.came if u in named}
    spare = Counter(r["mark"] for r in rows if r["message_uid"] not in claimed)
    want = Counter(t for t, u in door.came if u not in claimed)
    lost = sum(max(0, n - spare[t]) for t, n in want.items())
    twice = sum(active[t] - n for t, n in door.due.items() if n and active[t] > n)
    door.due = Counter({t: min(n, active[t]) for t, n in door.due.items()})
    door.top = max([door.top] + [r["id"] for r in rows])
    return lost, twice, sum(active.values())


def account_store(rows):
    """Two live rows with one identity, seen in the file itself."""
    live = [r for r in rows if r["live"]]
    ids = [u for r in live for u in ([r["message_uid"]] if r["message_uid"] else [("row", r["id"])]) + absorbed(r)]
    return judge([Row(i, str(i)) for i in ids], [], None, {i: "not asked here" for i in ids})


def account_read(rows, got):
    """Rows are the messages table, items what a resume returns; undone and archived rows are declared by their marks."""
    live = {r["message_uid"] for r in rows if r["live"] and r["message_uid"]}
    stored, left_out, texts, folded = [], {}, {}, {u for r in rows if r["live"] for u in absorbed(r)}
    by_call = Counter(r["tool_call_id"] for r in rows if r["live"])
    called = {c for r in rows if r["live"] for c in call_ids(r["tool_calls"])}
    done, own_text, handoff = set(), {}, {}                  # handoff: {stored summary: does it also hold a real message}
    for r in rows:
        if r["role"] in ("system", "session_meta"):
            continue
        uid, ans, calls = r["message_uid"], r["tool_call_id"] or None, call_ids(r["tool_calls"])
        text = text_of(r["content"]).strip()
        if not r["live"] and uid and (uid in live or uid in done):
            continue                                         # an older copy of a message that is counted already
        i = uid or (("call", ans) if r["live"] and ans and by_call[ans] == 1 else ("row", r["id"]))
        summary, own, again = split(r)
        if summary is not None:
            handoff[i] = bool(own or again or calls)
        if not r["live"]:
            stored.append(Row(i, "not live:" + str(r["id"]), calls, ans))
            left_out[i] = "archived" if r["compacted"] else "undone"
            done.add(uid)
            continue
        stored.append(Row(i, ident(r["role"], text, calls, ans), calls, ans))
        own_text[i] = text
        if text and not ans:
            texts.setdefault(r["role"], []).append((text, i, ident(r["role"], text, calls, ans)))
        if not text and not calls and not ans:
            left_out[i] = "blank"
        if ans and ans not in called:
            left_out[i] = "result without a stored call"
    known, items, source, born = {r.id for r in stored}, [], [], {}
    for r in rows:
        for i in (r["message_uid"], ("call", r["tool_call_id"]), ("row", r["id"])):
            born.setdefault(i, r["id"])

    def parts(role, text):
        """The host joins neighbouring messages of one role with line breaks; take them apart again."""
        out = []
        while text:
            hit = max(((t, i, k) for t, i, k in texts.get(role, ()) if text == t or text.startswith(t + "\n")),
                      key=lambda h: len(h[0]), default=None)
            if hit is None:
                return out + [(text, None, ident(role, text, (), None))]
            out.append(hit)
            text = text[len(hit[0]):].strip()
        return out
    for m in got:
        role, ans, calls = m.get("role"), m.get("tool_call_id") or None, call_ids(m.get("tool_calls"))
        if role in ("system", "session_meta"):
            continue
        text = text_of(m.get("content")).strip()
        if m.get("_projected_orphan"):                       # the host's own notice for a call whose result is unknown
            items.append(Item("injected", calls=calls, answers=ans))
            source.append((role, text))
            continue
        i = next((x for x in (m.get("message_uid"), ("call", ans)) if x in known), None)
        if left_out.get(i) in ("archived", "undone"):        # taken back or folded away, and yet shown
            i = None
        items.append(Item("message", ident(role, text, calls, ans), i, calls, ans))
        source.append((role, text))
        more = [u for u in absorbed(m) if u in known and u not in folded]
        for u in more:
            items.append(Item("message", "", u))
            source.append((role, text))
        if not more and not ans and text and own_text.get(i) != text:
            pieces = parts(role, text)
            if len(pieces) > 1 and all(k for _, _, k in pieces):
                items.pop(), source.pop()
                for n, (t, _, k) in enumerate(pieces):
                    items.append(Item("message", k, i if n == 0 else None, calls if n == 0 else ()))
                    source.append((role, t))
    # Level 1 knows no archive marks: a stored summary counts as a summary, assumed to stand for what is beside it.
    # A compaction writes kept messages again under new row ids, so "beside" follows the row a message had first.
    early = sorted((r for r in stored if handoff.get(r.id, True)), key=lambda r: born[r.id])
    bare = []
    for n, it in enumerate(items):
        summary, own, again = split({"content": source[n][1]}) if it.id in handoff else (None, "", None)
        bare += [Item("summary", id=n)] if summary is not None else []
        bare += [it] if summary is None or handoff[it.id] else []
    return (judge(stored, items, {}, left_out),
            judge(early, bare, None, {i: w for i, w in left_out.items() if w == "undone"}),
            len(stored), source)


# ---------------------------------------------------------------- attaching
here = threading.local()


def write(log, at, op, build):
    note = {"test": os.environ.get("PYTEST_CURRENT_TEST", ""), "at": at, "op": op, "rows": 0}
    try:
        began = time.perf_counter()
        got = build()
        if got is None:
            note["skipped"] = "no session, store or list"
        else:
            rep, plain_, n, source, extra = got
            said = {}
            for code, where in rep.problems:
                if code in ("not_stored", "shown_twice") and isinstance(where, int) and where < len(source):
                    t = source[where]
                    said.setdefault(code, []).append([t[0], len(t[1]), t[1][:110], t[1][-60:]])
            note.update(rows=n, ms=round(1000 * (time.perf_counter() - began), 2), shown=rep.shown, covered=rep.covered,
                        left_out=rep.left_out, level1=plain_.problems[:40], level2=rep.problems[:40],
                        counts=dict(Counter(k for k, _ in rep.problems)), counts1=dict(Counter(k for k, _ in plain_.problems)),
                        said={k: v[:3] for k, v in said.items()}, **{"never_stored": 0, "stored_twice": 0, **extra})
    except Exception as exc:                                 # the watcher must never disturb the test
        note["watcher_error"] = f"{type(exc).__name__}: {exc}"[:200]
    with open(log, "a") as f:
        f.write(json.dumps(note, default=str) + "\n")


def watch_compressor(cls, log):
    inner, assemble = cls.compress, getattr(cls, "_assemble_compressed", None)

    def noted(call):
        @functools.wraps(call)
        def generate(self, turns, *args, **kwargs):
            seen = getattr(here, "compress", None)
            if seen is not None:
                seen["given"] = (seen["given"] or []) + [dict(m) for m in turns if isinstance(m, dict)]
                seen["folded"] = bool(getattr(self, "_previous_summary", None))
            return call(self, turns, *args, **kwargs)
        return generate

    @functools.wraps(inner)
    def compress(self, messages, *args, **kwargs):
        if getattr(here, "compress", None) is not None or not isinstance(messages, (list, tuple)):
            return inner(self, messages, *args, **kwargs)
        before = [dict(m) for m in messages if isinstance(m, dict)]
        here.compress = seen = {"given": None, "slice": None, "folded": None}
        own = vars(self).get("_generate_summary")            # a test may have put its own writer on the object
        if own is not None:
            self._generate_summary = lambda turns, *a, **k: noted(lambda _, t, *x, **y: own(t, *x, **y))(self, turns, *a, **k)
        try:
            result = inner(self, messages, *args, **kwargs)
        finally:
            here.compress = None
            if own is not None:
                self._generate_summary = own

        def build():
            if not isinstance(result, (list, tuple)):
                return None
            given = seen["given"] if seen["given"] is not None else seen["slice"]
            return (*account_compress(before, [m for m in result if isinstance(m, dict)], given, seen["folded"]), {})
        write(log, "compaction", "compress", build)
        return result

    if assemble:
        @functools.wraps(assemble)
        def assembled(self, messages, start, end, *args, **kwargs):
            if getattr(here, "compress", None) is not None:
                here.compress["slice"] = [dict(m) for m in messages[start:end] if isinstance(m, dict)]
            return assemble(self, messages, start, end, *args, **kwargs)
        cls._assemble_compressed = assembled
    for name in WRITERS:
        if hasattr(cls, name):
            setattr(cls, name, noted(getattr(cls, name)))
    cls.compress = compress


def place(self):
    path = getattr(self, "db_path", None)
    if path is None and hasattr(self, "_store"):
        path = self._store.holder().db_path
    return str(path) if path and os.path.exists(path) else None


def watch_store(cls, log):
    def argument(bound, *names):
        return next((bound[n] for n in names if n in bound), None)

    def handed_in(name, bound):
        """The messages a write was given, as a list."""
        if name in ("append_message", "append"):
            m = bound.get("message")
            return [plain(m) if m is not None else bound]
        if name in ("append_delegation_delivery", "append_completion_note", *MARK, *CLEAR):
            return []
        if name == "rewrite_pruned_rows":
            pairs = [(c[1] if isinstance(c, tuple) else getattr(c, "replacement", None)) for c in bound.get("changes") or ()]
            return [m for m in pairs if m is not None]
        return list(argument(bound, "messages", "compacted_messages", "replacement") or ())

    def wrap(name):
        inner, shape = getattr(cls, name), inspect.signature(getattr(cls, name))

        @functools.wraps(inner)
        def wrapped(self, *args, **kwargs):
            if getattr(here, "store", False):
                return inner(self, *args, **kwargs)
            here.store = True
            try:
                try:
                    bound = shape.bind(self, *args, **kwargs).arguments
                    bound = {**bound, **bound.get("kwargs", {})}
                    path, session = place(self), str(argument(bound, "session_id"))
                except Exception:
                    return inner(self, *args, **kwargs)
                if name in READ:
                    result = inner(self, *args, **kwargs)
                    if not (bound.get("include_ancestors") or bound.get("include_inactive") or bound.get("include_compacted")
                            or getattr(bound.get("request"), "include_lineage", False)
                            or getattr(getattr(bound.get("request"), "view", None), "name", "ACTIVE") != "ACTIVE"):
                        got = getattr(result, "model", result[0] if name == "get_resume_conversations" else result)

                        def read():
                            rows = table(path, session) if path else None
                            return None if rows is None else (*account_read(rows, [plain(m) for m in got]), {})
                        write(log, "read", name, read)
                    return result
                with lock:
                    try:
                        rows = table(path, session) if path else None
                        door, live, uids = before_write((path, session), rows)
                        given = handed_in(name, bound)
                        had = [plain(m).get("message_uid") if isinstance(m, dict) else None for m in given]
                        stored = [isinstance(m, dict) and bool(m.get("_row_id")) and m["_row_id"] in {r["id"] for r in rows or ()} for m in given]
                    except Exception as exc:
                        door, why = None, f"{type(exc).__name__}: {exc}"
                try:
                    result = inner(self, *args, **kwargs)
                except BaseException:                        # a refused write was not taken in; what it left behind was not handed in
                    if door is not None and path:
                        door.top = max([door.top] + [r["id"] for r in table(path, session) or ()])
                    raise

                def wrote():
                    if door is None:
                        raise RuntimeError(why)
                    rows = table(path, session) if path else None
                    if rows is None or name in CLEAR:
                        doors.pop((path, session), None)
                        return None
                    by_id, out = {r["id"]: r for r in rows}, getattr(result, "outcomes", None)
                    handed = []
                    for n, m in enumerate(given):
                        p = plain(m)
                        uid = p.get("message_uid") or had[n]
                        if not uid and out and n < len(out):
                            uid = out[n].message_uid
                        if not uid and name in ("append_message", "append") and result in by_id:
                            uid = by_id[result]["message_uid"]
                        handed.append((mark(p.get("role"), p.get("content"), p.get("tool_call_id"), p.get("tool_calls")), uid, stored[n]))
                    if name in ("append_delegation_delivery", "append_completion_note"):
                        handed = [(r["mark"], r["message_uid"], False) for r in rows if r["id"] > door.top]
                    lost, twice, n = after_write(door, name, handed, live, uids, rows)
                    rep = account_store(rows)
                    return rep, rep, n, [], {"never_stored": lost, "stored_twice": twice}
                with lock:
                    write(log, "write", name, wrote)
                return result
            finally:
                here.store = False
        setattr(cls, name, wrapped)

    for name in (*APPEND, *REWRITE, *MARK, *CLEAR, *READ):
        if callable(getattr(cls, name, None)):
            wrap(name)


SEAMS = (("agent.context_compressor", "ContextCompressor", watch_compressor),
         ("hermes_state", "SessionDB", watch_store),
         ("persistence.sqlite.conversation.messages", "SQLiteMessageRepository", watch_store))


def attach(load=False):
    log = os.environ.get("CONTEXT_CHECK_LOG")
    for name, cls, watch in SEAMS if log else ():
        if load and name not in sys.modules:
            try:
                __import__(name)
            except Exception:
                pass
        cls = vars(sys.modules[name]).get(cls) if name in sys.modules else None
        if cls is not None and "_context_check" not in vars(cls):
            cls._context_check = True
            watch(cls, log)


def pytest_runtest_setup(item):
    attach()


def pytest_runtest_call(item):
    attach(load=True)
