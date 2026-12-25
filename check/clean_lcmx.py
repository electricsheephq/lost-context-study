"""Sessions without planted faults, driven through the real LCM-X engine with a stub in place of the model."""
import json
import os
import random
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.path.insert(0, os.environ["LCMX_SRC"])
import tests.conftest  # noqa: E402,F401  registers the package the way the project's own tests do
import hermes_lcm.compaction as comp  # noqa: E402
import hermes_lcm.engine as eng  # noqa: E402
from hermes_lcm.config import LCMConfig  # noqa: E402
import watch_lcmx  # noqa: E402

stub = lambda **kw: (f"Earlier turns, {len(str(kw.get('text', '')))} characters.\nExpand for details about: turns", 1)
for m in (comp, eng):
    if hasattr(m, "summarize_with_escalation"):
        m.summarize_with_escalation = stub


clock = [1_790_000_000.0]


def turn(rng, n, said):
    """One user turn: a question, some tool calls, an answer. A few texts repeat on purpose."""
    word = lambda k: " ".join(f"w{rng.randrange(9999)}" for _ in range(k))
    ask = rng.choice(["ok", "continue", "yes"]) if rng.random() < .15 else f"question {n} {word(rng.randrange(5, 80))}"
    out = [{"role": "user", "content": ask}]
    for k in range(rng.choice([0, 0, 1, 1, 2, 4])):
        ids = [f"call_{n}_{k}_{j}" for j in range(rng.choice([1, 1, 2]))]
        out.append({"role": "assistant", "content": rng.choice(["", f"step {n}.{k}"]), "tool_calls": [
            {"id": i, "type": "function", "function": {"name": "read", "arguments": json.dumps({"p": i})}} for i in ids]})
        size = 9000 if rng.random() < .04 else rng.randrange(20, 300)
        out += [{"role": "tool", "tool_call_id": i, "name": "read", "tool_name": "read", "content": f"result {i} {word(size)}"} for i in ids]
    out.append({"role": "assistant", "content": f"answer {n} {word(rng.randrange(10, 120))}"})
    for m in out:                       # what the host stamps on every message it creates
        m["message_uid"], m["timestamp"] = f"{rng.getrandbits(128):032x}", clock[0]
        clock[0] += 1.5
    return out


def reload(view):
    """What Hermes 1.1.0 returns for the same messages after a restart: equal, but without the tool message's `name`."""
    return [{k: v for k, v in m.items() if not (k == "name" and m["role"] == "tool")} for m in json.loads(json.dumps(view))]


def session(seed, turns, ops=()):
    rng, home = random.Random(seed), tempfile.mkdtemp(prefix="cc-", dir=os.environ["CC_TMP"])
    cfg = lambda: LCMConfig(database_path=os.path.join(home, "lcm.db"), embeddings_enabled=False, temporal_rollups_enabled=False,
                            fresh_tail_count=rng_fixed[0], leaf_chunk_tokens=rng_fixed[1])
    rng_fixed = (rng.choice([4, 8, 16]), rng.choice([800, 2000]))

    def start():
        e = eng.LCMEngine(config=cfg(), hermes_home=home)
        e.on_session_start(f"s{seed}", platform="cli", context_length=24000)
        return e
    engine, view, status = start(), ([] if os.environ.get("CC_NO_SYSTEM") else [{"role": "system", "content": "You are a helper."}]), Counter()
    for n in range(turns):
        view += turn(rng, n, None)
        engine.ingest(view)
        if "resume" in ops and rng.random() < .1:
            engine.on_session_end(f"s{seed}", view) if rng.random() < .5 else None
            view = reload(view)
            engine.shutdown()
            engine = start()
            engine.ingest(view)
        if "undo" in ops and rng.random() < .08 and view[-1]["role"] == "assistant":
            back = []
            while view and (not back or back[-1]["role"] != "user"):
                back.append(view.pop())
            watch_lcmx.undone.setdefault((os.path.join(home, "lcm.db"), f"s{seed}"), []).extend(
                ("call", m["tool_call_id"]) if m.get("tool_call_id") else
                watch_lcmx.key(m["role"], watch_lcmx.text_of(m["content"]).strip()) for m in back)
            view = reload(view)            # /undo drops the agent and rebuilds it from the active rows
            engine.shutdown()
            engine = start()
        used = sum(len(str(m.get("content"))) + len(json.dumps(m.get("tool_calls") or "")) for m in view) // 4
        if used > 9000:
            view = engine.compress(view, current_tokens=used)
            # Hermes tells the engine that it has adopted the list; without this the engine must not trust its own proof.
            engine.on_session_start(f"s{seed}", boundary_reason="compression", old_session_id=f"s{seed}", platform="cli",
                                    context_length=24000)
            status[engine._last_compression_status] += 1
    return status


if __name__ == "__main__":
    log, ops = os.environ["CONTEXT_CHECK_LOG"], tuple(filter(None, sys.argv[3].split(","))) if len(sys.argv) > 3 else ()
    watch_lcmx.install(eng.LCMEngine, log)
    first, count = map(int, sys.argv[1].split(":"))
    for s in range(first, first + count):
        os.environ["PYTEST_CURRENT_TEST"] = f"seed {s} {','.join(ops)}"
        print(s, dict(session(s, int(sys.argv[2]), ops)))
