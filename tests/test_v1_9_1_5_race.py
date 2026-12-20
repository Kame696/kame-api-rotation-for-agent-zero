"""1.9.1.5: Agent Zero runs the core's race tests against its own copy, ``kame_decide.py``.

The tests are Hermes' ``tests/test_1_9_1_5_race.py`` (another model of the list
is asked beside the reply); this shim points them at this port's copy. Skipped when
the Hermes tests are not beside this port (a public clone of Agent Zero's repository).
"""
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
COPY = HERE.parent / "kame_decide.py"
HT = HERE.parents[2] / "hermes" / "tests"
os.environ["KAME_DECIDE_UNDER_TEST"] = str(COPY)
if not (HT / "test_1_9_1_5_race.py").is_file():
    pytest.skip("the Hermes port's tests are not beside this one", allow_module_level=True)
sys.path.insert(0, str(HT))
import decide_under_test  # noqa: E402
from test_1_9_1_5_race import *  # noqa: E402,F401,F403


def test_the_copy_under_test_is_agent_zeros():
    assert Path(decide_under_test.D.__file__).resolve() == COPY.resolve()


# ------------------------------------------------------------------------------------------------- a storm
def test_a_model_marked_busy_gets_one_request_and_no_copies():
    """His Agent Zero, 2026-12-20 17:38-17:46: in a storm the copies of one model on several keys were refused together
    (helium and three copies, 3.6-flash and five, hydrogen none of 25 answered), and each refusal spent a request of the
    day. A model marked busy is heard on one request; the race's places go to other models, whose queues are their own."""
    ldg, clk, cands, stats, cs = setup(stats=fast(m36=1.0))
    ldg.refused(D.Refusal(D.MODEL_BUSY, M36, "k14", clk() - 30.0), "other", GOOGLE)
    start(cs, ldg, cands, stats)
    asked = play(cs, ldg, cands, stats, 20.0)
    assert len([x for x in cs.legs if x.entry == M36]) == 1, asked
    assert len({e for _t, e, _r, _k in asked}) > 1, "the others are still asked"


def test_a_model_refused_busy_in_this_call_gets_no_copies():
    ldg, clk, cands, stats, cs = setup(stats=fast(m38=1.0))
    start(cs, ldg, cands, stats)
    play(cs, ldg, cands, stats, 0.5)
    leg = next(x for x in cs.legs if x.entry == M38)
    D.note_refusal(cs, ldg, D.Refusal(D.MODEL_BUSY, M38, leg.key, clk()), leg=leg, domain=GOOGLE)
    other = next((x for x in cs.legs if x.entry == M38 and x is not leg), None)
    asked = play(cs, ldg, cands, stats, 20.0)
    open_m38 = [t for t, e, _r, _k in asked if e == M38]
    assert len(open_m38) <= 1 and other is None, asked
