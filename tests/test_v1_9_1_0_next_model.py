"""1.9.1.0 defect E (owner point 112): the menu named the model of the next reply by a guess of its own.

His Hermes (2026-12-13 07:48) said "Ready, next reply: gemini-3.8-flash" while the reply went to gemini-3.6-flash, and
"Ready - nothing has been asked yet" after about 100 replies; Agent Zero's view chose the same way. A busy model whose
probe is due reads busy to the core (it is only asked again beside the reply). Now the engine publishes the core's own
first usable model as `next_model`, a model the core holds busy carries `marked`, and the view follows both. Node on
plain data for the view; the engine's half runs the shipped core (`_kame_next_model`, `_kame_core_marked`, and
`_kame_note_chat_cands`, which fills `_KAME_CHAT_CANDS` on a chat call: the last test below).
"""
from __future__ import annotations

from test_v1_8_3_1_chip_popover import NOW, keys, pool, popover, report, run_js  # noqa: F401

import kame_decide as D
from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixture used by name; loads Agent Zero's stubs)
import kame_engine as K


def _marked(data, *names):
    for entry in data["view"]["fallback"]["entries"]:
        if entry["identity"] in names:
            entry.update(busy_kind="busy", busy_until=NOW - 3, probe_at=NOW - 3, marked=True)
    return data


def test_a_model_the_core_holds_busy_is_never_the_next_reply():
    data = _marked(report(), "gemini:second")
    out = run_js("return [V.nextReplyModel(V.ringModels(data.v).main, data.v, data.n * 1000)?.pool?.identity,"
                 " V.modelState(V.ringModels(data.v).main[1], data.v, data.n * 1000)];", {"v": data["view"], "n": NOW})
    assert out[0] == "gemini:main-model"
    # 1.9.1.3: the word says "overloaded" in yellow (both ports alike)
    assert out[1] == {"tone": "warn", "word": "overloaded earlier — asked again before it is used"}


def test_the_cores_own_choice_wins():
    data = report(next_model="gemini:third")
    out = run_js("return V.nextReplyModel(V.ringModels(data.v).main, data.v, data.n * 1000)?.pool?.identity;",
                 {"v": data["view"], "n": NOW})
    assert out == "gemini:third"


def test_every_model_busy_never_says_nothing_has_been_asked():
    data = _marked(report(), "gemini:main-model", "gemini:second", "gemini:third")
    sentence = popover(data)["sentence"]
    assert "nothing has been asked" not in sentence and sentence.startswith("Every model is busy"), sentence


def test_the_core_leads_past_a_busy_model_whose_probe_is_due():
    """The engine's half: `next_lead` over the chat's candidates skips a model the core holds busy."""
    clock = [1000.0]
    ldg = D.Ledger(lambda: clock[0], lambda: clock[0])
    cands = [D.Candidate("g:a", domain="g", keys=("k1", "k2"), main=True),
             D.Candidate("g:b", domain="g", keys=("k1", "k2"))]
    assert D.next_lead(cands, ldg, None, clock[0]) == "g:a"
    ldg.refused(D.Refusal(D.MODEL_BUSY, "g:a", "k1", clock[0]), "c", "g")
    clock[0] += 600.0
    assert D.next_lead(cands, ldg, None, clock[0]) == "g:b"


def test_the_engine_publishes_the_cores_choice_and_marks_a_core_busy_model(clean, monkeypatch):
    clock = [1000.0]
    ldg = D.Ledger(lambda: clock[0], lambda: clock[0])
    cands = [D.Candidate("g:a", domain="g", keys=("k1",), main=True), D.Candidate("g:b", domain="g", keys=("k1",))]
    monkeypatch.setattr(K, "_KAME_CHAT_CANDS", [])
    assert K._kame_next_model() is None                               # before the first chat call
    K._KAME_CHAT_CANDS[:] = [cands, None, ldg]
    monkeypatch.setattr(K, "_kame_ledger_get", lambda: ldg)
    assert K._kame_next_model() == "g:a" and K._kame_core_marked("g:a") is False
    ldg.refused(D.Refusal(D.MODEL_BUSY, "g:a", "k1", clock[0]), "c", "g")
    clock[0] += 600.0                                                  # its window is over, its probe due
    assert K._kame_next_model() == "g:b"
    assert K._kame_core_marked("g:a") is True and K._kame_core_marked("g:b") is False
