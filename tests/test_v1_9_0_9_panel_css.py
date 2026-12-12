"""1.9.0.9: every KAME class the page uses has a rule in the page's own <style>.

Agent Zero's stylesheet knows nothing of KAME's classes. A class the markup uses with no rule draws as the browser's
default: in the owner's container (2026-12-12) "Advanced (2)" was a white button box instead of the mockup's link
(`kame-link-btn`, added in 1.9.0.9 with no rule). The Hermes port checks the same thing with tools/host_css.py.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = [ROOT / "webui" / "kame-panel.html", ROOT / "extensions" / "webui" / "model-context-strip-end" / "kame-rotation.html"]
SCRIPTS = [ROOT / "webui" / name for name in ("kame-panel-store.js", "kame-view.js", "kame-rotation-store.js")]
# Hooks with no look of their own: a grid child and an svg the script finds by class.
NO_LOOK = {"kame-setting-label", "kame-legend-svg"}


def used_and_styled(page: Path):
    text = page.read_text(encoding="utf-8")
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", text, re.S))
    used = set()
    for attr in re.findall(r'\bclass="([^"]+)"', text):
        used |= set(attr.split())
    for attr in re.findall(r':class="([^"]+)"', text):
        used |= set(re.findall(r"'([a-z0-9-]+)'", attr))
    scripts = "".join(p.read_text(encoding="utf-8") for p in SCRIPTS)
    used |= set(re.findall(r"[\"'`](kame-[a-z0-9-]+)[\"'` ]", scripts))
    # a class built by concatenation ('kame-tone-' + tone) is a prefix, checked by its full names elsewhere
    used = {c.strip("'\"`") for c in used}       # a class inside a JS expression keeps its quotes after split()
    names = {c for c in used if c.startswith("kame") and not c.endswith("-")} - NO_LOOK
    return names, css


def test_every_kame_class_of_the_panel_has_a_rule():
    names, css = used_and_styled(PAGES[0])
    missing = sorted(c for c in names if not re.search(r"\." + re.escape(c) + r"(?![a-z0-9-])", css))
    assert missing == []


def test_the_advanced_link_is_drawn_as_a_link():
    _names, css = used_and_styled(PAGES[0])
    rule = re.search(r"\.kame-link-btn\s*\{([^}]*)\}", css)
    assert rule and "background: transparent" in rule.group(1) and "border: 0" in rule.group(1)
