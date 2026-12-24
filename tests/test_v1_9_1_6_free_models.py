"""1.9.1.6, section 7: a key's free models and its paid ones are not counted together.

OpenRouter and NagaAI give every key a daily number of requests to the models whose id ends in ``:free``, and take paid
models from the credit. Their pages: past the free day "switch to the paid variant of the model, which has no
platform-level request cap" (https://openrouter.ai/docs/api_reference/limits.md); past the credit "Requests to free models
still go through" (https://docs.naga.ac/api-reference/rate-limits.md). Since 1.8 KAME rested the whole key for both, up to an
hour, so a paid model on the same key was never asked. The same cases in Hermes: test_1_9_1_6_free_models.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_v1_9_1_6_key_order import K, Pool  # noqa: E402

D = K._KD
NINE_HOURS = 9 * 3600.0
KEY = {"now": "k0"}


@pytest.fixture(autouse=True)
def a_key_of_its_own(request):
    """A rest is kept on disk and read back by the next case: each case has its own key."""
    KEY["now"] = "key-" + request.node.name


def resting(pool, model):
    key = KEY["now"]
    identity = pool._known(model, [key])           # it takes the lock itself
    with K._KAME_LOCK:
        state = K._get_identity_state(identity, [key])
    return float(state["keys"][key]["sick_until"]) > K.time.time()


def free_day_over(pool, model="meta/llama:free"):
    key = KEY["now"]
    K._mark_key_health(pool._known(model, [key]), key, False, NINE_HOURS, "daily", sized_by="provider", scope="account")


def money_gone(pool, model):
    key = KEY["now"]
    K._mark_key_health(pool._known(model, [key]), key, False, 3600.0, "insufficient_quota", scope="account")


def seen(pool, *models):
    for model in models:
        pool._known(model, [KEY["now"]])


def test_a_free_day_that_is_over_rests_the_keys_free_models_only():
    pool = Pool("openrouter")
    seen(pool, "qwen/coder:free", "qwen/coder")
    free_day_over(pool)
    assert resting(pool, "meta/llama:free") and resting(pool, "qwen/coder:free")
    assert not resting(pool, "qwen/coder")


def test_credit_that_is_gone_rests_the_keys_paid_models_only():
    pool = Pool("openrouter")
    seen(pool, "qwen/coder:free", "openai/gpt")
    money_gone(pool, "qwen/coder")
    assert resting(pool, "qwen/coder") and resting(pool, "openai/gpt")
    assert not resting(pool, "qwen/coder:free")


def test_an_account_below_zero_rests_both_once_both_said_so():
    """OpenRouter refuses free models too when the balance is negative: the free one says it itself."""
    pool = Pool("openrouter")
    seen(pool, "qwen/coder:free", "openai/gpt")
    money_gone(pool, "openai/gpt")
    money_gone(pool, "meta/llama:free")
    assert resting(pool, "openai/gpt") and resting(pool, "qwen/coder:free")


def test_a_paid_answer_does_not_wake_the_free_models():
    pool = Pool("openrouter")
    seen(pool, "qwen/coder:free")
    free_day_over(pool)
    pool.answer("openai/gpt", KEY["now"])
    assert resting(pool, "qwen/coder:free")


def test_a_provider_with_no_free_ids_is_as_it_was():
    pool = Pool("openrouter")
    seen(pool, "b")
    money_gone(pool, "a")
    assert resting(pool, "b")


def test_the_rest_kept_on_disk_is_the_free_models_too():
    """A restart brings the rest back for the free models of the key, and for no other."""
    J = K._KJ
    if J is None or J.data_dir() is None:
        pytest.skip("no data folder in this run")
    pool = Pool("openrouter")
    free_day_over(pool)
    K._kame_journal_drain()
    assert (J.hold_for("openrouter:qwen/coder:free", KEY["now"]) or {}).get("account")
    assert not (J.hold_for("openrouter:qwen/coder", KEY["now"]) or {}).get("account")


@pytest.mark.parametrize("entry, group", [
    ("openrouter:meta/llama:free", "openrouter:free"), ("openrouter:meta/llama:free:global", "openrouter:free"),
    ("openrouter:meta/llama", "openrouter"), ("nagaai:x:FREE", "nagaai:free"), ("acme:free-model", "acme"),
    ("acme:model-free", "acme"), ("ollama:free", "ollama"), ("bare", "bare")])
def test_who_pays_for_a_model(entry, group):
    assert D.paid_from(entry) == group
