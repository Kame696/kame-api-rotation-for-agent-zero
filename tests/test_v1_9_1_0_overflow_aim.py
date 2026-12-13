"""1.9.1.0 defect A (owner point 112): KAME's menu closed on the way to it inside Agent Zero's "More controls" menu.

On a narrow model strip Agent Zero 2.16 (`webui/js/overflow.js`) moves KAME's chip into "More controls" (the last
item goes first). Hovering an entry there opens that entry's panel and closes the open one; KAME's panel is tall, so it
is pushed up, and the way from KAME's entry to it crosses "Context window". A harness of Agent Zero's real overflow.js
with KAME's real chip walked 1111111111111000000000000 (closed half way); with the aim grace, 1111111111111111111111111,
and a resting hover on "Context window" still opens Context window (Agent Zero's own behaviour is kept).

Here: the pure triangle test the grace uses, and the chip names itself in that menu ("API Rotation", not "14/14").
"""
from __future__ import annotations

from pathlib import Path

from test_v1_8_3_1_chip_popover import run_js

CHIP = (Path(__file__).resolve().parent.parent / "extensions" / "webui" / "model-context-strip-end"
        / "kame-rotation.html").read_text(encoding="utf-8")
PANEL = {"left": 311, "right": 710, "top": 448, "bottom": 792}       # the harness's narrow strip, measured


def aiming(exit_, point, rect=PANEL):
    return run_js("return V.aimingAt(data.e, data.p, data.r);", {"e": exit_, "p": point, "r": rect})


def test_the_way_to_the_panel_across_context_window_is_kept():
    # the harness's own path: left KAME's entry at (290, 640), crossing "Context window" at (300, 635)
    assert aiming([290, 640], [300, 635]) is True
    assert aiming([290, 640], [309, 600]) is True


def test_a_move_away_from_the_panel_is_not_kept():
    assert aiming([290, 640], [200, 600]) is False          # back left, toward the other entries
    assert aiming([290, 640], [300, 300]) is False          # far above the panel


def test_a_panel_on_the_left_or_above_is_aimed_at_too():
    left = {"left": 10, "right": 300, "top": 100, "bottom": 500}
    assert aiming([400, 450], [350, 430], left) is True
    above = {"left": 300, "right": 700, "top": 50, "bottom": 300}
    assert aiming([500, 400], [500, 350], above) is True
    assert aiming([500, 400], [500, 450], above) is False


def test_nothing_known_is_never_kept():
    assert aiming(None, [1, 1]) is False


def test_the_chip_names_itself_in_more_controls():
    assert 'data-overflow-label="API Rotation"' in CHIP


def test_the_store_installs_the_grace_once_and_removes_it():
    store = (Path(__file__).resolve().parent.parent / "webui" / "kame-rotation-store.js").read_text(encoding="utf-8")
    assert "this._unAim = installAimGrace(() => this.open)" in store
    assert "if (this._unAim) this._unAim();" in store
