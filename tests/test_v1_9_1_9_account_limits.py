"""1.9.1.9: the limit an account states is the one that refused it, not the nearest one (his Hermes, 2026-12-30 08:02 and 11:11).

His Anthropic account, connected by login, was at a limit that ends in 50 hours. The answer names every window of the account
(5 hours, 7 days) and which one refused; the reader dropped any moment past 24 hours and kept the next one it found, the
5-hour window that was open: "provider asked for 5.0h". Hermes: ``quota._refused_account_window``; Agent Zero: ``kame_evidence``.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kame_evidence import _from_headers as read  # noqa: E402

NOW, HOUR = 1798639915.0, 3600.0


def answer(refused, five_h=5.0, week=50.8, **more):
    """The headers of an Anthropic account connected by login: every window, and which one refused."""
    back = {"five_hour": five_h, "seven_day": week}
    head = {"anthropic-ratelimit-unified-status": "rejected", "anthropic-ratelimit-unified-representative-claim": refused,
            "anthropic-ratelimit-unified-reset": back[refused], "anthropic-ratelimit-unified-5h-reset": five_h,
            "anthropic-ratelimit-unified-7d-reset": week}
    return {**{k: str(int(NOW + v * HOUR)) if isinstance(v, float) else v for k, v in head.items()}, **more}


def test_the_weekly_limit_is_not_read_as_the_five_hours_window():
    seconds, source = read(answer("seven_day"), NOW)
    assert (seconds, source) == (24 * HOUR, "header.anthropic-ratelimit-unified-reset")      # at most a day, then it is asked again


def test_the_five_hours_limit_is_not_read_as_the_week_when_the_week_ends_first_thing_tomorrow():
    seconds, source = read(answer("five_hour", five_h=2.0, week=20.0), NOW)
    assert abs(seconds - 2 * HOUR) < 2 and source == "header.anthropic-ratelimit-unified-reset"


def test_a_wait_the_provider_asks_for_in_so_many_words_still_wins():
    assert read(answer("five_hour", five_h=2.0, **{"retry-after": "600"}), NOW) == (600.0, "header.retry-after")


def test_an_account_that_was_not_refused_and_any_other_provider_read_as_before():
    open_ = {**answer("five_hour", five_h=2.0), "anthropic-ratelimit-unified-status": "allowed"}
    assert read(open_, NOW)[1] == "header.anthropic-ratelimit-unified-5h-reset" or read(open_, NOW)[0] <= 2 * HOUR
    far = {"x-ratelimit-reset": str(int(NOW + 50 * HOUR)), "x-ratelimit-reset-requests": str(int(NOW + HOUR))}
    assert read(far, NOW) == (HOUR, "header.x-ratelimit-reset-requests")
    past = {**answer("seven_day"), "anthropic-ratelimit-unified-reset": str(int(NOW - 5))}
    assert abs(read(past, NOW)[0] - 5 * HOUR) < 2
