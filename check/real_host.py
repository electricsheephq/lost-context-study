"""Drive the real Hermes agent, with its own database, tools and restarts. Only the model's replies are scripted."""
import copy
import json
import os
import random
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
SUMMARY = "## Goal\nNumbered steps.\n## Progress\nEarly ones done."


def install_lcmx(src, home):
    """Install LCM-X the way a user does: a plug-in folder and two lines of config. Must run before Hermes is imported."""
    (home / "plugins").mkdir(exist_ok=True)
    (home / "plugins" / "hermes-lcm-x").symlink_to(src)
    (home / "config.yaml").write_text("plugins:\n  enabled: [hermes-lcm-x]\ncontext:\n  engine: lcm-x\nmodel:\n  context_length: 64000\n")
    os.environ.update(LCM_EMBEDDINGS_ENABLED="false", LCM_TEMPORAL_ROLLUPS_ENABLED="false")
    from hermes_cli.plugins import discover_plugins, get_plugin_context_engine
    discover_plugins()
    engine = get_plugin_context_engine()
    if engine is None:
        raise RuntimeError("LCM-X did not load")
    module = sys.modules[type(engine).__module__]
    for m in (module, sys.modules.get(module.__name__.rsplit(".", 1)[0] + ".compaction")):
        if hasattr(m, "summarize_with_escalation"):
            m.summarize_with_escalation = lambda **kw: ("Earlier turns.\nExpand for details about: turns", 1)
    return module


def usage(n):
    return NS(prompt_tokens=n, completion_tokens=100, total_tokens=n + 100)


def reply(text, tokens, calls=()):
    tools = [NS(id=i, type="function", function=NS(name=f, arguments=json.dumps(a))) for i, f, a in calls] or None
    return NS(choices=[NS(message=NS(content=text, tool_calls=tools), finish_reason="tool_calls" if tools else "stop")],
              model="test/model", usage=usage(tokens))


class Host:
    def __init__(self, engine=None, seed=0):
        self.rng, self.engine_src, self.home = random.Random(seed), engine, Path(tempfile.mkdtemp(prefix="host-", dir=os.environ["CC_TMP"]))
        os.environ["HERMES_HOME"] = os.environ["HOME"] = str(self.home)
        self.sid, self.n, self.sent, self.eng = "sid", 0, [], install_lcmx(engine, self.home) if engine else None
        from persistence_assembly import open_persistence, profile_scope
        aux = lambda **kw: NS(choices=[NS(message=NS(content=SUMMARY if kw.get("task") == "compression" else "Title", tool_calls=None),
                                          finish_reason="stop")], model="aux", usage=None)
        for where in ("agent.context_compressor.call_llm", "agent.title_generator.call_llm"):
            patch(where, aux).start()
        self.db = open_persistence(profile_scope(home=self.home))
        self.start()

    def start(self):
        from run_agent import AIAgent
        with patch("agent.process_bootstrap.OpenAI"):
            self.agent = AIAgent(api_key="test-key-1234567890", base_url="https://openrouter.ai/api/v1", model="test/model",
                                 quiet_mode=True, persistence=self.db, session_id=self.sid, skip_context_files=True, skip_memory=True)
        self.agent.client, self.agent.tool_delay, self.agent.save_trajectories = MagicMock(), 0, False
        self.history = [m.as_openai_message() for m in self.db.messages.read_resume_conversations(self.sid).model] if self.n else []

    def restart(self):
        """The process ends and the next one loads the session from disk."""
        engine = self.agent.context_compressor
        if self.eng:
            engine.shutdown()
        self.start()

    def undo(self):
        """What /undo does: the store takes back the last user turn, the agent is dropped, the next one reloads."""
        users = [m for m in self.history if m.get("role") == "user" and str(m.get("content")).startswith("U")]
        cut = self.history.index(users[-1])
        back = self.history[cut:]
        self.db.messages.rewind_user_turn(self.sid, -1)
        self.restart()
        return back

    def turn(self, tokens=5_000, tools=0, size=200):
        self.n += 1
        plan = []
        for k in range(tools):
            f = self.home / f"file_{self.n}_{k}.txt"
            f.write_text("\n".join(f"line {self.n}.{k}.{j} " + " ".join(f"w{self.rng.randrange(9999)}" for _ in range(8)) for j in range(max(1, size // 60))))
            plan.append(reply(f"step {self.n}.{k}", tokens or 0, [(f"call_{self.n}_{k}", "read_file", {"path": str(f)})]))
        plan.append(reply(f"A{self.n} " + " ".join(f"w{self.rng.randrange(9999)}" for _ in range(300)), tokens or 0))
        answers = iter(plan)

        def create(**kw):
            self.sent.append(copy.deepcopy(kw["messages"]))
            out = next(answers)
            if tokens is None:                      # report the size that was really sent
                out.usage = usage(sum(len(json.dumps(m, default=str)) for m in kw["messages"]) // 4)
            return out
        self.agent.client.chat.completions.create.side_effect = create
        text = f"U{self.n} please continue with the next step"
        out = self.agent.run_conversation(user_message=text, conversation_history=self.history, task_id=self.sid, persist_user_message=text)
        self.history = out.get("messages", self.history)
        return out


if __name__ == "__main__":
    import sqlite3
    h = Host(sys.argv[1] if sys.argv[1] != "builtin" else None, 1)
    for n in range(1, 7):
        h.turn(tools=n % 3, size=16000 if n == 4 else 300)
    roles = [(m["role"], str(m.get("content"))[:40], len(str(m.get("content")))) for m in h.sent[-1]]
    print(len(h.sent), "requests; last:", roles[:4], "...", roles[-3:])
    tool = next(m for m in h.history if m["role"] == "tool")
    print("tool message in the live list:", {k: str(v)[:24] for k, v in tool.items()})
    if h.eng:
        where = h.agent.context_compressor._config.database_path or h.home / "lcm.db"
        print("engine", type(h.agent.context_compressor).__name__, "store", str(where).replace(str(h.home), "<home>"))
        q = lambda: sqlite3.connect(where).execute("select count(*), count(distinct role||coalesce(content,'')||coalesce(tool_call_id,'')) from messages").fetchone()
        print("stored/distinct before restart", q()); h.restart()
        print("tool message after reload:", {k: str(v)[:24] for k, v in next(m for m in h.history if m["role"] == "tool").items()})
        h.turn(); print("after restart and one more turn", q())
