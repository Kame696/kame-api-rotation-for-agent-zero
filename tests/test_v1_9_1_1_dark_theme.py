"""1.9.1.1, issue #1 (dark-penguin's 1.9.1.0 screenshots of 2026-12-14, dark theme):
1. the chip menu's "Agent Zero preset" list opened white with light text (unreadable): Agent Zero gives
   ``color-scheme: dark`` to checkboxes only, and KAME's select was transparent, so the browser drew the open list
   light while KAME painted its text light;
2. the model search under a new, not yet saved fallback row showed the page through it: the draft row had
   ``opacity: 0.9``, which puts the row (and its open list) in a layer of its own, under the text below it.
Reproduced with Agent Zero v2.16's own CSS in a headless browser (audit/2026-12-14-issue1-dark-theme/)."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MENU = ROOT / "extensions" / "webui" / "model-context-strip-end" / "kame-rotation.html"
PANEL = ROOT / "webui" / "kame-panel.html"


def rules(path: Path, selector: str) -> list[str]:
    css = "".join(re.findall(r"<style>(.*?)</style>", path.read_text(encoding="utf-8"), re.S))
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if selector in [s.strip() for s in sel.split(",")]:
            out.append(body)
    return out


def test_the_menu_preset_list_is_drawn_dark_on_a_dark_theme():
    # 1.9.1.3: the chip menu has no preset list any more (it is set in the panel). A list put back in the menu keeps
    # the dark-theme rules below.
    if "<select" not in MENU.read_text(encoding="utf-8"):
        assert 'aria-label="Agent Zero preset"' not in MENU.read_text(encoding="utf-8")
        return
    sel = " ".join(rules(MENU, ".kame-rot-select"))
    assert "color-scheme: dark" in sel, "the open list follows the dark theme"
    assert re.search(r"background(-color)?:\s*var\(--color-background", sel), "a solid background, never transparent"
    assert any("color-scheme: light" in b for b in rules(MENU, ".light-mode .kame-rot-select"))
    opt = " ".join(rules(MENU, ".kame-rot-select option"))
    assert "background" in opt and "var(--color-text)" in opt, "each option says its own colours"


def test_a_draft_row_is_never_see_through():
    for body in rules(PANEL, ".kame-fb-draft"):
        assert "opacity" not in body, "opacity on the row puts its open model list under the page"
    assert rules(PANEL, ".kame-fb-draft .kame-fb-n"), "the draft is still told apart (its number is dimmed)"
