"""1.9.0.7 A6 (issue #2 and plan H11): the page's tooltips stay up, and the page says what holds a waiting reply.

Issue #2: a tooltip of the settings tab vanished within a second. The page re-read the status every second and
replaced its whole ``data`` each time, so the rows under the pointer were drawn again. Now a reading equal to the
last one (but for its own clock) keeps the same ``data`` object, the timer's reading is held while the pointer rests
on a tooltip of the settings tab, and the rows whose text changes by itself (the moves, the background lines, the key
rows) are keyed by what they are, not by their position or their changing words.

H11: when no model can be asked, the page names what holds the reply in the shared words of
``tests/fixtures/blocking_words_1907.json`` (byte-identical in both ports) and whether Clear pool can help. Clear pool
clears KAME's own memory (key rests, busy states), never the identical-payload lock or the day's quota.

The store runs in node (``tests/js/hooks.mjs`` stands in for Agent Zero); the engine on a virtual clock. No browser,
no network.
"""
from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

import pytest

from test_v1_8_2_7_speed_fallback import KEYS, clean, make_ctx  # noqa: F401  (fixture used by name)
from test_v1_8_2_9_page_store import NODE, STATUS_PATH, loaded, run_store  # noqa: F401
from test_v1_9_0_7_decide_wiring import HOME, identical, vt, world  # noqa: F401  (fixtures are used by name)
import kame_decide as D
import kame_engine as K

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "blocking_words_1907.json").read_text(encoding="utf-8"))
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")

FRESH = ("const base = globalThis.__responses['" + STATUS_PATH + "'];\n"
         "globalThis.__responses['" + STATUS_PATH + "'] = () => JSON.parse(JSON.stringify(base));\n")


# -- issue #2: the page is not drawn again for nothing ------------------------------------------------------------

@needs_node
def test_an_unchanged_reading_keeps_the_same_data_object():
    out = run_store(FRESH + (
        "await store.refresh(); const first = store.data;\n"
        "base.view.generated_at = (base.view.generated_at || 0) + 1;\n"     # only the reading's own clock moved
        "await store.refresh(true); const same = store.data === first;\n"
        "base.view.totals = { ...(base.view.totals || {}), ready: 999 };\n"
        "await store.refresh(true); const changed = store.data !== first;\n"
        "return { same, changed };"), loaded())
    assert out == {"same": True, "changed": True}


@needs_node
def test_a_tooltip_under_the_pointer_holds_the_timers_reading_on_the_settings_tab():
    out = run_store(FRESH + (
        "await store.refresh(); const first = store.data; store.tab = 'settings';\n"
        "const tip = { closest: (sel) => sel === '[title]' ? tip : null };\n"
        "store.pointerOver({ target: tip });\n"
        "base.view.totals = { ...(base.view.totals || {}), ready: 999 };\n"
        "await store.refresh(true); const held = store.data === first;\n"
        "await store.refresh(); const button = store.data !== first;\n"       # the Refresh button still reads
        "store.pointerOut({ relatedTarget: null }); base.view.totals.ready = 998;\n"
        "await store.refresh(true); const freed = store.data.view.totals.ready === 998;\n"
        "return { held, button, freed, hold: store.hoverHold };"), loaded())
    assert out == {"held": True, "button": True, "freed": True, "hold": False}


@needs_node
@pytest.mark.parametrize("tab", ["overview", "fallback", "events", "background"])
def test_a_tooltip_holds_the_reading_and_the_countdown_clock_on_every_tab(tab):
    """Issue #2 on master: tooltips on the parts the page draws again (model rings, key rows, events, background jobs)
    still vanished; the hold was the settings tab's only. Every tab now holds the timer's reading and the clock that
    moves the countdowns while the pointer rests on a tooltip."""
    out = run_store(FRESH + (
        f"await store.refresh(); const first = store.data; store.tab = '{tab}';\n"
        "const tip = { closest: (sel) => sel === '[title]' ? tip : null };\n"
        "store.pointerOver({ target: tip });\n"
        "base.view.totals = { ...(base.view.totals || {}), ready: 999 };\n"
        "await store.refresh(true); const held = store.data === first;\n"
        "return { held, hold: store.hoverHold };"), loaded())
    assert out == {"held": True, "hold": True}
    html = (ROOT / "webui" / "kame-panel.html").read_text(encoding="utf-8")
    assert re.search(r"x-show=\"\$store\.kamePanel\.tab === '" + tab + r"'\"\s+@mouseover=", html), tab
    js = (ROOT / "webui" / "kame-panel-store.js").read_text(encoding="utf-8")
    assert "if (!this.hoverHold) this.now = Date.now();" in js


def test_rows_with_changing_words_are_keyed_by_what_they_are():
    html = (ROOT / "webui" / "kame-panel.html").read_text(encoding="utf-8")
    assert 'x-for="mv in $store.kamePanel.moves" :key="mv.id"' in html
    assert 'x-for="line in $store.kamePanel.backgroundLines" :key="line"' in html
    assert ':key="row.fingerprint + row.code"' in html and "row.code + row.words" not in html
    # no row with a tooltip is keyed by its place in the list
    for match in re.finditer(r'<template x-for="\(([^,]+), i\) in [^"]+" :key="i">(.*?)</template>', html, re.S):
        assert "title" not in match.group(2), match.group(0)[:120]


@needs_node
def test_row_keys_are_the_same_across_two_readings():
    out = run_store(FRESH + (
        "await store.refresh(); const a = store.moves.map(m => m.id); const ka = store.keyGroups.flatMap(g => g.rows.map(r => r.fingerprint + r.code));\n"
        "store.now += 7000; base.view.generated_at = (base.view.generated_at || 0) + 7;\n"
        "await store.refresh(true); const b = store.moves.map(m => m.id); const kb = store.keyGroups.flatMap(g => g.rows.map(r => r.fingerprint + r.code));\n"
        "return { a, b, ka, kb };"), loaded())
    assert out["a"] == out["b"] and out["ka"] == out["kb"]
    assert len(set(out["a"])) == len(out["a"]), "every move has its own key"


# -- H11: what holds the reply -------------------------------------------------------------------------------------

@needs_node
def test_the_page_has_the_shared_blocking_words():
    out = run_store(
        'const v = await import("/plugins/api_rotation_by_kame/webui/kame-view.js");\n'
        "const rows = " + json.dumps(FIXTURE["blocking"]) + ";\n"
        "return rows.map(r => ({ kind: r.kind, template: v.BLOCKING_WORDS[r.kind], text: v.blockingText(r.kind, r.fields) }));",
        {})
    for row, got in zip(FIXTURE["blocking"], out):
        # the product as Agent Zero's screens name it (1.9.0.3 C4): the only difference from the shared words
        assert got["template"] == row["template"].replace("KAME", "API Rotation"), row["kind"]
        assert got["text"] == row["text"].replace("KAME", "API Rotation"), row["kind"]
    assert {r["kind"] for r in FIXTURE["blocking"]} == set(D.BLOCKING_KINDS)


@needs_node
def test_the_blocking_line_from_a_reading():
    out = run_store(
        'const v = await import("/plugins/api_rotation_by_kame/webui/kame-view.js");\n'
        "const now = 1800000000000;\n"
        "return [v.blockingLine({ kind: 'lock', until: 1800000035, clear_pool_helps: false, n: 3, m: 3, model: 'gemini-3.6-flash' }, now),\n"
        "        v.blockingLine({ kind: 'rests', until: 1800000020, clear_pool_helps: true, n: 3, m: 8, model: 'gemini-3.6-flash' }, now),\n"
        "        v.blockingLine(null, now)];", {})
    lock, rests, none = out
    assert lock["text"].startswith("Google is refusing repeated copies") and "asks again in 35 s." in lock["text"]
    assert lock["clearPoolHelps"] is False
    assert rests["text"].startswith("3 keys are resting") and "back in 20 s" in rests["text"] and rests["clearPoolHelps"]
    assert none is None


def test_a_reply_held_by_the_lock_says_so_and_clear_pool_keeps_the_lock_and_the_day(world):
    """The chat's reply waits on Google's identical-payload lock: the page reads kind ``lock``, Clear pool cannot help;
    Clear pool then clears KAME's own memory and leaves the lock and a spent day where they were."""
    world.plan["home"] = lambda key, n: (identical, 0.1) if n == 1 else ("answer", 0.5)
    ctx, _lines = make_ctx(world.home)
    ctx["identity"] = HOME
    ctx["flight"] = {"job": "chat", "identity": HOME, "started": 0.0, "refusals": 0, "last": "", "fallback": False}
    K._get_identity_state(HOME, KEYS)
    seen = []

    async def watch():
        while True:
            await asyncio.sleep(5.0)
            seen.append(dict(ctx["flight"].get("blocking") or {}))

    async def run():
        watcher = asyncio.ensure_future(watch())
        try:
            return await K._kame_carousel(None, ctx)
        finally:
            watcher.cancel()

    result = world.vt.run(run(), limit=600.0)
    assert result[0] == "answer from home"
    held = [b for b in seen if b]
    assert held and held[0]["kind"] == D.B_LOCK and held[0]["clear_pool_helps"] is False, seen
    assert not ctx["flight"].get("blocking"), "nothing holds a reply that answered"

    ledger = K._kame_ledger_get()
    conv = "c" * 16
    now = K.time.monotonic()
    ledger.refused(D.Refusal(D.IDENTICAL_LOCK, HOME, "k1", at=now), conv, K._KAME_GOOGLE_HOST)
    ledger.refused(D.Refusal(D.DAY_SPENT, HOME, "k2", at=now), conv, K._KAME_GOOGLE_HOST)
    ledger.refused(D.Refusal(D.MINUTE_SPENT, HOME, "k3", at=now, retry_after_s=30.0), conv, K._KAME_GOOGLE_HOST)
    bucket = ledger.bucket_of(HOME)
    assert ledger.rest_until("k3", bucket) > now
    K.reset_pool()
    assert ledger.lock_until(K._KAME_GOOGLE_HOST, conv, now) > now, "the lock is the provider's: kept"
    assert ledger.spent("k2", bucket), "the day is the provider's: kept"
    assert ledger.rest_until("k3", bucket) <= now, "KAME's own rest: cleared"
