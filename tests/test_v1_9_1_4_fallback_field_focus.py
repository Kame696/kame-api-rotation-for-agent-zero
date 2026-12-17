"""1.9.1.4 (issue #1) - a click in a model box of the Fallback models tab keeps its focus and its open list.

The page reads the status every second. Each read rebuilt the rows with new ids, so the list drew its rows again
and the box lost its focus and closed its suggestions a moment after the click; once a name was typed the rows
were the person's and it stopped, until "Main" / "Utility" was switched and back. The rows (and row 0) now stay
while the saved list is the same, and are rebuilt only when it changed.
"""
from __future__ import annotations

from test_v1_8_2_9_page_store import loaded, run_store, fresh  # noqa: F401
from test_v1_8_2_7_speed_fallback import clean  # noqa: F401

LIST = "groq/llama-3.3-70b-versatile\nopenai/gpt-5.4-nano"


def test_a_read_of_the_status_keeps_the_rows_and_an_open_list():
    out = run_store(
        "await store.refresh(); const ids = store.rows.map(r => r.id); const head = store.headRow && store.headRow.id;"
        "store.rows[0].open = true; store.rows[0].results = ['a', 'b'];"
        "await store.refresh(); await store.refresh();"
        "return { same: JSON.stringify(store.rows.map(r => r.id)) === JSON.stringify(ids),"
        "         open: store.rows[0].open, results: store.rows[0].results.length,"
        "         head: (store.headRow && store.headRow.id) === head, n: ids.length };",
        loaded(fallback_models=LIST))
    assert out == {"same": True, "open": True, "results": 2, "head": True, "n": 2}


def test_switching_lane_and_back_keeps_the_box_steady_too():
    out = run_store(
        "await store.refresh(); store.setEditLane('utility'); store.setEditLane('main');"
        "const ids = store.rows.map(r => r.id); await store.refresh();"
        "return JSON.stringify(store.rows.map(r => r.id)) === JSON.stringify(ids);",
        loaded(fallback_models=LIST))
    assert out is True


def test_a_changed_saved_list_still_redraws_the_rows():
    out = run_store(
        "await store.refresh(); const before = store.rows.map(r => r.name);"
        "store.data = JSON.parse(JSON.stringify(store.data));"
        "store.data.speed.fallback_models = [{provider: 'openai', name: 'gpt-5.4-nano', api_base: ''}];"
        "if (store.data.view && store.data.view.lanes && store.data.view.lanes.plain)"
        "  store.data.view.lanes.plain.main = store.data.speed.fallback_models;"
        "store.syncRows(); return [before, store.rows.map(r => r.name)];",
        loaded(fallback_models=LIST))
    assert out[1] == ["gpt-5.4-nano"] and out[0] != out[1]
