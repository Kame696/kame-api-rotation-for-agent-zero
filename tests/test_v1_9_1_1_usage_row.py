"""1.9.1.1 K4 (study C5, = Hermes tests/test_1_9_1_1_usage_row.py): each calls.jsonl row also carries the tokens and
finish reason Agent Zero's own result gives (``LLMResult.usage`` / ``finish_reason``). The 46 empty answers of
2026-12-13 ("Model returned an empty response") could not be explained: no finish reason or thought tokens logged."""
from __future__ import annotations

import json
from types import SimpleNamespace

import kame_journal as J
from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (loads Agent Zero's stubs)


def test_usage_fields_reads_agent_zero_s_result():
    result = SimpleNamespace(response="", reasoning="", finish_reason="length",
                             usage={"prompt_tokens": 200000, "completion_tokens": 8192,
                                    "prompt_tokens_details": {"cached_tokens": 150000},
                                    "completion_tokens_details": {"reasoning_tokens": 8192}})
    assert J.usage_fields(result) == {"tokens_in": 200000, "tokens_cached": 150000, "tokens_thought": 8192,
                                      "tokens_out": 8192, "finish": "length"}
    assert J.usage_fields(("text", "")) == {}


def test_a_row_carries_the_usage(tmp_path, monkeypatch):
    path = tmp_path / "calls.jsonl"
    monkeypatch.setattr(J, "CALLS_FILE", path, raising=False)
    monkeypatch.setattr(J, "TIMINGS_ON", True, raising=False)
    seen = []
    monkeypatch.setattr(J, "_append", lambda f, c, row: seen.append(row))
    J.record_call(identity="gemini:gemini-4-hydrogen", outcome="empty", usage={"finish": "length", "x": 1})
    assert seen[0]["finish"] == "length" and "x" not in seen[0]
    assert json.dumps(seen[0])


def test_the_engine_reads_the_usage_of_a_result(clean):
    import kame_engine as K
    assert K._kame_usage(SimpleNamespace(usage={"prompt_tokens": 3}, finish_reason="stop")) == {
        "tokens_in": 3, "finish": "stop"}
    assert K._kame_usage(None) == {}


def test_only_known_counts_reach_the_row():
    row = {}
    J._put_usage(row, {"tokens_in": 4, "finish": "stop", "prompt": "never", "tokens_out": None})
    assert row == {"tokens_in": 4, "finish": "stop"} and set(row) <= set(J.USAGE_FIELDS)
    assert J._count(True) is None and J._count(-1) is None and J._count(3.0) == 3
    assert J._field({"a": 1}, "a") == 1 and J._field(SimpleNamespace(a=2), "a") == 2 and J._field(None, "a") is None
