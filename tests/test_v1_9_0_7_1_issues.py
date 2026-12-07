"""1.9.0.7.1: Agent Zero issues #1 and #2 as their reporter found them on 1.9.0.7 (2026-12-06).

Issue #1. His chat runs a Gemini preset (Qwen 3.8 Flash-Next in his words); Agent Zero's Settings name his local
model. The page's list said "main" and "next reply: qwen3.8-27b": its first row was the last model that answered in
any chat, else the Settings model, and the page never said which chat it was open on. Agent Zero v2.16 builds a chat's
model with ``get_chat_model_config(agent)`` (its own preset included); the rows now follow the walk of THAT chat:
its own model, then the main model when the walk would go there (1.8.3.1 D1; never a local one, 1.9.0.6), then the
list. With no chat named, or a host without that resolver, nothing changes.

Issue #2. Tooltips vanished on the chip and on the model rings: the pages move a clock every second, ``x-html``
rewrote the ring under the pointer every time (Chromium: 14 replacements in 5 s on the chip; the published page's
ring: 10 element removals in 5 s under a resting pointer) and countdown titles changed every second. The pages now
write a ring only when it changes and hold a title while the pointer is on it (``steadyHtml``/``steadyTitle``).

No Agent Zero installation, no network.
"""
from __future__ import annotations

import re
import sys
import time
import types
from pathlib import Path

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixture used by name)
from test_v1_8_3_1_any_model import FakeAgent, Resolver, install
from test_v1_8_2_9_view_logic import NODE, run_js
import kame_engine as K

ROOT = Path(__file__).resolve().parents[1]
CHAT = "chat-7"
FLASH = {"provider": "openrouter", "name": "qwen/qwen3.8-flash-next", "api_base": ""}
LOCAL = {"provider": "openai", "name": "qwen3.8-27b", "api_base": "http://192.168.1.20:8080/v1"}
CLOUD_MAIN = {"provider": "deepseek", "name": "deepseek-v4-pro", "api_base": ""}
LIST = "gemini/gemini-3.1-flash-lite, gemini/gemini-3-flash-preview"


def ident(slot):
    return f"{slot['provider']}:{slot['name']}".lower()


@pytest.fixture
def his_chat(monkeypatch):
    """Agent Zero with one chat open (``chat-7``) on the Flash-Next preset, the Settings model local."""
    r = Resolver()
    r.main, r.effective = dict(LOCAL), dict(FLASH)
    install(monkeypatch, r)
    agent = FakeAgent()
    chats = {CHAT: types.SimpleNamespace(id=CHAT, agent0=agent)}
    mod = types.ModuleType("agent")
    mod.AgentContext = types.SimpleNamespace(get=lambda cid: chats.get(cid))
    monkeypatch.setitem(sys.modules, "agent", mod)
    token = K._KAME_CURRENT_AGENT.set(agent)
    monkeypatch.setitem(K._KAME_PRIMARY, "identity", ident(LOCAL))     # what the page fell back to before
    K.set_fallback_models(LIST)
    yield r
    K._KAME_CURRENT_AGENT.reset(token)
    K.set_fallback_models("")


def rows(context_id=CHAT):
    return K.status_view(context_id)["fallback"]["entries"]


# -- issue #1 ------------------------------------------------------------------------------------------------

def test_his_chat_on_a_preset_lists_its_own_model_first_and_never_the_local_settings_model(his_chat):
    entries = rows()
    first = entries[0]
    assert first["role"] == "primary" and K._kame_names_match(first["identity"], ident(FLASH))
    assert first["main_chat"] is True and first["local"] is False
    assert [e["role"] for e in entries] == ["primary", "fallback", "fallback"]
    assert not any("27b" in e["identity"] for e in entries), [e["identity"] for e in entries]


def test_the_rows_are_the_walk_of_that_chat(his_chat):
    """With a cloud main model, the chat's walk goes to it after its own model (the owner's 1.8.3.1 order)."""
    his_chat.main = dict(CLOUD_MAIN)
    entries = rows()
    ladder = K._kame_ladder({"call_type": "Chat", "main_chat": True, "identity": ident(FLASH)})
    assert [e["role"] for e in entries] == ["primary", "main", "fallback", "fallback"]
    assert len(entries) == len(ladder)
    assert all(K._kame_names_match(e["identity"], step) for e, step in zip(entries, ladder)), (entries, ladder)


def test_a_main_model_written_in_the_list_is_listed_once(his_chat):
    his_chat.main = {"provider": "gemini", "name": "gemini-3-flash-preview", "api_base": ""}
    entries = rows()
    assert [e["role"] for e in entries] == ["primary", "main", "fallback"]
    assert sum(K._kame_names_match(e["identity"], "gemini:gemini-3-flash-preview") for e in entries) == 1


def test_the_settings_model_chat_reads_as_before(his_chat):
    his_chat.effective = None                     # the chat runs the Settings model
    his_chat.main = dict(CLOUD_MAIN)
    entries = rows()
    assert [e["role"] for e in entries] == ["primary", "fallback", "fallback"]
    assert K._kame_names_match(entries[0]["identity"], ident(CLOUD_MAIN))


def test_no_chat_named_and_an_older_host_keep_the_old_first_row(his_chat, monkeypatch):
    assert K._kame_names_match(rows(None)[0]["identity"], ident(LOCAL))
    assert K._kame_names_match(rows("gone")[0]["identity"], ident(LOCAL))
    monkeypatch.delattr(sys.modules["plugins._model_config.helpers.model_config"], "get_chat_model_config")
    assert K._kame_names_match(rows()[0]["identity"], ident(LOCAL))


def test_the_walks_main_model_is_unchanged(his_chat):
    """The fix is the page's: the walk's main model is still the Settings scope's (1.8.3.1 D1)."""
    assert K._kame_main_model_entry(FakeAgent())["identity"] == ident(LOCAL)


def test_the_page_says_which_chat_it_is_open_on():
    store = (ROOT / "webui" / "kame-panel-store.js").read_text(encoding="utf-8")
    assert re.search(r"callJsonApi\(STATUS, context \? \{ panel: true, context_id: context \}", store)


# -- issue #2 ------------------------------------------------------------------------------------------------

PAGES = [ROOT / "webui" / "kame-panel.html", ROOT / "extensions" / "webui" / "model-context-strip-end" / "kame-rotation.html"]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_no_tooltip_or_ring_is_written_by_a_binding_that_rewrites_every_second(page):
    text = page.read_text(encoding="utf-8")
    assert ":title=" not in text and "x-bind:title" not in text
    assert "x-html=" not in text


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_a_title_holds_while_the_pointer_rests_and_a_ring_is_written_once():
    out = run_js(
        "const el = { hov: false, attrs: {}, writes: 0, leave: null,"
        "  matches(s) { return s === ':hover' && this.hov; },"
        "  hasAttribute(n) { return n in this.attrs; }, getAttribute(n) { return n in this.attrs ? this.attrs[n] : null; },"
        "  setAttribute(n, v) { this.attrs[n] = String(v); }, removeAttribute(n) { delete this.attrs[n]; },"
        "  addEventListener(t, f) { if (t === 'mouseleave') this.leave = f; },"
        "  set innerHTML(v) { this.writes += 1; this._h = v; }, get innerHTML() { return this._h; } };"
        "V.steadyTitle(el, 'back in 41 s'); const first = el.getAttribute('title');"
        "el.hov = true; V.steadyTitle(el, 'back in 40 s'); const held = el.getAttribute('title');"
        "el.hov = false; el.leave(); const after = el.getAttribute('title');"
        "V.steadyTitle(el, ''); const gone = el.getAttribute('title');"
        "V.steadyHtml(el, '<svg/>'); V.steadyHtml(el, '<svg/>'); V.steadyHtml(el, '<svg/>');"
        "const once = el.writes; V.steadyHtml(el, '<svg x/>');"
        "return { first, held, after, gone, once, twice: el.writes };", {})
    assert out["first"] == "back in 41 s"
    assert out["held"] == "back in 41 s", "the shown title stays while the pointer rests on it"
    assert out["after"] == "back in 40 s", "the new title is set when the pointer leaves"
    assert out["gone"] is None
    assert out["once"] == 1 and out["twice"] == 2, "the same markup is written once; a change is written"


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_agent_zeros_own_tooltips_are_not_redrawn_every_second():
    # Agent Zero v2.16 (webui/components/tooltips/tooltip-store.js) moves every `title` into `data-bs-original-title`
    # and shows a Bootstrap tooltip; each later `title` write, even of the same text, calls setContent, which redraws
    # the shown tooltip. Measured in the owner's Agent Zero v2.16 on 1.9.0.7.1: the chip's title was written 12 times in
    # 5 s while hovered and its tooltip sat at opacity 0. This element does what that store does.
    out = run_js(
        "const el = { hov: false, attrs: {}, redraws: 0, disposed: 0, leave: null,"
        "  matches(s) { return s === ':hover' && this.hov; },"
        "  hasAttribute(n) { return n in this.attrs; }, getAttribute(n) { return n in this.attrs ? this.attrs[n] : null; },"
        "  removeAttribute(n) { delete this.attrs[n]; },"
        "  setAttribute(n, v) { v = String(v); if (n !== 'title') { this.attrs[n] = v; return; }"
        "    if (v === '') { this.attrs.title = ''; if ('data-bs-original-title' in this.attrs) this.disposed += 1;"
        "      delete this.attrs['data-bs-original-title']; return; }"
        "    if ('data-bs-original-title' in this.attrs) this.redraws += 1;"
        "    this.attrs['data-bs-original-title'] = v; delete this.attrs.title; },"
        "  addEventListener(t, f) { if (t === 'mouseleave') this.leave = f; } };"
        "for (let i = 0; i < 5; i++) V.steadyTitle(el, 'gemini-3.6-flash answered');"
        "const sameText = el.redraws;"
        "el.hov = true; V.steadyTitle(el, 'back in 40 s'); V.steadyTitle(el, 'back in 39 s');"
        "const whileHovered = el.redraws; const shown = el.getAttribute('data-bs-original-title');"
        "el.hov = false; el.leave(); const afterLeave = el.getAttribute('data-bs-original-title');"
        "V.steadyTitle(el, ''); const disposed = el.disposed;"
        "V.steadyTitle(el, ''); V.steadyTitle(el, '');"
        "return { sameText, whileHovered, shown, afterLeave, disposed, disposedOnce: el.disposed };", {})
    assert out["sameText"] == 0, "the same text is never written again"
    assert out["whileHovered"] == 0 and out["shown"] == "gemini-3.6-flash answered", "the shown tooltip is left alone"
    assert out["afterLeave"] == "back in 39 s", "the newest text is set when the pointer leaves"
    assert out["disposed"] == 1 and out["disposedOnce"] == 1, "an empty text removes Agent Zero's tooltip once"
