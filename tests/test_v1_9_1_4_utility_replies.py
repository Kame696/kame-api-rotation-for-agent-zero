"""1.9.1.4 (owner, 2026-12-17): "when the mini menu switches from main to utility, Last replies should show the
utility (secondary) model". The engine keeps the background jobs' own last answers apart (``utility_replies``); the
chat's rows, the reply line, the lifetime counters and the speed ledger stay the chat's only. On the Utility switch the
menu lists those rows, numbered on the utility list."""
from __future__ import annotations

import time

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (loads Agent Zero's stubs first)
from test_v1_8_3_1_chip_popover import NOW, report, run_js  # noqa: F401
import kame_engine as K


@pytest.fixture(autouse=True)
def fresh():
    K._KAME_UTILITY_REPLIES.clear()
    K._KAME_UTILITY_FAILED_ROWS.clear()
    K._KAME_REPLIES.clear()
    yield
    K._KAME_UTILITY_REPLIES.clear()
    K._KAME_UTILITY_FAILED_ROWS.clear()


def _ctx(job="utility"):
    return {"identity": "google:gemini-3.5-flash-lite", "call_type": "Util", "main_chat": False,
            "flight": {"job": job}, "progress": {}}


class Overloaded(Exception):
    status_code = 503


def test_a_background_answer_is_a_utility_row_and_not_a_chat_row(clean):
    speed = dict(K._KAME_SPEED_STATS)
    K._kame_after_answer("google:gemini-3.5-flash-lite", _ctx(), time.perf_counter() - 1.5)
    assert list(K._KAME_REPLIES) == []
    assert dict(K._KAME_SPEED_STATS) == speed
    rows = K.utility_replies_report()
    assert len(rows) == 1
    assert rows[0]["model"] == "gemini-3.5-flash-lite" and rows[0]["job"] == "utility" and rows[0]["for"] == ""
    assert rows[0]["first_s"] is None and 1.0 < rows[0]["total_s"] < 10


def test_a_utility_list_model_names_the_model_it_stood_in_for(clean):
    token = K._KAME_FALLBACK_HOP.set({"origin": "google:gemini-3.5-flash-lite", "to": "groq:llama-3.3-70b", "aux": True})
    try:
        K._kame_after_answer("groq:llama-3.3-70b", _ctx("compress"), time.perf_counter() - 0.4)
    finally:
        K._KAME_FALLBACK_HOP.reset(token)
    row = K.utility_replies_report()[0]
    assert row["model"] == "llama-3.3-70b" and row["for"] == "gemini-3.5-flash-lite" and row["job"] == "compress"


def test_a_background_failure_is_one_row_per_job_and_model_within_the_window(clean):
    K._kame_note_failed(_ctx(), Overloaded("busy"))
    K._kame_note_failed(_ctx(), Overloaded("busy"))
    assert list(K._KAME_REPLIES) == []
    rows = K.utility_replies_report()
    assert len(rows) == 1 and rows[0]["failed"] and rows[0]["reason"] == "the provider answered 503"
    K._kame_note_failed(_ctx("compress"), Overloaded("busy"))
    assert len(K.utility_replies_report()) == 2


def test_the_chats_failure_rows_are_as_before(clean):
    ctx = {"identity": "google:gemini-4-hydrogen", "call_type": "Chat", "main_chat": True, "flight": {"job": "chat"}}
    K._kame_note_failed(ctx, Overloaded("busy"))
    assert len(K._KAME_REPLIES) == 1 and K.utility_replies_report() == []


LANES = {"main": [], "utility": [{"identity": "groq:llama-3.3-70b"}], "utility_model": "google:gemini-3.5-flash-lite",
         "no_fallback": [], "presets": [], "utility_fallback": True}


def _menu(lane, **extra):
    data = report(lanes=LANES, **extra)
    return run_js(f"return V.chipMenu(data, data.view.generated_at * 1000, '{lane}');", data)


def test_the_utility_switch_lists_the_background_jobs_rows():
    chat = [{"at": NOW - 5, "model": "main-model", "name": "main-model", "for": "", "first_s": 1.0, "total_s": 4.0}]
    util = [{"at": NOW - 2, "model": "llama-3.3-70b", "name": "llama-3.3-70b", "for": "gemini-3.5-flash-lite",
             "for_name": "gemini-3.5-flash-lite", "first_s": None, "total_s": 2.5, "job": "compress"},
            {"at": NOW - 9, "model": "gemini-3.5-flash-lite", "name": "gemini-3.5-flash-lite", "for": "",
             "first_s": None, "total_s": None, "failed": True, "reason": "the provider answered 503", "job": "utility"}]
    main = _menu("main", replies=chat, utility_replies=util)
    assert [r["model"] for r in main["replies"]] == ["main-model"]
    utility = _menu("utility", replies=chat, utility_replies=util)
    assert [r["model"] for r in utility["replies"]] == ["llama-3.3-70b", "gemini-3.5-flash-lite"]
    assert utility["replies"][0]["forName"] == "gemini-3.5-flash-lite"
    assert utility["replies"][0]["job"] == "compression" and utility["replies"][1]["job"] == ""
    assert utility["replies"][0]["times"] == "2.5 s"
    assert utility["replies"][1]["failed"] and utility["replies"][1]["times"] == "the provider answered 503"
    # the keys line numbers the job's model on the utility list (model 1 there), never on the chat's
    assert "last reply 1 · 2.5 s" in utility["keysLine"]


def test_an_older_report_without_the_field_lists_nothing_on_utility():
    chat = [{"at": NOW - 5, "model": "main-model", "name": "main-model", "for": "", "first_s": 1.0, "total_s": 4.0}]
    assert _menu("utility", replies=chat)["replies"] == []


def test_the_view_carries_them(clean):
    K._kame_after_answer("google:gemini-3.5-flash-lite", _ctx(), time.perf_counter() - 1.0)
    view = K.status_view()
    assert [r["model"] for r in view["utility_replies"]] == ["gemini-3.5-flash-lite"]
    assert view["replies"] == []
