"""1.9.0.7 A7: the Agent Zero speed gate (``tools/scenario_a0.py``) runs KAME's real entry point against the shared fake
Google in virtual time.

``lock`` and ``cache400`` each run in their own interpreter, as the comparator runs them, in well under 20 s of wall
time for a session of several virtual minutes. Skipped when the shared fake (``04_plugins/kame/tools``) is not beside
this port (a public clone of Agent Zero's repository).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
CURRENT = HERE.parent
TOOL = CURRENT / "tools" / "scenario_a0.py"
KTOOLS = HERE.parents[2] / "tools"
if not (KTOOLS / "fake_google.py").is_file():
    pytest.skip("the shared fake Google is not beside this port", allow_module_level=True)


def _run(scen, seed=0):
    started = time.monotonic()
    proc = subprocess.run([sys.executable, "-B", str(TOOL), "--plugin", str(CURRENT), "--scen", scen,
                           "--seed", str(seed), "--json"], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=120)
    took = time.monotonic() - started
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("{") and '"summary": true' in ln]
    assert lines, f"no summary line\n{proc.stdout[-2000:]}\n{proc.stderr[-3000:]}"
    return json.loads(lines[-1]), took


def test_lock_runs_a_session_in_virtual_time_under_20_s():
    summary, took = _run("lock")
    inv = summary["inv"]
    assert took < 20.0, f"the lock session took {took:.1f} s of wall time"
    assert inv["calls"] >= 12 and summary["turns"] == 6
    # the session opens inside a held lock (CAL["lock"]["start_locked"]): the fake said "identical" at least once
    assert inv["kinds"].get("ident", 0) >= 1
    # the gate's invariants are all reported, with Agent Zero's own two
    for name in ("requests", "answers", "req_per_answer", "first_med", "first_p90", "try_again", "cut_alone",
                 "stopped_open", "walk_503", "copy_gap", "leg_to_busy", "spent_again", "into_lock", "lock_streaks",
                 "lock_max_s", "sick_before_36", "critical", "died", "internal_errors"):
        assert name in inv, name
    # the session lasted minutes of virtual time: first words are measured in that clock
    assert inv["first_med"] is not None and inv["first_med"] > 1.0


def test_cache400_is_the_owners_hydrogen_400_in_virtual_time_under_20_s():
    summary, took = _run("cache400")
    inv = summary["inv"]
    assert took < 20.0, f"the cache400 session took {took:.1f} s of wall time"
    # the host asks the prompt cache, and gemini-4-hydrogen refuses it with Google's own words
    assert inv["cache_requests"] >= 1
    assert inv["cache400"] >= 1
    assert inv["calls"] >= 1


def test_the_refusal_carries_googles_explicit_caching_text_as_litellm_shows_it():
    sys.path.insert(0, str(CURRENT / "tools"))
    try:
        import scenario_a0 as S
    finally:
        sys.path.pop(0)
    exc = S.cache_refused()
    assert exc.status_code == 400
    assert "Explicit caching is not supported for models/gemini-4-hydrogen." in str(exc)
    assert str(exc).startswith("litellm.BadRequestError: GeminiException BadRequestError")


def test_every_scenario_of_section_3_is_known():
    sys.path.insert(0, str(CURRENT / "tools"))
    try:
        import scenario_a0 as S
    finally:
        sys.path.pop(0)
    for name in ("calm", "main503", "storm", "identical", "daily", "onespent", "midspent", "thinking", "trickle",
                 "lock", "storms", "quota", "replay", "mixed", "single", "fewkeys", "cache400"):
        assert name in S.SCENARIOS, name
