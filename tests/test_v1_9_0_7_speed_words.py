"""1.9.0.7 - the Speed words say what the decision core does, the counter counts what the walk sends beside a reply,
Faster is never "paused", and "Set time" at 0 s keeps every reply on the picked model.

The Hermes twin is ``hermes/tests/test_1_9_0_7_speed_words.py``. Found 2026-12-06 reading the panel against the core:
the Speed labels and help still promised a cap from ``hedge_budget_pct`` ("Balanced · up to 1.1x", "Faster · up to
1.3x", "at most about 10% more requests") and a Faster that races sooner and steps back for 10 minutes; nothing reads
the budget since 1.9.0.7 and one rule of the core sets when a late reply is raced, for Balanced and Faster alike. The
engine still "paused" Faster after a quota refusal (no effect, but "Faster is paused" on the page), the counter under
the buttons counted a retry of a busy model (which replaces the reply's request) as an extra request, the switching
sentence for "Set time" promised a hand-over after the user's own time, and the three timing settings did not say that
only the background job that names a chat reads them here. Retired pins: tests/RETIRED_v1_9_0_7.md (SPEED_WORDS).

Run:  python tools/run_tests_low.py a0 tests/test_v1_9_0_7_speed_words.py   (from 04_plugins/kame)
"""
from __future__ import annotations

import inspect
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from test_v1_8_2_7_speed_fallback import ID, KEYS, Refusal, clean, make_ctx, run, streaming, _first_then_rest  # noqa: F401
from test_v1_8_4_3_quiet_guard import NEXT, overloaded, scene  # noqa: F401  (fixtures are used by name)
from test_v1_9_0_1_matrix import an_assistant_message_type, go  # noqa: F401
from kame_vclock import vt  # noqa: F401
import kame_api_stub as stub
import kame_engine as K
import kame_hedging as H
import kame_settings as S

ROOT = Path(__file__).resolve().parents[1]
STATUS = stub.load_api("kame_status", K, S)
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")

#: the settings whose words speak of racing a late reply (as the Hermes twin's SPEED)
SPEED = ("hedge_mode", "hedging_disabled", "hedge_max_legs", "thought_quiet_s", "model_switch", "first_token_wait",
         "failover_after_seconds")
#: read here only by the job that names a chat (``_kame_aux_leg``); Hermes reads them nowhere
AUX_ONLY = ("hedge_quantile", "hedge_cold_s", "hedge_cold_reasoning_s")
# 1.9.1.1 (owner points 124, 125): Speed is one switch, "Save requests (one at a time)"; a stored "max" is the switch off
LABELS = {"off": "On", "adaptive": "Off", "max": "Off"}


def _texts(key):
    out = [S.SETTINGS[key][6], S.SETTINGS[key][7], S.WHEN.get(key, ""), S.DETAIL.get(key, ""),
           S.CHOICE_FOOTNOTE.get(key, "")]
    out += list(S.choice_labels_now(key).values()) + list(S.choice_help_now(key).values())
    return [text for text in out if text]


# -- the words -------------------------------------------------------------------------------------------------------

def test_the_speed_labels_promise_no_multiplier_whatever_the_old_budget_says():
    assert S.choice_labels_now("hedge_mode") == LABELS
    assert S.choice_labels_now("hedge_mode", 40) == LABELS            # nothing reads the budget since 1.9.0.7
    assert S.choice_help_now("hedge_mode", 40) == S.choice_help_now("hedge_mode")


def test_no_speed_text_promises_a_budget_a_third_key_or_a_sooner_faster():
    for key in SPEED:
        for text in _texts(key):
            for stale in ("budget", "third key", "a notch sooner", "up to 1.", "Speed allows"):
                assert stale not in text, (key, stale, text)
    choice_texts = (list(S.choice_labels_now("hedge_mode").values()) + list(S.choice_help_now("hedge_mode").values())
                    + [S.CHOICE_FOOTNOTE["hedge_mode"]])
    for text in choice_texts:
        assert "%" not in text and "10 minutes" not in text, text


def test_faster_says_it_is_balanced():
    # 1.9.1.1 (owner points 124, 125): Faster is gone from the screen; a stored "max" is the switch off, in the same
    # words as Balanced, and nothing names three modes any more
    assert S.choice_labels_now("hedge_mode")["max"] == S.choice_labels_now("hedge_mode")["adaptive"] == "Off"
    assert S.choice_help_now("hedge_mode")["max"] == S.choice_help_now("hedge_mode")["adaptive"]
    assert S.SETTINGS["hedge_mode"][6] == "Save requests (one at a time)"
    for text in (S.DETAIL["hedge_mode"], S.WHEN["hedge_mode"], S.SETTINGS["hedge_mode"][7], S.CHOICE_FOOTNOTE["hedge_mode"]):
        assert "Faster" not in text and "Balanced" not in text and "Saver" not in text, text


def test_the_three_timing_settings_say_only_the_job_that_names_a_chat_reads_them():
    for key in AUX_ONLY:
        title, sentence = S.SETTINGS[key][6], S.SETTINGS[key][7]
        assert title.startswith("Background job backup"), title
        assert "names a chat" in sentence or "naming a chat" in sentence, sentence
        assert "first words instead" in sentence, sentence      # the chat itself is timed by the core
        assert S.WHEN[key].startswith("Rarely."), S.WHEN[key]


def test_only_the_job_that_names_a_chat_reads_the_three_timing_settings():
    """What makes those words true: the tracker's threshold (the only reader of the three numbers) is called from
    ``_kame_aux_leg`` and from nowhere else in the engine."""
    source = (ROOT / "kame_engine.py").read_text(encoding="utf-8")
    aux = inspect.getsource(K._kame_aux_leg)
    for call in (".threshold(", ".p95(", ".percentile("):
        assert source.count(call) == aux.count(call), call
    assert aux.count(".threshold(") == 1


def test_the_status_api_serves_the_same_words_whatever_the_old_budget():
    H.configure(hedge_budget_pct=20.0)
    try:
        meta = {m["name"]: m for m in stub.call(STATUS.KameStatus, {"panel": True})["settings_meta"]}
    finally:
        H.configure(hedge_budget_pct=10.0)
    speed = meta["hedge_mode"]
    assert [speed["labels"][c] for c in speed["choice_order"]] == ["Off", "On"]       # 1.9.1.1: one switch
    assert speed["switch"] == ["off", "adaptive"]
    assert speed["choice_help"] == S.choice_help_now("hedge_mode")
    assert speed["choice_footnote"] == S.CHOICE_FOOTNOTE["hedge_mode"]
    assert meta["hedge_max_legs"]["when"] == "Lower to 2 to allow at most one request beside a reply."


def test_the_settings_page_has_the_new_words_and_equals_a_fresh_run():
    page = (ROOT / "webui" / "config.html").read_text(encoding="utf-8")
    # 1.9.1.1 (owner points 124, 125): one switch - checked stores "off" (save requests), unchecked "adaptive"
    assert ":checked=\"config.hedge_mode === 'off'\"" in page
    assert "config.hedge_mode = $event.target.checked ? 'off' : 'adaptive'" in page
    assert "Faster = Balanced" not in page and "Saver · 1x" not in page
    for sentence in list(S.choice_help_now("hedge_mode").values()) + [S.CHOICE_FOOTNOTE["hedge_mode"]]:
        assert sentence in page
    for stale in ("up to 1.", "Speed allows", "at most about", "goes back to Balanced"):
        assert stale not in page, stale
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "config.html"
        subprocess.run([sys.executable, "-B", str(ROOT / "tools" / "gen_config_page.py"), str(out)],
                       check=True, capture_output=True)
        # A Windows checkout may turn the committed file's line ends into CRLF: compare the text, not the ends.
        fresh = out.read_bytes().replace(b"\r\n", b"\n")
        assert fresh == (ROOT / "webui" / "config.html").read_bytes().replace(b"\r\n", b"\n")


@needs_node
def test_the_settings_tab_shows_the_new_speed_words_and_the_footnote_only_beside_a_racing_mode():
    from test_v1_8_2_9_page_store import loaded, run_store
    out = run_store(
        "await store.refresh(); const m = store.quickRow('hedge_mode');"
        "const labels = store.choicesOf(m).map(c => store.choiceLabel(m, c));"
        "const sentences = {}; for (const c of store.choicesOf(m)) { store.drafts.hedge_mode = c; sentences[c] = store.choiceSentence(m); }"
        "return { labels, sentences };", loaded())
    assert out["labels"] == ["Off", "On"]                    # 1.9.1.1: one switch, drawn as a toggle (m.switch)
    help_now = S.choice_help_now("hedge_mode")
    assert out["sentences"]["off"] == help_now["off"]
    assert out["sentences"]["adaptive"].startswith(help_now["adaptive"])
    assert out["sentences"]["adaptive"].endswith(S.CHOICE_FOOTNOTE["hedge_mode"])
    assert "max" not in out["sentences"]                    # 1.9.1.1: no longer offered; a stored one still loads


# -- the counter under the Speed buttons (the Hermes twin: hermes/tests/ui_1903.mjs C3) ------------------------------

def _line(speed):
    from test_v1_8_2_9_view_logic import run_js
    return run_js("return V.speedCostLine(data);", speed)


@needs_node
def test_the_cost_line_says_what_was_really_spent_and_claims_no_allowance():
    owners = {"mode": "adaptive", "cap_pct": 10,
              "hour": {"replies": 8, "backup": 0, "race": 1, "burst": 26, "rescue": 0, "rescue_won": 0,
                       "extra_pct": 337.5, "limited": 0, "limited_pct": 0.0},
              "since_start": {"replies": 80, "extra_pct": 1125.0, "limited": 0, "limited_pct": 0.0}}
    out = _line(owners)
    assert out == {"text": "Extra requests this hour: +337.5% (8 replies). 1 of them asked another model of your list. "
                           "Since Agent Zero started: +1125% extra requests.", "over": False}
    out = _line({"mode": "adaptive", "cap_pct": 10,
                 "hour": {"replies": 10, "backup": 3, "extra_pct": 30.0, "limited": 3, "limited_pct": 30.0},
                 "since_start": {"replies": 10, "limited_pct": 30.0}})
    assert out == {"text": "Extra requests this hour: +30% (10 replies).", "over": False}   # no budget: never orange
    out = _line({"mode": "max", "hour": {"replies": 12, "extra_pct": 25.0, "race": 3, "rescue": 2, "rescue_won": 1},
                 "since_start": {"replies": 30, "extra_pct": 20.0}})
    assert out["text"] == ("Extra requests this hour: +25% (12 replies). 3 of them asked other models of your list. "
                           "2 re-asked replies that stopped mid-thought. 1 of the re-asks answered first. "
                           "Since Agent Zero started: +20% extra requests.")
    assert _line({"mode": "adaptive", "hour": {"replies": 0}, "since_start": {"replies": 0}})["text"] == \
        "No replies this hour yet."


@needs_node
def test_the_cost_line_is_left_out_only_for_saver():
    assert _line({"mode": "off", "cap_pct": 0, "hour": {"replies": 4, "extra_pct": 0.0}}) is None   # Saver sends none
    assert _line({"mode": "max", "cap_pct": 0, "hour": {"replies": 4, "extra_pct": 25.0}}) is not None
    assert _line(None) is None


# -- Faster is never "paused" ----------------------------------------------------------------------------------------

def test_a_quota_refusal_no_longer_pauses_faster(monkeypatch):
    """The inverse of the retired 1.8.2.9 pin: the same refusal on the main request, and nothing is paused."""
    K.set_hedge_mode("max")
    broke = lambda: Refusal("Error code: 402", 402, {"error": {"message": "insufficient balance"}})  # noqa: E731
    ctx, _ = make_ctx(streaming({}, fail={KEYS[0]: broke}))
    monkeypatch.setattr(K, "_get_best_key", _first_then_rest(KEYS[0]))
    result = run(ctx)
    assert result[0].startswith("answer from")
    assert H.HEDGE_TRACKER.faster_paused_for(ID) == 0.0
    assert K.speed_report()["paused_until"] == {}


# -- "Set time" at 0 s -----------------------------------------------------------------------------------------------

def _switch(mode, seconds=None):
    """As the activation applies a saved config: the time first, then the choice (``kame_activation``)."""
    if seconds is not None:
        K.set_failover_after(seconds)
    K.set_model_switch(mode)


@pytest.mark.parametrize("mode,seconds,on", [
    ("auto", None, True), ("never", None, False), ("timed", 0, False), ("timed", 30, True), ("auto", 0, True),
])
def test_switching_is_off_for_never_and_for_a_set_time_of_zero(mode, seconds, on):
    _switch(mode, seconds)
    assert K._kame_switch_on() is on


def test_ignore_my_fallback_list_turns_switching_off():
    K.set_no_model_fallback(True)
    try:
        assert K._kame_switch_on() is False
    finally:
        K.set_no_model_fallback(False)


def test_the_switching_sentence_says_a_set_time_works_as_automatic_and_zero_is_off():
    K.set_fallback_models(NEXT)
    _switch("timed", 60)
    why = K.status_view()["fallback"]["why"]
    assert why.startswith("Switching: automatic - when your provider is busy, Agent Zero answers with the next model "
                          "below at once; the same when your model is out of today's quota or every key is resting")
    assert why.endswith("is always tried first."), why        # 1.9.1.6 (owner point 281): no "set time" on screen
    _switch("timed", 0)
    view = K.status_view()["fallback"]
    assert (view["state"], view["why"]) == ("off_by_zero", "Fallback: off - turn it on with the switch of your list.")
    _switch("auto")
    assert "set time" not in K.status_view()["fallback"]["why"]


SILENT = [("sleep", 500)]


@pytest.mark.parametrize("seconds,winner,next_started", [
    (0, "home1", 0),            # 0 means never hand over: the late reply gets its backup on the picked model
    (30, NEXT, 1),              # any other number works as Automatic: the next model races the late reply
])
def test_a_set_time_of_zero_keeps_the_reply_on_the_picked_model(scene, seconds, winner, next_started):
    _switch("timed", seconds)
    scene.scripts[NEXT] = [("say", "next answers")]
    out, result, took, _ctx, _asked = go(scene, [SILENT, [("say", "second key")]], limit=60.0)
    assert out == "ok" and result is scene.objs[winner], (out, took, scene.starts)
    assert len(scene.started(NEXT)) == next_started, scene.starts


# -- what the counter counts -----------------------------------------------------------------------------------------

def _since_start():
    return H.SPEED_LEDGER.view()["since_start"]


@pytest.mark.parametrize("listed,winner,column", [
    (True, NEXT, "race"),         # another model races the late reply
    (False, "home1", "backup"),   # no list: another key of the same model backs the late reply up
], ids=["another model races the late reply", "the same model backs it up"])
def test_the_counter_counts_each_request_sent_beside_a_reply(scene, listed, winner, column):
    if not listed:
        K.set_fallback_models("")
    scene.scripts[NEXT] = [("say", "next answers")]
    out, result, took, _ctx, _asked = go(scene, [SILENT, [("say", "second key")]], limit=60.0)
    assert out == "ok" and result is scene.objs[winner], (out, took, scene.starts)
    counts = _since_start()
    assert counts["replies"] == 1 and counts[column] == 1 and counts["extra_pct"] == 100.0, counts


def test_a_reply_that_needed_nothing_beside_it_counts_no_extra_request(scene):
    out, result, *_rest = go(scene, [[("say", "fast")]])
    assert out == "ok" and result is scene.objs["home0"] and scene.homes == 1
    counts = _since_start()
    assert counts["replies"] == 1 and counts["extra_pct"] == 0.0, counts


def test_a_retry_of_a_busy_model_with_nothing_else_to_ask_is_not_an_extra_request(scene):
    """One key, no list, the model says 503: it is asked again on its retry schedule. That request replaces the
    reply's own (nothing else is open), so the counter says +0%; 1.9.0.7 as built counted it as a backup."""
    K.set_fallback_models("")
    out, result, took, _ctx, asked = go(scene, [[("fail", overloaded)], [("say", "again")]], keys=KEYS[:1],
                                        limit=120.0)
    assert out == "ok" and result is scene.objs["home1"] and asked == [KEYS[0], KEYS[0]], (out, took, scene.starts)
    counts = _since_start()
    assert counts["replies"] == 1 and counts["backup"] == 0 and counts["race"] == 0 and counts["extra_pct"] == 0.0, \
        counts
