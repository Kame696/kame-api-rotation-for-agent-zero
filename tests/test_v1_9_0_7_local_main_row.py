"""1.9.0.7, issue #1 again (a user's comment: his llama.cpp main model "is still stuck there in the list", it is not in
KAME's config.json, and deleting usr/plugin-data did not remove it).

What he sees is the first row of the page's list: the model the conversation runs on - the last model that answered,
else Agent Zero's own chat model, read from Agent Zero's model settings (``_kame_primary_identity``). It is not a
fallback entry, and a model on the user's own machine is never where KAME moves or races a reply (1.9.0.6): the walk's
candidates leave it out unless it is written in the list. The row now says so: "your chat model, from Agent Zero's
model settings", and for a local one that API Rotation never uses it as a fallback.

No Agent Zero installation, no network.
"""
from __future__ import annotations

import time

import pytest

from test_v1_8_2_7_speed_fallback import clean, fake_models  # noqa: F401  (fixtures used by name)
from test_v1_8_2_9_page_store import NODE, run_store
from test_v1_8_3_1_any_model import resolver  # noqa: F401
import kame_engine as K

LOCAL = ("llama_cpp", "qwen3.6-35b-a3b", "")
G1 = "google:gemini-3.1-flash-lite"
G2 = "google:gemini-3-flash-preview"
LIST = "google/gemini-3.1-flash-lite, google/gemini-3-flash-preview"


@pytest.fixture
def local_chat(monkeypatch):
    monkeypatch.setattr(K, "_kame_configured_slots", lambda: [("chat", *LOCAL)])
    monkeypatch.setitem(K._KAME_PRIMARY, "identity", f"{LOCAL[0]}:{LOCAL[1]}")
    yield
    K.set_fallback_models("")


def test_the_lists_first_row_is_the_chat_model_and_says_it_is_local_and_not_a_fallback(local_chat):
    K.set_fallback_models(LIST)
    entries = K._kame_fallback_view(time.time())["entries"]
    first = entries[0]
    assert first["role"] == "primary" and first["identity"] == f"{LOCAL[0]}:{LOCAL[1]}"
    assert first["main_chat"] is True and first["local"] is True and first["in_list"] is False
    assert [e["role"] for e in entries[1:]] == ["fallback", "fallback"]
    assert all("main_chat" not in e for e in entries[1:])


def test_a_local_main_model_is_never_a_candidate_of_the_walk(fake_models, resolver):
    resolver.main = {"provider": LOCAL[0], "name": LOCAL[1], "api_base": LOCAL[2]}
    K.set_fallback_models(LIST)
    ctx = {"call_type": "Chat", "main_chat": True, "identity": G1, "entry_name": "unified_call", "all_keys": ["k"],
           "kwargs": {}, "attempt": None}
    ids = [e.identity for e in K._kame_walk_entries(None, ctx, None)]
    assert not any("qwen" in i or "llama" in i for i in ids), ids
    K.set_fallback_models("")


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_the_page_names_the_row_as_the_chat_model():
    out = run_store(
        'const s = await import("/plugins/api_rotation_by_kame/webui/kame-panel-store.js");\n'
        "return [s.mainChatNote({ local: true, in_list: false }), s.mainChatNote({ local: false }),"
        " s.mainChatNote({ local: true, in_list: true })];", {})
    local, cloud, listed = out
    assert "your chat model" in local and "Agent Zero's model settings" in local and "never uses it as a fallback" in local
    assert "not a fallback entry" in cloud and "never uses" not in cloud
    assert listed == cloud, "a local model the user wrote in the list is used like any other"
