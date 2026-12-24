"""1.9.1.6, section 7: how far a limit reaches, read from the provider's own words (Hermes: test_1_9_1_6_quota_reach.py).

A refusal can cover one model, or every model of the key. Money that was gone on the whole account rested one model (the
key's other models were then asked for nothing), and one model's free trial rested the whole key. The rows are the
providers' documents and the pages read on 2026-12-22, each run through the carousel's own path in the two shapes an
error can arrive in, and graded on what the engine was told.
"""
from __future__ import annotations

import importlib.util
import json
import time
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("a0_1916_gate", ROOT / "tools" / "provider_doc_gate.py")
assert spec is not None and spec.loader is not None
G = importlib.util.module_from_spec(spec)
sys.modules["a0_1916_gate"] = G
spec.loader.exec_module(G)
K = G.load_engine()
import kame_evidence as KE  # noqa: E402
import kame_quirks as Q  # noqa: E402  (the engine's folder is on the path once it is loaded)

#: The account is out of money, or its plan is over: no model of that key can answer.
MONEY = [
    "doc-xai-403-credits-exhausted", "doc-baidu-403-account-overdue", "doc-baidu-403-coding-plan-subscription-problem",
    "doc-volcano-ark-403-account-overdue", "doc-novita-403-not-enough-balance", "doc-fireworks-412-account-suspended",
    "doc-upstage-403-key-not-allowed", "doc-upstage-403-studio-quota", "doc-upstage-429-usage-limit-exceeded",
    "doc-venice-401-inactive-pro-key", "doc-vercel-403-customer-verification", "doc-watsonx-403-token-quota-reached",
    "doc-baichuan-nostatus-insufficient-balance", "an-spend-cap",
    # read on 2026-12-22: the providers both apps offer that nobody had read, and the ones misread
    "zai-no-balance", "zai-plan-expired", "zai-enterprise-expired", "kimi-no-balance", "kimi-no-token-quota",
    "alibaba-arrears", "minimax-no-balance", "minimax-no-credit",
]
#: A counter the provider says is the account's or the key's.
WHOLE_KEY = [
    "doc-bedrock-400-service-quota-exceeded", "doc-bedrock-429-throttling-generic",
    "doc-cloudflare-429-3036-daily-neurons", "doc-cloudflare-429-4006-daily-neurons",
    "doc-ollama-cloud-429-session-usage-limit", "doc-kilocode-429-free-models-per-ip",
    "doc-baidu-429-user-qps-rate-limit-exceeded", "doc-baidu-429-coding-plan-quota-exceeded",
    "doc-cohere-429-trial-key-per-minute", "doc-cohere-429-trial-token-per-minute",
    "doc-ai-horde-429-too-many-prompts-concurrency", "doc-venice-429-error-budget-429", "or-in-flight", "or-free-day",
    "zai-5h", "zai-week", "zai-fair-use", "zai-5h-no-balance", "zai-7d-spend-limit", "kimi-concurrency", "kimi-rpm",
    "kimi-tpm", "kimi-tpd", "minimax-5h", "pplx-requests", "naga-free-day", "naga-concurrency", "newapi-requests",
    "newapi-total", "aion-usage", "commandcode-5h", "doc-tokenrouter-429-rate-limit-with-retry-after",
    "doc-cloudflare-429-3021-per-minute", "doc-perplexity-429-rate-limit-analytics",
]
#: One model's allowance: the key's other models go on.
ONE_MODEL = [
    "doc-volcano-ark-429-free-trial-quota-exceeded", "doc-qwen-oauth-403-free-tier-only-exhausted-403",
    "doc-tencent-tokenhub-402-free-quota-exhausted-402", "oa-rpm-model-named", "groq-day-model-named", "an-org-minute",
    "zai-rate", "zai-overloaded", "zai-model-not-in-plan", "alibaba-rate", "alibaba-tokens-a-minute",
    "alibaba-tokens-a-minute-as-openai", "alibaba-free-tier-only", "alibaba-free-quota-over", "azure-rate",
    "minimax-rate", "minimax-model-not-in-plan", "minimax-high-load", "pplx-tokens", "pplx-overloaded",
    "commandcode-org-cap", "gigachat-402", "sambanova-rate",
]


@pytest.fixture(scope="module", params=["sdk", "litellm"])
def graded(request, tmp_path_factory):
    wanted = {*MONEY, *WHOLE_KEY, *ONE_MODEL}
    lines = [line for key in sorted(G.KEYS_DIR.glob("*.jsonl")) for line in key.read_text(encoding="utf-8").splitlines()
             if line.strip() and json.loads(line)["shape_id"] in wanted]
    path = tmp_path_factory.mktemp("reach") / "key.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    report, _tally = G.evaluate([path], shape=request.param)
    return {row["shape_id"]: row for row in report}


@pytest.mark.parametrize("shape", ["sdk", "litellm"])
def test_the_documented_limits_read_on_2026_12_22_are_read(shape, monkeypatch):
    # two of them name a date ("Resets at 2026-12-25 03:15:00"): read as on the day the pages were, whatever today is
    monkeypatch.setattr(time, "time", lambda: 1798027200.0)      # 2026-12-23 12:00 UTC, 39 h before it
    # family: Z.AI's spent week and month are read as a spent allowance (the same key, the same hour), by design
    _report, tally = G.evaluate([G.KEYS_DIR / "official-1916.jsonl"], shape=shape)
    assert [tally[(field, "agree")] for field in ("family", "action", "scope")] == [61, 63, 58], dict(tally)


@pytest.mark.parametrize("shape", MONEY)
def test_no_money_left_rests_the_whole_key(graded, shape):
    assert graded[shape]["kind"] == "insufficient_quota"
    assert graded[shape]["produced"]["scope"] == "account"


@pytest.mark.parametrize("shape", WHOLE_KEY)
def test_a_limit_the_provider_calls_the_keys_is_the_keys(graded, shape):
    assert graded[shape]["produced"]["scope"] == "account"


@pytest.mark.parametrize("shape", ONE_MODEL)
def test_a_limit_of_one_model_leaves_the_others_free(graded, shape):
    assert graded[shape]["produced"]["scope"] == "model"


def test_a_budget_held_by_running_requests_is_a_short_wait(graded):
    """OpenRouter, 402 with ``Retry-After``: 1.9.1.5 did not read the wait."""
    row = graded["or-in-flight"]
    assert row["kind"] != "insufficient_quota" and row["hold_s"] == pytest.approx(10, abs=1)


@pytest.mark.parametrize("text", [
    "Rate limit exceeded for model gemini-4-hydrogen",
    "Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_x` on tokens per minute",
    "Rate limit reached for gpt-5 in organization org-x on requests per min (RPM): Limit 500",
    "You have exceeded the quota for the claude-sonnet-5 model",
    "Usage limit for this model reached",
])
def test_the_refusal_names_the_model(text):
    assert Q.quota_reach("rate_limit", "", text, None) == "per_model"
    assert Q.quota_reach("rate_limit", "account", text, None) == "per_model"


@pytest.mark.parametrize("text", [
    "Too Many Requests",
    "Rate limit exceeded",
    "Rate limit exceeded. Upgrade for model access.",
    "This request would exceed your organization's rate limit of 50 requests per minute",
    "Resource has been exhausted (e.g. check quota).",
])
def test_silence_is_never_turned_into_a_reach(text):
    assert Q.quota_reach("rate_limit", "", text, None) == ""


def test_only_a_counter_or_money_has_a_reach():
    for kind in ("server", "timeout", "denied", "other", "auth"):
        assert Q.quota_reach(kind, "", "You have reached your session usage limit", None) == ""


def test_money_named_for_one_model_only_by_its_free_allowance():
    assert Q.quota_reach("insufficient_quota", "", "Insufficient credits for model gpt-5", None) == "account"
    assert Q.quota_reach("insufficient_quota", "account", "The free tier of the model has been exhausted.", None) == "per_model"


class _FromLiteLLM(Exception):
    """An error LiteLLM builds itself: its request is an address it made up (captured from LiteLLM, 2026-12-22)."""


_FromLiteLLM.__module__ = "litellm.exceptions"
SAMBANOVA = {"error": {"message": "Rate limit exceeded.", "type": "insufficient_quota", "code": "insufficient_quota"}}
SPEND_CAP = {"type": "error", "error": {"type": "rate_limit_error", "message": "Request declined",
                                        "details": {"error_code": "enforced_spend_limit_reached"}}}


def _asked(url):
    return type("Request", (), {"url": url})()


def _as_litellm(body, url, status=429, before=None):
    """RateLimitError (an address of Vertex) <- the provider class (docs.litellm.ai) <- httpx's error (the real address)."""
    text = json.dumps(body)
    real = type("HTTPStatusError", (Exception,), {})(text)
    real.request, real.response, real.__context__ = _asked(url), type("R", (), {"status_code": status, "request": _asked(url)})(), before
    middle = _FromLiteLLM(text)
    middle.status_code, middle.request, middle.__cause__ = status, _asked("https://docs.litellm.ai/docs"), real
    outer = _FromLiteLLM(f"litellm.RateLimitError: XException - {text}")
    outer.status_code, outer.request, outer.__cause__ = status, _asked("%20https://cloud.google.com/vertex-ai/"), middle
    if "type" not in body:
        outer.body = body["error"]                          # the OpenAI client hands over the inner part only
    outer.response = type("R", (), {"status_code": status, "text": "", "headers": {}, "request": outer.request})()
    return outer


def test_the_address_is_the_providers_not_the_one_litellm_makes_up():
    """The rules that depend on the route never held in Agent Zero's real use: LiteLLM's error names another address."""
    judged = K._KE.judge(_as_litellm(SAMBANOVA, "https://api.sambanova.ai/v1/chat/completions"), now=0.0)
    assert (judged.family, judged.scope) == ("throttle", "per_model")
    alibaba = {"error": {**SAMBANOVA["error"], "message": "You exceeded your current quota, please check your plan and billing details."}}
    judged = K._KE.judge(_as_litellm(alibaba, "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions"), now=0.0)
    assert judged.family == "throttle"
    judged = K._KE.judge(_as_litellm(SPEND_CAP, "https://api.anthropic.com/v1/messages"), now=0.0)
    assert (judged.window, judged.scope) == ("per_month", "account")


def test_a_code_means_that_only_at_the_address_that_documents_it():
    """OpenAI's same word is no credit; a proxy repeating Anthropic's proves nothing (Hermes: test_v1_7_0_7_monthly_scope)."""
    assert K._KE.judge(_as_litellm(SAMBANOVA, "https://api.openai.com/v1/chat/completions"), now=0.0).family == "billing"
    for url in ("https://proxy.invalid/v1/messages", "https://api.anthropic.com/v1/messages/count_tokens",
                "https://api.anthropic.com.evil.invalid/v1/messages"):
        assert K._KE.judge(_as_litellm(SPEND_CAP, url), now=0.0).window != "per_month"


def test_an_earlier_refusal_never_lends_its_address():
    """The next request can fail while the last one is being handled; Python then chains the two."""
    earlier = _as_litellm(SAMBANOVA, "https://api.sambanova.ai/v1/chat/completions")
    now = _as_litellm(SAMBANOVA, "https://api.openai.com/v1/chat/completions", before=earlier)
    assert K._KE.judge(now, now=0.0).family == "billing"


def test_a_chain_that_turns_on_itself_ends():
    loop = _FromLiteLLM("x")
    loop.__context__, loop.request = _FromLiteLLM("y"), _asked("https://docs.litellm.ai/docs")
    loop.__context__.__context__ = loop
    assert K._KE.api_surface(loop) == ""


@pytest.mark.parametrize("shape", ["zai-5h", "zai-5h-no-balance", "kimi-tpd", "minimax-5h", "aion-usage", "commandcode-5h",
                                   "alibaba-tokens-a-minute", "alibaba-tokens-a-minute-as-openai", "sambanova-rate"])
def test_a_wait_is_not_read_as_no_money(graded, shape):
    assert graded[shape]["kind"] != "insufficient_quota"


@pytest.mark.parametrize("shape", ["alibaba-free-tier-only", "alibaba-free-quota-over", "commandcode-org-cap", "gigachat-402"])
def test_one_models_money_is_money_and_only_that_models(graded, shape):
    assert graded[shape]["kind"] == "insufficient_quota" and graded[shape]["produced"]["scope"] == "model"


def test_a_day_of_tokens_is_a_day_and_a_web_servers_name_is_not(graded):
    assert graded["kimi-tpd"]["produced"]["window"] == "per_day"
    assert KE.detect_window("Too many requests. <address>Apache httpd</address>") != "per_day"


@pytest.mark.parametrize("text", ["\u65e5\u6d41\u63a7\u8d85\u9650", "\u5e76\u53d1\u6d41\u63a7\u8d85\u9650",
                                  "\u7528\u6237\u6d41\u91cf\u53d7\u9650"])
def test_iflyteks_own_words_are_a_limit_of_the_key(text):
    assert Q.reinterpret(None, "other", text, None) == "per_minute"
    assert Q.quota_reach("per_minute", "unknown", text, None) == "account"


@pytest.mark.parametrize("url,surface", [
    ("https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "alibaba_chat"),
    ("https://dashscope.aliyuncs.com/compatible-mode/v1", "alibaba_chat"),
    ("https://coding-intl.dashscope.aliyuncs.com/v1", "alibaba_chat"),
    ("https://coding.dashscope.aliyuncs.com/v1", "alibaba_chat"),
    ("https://ws-1.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1", "alibaba_chat"),
    ("https://api.z.ai/api/coding/paas/v4", "zai_chat"), ("https://open.bigmodel.cn/api/paas/v4", "zai_chat"),
    ("https://open.bigmodel.cn/api/coding/paas/v4", "zai_chat"), ("https://api.giga.chat/v1", "gigachat_chat"),
    ("https://api.giga.chat/api/v1", "gigachat_chat"),
    ("https://gigachat.devices.sberbank.ru/api/v1", "gigachat_chat"),
    ("https://maas.aliyuncs.com.example.org/compatible-mode/v1", ""),
])
def test_a_code_that_means_that_only_at_an_address_is_read_at_all_its_addresses(url, surface):
    error = RuntimeError("refused")
    error.request = types.SimpleNamespace(url=url + "/chat/completions")
    assert (KE.api_surface(error) or "") == surface
