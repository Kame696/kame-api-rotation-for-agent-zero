"""1.9.0.9 (owner point 102): the ranking reads only recent outcomes (Agent Zero's side of the Hermes fix).

His Hermes on 2026-12-08: 3.8 and 3.7 still carried their failures of the 12-06 storm (7-day memory), ranked sick and
were never asked while ready. The core's ``answer_rate`` now counts the outcomes of the last ``RATE_FRESH_S`` only;
``risky`` and the rest of the record keep their seven days.
"""
from __future__ import annotations

import pytest

from test_v1_8_2_7_speed_fallback import KEYS  # noqa: F401 (the host stubs the engine needs)
import kame_decide as D
import kame_engine as K
import kame_model_health as mh

NOW = 1_800_000_000.0
ID = "google/gemini-3.8-flash"


@pytest.fixture(autouse=True)
def _on(monkeypatch):
    monkeypatch.delenv("KAME_NO_REMEMBERED_TROUBLE", raising=False)


def test_a_storm_two_days_old_no_longer_counts_for_the_ranking(tmp_path):
    h = mh.ModelHealth(directory=tmp_path, calls_path=tmp_path / "absent-calls.jsonl")
    for n in range(8):
        h.note(ID, False, call_id=f"s{n}", now=NOW - 40 * 3600 + n)
    assert h.summary(ID, now=NOW) == (8, 8)
    assert h.summary(ID, now=NOW, max_age_s=D.RATE_FRESH_S) == (0, 0)


def test_the_engine_asks_for_the_fresh_window(monkeypatch):
    seen = {}

    class Health:
        def summary(self, identity, now=None, max_age_s=None):
            seen["max_age_s"] = max_age_s
            return (1, 6)

    monkeypatch.setattr(K._KMH, "HEALTH", Health())
    assert K._KameStats(True).answer_rate(ID) == (5, 6)
    assert seen["max_age_s"] == D.RATE_FRESH_S
