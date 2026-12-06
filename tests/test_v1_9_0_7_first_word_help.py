"""1.9.0.7 - the help of "Wait for the first token" says what the code does (Hermes
``test_1_9_0_3_first_word_help.py``; the old A0 check, ``test_v1_9_0_3_words.py``, retired SILENCE).

1.9.0.7 deleted the engine's silence timer (``_KAME_AUTO_SILENCE_S``: a silent key dropped at 30 s, 120 s thinking),
yet the settings help and the settings page still promised it until 2026-12-03. The shared core races a second request
after ``COLD_LEG_S`` / ``COLD_LEG_REASONING_S`` and ends a silent one only past ``LEG_CEILING_MIN_S``; the help reads
those numbers, and the page is the generator's output of that help.
"""
import re
from pathlib import Path

import kame_decide as D
import kame_settings as S

ROOT = Path(__file__).resolve().parent.parent


def _help():
    return re.sub(r"\s+", " ", S.SETTINGS["first_token_wait"][7])


def test_the_help_numbers_are_the_constants_of_the_core():
    text = _help()
    assert f"after {D.COLD_LEG_S:.0f} s for a model not measured yet" in text, text
    assert f"{D.COLD_LEG_REASONING_S:.0f} s for thinking models" in text, text
    assert f"after {D.LEG_CEILING_MIN_S:.0f} s at least" in text, text
    assert "never cuts a silent request on a timer" in text, text


def test_neither_the_help_nor_the_page_promise_the_deleted_drop():
    page = (ROOT / "webui" / "config.html").read_text(encoding="utf-8")
    for where, text in (("help", _help()), ("page", page)):
        for old in ("30 s at least", "120 s for thinking models", "2,000 tokens", "drops it and asks the next"):
            assert old not in text, (where, old)
