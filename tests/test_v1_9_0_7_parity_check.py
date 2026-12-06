"""1.9.0.7 A8: `tools/parity_check.py` after the decision core.

The slow bound, the first-token wait, the burst, the next model's join clock and the widen went with the 1.8.x
carousel in both ports, so their rows left the tool's list (test_v1_8_3_1_parity_check pinned three of them; retired
in RETIRED_v1_9_0_7.md, group PARITY). What decides a request now is the decision core, which both ports share
byte for byte with the two word fixtures both pages read: the tool compares those files, and it still has teeth.
Skipped where the Hermes tree is absent (the public repo, the shipped zip).
"""
from __future__ import annotations

import pytest

from test_v1_8_3_1_parity_check import HERMES_AT_HAND, P, needs_hermes  # noqa: F401

pytestmark = pytest.mark.skipif(P is None, reason="the parity check is a development tool; it is not in the plugin zip")


def test_the_shared_files_are_the_core_and_both_word_fixtures():
    assert [a for _what, a, _h in P.SHARED_FILES] == [
        "kame_decide.py", "tests/fixtures/blocking_words_1907.json", "tests/fixtures/live_words_1831.json"]
    labels = " | ".join(label for label, *_ in P.PY_CONSTANTS + P.JS_CONSTANTS)
    for needed in ("a busy model, asked again every", "page and chip read the status every", "models the popover lists",
                   "replies the popover lists", "a wait worth telling", "hedging quiet_cold_s"):
        assert needed in labels, needed
    for gone in ("slow bound", "first-token wait", "next model joins", "models added at the slow bound"):
        assert gone not in labels, gone


@needs_hermes
def test_the_two_ports_are_the_same_except_what_is_written_and_share_the_core_byte_for_byte():
    report = P.check()
    assert report["skipped"] is False
    assert report["differences"] == [], report["differences"]
    assert report["stale_allowed"] == [], report["stale_allowed"]
    assert report["files_checked"] == 3 and report["constants_checked"] >= 46


@needs_hermes
def test_a_changed_or_renamed_constant_and_a_changed_shared_file_are_found(monkeypatch, tmp_path):
    real = P.read_py_constants

    def changed(path):
        out = dict(real(path))
        if path.name == "kame_engine.py":
            out["_KAME_PROBE_EVERY_S"] = 25.0
            out.pop("_KAME_REPLY_WAITED_NOTE_S", None)
        return out

    monkeypatch.setattr(P, "read_py_constants", changed)
    copy = tmp_path / "current"
    (copy / "tests" / "fixtures").mkdir(parents=True)
    for _what, rel, _h in P.SHARED_FILES:
        (copy / rel).write_bytes((P.ROOT / rel).read_bytes())
    (copy / "kame_decide.py").write_bytes((P.ROOT / "kame_decide.py").read_bytes() + b"\n# one byte more\n")
    real_root = P.ROOT
    monkeypatch.setattr(P, "ROOT", copy)
    try:
        files = {what: row for what, *row in P.compare_shared_files(P.HERMES)}
    finally:
        monkeypatch.setattr(P, "ROOT", real_root)
    assert list(files) == ["the decision core"], files
    found = {row["subject"]: row for row in P.check()["differences"]}
    assert found["a busy model, asked again every"]["agent_zero"] == 25.0
    assert found["a wait worth telling in the last replies"]["agent_zero"] == "<missing>"   # a renamed constant stops it
