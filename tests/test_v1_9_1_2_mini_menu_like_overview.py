"""1.9.1.2 (owner point 132): the chip's mini menu says what the Overview says for each model.

His Agent Zero, 2026-12-14 10:31 (audit screenshot chipmenu.png): after a Google 503 storm the Overview said
"busy earlier — asked again before it is used" under gemini-4-hydrogen while the mini menu's row for the same model
said "14 ready". `chipRowStatus` (the menu's rows) never read `marked`, the decision core's "held busy" flag that
`modelState` (the Overview) reads since 1.9.1.0 defect E; Hermes' menu row has read it since then (plugin.js
`chipRowStatus`). Node on plain data, the same fixtures as test_v1_9_1_0_next_model.
"""
from __future__ import annotations

from test_v1_8_3_1_chip_popover import NOW, report, run_js  # noqa: F401
from test_v1_9_1_0_next_model import _marked


def test_a_model_the_core_holds_busy_says_so_in_the_menu_as_in_the_overview():
    data = _marked(report(), "gemini:second")
    out = run_js("const m = V.ringModels(data.v).main[1];"
                 " return [V.chipRowStatus(m, data.v, data.n * 1000), V.modelState(m, data.v, data.n * 1000)];",
                 {"v": data["view"], "n": NOW})
    # 1.9.1.3: both say "overloaded" in yellow (the owner saw "busy" in one port and "overloaded" in the other)
    assert out[0] == {"text": "overloaded earlier · asked again before it is used", "tone": "warn"}
    assert out[1]["word"] == "overloaded earlier — asked again before it is used"


def test_a_ready_model_still_shows_its_key_count():
    data = report()
    out = run_js("return V.chipRowStatus(V.ringModels(data.v).main[0], data.v, data.n * 1000);",
                 {"v": data["view"], "n": NOW})
    assert out["text"].endswith("ready") and out["tone"] in ("good", "warn"), out
