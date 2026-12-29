"""1.9.1.8 block D in Agent Zero (owner point 400): ``kame_state`` answers one subject, from the records that survive a restart.
What each subject says is tested once for both ports: hermes/tests/test_1_9_1_8_agent_knows.py (one file, guard G5)."""
from __future__ import annotations

import json
import time

import pytest

from test_v1_9_1_6_awareness import K, MAIN, ROOT, chat, load  # noqa: F401
import asyncio

A, J = K._KA, K._KJ


@pytest.fixture
def data(monkeypatch, tmp_path):
    monkeypatch.setattr(J, "_path", lambda name: tmp_path / name)
    rows = [{"at": time.time() - 9, "identity": MAIN, "entry": MAIN, "call_id": "1", "outcome": "refused", "kind": "server",
             "role": "lead", "conv": "aaaaaaaa", "ms_total": 900, "key": "k"},
            {"at": time.time() - 5, "identity": "google:gemini-3.8-flash", "entry": "google:gemini-3.8-flash", "call_id": "1",
             "outcome": "ok", "role": "leg", "conv": "aaaaaaaa", "ms_total": 5000, "ms_to_first_sign": 3000, "key": "k"}]
    (tmp_path / "calls.1.jsonl").write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
    (tmp_path / "calls.jsonl").write_text(json.dumps(rows[1]) + "\n", encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("subject", list(A.SUBJECTS))
def test_the_tool_answers_each_subject(chat, data, monkeypatch, subject):  # noqa: F811
    class Tool:
        def __init__(self, agent):
            self.agent = agent

    module = load(monkeypatch, ROOT / "tools/kame_state.py",
                  tool={"Tool": Tool, "Response": lambda message, break_loop: message})
    text = asyncio.run(module.KameState(chat).execute(about=subject))
    assert 40 < len(text) < 3300 and text != asyncio.run(module.KameState(chat).execute())
    want = {"why": "gemini-3.8-flash, a second request, the first was late, first word in 3 s. Also asked: gemini-4-hydrogen overloaded.",
            "today": "gemini-4-hydrogen: 1 asked, 0 answered, refused: 1 overloaded", "setup": "Utility list, in order: ",
            "now": "9 of 14 keys free", "limits": "Agent Zero's", "me": "written by: gemini-3.8-flash (1)"}
    assert want.get(subject, "") in text, text


def test_the_chats_mark_reaches_the_record(chat):  # noqa: F811
    K.turn_started(chat)
    K._kame_after_answer(MAIN, {"identity": MAIN, "call_type": "Chat", "progress": {}, "facts": {}, "conv": "f" * 40},
                         time.perf_counter() - 1.0)
    assert K._KAME_REPLY_TIMES.conv("chat-1") == "f" * 40


def test_a_setting_the_user_changed_is_known_after_a_restart(data, monkeypatch):
    monkeypatch.setattr(K, "_KAME_LAST_SETTINGS", None)
    K.note_setting_changes()
    K.set_reserve_models("google/a\ngoogle/b")
    try:
        assert K.note_setting_changes() == ["reserve_models"]
    finally:
        K.set_reserve_models("")
    assert "reserve_models: google:a · google:b" in A.about("changes", {"now": time.time(), "changes": A.lines_of(J.files(J.CHANGES_FILE))})


def test_the_prompt_names_every_subject():
    text = (ROOT / "prompts/agent.system.tool.kame_state.md").read_text(encoding="utf-8")
    assert all(f"{name} ({what})" in text for name, what in A.SUBJECTS.items())


def test_the_row_keeps_who_was_passed_over(data):
    J.record_call(identity=MAIN, outcome="ok", entry=MAIN, passed="x: overloaded")
    assert A.lines_of([data / "calls.jsonl"])[-1]["passed"] == "x: overloaded"


def test_asked_through_parallel_it_speaks_of_the_persons_chat(chat, data, monkeypatch):  # noqa: F811
    """Agent Zero's ``parallel`` runs each tool in a chat of its own, which has no replies."""
    asked = []
    monkeypatch.setattr(K, "agent_detail", lambda ctx, about="": asked.append(ctx) or "x")
    module = load(monkeypatch, ROOT / "tools/kame_state.py", tool={
        "Tool": type("Tool", (), {"__init__": lambda self, agent: setattr(self, "agent", agent)}),
        "Response": lambda message, break_loop: message})
    worker = type("Context", (), {"id": "worker", "get_data": lambda self, key: {"_parallel_parent_context_id": "his"}.get(key)})()
    for context, wanted in ((worker, "his"), (type("Context", (), {"id": "his2", "get_data": lambda self, key: None})(), "his2")):
        asyncio.run(module.KameState(type("Agent", (), {"context": context})()).execute(about="me"))
        assert asked[-1] == wanted
