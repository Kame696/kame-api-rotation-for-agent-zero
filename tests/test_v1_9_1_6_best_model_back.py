"""1.9.1.6: Agent Zero runs the core's best-model-back tests against its own copy, ``kame_decide.py``.

The tests are Hermes' ``tests/test_1_9_1_6_best_model_back.py`` (the model that mostly answers is asked again within ten seconds
while the reply hangs on one that mostly refuses); this shim points them at this port's copy. Skipped when the Hermes tests are not
beside this port (a public clone of Agent Zero's repository).
"""
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
COPY = HERE.parent / "kame_decide.py"
HT = HERE.parents[2] / "hermes" / "tests"
os.environ["KAME_DECIDE_UNDER_TEST"] = str(COPY)
if not (HT / "test_1_9_1_6_best_model_back.py").is_file():
    pytest.skip("the Hermes port's tests are not beside this one", allow_module_level=True)
sys.path.insert(0, str(HT))
import decide_under_test  # noqa: E402
from test_1_9_1_6_best_model_back import *  # noqa: E402,F401,F403


def test_the_copy_under_test_is_agent_zeros():
    assert Path(decide_under_test.D.__file__).resolve() == COPY.resolve()
