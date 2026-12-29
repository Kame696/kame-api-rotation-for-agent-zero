"""One answer from several requests, the first to come wins (1.9.1.8): what listening and speaking use in both ports.

The owner, 2026-12-29 12:11: his recording waited 28 s on one silent request, then "no Gemini key answered in time",
with thirteen keys free. Measured the same hour: one model silent for 41 s, another answered the same recording in 2.6 s.
So a request silent for ``beside_s`` gets another beside it, and a refused one is followed at once.

This file is byte-identical in both ports (guard G5) and imports only Python's standard library.
"""
from __future__ import annotations

import contextvars
import queue
import threading
import time
from typing import Any, Callable, Optional

MOST = 3                # requests out at the same time for one sentence or recording


class Refused(Exception):
    """This request will give nothing; the next one goes now."""


class NothingLeft(Exception):
    """Every request was refused and there is none left to send; ``last`` is the last refusal."""

    def __init__(self, last: Optional[BaseException] = None) -> None:
        super().__init__(str(last or ""))
        self.last = last


class Late(Exception):
    """The time is over and no request answered."""


def first_answer(next_try: Callable[[int], Any], ask: Callable[[Any], Any], budget_s: float, beside_s: float,
                 most: int = MOST, unused: Optional[Callable[[Any], None]] = None,
                 clock: Callable[[], float] = time.monotonic) -> Any:
    """The first value ``ask`` returns. ``next_try(out)`` gives the next request, or ``None`` when there is none
    now (``out``: how many are still out); it runs on the caller's thread. ``ask`` runs on a thread of its own and
    raises ``Refused`` for "ask the next"; anything else it raises ends the sentence. ``unused`` gets a value that
    came after the first."""
    said: "queue.SimpleQueue" = queue.SimpleQueue()
    lock, over = threading.Lock(), [False]
    start = at = clock()
    out, last = 0, None

    def run(one: Any) -> None:
        value, error = None, None
        try:
            value = ask(one)
        except BaseException as exc:  # noqa: BLE001 - carried to the caller
            error = exc
        with lock:
            if not over[0]:
                said.put((value, error))
                return
        if error is None and unused is not None:
            unused(value)

    def close() -> None:
        with lock:
            over[0] = True
        while not said.empty():
            value, error = said.get()
            if error is None and unused is not None:
                unused(value)

    try:
        while True:
            now = clock()
            if now - start >= budget_s:
                raise Late()
            if out < most and now >= at:
                one = next_try(out)
                if one is not None:
                    out += 1
                    context = contextvars.copy_context()
                    threading.Thread(target=context.run, args=(run, one), daemon=True, name="kame-voice").start()
                elif not out:
                    raise NothingLeft(last)
                at = clock() + beside_s
            until = start + budget_s if out >= most else min(at, start + budget_s)
            try:
                value, error = said.get(timeout=max(0.001, until - clock()))
            except queue.Empty:
                continue
            out -= 1
            if error is None:
                return value
            if not isinstance(error, Refused):
                raise error
            last, at = error, clock()
    finally:
        close()
