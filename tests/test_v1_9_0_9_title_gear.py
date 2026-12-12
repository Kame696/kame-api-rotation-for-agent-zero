"""1.9.0.9 (owner, 2026-12-12): KAME's page spells its name out, and the chat-bar menu has a small gear that opens the
page on its first tab, Overview (as the Hermes port)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MENU = (ROOT / "extensions" / "webui" / "model-context-strip-end" / "kame-rotation.html").read_text(encoding="utf-8")
STORE = (ROOT / "webui" / "kame-rotation-store.js").read_text(encoding="utf-8")
PANEL = (ROOT / "webui" / "kame-panel.html").read_text(encoding="utf-8")


def test_the_page_heading_is_the_full_name():
    assert '<div class="kame-title">Key-Aware Management Engine - API Rotation</div>' in PANEL


def test_the_menu_gear_opens_the_overview_tab():
    start = MENU.index('class="kame-rot-gear"')
    gear = MENU[start:start + 400]
    assert "$store.kameRotation.openOverview()" in gear
    assert "ensureModalOpen('/plugins/api_rotation_by_kame/webui/main.html')" in gear
    assert ":title" not in gear, "a fixed tooltip (issue #2's rule)"
    assert ".kame-rot-gear {" in MENU, "the gear has its look"
    body = STORE[STORE.index("openOverview()"):STORE.index("openOverview()") + 200]
    assert 'this.openTab("overview")' in body
    tab = STORE[STORE.index("openTab(tab) {"):STORE.index("openTab(tab) {") + 400]
    assert "globalThis.__kameOpenTab = tab" in tab and "panel.tab = tab" in tab and "this.open = false" in tab
