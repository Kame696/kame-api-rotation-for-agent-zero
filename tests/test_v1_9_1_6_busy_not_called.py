"""1.9.1.6 (found beside the same defect of the owner's Hermes, 2026-12-23 09:26): a model the core holds busy is not the
next reply, called since Agent Zero started or not. The core's ledger is on disk, so after a restart in a storm a model
can be busy with none of its keys used yet; the page promised it the next reply."""
from __future__ import annotations

import shutil

import pytest

from test_v1_8_3_1_chip_popover import NOW, popover, report, run_js

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="no node on this machine")
SAY = "const s = V.nowSentences(data.v, data.n * 1000); return [s.line1, s.line2, s.line3];"


def _after_a_restart(*busy):
    """`third` holds keys and was not called since the start; the models named are held busy by the core."""
    data = report()
    data["view"]["pools"][-1]["unused"] = True
    for entry in data["view"]["fallback"]["entries"]:
        if entry["identity"].split(":")[1] in busy:
            entry.update(busy_kind="busy", busy_until=NOW + 20, probe_at=NOW + 20, marked=True)
    return data


def test_a_busy_model_not_called_yet_is_not_promised_the_next_reply():
    data = _after_a_restart("main-model", "second", "third")
    line1, line2, line3 = run_js(SAY, {"v": data["view"], "n": NOW})
    assert line1 == "Nothing is ready right now — see the models below."
    assert line2.startswith("Every model is busy"), line2
    assert "starts on the next model" in line3, line3
    assert popover(data)["sentence"].startswith("Every model is busy")


def test_a_free_model_not_called_yet_still_is():
    data = _after_a_restart("main-model", "second")
    line1, _line2, line3 = run_js(SAY, {"v": data["view"], "n": NOW})
    assert line1.startswith("Ready — your next reply goes to third"), line1
    assert "starts on third" in line3, line3


def test_a_model_in_reserve_does_not_lead_over_one_whose_overload_is_over():
    """1.9.1.9 (seen in the owner's Hermes, 2026-12-30): hours after a storm the menu announced the model marked R, while the
    core asks the main first (``next_lead``). With the overloads still on, the reserve is the next one, as in the core."""
    data = _after_a_restart("main-model", "second")
    data["view"]["lanes"] = {"reserve": [data["view"]["pools"][-1]["identity"]]}
    assert run_js(SAY, {"v": data["view"], "n": NOW})[0].startswith("Ready — your next reply goes to third")
    assert run_js(SAY, {"v": data["view"], "n": NOW + 60})[0].startswith("Ready — your next reply goes to main-model")
    data["view"]["lanes"] = {"reserve": []}
    assert run_js(SAY, {"v": data["view"], "n": NOW + 60})[0].startswith("Ready — your next reply goes to third")
