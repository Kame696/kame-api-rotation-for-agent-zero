"""1.9.1.9 (RULES P25), on the page: a chat on another model than the settings' main shows that main as its first fallback.

The owner's Agent Zero, 2026-12-30 08:42: the chat was on 3.6 Flash (which is also number 4 of his list), the main of the
settings was helium. The engine answered in the right order and sent it to the page, but the mini menu built its rows from
the saved list alone: helium was missing and 3.6 Flash stood there twice, once as LiteLLM writes it
("google:gemini/gemini-3.6-flash") and once as the list does. The engine's half: ``test_v1_9_1_9_former_main_first.py``.
"""
from __future__ import annotations

from pathlib import Path

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (loads Agent Zero's stubs first)
from test_v1_8_3_1_chip_popover import NOW, keys, pool, report, run_js  # noqa: F401
import kame_api_stub as stub
import kame_engine as K
import kame_settings

ROOT = Path(__file__).resolve().parents[1]
STORE = (ROOT / "webui" / "kame-panel-store.js").read_text(encoding="utf-8")
LIST = ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]


def his(chat="google:gemini/gemini-3.6-flash", former="google:gemini-helium", no_fallback=(), **extra):
    """His status report of that minute: the chat's model, the settings' main when it is another one, his list of six."""
    entries = [{"identity": chat, "role": "primary"}] + ([{"identity": former, "role": "main"}] if former else [])
    entries += [{"identity": f"google:{name}", "role": "fallback"} for name in LIST]
    lanes = {"main": [{"identity": f"google:{name}", "provider": "google", "name": name} for name in LIST], "utility": [],
             "utility_model": "", "no_fallback": list(no_fallback), "reserve": ["google:gemini-3.5-flash-lite"]}
    pools = [pool(f"google:gemini/{name}", keys("r", "r")) for name in ["gemini-helium", *LIST]]
    return report(fallback={"entries": entries, "state": "on"}, lanes=lanes, pools=pools, **extra)


def menu(data):
    return run_js("return V.chipMenu(data, data.view.generated_at * 1000, 'main');", data)


def test_the_mini_menu_has_the_former_main_first_and_each_model_once():
    got = menu(his())
    rest = [name for name in LIST if name != "gemini-3.6-flash"]
    assert [(row["index"], row["name"]) for row in got["rows"]] == list(enumerate(["gemini-3.6-flash", "gemini-helium", *rest]))
    assert got["mainCount"] == 7
    assert [row["name"] for row in got["rows"] if row["reserve"]] == ["gemini-3.5-flash-lite"]


def test_a_chat_on_the_settings_main_reads_as_before():
    got = menu(his(chat="google:gemini/gemini-helium", former=None))
    assert [row["name"] for row in got["rows"]] == ["gemini-helium", *LIST]


def test_a_picked_model_of_no_list_has_the_main_and_the_whole_list_behind_it():
    got = menu(his(chat="anthropic:claude-sonnet-5-6"))
    assert [row["name"] for row in got["rows"]] == ["claude-sonnet-5-6", "gemini-helium", *LIST]


def test_the_overview_and_the_fallback_tab_say_the_same():
    assert "laneIds(this.view, lane)" in STORE, "the Overview's chain comes from the same function as the mini menu's rows"
    assert run_js("return V.laneIds(data.view, 'main').map((identity) => V.modelName({ identity }));", his())[:2] == ["gemini-3.6-flash", "gemini-helium"]
    said = run_js("return [V.laneOrderText(data.a.view, 'main', 2), V.laneOrderText(data.b.view, 'main', 2), V.laneOrderText(data.b.view, 'main', 0)];",
                  {"a": his(), "b": his(chat="google:gemini/gemini-helium", former=None)})
    assert said == ["If 0 cannot answer, gemini-helium (your main model) is asked first, then 1 → 2 answer in order.",
                    "If 0 cannot answer, 1 → 2 answer in order.",
                    "If 0 cannot answer, it rotates its own keys (no list yet)."]
    assert "laneOrderText(" in STORE


def test_a_model_marked_in_the_list_keeps_its_mark_when_a_chat_starts_on_it():
    """The engine compares the names (``_kame_names_match``), so the reply stays on it; the menu's switch said ON."""
    got = menu(his(no_fallback=["google:gemini-3.6-flash"]))
    assert got["rows"][0]["noFallback"] and not got["fallbackOn"]
    calls = run_js("const out = []; await V.setLaneSwitch(async (path, body) => { out.push(body); return { ok: true }; }, data.view, 'main',"
                   " 'google:gemini/gemini-3.6-flash', true); return out;", his(no_fallback=["google:gemini-3.6-flash"]))
    assert calls == [{"op": "no_fallback", "model": "google:gemini/gemini-3.6-flash", "on": False}]


def test_taking_that_mark_away_takes_it_away_however_it_was_written():
    api = stub.load_api("kame_fallback_set", K, kame_settings)
    config = {"no_fallback_models": "google:gemini-3.6-flash\ngoogle:gemini-3.8-flash"}
    assert api._mark(K, config, "no_fallback", "google:gemini/gemini-3.6-flash", False)["ok"]
    assert config["no_fallback_models"] == "google:gemini-3.8-flash"
    assert api._mark(K, config, "no_fallback", "google:gemini-3.7-flash", True)["no_fallback"] == ["google:gemini-3.7-flash", "google:gemini-3.8-flash"]


def test_the_sentences_name_a_model_as_the_person_wrote_it():
    """"gemini/gemini-helium is overloaded", "last reply gemini/gemini-3.5-flash-lite": LiteLLM's route is not the model's name.
    The chat is on helium since the sentence names only a model the reply passes over (below)."""
    data = his(chat="google:gemini/gemini-helium", former=None, replies=[{"at": NOW - 9, "model": "gemini/gemini-3.5-flash-lite", "name": "gemini-3.5-flash-lite", "for": "gemini/gemini-3.6-flash",
                         "for_name": "gemini-3.6-flash", "first_s": 6.6, "total_s": 7.0}])
    for row in data["view"]["pools"]:
        row["label"] = row["identity"].split(":", 1)[1]                  # as the engine sends it
    for row in data["view"]["fallback"]["entries"]:
        if row["identity"] == "google:gemini/gemini-helium":
            row.update(busy_kind="busy", busy_until=NOW + 60, probe_at=NOW + 60, marked=True)
    got = menu(data)
    assert got["sentence"].startswith("gemini-helium is overloaded"), got["sentence"]
    assert "last reply 6 · 7.0 s" in got["keysLine"], got["keysLine"]
    said = run_js("return V.nowSentences(data.view, data.view.generated_at * 1000, 0);", data)
    assert said["line1"] == "gemini-3.5-flash-lite answered for gemini-3.6-flash — 7.0 s."
    assert "gemini/" not in " ".join(str(v) for v in said.values()), said


def test_a_busy_model_below_the_one_that_answers_is_not_the_headline():
    """The owner's Hermes, 2026-12-30 11:24 (``ui_now_line_1916.mjs``): "3.5-flash-lite is slow to start - your next model
    answers meanwhile", over a chat whose own model had just answered. The Lite was the last of the list."""
    def said(busy):
        data = his(chat="google:gemini/gemini-helium", former=None)
        for entry in data["view"]["fallback"]["entries"]:
            if entry["identity"].endswith(busy):
                entry.update(busy_kind="slow", busy_until=data["view"]["generated_at"] + 90, marked=True)
        return run_js("return V.nowSentences(data.view, data.view.generated_at * 1000);", data)
    assert said("gemini-3.5-flash-lite")["line2"] == "Nothing wrong."
    main = said("gemini-helium")
    assert main["line2"].startswith("gemini-helium is slow to start") and main["line2"].endswith("your next model answers meanwhile.")


def test_the_next_reply_of_another_model_is_not_said_of_the_one_just_picked(clean, monkeypatch):
    """Seen in his Agent Zero, 2026-12-30 13:09: 3.6 Flash picked and free, nothing sent yet, and the state still named the next
    reply of the model before it. The core's choice counts only for the main it was made for; else the page reads the list."""
    import kame_decide as D
    helium, hydrogen = "google:gemini/gemini-helium", "google:gemini/gemini-4-hydrogen"
    ldg = D.Ledger(lambda: 1000.0, lambda: 1000.0)
    cands = [D.Candidate(helium, domain="g", keys=("k1", "k2"), main=True), D.Candidate(hydrogen, domain="g", keys=("k1", "k2"))]
    ldg.refused(D.Refusal(D.MODEL_BUSY, helium, "k1", 1000.0), "c", "g")
    monkeypatch.setattr(K, "_KAME_CHAT_CANDS", [cands, None, ldg])
    assert K._kame_next_model("google:gemini-helium") == hydrogen == K._kame_next_model()
    assert K._kame_next_model("google:gemini/gemini-3.6-flash") is None
    shown = {}
    monkeypatch.setattr(K, "_kame_fallback_view", lambda *_a: {"entries": [{"identity": shown["main"], "role": "primary"}]})
    for shown["main"], said in (("google:gemini-helium", hydrogen), ("google:gemini/gemini-3.6-flash", None)):
        assert K.status_view("chat")["next_model"] == said
    first = "return V.nowSentences(data.view, data.view.generated_at * 1000).line1;"
    assert "goes to gemini-3.6-flash" in run_js(first, his())
