"""1.9.0.7: Agent Zero runs the decision core's ``_busy_ends`` tests against its own copy, ``kame_decide.py``.

The tests are Hermes' ``tests/test_1_9_0_7_decide_busy_ends.py`` (one test set for the byte-identical core); this shim
points them at this port's copy. Skipped when the Hermes tests are not beside this port (a public clone of Agent
Zero's repository).

They reach, in ``kame_decide.py``: ``Ledger.from_json`` (``_keep_later``), ``to_json``, ``serving``, ``refused``
(``_strike``), ``answered`` and ``clear_pool`` (``_end``), and ``_next_action`` (``_stall_targets``, ``_l2_leg``,
``_leg_targets``).
"""
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
COPY = HERE.parent / "kame_decide.py"
HT = HERE.parents[2] / "hermes" / "tests"
os.environ["KAME_DECIDE_UNDER_TEST"] = str(COPY)
if not (HT / "test_1_9_0_7_decide_busy_ends.py").is_file():
    pytest.skip("the Hermes port's tests are not beside this one", allow_module_level=True)
sys.path.insert(0, str(HT))
import decide_under_test  # noqa: E402
from test_1_9_0_7_decide_busy_ends import *  # noqa: E402,F401,F403


def test_the_copy_under_test_is_agent_zeros():
    assert Path(decide_under_test.D.__file__).resolve() == COPY.resolve()
