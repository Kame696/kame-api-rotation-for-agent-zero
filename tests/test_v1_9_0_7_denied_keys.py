"""1.9.0.7 (Hermes STATE 70): every key denied with one status ends the reply on a two-model chain of one provider.

A denied 403 is the core's CREDENTIAL: the call's "*" mark keeps that key off every model of the call, so the fallback
model is never asked with it. ``_kame_walk_hopeless`` counted denials per (model, key): on a two-model chain the
fallback's keys were never denied, nothing ended the reply, and it waited for ever (Hermes
test_1_8_2_7_review_fixes::test_H1). A denial now counts for the key on every model."""
from __future__ import annotations

import sys
import types

if not any(name in sys.modules for name in ("test_v1_8_1_1_reliability", "tests.test_v1_8_1_1_reliability")):
    import test_v1_8_1_1_reliability  # noqa: F401
import kame_engine as K

KEYS = ("AIzaSyDEN0", "AIzaSyDEN1", "AIzaSyDEN2")
M38, M37 = "gemini/gemini-3.8-flash", "gemini/gemini-3.7-flash"


class _Ledger:
    def missing_until(self, entry):
        return 0.0


class _Call:
    def refused_entries(self):
        return set()


def _entries():
    return [types.SimpleNamespace(identity=M38, keys=list(KEYS)), types.SimpleNamespace(identity=M37, keys=list(KEYS))]


def test_every_key_denied_on_the_first_model_ends_a_two_model_chain():
    denied = {(M38, k): 403 for k in KEYS}
    assert K._kame_walk_hopeless(_Call(), _entries(), _Ledger(), set(), denied) == "every key refused this model"


def test_one_key_not_yet_denied_keeps_the_reply_going():
    denied = {(M38, k): 403 for k in KEYS[:2]}
    assert K._kame_walk_hopeless(_Call(), _entries(), _Ledger(), set(), denied) is None


def test_two_statuses_end_it_as_one_does():
    # until 1.9.1.5 this said "not one refusal": the reply then waited for ever with nothing asked, for a denied key is
    # never asked again in its reply (review of 1.9.1.6, A2). The keys and refusals are the same; what is promised changed.
    denied = {(M38, KEYS[0]): 403, (M38, KEYS[1]): 403, (M37, KEYS[2]): 401}
    assert K._kame_walk_hopeless(_Call(), _entries(), _Ledger(), set(), denied) == "every key refused this model"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
