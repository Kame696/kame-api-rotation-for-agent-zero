"""1.9.1.8 block G, Agent Zero: every kind of main against every function (REJECTED W37). One row per kind of chat: who may
answer and in which turn, what the page and the agent are told. Whole calls: test_v1_9_1_8_keyless_main.py; with the real
Agent Zero 2.16 and fake providers: ``hermes/research/1.9.1.8/proto/real_agent_zero.py``. Hermes: ``hermes/tests/test_1_9_1_8_every_main.py``."""
from __future__ import annotations

import time
from types import SimpleNamespace

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (stubs Agent Zero)
import kame_engine as K

A, LIST, LITE = K._KA, "google:gemini-3.8-flash", "google:gemini-3.5-flash-lite"
KINDS = {                                   # identity, the walk's keys, local
    "keys": ("google:gemini-4-hydrogen", ["k1", "k2"], False),
    "account": ("codex_oauth:gpt-5.5", [K._KAME_OWN_KEY], False),
    "local": ("ollama:qwen3:8b", [K._KAME_OWN_KEY], True),
}


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(K, "_KAME_CHAT_CANDS", [])
    monkeypatch.setattr(K, "_KAME_REPLY_TIMES", A.Turns())
    yield
    K.set_reserve_models("")


def walk(main, keys, *names):
    entries = [SimpleNamespace(identity=n, domain=n, keys=list(k), fp={x: f"{n}-{x}" for x in k})
               for n, k in ((main, keys), *((n, ["k"]) for n in names))]
    return K._kame_walk_candidates(entries, None, False, False)


@pytest.mark.parametrize("kind", list(KINDS))
@pytest.mark.parametrize("marked", [(), (LITE,), (LIST, LITE), ("main",)])
def test_who_may_answer_and_when(kind, marked):
    main, keys, _local = KINDS[kind]
    K.set_reserve_models("\n".join(main if m == "main" else m for m in marked))
    cands, alone = walk(main, keys, LIST, LITE), kind != "keys"
    assert [c.turn for c in cands] == [0, alone + (LIST in marked), alone + (LITE in marked)]
    assert [c.patient for c in cands] == [alone, False, False]


@pytest.mark.parametrize("kind", list(KINDS))
def test_the_agent_is_told_what_the_chat_runs_on(monkeypatch, kind):
    main, keys, local = KINDS[kind]
    monkeypatch.setattr(K, "_kame_fallback_view", lambda now, context_id=None: {"entries": [
        {"identity": main, "role": "primary", "local": local}, {"identity": LIST, "role": "fallback"}]})
    monkeypatch.setattr(K, "_kame_key_view", lambda now=None, known=True: {
        "pools": [{"identity": main, "keys": 2, "healthy": 2}] if kind == "keys" else []})
    K._KAME_CHAT_CANDS[:] = [walk(main, keys, LIST), {}, None]
    line, detail = K.agent_line("c"), K.agent_detail("c")
    assert ("the user's account" in line) is (kind == "account") and ("2 of 2 keys free" in line) is (kind == "keys")
    assert f"1. {K._kame_live_name(main)}: " in detail and "2. gemini-3.8-flash" in detail


@pytest.mark.parametrize("kind", list(KINDS))
def test_one_model_and_no_list(kind):
    main, keys, _local = KINDS[kind]
    K.set_reserve_models(main)
    (only,) = walk(main, keys)
    assert only.turn == 0, "marked and alone: it still answers"


def test_a_restart_in_the_middle(monkeypatch):
    """The times live in memory; who wrote what is read back from the record."""
    row = {"at": time.time(), "entry": LIST, "call_id": "1", "outcome": "ok", "role": "leg", "conv": "aaaaaaaa", "ms_total": 1}
    text = A.about("me", {"now": time.time(), "replies": K._KAME_REPLY_TIMES.last("c"), "rows": [row], "conv": "aaaaaaaa"})
    assert "written by: gemini-3.8-flash (1)" in text
