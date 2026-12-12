"""1.9.0.9 (decisions/0009 item 7, Agent Zero issue #1, dark-penguin 2026-12-07): a model not called yet says its keys
are not known yet. Before, `oneCount` fell back to `totals.keys` - every distinct key of every provider - so a chat
moved to a model never asked read "2 of 2" (his one Gemini key plus his one local key) while a used model read "1 of 1".
"""
from __future__ import annotations

import json

from test_v1_8_4_0_panel import pool, pure  # noqa: F401
from test_v1_8_2_9_page_store import fresh  # noqa: F401
from test_v1_8_2_7_speed_fallback import clean  # noqa: F401

# his setup: one Gemini key used by another model, one local key; the chat now on a Gemini model never asked
VIEW = {"pools": [pool("google:gemini-3.6-flash", "r"), pool("ollama:qwen3", "r")],
        "totals": {"keys": 2, "ready": 2},
        "fallback": {"entries": [{"identity": "google:gemini-3.5-flash", "label": "gemini-3.5-flash", "role": "primary"}]}}


def test_a_model_not_called_yet_has_no_key_count_of_other_providers():
    out = pure(f"const view = {json.dumps(VIEW)}; return {{ one: v.oneCount(view, 0),"
               " chip: v.chipSummary({available: true, active: true, view}, 0), pop: v.chipPopover({available: true, active: true, view}, 0) };")
    assert (out["one"]["ready"], out["one"]["total"]) == (0, 0), out["one"]
    assert "not known" in out["one"]["phrase"]
    assert out["chip"]["label"] != "2/2" and "2 of 2" not in json.dumps(out)


def test_a_used_model_still_counts_its_own_keys():
    view = dict(VIEW, fallback={"entries": [{"identity": "google:gemini-3.6-flash", "label": "gemini-3.6-flash", "role": "primary"}]})
    out = pure(f"return v.oneCount({json.dumps(view)}, 0);")
    assert (out["ready"], out["total"]) == (1, 1) and out["phrase"] == "1 of 1 keys ready"
