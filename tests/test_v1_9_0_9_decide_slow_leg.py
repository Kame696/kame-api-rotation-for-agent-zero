"""1.9.0.9: Agent Zero runs the core's slow-leg tests against its own copy, ``kame_decide.py``.

The tests are Hermes' ``tests/test_1_9_0_9_decide_slow_leg.py`` (owner point 102: a leg on a warm model slower than
the lead is held to the lead's late point in ``_stall_at``); this shim points them at this port's copy. Skipped when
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
if not (HT / "test_1_9_0_9_decide_slow_leg.py").is_file():
    pytest.skip("the Hermes port's tests are not beside this one", allow_module_level=True)
sys.path.insert(0, str(HT))
import decide_under_test  # noqa: E402
from test_1_9_0_9_decide_slow_leg import *  # noqa: E402,F401,F403


def test_the_copy_under_test_is_agent_zeros():
    assert Path(decide_under_test.D.__file__).resolve() == COPY.resolve()
