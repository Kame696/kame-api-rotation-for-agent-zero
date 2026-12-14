"""1.9.1.1 (owner points 119, 121; mockup audit/2026-12-13-1.9.1.1-mockups/mockups.png, panel 1): the chip's menu
shows "Last replies" again (clock, model, the model it answered for, first word / total) and each model with the
Overview's own ring, live (`ringSvg`: a segment per key, the pulsing halo while it is asked, green just after it
answered). `chipMenu` is pure: run with node on plain data, no Agent Zero, no browser."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from test_v1_8_3_1_chip_popover import NOW, keys, pool, report, run_js

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
CHIP_HTML = (Path(__file__).resolve().parent.parent / "extensions" / "webui" / "model-context-strip-end"
             / "kame-rotation.html").read_text(encoding="utf-8")

LANES = {"main": [{"identity": "gemini:second"}, {"identity": "gemini:third"}], "utility": [], "utility_model": "",
         "no_fallback": [], "presets": [], "preset": ""}
REPLIES = [
    {"at": NOW - 60, "model": "second", "for": "main-model", "for_name": "main-model", "first_s": 1.9, "total_s": 6.3},
    {"at": NOW - 120, "model": "main-model", "for": "", "first_s": 4.4, "total_s": 11.0},
    {"at": NOW - 180, "model": "main-model", "for": "", "first_s": None, "total_s": None, "failed": True,
     "reason": "every key refused"},
    {"at": NOW - 240, "model": "main-model", "for": "", "first_s": 3.2, "total_s": 8.7},
    {"at": NOW - 300, "model": "third", "for": "", "first_s": 2.6, "total_s": 5.1},
]


def menu(data, now=NOW):
    return run_js("return V.chipMenu(data.report, data.now * 1000, 'main');", {"report": data, "now": now})


def test_last_replies_are_back_in_the_menu():
    m = menu(report(lanes=LANES, replies=REPLIES))
    assert len(m["replies"]) == 4
    first = m["replies"][0]
    assert (first["model"], first["forName"], first["times"]) == ("second", "main-model", "1.9 / 6.3 s")
    assert m["replies"][1]["forName"] == "" and m["replies"][1]["times"] == "4.4 / 11.0 s"
    assert m["replies"][2]["failed"] is True and m["replies"][2]["times"] == "every key refused"
    assert menu(report(lanes=LANES))["replies"] == []
    assert "Last replies" in CHIP_HTML and "p.replies" in CHIP_HTML


def test_each_model_has_the_overview_ring_live():
    asked = report(lanes=LANES, activity={"kind": "calling", "identity": "gemini:main-model", "started_at": NOW - 6})
    rows = menu(asked)["rows"]
    assert all(r["ring"].startswith("<svg") for r in rows)
    assert "<animate" in rows[0]["ring"], "the model being asked pulses, as on the Overview"
    assert "<animate" not in rows[1]["ring"]
    overview = run_js("return V.ringSvg({identity: 'gemini:main-model', pool: data.report.view.pools[0], "
                      "entry: data.report.view.fallback.entries[0]}, data.report.view, data.now * 1000);",
                      {"report": asked, "now": NOW})
    assert rows[0]["ring"] == overview, "the menu draws the Overview's ring, not a copy of it"
    assert "m.ring" in CHIP_HTML


def test_a_held_key_shows_on_the_ring():
    data = report(lanes=LANES, pools=[pool("gemini:main-model", keys("r", "c", "d")), pool("gemini:second", keys("r")),
                                      pool("gemini:third", keys("r"))])
    rows = menu(data)["rows"]
    assert rows[0]["ring"].count("<path") == 3, "a segment per key"
