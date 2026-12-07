"""1.9.0.8 (issue #1, the reporter's screenshots of 1.9.0.7.1, 2026-12-07): the chat's own model is the next reply.

His chat runs a local model through Agent Zero's vLLM provider (``vllm:qwen3.8-flash-next``); his list is two Gemini
models. Right after a restart, before the chat's first reply, the popover listed his model first (1.9.0.7.1) but said
"next reply: gemini-3.1-flash-lite" and the tooltip "your next reply goes to gemini-3.1-flash-lite": the first row
had no key pool yet (KAME learns a local model's key on its first call), and only a row with a pool could be "next".
After one reply the same model read "hosted_vllm/qwen3.8-flash-next": LiteLLM's route for Agent Zero's ``vllm``,
``llama_cpp`` and ``omlx`` providers is ``hosted_vllm``, which the name cleaner did not know (it knew ``google`` ->
``gemini`` only). Agent Zero v2.16's routes: ``conf/model_providers.yaml`` ``litellm_provider``.
"""
from __future__ import annotations

import pytest

from test_v1_8_2_9_view_logic import NODE, run_js
import kame_engine as K

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def before_first_reply():
    """The reporter's first screenshot: his chat's local model (no pool yet), then his two Gemini models."""
    return {
        "available": True, "active": True, "version": "1.9.0.8",
        "view": {
            "pools": [
                {"identity": "google:gemini-3.1-flash-lite", "label": "gemini-3.1-flash-lite", "keys": 1,
                 "unused": True, "key_states": [["k1", "r", None]]},
                {"identity": "google:gemini-3.5-flash-lite", "label": "gemini-3.5-flash-lite", "keys": 1,
                 "unused": True, "key_states": [["k1", "r", None]]},
            ],
            "key_groups": [], "totals": {"keys": 1, "ready": 1},
            "fallback": {"state": "on", "entries": [
                {"identity": "vllm:qwen3.8-flash-next", "label": "qwen3.8-flash-next", "role": "primary",
                 "main_chat": True, "local": True, "in_list": False},
                {"identity": "google:gemini-3.1-flash-lite", "label": "gemini-3.1-flash-lite", "role": "fallback"},
                {"identity": "google:gemini-3.5-flash-lite", "label": "gemini-3.5-flash-lite", "role": "fallback"},
            ]},
            "activity": {"kind": "idle"}, "replies": [], "speed": {"mode": "off"}, "generated_at": 1000.0,
        },
    }


def test_before_the_chats_first_reply_the_next_reply_is_the_chats_own_model():
    out = run_js("const p = V.chipPopover(data, 1000000); const s = V.chipSummary(data, 1000000);"
                 "return { sentence: p.sentence, headline: s.headline, first: p.models[0].name };", before_first_reply())
    assert out["first"] == "qwen3.8-flash-next"
    assert out["sentence"] == "Ready - next reply: qwen3.8-flash-next", out
    assert "your next reply goes to qwen3.8-flash-next" in out["headline"], out
    assert "gemini" not in out["sentence"] + out["headline"]
    assert "keys ready" not in out["headline"], "no count of other models' keys beside a model whose keys are not known"


def test_a_list_model_without_a_pool_is_still_never_called_next():
    data = before_first_reply()
    entries = data["view"]["fallback"]["entries"]
    entries[0], entries[1] = entries[1], entries[0]
    entries[0]["role"], entries[1]["role"] = "primary", "fallback"
    data["view"]["pools"][0]["unused"] = False
    data["view"]["pools"][0]["key_states"] = [["k1", "s", 4000.0]]      # the chat's own model rests
    entries.insert(1, {"identity": "openai:gpt-9", "label": "gpt-9", "role": "fallback"})  # no pool, never asked
    out = run_js("return V.chipPopover(data, 1000000).sentence;", data)
    assert out == "Ready - next reply: gemini-3.5-flash-lite", "only the chat's own model is 'next' without a pool"


@pytest.mark.parametrize("identity", [
    "vllm:hosted_vllm/qwen3.8-flash-next", "llama_cpp:hosted_vllm/qwen3.8-flash-next",
    "omlx:hosted_vllm/qwen3.8-flash-next", "vllm:qwen3.8-flash-next",
])
def test_a_local_model_keeps_the_name_the_user_wrote(identity):
    assert run_js("return V.modelName({ identity: data.id });", {"id": identity}) == "qwen3.8-flash-next"
    assert K._kame_live_name(identity) == "qwen3.8-flash-next"


@pytest.mark.parametrize("identity,name", [
    ("other:openai/my-model", "my-model"), ("venice:veniceai/llama-4", "llama-4"), ("zai_coding:zai/glm-5", "glm-5"),
    ("google:gemini/gemini-3.8-flash", "gemini-3.8-flash"),
    ("openrouter:meta-llama/llama-4", "meta-llama/llama-4"),          # a vendor path that belongs to the model
])
def test_agent_zeros_litellm_routes_are_not_part_of_the_name(identity, name):
    assert run_js("return V.modelName({ identity: data.id });", {"id": identity}) == name
    assert K._kame_live_name(identity) == name


def test_after_the_first_reply_the_row_and_the_sentence_keep_that_name():
    data = before_first_reply()
    data["view"]["fallback"]["entries"][0].update(identity="vllm:hosted_vllm/qwen3.8-flash-next",
                                                  label="hosted_vllm/qwen3.8-flash-next")
    data["view"]["pools"].insert(0, {"identity": "vllm:hosted_vllm/qwen3.8-flash-next",
                                     "label": "hosted_vllm/qwen3.8-flash-next", "keys": 1, "unused": False,
                                     "key_states": [["k2", "r", None]]})
    out = run_js("const p = V.chipPopover(data, 1000000); const s = V.chipSummary(data, 1000000);"
                 "return { sentence: p.sentence, headline: s.headline, first: p.models[0].name };", data)
    assert out["first"] == "qwen3.8-flash-next"
    assert out["sentence"] == "Ready - next reply: qwen3.8-flash-next"
    assert "your next reply goes to qwen3.8-flash-next" in out["headline"], out
