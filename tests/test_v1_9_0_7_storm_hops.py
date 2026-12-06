"""1.9.0.7 - every model busy (503 on every key): the reply asks every model of the list without idling, tells the
user it waits, and a Stop gives the line back (1.8.2.9 M1).

decisions/0003: two copies of one call's request on one model leave ``MIN_COPY_GAP_S`` apart, and another model
leaves at once. The 1.9.0.6-shaped gap held every model and call: in this storm the reply asked the list's last model
at 8 s and said "every key ... is resting" in the idle time between hops (the retired
``test_v1_8_2_9_review_fixes.py::test_m1_a_stop_in_the_middle_of_the_circle_wait_gives_the_heading_back``,
GAP_NEXT_MODEL). Measured 2026-12-03 on this world: the committed core asked gemini-3.7-flash at 4 s and
gemini-3.6-flash at 8 s; the 0003 core asks both by 4 s, and while each list model's own walk waits its busy retry the
line says the reply waits on the model and which model is asking. Virtual time (kame_vclock).
"""
from __future__ import annotations

import asyncio

import pytest

from test_v1_8_2_7_speed_fallback import clean, fake_models  # noqa: F401  (installs the host stubs first)
from test_v1_8_2_9_circle_back import E1, E2, PRIMARY, calm as circle_calm, primary_ctx, world  # noqa: F401
from test_v1_8_2_9_status_line import FakeAgent, PLAIN, calm as status_calm  # noqa: F401
from kame_vclock import vt  # noqa: F401
import kame_engine as K


def test_every_model_is_asked_without_idling_the_wait_is_said_and_a_stop_gives_the_line_back(world, vt):
    agent = FakeAgent()
    with pytest.raises(asyncio.TimeoutError):           # the user's stop, 10 s into the storm
        vt.run(agent.call_chat_model(K._kame_carousel(None, primary_ctx(world))), limit=10)
    first = {}
    for at, model, _key in world.log:
        first.setdefault(model, at)
    assert set(first) == {PRIMARY, E1, E2}, world.log
    assert max(first.values()) < 5.0, first             # 1.9.0.6's gap: the last model at 8 s
    said = agent.headings()
    assert any("Waiting on" in h or "is resting" in h for h in said), said      # the user is told the reply waits
    assert agent.item.heading == PLAIN, said                                     # ... and is not left standing
