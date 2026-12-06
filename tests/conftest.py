"""pytest defaults for the Agent Zero suites.

1.8.4.2 (S1): remembered trouble (``kame_model_health``) is switched off for every suite by default, so a
failure one test provokes cannot make a model "risky" for the next one. The 1.8.4.2 suites switch it back on
for themselves (``monkeypatch.delenv``). ``run_all.py`` sets the same variable for the script-style suites.
"""
import os

os.environ.setdefault("KAME_NO_REMEMBERED_TROUBLE", "1")


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _kame_ledger_starts_empty():
    """1.9.0.7 (A3): the decision core's ledger (``ledger.json``) is the process's memory of locks, rests and busy
    models, and most suites send the same messages: each test starts with none of the one before (in a real process
    that memory is the point). It replaces 1.9.0.6's payload pace, which the core's lock ledger took over."""
    import sys
    journal = sys.modules.get("kame_journal")
    forget = getattr(journal, "ledger_forget", None)
    if callable(forget):
        forget()
    yield


# 1.9.0.7: tests whose subject the decision core replaced are skipped with the reason and the test that keeps the
# same promise (tests/retired_v1_9_0_7.py, tests/RETIRED_v1_9_0_7.md). A failing test not listed there is real.
import retired_v1_9_0_7 as _retired_1907  # noqa: E402


def pytest_collection_modifyitems(config, items):
    for item in items:
        why = _retired_1907.reason_for(item.nodeid)
        if why:
            item.add_marker(pytest.mark.skip(reason=why))
