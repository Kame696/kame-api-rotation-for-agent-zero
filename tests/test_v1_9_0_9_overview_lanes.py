"""1.9.0.9 (decisions/0009, owner point 84): the overview makes plain at a glance which model is being called (a
thick halo that pulses) and which answered just now (a still halo with a glow, "answered just now", 20 s); its Lanes
card shows one row per role with the same marks.
"""
from __future__ import annotations

import json
from pathlib import Path

from test_v1_8_4_0_panel import pool, pure  # noqa: F401
from test_v1_8_2_9_page_store import fresh  # noqa: F401
from test_v1_8_2_7_speed_fallback import clean  # noqa: F401

PANEL = (Path(__file__).resolve().parents[1] / "webui" / "kame-panel.html").read_text(encoding="utf-8")
NOW_S = 1_800_000_000
MODEL = {"identity": "google:gemini-3.6-flash", "label": "gemini-3.6-flash"}


def _view(**extra):
    base = {"pools": [pool("google:gemini-3.6-flash", "r")], "replies": []}
    base.update(extra)
    return base


def _ring(view, now_s=NOW_S):
    model = dict(MODEL, pool=view["pools"][0])
    return pure(f"return v.ringSvg({json.dumps(model)}, {json.dumps(view)}, {now_s * 1000});")


def test_calling_now_pulses():
    svg = _ring(_view(activity={"kind": "calling", "identity": "google:gemini-3.6-flash"}))
    assert "<animate" in svg and 'stroke-width="3"' in svg


def test_answered_just_now_is_marked_for_twenty_seconds_only():
    reply = {"at": NOW_S - 5, "model": "gemini-3.6-flash", "for": "", "total_s": 2.0}
    fresh_svg = _ring(_view(replies=[reply]))
    assert 'stroke-width="6"' in fresh_svg and "<animate" not in fresh_svg
    old_svg = _ring(_view(replies=[dict(reply, at=NOW_S - 25)]))
    assert 'stroke-width="6"' not in old_svg


def test_another_models_reply_does_not_mark_this_ring():
    reply = {"at": NOW_S - 5, "model": "gemini-3.5-flash", "for": "", "total_s": 2.0}
    assert pure(f"return v.justAnswered({json.dumps(MODEL)}, {json.dumps(_view(replies=[reply]))}, {NOW_S * 1000});") is False


def test_the_lanes_card_is_in_the_overview():
    overview = PANEL.split('<div class="kame-card-title">Your models</div>', 1)[1].split("<!-- the open model's keys -->", 1)[0]
    assert "$store.kamePanel.laneCards" in overview
    assert "kame-lane-now" in overview and "kame-lane-answered" in overview


def _status(**lanes):
    """The status report as `kame_status` really returns it (from the engine), its view given these lanes."""
    from test_v1_8_2_9_page_store import STATUS, stub
    stub.reset()
    out = stub.call(STATUS.KameStatus, {})
    assert "lanes" in out["view"] and "lanes" not in out, "the report carries lanes inside its view"
    out["view"]["lanes"].update(lanes)
    out["view"]["activity"] = {"kind": "calling", "identity": "google:gemini-3.8-flash"}
    out["view"]["fallback"] = {"entries": [{"identity": "google:gemini-4-hydrogen", "role": "primary"}]}
    out["view"]["replies"] = []
    return out


LANES = {"main": [{"identity": "google:gemini-3.8-flash"}], "utility": [{"identity": "google:gemini-3.5-flash-lite"}],
         "utility_model": "google:gemini-3.6-flash-lite", "utility_fallback": False,
         "embedding_model": "ollama:nomic-embed"}


def test_the_lanes_card_marks_the_model_called_now_and_the_utility_switch():
    from test_v1_8_2_9_page_store import run_store
    data = _status(**LANES)
    out = run_store(f"store.data = {json.dumps(data)}; store.now = {NOW_S * 1000}; return store.laneCards;", {})
    assert [lane["id"] for lane in out] == ["main", "utility"], "a local embedding model has no keys to rotate"
    main, utility = out
    assert [m["name"] for m in main["models"]] == ["gemini-4-hydrogen", "gemini-3.8-flash"]
    assert [m["now"] for m in main["models"]] == [False, True] and main["on"] is True
    assert utility["on"] is False and utility["models"][0]["name"] == "gemini-3.6-flash-lite"


def test_the_chip_menu_reads_the_lanes_of_the_real_report():
    """Before this test both stores read `data.lanes`, which the report never has: the menu was always empty."""
    import subprocess
    from test_v1_8_2_9_page_store import NODE, REGISTER
    data = _status(**LANES)
    # 1.9.0.9 (owner points 94, 100; mockup mini.png): the menu shows one lane at a time, numbered from 0, with the
    # lane's counts and its fallback switch
    program = ('const { store } = await import("/plugins/api_rotation_by_kame/webui/kame-rotation-store.js");\n'
               f"store.data = {json.dumps(data)}; store.now = {NOW_S * 1000};\n"
               "const main = store.menu; store.menuLane = 'utility'; const utility = store.menu;\n"
               "process.stdout.write(JSON.stringify({ main, utility })); process.exit(0);")
    done = subprocess.run([NODE, "--import", REGISTER, "--input-type=module", "-e", program],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    main, utility = out["main"], out["utility"]
    assert main["hasLanes"] and main["lane"] == "main" and utility["lane"] == "utility"
    assert [r["index"] for r in main["rows"]] == list(range(len(main["rows"])))
    assert "gemini-3.8-flash" in [r["name"] for r in main["rows"]], main["rows"]
    assert main["mainCount"] == len(main["rows"]) and utility["utilityCount"] == len(utility["rows"])
    # the utility lane is its own model then its own list; its switch is off in this report
    assert [r["name"] for r in utility["rows"]] == ["gemini-3.6-flash-lite", "gemini-3.5-flash-lite"], utility["rows"]
    assert main["fallbackOn"] is True and utility["fallbackOn"] is False
    assert main["button"] == "Open Fallback models"


def test_every_event_the_engine_writes_has_words_on_the_events_tab():
    """The overview audit (decisions/0009, owner point 85): each kind `_kame_event` is called with has a label."""
    import re
    from test_v1_8_2_9_page_store import run_store
    engine = (Path(__file__).resolve().parents[1] / "kame_engine.py").read_text(encoding="utf-8")
    kinds = sorted(set(re.findall(r'_kame_event\(\s*"([a-z_]+)"', engine)) | {"invalid_key", "denied_model"})
    out = run_store(f"return {json.dumps(kinds)}.map((kind) => [kind, store.eventLabel({{kind}}).word]);", {})
    raw = [kind for kind, word in out if word == kind]
    assert not raw, f"listed under their raw names: {raw}"
    assert dict(out)["failure"] == "Next key"


def test_the_fallback_switch_line_says_the_state_it_is_in():
    """Seen in the rendered Fallback tab (2026-12-07): a fixed "Fallback off: ..." line stood beside a switch that was
    on, so the model read as pinned. The line follows the switch."""
    # 1.9.0.9 (owner points 94, 100): the switch sits on the list's title row and the sentence under it follows it
    assert 'role="switch" :aria-checked="$store.kamePanel.laneFallbackOn' in PANEL
    assert 'x-text="$store.kamePanel.laneNote"' in PANEL
    store = (Path(__file__).resolve().parents[1] / "webui" / "kame-panel-store.js").read_text(encoding="utf-8")
    note = store[store.index("get laneNote() {"):]
    note = note[:note.index("\n  },")]
    assert "if (!this.laneFallbackOn) return \"Fallback is off for this list: model 0 never moves" in note


def test_row_zero_is_the_lanes_own_model_and_saves_through_agent_zeros_model_settings():
    """Owner point 90 (2026-12-07): the main model is row 0 of its list (the utility model of the utility list), and
    it is changed there, kept in step with Agent Zero's own model settings: the same two calls its settings page makes,
    every other field sent back as Agent Zero gave it."""
    assert '<span class="kame-fb-n kame-fb-n0">0</span>' in PANEL
    assert "$store.kamePanel.saveHead()" in PANEL and "$store.kamePanel.cancelHead()" in PANEL
    webui = Path(__file__).resolve().parents[1] / "webui"
    store = (webui / "kame-panel-store.js").read_text(encoding="utf-8")
    # 1.9.1.6: the two calls moved to kame-view.js, one way for the page's row 0 and for a fallback preset
    view = (webui / "kame-view.js").read_text(encoding="utf-8")
    assert "setMainModel(callJsonApi, { provider, name }, slot)" in store
    assert 'const MODEL_CONFIG = "/plugins/_model_config"' in view
    assert "/model_config_get`" in view and "/model_config_set`, { config }" in view
    assert "config[slot] = { ...old, " in view
    assert 'this.editLane === "utility" ? "utility_model" : "chat_model"' in store


def test_the_reply_notice_is_off_unless_chosen():
    """Owner point 89 (2026-12-07): Agent Zero shows progress in its own bar, so a line naming the model after each
    reply is off by default; the chip's menu lists the last replies. Every place that supplies the default agrees,
    including a saved config that lacks the key."""
    import re
    root = Path(__file__).resolve().parents[1]
    assert re.search(r"^reply_notice: never\b", (root / "default_config.yaml").read_text(encoding="utf-8"), re.M)
    assert re.search(r'^_KAME_REPLY_NOTICE = "never"', (root / "kame_engine.py").read_text(encoding="utf-8"), re.M)
    assert 'cfg.get("reply_notice", "never")' in (root / "kame_activation.py").read_text(encoding="utf-8")
    assert "config.reply_notice = 'never'" in (root / "webui" / "config.html").read_text(encoding="utf-8")


def test_row_zero_saves_only_its_own_model_and_keeps_everything_else():
    """The real store, Agent Zero faked: row 0 starts on the chat's model; an edit leaves the list alone, and "Save
    model" sends Agent Zero's whole model settings back with only that slot's provider and name changed."""
    from test_v1_8_2_9_page_store import STATUS_PATH, loaded, run_store
    responses = loaded()
    responses["/plugins/_model_config/model_config_get"] = {"config": {
        "chat_model": {"provider": "google", "name": "gemini-4-hydrogen", "ctx_length": 100000, "kwargs": {"t": 1}},
        "utility_model": {"provider": "google", "name": "gemini-3.5-flash-lite"},
        "embedding_model": {"provider": "huggingface", "name": "e5"}}}
    responses["/plugins/_model_config/model_config_set"] = {"ok": True, "preset_name": "Default"}
    out = run_store(
        "await store.refresh(); const before = store.headRow && (store.headRow.provider + ':' + store.headRow.name);"
        "store.typeModel(store.headRow, 'gemini-3.8-flash'); const dirty = [store.headDirty, store.rowsDirty];"
        "await store.saveHead();"
        "return { before, dirty, sent: calls.filter(c => c[0].endsWith('model_config_set')).map(c => c[1]),"
        " after: store.headDirty, note: store.rowsNote };", responses)
    primary = [e for e in responses[STATUS_PATH]["view"]["fallback"]["entries"] if e["role"] == "primary"][0]
    assert out["before"] == primary["identity"]
    assert out["dirty"] == [True, False], "an edit of row 0 is not an edit of the list"
    sent = out["sent"][0]["config"]
    assert sent["chat_model"]["name"] == "gemini-3.8-flash" and sent["chat_model"]["ctx_length"] == 100000
    assert sent["chat_model"]["kwargs"] == {"t": 1}
    assert sent["utility_model"] == {"provider": "google", "name": "gemini-3.5-flash-lite"}
    assert sent["embedding_model"] == {"provider": "huggingface", "name": "e5"}
    assert out["after"] is False and "Main model saved in Agent Zero's model settings (preset Default)" in out["note"]
