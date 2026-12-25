"""Random sessions through the real Hermes agent with LCM-X installed as a plug-in and the check watching."""
import os
import sys

import real_host
import watch_lcmx

src, seed, turns, restarts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
os.environ.update(LCM_LEAF_CHUNK_TOKENS=str([800, 2000][seed % 2]), LCM_FRESH_TAIL_COUNT=str([4, 8, 16][seed % 3]),
                  LCM_DATABASE_PATH="")
os.environ["PYTEST_CURRENT_TEST"] = f"seed {seed}"
os.environ.pop("LCM_DATABASE_PATH")
h = real_host.Host(src, seed)
os.environ["LCM_DATABASE_PATH"] = str(h.home / "lcm.db")
engine = h.agent.context_compressor
path = str(engine._config.database_path or getattr(engine._store, "db_path", "") or h.home / "lcm.db")
type(engine)._context_check_path = path
watch_lcmx.install(type(engine), os.environ["CONTEXT_CHECK_LOG"])
done = {}
for n in range(turns):
    h.turn(tokens=None, tools=h.rng.choice([0, 0, 1, 1, 2]), size=h.rng.choice([600, 3000, 9000, 9000, 14000]))
    s = str(getattr(h.agent.context_compressor, "_last_compression_status", ""))
    done[s] = done.get(s, 0) + 1
    if len(sys.argv) > 5 and h.rng.random() < float(sys.argv[5]):
        try:
            back = h.undo()
        except Exception as exc:
            print("undo failed", type(exc).__name__, str(exc)[:200])
            raise
        watch_lcmx.undone.setdefault((path, h.sid), []).extend(watch_lcmx.mark(m) if m.get("tool_call_id") else
            watch_lcmx.key(m["role"], watch_lcmx.text_of(m.get("content")).strip()) for m in back)
        done["undo"] = done.get("undo", 0) + 1
    elif h.rng.random() < restarts:
        h.restart()
        done["restart"] = done.get("restart", 0) + 1
import sqlite3
print(seed, done, "summaries", sqlite3.connect(path).execute("select count(*) from summary_nodes").fetchone()[0],
      "own summaries stored as messages", sqlite3.connect(path).execute(
          "select count(*) from messages where role='user' and content like '[%Summary (d%, node %)]%'").fetchone()[0])
