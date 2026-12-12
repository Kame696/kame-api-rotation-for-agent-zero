"""1.9.0.9 (decisions/0009, help and the star): the guide says one key per Google project and the lists per role, the
common questions from the issues are the same in both ports, and a small star link sits in KAME's own panel header
(never on Agent Zero's own screens: the chip in the chat's model strip does not carry it).
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PANEL = (ROOT / "webui" / "kame-panel.html").read_text(encoding="utf-8")
CHIP = (ROOT / "extensions" / "webui" / "model-context-strip-end" / "kame-rotation.html").read_text(encoding="utf-8")
HERMES_JS = ROOT.parent.parent / "hermes" / "hermes-kame-api-rotation" / "desktop" / "plugin.js"
STAR = "Like it? Star it on GitHub"


def test_the_guide_says_one_key_per_project_and_the_lists_per_role():
    guide = PANEL[PANEL.index("<!-- ===== How to install or configure (1.9.0.6) ===== -->"):PANEL.index("<!-- ===== Overview ===== -->")]
    assert "own Google Cloud project" in guide and "share one quota" in guide
    assert "Each role has its own list" in guide and "Embedding rotates its own keys only" in guide


def test_the_star_is_in_the_panel_header_only():
    head = PANEL[PANEL.index('<div class="kame-head">'):PANEL.index('<div class="kame-tabs">')]
    assert STAR in head and 'href="https://github.com/Kame696/kame-api-rotation-for-agent-zero"' in head
    assert 'rel="noopener noreferrer"' in head
    assert STAR not in CHIP, "the chip lives on Agent Zero's own screen"


@pytest.mark.skipif(not HERMES_JS.exists(), reason="the Hermes port is not beside this one")
def test_the_common_questions_are_the_same_in_both_ports():
    mine = [html.unescape(q) for q in re.findall(r"<dt>(.*?)</dt>", PANEL)]
    source = HERMES_JS.read_text(encoding="utf-8")
    block = source[source.index("const GUIDE_QUESTIONS = ["):]
    block = block[:block.index("\n]\n")]
    theirs = re.findall(r"\[\s*'((?:[^'\\]|\\.)*)'", block)
    assert len(mine) == 5 and mine == theirs
    assert STAR in source
