"""Meanings that live in a status or a phrase the generic tables missed (1.8.2.7).

R01 is closed: **no decision branches on provider identity.** Every rule below
reads the response only - a status code's HTTP meaning, a structured code, the
provider's own words - and none of them looks at who sent it. (An earlier draft
of this module keyed rules on provider names; that broke R01 and was removed
the same day: `decisions/0026`.) Where only the sender's name could tell two
meanings apart, nothing is taught and the case is listed in
`04_plugins/kame/providers/UNTEACHABLE.md`.

Each rule comes from rows of the independent answer key
(``research/1.8.2.7/expected/*.jsonl``); the row ids are named at each rule.

``reinterpret`` answers only when it is SURE, and only ever moves a kind to a
gentler or a more accurate one. It never invents a number: the rest that goes
with the new kind is the one the rest of the plugin already uses for it.
"""
from __future__ import annotations

import ast
import json
import re
from typing import Any, Callable, Dict, Optional

_I = re.IGNORECASE

#: The provider is at capacity / its queue is full / demand is too high. The key
#: is fine and another moment answers; it is not a spent counter.
#: Rows: doc-mistral-429-service-tier-capacity-3505, doc-sambanova-429-queue-full,
#: doc-cloudflare-429-3040-capacity, doc-cerebras-429-queue-exceeded,
#: doc-chutes-429-infra-overload.
_CAPACITY = re.compile(
    r"service[\s_-]*tier[\s_-]*capacity|queue[\s_-]*(is[\s_-]*)?(full|exceeded)"
    r"|capacity[\s_-]*(temporarily[\s_-]*)?exceeded|experiencing[\s_-]*high[\s_-]*traffic"
    r"|(at|reached)[\s_-]*(its[\s_-]*)?maximum[\s_-]*capacity",
    _I,
)

#: "Function '<id>': Not found for account '<id>'" - this account may not use
#: that function; another key (account) may. Row:
#: doc-nvidia-404-function-not-found-for-account.
_NOT_FOUND_FOR_ACCOUNT = re.compile(r"not[\s_-]*found[\s_-]*for[\s_-]*account", _I)

#: A 4xx that says the plan / role / tier does not include the model. Rows:
#: doc-hyperbolic-401-role-required, doc-cloudflare-403-5035-paid-plan,
#: doc-vercel-403-free-tier-model.
_PLAN_REQUIRED = re.compile(
    r"requires?\s+(a\s+|an\s+)?(role|plan|paid|pro\b|subscription|upgrade)"
    r"|upgrade\s+(your\s+)?(plan|account)"
    r"|not\s+available\s+(on|for|in)\s+(the\s+)?free\s+(plan|tier)"
    r"|only\s+available\s+to\s+(pro|paid|premium|subscribers)",
    _I,
)

#: The account is out of money, said in words (not 402). Rows:
#: doc-novita-403-not-enough-balance, doc-fireworks-412-account-suspended.
_NOT_ENOUGH_BALANCE = re.compile(r"not[\s_-]*enough[\s_-]*balance|insufficient[\s_-]*balance", _I)
_SUSPENDED_FOR_SPEND = re.compile(
    r"suspended[^.]{0,120}(spending|billing|invoice|payment)", _I
)

#: A "quota" error that names a per-minute / concurrency counter in its own
#: words: a throttle, not an empty balance. Rows: doc-scaleway-429-*.
_PER_MINUTE_QUOTA = re.compile(
    r"(requests?|tokens?)\s+per\s+minute|concurrent\s+requests|per[\s-]*minute\s+(quota|limit)", _I
)

#: A 429 that is really a refused model, not a counter. Row:
#: doc-chutes-429-invalid-free-model.
_INVALID_FREE_MODEL = re.compile(r"invalid\s+free\s+model", _I)

#: Words that say the KEY is bad that the carousel's own tables do not carry.
#: Rows: doc-baseten-403-authentication-failed, doc-novita-403-invalid-api-key.
#: ("authorization failed" is a permission, NVIDIA's 403, and is not here.)
_BAD_KEY_WORDS = (
    "authentication failed", "api key not provided", "authentication error",
    "invalid credentials", "not authenticated",
)

#: A server status that carries a request-fault code: the request is what is wrong.
#: Row: doc-cometapi-500-invalid-request-as-500. 1.9.1.6: or that says the model cannot take the picture: read as an
#: overloaded model, it was asked again for ever. llama.cpp's server answers 500 (its issue 33823), Ollama too (10218).
_REQUEST_FAULT_CODE = re.compile(
    r"""["']code["']\s*:\s*["']invalid_request["']"""
    r"|\b(?:image|audio|video)\s+input\s+is\s+not\s+supported|missing\s+data\s+required\s+for\s+image\s+input"
    r"|\bsupport\s+(?:image|audio|video)\s+input|\bnot\s+a\s+multimodal\s+model", _I)

#: More money-in-words: a credit cap and prepaid-currency shortfalls. Rows:
#: doc-nagaai-403-credit-limit-exceeded, doc-ai-horde-403-kudos-upfront.
_CREDIT_WORDS = re.compile(r"openrouter_guardrail_budget|budget\s+limit\s+exceeded|credit[\s_-]*limit[\s_-]*exceeded|kudos[\s_-]*upfront|not[\s_-]*enough[\s_-]*kudos", _I)

#: A content / safety refusal: the REQUEST is what was refused. Rows:
#: doc-nagaai-403-inappropriate-content, doc-zenmux-403-safety-check-failed.
_CONTENT_REFUSED = re.compile(r"inappropriate[\s_-]*content|safety[\s_-]*check[\s_-]*failed", _I)

#: A refused model by the plan's own structured reason. Row: doc-nous-429-welcome-model-not-free.
#: 1.9.1.6: minimax-model-not-in-plan ("your current token plan not support model").
_MODEL_NOT_FREE = re.compile(r"model[\s_-]*not[\s_-]*free|plan\s+(?:does\s+)?not\s+support\s+(?:(?:this|the)\s+)?model", _I)

#: 1.9.1.6: no money, filed under 429 (minimax-no-balance, minimax-no-credit). A text that says when the limit comes
#: back is a wait whatever else it says: "Insufficient balance for extra usage. Resets at ..." (zai-5h-no-balance).
_NO_MONEY_429 = re.compile(r"insufficient[\s_-]*(?:balance|credits?)\b(?!.*\bresets?\s+(?:at|in|on)\b)", _I | re.S)
#: 1.9.1.6: iFlytek's own words, "flow control over the limit" and "user traffic limited": each counted per app id.
#: Rows: doc-iflytek-nostatus-code-10007, 11201, 11202, 11203.
_FLOW_LIMIT = re.compile("\u6d41\u63a7\u8d85\u9650|\u7528\u6237\u6d41\u91cf\u53d7\u9650")

#: The credential, said in words the table did not carry. Rows:
#: doc-copilot-400-bad-request-missing-authorization, doc-nous-x-invalid-jwt-expired-session.
_MISSING_AUTH = re.compile(r"missing\s+required\s+authorization|invalid\s+jwt|jwt\s+expired", _I)

#: Nobody can serve this model right now, said by the router/worker pool itself.
#: Rows: doc-zenmux-502-no-provider-available, doc-tokenrouter-503-no-available-channel,
#: doc-ai-horde-400-no-valid-workers, doc-ai-horde-410-request-expired.
_NO_SERVER_FOR_MODEL = re.compile(
    r"no[\s_-]*provider[\s_-]*available|no[\s_-]*available[\s_-]*channel"
    r"|no[\s_-]*active[\s_-]*worker|NoValidWorkers|RequestExpired|ModelNotReadyException"
    r"|not\s+ready\s+to\s+serve\s+inference|maintenance\s*mode", _I)      # 1.9.1.6: doc-ai-horde-400-maintenance-mode

#: AWS error names, which botocore puts in the message ("An error occurred
#: (ThrottlingException) when calling ...") whatever the HTTP status says: Bedrock
#: files throttling under 400 and 429 alike. Rows: doc-bedrock-*.
_AWS_THROTTLE = re.compile(r"ThrottlingException|TooManyRequestsException|ServiceQuotaExceededException", _I)
#: A throttle that names a day (Bedrock "Too many tokens per day"): not a per-minute one.
_PER_DAY = re.compile(r"per\s+day|daily", _I)
_AWS_BAD_KEY = re.compile(
    r"UnrecognizedClientException|InvalidClientTokenId|ExpiredTokenException|SignatureDoesNotMatch"
    r"|security\s+token\s+included\s+in\s+the\s+request\s+is\s+invalid", _I)
_AWS_DENIED = re.compile(r"AccessDeniedException|NotAuthorized|use\s+case\s+details\s+have\s+not\s+been\s+submitted", _I)
_AWS_MODEL_FAULT = re.compile(r"ModelErrorException|ModelStreamErrorException|ModelTimeoutException|ServiceUnavailableException|InternalServerException", _I)

#: More money, in words or structured codes. Rows: doc-xai-403-credits-exhausted,
#: doc-upstage-401-api-key-blocked, doc-upstage-403-key-not-allowed,
#: doc-upstage-403-studio-quota, doc-upstage-429-usage-limit-exceeded,
#: doc-venice-401-inactive-pro-key, doc-commandcode-na-usage-exceeded.
#: 1.9.1.6: "usage limit exceeded" is a wait in MiniMax's plan window (2056) and in Aion's "... for your account"
#: (rows minimax-5h, aion-usage); the cap an organization sets for one model is money (commandcode-org-cap).
_MONEY_WORDS = re.compile(
    r"used\s+all\s+available\s+credits|monthly\s+spending\s+limit"
    r"|api[\s_-]*key[\s_-]*is[\s_-]*(blocked|not[\s_-]*allowed)"
    r"|studio[\s_-]*subscription[\s_-]*quota[\s_-]*exceeded"
    r"|usage[\s_-]*limit[\s_-]*exceeded(?!\s*\(2056\)|\s+for\s+your\s+account)"
    r"|spending\s+limit\s+your\s+organi[sz]ation\s+set\s+for|subscription\s+is\s+inactive", _I)
# NOT taught: "You have reached your <window> usage limit". Ollama Cloud says it for
# a rolling session throttle (rest, rotate); CommandCode says it for a spent
# allowance. Same words, opposite meaning: only the sender's name tells them apart.

#: Batch D (Baidu, Volcano Ark, NAVER, Alibaba): structured codes / words that are
#: unambiguous on their own. Rows: doc-baidu-403-account-overdue,
#: doc-volcano-ark-403-account-overdue, doc-baidu-403-coding-plan-subscription-problem,
#: doc-volcano-ark-429-free-trial-quota-exceeded.
_MONEY_WORDS_2 = re.compile(
    r"account[\s_-]*overdue|overdue\s+(balance|account)|coding[\s_-]*plan[\s_-]*subscription"
    r"|exhausted\s+its\s+free\s+trial\s+quota|token[\s_-]*quota[\s_-]*reached"
    # 1.9.1.6: doc-baichuan-nostatus-insufficient-balance, alibaba-free-quota-over
    r"|insufficient\s+account\s+balance|free\s+allocated\s+quota\s+exceeded", _I)
#: The REQUEST was refused (safety filter, model switched off). Rows:
#: doc-baidu-403-system-unsafe-content, doc-baidu-403-model-offline.
_REQUEST_REFUSED = re.compile(r"system[\s_-]*unsafe|unsafe[\s_-]*request|model[\s_-]*offline|content\s+of\s+\S+\s+field\s+is\s+invalid", _I)
#: This key/account may not use this model or endpoint. Rows: doc-baidu-401-invalid-appid,
#: doc-baidu-401-invalid-model-or-no-access, doc-volcano-ark-400-closed-endpoint,
#: doc-volcano-ark-404-model-not-open, doc-naver-clova-401-no-subscription-history.
_ENTITLEMENT = re.compile(
    r"invalid[\s_-]*appid|no\s+permission\s+to\s+use|ClosedEndpoint|ModelNotOpen"
    r"|no\s+subscription\s+request\s+history|not\s+included\s+in\s+your\s+(?:\w+\s+)?plan"     # doc-zenmux-404-*
    # OpenAI's 403s, filed under model_not_found (community.openai.com/t/1255093, /t/1366731): a key of another project may
    r"|project\s+\S+\s+does\s+not\s+have\s+access\s+to\s+model|organization\s+must\s+be\s+verified", _I)
#: 1.9.1.6: a denial whose own words are about the model (or NVIDIA's function): the key keeps working on the others.
#: A bare "Forbidden" names nothing and stays the key's; so do "any models", "our models" and the name of a permission
#: ("Missing scopes: model.request"), which every model would answer alike.
_ONE_MODEL_DENIED = re.compile(r"(?<![\w.-])model\b(?!\.\w)|ModelNotOpen|ClosedEndpoint"
                               r"|not[\s_-]*found[\s_-]*for[\s_-]*account", _I)
# NOT taught: "The model X does not exist or you do not have access to it" is OpenAI's
# own model_not_found sentence (a typo in the model id): a request fault, and it must
# keep ending the turn (review B1, 2026-10-16).
#: A 429 that is the model loading or the service saturated: not a counter.
#: Rows: doc-volcano-ark-429-model-loading, doc-baidu-429-coding-plan-cluster-high-demand,
#: doc-tencent-tokenhub-429-upstream-rate-limit-429006, minimax-high-load.
_SATURATED = re.compile(
    r"ModelLoadingError|currently\s+being\s+loaded|experiencing\s+high\s+demand|busy\s+or\s+has\s+reached\s+its\s+capacity"
    r"|currently\s+under\s+high\s+load", _I)
#: What a 429 says that is not "wait for the counter", in the order it is asked.
_SAID_ON_429 = ((_SATURATED, "server"), (_CREDIT_WORDS, "billing"), (_NO_MONEY_429, "billing"), (_MODEL_NOT_FREE, "denied"))

#: A local server (Ollama, LM Studio, llama.cpp, vLLM) that has no model ready:
#: nothing loaded, not enough memory to load it. Rows: doc-lmstudio-*, doc-local-500-ollama-*,
#: doc-local-503-llamacpp-loading-model.
_LOCAL_NOT_READY = re.compile(
    r"no\s+models?\s+loaded|insufficient\s+(system\s+)?memory|failed\s+to\s+load\s+(the\s+)?model"
    r"|requires\s+more\s+system\s+memory|model\s+failed\s+to\s+load", _I)
#: The prompt does not fit the context window the server was started with:
#: the REQUEST is too big, whatever status the server dressed it in.
#: Rows: doc-local-500-llamacpp-context-exceeded-mid-decode, doc-lmstudio-nostatus-context-size-exceeded.
_CONTEXT_OVERFLOW = re.compile(
    r"context\s+size\s+has\s+been\s+exceeded|exceeds?\s+the\s+(available\s+)?context\s+(size|length|window)", _I)

_CLOSED_DOOR_503 = re.compile(
    r"""["']code["']\s*:\s*["']maintenance["']|no[\s_-]*instances[\s_-]*available|no[\s_-]*available[\s_-]*endpoints|temporarily\s+offline|loading\s+model|model\s+is\s+(still\s+)?loading""",
    _I,
)


#: What is read of a refusal and of its body: a provider says what it refused at the start; a page of HTML or a word of
#: 60,000 letters would hold the whole app while it is searched (1.9.1.6).
_READ_CHARS = 4000


def _text(message: Any, body: Any) -> str:
    try:
        body_text = body if isinstance(body, str) else json.dumps(body, default=str)
    except Exception:
        body_text = str(body)
    return f"{str(message or '')[:_READ_CHARS]} {str(body_text or '')[:_READ_CHARS]}"


# Agent Zero port: the Hermes carousel's tables these two readers trust, copied
# (Hermes `core/carousel.py`). The Hermes module imports them from `.carousel`;
# there is no such module here, and an import that fails inside `reinterpret`
# would silently turn every 403 rule off.
INVALID_KEY_INDICATORS = (
    "api key not valid", "api key expired", "api_key_invalid", "api key not found",
    "invalid api key", "invalid_api_key", "please renew the api key",
    "invalid authentication", "incorrect api key", "key is invalid", "key is no longer valid",
)
CREDENTIAL_PROBLEM_INDICATORS = (
    "invalid token", "token is invalid or expired", "access token is invalid or expired",
)
REQUEST_CONTENT_BLOCK_INDICATORS = (
    "content_policy_violation", "content filter", "content_filter", "safety filter",
)
CONTENT_POLICY_INDICATORS = (
    "content_policy", "content policy", "content filter", "safety", "blocked by",
)


def _matches(text: str, indicators) -> bool:
    return any(indicator in text for indicator in indicators)


def names_bad_key(message: Any, body: Any) -> bool:
    """Agent Zero port: the words say the KEY is bad (for a status the engine
    would otherwise read as a refused pairing, e.g. a 403)."""
    return _names_a_credential_problem(_text(message, body))


def _names_a_credential_problem(text: str) -> bool:
    """The refusal itself says the KEY is bad (the words the carousel already trusts)."""

    lowered = text.lower()
    return bool(
        _matches(lowered, INVALID_KEY_INDICATORS)
        or _matches(lowered, CREDENTIAL_PROBLEM_INDICATORS)
        or any(word in lowered for word in _BAD_KEY_WORDS)
    )


def _names_a_request_block(text: str) -> bool:
    """The refusal says the REQUEST was blocked (safety / content filter): the carousel
    already ends the turn on these, so no quirk may turn one into a key problem."""

    lowered = text.lower()
    return bool(_matches(lowered, REQUEST_CONTENT_BLOCK_INDICATORS) or _matches(lowered, CONTENT_POLICY_INDICATORS))


def names_one_model(text: Any) -> bool:
    """A denial that says which model it is about (1.9.1.6). Never raises."""
    return bool(_ONE_MODEL_DENIED.search(str(text or "")))


def reinterpret(status: Optional[int], kind: str, message: Any, body: Any) -> Optional[str]:
    """A better kind for this failure (``denied``, ``billing``, ``server``,
    ``per_minute``), or ``None`` to leave it alone."""
    if kind == "revoked":
        return None  # the provider used the words "invalid api key": nothing outranks that
    text = _text(message, body)
    lowered = text.lower()
    if _AWS_BAD_KEY.search(text):
        return "auth"
    if _AWS_THROTTLE.search(text) and kind not in ("daily", "insufficient_quota") and not _PER_DAY.search(text):
        return "per_minute"
    if _AWS_DENIED.search(text):
        return "denied"
    if _AWS_MODEL_FAULT.search(text) and (status is None or status >= 400):
        return "server"
    if status in (None, 401, 402, 403, 412, 429) and (_MONEY_WORDS.search(text) or _MONEY_WORDS_2.search(text)):
        return "billing"
    if status in (400, 401, 403) and _REQUEST_REFUSED.search(text):
        return "request_fault"
    if status in (None, 400, 413, 422, 500) and _CONTEXT_OVERFLOW.search(text):
        return "request_fault"
    if status in (400, 401, 403, 404) and _ENTITLEMENT.search(text):
        return "denied"
    if status == 429:
        for words, said in _SAID_ON_429:
            if words.search(text):
                return said
    if status in (402, 403, 412) and _CREDIT_WORDS.search(text):
        return "billing"
    if _FLOW_LIMIT.search(text):
        return "per_minute"
    if status in (400, 403) and _CONTENT_REFUSED.search(text):
        return "request_fault"
    if status in (400, 401, None) and kind in ("other", "auth") and _MISSING_AUTH.search(text):
        return "auth"
    if status in (402, 403, 412) and (
        "customer_verification_required" in lowered
        or _NOT_ENOUGH_BALANCE.search(text)
        or (status in (403, 412) and _SUSPENDED_FOR_SPEND.search(text))
    ):
        # Money, said in words or in a structured type; waiting does not fix a
        # card or a balance.
        return "billing"
    if status == 429 and kind == "insufficient_quota" and _PER_MINUTE_QUOTA.search(text):
        return "per_minute"
    if status is not None and 500 <= status < 600 and _REQUEST_FAULT_CODE.search(text):
        return "request_fault"
    if status in (401, 403) and kind in ("auth", "server", "other") and _PLAN_REQUIRED.search(text):
        return "denied"
    if (status == 403 and kind in ("auth", "server") and not _names_a_credential_problem(text)
            and not _names_a_request_block(text)):
        # HTTP's own meaning (RFC 9110): 403 is "understood, and refused for
        # this caller", 401 is "credentials missing or wrong". A 403 that does
        # not say the key is bad is a refused model / plan / allowlist / org
        # policy, and three of those used to retire a healthy key (1.4.0).
        # Rows: doc-mistral-403-model-tier, doc-cloudflare-403-*,
        # doc-hetzner-403-*, doc-siliconflow-403-*, doc-vercel-403-*,
        # doc-kilocode-403-*, doc-pollinations-403-*, doc-cerebras-403-*,
        # doc-nvidia-403-*.
        return "denied"
    if status == 404 and _NOT_FOUND_FOR_ACCOUNT.search(text):
        return "denied"
    if status == 429 and kind == "per_minute" and _INVALID_FREE_MODEL.search(text):
        return "denied"
    if status == 429 and kind == "per_minute" and _CAPACITY.search(text):
        return "server"
    return None


# 1.9.1.6: how far a limit reaches, in the provider's own words. Silence stays silence (RULES P6).

#: The limit is one model's. Rows: groq-day-model-named, oa-rpm-model-named; "Rate limit exceeded for model X" is
#: what the owner's own Google refusals say.
_ONE_MODEL = re.compile(
    r"\bfor\s+(?:the\s+)?model\s*[:=]?\s*[`'\"\[(\\]*[\w./:-]{0,120}(?:\d|[-./:]\w)"
    r"|\bfor\s+(?:the\s+)?[`'\"\[(\\]*[\w./:-]{0,120}\d[\w./:-]{0,120}[`'\"\])\\]*\s+model\b"
    r"|\blimit\s+(?:reached|exceeded)\s+for\s+\S+\s+in\s+organi[sz]ation"
    r"|\b(?:limit|quota|allowance)\s+(?:of|for)\s+(?:the|this)\s+model\b"
    r"|user[\s_-]*model[\s_-]*rate[\s_-]*limit", _I)
#: Credits are the account's even when the sentence names the model that was asked; only a free allowance is given
#: model by model. Rows: doc-volcano-ark-429-free-trial-quota-exceeded,
#: doc-qwen-oauth-403-free-tier-only-exhausted-403, doc-tencent-tokenhub-402-free-quota-exhausted-402. The cap an
#: organization sets for one model is that model's too (commandcode-org-cap).
_ONE_MODELS_FREE_ALLOWANCE = re.compile(
    r"free\s+allocated\s+quota|spending\s+limit\s+your\s+organi[sz]ation\s+set\s+for|"
    r"free[\s_-]*(?:trial|tier|quota|allowance)\b[^.\n]{0,40}?\b(?:of|for)\s+(?:the|this)\s+(?:\[[^\]]{1,80}\]\s+)?(?:model|service)\b"
    r"|user[\s_-]*model[\s_-]*rate[\s_-]*limit", _I)
#: The limit is the key's or the account's. Rows: doc-bedrock-400-service-quota-exceeded,
#: doc-bedrock-429-throttling-generic, doc-baidu-429-*, doc-cohere-429-trial-*, doc-cloudflare-429-*-daily-neurons,
#: doc-ollama-cloud-429-session-usage-limit, doc-kilocode-429-free-models-per-ip, doc-venice-429-error-budget-429,
#: doc-ai-horde-429-too-many-prompts-concurrency. NOT here: "your organization's rate limit" (Anthropic says it of a
#: limit it counts per model).
_WHOLE_KEY = re.compile(
    r"service\s+quota\s+for\s+your\s+account|exceeding\s+the\s+account\s+quotas"
    r"|(?:limit|quota)\s+(?:exceeded\s+|reached\s+)?for\s+(?:your\s+account|(?:this|your)\s+api\s+key)"
    r"|limit\s+by\s+app\s*id|user[\s_-]*(?:global[\s_-]*|weekly[\s_-]*)?rate[\s_-]*limit|exceeded\s+user\s+limit"
    r"|(?:coding|token)[\s_-]*plan[^.\n]{0,20}?quota|\btrial[\s_-]*key\b|trial\s+token\s+rate\s+limit"
    r"|daily\s+free\s+allocation|reached\s+your\s+(?:[\w$./-]+\s+){0,3}usage\s+limit"
    r"|limit\s+exceeded\s+for\s+free\s+models|too\s+many\s+failed\s+attempts"
    # 1.9.1.6: naga-free-day, naga-concurrency; newapi-* (a gateway many resellers run: it counts per user);
    # minimax-5h; doc-cloudflare-429-3021-per-minute (per account and kind of task); iFlytek (_FLOW_LIMIT)
    r"|free\s+model\s+limit\s+reached|requests\s+from\s+this\s+account|reached\s+the\s+(?:total\s+)?request\s+limit:\s+maximum"
    # 1.9.1.8: naga-same-moment, anthropic-schema-compilation, or-guardrail-rate (research/1.9.2.0/moved_limits.py)
    r"|paid\s+requests\s+at\s+the\s+same\s+time|limit\s+for\s+schema\s+compilation|openrouter_guardrail_rate_limit"
    r"|usage\s+limit\s+exceeded\s*\(2056\)|inference\s+request\s+per\s+min\s+rate\s+reached|" + _FLOW_LIMIT.pattern, _I)
_COUNTED = frozenset({"daily", "per_minute", "rate_limit"})


#: The account a limit names, as OpenAI and Groq write it ("in organization org-x on requests per min").
_ACCOUNT_NAMED = re.compile(r"\borgani[sz]ation\s+[`'\"\\]*(org[-_][\w-]+)", _I)


def account_named(message: Any, body: Any) -> str:
    """The organization this refusal names, or "". Two keys that name the same one share its limits: a fact, not a
    guess. Kept in memory only, never logged."""
    found = _ACCOUNT_NAMED.search(_text(message, body))
    return found.group(1) if found else ""


def quota_reach(kind: str, said: str, message: Any, body: Any) -> str:
    """``account`` when this refusal covers every model of the key, ``per_model`` when it covers one, else ``said``
    (what the classifier already read; ``unknown`` acts on the one model that was refused)."""
    text = _text(message, body)
    if kind == "insufficient_quota":
        return "per_model" if said == "per_model" or _ONE_MODELS_FREE_ALLOWANCE.search(text) else "account"
    if kind not in _COUNTED or said == "per_model":
        return said
    if _ONE_MODEL.search(text):
        return "per_model"
    return "account" if _WHOLE_KEY.search(text) else said


#: A whole tool call inside a finish message: "Malformed function call: call:code_execution_tool{"code": ...}", or
#: with the namespace Gemini puts before a tool it was never given (``call:default_api:name{...}``).
_LOST_CALL = re.compile(r"call:([\w.:-]+)\s*(\{.*\})\s*$", re.S)


#: The same call in the model's own writing: bare names, texts between its marks: ``{code:<ctrl46>...<ctrl46>,reset:false}``.
_OWN_WRITING = re.compile(
    r'(?P<mark><ctrl46>|<escape>|<\|"\|>)(?P<text>.*?)(?P=mark)|(?P<json>"(?:\\.|[^"\\])*")|(?P<name>[A-Za-z_][\w-]*)(?=\s*:)'
    r"|(?P<rest>true\b|false\b|null\b|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|[{}\[\],:]|\s+)", re.S)

#: The older models' writing: one or more lines of Python, ``print(default_api.name(code='...'))``.
_PYTHON_CALL = re.compile(r"\s*(?:Malformed function call:)?\s*(print\(\s*default_api\..*)", re.S)


def _own_writing(text: str) -> str:
    """The arguments in the model's own writing as JSON; ``ValueError`` at the first piece that is not of it."""
    out, at = [], 0
    while at < len(text):
        m = _OWN_WRITING.match(text, at)
        if m is None:
            raise ValueError(at)
        if m.group("mark"):
            out.append(json.dumps(m.group("text")))
        elif m.group("name"):
            out.append(json.dumps(m.group("name")))
        else:
            out.append(m.group())
        at = m.end()
    return "".join(out)


def _python_call(text: str) -> Optional[tuple]:
    """The first call of the lines of Python the older models write, read as data (nothing is run)."""
    try:
        line = ast.parse(text.strip()).body[0]
        call = line.value.args[0]                               # type: ignore[attr-defined]
        if call.args or any(k.arg is None for k in call.keywords):
            return None
        return (call.func.attr, {k.arg: ast.literal_eval(k.value) for k in call.keywords})
    except (SyntaxError, ValueError, TypeError, AttributeError, IndexError, RecursionError, MemoryError):
        return None


def _shown_arguments(tool: str, told: str) -> Dict[str, set]:
    """The arguments the conversation showed the model for this tool, each with the types seen: every ``"tool_args"``
    beside its name, in the instructions and in the calls already made."""
    shown: Dict[str, set] = {}
    beside = r'"tool_name"\s*:\s*"%s(?::[\w.-]+)?"\s*,\s*"tool_args"\s*:\s*(?=\{)' % re.escape(tool)
    for m in re.finditer(beside, told):
        try:
            args = json.JSONDecoder(strict=False).raw_decode(told, m.end())[0]
        except (ValueError, RecursionError):
            continue
        for name, value in args.items():
            shown.setdefault(name, set()).add(type(value))
    return shown


#: A text that lost only some of its marks, or holds more than itself: a mark left in it, a quote around it, a line break
#: written ``\n``, a second call.
_HALF_BARE = re.compile(r"""<ctrl46>|<escape>|<\|"\|>|^["'`]|["'`]$|\\n|\bcall:[\w.:-]+\s*\{""")
_ARGUMENT = re.compile(r",\s*[A-Za-z_][\w-]*:(?=\S|$)")


def _more_than_itself(text: str) -> bool:
    """Whether a bare text may hold what is not of it: read so, it would be run. ``,name:value`` outside every bracket is an
    argument nobody showed (``f({a:1,b:2})`` and ``28 degrees, sunny: go out`` are text)."""
    return _HALF_BARE.search(text) is not None or any(
        all(text.count(a, 0, m.start()) == text.count(b, 0, m.start()) for a, b in ("()", "[]", "{}"))
        for m in _ARGUMENT.finditer(text))


def _bare_value(text: str, types: set) -> Any:
    """One argument written with no marks, read as the types it was shown with; ``ValueError`` when it is none of them."""
    if types != {str}:
        try:
            value = json.loads(text)
            if type(value) in types:
                return value
        except (ValueError, RecursionError):
            pass
    if str not in types or _more_than_itself(text):
        raise ValueError(text)
    return text


def _bare_writing(text: str, shown: Dict[str, set]) -> Optional[Dict[str, Any]]:
    """1.9.1.6: the arguments in the model's own writing when the marks around its texts were dropped on the way:
    ``{code:ls -la | head,reset:true,session:0}``. Split only at the names shown for this tool, each found once, the
    first at the start; ``None`` at any doubt, for a text cut in the wrong place would be run."""
    body = text.strip()[1:-1]
    cuts = [m for m in re.finditer(r"(?:^|,)\s*([A-Za-z_][\w-]*):", body) if m.group(1) in shown]
    names = [m.group(1) for m in cuts]
    if not cuts or cuts[0].start() != 0 or len(set(names)) != len(names):
        return None
    ends = [m.start() for m in cuts[1:]] + [len(body)]
    try:
        return {m.group(1): _bare_value(body[m.end():end].strip(), shown[m.group(1)]) for m, end in zip(cuts, ends)}
    except ValueError:
        return None


def call_shape(message: Any) -> str:
    """1.9.1.6: the form of a call nobody could read, for the log: its punctuation, every word an ``a`` and every number a
    ``0``. Never its words."""
    text = re.sub(r"^\s*Malformed function call:\s*", "", str(message or ""))[:4000]
    text = re.sub(r"[^\W\d_]+", "a", text)
    return " ".join(re.sub(r"\d+", "0", text).split())[:100]


def lost_call(message: Any, told: Optional[Callable[[], str]] = None) -> Optional[tuple]:
    """1.9.1.5: ``(tool, arguments)`` of the tool call a finish message holds whole, or ``None`` when it does not read
    as one. Read in the four ways Gemini writes one (JSON, its own writing, that writing with its marks gone, a line of
    Python). Nothing is repaired or guessed: arguments that do not read whole are left as they came. ``told`` gives the
    conversation's words, asked for only when a call has no marks (1.9.1.6)."""
    text = str(message or "")
    python = _PYTHON_CALL.match(text)
    if python is not None:
        return _python_call(python.group(1))
    found = _LOST_CALL.search(text)
    if found is None:
        return None
    args = None
    for read in (str, _own_writing):
        try:
            args = json.loads(read(found.group(2)), strict=False)       # a code argument may hold raw line breaks
            break
        except (ValueError, RecursionError):
            continue
    name = found.group(1).rsplit(":", 1)[-1]
    if args is None and told is not None:
        args = _bare_writing(found.group(2), _shown_arguments(name, told()))
    return (name, args) if name and isinstance(args, dict) else None


#: 1.9.1.6: the request was fine and the model's own answer was not: Google's "Model generated a malformed response that
#: could not be parsed. Please retry the request.", Groq's 400 for a broken tool call or JSON (``failed_generation``:
#: console.groq.com/docs/tool-use/local-tool-calling, "When tool call generation fails, implement a retry").
_BROKEN_ANSWER = re.compile(r"generated\s+a\s+malformed\s+response|failed_generation|tool_use_failed|json_validate_failed"
                            r"|invalid\s+tool\s+call\s+generated", _I)


def names_broken_answer(status: Optional[int], text: str) -> bool:
    """Whether the refusal is about what the MODEL wrote, so the same request may well pass the next time."""
    return status in (None, 400, 422) and bool(_BROKEN_ANSWER.search(text))


def names_maintenance(status: Optional[int], message: Any, body: Any) -> bool:
    """A 503 that says the model has no instance / endpoint, or is down for
    maintenance by its structured code: every key of the pool meets the same
    closed door. Rows: doc-sambanova-503-maintenance, doc-chutes-503-no-instances,
    doc-nebius-503-no-available-endpoints."""
    text = _text(message, body)
    if status in (None, 404, 500, 503) and _LOCAL_NOT_READY.search(text):
        return True
    if status == 503 and _CLOSED_DOOR_503.search(text):
        return True
    return status in (400, 410, 502, 503) and bool(_NO_SERVER_FOR_MODEL.search(text))
