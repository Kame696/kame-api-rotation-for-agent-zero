"""1.9.1.8 block C (owner point 401), Agent Zero's half of the "Reserve" mark: what is stored, what the core is handed, what a
fallback preset keeps. The core's half (turns): test_v1_9_1_8_turns.py; Hermes': hermes/tests/test_1_9_1_8_reserve.py."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (stubs Agent Zero)
import kame_api_stub as stub
import kame_engine as K
import kame_presets as P
import kame_settings as S

API = stub.load_api("kame_fallback_set", K, S)
MAIN, A, LITE = "google:gemini-4-hydrogen", "google:gemini-3.8-flash", "google:gemini-3.5-flash-lite"


@pytest.fixture(autouse=True)
def fresh():
    stub.reset()
    yield
    stub.reset()
    K.set_reserve_models("")


def cands(*names, own=False):
    entries = [SimpleNamespace(identity=n, domain="g", keys=[K._KAME_OWN_KEY if own and not i else f"key-{i}"],
                               fp={K._KAME_OWN_KEY: "own", f"key-{i}": f"f{i}"}) for i, n in enumerate(names)]
    return [(c.entry, c.turn, c.patient) for c in K._kame_walk_candidates(entries, None, False, False)]


def test_the_marked_model_is_of_the_second_turn_and_never_the_calls_own():
    assert [t for _e, t, _p in cands(MAIN, A, LITE)] == [0, 0, 0]
    K.set_reserve_models("google/gemini-3.5-flash-lite")
    assert [t for _e, t, _p in cands(MAIN, A, LITE)] == [0, 0, 1]
    assert [t for _e, t, _p in cands(LITE, A, MAIN)] == [0, 0, 0]


def test_behind_an_account_the_list_comes_first_and_the_reserve_after_it():
    K.set_reserve_models(LITE)
    assert cands(MAIN, A, LITE, own=True) == [(MAIN, 0, True), (A, 1, False), (LITE, 2, False)]


def test_the_page_puts_and_takes_the_mark():
    call = lambda body: stub.call(API.KameFallbackSet, body)  # noqa: E731
    out = call({"op": "reserve", "model": LITE, "on": True})
    assert out["ok"] and out["reserve"] == [LITE] and stub.CONFIG["reserve_models"] == LITE
    assert "no_fallback_models" not in stub.CONFIG
    assert call({"op": "reserve", "model": LITE, "on": False})["ok"] and stub.CONFIG["reserve_models"] == ""
    assert not call({"op": "reserve", "model": "", "on": True})["ok"]


def test_every_screen_is_told():
    K.set_reserve_models(LITE)
    assert K.lanes_view(None)["reserve"] == [LITE] and K.current_settings()["reserve_models"] == LITE
    assert S.group_of("reserve_models") == "fallback"


def rows(*names):
    return [dict(zip(("provider", "name"), n.split(":", 1))) for n in names]


def test_a_preset_keeps_the_marks_of_its_own_models():
    now = P.setup({}, {"main": rows(A, LITE), "utility": []}, {LITE, "groq:other"})
    assert now["reserve"] == [LITE]
    same, other = dict(now), {**now, "reserve": []}
    old = {k: v for k, v in now.items() if k != "reserve"}
    assert P._same_lists(same, now) and not P._same_lists(other, now) and P._same_lists(old, now)
    kept = P._clean({"presets": {"Mine": now, "Old": old}})["presets"]
    assert kept["Mine"]["reserve"] == [LITE] and "reserve" not in kept["Old"]


@pytest.mark.parametrize("preset_marks,after", [([LITE], {LITE, "groq:other"}), ([], {"groq:other"}), (None, {A, "groq:other"})])
def test_using_a_preset_changes_only_its_own_models_marks(monkeypatch, preset_marks, after):
    wanted = {"name": "Mine", "model": None, "main": rows(A, LITE), "utility": []}
    if preset_marks is not None:
        wanted["reserve"] = preset_marks
    fake = SimpleNamespace(get=lambda name: wanted, mark_used=lambda name: (True, "in use"), models_of=P.models_of, _id=P._id)
    monkeypatch.setitem(__import__("sys").modules, "usr.plugins.api_rotation_by_kame.kame_presets", fake)
    monkeypatch.setattr(__import__("sys").modules["usr.plugins.api_rotation_by_kame"], "kame_presets", fake, raising=False)
    stub.CONFIG["reserve_models"] = f"{A}\ngroq:other"
    assert stub.call(API.KameFallbackSet, {"op": "use_preset", "name": "Mine"})["ok"]
    assert K.parse_no_fallback(stub.CONFIG["reserve_models"]) == after
