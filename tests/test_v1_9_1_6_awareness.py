"""1.9.1.6, section 5 (the owner's idea): the agent itself knows KAME's state. Agent Zero's wiring; what the line and the tool
say is held in Hermes' test_1_9_1_6_awareness.py (one file in both ports, guard G5).

The first request of a message carries the line, the next ones do not, and it is never kept in the chat.
"""
from __future__ import annotations

import asyncio
import importlib.util
import sys
import time
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import provider_doc_gate as G  # noqa: E402

K = G.load_engine()
MAIN = "gemini:gemini-4-hydrogen"


@pytest.fixture
def chat(monkeypatch):
    """One chat whose main model is overloaded, with 9 of its 14 keys free."""
    monkeypatch.setattr(K, "_KAME_REPLY_TIMES", K._KA.Turns())
    monkeypatch.setattr(K, "_kame_fallback_view", lambda now, context_id=None: {"entries": [
        {"identity": MAIN, "marked": True, "busy_kind": "busy", "busy_until": now + 40}]})
    monkeypatch.setattr(K, "_kame_key_view", lambda now=None, known=True: {"pools": [{"identity": MAIN, "keys": 14, "healthy": 9}]})
    context = types.SimpleNamespace(id="chat-1")
    agent = types.SimpleNamespace(number=0, context=context, get_data=lambda name: None)
    token = K._KAME_CURRENT_AGENT.set(agent)
    yield agent
    K._KAME_CURRENT_AGENT.reset(token)


def load(monkeypatch, path, **modules):
    """A file Agent Zero loads by itself, with its own names in place."""
    helpers = types.ModuleType("helpers")
    monkeypatch.setitem(sys.modules, "helpers", helpers)
    for name, names in modules.items():
        module = types.ModuleType("helpers." + name)
        for key, value in names.items():
            setattr(module, key, value)
        monkeypatch.setitem(sys.modules, "helpers." + name, module)
    package = types.ModuleType("usr.plugins.api_rotation_by_kame")
    package.kame_engine = K
    for name, module in (("usr", types.ModuleType("usr")), ("usr.plugins", types.ModuleType("usr.plugins")),
                         ("usr.plugins.api_rotation_by_kame", package)):
        monkeypatch.setitem(sys.modules, name, module)
    spec = importlib.util.spec_from_file_location("kame_under_test_" + path.stem.strip("_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Extension:
    def __init__(self, agent=None):
        self.agent = agent


def test_the_first_request_of_a_message_carries_the_line(chat, monkeypatch):
    module = load(monkeypatch, ROOT / "extensions/python/message_loop_prompts_after/_95_kame_awareness.py",
                  extension={"Extension": Extension})
    for number, iteration, told in ((0, 0, True), (0, 1, False), (1, 0, False)):
        chat.number = number
        loop = types.SimpleNamespace(iteration=iteration, extras_temporary={})
        asyncio.run(module.KameAwareness(chat).execute(loop_data=loop))
        assert ("9 of 14 keys free" in loop.extras_temporary.get("kame_api_rotation", "")) is told


def test_the_tool_answers_from_the_running_process(chat, monkeypatch):
    class Tool:
        def __init__(self, agent):
            self.agent = agent

    module = load(monkeypatch, ROOT / "tools/kame_state.py",
                  tool={"Tool": Tool, "Response": lambda message, break_loop: (message, break_loop)})
    message, stops = asyncio.run(module.KameState(chat).execute())
    assert "gemini-4-hydrogen: 9 of 14 keys free, overloaded at the provider now" in message and stops is False
    prompt = (ROOT / "prompts/agent.system.tool.kame_state.md").read_text(encoding="utf-8")
    assert '"tool_name": "%s"' % K._KA.TOOL in prompt and K._KA.TOOL_WHEN in prompt


def test_an_answered_step_is_counted_by_the_reply_path(chat):
    K.turn_started(chat)
    ctx = {"identity": MAIN, "call_type": "Chat", "progress": {"first_sign_at": time.time() - 6.0}, "facts": {"attempts": 3}}
    K._kame_after_answer(MAIN, ctx, time.perf_counter() - 10.0)
    (spent,) = K._KAME_REPLY_TIMES.last("chat-1")
    assert (spent["steps"], spent["requests"]) == (1, 3) and spent["silent_s"] == pytest.approx(4.0, abs=0.3)


def test_the_agent_can_tell_which_model_did_each_thing(chat, monkeypatch):
    """Owner, 2026-12-22: through Agent Zero's own extension point, which gives the tool's name."""
    module = load(monkeypatch, ROOT / "extensions/python/tool_execute_after/_95_kame_tool_used.py",
                  extension={"Extension": Extension})
    K.turn_started(chat)
    for tool in ("search_engine", "response"):
        ctx = {"identity": MAIN, "call_type": "Chat", "progress": {"first_sign_at": time.time() - 1.0}, "facts": {}}
        K._kame_after_answer(MAIN, ctx, time.perf_counter() - 2.0)
        asyncio.run(module.KameToolUsed(chat).execute(response=None, tool_name=tool))
    assert "by gemini-4-hydrogen: search_engine, the written answer" in K.agent_detail("chat-1")


def test_a_background_job_is_told_by_its_name_and_the_copies_are_counted(chat, monkeypatch):
    """2026-12-22, his Agent Zero: the title was told as "utility", and 11 requests as 5."""
    monkeypatch.setattr(K, "_KAME_UTILITY_REPLIES", K.collections.deque(maxlen=30))
    K.turn_started(chat)
    K._kame_note_utility_reply(MAIN, {"flight": {"job": "utility"}, "aux_task": "title_generation"}, time.perf_counter() - 3.0)
    ctx = {"identity": MAIN, "call_type": "Chat", "progress": {}, "facts": {"attempts": 1, "sent": 6}}
    K._kame_after_answer(MAIN, ctx, time.perf_counter() - 2.0)
    text = K.agent_detail("chat-1")
    assert "title_generation: gemini-4-hydrogen" in text and "6 request(s)" in text, text


def test_a_failure_is_an_empty_line(chat, monkeypatch):
    monkeypatch.setattr(K, "_kame_fallback_view", lambda now, context_id=None: 1 / 0)
    assert K.agent_line("chat-1") == ""


def test_a_model_of_the_list_finds_its_keys_under_the_name_litellm_gives_it(monkeypatch):
    """Live, 2026-12-22 11:45: the list says ``google:gemini-4-hydrogen``, the keys ``google:gemini/gemini-4-hydrogen``, and the
    tool said "not asked yet" of a model that had just answered five times."""
    monkeypatch.setattr(K, "_KAME_REPLY_TIMES", K._KA.Turns())
    monkeypatch.setattr(K, "replies_report", list)          # not the answers of the tests that ran before
    monkeypatch.setattr(K, "_kame_fallback_view", lambda now, context_id=None: {"entries": [
        {"identity": "google:gemini/gemini-helium"}, {"identity": "google:gemini-4-hydrogen"},
        {"identity": "google:gemini-3.7-flash"}]})
    monkeypatch.setattr(K, "_kame_key_view", lambda now=None, known=True: {"pools": [
        {"identity": "google:gemini/gemini-helium", "keys": 14, "healthy": 14},
        {"identity": "google:gemini/gemini-4-hydrogen", "keys": 14, "healthy": 12}]})
    text = K.agent_detail("chat-1")
    assert "1. gemini-helium: 14 of 14 keys free" in text and "2. gemini-4-hydrogen: 12 of 14 keys free" in text, text
    assert "3. gemini-3.7-flash: not asked since KAME started" in text
