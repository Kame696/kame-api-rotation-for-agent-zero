"""1.9.1.1: the API Rotation window opened with no chat on screen still names the utility model (model 0 of the
Utility list).

Found live in the owner's Agent Zero (2026-12-14): opened from the home page, the Fallback tab said "Utility model 1"
and listed only the fallback, while the chip's menu inside a chat said 2 (model 0 gemini-3.5-flash-lite, then the
fallback). ``lanes_view`` asked Agent Zero for the utility model only when a chat was open, but Agent Zero's own
readers (``plugins/_model_config/helpers/model_config.py`` ``get_utility_model_config(agent=None)``) answer the
global setting when there is no chat. Present since 1.9.0.9 (ed0d5d5).
"""
from __future__ import annotations

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixture used by name; also stubs Agent Zero)
import kame_engine as K


@pytest.fixture(autouse=True)
def fresh():
    yield
    K.set_utility_fallback_models("")


def test_with_no_chat_open_the_utility_list_still_starts_with_the_utility_model(monkeypatch):
    asked = []

    def slot_of(agent, reader_name):
        asked.append((agent, reader_name))
        return {"get_utility_model_config": "google:gemini-3.5-flash-lite",
                "get_embedding_model_config": "google:gemini-embedding-2"}.get(reader_name, "")

    monkeypatch.setattr(K, "_kame_slot_of", slot_of)
    K.set_utility_fallback_models("google/gemini-3.1-flash-lite")
    view = K.lanes_view(None)
    assert view["utility_model"] == "google:gemini-3.5-flash-lite"
    assert view["embedding_model"] == "google:gemini-embedding-2"
    assert (None, "get_utility_model_config") in asked
