"""KAME API Rotation & Stability Engine v1.0.9.

Full-Spectrum Protections:
1. Identity-Aware Health (Tracks health by Model ID to isolate Chat/Utility)
2. Eternal Rotation (Infinite Loop - NEVER turns off)
3. RPM-Aware Predictive Selection (Picks key with most remaining capacity)
4. Anti-Dogpile Guard (Marks key used at pick time for concurrent safety)
5. Anti-Thundering-Herd (Pending counter prevents concurrent key collision)
6. Trust the Connection (No artificial timeouts - if accepted, let it finish)
7. Hybrid Learning Jitter (Smart Penalty Box + ETA-driven sleep + anti-bot jitter)
8. KAME-Aware Compression Guard (UI Status Reporting + context-aware)
9. Rate Limiter Deadlock Fix (threading.Lock replaces asyncio.Lock)
10. Token Callback Support (framework token counters work correctly)
11. Friendly Error Reporting (clean messages, honest status, real error class)
12. Daily-Quota & Account-Limit Aware (multi-provider, v1.0.1)
13. Adaptive Backoff (provider-agnostic safety net, v1.0.1)

v1.0.9 — DELEGATED EXECUTION (the rotation brain is UNCHANGED — what changed is
who makes the network call). Up to 1.0.8 KAME re-implemented Agent Zero's whole
model call: it built the litellm request, opened the stream, parsed every chunk
and re-assembled the result. That is why each A0 release could break it: KAME was
a parallel copy of A0's most-refactored file. From 1.0.9 KAME does ONE thing —
choose the healthiest key — and then calls A0's OWN model method with that key
injected. A0 owns the request, the stream, the parsing and the result object.
- Compatibility: the fragile symbols are gone. KAME no longer touches
  ``models._parse_chunk``, ``models.ChatGenerationResult``,
  ``ChatCompletionsTransport.parse``, ``LLMResult.from_chat`` or ``litellm``
  itself. Whatever A0 does inside the call — new transport, new parser, new
  provider, new result type — KAME transports it untouched.
- Shape-based binding: the entry points are found by SIGNATURE (a coroutine on
  the model class taking messages + response/reasoning/tokens callbacks), not by
  the names ``unified_call`` / ``unified_turn``. An upstream rename no longer
  disables rotation.
- Three layers, and layer 3 is safe: 1 = bound by shape, 2 = bound by legacy
  name, 3 = KAME wraps NOTHING and says so once in the console. KAME never
  leaves Agent Zero half-patched, and never emails, notifies or phones home.
- A0's own retry loop is switched off per call (``a0_retry_attempts=0``), because
  waiting 2 attempts × 1.5s on a key KAME already knows is rate-limited is exactly
  what KAME exists to avoid. The knob names are read from A0's source at runtime,
  so a rename there is picked up automatically.

v1.0.4 — AGENT ZERO V2 COMPATIBILITY (superseded by v1.0.9's delegation: the
chunk-mode detection described below no longer exists — KAME does not parse
chunks at all any more. Kept for history):
- A0 V2 refactored model streaming into a transport layer and REMOVED
  ``models._parse_chunk``. KAME 1.0.3 hard-imported it on the first line of every
  patched call, so on A0 V2 every chat/utility call raised ImportError — the patch
  still "installed" (KAME printed ACTIVE), then failed every call. 1.0.4 detects the
  A0 version ONCE and uses ``helpers.litellm_transport.LiteLLMTransport`` on V2, or
  the legacy ``acompletion()+_parse_chunk`` path on A0 v1.x. ONE engine, BOTH A0
  majors; behavior on A0 v1.x is byte-for-byte identical to v1.0.3.
- Stream-path auth/terminal awareness: on V2 the connect happens on the FIRST
  transport chunk, so a connect-time invalid-key / terminal error now surfaces in
  the stream handler — KAME mirrors the outer handling there (quarantine+rotate a
  bad key; abort cleanly on a terminal error). Harmless no-op on v1.x.

v1.0.3 ADDITIONS (observability + faster outage recovery — the SELECTION path
``_get_best_key`` is STILL UNCHANGED; the happy path is identical to v1.0.2):
- Full raw-error log toggle (``kame_log_full_errors``, off by default): every
  failed call can ALSO print the raw exception (type, status code, retry attrs,
  FULL untruncated message) beside the classification KAME assigned (kind +
  cooldown), so the operator can VERIFY there is no misclassification (e.g. a
  503 that is really a quota/network error). Orthogonal to ``kame_log_level``
  (prints even in ``silent``); pure observability, zero behavior change.
- Precise durations: ``_fmt_duration`` now shows the seconds component under an
  hour (``90s`` / ``1m30s``) instead of rounding to the nearest minute. The old
  rounding showed the 90s server-backoff cap as a misleading "2m" (and 80s as
  "1m"); the log now states the true cooldown. Clearer failure/outage wording
  ("key cooled 1m30s · rotating to next key", "Provider outage — … will resume
  the instant a key answers").
- Fast pool recovery: when a call succeeds right after KAME had to sleep on a
  fully-cold pool (an outage just ended), the other 5xx-cooled keys are thawed
  forward to a few seconds from now, so the pool snaps back to healthy at once
  instead of trickling back one ~90s cooldown at a time ("rotate for hours, but
  resume ASAP"). Scoped to ``server`` cooldowns ONLY — daily / quota / auth
  cooldowns are never cleared by another key's success; it only ever SHORTENS a
  cooldown, never extends one or makes a key sick.

v1.0.2 FIXES (cooldown / classification / logging / interruption only — the
engine SELECTION/ROTATION path is STILL UNCHANGED; behavior with >=1 healthy
key is identical to v1.0.0/1.0.1):
- 5xx is ALWAYS classified 'server' (short, escalating), regardless of the
  error body. A transient Gemini 503 whose verbose body happened to carry
  quota/resource_exhausted/daily tokens was being routed into the daily-quota
  branch and cooling a HEALTHY key for 1h — taking the whole chat pool cold
  while the same keys stayed healthy on other models. A real daily quota is a
  429, never a 5xx, so the status code now wins.
- Interruptible cooling (the deeper "nudge" fix): while the WHOLE pool is
  cooling there is no active stream to carry A0's handle_intervention() check,
  so a user message / "nudge" was slept through. The activation extension now
  stashes the live agent; the all-keys-sick sleep is sliced and honors an
  intervention between slices, so KAME yields immediately.
- Honest waiting: the long-outage line shows the REAL earliest-recovery clock
  (not the next 60s re-check, which the old "retry around" misleadingly showed)
  and emits a periodic heartbeat instead of going fully silent.
- Gentler per-minute backoff: per-minute escalation has its OWN lower ceiling
  and trusts the provider's honest first delay; only daily/account limits floor
  at the configured daily cooldown. A healthy-but-busy RPM key is never cooled
  toward 1h.
- Empty-stream guard: an empty stream rests the key briefly before rotating, so
  an all-empty pool can't tight-spin.

v1.0.1 BEHAVIORAL ADDITIONS (engine selection/rotation path UNCHANGED):
- Daily-quota / account-limit awareness. Some providers (notably Google)
  return a MISLEADING short retryDelay on a daily-quota 429 (real example:
  daily 250/250 exhausted, but the body says "retryDelay: 1s"). Trusting
  that value made prior versions re-probe a dead key roughly once per
  second. v1.0.1 detects strict daily/account markers
  (PerDay / per day / RPD / daily / insufficient_quota) and applies a long
  cooldown (default 3600s, configurable) INSTEAD of the misleading value.
- Adaptive backoff: when KAME is "blind" (the provider stripped the error
  details, or it is a provider we have no specific rule for) and the SAME
  key keeps failing with a rate-limit error, the cooldown escalates
  (20s -> 40s -> 80s -> ... up to the ceiling) and RESETS on any success.
  This kills the re-probe burst without needing to detect "daily", and it
  works on ANY provider. The per-minute fast path is untouched: a key that
  recovers after its honest retryDelay never escalates.
- Retry parser hardened: reads the structured ``exc.retry_delay`` attribute
  (Google RetryInfo), parses compound durations ("6m 11.52s", "2h 30m" -
  Groq style), and the accepted ceiling was raised 3600s -> 86400s (24h) so
  legitimately long, honest values (OpenAI/Groq daily) are respected instead
  of discarded down to the 20s fallback.
- Richer logging: failure lines now show the REAL error (status + kind +
  action), e.g. "429 daily-quota -> cooling 1h" / "429 per-minute -> wait
  37s" / "insufficient_quota -> cooling 24h". Key id display is configurable
  (anonymized fingerprint by default, never leaks the secret). Optional
  per-session summary in verbose mode. Long-cooling sleeps no longer spam
  the log (one notice per outage instead of one every 30s).
- Log overhaul: a tri-state ``kame_log_level`` (silent / normal / verbose)
  replaces the old ``verbose_trace`` checkbox (kept as an alias). "normal"
  (default) prints one line per SUCCESSFUL call plus events, showing the pool
  count only when degraded; "silent" keeps KAME out of the Docker log entirely
  (hard errors only); "verbose" adds the heartbeat, per-call timing, full pool
  snapshot, cascade and session summary. The success line now states rotations
  in plain words ("2 rotations") instead of the ambiguous "(N attempts)".

v1.0.1 RELIABILITY FIXES (engine selection/rotation path still UNCHANGED):
- Intervention passthrough: the streaming callbacks raise InterventionException
  when the user sends a message mid-generation. KAME's broad ``except Exception``
  used to swallow it, so the message was ignored until the user pressed the
  "nudge agent" button. KAME now re-raises A0 control-flow exceptions
  (Intervention / Repairable / Handled), restoring native behavior - no nudge.
- got_any_chunk guard: if a stream fails AFTER emitting content, KAME no longer
  rotates-and-re-streams from scratch on another key; it re-raises so A0
  restarts the turn cleanly (mirrors vanilla A0). Rate-limit / 503 storms fail
  at connect time (before any chunk), so the carousel is untouched for them.
- Server-error escalation: a SUSTAINED 503/500 outage on a large key pool no
  longer spins at a flat 5s forever. A gentle per-key escalation
  (5 -> 10 -> 20 -> 40 -> 80s, reset on success) lets the pool go cold so the
  ETA-driven sleep takes over. Transient blips still recover in ~5s.

v0.5.8.0 BEHAVIORAL FIX - ETA-driven sleep on exhausted pool (kept):
- When ALL keys are sick AND the soonest sick_until > 3s, sleep until that
  key recovers (capped) instead of pulsing every 2s. After the sleep the
  loop `continue`s - KAME NEVER calls acompletion() with a sick key.

v0.5.7.4 UX refinements (kept):
- Verbose trace mode — now the `verbose` tier of `kame_log_level`
  (the legacy `verbose_trace: true` still maps to it).
- Compression-aware light filter in `_get_best_key`.

When at least 1 key is healthy: selection/request behavior is IDENTICAL to
v1.0.0. The v1.0.1 changes only affect cooldown duration on failures, the
all-keys-sick sleep cadence, and log text.

Compatible with Agent Zero v1.14+ through the v1.x line AND Agent Zero V2 (the
transport-layer refactor). v1.0.4 auto-detects which is installed and adapts.
"""

import asyncio, collections, contextvars, hashlib, json, math, os, secrets, sys, threading, time, re
from typing import Any, List
# v1.0.9: KAME no longer imports litellm, openai or logging. It used to call
# `acompletion()` itself and silence litellm's loggers; now Agent Zero makes the
# call, so those are A0's dependencies alone and a breaking change in any of them
# can no longer stop this plugin from even importing.
from langchain_core.messages import SystemMessage, HumanMessage
try:  # v1.8.2.7: the continuation of a cut answer is sent as the model's own turn
    from langchain_core.messages import AIMessage
except Exception:  # pragma: no cover - a stubbed langchain without it
    AIMessage = None
from helpers.print_style import PrintStyle

# --- v1.0.1: A0 control-flow exceptions that must PASS THROUGH the carousel ---
# A0 signals some events by raising an exception that is meant to PROPAGATE, not
# to be treated as a failed API call. The most important is InterventionException:
# the streaming callbacks call handle_intervention() on every chunk, and when the
# user sends a message mid-generation it raises InterventionException so the
# monologue can stop and fold the new message in. KAME's broad ``except Exception``
# used to swallow it (rotating to the next key), which is exactly why a mid-run
# message did nothing until the user pressed the "nudge agent" button. We re-raise
# these so native A0 behavior is restored (no nudge needed). RepairableException
# and HandledException are likewise control-flow signals A0 expects to propagate.
# Guarded so the engine still imports in a standalone (no-A0) test harness.
try:
    from helpers.errors import (
        InterventionException as _KameInterventionException,
        RepairableException as _KameRepairableException,
        HandledException as _KameHandledException,
    )
    _KAME_PASSTHROUGH_EXC = (
        _KameInterventionException,
        _KameRepairableException,
        _KameHandledException,
    )
except Exception:
    _KAME_PASSTHROUGH_EXC = ()

# --- v1.0.9: single source of truth for the version string ---
# Before 1.0.9 the version was typed by hand in the banner, in the patch-failure
# line and in the docs; one of them always drifted. Everything that prints a
# version reads THIS constant now.
KAME_VERSION = "1.9.1.9"      # 1.9.1.9: a Reserve is asked only for a trouble of now; 1.9.1.8 (withdrawn): an account or a local server as main; Reserve; the agent may ask anything; 1.9.1.7: a reply with nothing open goes on asking when every model was busy and every day over; 1.9.1.6: how far a limit reaches read from the provider's words, the agent knows KAME's state (kame_state), a call written with no marks is read, copies wait to be heard; 1.9.1.5: a reply leaves on several free keys at once, lost tool calls read back, a cut reply written again (decisions/0011); 1.9.1.4: a warning in Events opens only when the provider said something (since 1.9.0.3 every one did); the fallback model field keeps its focus and list (issue #1); the menu's Utility switch lists the background jobs' last replies; 1.9.1.3: a main that comes back slow waits behind the model that beat it (R1a); the mini menu: Events link, short row words, the models really asked; 1.9.1.0: the main comes back after a busy night, menus that stay open, the right key count and next model (owner point 112); 1.9.0.9: one lane per role (RULES P17), lists per preset, the chip's menu, help and the star (decisions/0009); 1.9.0.8: Agent Zero v2.16's own tooltips held (issue #2); 1.9.0.7.1: issues #1 and #2 (the page lists the open chat's own model; tooltips stay); 1.9.0.0 was developed as 1.8.4.3 (comments and test names keep that number); 1.9.0.1: A11-A14; 1.9.0.2: H5 parity (closing row); 1.9.0.3: what the screen says (C1-C5, C8, C9); 1.9.0.4: the race by record (R1-R4); 1.9.0.5: re-test while every key rests, second-model account holds, reset report, key check, undo keys; 1.9.0.6: never stop, many sessions (0019 A1-A6); 1.9.0.7: the decision core (PLAN_1.9.0.7 A1-A8)

# --- GLOBAL REGISTRY ---
_KAME_KEY_HEALTH = {}  # { "provider:model": { "keys": {key: {sick_until, last_used, request_log, last_sick_at, consecutive_rl}} } }
_KAME_ACCOUNT_HOLDS = {}  # {(provider, key): {until, kind, scope, at}}
# 1.9.0.5 (E2): a LABEL-only account-scope refusal (``PerProject`` with no time from the provider) holds one model
# only and waits here for a second model to say the same on the same key. {(provider, key): {identity, at}}
_KAME_ACCOUNT_PENDING = {}
_KAME_ACCOUNT_CONFIRM_S = 600.0
_KAME_LOCK = threading.Lock()

# 1.9.0.6 (Agent Zero decisions/0019 A1): _KAME_LOCK guards memory only. What the journal must write to disk
# (pool-health.json) while it is held is queued here, in the order the memory changed, and written after the
# lock is released by `_kame_journal_drain`. One drainer at a time (`_KAME_JOURNAL_DRAIN`); it is never taken
# while _KAME_LOCK is held, so a slow disk can stall the writer, never another context.
_KAME_JOURNAL_QUEUE = collections.deque()
_KAME_JOURNAL_DRAIN = threading.Lock()


def _kame_journal_defer(name, *args):
    """Queue one journal call (``note_hold``, ``note_answer``, ``forget_holds``); call it under ``_KAME_LOCK``.
    Returns a box that holds the call's result (or its exception) once drained. Never raises."""
    box = []
    try:
        if _KJ is not None:
            _KAME_JOURNAL_QUEUE.append((name, args, box))
    except Exception:
        pass
    return box


def _kame_journal_drain():
    """Write the queued journal calls, in order. Call with ``_KAME_LOCK`` NOT held. Never raises."""
    if not _KAME_JOURNAL_QUEUE:
        return
    with _KAME_JOURNAL_DRAIN:
        while True:
            try:
                name, args, box = _KAME_JOURNAL_QUEUE.popleft()
            except IndexError:
                return
            try:
                box.append(("ok", getattr(_KJ, name)(*args)))
            except Exception as exc:
                box.append(("error", exc))

#: The longest rest each ``provider:model`` has ever been **told** to take on a
#: throttle. v1.6.0.3, and it is not a cooldown — nothing rests for it. It is
#: the answer to "what does this provider's short window actually look like",
#: used only when a later throttle arrives naming no number at all.
#:
#: Google is why it exists. Its free-tier 429 comes in two wordings: spelled
#: out with ``Please retry in Ns``, and terse — ``Resource has been exhausted
#: (e.g. check quota).`` — with nothing at all. They are the same condition,
#: and in a 46-minute Hermes run 168 arrived spelled out (never above 59.8s)
#: and 232 arrived terse. Inventing a number for the terse ones while holding
#: 168 measurements of the same window is not caution.
#:
#: Read and written under :data:`_KAME_LOCK`. Only throttles teach it, and
#: only ones at or under :data:`_KAME_RL_BACKOFF_CAP_S`: a *daily* cap on
#: Gemini also classifies as a rate limit and arrives sized at an hour, and
#: one exhausted day must not teach every terse throttle afterwards to rest
#: for an hour.
_KAME_STATED_RL = {}  # { ("provider:model", key): float seconds } - learned per key (v1.8.1.0)
_KAME_PATCHED = False
_KAME_CALL_CONTEXT = contextvars.ContextVar('kame_ctx', default='')
#: v1.8.2.7: which job the running call is ("chat", "utility", "compress"), so
#: the Events view can keep the conversation apart from background calls.
_KAME_JOB = contextvars.ContextVar('kame_job', default='')
#: 1.8.3.0: which named background job (title_generation, compression ...) the running call is.
_KAME_TASK = contextvars.ContextVar('kame_task', default='')
#: v1.8.2.7: set while a call runs on a model of KAME's fallback list, so that
#: call never walks the list itself (one walk, owned by the outer call).
_KAME_FALLBACK_HOP = contextvars.ContextVar('kame_fallback_hop', default=None)
# v1.0.2: the live A0 agent for the current async task, stashed by the activation
# extension at monologue start. Lets the all-keys-cooling sleep honor a user
# message / "nudge" (InterventionException) instead of sleeping through it.
_KAME_CURRENT_AGENT = contextvars.ContextVar('kame_agent', default=None)

# --- v1.0.9: which layer the engine engaged on (see _kame_bind_entry_points) ---
#   1 = delegating carousel bound to A0's own model entry points  (normal)
#   2 = same carousel, entry points found only by their legacy names (older A0)
#   3 = not engaged at all — A0 runs natively, KAME is out of the way
# Layer 3 is a deliberate, SAFE end state: KAME never leaves A0 half-patched.
_KAME_LAYER = 3
_KAME_BOUND_ENTRY_POINTS: list = []   # names KAME actually wrapped, for the banner

# --- v1.0.9: how many empty (no-content) answers may trigger a rotation per call.
# A0 itself returns an empty string when a provider streams nothing; KAME rotates
# once or twice in case it is a bad key, then accepts the empty answer exactly like
# native A0 would. Bounded so a legitimately blank early-stop can never loop.
_KAME_EMPTY_RETRY_BUDGET = 2

# --- v1.0.1: log verbosity level (replaces the old verbose_trace toggle) ---
# Set by the activation extension from the `kame_log_level` plugin setting:
#   "silent"  - no routine output (not even the activation banner); only hard
#               errors (e.g. a failed patch) still print. The clean-Docker-log
#               escape hatch for users who never want to see KAME.
#   "normal"  - (default) speaks only when it matters: one compact line per
#               SUCCESSFUL call, plus rotations / limits / sleeps / errors, and
#               the pool count ONLY when the pool is degraded. No "Calling..."
#               heartbeat, no attempt counter.
#   "verbose" - everything: the "Calling..." heartbeat, the key-picked line,
#               per-call wall time + full pool snapshot + cascade, and a
#               periodic session summary. Pure instrumentation, no algorithm
#               change.
# Back-compat: a legacy `verbose_trace: true` maps to "verbose".
_KAME_LOG_LEVEL = "normal"

# Window (seconds) within which a recently-recovered key is de-prioritized
# from COMPRESSION calls only. Chat/Utility paths are unaffected.
_KAME_COMPRESS_FRESH_WINDOW_S = 5.0

# --- v1.0.1: daily-quota / account-limit cooldown (configurable) ---
# When a daily or account (out-of-credit) limit is detected, KAME ignores any
# misleading short retryDelay and cools the key for at least this long. This
# value is ALSO the ceiling for the adaptive backoff escalation. Default 1h.
_KAME_DAILY_COOLDOWN_S = 3600.0

# Absolute hard ceiling for ANY parsed retry value. Rejects garbage like
# 99999999 while still respecting honest long values (e.g. OpenAI 24h).
_KAME_HARD_DELAY_CAP_S = 86400.0  # 24h

# --- what a 503/500 costs a key: one second, flat, forever ---
#
# The number is one second because a 503 is not metered and because, measured,
# five never did anything: on the owner's pool of fourteen the gap between a
# key's 503 and that same key being offered again was NEVER below 7.2 seconds
# across 59 real episodes. The carousel has thirteen others to try first and a
# lap costs more than the rest did. The constant only binds when the lap is
# shorter than the rest — a pool of one or two keys — and there the old five
# was four dead seconds per blip on the only credential available.
#
# One second rather than zero because a rest below a second is a spin, not a
# cooldown. It is the same floor the per-minute branch uses.
# A 503 ("server busy") is the provider being momentarily overloaded, NOT the
# key being spent — so it rests briefly and the carousel moves on.
#
# 07/09/2026: this is now FLAT. v1.0.1 had a per-key ladder behind it
# (5 -> 10 -> 20 -> 40 -> 80, capped at 90) whose purpose is worth keeping on
# the record, because removing it costs exactly what that comment predicted:
# on a LARGE pool the fast lap (15 keys at ~2.5s each) means a flat 5s cooldown
# recovers every key before it is re-tried, so the pool never goes cold, the
# ETA-driven sleep never takes over, and KAME rotates 503 -> 5s for as long as
# the outage lasts. An 83-minute Gemini outage is on record.
#
# The owner ended the ladder anyway, and the arithmetic is his: **a 503 is not
# metered.** It costs no quota, so a longer rest buys nothing and only holds
# back a credential that was never at fault. What made it more than a
# preference was the ladder climbing on a HEALTHY pool: the strike counter is
# per key and only that key's own success clears it, so a key that caught two
# blips while thirteen others answered normally still climbed. Measured in the
# Hermes port on the owner's real keys, 7 of 16 escalations above the base
# happened with another key answering inside the previous two minutes — one
# sidelining a healthy key for 40 seconds while its neighbour was serving.
#
# So the trade is: never punish a key for the model's bad minute, and accept
# that a long outage turns the carousel instead of sleeping through it. That is
# `decisions/0002-eternal-carousel-no-timeout` behaving as specified, it spends
# no quota, and `kame_collapse_storm_logs` keeps the log readable.
_KAME_SERVER_BASE_S = 1.0

# Kept only because `tests/test_v1_0_2_fixes.py` pins it and because a 5xx that
# states its own wait should still not be able to bench a key for an hour.
# Nothing invented reaches it any more.
_KAME_SERVER_BACKOFF_CAP_S = 90.0


# --- 1.7.0.4: um rotulo diario e evidencia, nao prova -----------------------
# Ported from the Hermes side, where it was measured on the owner's own
# fourteen keys rather than reasoned about. A key Google refuses with
# `GenerateRequestsPerDayPerProjectPerModel-FreeTier` answered again 6 to 36
# minutes later, twenty-one times out of twenty-one, and not one of those
# intervals reached the hour it was being given. Nothing in the payload tells
# the real exhaustions apart from the rest: same quotaId, same quotaValue,
# same prose, same retry hint.
#
# So the decision moves off the label and onto the pool. While ANY key on that
# provider:model is still answering, a daily label costs a re-probe. The hour
# is bought only once the whole pool has gone quiet, because a pool that has
# been silent this long is not being throttled, it is out.
#
# The silence threshold is measured too: probing fourteen keys every two
# minutes across four models, the longest the entire pool ever went without a
# single answer WHILE the model still had capacity was fifteen minutes
# (3.8-flash), fourteen (3.7) and twelve (3.6). Twenty minutes is that with
# margin.
#
# Erring long here is the cheap direction, unusually: being slow to believe
# the label costs refused requests, which are free of quota and take about a
# second, while believing it early costs every key in the pool for an hour.
_KAME_DAILY_REPROBE_S = 300.0
_KAME_POOL_SILENCE_BEFORE_THE_DAY_S = 1200.0

#: identity -> when this pool last went quiet. Cleared by any success on that
#: identity. Module level rather than per key on purpose: the question is
#: about the POOL, and a key on the bench is never asked, so counting its
#: refusals would measure what did not happen.
_KAME_NO_ANSWER_SINCE = {}

# --- v1.0.2: per-minute adaptive-backoff ceiling (separate from the daily one) ---
# Per-minute (RPM) limits recover in ~60s. The blind-daily safety net may still
# escalate a key that keeps failing, but a genuinely per-minute key must NOT climb
# toward the 1h daily ceiling. Cap per-minute escalation here instead.
_KAME_RL_BACKOFF_CAP_S = 300.0  # 5 min

# v1.8.0.0 (Hermes parity). No credential sits out longer than this, whatever
# set the hold: a provider's own stated wait, the daily cooldown, or this
# engine's escalation. Five real Codex refusals were measured holding a key for
# 3h+ on the provider's word alone. Past the ceiling the key is simply offered
# again; if the refusal repeats it is held again, so a genuinely long outage
# costs one refused request per interval instead of a healthy key sitting out
# for however long a provider claimed. Setting: ``max_hold_seconds``
# (KAME_MAX_HOLD), clamped to 60-86400.
_KAME_MAX_HOLD_S = 3600.0

# v1.8.0.2 (Hermes parity). A throttle that names no wait at all. Measured on
# the owner's own traffic: retried within 30s, a refused key answered 0 of 73
# times; over the whole recorded corpus 30s avoids 388 of 413 avoidable refused
# calls while delaying 6 answers. Setting: ``unsized_throttle_rest_seconds``
# (KAME_UNSIZED_REST), clamped to 0-300. Was a flat 20s.
_KAME_UNSIZED_THROTTLE_REST_S = 30.0

# v1.8.1.0 (Hermes parity). Gemini's bare ``429 RESOURCE_EXHAUSTED`` - no
# retryDelay, no Retry-After, no quotaId - rests the refused key 1s, then 2, 4,
# 8, 16, 32, 64 and holds at 64, never less than the flat rest above (since
# 1.9.0.7: at its 30 s, five times 30, then 32 and 64; at 0, from 1 s). It arrives
# on many keys at once and clears on all of them together, which points at a busy
# model rather than a spent quota; with the ladder alone a refused key's next try
# answered 8 of 262 times (2026-09-20). Only that
# shape (``_is_bare_resource_exhausted``), reset by an answer, and a number the
# provider states is always obeyed and never multiplied. Settings:
# ``unsized_throttle_backoff`` (KAME_UNSIZED_BACKOFF) and
# ``unsized_backoff_max_seconds`` (KAME_UNSIZED_BACKOFF_MAX, 1-3600).
_KAME_UNSIZED_BACKOFF = True

# v1.8.1.0. A timeout earns the zero rest above only if the attempt actually
# waited. Found by the first real session on Agent Zero v2.12: an
# APIConnectionError whose text mentioned "Timeout" failed in half a second,
# read as a timeout, rested 0s, and the pool spun through fourteen keys about
# twice a second. A failure faster than this is not a provider going quiet; it
# keeps the three seconds a connection error always had.
_KAME_REAL_TIMEOUT_MIN_S = 5.0

# v1.8.1.0 (Hermes RL_BASE_S). A per-minute rest the provider stated below a
# second is a spin, not a cooldown - floored here, and so is what it teaches.
_KAME_RL_FLOOR_S = 1.0
_KAME_FAST_FAILURE_REST_S = 3.0
_KAME_UNSIZED_BACKOFF_MAX_S = 64.0

# v1.8.1.0 — measured refutation (the Hermes port's `escalate.stretch`, decision
# 0004 D3). Every other number this engine uses is READ off a refusal; this is
# the only one it learns, and only from the one sequence that proves a deadline
# was too short: the key was held until its deadline, handed back, and refused
# the same way within three minutes — twice in a row. Then the next hold is
# doubled (x2, x4, capped x8), bounded per window and by the one-hour ceiling,
# and one answer from the key forgets it all.
#
# Narrower than the Hermes port on purpose: it widens only a wait that was
# MEASURED — a number the provider stated (or stated earlier for this key), or
# one named window's default. Gemini's bare-RESOURCE_EXHAUSTED ladder and the
# daily-label re-probe already have their own measured schedules, owner's rules
# both, and compounding a second doubling on top of them would change numbers
# that were validated in real sessions.
_KAME_SHORT_GRACE_S = 180.0
_KAME_STRETCH_MAX_FACTOR = 8.0
_KAME_STRETCH_CAPS = {"per_minute": 300.0, "tokens_per_minute": 300.0, "per_hour": 3600.0}

# --- v1.6.0.1: a refusal is not a clock -------------------------------------
#
# KAME's cooldowns divide in two, and until this release both got the same hour:
#
#   CLOCKS   — a per-minute throttle, a daily cap, an account allowance. The
#              provider is metering time, and only time helps.
#   REFUSALS — a 401, a revoked key, a 403 saying this key may not have this
#              model. The provider is describing the credential. Waiting fixes
#              nothing.
#
# The reasoning for giving a refusal the daily hour was that since waiting
# cannot repair a refused key, the length hardly matters. It matters, because
# the two ways of being wrong are not the same size:
#
#   too long  — the provider had an incident, or the 401 was transient
#               → costs a HEALTHY KEY, for an hour
#   too short — the key really is dead
#               → costs ONE REQUEST, refused in milliseconds, never metered
#
# Twenty seconds is not an invented number: it is the base the escalation ladder
# in `_mark_key_health` already applies to this kind. Measured side by side with
# the five minutes tried first, the invented value did no work at all —
#
#     base  20s ->  20  40  80 160 320 640 1280 2560 3600 ...
#     base 300s -> 300 300 300 300 320 640 1280 2560 3600 ...
#
# — both reach the hourly re-probe at the same point, and all the larger base
# bought was flattening the first four strikes at five minutes, precisely the
# window in which a re-check is most likely to find a transient refusal already
# cleared.
#
# WARNING: this shorter bench is WRONG without the demotion in `_get_best_key`.
# A key that answered 401 comes back with an empty request window and the oldest
# `last_used` in the pool, which is exactly the profile the least-loaded /
# least-recently-used rule reaches for — so the one key known not to work would
# be the FIRST one tried, every twenty seconds. There is a test that fails when
# the demotion is removed.
_KAME_REFUSAL_REST_S = 20.0

# How many consecutive refusals, with NO successful call in between, take a
# credential out of rotation. Any success — or any failure of another kind —
# resets the count to zero.
#
# Three, not one, because a bare 401 is ambiguous: it is what a proxy, a
# gateway, and an OAuth token one second from refreshing all produce. A
# provider that has genuinely retired a key says so in words, and that case
# does not wait for three (see `_KAME_RETIRE_ON_SIGHT_KINDS`).
_KAME_REFUSALS_BEFORE_RETIRING = 3

# Kinds that can take a key out of rotation at all.
#
# `denied` is deliberately ABSENT, and this is the most expensive line in the
# file to get wrong. A 403 saying "this key may not use THIS MODEL" is about the
# PAIRING — a suspended project, an API never switched on, a model outside the
# tier the key pays for. The same credential is very often the healthiest one in
# the account on every other model, and retiring it would throw away a working
# key over a permission that was never about the key. The Hermes port shipped
# exactly that bug for one release: a model-scoped 403 reached the retirement
# check labelled `auth`, and three of them retired a credential that worked
# everywhere else.
_KAME_RETIRING_KINDS = frozenset({"auth", "revoked"})

# ...and the kind that does not wait for three. `revoked` means the provider
# used the words — "API key not valid", "invalid api key", "key is no longer
# valid". That is not ambiguous and one is enough.
_KAME_RETIRE_ON_SIGHT_KINDS = frozenset({"revoked"})


# --- v1.2.0 / 1.8.2.9: the wait, said where the user is actually looking ---
#
# Everything above writes to the console. That is the right place for an
# operator reading a Docker log and the wrong place for the person watching the
# chat: to them a pool that is waiting out a daily quota is an agent that has
# stopped, with no way to tell it from a hang.
#
# 1.2.0 put the facts in the chat as one log item after ninety seconds and 1.6.0.1
# raised a toast after fifteen. Both are gone (1.8.2.9, owner's order): the wait now
# lives on the chat's own status line, the "A0: Calling LLM..." heading of the log
# item Agent Zero already shows for the call, and in the chip. Time left only, the
# count of physical keys the chip shows, and nothing a person has to dismiss.
_KAME_WAIT_NOTICE = True
# How often the heading may change: a countdown, not a flood of updates.
# 1.8.3.1 (D4): once a second, as the Hermes line (it was every two seconds). A change of STATE (asking,
# racing, a ladder model answering...) is written at once; the same state only once a second.
_KAME_STATUS_LINE_EVERY_S = 1.0
#: Agent Zero's heading limit; the line is cut to fit it, the agent's name never is.
_KAME_HEADING_MAX = 120

# --- v1.0.1: key id display style (configurable) ---
# "fingerprint" (default): anonymized stable hash id, never leaks the secret.
# "prefix8": first 8 chars of the real key (recognizable, mild leak).
# "full": the whole key (debug only; leaks the secret into logs).
_KAME_KEY_LOG_STYLE = "fingerprint"

# --- v1.0.3: full raw-error logging (configurable, debug) ---
# Off by default. When ON, every failed call ALSO prints the RAW error — the
# exception type, status code, structured retry attributes, and the full
# (untruncated) message — right beside the classification KAME gave it
# (kind + applied cooldown). This is the precise-data escape hatch: it lets the
# operator VERIFY there is no misclassification (e.g. a 503 that is really a
# quota / network error). Orthogonal to `kame_log_level` and printed regardless
# of it (so `silent` + full-errors yields errors-only), since it is an explicit
# opt-in. It does NOT change any rotation/cooldown behavior — pure observability.
_KAME_LOG_FULL_ERRORS = False

# --- v1.0.3: 503-storm log collapse (configurable) ---
# On by default. During a sustained error storm (e.g. a provider-wide 503
# outage) the per-rotation failure lines are near-identical and can number in
# the hundreds (one real Gemini outage logged 1,063 of them in 83 minutes).
# When ON, at `normal` level KAME prints the FIRST failure of a storm verbatim,
# then counts repeats silently and emits ONE throttled aggregate line at most
# every _KAME_STORM_LOG_INTERVAL_S, plus one "storm over" recap on recovery.
# `verbose` still prints every line; `kame_log_full_errors` bypasses the
# collapse (you asked for everything); `auth` lines are never collapsed. PURE
# observability — the rotation/cooldown/selection path is UNCHANGED.
_KAME_COLLAPSE_STORM_LOGS = True
_KAME_STORM_LOG_INTERVAL_S = 20.0   # at most one aggregate line per storm per this
_KAME_STORM_GAP_S = 30.0            # a quiet gap longer than this ends a storm
_KAME_STORM_MIN_FOR_SUMMARY = 3     # only recap a storm that had >= this many fails
# identity -> {count, first_at, last_err_at, last_emit_at, kinds:{kind:count}}
_KAME_STORM = {}

# --- v1.0.1: lightweight in-memory session stats (for verbose summary) ---
_KAME_STATS = {
    "ok": 0, "per_minute": 0, "daily": 0, "insufficient_quota": 0,
    "server": 0, "timeout": 0, "auth": 0, "other": 0, "long_sleeps": 0,
    # v1.6.0.1: the three refusals counted apart, because grouping them answers
    # "is KAME reading these" and cannot answer the question an owner asks
    # first — WHAT keeps happening, and is waiting even the right answer to it.
    "revoked": 0, "denied": 0,
    # How many times a credential left rotation this session. Zero is the only
    # value that needs no explanation.
    "retired": 0,
}
_KAME_CALL_COUNT = 0
#: 1.8.3.0: when the last call was answered (the Events tab's proof of life)
_KAME_CALLS = {"last_call_at": 0.0}
#: 1.8.3.0 (A9): what happened in this process, for the "This Agent Zero process" card of the Details fold
#: (Hermes' counters of the same names). Counted where the event is written, so the card and the Events
#: tab can never disagree.
_KAME_COUNTS = {"rotations": 0, "recovered": 0, "surfaced": 0, "waits": 0, "waited_s": 0.0,
                "stream_drops": 0, "stitched": 0, "calls_read": 0}
_KAME_COUNT_OF_KIND = {"rotation": "rotations", "invalid_key": "rotations", "denied_model": "rotations",
                       "recovery": "recovered", "surfaced": "surfaced", "wait": "waits", "stitch": "stitched"}

# --- v1.6.0.1: where each cooldown actually came from ------------------------
#
# Counting failures answers "is anything going wrong". It cannot answer the
# question that matters after an upstream change: **is KAME still reading these,
# or is it guessing?** A provider that renames a field, or a host that stops
# forwarding a body, does not raise anything — it just quietly moves every
# refusal into the generic bucket, and the plugin goes on rotating with a number
# it invented. Nothing about that looks broken from the outside.
#
# So every failure is filed under where its deadline came from:
#
#   provider — the number is the provider's own (Retry-After, RetryInfo,
#              a duration in the sentence). The best case.
#   kame     — KAME recognised the KIND and applied its own rule (a daily cap
#              gets an hour, a refusal gets twenty seconds). Correct, but the
#              number is ours.
#   default  — nothing was recognised at all. One or two is normal; a RISING
#              share here is the shape of an install that has gone quiet.
#
# Counts only, keyed by pool. Never a key, never an error message.
_KAME_TALLY = {}


def _stated_server_delay(exc):
    """The wait a busy provider named itself, or None. v1.8.1.4.

    Hermes' rule R26, ported: on a server failure only a *retry instruction*
    counts -- the SDK's own retry attribute, `Retry-After` / `Retry-After-Ms`,
    or the provider's sentence ("try again in 7s"). Quota-reset telemetry
    (`x-ratelimit-reset-requests: 180s` beside a 503) describes a counter, not
    the outage, and must not turn a one-second rest into three minutes.
    """
    if _KE is None:
        return None
    try:
        now = time.time()
        headers = [(k, v) for k, v in _KE._header_items(_KE.headers_of(exc))
                   if str(k).strip().lower() in ("retry-after", "retry-after-ms")]
        for secs, _src in (_KE._from_exception(exc), _KE._from_headers(headers, now),
                           _KE._from_text(_evidence_text(exc) or str(exc))):
            if secs is not None and 0 < secs <= _KAME_HARD_DELAY_CAP_S:
                return float(secs)
    except Exception:
        return None
    return None


def _delay_source(exc, kind: str) -> str:
    """provider / kame / default — see `_KAME_TALLY`."""
    if kind == "other":
        return "default"
    if kind == "server":
        return "provider" if _stated_server_delay(exc) is not None else "kame"
    # v1.8.1.0: a throttle the evidence reader sized says where its number
    # came from — the provider's field, header or sentence, or one window's
    # default (KAME's number). A long daily reset the provider stated is the
    # provider's, and it is served rather than re-probed.
    judgment = _kame_judgment(exc)
    if judgment is not None and judgment.family == "throttle" and judgment.seconds is not None:
        return "provider" if judgment.provider_sized else "kame"
    if kind == "per_minute":
        try:
            return "provider" if _extract_retry_delay(exc, with_source=True)[1] != "default" else "kame"
        except Exception:
            return "kame"
    return "kame"


def _tally_failure(identity: str, kind: str, status, source: str) -> None:
    """Record one failure under its pool, its kind, its status and its source."""
    try:
        with _KAME_LOCK:
            row = _KAME_TALLY.setdefault(
                identity or "?",
                {"total": 0, "provider": 0, "kame": 0, "default": 0,
                 "kinds": {}, "statuses": {}},
            )
            row["total"] += 1
            row[source] = row.get(source, 0) + 1
            row["kinds"][kind] = row["kinds"].get(kind, 0) + 1
            key = str(status) if status is not None else "none"
            row["statuses"][key] = row["statuses"].get(key, 0) + 1
    except Exception:
        pass  # a counter must never be able to end a run


def set_log_level(level) -> None:
    """Set the log verbosity: 'silent' | 'normal' | 'verbose' | 'verbose+errors'.

    Called by the activation extension from the `kame_log_level` plugin setting.
    `verbose+errors` (v1.0.4) = full verbose output PLUS the raw exception dumped
    on every failure (it turns on _KAME_LOG_FULL_ERRORS for you), so you see the
    actual error in the Docker log instead of only KAME's one-line classification.
    The plain `verbose` level is unchanged. Invalid input keeps the current level.
    """
    global _KAME_LOG_LEVEL, _KAME_LOG_FULL_ERRORS
    s = str(level or "").strip().lower().replace(" ", "")
    if s in ("verbose+errors", "verbose_errors", "verboseerrors", "verbose+error", "debug"):
        _KAME_LOG_LEVEL = "verbose"        # behaves exactly like verbose, plus:
        _KAME_LOG_FULL_ERRORS = True       # also dump the full raw error per failure
        return
    if s in ("silent", "normal", "verbose"):
        _KAME_LOG_LEVEL = s


def set_verbose_trace(enabled) -> None:
    """Back-compat shim for the retired `verbose_trace` boolean setting.

    A truthy value selects the richest level ('verbose'); a falsy value is a
    no-op so it never overrides an explicit `kame_log_level`.
    """
    global _KAME_LOG_LEVEL
    if bool(enabled):
        _KAME_LOG_LEVEL = "verbose"


def _lvl_normal() -> bool:
    """True when routine status lines should print (level normal or verbose)."""
    return _KAME_LOG_LEVEL in ("normal", "verbose")


def _lvl_verbose() -> bool:
    """True only at the richest level."""
    return _KAME_LOG_LEVEL == "verbose"


def set_daily_cooldown(seconds) -> None:
    """Set the daily/account-limit cooldown (and adaptive backoff ceiling).

    Called by the activation extension from the `daily_quota_cooldown_seconds`
    plugin setting. Clamped to a sane range; bad input is ignored.
    """
    global _KAME_DAILY_COOLDOWN_S
    try:
        v = float(seconds)
        if 1.0 <= v <= _KAME_HARD_DELAY_CAP_S:
            _KAME_DAILY_COOLDOWN_S = v
            _kame_sync_daily_cooldown()
    except (ValueError, TypeError):
        pass


def _kame_sync_daily_cooldown() -> None:
    """1.9.0.7 (B0.6): the decision core rests a key and model told "daily" for its re-test interval: the setting
    ``daily_quota_cooldown_seconds`` (stock 3600) is that interval. 1.9.1.6: and no key rests longer than
    ``max_hold_seconds`` (stock 3600), whatever the provider states. Never raises."""
    try:
        core = globals().get("_KD")
        if core is not None:
            core.DAILY_COOLDOWN_S = float(_KAME_DAILY_COOLDOWN_S)
            core.MAX_HOLD_S = float(_KAME_MAX_HOLD_S)
    except Exception:
        pass


def _kame_clamped(value, low, high):
    """``value`` as a float inside [low, high], or None when it is not a number."""
    if isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    if v != v:  # NaN
        return None
    return max(low, min(high, v))


def set_max_hold(seconds) -> None:
    """v1.8.0.0: the ceiling on any hold. Clamped to 60-86400; junk is ignored."""
    global _KAME_MAX_HOLD_S
    v = _kame_clamped(seconds, 60.0, 86400.0)
    if v is not None:
        _KAME_MAX_HOLD_S = v
        _kame_sync_daily_cooldown()


def set_unsized_throttle_rest(seconds) -> None:
    """v1.8.0.2: the rest after a throttle that names no wait. Clamped to 0-300."""
    global _KAME_UNSIZED_THROTTLE_REST_S
    v = _kame_clamped(seconds, 0.0, 300.0)
    if v is not None:
        _KAME_UNSIZED_THROTTLE_REST_S = v


def set_unsized_backoff(enabled) -> None:
    """v1.8.1.0: the RESOURCE_EXHAUSTED ladder on or off."""
    global _KAME_UNSIZED_BACKOFF
    flag = _kame_flag(enabled)
    if flag is not None:
        _KAME_UNSIZED_BACKOFF = flag


def set_unsized_backoff_max(seconds) -> None:
    """v1.8.1.0: where the RESOURCE_EXHAUSTED ladder stops growing. Clamped to 1-3600."""
    global _KAME_UNSIZED_BACKOFF_MAX_S
    v = _kame_clamped(seconds, 1.0, 3600.0)
    if v is not None:
        _KAME_UNSIZED_BACKOFF_MAX_S = v


# --- v1.8.1.0: the Hermes switches ------------------------------------------
# Same names, same meaning, same environment variables as the Hermes port, so
# one `.env` line reads the same on both hosts. Every one defaults to what
# KAME did before it existed.
_KAME_ROTATION_DISABLED = False   # KAME off: every call goes straight to A0
_KAME_SPREAD_DISABLED = False     # first ready key in list order, not the least loaded
_KAME_CAROUSEL_DISABLED = False   # one attempt per call: mark the key, hand A0 the error

# `kame_journal.py` holds the events ring, the refusal recorder, the call
# timings and the key-health file. Optional like every other KAME module: a
# half-copied directory costs those four and nothing else.
try:
    from usr.plugins.api_rotation_by_kame import kame_journal as _KJ
except Exception:
    try:
        import kame_journal as _KJ  # running from the plugin directory, e.g. in tests
    except Exception:
        _KJ = None

# 1.8.4.2 (S1): `kame_model_health.py` remembers which models keep failing, across restarts. Optional like
# the rest: without it a reply starts exactly as it did in 1.8.4.1.
try:
    from usr.plugins.api_rotation_by_kame import kame_model_health as _KMH
except Exception:
    try:
        import kame_model_health as _KMH  # running from the plugin directory, e.g. in tests
    except Exception:
        _KMH = None

if _KMH is not None:
    # 1.8.4.2 (S1, review): read the record now, off the event loop - a first run with no record learns it from
    # calls.jsonl on that first read (135 ms on a 4 MB file, measured on the Hermes twin).
    try:
        import threading as _kmh_threading

        _kmh_threading.Thread(target=_KMH.HEALTH.ensure_loaded, name="kame-health-load", daemon=True).start()
    except Exception:
        pass


def set_rotation_disabled(enabled) -> None:
    """v1.8.1.0: turn KAME off without uninstalling it (`KAME_ROTATION_DISABLED`)."""
    global _KAME_ROTATION_DISABLED
    flag = _kame_flag(enabled)
    if flag is not None:
        _KAME_ROTATION_DISABLED = flag


def set_spread_disabled(enabled) -> None:
    """v1.8.1.0: first ready key in list order instead of the least loaded."""
    global _KAME_SPREAD_DISABLED
    flag = _kame_flag(enabled)
    if flag is not None:
        _KAME_SPREAD_DISABLED = flag


def set_voice_on_keys(enabled) -> None:
    """1.9.1.8: the microphone and the speaker of Agent Zero go through KAME's Gemini keys (``kame_voice``)."""
    flag = _kame_flag(enabled)
    if flag is not None and _KVOICE is not None:
        _KVOICE.ON = flag


def _kame_bind_voice() -> None:
    """Take the place of Agent Zero's local voice engines, now or when it loads them. Never raises."""
    if _KVOICE is None or _KBES is None:
        return
    try:
        _KVOICE.start(sys.modules[__name__])
    except Exception:
        pass


def set_carousel_disabled(enabled) -> None:
    """v1.8.1.0: one attempt per call; the refusal is sized and handed to A0."""
    global _KAME_CAROUSEL_DISABLED
    flag = _kame_flag(enabled)
    if flag is not None:
        _KAME_CAROUSEL_DISABLED = flag


def set_recorder_disabled(enabled) -> None:
    """v1.8.1.0: stop writing refusals.jsonl."""
    flag = _kame_flag(enabled)
    if flag is not None and _KJ is not None:
        _KJ.RECORDER_ON = not flag


def set_call_timings_disabled(enabled) -> None:
    """v1.8.1.0: stop writing calls.jsonl."""
    flag = _kame_flag(enabled)
    if flag is not None and _KJ is not None:
        _KJ.TIMINGS_ON = not flag


def set_share_pool_health(enabled) -> None:
    """v1.8.1.0: keep key holds on disk so they survive a restart (default on)."""
    flag = _kame_flag(enabled)
    if flag is not None and _KJ is not None:
        _KJ.SHARE_HEALTH_ON = flag


# --- v1.8.2.7: the model fallback list, speed and the wait bound ------------
# Agent Zero has no model fallback chain of its own (read on v2.14), so the list
# lives in KAME's settings: models the user picked, in order. Empty = nothing
# ever switches (the 1.8.1.8 behaviour). Every call starts on the configured
# model; the list is used only while that model cannot answer.
_KAME_FALLBACK_MODELS: list = []      # [{"provider", "name", "api_base", "label"}]
_KAME_FAILOVER_AFTER_S = 60.0         # every key resting longer than this -> next model; 0 = never
_KAME_MAX_TOTAL_WAIT_S = 0.0          # stop waiting and show the error after this; 0 = never
_KAME_HEDGE_MODE = "adaptive"         # off | adaptive | max ("speed boost")
_KAME_HEDGE_MAX_LEGS = 3              # one call + at most two backups
_KAME_PROBE_BURST_MAX = 16            # keys asked together when a pool runs dry; 0 = one by one

try:
    from usr.plugins.api_rotation_by_kame import kame_hedging as _KH
except Exception:
    try:
        import kame_hedging as _KH  # running from the plugin directory, e.g. in tests
    except Exception:
        _KH = None


def _kame_optional(name):
    """One optional KAME module, installed path first (never raises)."""
    import importlib as _importlib
    for qualified in (f"usr.plugins.api_rotation_by_kame.{name}", name):
        try:
            return _importlib.import_module(qualified)
        except Exception:
            continue
    return None


# v1.8.2.7 (Hermes 1.8.2.3 - 1.8.2.7 parity): learned per-minute pacing, the
# latency tiebreak, the region in the pool identity and the stitcher that
# continues a cut answer. Each is optional like every other KAME module.
_KP = _kame_optional("kame_pacing")
_KL = _kame_optional("kame_latency")
_KR = _kame_optional("kame_region")
_KS = _kame_optional("kame_stitch")
# 1.8.4.0 (E5, E6): what KAME did over time and the last 24 hours. Display only; optional like the rest.
_KLIFE = _kame_optional("kame_lifetime")
# 1.9.1.6: the fallback presets the person saved. Missing, none is shown.
_KPRE = _kame_optional("kame_presets")
_KBES = _kame_optional("kame_beside")       # 1.9.1.8: one answer from several requests, for the voice
_KVOICE = _kame_optional("kame_voice")      # 1.9.1.8: Agent Zero's microphone and speaker on the user's Gemini keys


def _kame_life(method, *args, **kwargs) -> None:
    """One call into the lifetime counters. Nothing here raises and nothing reads a number back."""
    try:
        if _KLIFE is not None:
            getattr(_KLIFE.LIFETIME, method)(*args, **kwargs)
    except Exception:
        pass

_KAME_STREAM_SILENCE_S = 0.0          # wait for the first token; 0 = off (Hermes default)
_KAME_STREAM_RESUME_LIMIT = -1        # continuations of one cut answer; -1 = no limit, 0 = off
_KAME_STREAM_STITCH_DISABLED = False
_KAME_HEDGING_DISABLED = False        # the Hermes switch; same as hedge_mode off
_KAME_PACING_RPM_OVERRIDES = ""
_KAME_KEY_RESERVE = ""                # 1.8.4.0 (E4): labels of the keys used last
_KAME_PROMPT_CACHING = "auto"         # 1.8.4.0 (E1): auto | off
_KAME_KEY_REGION_OVERRIDES = ""
_KAME_NO_PREFILL = set()              # identities whose provider refused a trailing assistant turn
_KAME_SEEDED = set()                  # (identity, reasoning) whose backup trigger was seeded
_KAME_HEDGE_NUMBERS = {               # Hermes names, defaults and ranges
    "hedge_budget_pct": (10.0, 0.0, 50.0),
    "hedge_burst": (3.0, 1.0, 10.0),
    "hedge_quantile": (90.0, 50.0, 99.0),
    "hedge_cold_s": (6.0, 0.5, 120.0),
    "hedge_cold_reasoning_s": (30.0, 2.0, 300.0),
    "hedge_max_prompt_tokens": (32000.0, 1000.0, 1000000.0),
}
_KAME_HEDGE_VALUES = {k: v[0] for k, v in _KAME_HEDGE_NUMBERS.items()}
#: v1.8.4.3 (A2): how long a reply may stay quiet after it started thinking, with nothing shown, before a rescue
#: leg is asked. None = learned for each model (kame_hedging.quiet_bound), 0 = the watch is off (1.8.4.2
#: exactly), a number = that many seconds for every model.
_KAME_THOUGHT_QUIET_S = None


def set_thought_quiet(value) -> None:
    """v1.8.4.3 (A2): ``thought_quiet_s``. Empty or None = learned, 0 = off, 0.5-120 = that many seconds.
    Anything that is not a number leaves the setting as it is."""
    global _KAME_THOUGHT_QUIET_S
    if value is None or (isinstance(value, str) and not value.strip()):
        _KAME_THOUGHT_QUIET_S = None
        return
    v = _kame_clamped(value, 0.0, 120.0)
    if v is not None:
        _KAME_THOUGHT_QUIET_S = v


#: v1.9.0.1 (A14): how long an answer that has begun to show may stay silent before KAME cuts it and asks again to
#: continue it. None = 45 s, 0 = no watch. The thought watch above is for a reply that shows nothing yet.
_KAME_ANSWER_QUIET_S = None
_KAME_ANSWER_QUIET_DEFAULT_S = 45.0


def set_answer_quiet(value) -> None:
    """v1.9.0.1 (A14): ``answer_quiet_s``. Empty or None = 45 s, 0 = off, 0-600 = that many seconds.
    Anything that is not a number leaves the setting as it is."""
    global _KAME_ANSWER_QUIET_S
    if value is None or (isinstance(value, str) and not value.strip()):
        _KAME_ANSWER_QUIET_S = None
        return
    v = _kame_clamped(value, 0.0, 600.0)
    if v is not None:
        _KAME_ANSWER_QUIET_S = v


def _kame_answer_quiet_s() -> float:
    """v1.9.0.1 (A14): the answer quiet limit in seconds; 0 means no watch."""
    if _KAME_ANSWER_QUIET_S is None:
        return _KAME_ANSWER_QUIET_DEFAULT_S
    return max(0.0, float(_KAME_ANSWER_QUIET_S))


def _kame_quiet_bound(identity, reasoning):
    """v1.8.4.3 (A2): the quiet bound for this pool in seconds, or None when the watch is off."""
    if _KAME_THOUGHT_QUIET_S is not None:
        return None if _KAME_THOUGHT_QUIET_S <= 0 else float(_KAME_THOUGHT_QUIET_S)
    if _KH is None:
        return 20.0
    try:
        return float(_KH.HEDGE_TRACKER.quiet_bound(identity, reasoning))
    except Exception:
        return 20.0


def _kame_hedge_mode() -> str:
    return "off" if _KAME_HEDGING_DISABLED else _KAME_HEDGE_MODE


def _kame_sync_hedging():
    if _KH is not None:
        _KH.configure(hedge_mode=_kame_hedge_mode(), **_KAME_HEDGE_VALUES)


#: 1.8.2.9: the kinds of refusal that step "Faster" back to Balanced for the model.
_KAME_QUOTA_KINDS = _KH.QUOTA_KINDS if _KH is not None else frozenset()


def _kame_ledger(kind, n=1) -> None:
    """1.8.2.9: one add to the speed ledger (replies, backup, race, burst, circle). Never raises."""
    try:
        if _KH is not None:
            _KH.SPEED_LEDGER.note(kind, n)
    except Exception:
        pass


def set_hedge_number(name, value) -> None:
    """v1.8.2.7: one of the Hermes speed-boost numbers (budget, burst, quantile, cold, prompt)."""
    row = _KAME_HEDGE_NUMBERS.get(name)
    if row is None:
        return
    v = _kame_clamped(value, row[1], row[2])
    if v is not None:
        _KAME_HEDGE_VALUES[name] = v
        _kame_sync_hedging()


#: v1.8.2.8 (Hermes decisions/0028): three choices that replace a number a
#: person had to guess. The numbers above are read only under "timed".
_KAME_MODEL_SWITCH = "auto"      # auto | timed | never
_KAME_FIRST_TOKEN_MODE = "auto"  # auto | timed | off
_KAME_REPLY_NOTICE = "never"     # always | switches | never (1.9.0.9, owner point 89: off by default here)
_KAME_CHOICES = {
    "model_switch": ("auto", "timed", "never"),
    "first_token_wait": ("auto", "timed", "off"),
    "reply_notice": ("always", "switches", "never"),
}


def _kame_choice(name, value, current):
    v = str(value or "").strip().lower()
    return v if v in _KAME_CHOICES[name] else current


def set_model_switch(value) -> None:
    """v1.8.2.8: when the fallback list answers - auto / timed / never."""
    global _KAME_MODEL_SWITCH
    _KAME_MODEL_SWITCH = _kame_choice("model_switch", value, _KAME_MODEL_SWITCH)


def set_first_token_wait(value) -> None:
    """v1.8.2.8: how long a silent key is waited for - auto / timed / off."""
    global _KAME_FIRST_TOKEN_MODE
    _KAME_FIRST_TOKEN_MODE = _kame_choice("first_token_wait", value, _KAME_FIRST_TOKEN_MODE)


def set_reply_notice(value) -> None:
    """v1.8.2.8: the line naming the model of each reply - always / switches / never."""
    global _KAME_REPLY_NOTICE
    _KAME_REPLY_NOTICE = _kame_choice("reply_notice", value, _KAME_REPLY_NOTICE)


def set_stream_silence_timeout(seconds) -> None:
    """v1.8.2.7: wait for the first token - a key silent this long is dropped (0 = off).
    v1.8.2.8: a number is a choice of its own - above 0 is "timed", 0 turns a
    timed wait off (`first_token_wait`, set after it, still wins)."""
    global _KAME_STREAM_SILENCE_S, _KAME_FIRST_TOKEN_MODE
    v = _kame_clamped(seconds, 0.0, 3600.0)
    if v is not None:
        _KAME_STREAM_SILENCE_S = v
        if v > 0:
            _KAME_FIRST_TOKEN_MODE = "timed"
        elif _KAME_FIRST_TOKEN_MODE == "timed":
            _KAME_FIRST_TOKEN_MODE = "off"


def set_stream_resume_limit(n) -> None:
    """v1.8.2.7: how often one cut answer may be continued (-1 = no limit, 0 = never)."""
    global _KAME_STREAM_RESUME_LIMIT
    v = _kame_clamped(n, -1.0, 10.0)
    if v is not None:
        _KAME_STREAM_RESUME_LIMIT = int(v)


#: 1.8.3.0 (A6): "Ignore my fallback list" (Hermes `never_fall_back_to_another_model`). On: the list is
#: never used and KAME waits for the keys, however long that takes.
_KAME_NO_MODEL_FALLBACK = False


def set_no_model_fallback(enabled) -> None:
    global _KAME_NO_MODEL_FALLBACK
    flag = _kame_flag(enabled)
    if flag is not None:
        _KAME_NO_MODEL_FALLBACK = flag


def set_stream_stitch_disabled(enabled) -> None:
    global _KAME_STREAM_STITCH_DISABLED
    flag = _kame_flag(enabled)
    if flag is not None:
        _KAME_STREAM_STITCH_DISABLED = flag


def set_hedging_disabled(enabled) -> None:
    global _KAME_HEDGING_DISABLED
    flag = _kame_flag(enabled)
    if flag is not None:
        _KAME_HEDGING_DISABLED = flag
        _kame_sync_hedging()


def set_pacing_rpm_overrides(raw) -> None:
    """v1.8.2.7: ``provider:model-pattern=rpm`` entries (comma separated)."""
    global _KAME_PACING_RPM_OVERRIDES
    _KAME_PACING_RPM_OVERRIDES = str(raw or "").strip()[:4000]
    if _KP is not None:
        _KP.SETTINGS["pacing_rpm_overrides"] = _KAME_PACING_RPM_OVERRIDES
        try:
            _KP.PACER._synced_at.clear()
        except Exception:
            pass


def set_prompt_caching(value) -> None:
    """1.8.4.0 (E1): ``auto`` honours the host's prompt cache and drops it for a model that
    refuses it; ``off`` never sends it."""
    global _KAME_PROMPT_CACHING
    text = str(value or "").strip().lower()
    if text in ("auto", "off"):
        _KAME_PROMPT_CACHING = text


def set_key_reserve(raw) -> None:
    """1.8.4.0 (E4): the short key labels the panel shows, comma separated. A reserve key is
    used only when every other key of that model cannot answer, and never as a backup."""
    global _KAME_KEY_RESERVE
    _KAME_KEY_RESERVE = str(raw or "").strip()[:4000]
    if _KP is not None:
        _KP.SETTINGS["key_reserve"] = _KAME_KEY_RESERVE
        try:
            _KP.PACER._synced_at.clear()
        except Exception:
            pass


def set_key_region_overrides(raw) -> None:
    """v1.8.2.7: ``key-fingerprint=region`` entries, for an endpoint that hides its region."""
    global _KAME_KEY_REGION_OVERRIDES
    _KAME_KEY_REGION_OVERRIDES = str(raw or "").strip()[:4000]


def parse_fallback_models(raw) -> list:
    """The fallback list from the setting: one ``provider/model`` per line (or
    comma / semicolon separated), optionally ``provider/model @ https://api-base``.
    The model part may itself contain slashes (``openrouter/meta-llama/x``).
    Junk entries are dropped; duplicates keep their first place. Never raises."""
    items = raw if isinstance(raw, (list, tuple)) else re.split(r"[\n,;]+", str(raw or ""))
    out, seen = [], set()
    for item in items:
        if isinstance(item, dict):
            provider = str(item.get("provider") or "").strip().lower()
            name = str(item.get("name") or item.get("model") or "").strip()
            base = str(item.get("api_base") or "").strip()
        else:
            text = str(item or "").strip()
            if not text or text.startswith("#"):
                continue
            base = ""
            # " @ base" or "@http(s)://": a bare "@" belongs to the model name
            # (vertex_ai/claude-sonnet-4@20250514, review 2026-10-17).
            parts = re.split(r"\s+@\s*|@(?=https?://)", text, maxsplit=1)
            if len(parts) == 2:
                text, base = parts[0].strip(), parts[1].strip()
            if "/" not in text:
                continue
            provider, name = (part.strip() for part in text.split("/", 1))
            provider = provider.lower()
        if not provider or not name or not re.fullmatch(r"[a-z0-9_.\-]+", provider):
            continue
        ident = f"{provider}:{name.lower()}"
        if ident in seen:
            continue
        seen.add(ident)
        out.append({"provider": provider, "name": name, "api_base": base,
                    "label": f"{provider}/{name}", "identity": ident})
    return out[:12]


_FALLBACK_CAP = 12


def merge_fallback_rows(rows, existing="") -> dict:
    """1.8.2.9 (U5): the saved list text for the rows the editor sends, merged with what is saved.

    ``rows`` is ``[{provider, name, api_base?}]`` in the order shown. A row with a provider AND a
    model becomes one ``provider/name[ @ api_base]`` line; a row whose provider and model match a
    saved line keeps that line as written (casing, a hand-written ``@ api_base``) unless the row
    carries an endpoint of its own. Every saved item `parse_fallback_models` cannot read (a
    comment, a note) is kept after the list, untouched. At most 12 entries are saved; the reply
    counts the half-filled rows and the ones left out. Pure; never raises."""
    saved = {}
    junk = []
    for item in re.split(r"[\n,;]+", str(existing or "")):
        text = item.strip()
        if not text:
            continue
        parsed = parse_fallback_models(text)
        if parsed:
            saved.setdefault((parsed[0]["provider"], parsed[0]["name"].lower()), (text, parsed[0]["api_base"]))
        else:
            junk.append(text)
    lines, seen = [], set()
    incomplete = left_out = 0
    for row in rows if isinstance(rows, (list, tuple)) else []:
        row = row if isinstance(row, dict) else {}
        provider = str(row.get("provider") or "").strip().lower()
        name = str(row.get("name") or row.get("model") or "").strip()
        base = str(row.get("api_base") or "").strip()
        if (not provider or not name or not re.fullmatch(r"[a-z0-9_.\-]+", provider)
                or re.search(r"[\n\r,;]", name) or re.search(r"[\n\r,;]", base)):
            # a separator inside a name or an endpoint would split into extra entries on save (review L4)
            incomplete += 1
            continue
        slot = (provider, name.lower())
        if slot in seen:
            continue
        seen.add(slot)
        if len(lines) >= _FALLBACK_CAP:
            left_out += 1
            continue
        old = saved.get(slot)
        if old and not base:
            lines.append(old[0])
        else:
            lines.append(f"{provider}/{name}" + (f" @ {base}" if base else ""))
    text = "\n".join(lines + junk)
    return {"text": text, "entries": parse_fallback_models(text), "saved": len(lines),
            "incomplete": incomplete, "left_out": left_out, "kept": len(junk)}


def set_fallback_models(raw) -> None:
    """v1.8.2.7: KAME's own model fallback list (see `parse_fallback_models`)."""
    global _KAME_FALLBACK_MODELS
    try:
        _KAME_FALLBACK_MODELS = parse_fallback_models(raw)
    except Exception:
        pass


# --- 1.9.0.9 (decisions/0009, RULES P17): one lane per role -------------------------------------------------
# The chat (main) lane walks `fallback_models`; the utility lane (every background job: titles, memory,
# compression, documents) walks `utility_fallback_models` and nothing else - never the chat's model or list unless
# the user wrote them in the utility's own list. Lists may be kept per Agent Zero model preset (`preset_lists`):
# choosing a preset in Agent Zero also chooses its lists. A model in `no_fallback_models` stays on its own keys.

_KAME_UTILITY_FALLBACK_MODELS: list = []
_KAME_UTILITY_FALLBACK = True            # the utility lane's own "Fallback" switch (off: its model's keys only)
_KAME_NO_FALLBACK_IDS: set = set()       # identities whose lane never leaves them
_KAME_RESERVE_IDS: set = set()           # 1.9.1.8: asked only when the models without the mark cannot answer or take over 5 s
_KAME_PRESET_LISTS: dict = {}            # preset name (casefolded) -> {"main": [entries], "utility": [entries]}
LANE_MAIN, LANE_UTILITY = "main", "utility"   # the embedding lane has no list: it rotates its own keys only


def set_utility_fallback_models(raw) -> None:
    """1.9.0.9: the utility model's own fallback list (same format as ``fallback_models``)."""
    global _KAME_UTILITY_FALLBACK_MODELS
    try:
        _KAME_UTILITY_FALLBACK_MODELS = parse_fallback_models(raw)
    except Exception:
        pass


def set_utility_fallback(value) -> None:
    """1.9.0.9: the utility lane's switch: ``on`` walks its list, ``off`` keeps it on its model's keys."""
    global _KAME_UTILITY_FALLBACK
    text = str(value if value is not None else "").strip().lower()
    if text in ("on", "true", "1", "yes"):
        _KAME_UTILITY_FALLBACK = True
    elif text in ("off", "false", "0", "no"):
        _KAME_UTILITY_FALLBACK = False


def parse_no_fallback(raw) -> set:
    """``provider/model`` (or ``provider:model``) per line -> identities. Never raises."""
    out = set()
    try:
        for item in (raw if isinstance(raw, (list, tuple, set)) else re.split(r"[\n,;]+", str(raw or ""))):
            text = str(item or "").strip()
            if not text or text.startswith("#"):
                continue
            head = text.split("/", 1)[0]
            provider, sep, name = text.partition(":") if ":" in head else text.partition("/")
            if sep and provider.strip() and name.strip():
                out.add(f"{provider.strip().lower()}:{name.strip().lower()}")
    except Exception:
        pass
    return out


def set_no_fallback_models(raw) -> None:
    """1.9.0.9: the models whose lane never leaves them (the per-model "no fallback" switch)."""
    global _KAME_NO_FALLBACK_IDS
    _KAME_NO_FALLBACK_IDS = parse_no_fallback(raw)


def set_reserve_models(raw) -> None:
    """1.9.1.8: the models the user marked "Reserve" (the same text as ``no_fallback_models``)."""
    global _KAME_RESERVE_IDS
    _KAME_RESERVE_IDS = parse_no_fallback(raw)


def _kame_reserved(identity) -> bool:
    ident = str(identity or "").strip().lower()
    return bool(ident) and any(_kame_names_match(ident, p) for p in _KAME_RESERVE_IDS)


def parse_preset_lists(raw) -> dict:
    """``{preset: {"main": text|rows, "utility": text|rows}}`` (a dict or its JSON) -> parsed entries per preset,
    keyed by the casefolded preset name. Junk is dropped; never raises."""
    import json as _json
    out = {}
    try:
        data = raw if isinstance(raw, dict) else (_json.loads(raw) if str(raw or "").strip() else {})
        for name, lanes in dict(data or {}).items():
            key = str(name or "").strip().casefold()
            if not key or not isinstance(lanes, dict):
                continue
            row = {}
            for lane in (LANE_MAIN, LANE_UTILITY):
                if lane in lanes:
                    row[lane] = parse_fallback_models(lanes.get(lane) or "")
            if row:
                out[key] = row
    except Exception:
        return {}
    return out


def set_preset_lists(raw) -> None:
    """1.9.0.9: the lists kept for each Agent Zero model preset."""
    global _KAME_PRESET_LISTS
    _KAME_PRESET_LISTS = parse_preset_lists(raw)


def _kame_effective_preset(agent=None) -> str:
    """The Agent Zero preset this chat runs on (its own pick first), ``""`` when unknown. Never raises."""
    try:
        import importlib
        mc = importlib.import_module("plugins._model_config.helpers.model_config")
        agent = agent if agent is not None else _kame_frame_agent()
        fn = getattr(mc, "get_effective_preset_name", None) or getattr(mc, "get_configured_preset_name", None)
        return str(fn(agent) or "") if fn is not None else ""
    except Exception:
        return ""


def lane_lists(preset="") -> dict:
    """``{"main": [...], "utility": [...]}`` in force for ``preset``: the preset's own lists where it has them, else
    the plain settings. Pure on the module state."""
    own = _KAME_PRESET_LISTS.get(str(preset or "").strip().casefold()) or {}
    return {LANE_MAIN: list(own.get(LANE_MAIN, _KAME_FALLBACK_MODELS)),
            LANE_UTILITY: list(own.get(LANE_UTILITY, _KAME_UTILITY_FALLBACK_MODELS))}


def _kame_lane(ctx) -> str:
    """The call's lane: the conversation is the main lane, every background job the utility lane."""
    return LANE_MAIN if _kame_main(ctx) else LANE_UTILITY


def _kame_lane_list(ctx) -> list:
    """The fallback list of THIS call's lane (its chat's preset), read once per call. A model the user marked "no
    fallback" and a utility lane switched off have none (the main lane's switch is ``model_switch``)."""
    if "lane_list" in ctx:
        return ctx["lane_list"]
    lane = _kame_lane(ctx)
    out = []
    try:
        if not _kame_pinned(ctx.get("identity", "")):
            if lane == LANE_MAIN or _KAME_UTILITY_FALLBACK:
                preset = _kame_effective_preset() if _KAME_PRESET_LISTS else ""
                out = lane_lists(preset)[lane]
    except Exception:
        out = list(_KAME_FALLBACK_MODELS) if lane == LANE_MAIN else list(_KAME_UTILITY_FALLBACK_MODELS)
    ctx["lane_list"] = out
    return out


def _kame_pinned(identity) -> bool:
    """1.9.0.9: the user's per-model "no fallback": a reply on this model stays on its keys."""
    try:
        ident = str(identity or "").strip().lower()
        return bool(ident) and any(_kame_names_match(ident, p) for p in _KAME_NO_FALLBACK_IDS)
    except Exception:
        return False


def set_failover_after(seconds) -> None:
    """v1.8.2.7: how long every key may rest before the next model answers (0-3600).
    v1.8.2.8: a number is a choice of its own - 0 is "never", a time other than
    the default is "timed" (`model_switch`, set after it, still wins)."""
    global _KAME_FAILOVER_AFTER_S, _KAME_MODEL_SWITCH
    v = _kame_clamped(seconds, 0.0, 3600.0)
    if v is not None:
        _KAME_FAILOVER_AFTER_S = v
        if v <= 0:
            _KAME_MODEL_SWITCH = "never"
        elif v != 60.0:
            _KAME_MODEL_SWITCH = "timed"


def set_max_total_wait(seconds) -> None:
    """v1.8.2.7: stop waiting and hand Agent Zero the last error after this (0 = never)."""
    global _KAME_MAX_TOTAL_WAIT_S
    v = _kame_clamped(seconds, 0.0, 604800.0)
    if v is not None:
        _KAME_MAX_TOTAL_WAIT_S = v


def set_hedge_mode(mode) -> None:
    """v1.8.2.7: speed boost - off, adaptive (default) or max."""
    global _KAME_HEDGE_MODE
    text = str(mode or "").strip().lower()
    if text in ("off", "adaptive", "max"):
        _KAME_HEDGE_MODE = text
        _kame_sync_hedging()


def set_hedge_max_legs(n) -> None:
    """v1.8.2.7: one call plus at most n-1 backups (1-3)."""
    global _KAME_HEDGE_MAX_LEGS
    v = _kame_clamped(n, 1.0, 3.0)
    if v is not None:
        _KAME_HEDGE_MAX_LEGS = int(v)


def set_probe_burst(n) -> None:
    """v1.8.2.7: the most keys asked together when a pool runs dry (0-32)."""
    global _KAME_PROBE_BURST_MAX
    v = _kame_clamped(n, 0.0, 32.0)
    if v is not None:
        _KAME_PROBE_BURST_MAX = int(v)


def current_settings() -> dict:
    """Every setting KAME understands, as it is in force right now."""
    return {
        "fallback_models": "\n".join(e["label"] + (f" @ {e['api_base']}" if e.get("api_base") else "")
                                     for e in _KAME_FALLBACK_MODELS),
        "model_switch": _KAME_MODEL_SWITCH,
        "utility_fallback_models": "\n".join(e["label"] + (f" @ {e['api_base']}" if e.get("api_base") else "")
                                             for e in _KAME_UTILITY_FALLBACK_MODELS),
        "utility_fallback": "on" if _KAME_UTILITY_FALLBACK else "off",
        "no_fallback_models": "\n".join(sorted(_KAME_NO_FALLBACK_IDS)),
        "reserve_models": "\n".join(sorted(_KAME_RESERVE_IDS)),
        # 1.9.0.9: each preset's own lists, as the labels the setting is written in
        "preset_lists": json.dumps({preset: {lane: "\n".join(e["label"] + (f" @ {e['api_base']}" if e.get("api_base") else "")
                                                             for e in entries)
                                             for lane, entries in lanes.items()}
                                    for preset, lanes in sorted(_KAME_PRESET_LISTS.items())}, sort_keys=True)
                        if _KAME_PRESET_LISTS else "",
        "failover_after_seconds": _KAME_FAILOVER_AFTER_S,
        "max_total_wait_seconds": _KAME_MAX_TOTAL_WAIT_S,
        "first_token_wait": _KAME_FIRST_TOKEN_MODE,
        "reply_notice": _KAME_REPLY_NOTICE,
        "hedge_mode": _KAME_HEDGE_MODE,
        "hedge_max_legs": _KAME_HEDGE_MAX_LEGS,
        "probe_burst_max_legs": _KAME_PROBE_BURST_MAX,
        "stream_silence_timeout_seconds": _KAME_STREAM_SILENCE_S,
        "stream_resume_limit": _KAME_STREAM_RESUME_LIMIT,
        "stream_stitch_disabled": _KAME_STREAM_STITCH_DISABLED,
        "hedging_disabled": _KAME_HEDGING_DISABLED,
        "pacing_rpm_overrides": _KAME_PACING_RPM_OVERRIDES,
        "key_region_overrides": _KAME_KEY_REGION_OVERRIDES,
        "key_reserve": _KAME_KEY_RESERVE,
        "prompt_caching": _KAME_PROMPT_CACHING,
        **{name: _KAME_HEDGE_VALUES[name] for name in _KAME_HEDGE_NUMBERS},
        "thought_quiet_s": "" if _KAME_THOUGHT_QUIET_S is None else _KAME_THOUGHT_QUIET_S,   # 1.8.4.3 (A2)
        "answer_quiet_s": _kame_answer_quiet_s(),                                             # 1.9.0.1 (A14)
        "kame_log_level": _KAME_LOG_LEVEL,
        "daily_quota_cooldown_seconds": _KAME_DAILY_COOLDOWN_S,
        "max_hold_seconds": _KAME_MAX_HOLD_S,
        "unsized_throttle_rest_seconds": _KAME_UNSIZED_THROTTLE_REST_S,
        "unsized_throttle_backoff": _KAME_UNSIZED_BACKOFF,
        "unsized_backoff_max_seconds": _KAME_UNSIZED_BACKOFF_MAX_S,
        "key_log_style": _KAME_KEY_LOG_STYLE,
        "kame_log_full_errors": _KAME_LOG_FULL_ERRORS,
        "kame_collapse_storm_logs": _KAME_COLLAPSE_STORM_LOGS,
        "kame_wait_notice": _KAME_WAIT_NOTICE,
        # 1.8.3.0: the same two, under Hermes' names (the opposite switch)
        "storm_collapse_disabled": not _KAME_COLLAPSE_STORM_LOGS,
        "live_status_disabled": not _KAME_WAIT_NOTICE,
        "never_fall_back_to_another_model": _KAME_NO_MODEL_FALLBACK,
        "rotation_disabled": _KAME_ROTATION_DISABLED,
        "spread_disabled": _KAME_SPREAD_DISABLED,
        "carousel_disabled": _KAME_CAROUSEL_DISABLED,
        "voice_on_keys": bool(_KVOICE is not None and _KVOICE.ON),
        "refusal_recorder_disabled": (not _KJ.RECORDER_ON) if _KJ is not None else True,
        "call_timings_disabled": (not _KJ.TIMINGS_ON) if _KJ is not None else True,
        "share_pool_health": bool(_KJ.SHARE_HEALTH_ON) if _KJ is not None else False,
    }


_KAME_LAST_SETTINGS = None


def note_setting_changes() -> list:
    """Put every setting that changed since the last activation on the timeline.

    Called by the activation after the config and the environment are applied.
    The first call only remembers; later calls record one `setting` event per
    changed value, so "did that setting help?" can be read against the events
    around it instead of guessed. Returns the changed names.
    """
    global _KAME_LAST_SETTINGS
    now_settings = current_settings()
    before, _KAME_LAST_SETTINGS = _KAME_LAST_SETTINGS, now_settings
    if before is None:
        return []
    changed = [k for k in now_settings if before.get(k) != now_settings[k]]
    for name in changed:
        _kame_event("setting", reason=f"{name}: {before.get(name)} -> {now_settings[name]}")
        if _KJ is not None:
            _KJ.record_change("%s: %s" % (name, " · ".join(str(now_settings[name]).split("\n")) or "empty"))
    return changed


def _kame_event(kind, identity="", key="", reason="", code=None, seconds=None,
                detail="", sized_by="", error_type=""):
    """One row on the events timeline. Never raises; never a raw key."""
    try:
        counted = _KAME_COUNT_OF_KIND.get(kind)
        if counted:
            _KAME_COUNTS[counted] += 1
            if kind == "wait" and isinstance(seconds, (int, float)) and not isinstance(seconds, bool):
                _KAME_COUNTS["waited_s"] += max(0.0, float(seconds))
    except Exception:
        pass
    if _KJ is None:
        return
    try:
        try:
            job = _KAME_JOB.get()
        except Exception:
            job = ""
        try:
            _KJ.EVENTS.add(kind, identity=identity, key=_key_short_id(key) if key else "",
                           reason=reason, code=code, seconds=seconds, detail=detail,
                           sized_by=sized_by, job=job, task=_KAME_TASK.get(), error_type=error_type)
        except TypeError:  # an older kame_journal.py beside this engine
            _KJ.EVENTS.add(kind, identity=identity, key=_key_short_id(key) if key else "",
                           reason=reason, code=code, seconds=seconds, detail=detail,
                           sized_by=sized_by)
    except Exception:
        pass


# What each failure kind is called on the timeline. Short, and about the key.
_KAME_EVENT_REASON = {
    "per_minute": "throttled",
    "daily": "daily quota",
    "insufficient_quota": "out of credit",
    "server": "provider busy",
    "timeout": "no answer in time",
    "auth": "credential refused",
    "revoked": "not a valid key",
    "denied": "not allowed on this model",
    "other": "unrecognised error",
}


def _kame_event_kind(kind: str) -> str:
    if kind in ("auth", "revoked"):
        return "invalid_key"
    if kind == "denied":
        return "denied_model"
    return "rotation"


def quota_report() -> dict:
    """What `/kame-quota` shows: the pool report, whose rows carry why and how."""
    return pool_report()


def reset_counts() -> None:
    """`/kame-quota reset`: session counters and the tally start again.

    As on Hermes, live rests are left alone — `reset_pool` is the one that
    starts every key from zero.
    """
    with _KAME_LOCK:
        for name in list(_KAME_STATS):
            _KAME_STATS[name] = 0
        for name in list(_KAME_COUNTS):
            _KAME_COUNTS[name] = 0.0 if name == "waited_s" else 0
        _KAME_TALLY.clear()


def _kame_zero_key(kd) -> None:
    """One key row starts again as if it had never been tried. Call under `_KAME_LOCK`."""
    for field in ("sick_until", "last_sick_at", "consecutive_rl",
                  "consecutive_server", "consecutive_refusals",
                  "consecutive_denials", "consecutive_unsized",
                  "retired_at", "short_streak", "last_hold_until"):
        kd[field] = 0
    for field in ("rest_label", "hold_kind", "hold_scope",
                  "last_hold_kind", "last_hold_window", "last_hold_sized_by"):
        kd[field] = ""
    kd["model_until"] = 0
    kd["model_kind"] = kd["model_scope"] = ""
    kd["_hold_projection"] = 0


def wake_model(identity) -> int:
    """1.8.2.9 (U2, "Wake this model"): the keys of ONE model start again, and the model is no
    longer known busy. Returns how many keys. Never touches a key or a setting.

    The holds kept on disk for those keys go too (as `note_answer` does after a good answer);
    the other models' keys keep their rests, except that a key shared with another model of the
    same provider loses its account-wide hold, which is what "this key is fine again" means.
    """
    keys = []
    with _KAME_LOCK:
        for ident, state in _KAME_KEY_HEALTH.items():
            if not _kame_names_match(ident, identity):
                continue
            provider = _kame_paid_from(ident)
            for key, kd in (state.get("keys") or {}).items():
                _kame_zero_key(kd)
                keys.append((ident, key))
                _KAME_ACCOUNT_HOLDS.pop((provider, key), None)
                _KAME_STATED_RL.pop((ident, key), None)
        for ident in [i for i in _KAME_NO_ANSWER_SINCE if _kame_names_match(i, identity)]:
            _KAME_NO_ANSWER_SINCE.pop(ident, None)
    _kame_clear_busy(identity)
    if _KJ is not None:
        for ident, key in keys:
            try:
                _KJ.note_answer(ident, key)
            except Exception:
                pass
    _kame_event("setting", reason=f"{len(keys)} key(s) of {_kame_model_label(identity)} start again from zero")
    return len(keys)


def forget_busy(identity) -> bool:
    """1.8.2.9 (U2, "Try this model now"): the model is not known busy any more, so the next
    reply starts on it. Its keys are not touched. True when it was known busy."""
    now = time.time()
    with _KAME_LOCK:
        was_busy, _stamp = _kame_busy_state(identity, now)
    _kame_clear_busy(identity)
    try:
        if _KMH is not None:      # 1.8.4.2 (S1b): the remembered trouble too - the next reply starts on it
            _KMH.HEALTH.forget(lambda ident: _kame_names_match(ident, identity))
    except Exception:
        pass
    if was_busy:
        _kame_event("setting", reason=f"{_kame_model_label(identity)} will be asked again now")
    return was_busy


#: What `reset_pool` last cleared, in words, for the command and the page to show (1.9.0.5, E3).
_KAME_LAST_RESET = {"sentence": ""}

_KAME_RESET_KIND_WORDS = {
    "daily": "daily", "per_minute": "per minute", "insufficient_quota": "out of credit", "server": "busy server",
    "auth": "key refused", "revoked": "key refused", "denied": "model not allowed", "timeout": "no answer",
    "other": "other",
}


def _kame_plural(n: int, one: str, many: str = "") -> str:
    return f"{n} {one if n == 1 else (many or one + 's')}"


def _kame_reset_sentence(now: float) -> str:
    """What a reset is about to forget, in one sentence. Counts only, never a key. Call under `_KAME_LOCK`."""
    resting = {}                                # (provider, key) -> kind word
    longest = 0.0
    for identity, state in _KAME_KEY_HEALTH.items():
        provider = str(identity).split(":", 1)[0]
        for key, kd in (state.get("keys") or {}).items():
            until = float(kd.get("sick_until") or 0)
            if until <= now:
                continue
            longest = max(longest, until - now)
            kind = kd.get("last_hold_kind") or ""
            slot = (provider, key)
            if slot not in resting or (kind and resting[slot] == ""):
                resting[slot] = kind
    for slot, kind in list(resting.items()):
        if not kind:
            kind = (_KAME_ACCOUNT_HOLDS.get(slot) or {}).get("kind") or "other"
        resting[slot] = _KAME_RESET_KIND_WORDS.get(kind, "other")
    accounts = sum(1 for hold in _KAME_ACCOUNT_HOLDS.values() if float(hold.get("until", 0) or 0) > now)
    windows = sum(1 for until in _KAME_BUSY_UNTIL.values() if until > now)
    if not resting:
        parts = ["pool reset: no key was resting"]
    else:
        by_word = {}
        for word in resting.values():
            by_word[word] = by_word.get(word, 0) + 1
        kinds = ", ".join(f"{w} {n}" for w, n in sorted(by_word.items(), key=lambda item: (-item[1], item[0])))
        # the unit is chosen on the ROUNDED number, so a one-hour hold reads "1 h" whether the clock tick
        # left 3599.99 s or exactly 3600 s (Windows' 15.6 ms clock gave both in CI)
        minutes = round(longest / 60)
        if longest < 59.5:
            left = f"{longest:.0f} s"
        elif minutes < 60:
            left = f"{minutes} min"
        else:
            left = f"{longest / 3600:.1f}".rstrip("0").rstrip(".") + " h"
        parts = [f"pool reset: {_kame_plural(len(resting), 'key')} resting ({kinds}), longest {left}"]
    if accounts:
        parts.append(_kame_plural(accounts, "account hold"))
    if windows:
        parts.append(_kame_plural(windows, "busy window"))
    return ", ".join(parts)


def last_reset_sentence() -> str:
    """The sentence of the last `reset_pool` (``""`` before the first)."""
    return _KAME_LAST_RESET["sentence"]


def reset_pool() -> int:
    """Every key starts again as if it had never been tried. Returns how many.

    What `/kame-quota reset` and the settings page's button do. Clears the
    rests, the ladders, the refusal streaks, retirements, what each key was
    told, the daily doubt, and the holds kept on disk — the Hermes port found
    the hard way that clearing memory alone lets the file put every bench
    straight back. Never touches a key or a setting.
    """
    count = 0
    with _KAME_LOCK:
        # 1.9.0.5 (E3): what is about to go is counted first
        report = _kame_reset_sentence(time.time())
        for state in _KAME_KEY_HEALTH.values():
            for kd in (state.get("keys") or {}).values():
                count += 1
                _kame_zero_key(kd)
        _KAME_ACCOUNT_HOLDS.clear()
        _KAME_ACCOUNT_PENDING.clear()   # 1.9.0.5 (E2)
        if _KAME_LIMITS is not None:
            _KAME_LIMITS.clear()
        _KAME_STATED_RL.clear()
        _KAME_NO_ANSWER_SINCE.clear()
        _KAME_PROBED_AT.clear()   # 1.8.2.9: a pool that starts again has not been asked while busy
        # Serialize reset with health writes: a concurrent refusal must not be
        # removed from disk after it was already applied to memory. 1.9.0.6 (0019 A1): the forget is queued in
        # the order of the memory changes (same lock) and written after the lock is released; the writes of
        # a refusal that came before it are ahead of it in the queue, the ones after it behind.
        forgotten = _kame_journal_defer("forget_holds") if _KJ is not None else None
    # 1.9.0.7 (A6, H11): the decision core's own memory goes too (key rests, busy states, slow windows). Never the
    # lock or the day's spent flags: those are the provider's, and no reset brings them back
    _kame_ledger_clear_pool()
    if forgotten is not None:
        _kame_journal_drain()
        try:
            if not forgotten:
                raise OSError("pool-health persistence was not attempted")
            verdict, result = forgotten[0]
            if verdict == "error":
                raise result
            if getattr(result, "persistence_ok", True) is False:
                raise OSError("pool-health persistence failed")
        except Exception as exc:
            _kame_event("setting", reason="pool reset incomplete: memory cleared; persistence failed")
            raise RuntimeError(
                f"Pool reset incomplete: {count} in-memory key(s) cleared; "
                "persisted holds could not be cleared. Retry the reset."
            ) from exc
    _KAME_LAST_RESET["sentence"] = report
    _kame_event("setting", reason=report)
    return count


def _kame_flag(value):
    """True / False from a bool or the usual spellings, None when unreadable."""
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("1", "true", "on", "yes"):
        return True
    if text in ("0", "false", "off", "no"):
        return False
    return None


def _kame_apply_env_overrides() -> None:
    """v1.8.1.0: the environment wins over the settings page, as on Hermes.

    Same variable names as the Hermes port, so one ``.env`` line means the same
    thing on both hosts. Called by the activation after the plugin config.
    """
    def _inverse(setter):
        def apply(raw):
            flag = _kame_flag(raw)
            if flag is not None:
                setter(not flag)
        return apply

    readers = (
        ("KAME_MAX_HOLD", set_max_hold),
        ("KAME_UNSIZED_REST", set_unsized_throttle_rest),
        ("KAME_UNSIZED_BACKOFF", set_unsized_backoff),
        ("KAME_UNSIZED_BACKOFF_MAX", set_unsized_backoff_max),
        # v1.8.1.0: the rest of the Hermes names.
        ("KAME_DAILY_COOLDOWN", set_daily_cooldown),
        ("KAME_ROTATION_DISABLED", set_rotation_disabled),
        ("KAME_SPREAD_DISABLED", set_spread_disabled),
        ("KAME_CAROUSEL_DISABLED", set_carousel_disabled),
        ("KAME_VOICE_ON_KEYS", set_voice_on_keys),
        ("KAME_RECORDER_DISABLED", set_recorder_disabled),
        ("KAME_CALL_TIMINGS_DISABLED", set_call_timings_disabled),
        ("KAME_SHARE_POOL_HEALTH", set_share_pool_health),
        ("KAME_NO_MODEL_FALLBACK", set_no_model_fallback),
        ("KAME_STORM_COLLAPSE_DISABLED", _inverse(set_collapse_storm_logs)),
        ("KAME_LIVE_STATUS_DISABLED", _inverse(set_wait_notice)),
        # v1.8.2.7: the Hermes names where the two hosts share a meaning.
        ("KAME_FAILOVER_AFTER", set_failover_after),
        ("KAME_MAX_TOTAL_WAIT", set_max_total_wait),
        ("KAME_HEDGE_MODE", set_hedge_mode),
        ("KAME_PROBE_BURST", set_probe_burst),
        ("KAME_FALLBACK_MODELS", set_fallback_models),
        ("KAME_SILENT_STREAM_PATIENCE", set_stream_silence_timeout),   # Hermes' legacy names
        ("KAME_FIRST_TOKEN_PATIENCE", set_stream_silence_timeout),
        ("KAME_STREAM_SILENCE_TIMEOUT", set_stream_silence_timeout),
        # v1.8.2.8: after the numbers - a number means "timed", an explicit
        # choice set beside it still wins.
        ("KAME_MODEL_SWITCH", set_model_switch),
        ("KAME_FIRST_TOKEN_WAIT", set_first_token_wait),
        ("KAME_REPLY_NOTICE", set_reply_notice),
        ("KAME_STREAM_RESUME_LIMIT", set_stream_resume_limit),
        ("KAME_STREAM_STITCH_DISABLED", set_stream_stitch_disabled),
        ("KAME_HEDGING_DISABLED", set_hedging_disabled),
        ("KAME_HEDGE_MAX_LEGS", set_hedge_max_legs),
        ("KAME_PACING_RPM_OVERRIDES", set_pacing_rpm_overrides),
        ("KAME_KEY_REGION_OVERRIDES", set_key_region_overrides),
        ("KAME_KEY_RESERVE", set_key_reserve),
        ("KAME_PROMPT_CACHING", set_prompt_caching),
        ("KAME_HEDGE_BUDGET_PCT", lambda v: set_hedge_number("hedge_budget_pct", v)),
        ("KAME_HEDGE_BURST", lambda v: set_hedge_number("hedge_burst", v)),
        ("KAME_HEDGE_QUANTILE", lambda v: set_hedge_number("hedge_quantile", v)),
        ("KAME_HEDGE_COLD_S", lambda v: set_hedge_number("hedge_cold_s", v)),
        ("KAME_HEDGE_COLD_REASONING_S", lambda v: set_hedge_number("hedge_cold_reasoning_s", v)),
        ("KAME_HEDGE_MAX_PROMPT_TOKENS", lambda v: set_hedge_number("hedge_max_prompt_tokens", v)),
        ("KAME_THOUGHT_QUIET_S", set_thought_quiet),      # 1.8.4.3 (A2)
        ("KAME_ANSWER_QUIET_S", set_answer_quiet),        # 1.9.0.1 (A14)
        # v1.8.2.9: 1 = background jobs wait like the chat (the 1.8.2.8 behaviour).
        ("KAME_AUX_UNBOUNDED", lambda v: set_aux_unbounded(v)),
    )
    for name, setter in readers:
        raw = os.environ.get(name)
        if raw is not None and str(raw).strip() != "":
            setter(raw)


def set_key_log_style(style) -> None:
    """Set how API keys are shown in logs. Called by the activation extension.

    v1.6.0.1 REMOVED the `full` style, which wrote the entire secret into the
    log. Three things made it indefensible rather than merely risky:

    * Agent Zero v2.11 masks secrets in error output itself
      (`extensions/python/error_format/_10_mask_errors.py`,
      `helpers/secrets.py`), so KAME's option had become the only thing in the
      stack that deliberately un-redacted a credential.
    * The Hermes port of this plugin has never had it, redacts on every path
      including the error path, and has not once wanted it back.
    * A log is copied into bug reports, screenshots and support bundles by
      people who are not thinking about what is in it. A debug switch whose
      worst case is "the user pastes their key into a GitHub issue" is not a
      debug switch worth keeping.

    A config that still says `full` is not an error and does not fail: it is
    read as `prefix8`, which answers the question `full` was actually used for
    — *which of my keys is this* — without answering it to everyone who ever
    reads the log. `kame_log_full_errors` still exists and still prints the
    provider's untruncated message beside KAME's classification; that is the
    setting people reached for `full` to get.
    """
    global _KAME_KEY_LOG_STYLE
    s = str(style or "").strip().lower()
    if s == "full":
        s = "prefix8"
    if s in ("fingerprint", "prefix8"):
        _KAME_KEY_LOG_STYLE = s


def set_log_full_errors(enabled) -> None:
    """Enable/disable raw full-error logging (v1.0.3, debug).

    Called by the activation extension from the `kame_log_full_errors` plugin
    setting. Accepts a bool or a truthy string ('true'/'1'/'yes'/'on'). Pure
    observability — never changes rotation or cooldown behavior.
    """
    global _KAME_LOG_FULL_ERRORS
    if isinstance(enabled, str):
        _KAME_LOG_FULL_ERRORS = enabled.strip().lower() in ("true", "1", "yes", "on")
    else:
        _KAME_LOG_FULL_ERRORS = bool(enabled)


def set_collapse_storm_logs(enabled) -> None:
    """Enable/disable 503-storm log collapse (v1.0.3).

    Called by the activation extension from the `kame_collapse_storm_logs`
    plugin setting. Accepts a bool or a truthy string ('true'/'1'/'yes'/'on').
    Pure observability — never changes rotation or cooldown behavior; only how
    many near-identical storm lines reach the log at `normal` level.
    """
    global _KAME_COLLAPSE_STORM_LOGS
    if isinstance(enabled, str):
        _KAME_COLLAPSE_STORM_LOGS = enabled.strip().lower() in ("true", "1", "yes", "on")
    else:
        _KAME_COLLAPSE_STORM_LOGS = bool(enabled)


def set_wait_notice(enabled) -> None:
    """Enable/disable the chat-side "waiting for a key" notice (v1.2.0).

    Called by the activation extension from the `kame_wait_notice` plugin
    setting. Accepts a bool or a truthy string ('true'/'1'/'yes'/'on'). Pure
    observability — it never changes which key is picked, how long anything
    rests, or when the carousel gives up. Turning it off only means a long wait
    is announced on the console and nowhere else.
    """
    global _KAME_WAIT_NOTICE
    if isinstance(enabled, str):
        _KAME_WAIT_NOTICE = enabled.strip().lower() in ("true", "1", "yes", "on")
    else:
        _KAME_WAIT_NOTICE = bool(enabled)


def set_current_agent(agent) -> None:
    """Stash the live A0 agent for the current async task (v1.0.2).

    Called by the activation extension at monologue start. Lets the
    all-keys-cooling sleep honor a queued user message / "nudge" instead of
    sleeping through it (see _kame_honor_intervention). Best-effort: the
    contextvar is task-local, so concurrent agents/contexts never collide.
    """
    try:
        _KAME_CURRENT_AGENT.set(agent)
    except Exception:
        pass


def _key_short_id(key: str) -> str:
    """Return a 6-char content-hash identifier for a key, stable across runs.

    Hash so we never echo a key prefix/suffix that could leak the secret.
    """
    if not key:
        return "------"
    h = hashlib.sha256(key.encode("utf-8", errors="replace")).hexdigest()
    return "k" + h[:5]


def _key_display(key: str) -> str:
    """Render a key for logs according to the configured `key_log_style`.

    Default ("fingerprint") returns an anonymized stable id (NOT the real key).
    """
    if not key:
        return "------"
    # v1.6.0.1: there is no branch here that returns the whole key any more.
    # `set_key_log_style` folds a legacy `full` into `prefix8`, and this
    # function has no way to express `full` even if something set the global
    # directly — which is the point of removing it here as well as there.
    if _KAME_KEY_LOG_STYLE == "prefix8":
        return key[:8] + "..."
    return _key_short_id(key)


def _key_display_auth(key: str) -> str:
    """Key display for AUTH/invalid-key events specifically (v1.0.6).

    A dead/expired key is a PERMANENT, actionable problem — you need to find
    and replace it in your provider console. The default 'fingerprint' style
    (an opaque hash like 'k3f9a1') is great for routine rotation logs (privacy)
    but useless here: you cannot look up a hash in Google/OpenAI's dashboard.
    So for this event ONLY, 'fingerprint' is upgraded to a partial reveal
    (first 10 + last 4 chars — enough to recognize the real key, not the whole
    secret). If the user already configured 'prefix8', that choice is respected
    as-is. Never affects any other log line.

    v1.6.0.1: `full` is gone (see `set_key_log_style`), so the widest reveal
    any path in this file can produce is this one — a head and a tail, never
    the middle.
    """
    if not key:
        return "------"
    if _KAME_KEY_LOG_STYLE == "prefix8":
        return _key_display(key)
    if len(key) < 32:
        return f"...{key[-4:]}"         # 1.9.1.6: 14 characters of a short one are most of it (up to 16 it was shown whole)
    return f"{key[:10]}...{key[-4:]}"


def _fmt_duration(seconds) -> str:
    """Human-friendly PRECISE duration: 45s / 1m30s / 2m / 1h / 1.5h.

    v1.0.3: shows the seconds component under an hour instead of rounding to the
    nearest minute. The old code rounded 90s -> "2m" and 80s -> "1m", which hid
    the true cooldown during log analysis (the 90s server-backoff cap looked
    like a deliberate "2 minutes"). Now the log states the real value.
    """
    try:
        s = float(seconds)
    except (ValueError, TypeError):
        return "?"
    if s < 60:
        return f"{s:.0f}s"
    if s < 3600:
        m, sec = divmod(int(round(s)), 60)
        return f"{m}m{sec}s" if sec else f"{m}m"
    hrs = s / 3600.0
    return f"{hrs:.0f}h" if abs(hrs - round(hrs)) < 0.05 else f"{hrs:.1f}h"


def _pool_snapshot(identity: str, all_keys: list) -> str:
    """Read-only one-liner about the pool state - for verbose logs only.

    Example: "pool 14/15 healthy, 1 cooling (next in 38s)"
    """
    now = time.time()
    with _KAME_LOCK:
        state = _KAME_KEY_HEALTH.get(identity, {}).get("keys", {})
        total = len(all_keys)
        healthy = 0
        soonest_recovery = None
        for k in all_keys:
            ks = state.get(k) or {}
            sick_until = float(ks.get("sick_until") or 0)
            if sick_until < now:
                healthy += 1
            else:
                eta = sick_until - now
                if soonest_recovery is None or eta < soonest_recovery:
                    soonest_recovery = eta
    cooling = total - healthy
    if cooling == 0:
        return f"pool {healthy}/{total} healthy"
    eta_s = _fmt_duration(soonest_recovery) if soonest_recovery is not None else "?"
    return f"pool {healthy}/{total} healthy, {cooling} cooling (next in {eta_s})"


def _next_recovery_seconds(identity: str, all_keys: list):
    """Smallest `sick_until - now` across all keys. None if all healthy."""
    now = time.time()
    with _KAME_LOCK:
        state = _KAME_KEY_HEALTH.get(identity, {}).get("keys", {})
        best = None
        for k in all_keys:
            ks = state.get(k) or {}
            sick_until = float(ks.get("sick_until") or 0)
            if sick_until > now:
                eta = sick_until - now
                if best is None or eta < best:
                    best = eta
    return best


def _pool_has_ready_key(identity: str, all_keys: list) -> bool:
    """Read-only readiness check used to interrupt a stale exhaustion sleep."""
    now = time.time()
    with _KAME_LOCK:
        pool = _KAME_KEY_HEALTH.get(identity, {}).get("keys", {})
        candidates = [k for k in all_keys if k in pool and not pool[k].get("retired_at")]
        if not candidates:
            candidates = [k for k in all_keys if k in pool]
        return any(float(pool[k].get("sick_until") or 0) < now for k in candidates)


# --- 1.9.0.5 (E1, decisions/0036): the live re-test while every key rests ----------------------------------------
#
# ADR 0002 made the wait on a fully resting pool silent: no request until the soonest key's hold ends, up to an
# hour. Google labels 429s "PerDay" on keys that are not out of quota, so a label that lands on the whole pool
# used to cost an hour while the provider was answering. Now the pending request itself is sent to ONE key whose
# hold came from a LABEL (nobody stated a time): after 20 s, then +40, +80, +160, then every +300 s. A refused
# request is not billed (Gemini, OpenAI, Anthropic, OpenRouter) and an answer is the reply the user asked for.


def _session_summary_line() -> str:
    """Aggregate one-liner for the verbose periodic summary."""
    s = _KAME_STATS
    limited = s["per_minute"] + s["daily"] + s["insufficient_quota"]
    refused = s["auth"] + s.get("revoked", 0) + s.get("denied", 0)
    tail = ""
    if s.get("retired"):
        tail = f" · {s['retired']} left rotation"
    return (
        f"[KAME] Session: {s['ok']} ok · {limited} limited "
        f"(min {s['per_minute']}, daily {s['daily']}, quota {s['insufficient_quota']}) · "
        f"{s['long_sleeps']} long-sleep{'s' if s['long_sleeps'] != 1 else ''} · "
        f"{s['server']} server · {s['timeout']} timeout · "
        f"{refused} refused (401 {s['auth']}, revoked {s.get('revoked', 0)}, "
        f"model {s.get('denied', 0)}) · {s['other']} other{tail}"
    )


def _build_report() -> dict:
    """The integrity report, or an honest blank when it cannot be produced.

    Fetched by name rather than imported at module scope, for the reason every
    optional KAME import uses: a half-copied plugin directory must degrade to
    one missing line, never to a plugin that will not load. `integrity.py` is
    the module whose whole job is noticing a half-copied directory, so it would
    be a poor joke if its absence took the engine down with it.
    """
    try:
        from usr.plugins.api_rotation_by_kame import integrity
        return integrity.report()
    except Exception:
        try:
            import integrity  # running from the plugin directory, e.g. in tests
            return integrity.report()
        except Exception:
            return {"fingerprint": "------------", "complete": None,
                    "missing": [], "degraded": []}


def pool_report(context_id=None) -> dict:
    """Everything KAME can say about its own pools, for a screen.

    v1.6.0.1. The reason this exists is that ordinary rotation was invisible.
    The only thing this plugin ever put in the chat was the wait notice, and it
    is gated three ways — ninety seconds of the WHOLE pool being cold, reached
    only from the exhaustion sleep, and silently disabled for the rest of a call
    if `context.log` ever throws. With fourteen keys that state is rare and
    short, so a key being swapped, a key resting twenty seconds, and a key
    leaving rotation all happened where nobody was looking.

    **Counts and fingerprints only. Never a key, on any path.**

    `_key_short_id` is used directly rather than `_key_display`, on purpose:
    `_key_display` honours `key_log_style`, and a rendering setting meant for a
    developer's console must never be able to put a secret on a web page. That
    is a structural guarantee here, not a default.

    Pure and framework-free: no Agent Zero import, no request, no clock beyond
    `time.time()`. That is what lets it be called from an API handler, from a
    slash command, and from a test with equal confidence.
    """
    now = time.time()
    pools = []
    totals = {"keys": 0, "ready": 0, "resting": 0, "retired": 0}
    with _KAME_LOCK:
        snapshot = {
            ident: dict(state.get("keys") or {})
            for ident, state in _KAME_KEY_HEALTH.items()
        }
        stats = dict(_KAME_STATS)
        tally = {
            ident: {
                "total": row.get("total", 0),
                "provider": row.get("provider", 0),
                "kame": row.get("kame", 0),
                "default": row.get("default", 0),
                "kinds": dict(row.get("kinds") or {}),
                "statuses": dict(row.get("statuses") or {}),
            }
            for ident, row in _KAME_TALLY.items()
        }
    for identity in sorted(snapshot):
        keys = snapshot[identity]
        rows, eta = [], None
        ready = resting = retired = 0
        for key in sorted(keys, key=_key_short_id):
            kd = keys[key] or {}
            sick_until = float(kd.get("sick_until") or 0)
            is_retired = bool(kd.get("retired_at"))
            if is_retired:
                retired += 1
                state = "retired"
                left = None
            elif sick_until > now:
                resting += 1
                state = "resting"
                left = round(sick_until - now, 1)
                if eta is None or left < eta:
                    eta = left
            else:
                ready += 1
                state = "ready"
                left = None
            rows.append({
                "id": _key_short_id(key),
                "state": state,
                "seconds_left": left,
                # How close this credential is to leaving rotation. Shown so a
                # reader can tell "being tried" from "given up on" without
                # having to know the threshold.
                "strikes": int(kd.get("consecutive_refusals") or 0),
                "limit": _KAME_REFUSALS_BEFORE_RETIRING,
                # v1.8.1.0: why it rests and which rung sized it, for /kame-quota.
                "why": (kd.get("hold_kind") or "") if state == "resting" else "",
                "label": (kd.get("rest_label") or "") if state == "resting" else "",
                # 1.8.4.0 (E4): named in the Reserve keys setting (display only)
                "reserve": _kame_is_reserve(identity, key),
            })
        total = len(keys)
        life = _kame_life_view(identity)
        pools.append({
            "identity": identity,
            # 1.8.4.0 (E6): display only - requests sent in the last 24 hours, and the daily limit the
            # provider itself stated (None when it never did). Never a "left today" number.
            "sent_24h": life["sent_24h"],
            "daily_limit": life["daily_limit"],
            "daily_scope": life["daily_scope"],
            "total": total,
            "ready": ready,
            "resting": resting,
            "retired": retired,
            # None when nothing is resting. The panel reads this as "no wait to
            # report", which is not the same as "a wait of zero".
            "eta": eta,
            "keys": rows,
        })
        totals["keys"] += total
        totals["ready"] += ready
        totals["resting"] += resting
        totals["retired"] += retired
    active = bool(_KAME_PATCHED) and _KAME_LAYER in (1, 2)
    return {
        "version": KAME_VERSION,
        # 1.8.3.0 (A9): the process the numbers belong to, and, when KAME is loaded but not rotating, why
        # (Hermes' footer line and its "KAME is loaded but every call keeps the key ..." note).
        "pid": os.getpid(),
        # how many refusals in a row take a credential out of rotation (the page quotes it)
        "refusals_before_retiring": _KAME_REFUSALS_BEFORE_RETIRING,
        "reason": ("active" if active else
                   ("KAME has not bound to Agent Zero yet" if not _KAME_PATCHED
                    else f"KAME could not bind to Agent Zero's model calls (layer {_KAME_LAYER})")),
        # v1.6.0.1: the version is what somebody typed; the build is what is on
        # disk. When they disagree, the build is the one telling the truth.
        "build": _build_report(),
        # Layer 3 means KAME bound nothing and Agent Zero is running natively.
        # It is a safe end state, not a crash — but it is also the single most
        # useful thing to see on screen when somebody reports "the plugin does
        # nothing", so it is reported rather than hidden.
        "active": bool(_KAME_PATCHED) and _KAME_LAYER in (1, 2),
        "layer": _KAME_LAYER,
        "bound": list(_KAME_BOUND_ENTRY_POINTS),
        "pools": pools,
        "totals": totals,
        "stats": stats,
        # 1.8.4.0 (E5): what KAME did since the counters began (display only)
        "lifetime": _kame_life_totals(),
        # Where each cooldown came from, per pool. A rising `default` share is
        # the shape of an install that has gone quiet after an upstream change.
        "tally": tally,
        # v1.8.1.0: the last decisions, newest first, and every setting as it
        # is in force. Fingerprints and KAME's own phrases only.
        "events": _KJ.EVENTS.recent(50) if _KJ is not None else [],
        # 1.8.3.0: the proof-of-life line of the Events tab (calls answered, and when the last one was)
        "counters": {
            "calls": _KAME_CALL_COUNT, "last_call_at": _KAME_CALLS["last_call_at"],
            **{name: (round(value, 1) if isinstance(value, float) else value) for name, value in _KAME_COUNTS.items()},
            "handed_over": _KAME_SPEED_STATS.get("model_switches", 0),
            "probe_bursts": _KAME_SPEED_STATS.get("probe_bursts", 0),
        },
        "settings": current_settings(),
        # v1.8.2.7: backups, keys asked together, model switches, the list.
        "speed": speed_report(),
        # v1.8.2.7: calls running longer than a minute, and why.
        "in_flight": _kame_in_flight_rows(now),
        # v1.8.2.7: what KAME found in Agent Zero when it bound.
        "host": host_seams(),
        # v1.8.2.8: the last replies - which model wrote each, how long it took.
        "replies": replies_report(),
        # v1.8.2.9: requests per model in the last 24 h, the chat's against background jobs.
        "quota_use": quota_use_view(now),
        # 1.8.2.9 (E9): the ONE view the chip, the status line, the menu and the page read.
        "view": _kame_safe_status_view(context_id, now),
        "data_dir": (str(_KJ.data_dir()) if (_KJ is not None and _KJ.data_dir() is not None) else ""),
        "generated_at": now,
    }


def _kame_life_view(identity) -> dict:
    try:
        if _KLIFE is not None:
            return _KLIFE.LIFETIME.view(identity)
    except Exception:
        pass
    return {"sent_24h": 0, "daily_limit": None, "daily_scope": None}


def _kame_life_totals() -> dict:
    """``since`` (epoch or None) and the four counters; zeros when the counters cannot be read."""
    zero = {"since": None, "replies": 0, "saved": 0, "key_switches": 0, "model_switches": 0}
    try:
        if _KLIFE is not None:
            snap = _KLIFE.LIFETIME.snapshot()
            return {name: snap.get(name, zero[name]) for name in zero}
    except Exception:
        pass
    return zero


def _kame_safe_lanes_view(context_id) -> dict:
    """1.9.0.9: the lanes view, never taking the status report down with it."""
    try:
        return lanes_view(context_id)
    except Exception:
        return {}


def _kame_safe_status_view(context_id, now) -> dict:
    """review L6: a view that fails must not take the whole status report (and every 1.8.2.8 field
    the Events and Background tabs read) down with it."""
    try:
        return status_view(context_id, now)
    except Exception:
        return {}


# --- 1.8.2.9 (E9): ONE view for every surface -------------------------------------------------
#
# The status line, the chip above the message box, the menu and the page all read the numbers in
# `status_view()` - never their own. Until 1.8.2.8 the toast counted one pool ("1 of 1 keys"), the
# chip summed every pool ("4 of 6 resting") and the toast title was the AGE of a wait while its
# body was the time LEFT. Here a key is a PHYSICAL key (provider + secret + endpoint): four models
# that share one key are one key, and a key is counted once whatever number of models use it.
# Field names are Hermes' panel snapshot names, so the page logic ports function for function.
# Counts and fingerprints only - never a key.

#: identity -> the endpoint (api_base) the model was last called with: part of what makes a key physical
_KAME_IDENTITY_BASE = {}
#: the identity of the conversation's own model (not a list model that answered for it)
_KAME_PRIMARY = {"identity": ""}

#: Hermes' key codes (`core/carousel.py` key_states): r ready, f answering now, s resting,
#: d out for today (daily / credit), x credential refused and still tried, o out of rotation
_KEY_STATE_WORD = {"r": "ready", "f": "answering", "s": "resting", "d": "out_today",
                   "x": "rejected", "o": "retired"}
_KEY_DAY_KINDS = frozenset({"daily", "insufficient_quota"})


def _kame_note_call(ctx, owner, identity) -> None:
    """Remember what the view needs from a call that starts: the endpoint, which model is the
    conversation's own, and the Agent Zero chat it belongs to. Never raises."""
    if ctx.get("main_chat"):
        if not _KAME_FALLBACK_HOP.get():
            _kame_main_entry(ctx)   # 1.8.3.1 (D1): settled where the reply starts, with its chat on the stack
    try:
        base = _kame_api_base(owner, ctx)
        with _KAME_LOCK:
            _KAME_IDENTITY_BASE[identity] = base
        if ctx.get("main_chat") and not _KAME_FALLBACK_HOP.get():
            # 1.8.3.1 (D3): "your model" on the screens is the MAIN model - the head of the ladder - even
            # while the chat runs a model picked by hand; the model in use is the activity's identity.
            main = ctx.get("main_entry")
            _KAME_PRIMARY["identity"] = (
                _kame_known_spelling(main["identity"]) if main and not _kame_names_match(main["identity"], identity)
                else identity)
        agent = _kame_frame_agent()
        chat = getattr(getattr(agent, "context", None), "id", None)
        fl = ctx.get("flight")
        if chat and isinstance(fl, dict):
            fl["context"] = str(chat)
    except Exception:
        pass


def _kame_known_spelling(identity) -> str:
    """The spelling KAME's pools use for this model (LiteLLM's ``google:gemini/gemini-3.8-flash``) when it
    has served it, else the spelling it was given (the user's own ``google:gemini-3.8-flash``)."""
    with _KAME_LOCK:
        for known in _KAME_KEY_HEALTH:
            if _kame_names_match(known, identity):
                return known
    return identity


def _kame_key_code(sick_until, kind, retired, now) -> str:
    resting = sick_until > now
    if retired:
        return "o"
    if kind in _KAME_RETIRING_KINDS:
        return "x"
    if resting and kind in _KEY_DAY_KINDS:
        return "d"
    return "s" if resting else "r"


def _kame_view_order(identities) -> list:
    """The conversation's own model first, then the fallback list in the user's order, then the rest."""
    ordered, left = [], list(identities)

    def take(want):
        for ident in list(left):
            if _kame_names_match(ident, want):
                left.remove(ident)
                ordered.append(ident)
                return

    primary = _kame_primary_identity()
    if primary:
        take(primary)
    for entry in _KAME_FALLBACK_MODELS:
        take(entry["identity"])
    return ordered + sorted(left)


# --- 1.8.3.0 (D4): the keys Agent Zero holds are known before the first call -----------------

#: When the configured models were last read (monotonic; ``None`` = never) and what they were.
_KAME_KNOWN = {"at": None, "models": []}
_KAME_KNOWN_TTL_S = 5.0
#: Agent Zero's own settings names, for a version without the `_model_config` plugin.
_KAME_SETTINGS_SLOTS = (("chat", "chat_model"), ("utility", "util_model"), ("embedding", "embed_model"),
                        ("browser", "browser_model"))


def _kame_configured_slots() -> list:
    """``[(role, provider, name, api_base)]``: the models Agent Zero is configured with. Read from its
    own resolver (`plugins._model_config`, the configured preset's chat, utility and embedding slots),
    else from its settings (`chat_model_provider`...). Never raises; ``[]`` when nothing can be read."""
    try:
        import importlib
        mc = importlib.import_module("plugins._model_config.helpers.model_config")
        out = []
        for role, fn in (("chat", "get_chat_model_config"), ("utility", "get_utility_model_config"),
                         ("embedding", "get_embedding_model_config")):
            cfg = getattr(mc, fn)() or {}
            out.append((role, cfg.get("provider"), cfg.get("name"), cfg.get("api_base")))
        return out
    except Exception:
        pass
    try:
        from helpers import settings as _settings
        cfg = _settings.get_settings() or {}
        return [(role, cfg.get(f"{prefix}_provider"), cfg.get(f"{prefix}_name"), cfg.get(f"{prefix}_api_base"))
                for role, prefix in _KAME_SETTINGS_SLOTS]
    except Exception:
        return []


def _kame_known_models(force=False) -> list:
    """``[{identity, provider, api_base, role, keys}]``: every model Agent Zero is configured with and
    every model of the fallback list that has at least one key in Agent Zero's key field, read with the
    same lookup the call makes (`_kame_provider_keys`). Kept for a few seconds: the page polls. Raw
    keys stay inside this module's view builder; nothing of them is ever sent out."""
    now = time.monotonic()
    with _KAME_LOCK:
        if not force and _KAME_KNOWN["at"] is not None and now - _KAME_KNOWN["at"] < _KAME_KNOWN_TTL_S:
            return list(_KAME_KNOWN["models"])
    wanted = [(role, str(provider or "").strip().lower(), str(name or "").strip(), str(api_base or "").strip())
              for role, provider, name, api_base in _kame_configured_slots()]
    wanted += [("fallback", e["provider"].lower(), e["name"], e.get("api_base", "") or "")
               for e in list(_KAME_FALLBACK_MODELS)]
    # 1.9.0.9: the utility lane's own list, so its keys are known before its first call too
    wanted += [("utility_fallback", e["provider"].lower(), e["name"], e.get("api_base", "") or "")
               for e in list(_KAME_UTILITY_FALLBACK_MODELS)]
    models = []
    for role, provider, name, api_base in wanted:
        if not provider or not name:
            continue
        identity = f"{provider}:{name}".lower()
        if any(_kame_names_match(m["identity"], identity) for m in models):
            continue
        keys = _kame_provider_keys(provider)
        if keys:
            models.append({"identity": identity, "provider": provider, "api_base": api_base,
                           "role": role, "keys": keys})
    with _KAME_LOCK:
        _KAME_KNOWN["at"], _KAME_KNOWN["models"] = now, list(models)
    return models


def _kame_primary_identity() -> str:
    """The conversation's own model: the last one that answered, else (before any call) the chat model
    Agent Zero is configured with, so "your model" is first on screen from the start."""
    if _KAME_PRIMARY["identity"]:
        return _KAME_PRIMARY["identity"]
    try:
        for model in _kame_known_models():
            if model["role"] == "chat":
                return model["identity"]
    except Exception:
        pass
    return ""


def _kame_add_unused_keys(table, model) -> bool:
    """1.9.1.0 defect D (owner point 112): a model's table holds only the keys it has used (his Hermes said "11 of 11"
    with 14 keys); a key of its provider it has not used yet joins its rows as ready. False when the model is not used
    yet (its table rows are made elsewhere)."""
    used = [i for i in table if _kame_names_match(i, model["identity"])]
    for ident in used:
        held = {r[0] for r in table[ident]}
        table[ident] = table[ident] + [_kame_fresh_row(table, k) for k in model["keys"] if k not in held]
    return bool(used)


def _kame_fresh_row(table, key) -> tuple:
    """A key's row on a model it has not been used on. Gemini's quota is per model and per key (RULES F1, F2, F6): its
    day and minute on this model are untouched, so it is ready; but a key refused as a credential, or out of rotation,
    is so for every model, and keeps that here (1.9.1.0, owner point 113)."""
    for rows in table.values():
        for k, sick_until, kind, retired, _used in rows:
            if k == key and (retired or kind in _KAME_RETIRING_KINDS):
                return (k, sick_until, kind, retired, 0.0)
    return (key, 0.0, "", False, 0.0)


def _kame_note_chat_cands(ctx, aux, entries, ledger, reasoning, stats) -> None:
    """1.9.1.0 defect E (owner point 112): a chat call's candidates, for the panel's "next reply" (the core's rank)."""
    if aux is not None or not _kame_main(ctx):
        return
    try:
        _KAME_CHAT_CANDS[:] = [_kame_walk_candidates(entries, ledger, reasoning, False), stats, ledger]
    except Exception:
        pass


def _kame_key_view(now=None, known=True) -> dict:
    """``{pools, key_groups, totals}`` over every model KAME has a key table for. 1.8.3.0: ``known``
    adds the models Agent Zero is configured with and that have not been called yet, with the keys in
    its key field, as ready keys of a pool marked ``unused`` (the status line passes ``False``: it
    does not read Agent Zero's settings from inside a wait)."""
    now = time.time() if now is None else float(now)
    with _KAME_LOCK:
        table = {
            ident: [(k, float(kd.get("sick_until") or 0), str(kd.get("hold_kind") or ""),
                     bool(kd.get("retired_at")), float(kd.get("last_used") or 0))
                    for k, kd in (state.get("keys") or {}).items()]
            for ident, state in _KAME_KEY_HEALTH.items()
        }
        bases = dict(_KAME_IDENTITY_BASE)
        live = {}
        for fl in _KAME_IN_FLIGHT.values():
            if fl.get("key") and fl.get("job") == "chat":
                live.setdefault(fl.get("identity"), set()).add(fl["key"])
    unused = set()
    if known:
        try:
            for model in _kame_known_models():
                if _kame_add_unused_keys(table, model):
                    continue
                base = model["api_base"]
                for ident, held in table.items():     # a key a used model holds is the same physical key
                    if ident.split(":", 1)[0] == model["provider"] and any(r[0] in model["keys"] for r in held):
                        base = bases.get(ident, base)
                        break
                table[model["identity"]] = [_kame_fresh_row(table, k) for k in model["keys"]]
                bases[model["identity"]] = base
                unused.add(model["identity"])
        except Exception:
            pass
    pools, groups, physical = [], {}, {}
    for identity in _kame_view_order(list(table)):
        rows = sorted(table[identity], key=lambda r: _key_short_id(r[0]))
        provider = identity.split(":", 1)[0]
        base = bases.get(identity, "")
        label = _kame_model_label(identity)
        key_states, healthy, soonest, last_used = [], 0, None, 0.0
        for key, sick_until, kind, retired, used in rows:
            code = _kame_key_code(sick_until, kind, retired, now)
            fingerprint = _key_short_id(key)
            if code == "r" and fingerprint in live.get(identity, ()):
                code = "f"
            until = sick_until if sick_until > now else None
            key_states.append([fingerprint, code, until, kind])
            if code in ("r", "f"):
                healthy += 1
            elif until is not None and (soonest is None or until - now < soonest):
                soonest = until - now
            last_used = max(last_used, used)
            slot = (provider, key, base)
            physical.setdefault(slot, []).append(code)
            row = groups.setdefault((slot, "r" if code == "f" else code, kind if code != "r" else ""), {
                "provider": provider, "fingerprint": fingerprint, "api_base": base,
                "models": [], "code": "r" if code == "f" else code, "until_epoch": until, "kind": kind,
            })
            if label not in row["models"]:
                row["models"].append(label)
            if until is not None and (row["until_epoch"] is None or until < row["until_epoch"]):
                row["until_epoch"] = until      # the soonest the key is back for any of its models
        life = _kame_life_view(identity)
        pools.append({
            "identity": identity, "label": label, "keys": len(rows), "healthy": healthy,
            "unused": identity in unused,
            # 1.8.4.0 (E4, E6): display only - the keys named in "Reserve keys", the requests sent in
            # the last 24 hours and the daily limit the provider itself stated (None when it never did)
            "reserve_keys": [_key_short_id(r[0]) for r in rows if _kame_is_reserve(identity, r[0])],
            "sent_24h": life["sent_24h"], "daily_limit": life["daily_limit"], "daily_scope": life["daily_scope"],
            "in_flight": sum(1 for s in key_states if s[1] == "f"),
            "resting": len(rows) - healthy,
            "soonest_s": round(soonest, 1) if (soonest is not None and not healthy) else None,
            "idle_for_s": round(now - last_used, 1) if last_used else None,
            "key_states": key_states,
            "limit_group": _kame_limit_group(identity),
        })
    for entry in _KAME_FALLBACK_MODELS:      # a list model KAME has not served yet: a ring with no keys
        if not any(_kame_names_match(p["identity"], entry["identity"]) for p in pools):
            pools.append({"identity": entry["identity"], "label": entry["name"], "keys": 0, "healthy": 0,
                          "in_flight": 0, "soonest_s": None, "idle_for_s": None, "key_states": []})
    pools = sorted(pools, key=lambda p: _kame_view_order_index(p["identity"]))
    key_groups = sorted(groups.values(), key=lambda g: (g["provider"], g["fingerprint"], g["code"]))
    for g in key_groups:
        g["state"] = _KEY_STATE_WORD[g["code"]]
        g["models"] = sorted(g["models"])
    totals = {"keys": len(physical), "ready": 0, "resting": 0, "out_today": 0, "rejected": 0, "retired": 0}
    for codes in physical.values():
        if any(c in ("r", "f") for c in codes):
            totals["ready"] += 1
            continue
        totals["resting"] += 1       # not ready: resting, out for today, refused or out of rotation
        if "d" in codes:
            totals["out_today"] += 1
        elif "x" in codes:
            totals["rejected"] += 1
        elif all(c == "o" for c in codes):
            totals["retired"] += 1
    # 1.8.4.0 (U1): the names the Hermes page reads. Agent Zero's totals already count each physical key once.
    totals["physical_keys"], totals["physical_ready"] = totals["keys"], totals["ready"]
    totals["phrase"] = _kame_totals_phrase(totals)
    return {"pools": pools, "key_groups": key_groups, "totals": totals}


def _kame_view_order_index(identity) -> int:
    primary = _kame_primary_identity()
    names = ([primary] if primary else []) + [e["identity"] for e in _KAME_FALLBACK_MODELS]
    for i, want in enumerate(names):
        if _kame_names_match(identity, want):
            return i
    return len(names)


def _kame_every_words(seconds) -> str:
    """``every hour`` / ``every 12 min`` / ``every 20 s``: how often a repeated decision came."""
    s = float(seconds)
    if s >= 5400:
        hours = int(round(s / 3600.0))
        return "every hour" if hours == 1 else f"every {hours} h"
    if s >= 3300:
        return "every hour"
    return "every " + _kame_fmt_left(s)


def _kame_group_moves(events) -> list:
    """Repeated decisions as one row: consecutive events (newest first) with the same kind, the
    same key (or model, when the event names no key) and the same reason become
    ``{text, count, first_at, last_at, every_s, repeat}``; the page reads it as
    "6 times, every hour"."""
    out = []
    for ev in events:
        who = ev.get("key") or _kame_model_label(ev.get("identity", ""))
        sig = (ev.get("kind", ""), who, ev.get("reason", ""))
        if out and out[-1]["_sig"] == sig:
            row = out[-1]
            row["count"] += 1
            row["first_at"] = ev.get("at", row["first_at"])
            continue
        out.append({
            "_sig": sig,
            "text": " ".join(part for part in (str(ev.get("kind", "")).replace("_", " "), who,
                                                ev.get("reason", "")) if part),
            "kind": ev.get("kind", ""), "identity": ev.get("identity", ""), "key": ev.get("key", ""),
            "reason": ev.get("reason", ""), "job": ev.get("job", ""), "count": 1,
            "first_at": ev.get("at"), "last_at": ev.get("at"),
        })
    for row in out:
        row.pop("_sig", None)
        gap = (row["last_at"] - row["first_at"]) if row["count"] > 1 and row["last_at"] and row["first_at"] else 0
        row["every_s"] = round(gap / (row["count"] - 1), 1) if gap > 0 else None
        row["repeat"] = (f"{row['count']} times, {_kame_every_words(row['every_s'])}"
                         if row["every_s"] else (f"{row['count']} times" if row["count"] > 1 else ""))
    return out


def _kame_flight_asking(ctx, entries) -> None:
    """1.9.1.3 (owner, 2026-12-15: does the live model in the menu show what is really called?): the models the
    reply's open requests ask now (its lead, a leg beside it, a probe), the winner alone once one won. The page's
    rings light these; ``identity`` stays the model the reply started on (the live line's "can't answer now").
    Never raises."""
    try:
        fl = ctx.get("flight") if isinstance(ctx, dict) else None
        if isinstance(fl, dict):
            seen = []
            for e in entries:
                if e and e not in seen:
                    seen.append(str(e))
            fl["asking"] = seen
    except Exception:
        pass


def _kame_activity(key_view, context_id, now) -> dict:
    """What the selected chat (else the newest conversation call) is doing right now."""
    with _KAME_LOCK:
        flights = [dict(f) for f in _KAME_IN_FLIGHT.values() if f.get("job") == "chat"]
    if context_id:
        flights = [f for f in flights if f.get("context") == str(context_id)]
    out = {"kind": "idle", "identity": None, "model": None, "attempt": None, "healthy": None,
           "keys": None, "key": None, "started_at": None, "eta_s": None, "racing": [], "probe": None, "asking": [],
           "waiting_since": None, "text": None, "name": None, "phase": None, "other": None,
           "resume": None, "budget": None, "duration_s": None, "blocking": None}
    if not flights:
        # 1.9.0.6 (0019 A5): a reply that ended WITHOUT an answer is said for ten seconds, then the line clears
        with _KAME_LOCK:
            ends = [e for c, e in _KAME_LAST_END.items() if not context_id or c == str(context_id)]
        end = max(ends, key=lambda e: e[0]) if ends else None
        if end is not None and 0 <= now - end[0] < _KAME_END_SHOWN_S:
            out.update({"kind": "ended", "reason": end[1], "ended_at": end[0]})
        return out
    fl = max(flights, key=lambda f: float(f.get("started") or 0))
    pool = next((p for p in key_view["pools"] if p["identity"] == fl.get("identity")), None)
    eta = None if fl.get("eta_until") is None else max(0.0, round(float(fl["eta_until"]) - now, 1))
    out.update({
        "kind": "waiting" if fl.get("waiting") else "calling",
        "identity": fl.get("identity"), "model": _kame_model_label(fl.get("identity")),
        "attempt": fl.get("attempt"), "healthy": pool["healthy"] if pool else None,
        "keys": pool["keys"] if pool else None, "key": fl.get("key"),
        "started_at": fl.get("started"), "eta_s": eta, "racing": list(fl.get("racing") or []),
        "probe": fl.get("probe"), "waiting_since": fl.get("waiting_since"), "text": fl.get("status"),
        # 1.9.1.3: the models really asked now (``_kame_flight_asking``); empty before the first send and while waiting
        "asking": [] if fl.get("waiting") else list(fl.get("asking") or []),
        # 1.8.3.1 (D2): the live line's words, so the page says what the heading says. ``name`` is the model
        # as the user wrote it (the line's ``{model}``); for a ladder model answering it is the model the
        # reply started on, and ``identity`` stays the model in use.
        "name": _kame_live_name(fl.get("origin") or fl.get("identity")),
        "phase": (fl.get("live") or {}).get("phase"), "other": (fl.get("live") or {}).get("other"),
        "resume": (fl.get("live") or {}).get("resume"), "budget": (fl.get("live") or {}).get("budget"),
        "duration_s": (fl.get("live") or {}).get("duration_s"),
        # 1.9.0.7 (A6, H11): what holds the waiting reply, and whether Clear pool can help
        "blocking": dict(fl["blocking"]) if fl.get("waiting") and isinstance(fl.get("blocking"), dict) else None,
    })
    return out


def _kame_main_chat_row(primary, chat_main=None) -> dict:
    """Issue #1 (a user's llama.cpp main model "stuck in the list"): the first row of the page's list is the model the
    conversation runs on - the last one that answered, else Agent Zero's own chat model (its model settings, never
    KAME's config.json) - not a fallback entry. ``main_chat`` says so; ``local`` says it runs on the user's own machine
    or network, so KAME never moves a reply to it unless it is written in the fallback list (1.9.0.6). Never raises."""
    row = {"main_chat": True, "local": False, "in_list": False}
    try:
        row["in_list"] = any(_kame_names_match(e["identity"], primary) for e in list(_KAME_FALLBACK_MODELS))
        if chat_main:       # 1.9.0.7.1: the chat's own model (its preset), whose endpoint says whether it is local
            row["local"] = _kame_entry_is_local(chat_main)
            return row
        for role, provider, name, api_base in _kame_configured_slots():
            if role == "chat" and provider and name and _kame_names_match(f"{provider}:{name}".lower(), primary):
                row["local"] = _kame_entry_is_local({"provider": provider, "api_base": api_base})
                break
    except Exception:
        pass
    return row


def _kame_chat_models(context_id):
    """1.9.0.7.1 (issue #1): ``(chat, main)`` for the chat on screen (``context_id``): ``chat`` the model its next reply
    is built with (Agent Zero v2.16's ``get_chat_model_config``: the chat's own preset included), ``main`` the main
    model the walk goes to next (`_kame_main_model_entry`, 1.8.3.1 D1); ``(None, None)`` with no chat named, a chat
    gone, or a host without that resolver. Before, the list's first row was the last model that answered in ANY chat,
    else the Settings model: a user's chat on a Gemini preset read "main" and "next reply: qwen3.8-27b" (his local
    Settings model, which the walk never uses since 1.9.0.6)."""
    if not context_id:
        return None, None
    try:
        import importlib
        from agent import AgentContext
        chat = AgentContext.get(str(context_id))
        agent = getattr(chat, "agent0", None) if chat is not None else None
        mc = importlib.import_module("plugins._model_config.helpers.model_config")
        reader = getattr(mc, "get_chat_model_config", None)
        if agent is None or not callable(reader):
            return None, None
        slot = reader(agent) or {}
        if not _kame_slot_identity(slot):
            return None, None
        own = {"provider": str(slot["provider"]).strip().lower(), "name": str(slot["name"]).strip(),
               "api_base": str(slot.get("api_base") or "").strip(), "identity": _kame_slot_identity(slot)}
        try:
            main = _kame_main_model_entry(agent)
        except Exception:
            main = None
        return own, main
    except Exception:
        return None, None


def _kame_context_agent(context_id):
    """The chat's first agent for ``context_id``, or None. Never raises."""
    if not context_id:
        return None
    try:
        from agent import AgentContext
        chat = AgentContext.get(str(context_id))
        return getattr(chat, "agent0", None) if chat is not None else None
    except Exception:
        return None


def _kame_context_preset(context_id) -> str:
    """1.9.0.9: the Agent Zero preset the chat on screen runs on ("" when unknown or no preset has lists)."""
    if not _KAME_PRESET_LISTS:
        return ""
    agent = _kame_context_agent(context_id)
    return _kame_effective_preset(agent) if agent is not None else ""


def _kame_view_rows(context_id):
    """1.9.0.7.1: ``(rows, chat_main)``: the list's rows as ``(role, entry)`` in the walk's own order for the chat on
    screen - its model (``primary``), then the main model when the walk goes there (1.8.3.1 D1, the owner's "3, then
    main, 1, 2, 4"; never the same model, a local one (1.9.0.6), or with no list), then the list without it.
    1.9.0.9: the list is the chat's preset's own main list when it has one (``lane_lists``)."""
    chat_main, settings_main = _kame_chat_models(context_id)
    main_list = lane_lists(_kame_context_preset(context_id))[LANE_MAIN]
    primary = _kame_known_spelling(chat_main["identity"]) if chat_main else _kame_primary_identity()
    head = [("primary", {"identity": primary})] if primary else []
    if (chat_main and settings_main and main_list and not _kame_entry_is_local(settings_main)
            and not _kame_names_match(settings_main["identity"], primary)):
        head.append(("main", settings_main))
    mains = [h["identity"] for r, h in head if r == "main"]
    listed = [("fallback", e) for e in main_list
              if not any(_kame_names_match(m, e["identity"]) for m in mains)]
    return head + listed, chat_main


def _kame_slot_of(agent, reader_name) -> str:
    """The identity of one of the chat's model slots (``get_utility_model_config`` ...), "" when unknown."""
    try:
        import importlib
        mc = importlib.import_module("plugins._model_config.helpers.model_config")
        reader = getattr(mc, reader_name, None)
        return _kame_slot_identity(reader(agent) or {}) if callable(reader) else ""
    except Exception:
        return ""


def fallback_setup(agent, lists) -> dict:
    """1.9.1.6 (owner point 276): the setup in use as a fallback preset keeps it (``kame_presets``): the main model of
    the chat on screen (``agent`` None: Agent Zero's setting) with its plain numbers, and the lists in force."""
    slot = {}
    try:
        import importlib
        mc = importlib.import_module("plugins._model_config.helpers.model_config")
        slot = mc.get_chat_model_config(agent) or {}
    except Exception:
        pass
    return _KPRE.setup(slot, {"main": lists[LANE_MAIN], "utility": lists[LANE_UTILITY]}, _KAME_RESERVE_IDS)


def _kame_fallback_presets(agent, lists) -> dict:
    """KAME's own fallback presets for the page and the chip's menu; nothing when they cannot be read."""
    try:
        return _KPRE.view(fallback_setup(agent, lists))
    except Exception:
        return {"fallback_presets": []}


def _kame_preset_names() -> list:
    """Agent Zero's model presets by name (its own list, Default first); [] on a host without presets."""
    try:
        import importlib
        mc = importlib.import_module("plugins._model_config.helpers.model_config")
        return [str(p.get("name") or "") for p in (mc.get_presets() or []) if isinstance(p, dict) and p.get("name")]
    except Exception:
        return []


def lanes_view(context_id=None) -> dict:
    """1.9.0.9 (decisions/0009): what the Fallback tab and the chip's menu show - the chat's preset, each lane's list
    in force (the preset's own or the plain one), the lane switches, the per-model "no fallback", the embedding lane.
    Model names and counts only."""
    agent = _kame_context_agent(context_id)
    preset = _kame_effective_preset(agent) if agent is not None else ""
    own = _KAME_PRESET_LISTS.get(preset.casefold()) or {} if preset else {}
    lists = lane_lists(preset)

    def rows(entries):
        return [{"identity": e["identity"], "label": e.get("label") or _kame_model_label(e["identity"]),
                 "provider": e.get("provider", ""), "name": e.get("name", ""), "api_base": e.get("api_base", ""),
                 "no_fallback": _kame_pinned(e["identity"])} for e in entries]
    names = _kame_preset_names()
    by_key = {n.casefold(): n for n in names}
    return {
        "preset": preset, "presets": names,
        "own": {LANE_MAIN: LANE_MAIN in own, LANE_UTILITY: LANE_UTILITY in own},
        LANE_MAIN: rows(lists[LANE_MAIN]), LANE_UTILITY: rows(lists[LANE_UTILITY]),
        # the editor's sources: the default lists, and each preset's own lists (by Agent Zero's spelling of its name)
        "plain": {LANE_MAIN: rows(_KAME_FALLBACK_MODELS), LANE_UTILITY: rows(_KAME_UTILITY_FALLBACK_MODELS)},
        "preset_lists": {by_key.get(k, k): {lane: rows(v) for lane, v in lists_.items()}
                         for k, lists_ in _KAME_PRESET_LISTS.items()},
        # 1.9.1.1: no chat on screen (the window opened from the home page) asks Agent Zero's global setting -
        # its readers take agent=None - so the Utility list keeps its model 0 (was "", "Utility model 1")
        "utility_model": _kame_slot_of(agent, "get_utility_model_config"),
        "embedding_model": _kame_slot_of(agent, "get_embedding_model_config"),
        "main_switch": _KAME_MODEL_SWITCH, "utility_fallback": bool(_KAME_UTILITY_FALLBACK),
        "no_fallback": sorted(_KAME_NO_FALLBACK_IDS), "reserve": sorted(_KAME_RESERVE_IDS), "embedding": embedding_view(),
        **_kame_fallback_presets(agent, lists),
    }


#: 1.9.1.0 defect E: ``[candidates, stats, ledger]`` of the last chat call (empty before the first one)
_KAME_CHAT_CANDS: list = []


def _kame_next_model(chat_main=""):
    """1.9.1.0 defect E (owner point 112): the entry the decision core would start the next chat reply on
    (``next_lead`` over the last chat call's candidates); None before the first chat call or when none is usable, and
    (1.9.1.9) when that call was made for another main than ``chat_main``: a model just picked, or another chat."""
    try:
        if not _KAME_CHAT_CANDS:
            return None
        cands, stats, ledger = _KAME_CHAT_CANDS
        if chat_main and not any(c.main and _kame_names_match(c.entry, chat_main) for c in cands):
            return None
        return _KD.next_lead(cands, ledger, stats, ledger.clock())
    except Exception:
        return None


def _kame_core_marked(identity) -> bool:
    """1.9.1.0 defect E: the decision core still holds the model busy (its probe due or not): it is only probed."""
    try:
        ledger = _kame_ledger_get()
        if ledger is None:
            return False
        return any(_kame_names_match(e, identity) and ledger.model_state(e).get("state") == "busy"
                   for e in list(getattr(ledger, "_models", {}) or {}))
    except Exception:
        return False


def _kame_core_busy_until(identity) -> float:
    """1.9.1.3: the wall time the decision core asks a model it holds busy again (its next probe), or 0.0.

    The core holds a model busy on the provider's "overloaded" (503, 529) and asks it again on its probe clock; the
    page's busy window (``_KAME_BUSY_UNTIL``) is set only by a race the model lost, so a 503 on the lead left the menu
    and the Overview reading "busy earlier" while Hermes' read "overloaded · asked again in ..." from the same core
    (``transport.busy_view``). Never raises."""
    try:
        ledger = _kame_ledger_get()
        if ledger is None:
            return 0.0
        mono = ledger.clock()
        due = [float(ledger.model_state(e).get("probe_due") or 0.0)
               for e in list(getattr(ledger, "_models", {}) or {})
               if _kame_names_match(e, identity) and ledger.model_state(e).get("state") == "busy"]
        due = [d for d in due if d > mono]
        return ledger._to_wall(max(due)) if due else 0.0
    except Exception:
        return 0.0


def _kame_fallback_view(now, context_id=None) -> dict:
    entries = []
    rows, chat_main = _kame_view_rows(context_id)
    for role, entry in rows:
        identity = entry["identity"]
        with _KAME_LOCK:
            busy, probed = _kame_busy_state(identity, now)
            until = max([u for i, u in _KAME_BUSY_UNTIL.items() if _kame_names_match(i, identity)] or [0.0])
            kind = next((k for i, k in _KAME_BUSY_KIND.items() if _kame_names_match(i, identity)), "busy")
        core_until = _kame_core_busy_until(identity)
        if core_until > now and not busy:
            # 1.9.1.3: the core's own overloaded wait, as Hermes' rows read it ("overloaded · asked again in ...")
            busy, kind, until, probed = True, "busy", core_until, core_until - _KAME_PROBE_EVERY_S
        _missing = _kame_missing_row(identity, now)      # 1.9.0.6 (0019 A6)
        entries.append({
            "identity": identity, "label": _kame_model_label(identity), "role": role,
            "missing_until": _missing["until"] if _missing else None,
            "missing_hint": _missing["hint"] if _missing else "",
            "missing_name": ((entry.get("label") or _kame_model_label(identity)) if _missing else ""),
            "missing_provider": (str(identity).split(":", 1)[0] if _missing else ""),
            "busy_kind": kind if busy else None, "busy_until": until if busy else None,
            "probe_at": (probed + _KAME_PROBE_EVERY_S) if (busy and probed is not None) else None,
            "marked": _kame_core_marked(identity),
            **(_kame_main_chat_row(identity, chat_main) if role == "primary" else {}),
        })
    mode = _KAME_MODEL_SWITCH
    if not any(role == "fallback" for role, _entry in rows):       # 1.9.0.9: the chat's preset's own list counts
        state, why = "no_chain", ("Switching: off - no fallback models are set in Agent Zero, so API Rotation waits for your keys. "
                                  "Add some in the Fallback models tab and switching is automatic.")
    elif _KAME_NO_MODEL_FALLBACK:
        state, why = "off_by_flag", "Switching: off - \"Ignore my fallback list\" is on, so API Rotation waits for your keys."
    elif mode == "never" or (mode == "timed" and _KAME_FAILOVER_AFTER_S <= 0):
        # 1.9.1.6 (owner point 281): one switch on screen, on or off; an older set time of 0 is off
        state, why = "off_by_zero", "Fallback: off - turn it on with the switch of your list."
    else:
        # 1.9.0.7 (Hermes ``state._fallback_view``): a model whose every key rests is passed at once (the core's R5),
        # and a set time other than 0 works as Automatic (``_kame_switch_on``); the old words said "after a few
        # seconds" and "once you have waited N s".
        state, why = "on", ("Switching: automatic - when your provider is busy, Agent Zero answers with the next "
                            "model below at once; the same when your model is out of today's quota or every key "
                            "is resting, and the next model races a reply that is late (API Rotation learns how "
                            "long your model usually takes). Your model comes back as soon as it can answer, "
                            "and the first model in the list is always tried first.")
    # 1.9.0.6 (0019 A6b, parity with Hermes ``state._fallback_view``): one line per model of the list the provider said
    # it does not know - the words of the page's ``missingModelLines``.
    missing = [f"Model '{e['missing_name'] or e.get('identity')}' was not found by {e['missing_provider']} - check the "
               f"name in your fallback list" + (f" (did you mean '{e['missing_hint']}'?)" if e["missing_hint"] else "")
               for e in entries if e.get("missing_until") is not None]
    return {"state": state, "why": why, "warning": "", "entries": entries, "missing": missing}


def status_view(context_id=None, now=None) -> dict:
    """The ONE view every surface reads (see the block comment above). Pure: builds, never writes."""
    now = time.time() if now is None else float(now)
    keys = _kame_key_view(now)
    events = _KJ.EVENTS.recent(50) if _KJ is not None else []
    fallback = _kame_fallback_view(now, context_id)
    chat_main = next((e["identity"] for e in fallback["entries"] if e["role"] == "primary"), "")
    return {
        "pools": keys["pools"],
        "key_groups": keys["key_groups"],
        "totals": keys["totals"],
        "activity": _kame_activity(keys, context_id, now),
        "fallback": fallback,
        "next_model": _kame_next_model(chat_main),           # 1.9.1.0 defect E: the core's own next reply
        "lanes": _kame_safe_lanes_view(context_id),          # 1.9.0.9 (decisions/0009)
        "events": events,
        "lifetime": _kame_life_totals(),
        "moves": _kame_group_moves(events),
        "replies": replies_report(),
        "utility_replies": utility_replies_report(),      # 1.9.1.4: the menu's Utility switch
        "speed": speed_report(),
        "quota_use": quota_use_view(now),
        "generated_at": now,
    }


#: v1.8.1.4. The status code written in the text ("Error code: 429", "HTTP 429"),
#: never three digits inside another number. As a substring of this list, "429"
#: matched "you requested 34290 tokens", "prompt is too long: 214290 tokens"
#: and "token count (1429000)": a context-length 400 read as a throttle, was
#: never terminal, and every key was rested while the oversized request went
#: out again. Hermes had the same substring and gets the same rule.
_STATUS_429_IN_TEXT = re.compile(r"(?<![0-9.])429(?![0-9])")


def _names_a_throttle(err_msg: str, strict: bool = False) -> bool:
    """Whether the words name a throttle. `strict` (v1.8.1.4, as in Hermes): the
    phrases only, for a status that already blames the request -- under a 400,
    "Invalid value 429 for parameter max_tokens" is a value, not a status."""
    if strict:
        return any(ind in err_msg for ind in _RATE_LIMIT_INDICATORS)
    return (any(ind in err_msg for ind in _RATE_LIMIT_INDICATORS)
            or bool(_STATUS_429_IN_TEXT.search(err_msg)))


_REQUEST_FAULT_STATUSES = (400, 404, 405, 410, 413, 415, 422, 451, 501)


_RATE_LIMIT_INDICATORS = (
    "too many requests", "rate limit", "rate_limit",
    "quota exceeded", "quota left", "no quota",
    "resource exhausted", "resource_exhausted",
    "tokens per min", "requests per min", "quota_exceeded",
    # --- v1.6.0.1: families whose 429 says none of the words above ----------
    # Every entry here is a spent counter on THIS credential, which is the
    # definition of "rotate to another key". Before this release each one fell
    # into the generic `other` bucket at a flat 20s, with no escalation and no
    # daily/per-minute distinction — a whole provider's throttling read as an
    # unrecognised error.
    #
    # `throttl` is a bare stem on purpose. Alibaba spells its entire 429 family
    # with this one word and never with "rate limit": Throttling,
    # Throttling.RateQuota, Throttling.BurstRate, Throttling.AllocationQuota.
    # It arrives in the error CODE rather than the sentence, which is why the
    # stem is worth more than any full phrase.
    "throttl",
    # Z.AI 1308 / 1310. A spent counter described without either of the two
    # phrases every entry above depends on.
    "usage limit reached",
    "limit exhausted",
    # A concurrency ceiling is a per-credential counter like any other — the
    # next key has its own. Named by Kimi and MiniMax alongside RPM and TPM.
    "concurrent limit", "concurrency limit", "concurrent requests limit",
    # A counter named by its unit and its window and by nothing else:
    # "You have exceeded your limit of 200000 tokens per day". The daily
    # markers below already read the window out of the same words; nothing
    # upstream had ever called this a quota failure, so they were never asked.
    "tokens per day", "tokens per hour", "tokens per week", "tokens per month",
    "requests per day", "requests per hour",
)

# --- v1.0.1: STRICT daily / account-limit markers (multi-provider) ---
# These are intentionally narrow so a per-minute (RPM/TPM) error is NEVER
# misclassified as daily. Google per-minute errors say "PerMinute" and contain
# the word "quota" but NOT any of these tokens.
_DAILY_LIMIT_INDICATORS = (
    "perday",            # Google quotaId: GenerateRequestsPerDayPerProjectPerModel
    "per day",
    "per-day",
    "/day",              # quota_metric .../generate_content_daily_requests is also caught by "daily"
    "requests per day",
    "tokens per day",
    "daily",             # generic / Groq "daily limit"
    "rpd",               # Requests Per Day
    "insufficient_quota",  # OpenAI: out of credits / account quota
    "insufficient quota",
)


def _is_daily_or_account_limit(exc) -> bool:
    """True if the error looks like a daily quota OR an account/credit limit.

    Strict on purpose: matches only tokens that cannot appear in a normal
    per-minute rate-limit message. Used to override a misleading short
    retryDelay with a proper long cooldown.
    """
    text = _evidence_text(exc)
    return any(ind in text for ind in _DAILY_LIMIT_INDICATORS)


def _extract_quota_marker(exc) -> str:
    """Return a SHORT tag naming WHICH quota the provider reported (v1.0.6).

    Purpose: make KAME's daily/per-minute classification eyeball-verifiable in
    the normal log without dumping the raw JSON. A Gemini 429, for example,
    carries `"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"` →
    this returns "PerDay". A per-minute quota → "PerMinute". Returns "" when the
    error names no quota (nothing is appended). Never raises — logging must not
    break rotation.
    """
    try:
        # v1.6.0.1: the quota id often survives only in a PARSED payload,
        # because the adapter that raised this already spent the body — so the
        # search runs over the structured evidence too, and accepts the
        # snake_case spelling a parsed dict uses as well as the JSON one.
        text = _evidence_text(exc)
        m = (re.search(r'"quotaid"\s*:\s*"([^"]+)"', text)
             or re.search(r"'quota_?id'\s*:\s*'([^']+)'", text)
             or re.search(r'quota_?limit["\']?\s*[:=]\s*["\']([^"\']+)', text))
        raw = m.group(1) if m else ""
        hay = (raw or text).lower()
        if any(t in hay for t in ("perday", "per day", "per-day", "/day",
                                  "requests per day", "tokens per day", "rpd")):
            return "PerDay"
        if any(t in hay for t in ("perminute", "per minute", "per-minute",
                                  "per min", "requests per min", "tokens per min", "rpm")):
            return "PerMinute"
        if "insufficient" in hay:
            return "InsufficientQuota"
        return raw[:40] if raw else ""
    except Exception:
        return ""


#: The three spellings the quota id arrives under. ``quotaId`` is what Google
#: puts in ``google.rpc.QuotaFailure.violations[]``; ``quota_limit`` is the
#: snake_case form a parsed payload uses; ``quotaLimit`` is the camelCase one
#: some adapters keep. All three name the same field.
_QUOTA_ID_PATTERNS = (
    re.compile(r'"quotaid"\s*:\s*"([^"]+)"'),
    re.compile(r"'quota_?id'\s*:\s*'([^']+)'"),
    re.compile(r'quota_?limit["\']?\s*[:=]\s*["\']([^"\']+)'),
)


def _quota_window_from_id(exc) -> str:
    """``"per_day"``, ``"per_minute"`` or ``""`` — from the quota id ALONE.

    v1.6.0.3, and the difference from :func:`_extract_quota_marker` is the
    whole point: that function falls back to scanning the entire message when
    it finds no id, which is right for a log tag and wrong for a decision.
    This one reads the provider's own field or says nothing.

    Why it has to exist. Google reports **both** free-tier quotas under the
    identical metric name —
    ``generativelanguage.googleapis.com/generate_content_free_tier_requests``
    — and separates them only here:

    ====================================================  ================
    quotaId                                               what it means
    ====================================================  ================
    ``GenerateRequestsPerMinutePerProjectPerModel-...``   seconds
    ``GenerateRequestsPerDayPerProjectPerModel-...``      the rest of the day
    ====================================================  ================

    :func:`_is_daily_or_account_limit` decides the same question by searching
    the *whole* message for ``"daily"``, ``"per day"``, ``"/day"`` or
    ``"rpd"``. Its docstring calls that strict, on the reasoning that a
    per-minute message cannot contain those words. It can. A host may append
    its own prose — Hermes welds *"a few hundred requests/day for Gemini Flash
    models"* onto the sentence — and a quota list may name several counters
    while violating one. Either way a per-minute throttle is read as a daily
    cap and a healthy key sits out an hour.

    So when the provider names the window, the provider decides, in **both**
    directions: a ``PerMinute`` id means this is not daily no matter what the
    prose says, and a ``PerDay`` id means it is daily even if the prose is
    silent. The substring heuristic keeps its job for everything that files no
    id at all — most providers, most of the time.

    Never raises. Classification must not be the thing that ends a turn.
    """
    try:
        text = _evidence_text(exc)
        raw = ""
        for pattern in _QUOTA_ID_PATTERNS:
            match = pattern.search(text)
            if match:
                raw = match.group(1).lower()
                break
        if not raw:
            return ""
        if any(t in raw for t in ("perday", "per_day", "per-day", "per day", "/day", "rpd")):
            return "per_day"
        if any(t in raw for t in ("perminute", "per_minute", "per-minute",
                                  "per minute", "/minute", "rpm")):
            return "per_minute"
        return ""
    except Exception:
        return ""


def _parse_duration_to_seconds(text):
    """Parse a duration EXPRESSION into seconds.

    Handles compound provider formats: "6m 11.52s" (Groq), "2h 30m", "1h",
    "45s", "683.050353ms" (Gemini, whenever the wait is under a second),
    "2970.938289688s", and a bare number ("90" -> 90s). Returns float or None.
    IMPORTANT: only call this on a substring already isolated as a duration
    (e.g. captured right after a "retry"/"try again in" keyword) - never on a
    whole error message, or stray digits (model names, ids) would be misread
    as seconds.

    07/09/2026: the millisecond spellings lead the alternation, and the order
    is the fix. Python takes the leftmost branch that matches, so with `m` ahead
    of `ms` the text "683.050353ms" surrendered its `m`, the trailing `s` was
    left for a pass that needed a digit first, and the hint was read as 683
    MINUTES. Found in the Hermes port on the owner's own pool, 07/09/2026:
    five keys benched between 4 and 12 hours off sub-second hints, and only a
    manual pool reset let them back in. This file had the identical defect and
    the identical exposure - `_extract_retry_delay` feeds `_apply_cooldown`
    directly - so it is corrected here in the same breath rather than left as
    a known bug in the other port.
    """
    if not text:
        return None
    total = 0.0
    found = False
    for val, unit in re.findall(
        r'(\d+(?:\.\d+)?)\s*'
        r'(milliseconds?|millis|msecs?|ms'
        r'|h|hr|hrs|hour|hours'
        r'|m|min|mins|minute|minutes'
        r'|s|sec|secs|second|seconds)?',
        text.lower(),
    ):
        if val == "":
            continue
        v = float(val)
        if unit in ("ms", "msec", "msecs", "milli", "millis",
                    "millisecond", "milliseconds"):
            total += v / 1000.0
        elif unit in ("h", "hr", "hrs", "hour", "hours"):
            total += v * 3600.0
        elif unit in ("m", "min", "mins", "minute", "minutes"):
            total += v * 60.0
        else:  # s / sec / bare number -> seconds
            total += v
        found = True
    return total if found else None


# --- KEY HEALTH MANAGEMENT ---

# v1.6.0.1: how long a row survives after nothing offers it any more.
#
# The grace is load-bearing. Two agents can hold different key lists for one
# identity — a settings edit that has reached one and not the other, a subagent
# built from an older config — and dropping a row the moment one of them looks
# away would erase a cooldown the other one just earned. Five minutes is longer
# than any plausible gap between two callers and far shorter than the daily
# bench it protects.
_KAME_POOL_GRACE_S = 300.0


def _model_hold(kd):
    """Read the independent model component, accepting legacy state rows.

    sick_until remains an effective projection for older diagnostics. A legacy
    caller explicitly changing it supplies a new model deadline, not an account
    deadline; the provider component remains authoritative and independent.
    Call under _KAME_LOCK, like all health helpers.
    """
    until = float(kd.get("sick_until") or 0)
    projection = float(kd.get("_hold_projection", until) or 0)
    if "model_until" not in kd or until != projection:
        kd["model_until"] = until
        kd["model_kind"] = kd.get("hold_kind") or ("server" if kd.get("consecutive_server") else "")
        kd["model_scope"] = kd.get("hold_scope", "")
        # Record that this legacy/external sick_until value has been absorbed
        # into the model component. Without this acknowledgement a caller that
        # immediately shortens model_until (server thaw) would have that change
        # overwritten by the same stale projected sick_until on the next read.
        kd["_hold_projection"] = until
    return float(kd.get("model_until") or 0)


def _effective_hold_until(identity, key, kd):
    """Project max(model, account) without destroying either provenance."""
    # v1.8.1.5: never past the ceiling from *now*. Every hold is stored at most
    # `_KAME_MAX_HOLD_S` ahead of the moment it was set, so a component further
    # out than that means the wall clock stepped back since (NTP, a resume, a
    # hand-set clock) or the ceiling was lowered. Measured: a 30s rest read
    # 7229s after a two-hour step back. Every selection passes through here
    # (`_get_identity_state`), so this is where the hold is trimmed.
    ceiling = time.time() + _KAME_MAX_HOLD_S
    model_until = _model_hold(kd)
    if model_until > ceiling:
        kd["model_until"] = model_until = ceiling
    account = _KAME_ACCOUNT_HOLDS.get((_kame_paid_from(identity), key), {})
    account_until = float(account.get("until") or 0)
    if account_until > ceiling:
        account["until"] = account_until = ceiling
    if account_until > model_until:
        kd["hold_kind"] = account.get("kind", "")
        kd["hold_scope"] = "account"
    else:
        kd["hold_kind"] = kd.get("model_kind", "")
        kd["hold_scope"] = kd.get("model_scope", "")
    kd["sick_until"] = kd["_hold_projection"] = max(model_until, account_until)
    return kd["sick_until"]


def _kame_paid_from(identity):
    """Whose limit a whole-key hold is: the provider's, its free models apart (1.9.1.6, ``kame_decide.paid_from``)."""
    return _KD.paid_from(identity) if _KD is not None else str(identity).split(":", 1)[0]


def _refresh_account_projections(provider, key):
    for ident, state in _KAME_KEY_HEALTH.items():
        if _kame_paid_from(ident) == provider and key in state.get("keys", {}):
            _effective_hold_until(ident, key, state["keys"][key])


def _get_identity_state(identity, all_keys):
    global _KAME_KEY_HEALTH
    if identity not in _KAME_KEY_HEALTH:
        _KAME_KEY_HEALTH[identity] = {"keys": {}}
    state = _KAME_KEY_HEALTH[identity]
    now = time.time()
    for k in all_keys:
        if k not in state["keys"]:
            state["keys"][k] = {
                "sick_until": 0,
                "last_used": 0,
                "request_log": [],  # timestamps of requests in 60s window
                # timestamp of the most recent transition into sickness.
                # Used ONLY by the compression-aware filter in _get_best_key.
                "last_sick_at": 0,
                # v1.0.1: consecutive rate-limit failures (resets on success).
                # Drives the adaptive backoff escalation.
                "consecutive_rl": 0,
                # v1.0.1 fix: consecutive 503/500 server failures (resets on
                # success). Separate from consecutive_rl so a server outage and a
                # quota storm never inflate each other's cooldown.
                "consecutive_server": 0,
                # v1.6.0.1: consecutive CREDENTIAL refusals — a bare 401 or a
                # revoked key. Reset by any success and by any failure of
                # another kind, because "three in a row" has to mean in a row.
                "consecutive_refusals": 0,
                # v1.6.0.1: the same ladder for `denied`, kept in its own
                # counter so a model-scoped 403 can never feed retirement.
                "consecutive_denials": 0,
                # v1.6.0.1: when this key left rotation, 0 while it has not.
                # Retiring is not deleting: the row stays, the config is
                # untouched, and one successful call brings it straight back.
                "retired_at": 0,
                # v1.6.0.1: the last time this key was among the candidates.
                # Drives the pruning below.
                "last_offered": now,
            }
            # v1.8.1.0: a hold the previous process was serving comes back,
            # never longer than the ceiling allows now.
            if _KJ is not None:
                try:
                    held = _KJ.hold_for(identity, k)
                except Exception:
                    held = None
                if held:
                    kd_new = state["keys"][k]
                    model = held.get("model")
                    account = held.get("account")
                    if "model" not in held and "account" not in held:
                        if held.get("scope") == "account":
                            account = held
                        else:
                            model = held
                    if model:
                        kd_new["model_until"] = min(float(model["until"]), now + _KAME_MAX_HOLD_S)
                        kd_new["model_kind"] = model.get("kind", "")
                        kd_new["model_scope"] = model.get("scope", "")
                    if account:
                        account = dict(account)
                        account["until"] = min(float(account["until"]), now + _KAME_MAX_HOLD_S)
                        slot = (_kame_paid_from(identity), k)
                        if account["until"] > _KAME_ACCOUNT_HOLDS.get(slot, {}).get("until", 0):
                            _KAME_ACCOUNT_HOLDS[slot] = account
                    kd_new["last_sick_at"] = float(held.get("at", now))
        else:
            # Defensive: backfill for keys created on earlier versions.
            state["keys"][k].setdefault("last_sick_at", 0)
            state["keys"][k].setdefault("consecutive_rl", 0)
            state["keys"][k].setdefault("consecutive_server", 0)
            state["keys"][k].setdefault("consecutive_refusals", 0)
            state["keys"][k].setdefault("consecutive_denials", 0)
            state["keys"][k].setdefault("retired_at", 0)
            state["keys"][k]["last_offered"] = now
        _effective_hold_until(identity, k, state["keys"][k])

    # v1.6.0.1: the pool now mirrors the live candidate list instead of only
    # ever growing.
    #
    # Until this release nothing anywhere removed from `state["keys"]` — the
    # only `pop` in this file is `_KAME_STORM`, which is the log collapser. So a
    # key edited out of the .env kept its `sick_until`, kept its
    # `consecutive_rl` ladder, and went on being counted in every "N of M keys
    # resting" the user was shown. It becomes visible the moment that count
    # reaches a screen, which is what v1.6.0.1 does.
    #
    # An EMPTY `all_keys` mirrors nothing at all. A loader that failed once — a
    # settings read mid-write, a provider block momentarily absent — is not
    # evidence that every key was deleted, and treating it as such would wipe a
    # pool's entire cooldown history over a transient read.
    if all_keys:
        stale = [
            k for k, kd in state["keys"].items()
            if (now - float(kd.get("last_offered") or 0)) > _KAME_POOL_GRACE_S
        ]
        for k in stale:
            state["keys"].pop(k, None)
    return state


def _kame_is_the_accounts(kind, scope) -> bool:
    """Money is the account's. 1.9.1.6: but a free allowance given model by model (Alibaba's, Volcano's) is that model's."""
    return kind in ("insufficient_quota", "billing") and scope != "per_model"


def _mark_key_health(identity, key, success=True, delay=20, kind="other",
                     sized_by: str = "", bare: bool = False, scope: str = "",
                     window: str = "", account: str = ""):
    """Update health state for a key after a completed (or failed) attempt.
    (v1.9.1.6: ``account`` is the organization the refusal names, or "".)
    (v1.9.0.2: an answer forgets the return time the provider named for the key, ``_KAME_STATED_BACK``.)

    Returns the ACTUAL delay applied (after any adaptive-backoff escalation)
    so the caller can log the real cooldown.

    Design note (kept from v0.5.6):
      On success we DO append `now` to request_log here, on top of the append
      already done at selection time in `_get_best_key`. This intentionally
      gives successful keys slightly heavier "weight" in the 60s window, which
      biases `_get_best_key` toward more even dispersion across the pool.

    Adaptive backoff (v1.0.2 — per-kind ceilings):
      The per-key `consecutive_rl` / `consecutive_server` counters escalate
      cooldowns and reset on any success.
      - daily / insufficient_quota: escalate 20s -> 40s -> ... capped at
        _KAME_DAILY_COOLDOWN_S (the classifier already floors these at the daily
        cooldown; the escalation is just a belt-and-suspenders net).
      - per_minute: **does not escalate** since v1.6.0.3. Every strike trusts
        the provider's own retryDelay, and when it named none the classifier's
        flat 20s stands. Repeating a throttle is not evidence the provider
        lied — on a rolling window it is the ordinary case. The streak is still
        counted, for the reports, but it no longer sizes anything.
      - server (5xx): **does not escalate** since 07/09/2026. Flat
        _KAME_SERVER_BASE_S, or a longer wait the provider itself stated. A 503
        is not metered, so a longer rest buys nothing; and the old per-key
        ladder was measured climbing while the rest of the pool answered fine.
        See the constant for the full reasoning and for what this costs during
        a sustained outage. `consecutive_server` is still counted because
        `_thaw_server_cooled_keys` reads it.
    """
    if success:
        _KAME_STATED_BACK.pop((identity, key), None)
    global _KAME_KEY_HEALTH, _KAME_CALL_COUNT
    now = time.time()
    applied = delay
    with _KAME_LOCK:
        if identity not in _KAME_KEY_HEALTH:
            return applied
        state = _KAME_KEY_HEALTH[identity]
        if key not in state["keys"]:
            return applied
        kd = state["keys"][key]
        _model_hold(kd)
        if success:
            kd["last_used"] = now
            kd["sick_until"] = 0
            kd["request_log"].append(now)
            kd["consecutive_rl"] = 0       # rate-limit backoff reset
            kd["consecutive_server"] = 0   # server backoff reset
            # v1.6.0.1: one answer is the whole of the evidence that a
            # credential works. It clears the refusal streak AND brings a
            # retired key straight back — retiring was never a deletion.
            kd["consecutive_refusals"] = 0
            kd["consecutive_denials"] = 0
            kd["consecutive_unsized"] = 0  # v1.8.1.0: the ladder starts again at 1s
            kd["rest_label"] = ""
            kd["hold_kind"] = ""
            kd["model_until"] = kd["_hold_projection"] = 0
            kd["model_kind"] = kd["model_scope"] = kd["hold_scope"] = ""
            # v1.8.1.0: the key answered, so no deadline of its is proven short.
            kd["short_streak"] = 0
            kd["last_hold_until"] = 0
            kd["last_hold_sized_by"] = ""   # 1.9.0.5 (E1)
            # v1.8.1.0: what this key was told is forgotten the moment it
            # answers, so the memory cannot outlive its evidence by one call.
            _KAME_STATED_RL.pop((identity, key), None)
            kd["retired_at"] = 0
            # 1.7.0.4. The pool is demonstrably serving, so any run of daily
            # labels that was accumulating doubt starts over. One answer on
            # ANY key of this identity is the whole of the evidence.
            _KAME_NO_ANSWER_SINCE.pop(identity, None)
            # v1.8.1.0: an account-wide hold this key carries on the provider's
            # other models is refuted by this answer — the account is serving.
            provider = _kame_paid_from(identity)
            _KAME_ACCOUNT_HOLDS.pop((provider, key), None)
            _KAME_ACCOUNT_PENDING.pop((provider, key), None)
            _kame_note_limit(identity, key, "", "", "", now, 0)
            _refresh_account_projections(provider, key)
            _KAME_STATS["ok"] += 1
            _KAME_CALL_COUNT += 1
            _KAME_CALLS["last_call_at"] = time.time()
            if _KJ is not None:
                _kame_journal_defer("note_answer", identity, key)   # 1.9.0.6 (0019 A1): written after the lock
        else:
            applied = float(delay)
            measured = False  # v1.8.1.0: may measured refutation widen this?
            # v1.6.0.1: a refusal is not a clock. `auth`, `revoked` and `denied`
            # all start at the refusal bench and climb the same doubling ladder
            # toward the daily ceiling, so a permission that really is permanent
            # reaches an hour by itself while a plan somebody upgrades, or a
            # token that was mid-refresh, comes back in the seconds it actually
            # took.
            #
            # The two counters are kept apart on purpose. `consecutive_refusals`
            # is what retirement reads, and `denied` must never feed it: a model
            # the key is not entitled to is not evidence about the key.
            if kind in ("auth", "revoked"):
                cnt = int(kd.get("consecutive_refusals", 0)) + 1
                kd["consecutive_refusals"] = cnt
                escalated = min(
                    _KAME_REFUSAL_REST_S * (2 ** (cnt - 1)), _KAME_DAILY_COOLDOWN_S
                )
                applied = max(applied, escalated)
                if kind in _KAME_RETIRE_ON_SIGHT_KINDS or cnt >= _KAME_REFUSALS_BEFORE_RETIRING:
                    if not kd.get("retired_at"):
                        kd["retired_at"] = now
                        _KAME_STATS["retired"] = _KAME_STATS.get("retired", 0) + 1
            elif kind == "denied":
                cnt = int(kd.get("consecutive_denials", 0)) + 1
                kd["consecutive_denials"] = cnt
                escalated = min(
                    _KAME_REFUSAL_REST_S * (2 ** (cnt - 1)), _KAME_DAILY_COOLDOWN_S
                )
                applied = max(applied, escalated)
                # No retirement, ever. See _KAME_RETIRING_KINDS.
            elif kind == "insufficient_quota":
                # Money, not a window. No amount of pool liveness makes a key
                # with no credit work, so this one keeps the full cooldown
                # unconditionally — which is why 1.7.0.4 splits it out of the
                # branch below rather than leaving the two sharing a verdict
                # they no longer share a reason for.
                cnt = int(kd.get("consecutive_rl", 0)) + 1
                kd["consecutive_rl"] = cnt
                applied = max(applied, _KAME_DAILY_COOLDOWN_S)
            elif kind == "daily":
                # 1.7.0.4. **A daily label is evidence, not proof.** Ported
                # from the Hermes side with the measurements that produced it;
                # see `_KAME_DAILY_REPROBE_S` for the numbers.
                #
                # Until now this branch read `max(applied, escalated)` with
                # `applied` already forced to the full cooldown by
                # `_classify_error`, so the ladder behind it could never fire
                # and the first daily label cost the hour outright. That is the
                # behaviour being replaced, not a ladder being removed.
                #
                # `_delay_source` reports `"kame"` for every daily refusal, and
                # it is right: this file deliberately discards Google's daily
                # retryDelay (v1.0.5, and the Hermes port later measured why —
                # 107 of 114 of those hints were exactly the seconds left in
                # the current clock minute). So the number arriving here is
                # always ours, and ours is the one to reconsider.
                cnt = int(kd.get("consecutive_rl", 0)) + 1
                kd["consecutive_rl"] = cnt
                since = _KAME_NO_ANSWER_SINCE.setdefault(identity, now)
                pool_alive = (now - since) < _KAME_POOL_SILENCE_BEFORE_THE_DAY_S
                if sized_by == "provider":
                    measured = True
                    # v1.8.1.0 (Hermes 1.7.0.2's rule, ported): a long reset the
                    # provider itself STATED — OpenRouter's free-models-per-day
                    # moment, a `resets_at` — is served, not re-probed. Only a
                    # bare daily label was ever the doubtful case. The ceiling
                    # below still bounds it.
                    applied = float(applied)
                elif pool_alive:
                    # The label says the day is over and the pool says
                    # otherwise, by answering. Re-probe.
                    applied = min(_KAME_DAILY_REPROBE_S, _KAME_DAILY_COOLDOWN_S)
                else:
                    # Nobody has answered on this identity for the whole
                    # silence window. The label is no longer contradicted.
                    applied = max(applied, _KAME_DAILY_COOLDOWN_S)
            elif kind == "per_minute":
                # v1.6.0.3: repeating a throttle is not evidence the provider
                # lied, so a number the provider named is never multiplied; the
                # streak is counted for the reports and sizes nothing it named.
                #
                # v1.8.1.0, in the order the Hermes port decides it
                # (``core/carousel.py::_escalate``):
                #   1. stated for THIS refusal      -> that number, floored at 1s
                #   2. stated earlier for THIS key  -> that number, floored at 1s
                #      on this model (learned per key, forgotten on an answer)
                #   3. never stated, Gemini's bare  -> the ladder 1, 2, 4 ... 64
                #      RESOURCE_EXHAUSTED shape
                #   4. never stated, anything else  -> the flat unsized rest (30s)
                # A sub-second rest is a spin rather than a cooldown, hence the
                # floor; and only a number the provider named resets the ladder.
                kd["consecutive_rl"] = int(kd.get("consecutive_rl", 0)) + 1
                learned_at = (identity, key)
                learned = float(_KAME_STATED_RL.get(learned_at, 0.0) or 0.0)
                if sized_by == "provider":
                    if 0 < applied <= _KAME_RL_BACKOFF_CAP_S:
                        _KAME_STATED_RL[learned_at] = max(learned, float(applied))
                    applied = max(float(applied), _KAME_RL_FLOOR_S)
                    kd["consecutive_unsized"] = 0
                    kd["rest_label"] = ""
                    measured = True
                elif learned > 0:
                    applied = max(min(learned, _KAME_RL_BACKOFF_CAP_S), _KAME_RL_FLOOR_S)
                    kd["consecutive_unsized"] = 0
                    kd["rest_label"] = ""
                    measured = True
                elif bare and _KAME_UNSIZED_BACKOFF:
                    # Saturated before exponentiation so a long streak cannot
                    # overflow ``2.0 ** n`` before ``min`` ever runs.
                    rung = int(kd.get("consecutive_unsized", 0)) + 1
                    kd["consecutive_unsized"] = rung
                    cap = max(1.0, min(_KAME_MAX_HOLD_S, _KAME_UNSIZED_BACKOFF_MAX_S))
                    exponent = rung - 1
                    applied = cap if exponent >= math.log2(cap) else min(2.0 ** exponent, cap)
                    kd["rest_label"] = "backoff.%d" % rung
                else:
                    # The flat rest `_extract_retry_delay` already supplied —
                    # or, v1.8.1.0, one named window's default (a PerMinute
                    # quota id with no number rests 65s), which is measured.
                    kd["consecutive_unsized"] = 0
                    kd["rest_label"] = ""
                    measured = window in _KAME_STRETCH_CAPS
            elif kind == "server":
                # 07/09/2026: **a 5xx never escalates.** The owner's rule, and
                # the arithmetic is his: a 503 is not metered. It costs no
                # quota, so resting a key longer buys nothing at all and only
                # holds back a credential that was never at fault.
                #
                # v1.0.1 had put a ladder here — 5 -> 10 -> 20 -> 40 -> 80,
                # capped — so that a SUSTAINED outage would eventually take the
                # pool cold and hand over to the EXHAUSTED_RETRY ETA-sleep
                # instead of spinning. It was written after a real 83-minute
                # Gemini outage and it did work for that case.
                #
                # What ended it is the case it was never asked about. The
                # counter is per key and only that key's own success clears
                # it, so a key that caught two blips while the rest of the pool
                # answered normally still climbed. Measured in the Hermes port
                # on the owner's own keys: 7 of 16 escalations above the base
                # happened with another key answering inside the previous two
                # minutes, one of them sidelining a healthy key for 40 seconds
                # while its neighbour was serving. A 5xx is the MODEL's
                # condition, not the credential's — this file has said so since
                # v1.0.2 — and a counter asking "how often has this key seen
                # one" is asking about the credential.
                #
                # The trade, named rather than left to be discovered: during a
                # genuinely sustained outage the pool no longer goes cold, so
                # the ETA-sleep does not engage and the carousel keeps turning.
                # That is `decisions/0002-eternal-carousel-no-timeout`, it
                # spends no quota, and the storm-collapse keeps the log
                # readable. The owner made this trade knowingly.
                #
                # The counter itself is still kept: `_thaw_server_cooled_keys`
                # uses it to tell a key benched by an outage from a key benched
                # by its own quota, and thawing the second kind would wipe a
                # real cooldown.
                kd["consecutive_server"] = int(kd.get("consecutive_server", 0)) + 1
                applied = max(applied, _KAME_SERVER_BASE_S)
            # v1.0.5: never SHORTEN an existing cooldown. A long daily-quota protection
            # (e.g. set by a previous daily hit) must never be overwritten by a shorter
            # server-busy (10s) or per-minute hit on the same key. Without this, a 503
            # on a daily-exhausted key would wipe the 1h protection and the key would
            # be re-probed 50 minutes too early (confirmed from log6 overnight analysis).
            # v1.6.0.1: "three in a row" has to mean in a row. A 429 or a 503
            # between two 401s is evidence that the credential reached the
            # provider and was metered, which is exactly what a dead key cannot
            # do — so it resets the streak.
            if kind not in ("auth", "revoked"):
                kd["consecutive_refusals"] = 0
            if kind != "denied":
                kd["consecutive_denials"] = 0
            if kind != "per_minute":
                # Not a throttle at all (a 503, a timeout, a refusal): the
                # ladder's count is left where it is - a busy model mixes 503s
                # into its bare 429s - but this rest is not a rung.
                kd["rest_label"] = ""
            # v1.8.1.0: measured refutation. See `_KAME_SHORT_GRACE_S`.
            if kind in ("per_minute", "daily"):
                lane = window or ("per_day" if kind == "daily" else "per_minute")
                prev_until = float(kd.get("last_hold_until", 0) or 0)
                landed = (prev_until > 0 and kd.get("last_hold_kind") == kind
                          and kd.get("last_hold_window") == lane
                          and 0.0 <= now - prev_until <= _KAME_SHORT_GRACE_S)
                streak = int(kd.get("short_streak", 0)) + 1 if landed else 0
                kd["short_streak"] = streak
                if measured and streak >= 2:
                    factor = (_KAME_STRETCH_MAX_FACTOR if streak - 1 >= math.log2(_KAME_STRETCH_MAX_FACTOR)
                              else 2.0 ** (streak - 1))
                    widened = min(float(applied) * factor, _KAME_STRETCH_CAPS.get(lane, _KAME_HARD_DELAY_CAP_S))
                    if widened > applied:
                        applied = widened
                        kd["rest_label"] = "stretch.x%d" % int(factor)
            else:
                # A different kind of failure breaks the chain: a 503 between
                # two throttles says nothing about the throttle's deadline.
                kd["short_streak"] = 0
                lane = ""
            # v1.8.0.0: the ceiling, on what is STORED and not only on what is
            # reported. Every branch above ends here.
            applied = min(float(applied), _KAME_MAX_HOLD_S, _KAME_HARD_DELAY_CAP_S)
            kd["last_hold_until"] = now + applied
            kd["last_hold_kind"] = kind
            kd["last_hold_window"] = lane
            kd["last_hold_sized_by"] = sized_by or ""   # 1.9.0.5 (E1): who named this time, the provider or KAME
            kd["last_sick_at"] = now
            _kame_note_limit(identity, key, kind, scope, account, now, now + applied)
            account_wide = _kame_is_the_accounts(kind, scope)
            if scope == "account" and not account_wide:
                # 1.9.0.5 (E2, decisions/0036): proof is money (above), a deadline the PROVIDER stated, or a hold
                # already confirmed and still standing. A label alone holds this model's key and waits for a
                # DIFFERENT model to say the same on the same key within ``_KAME_ACCOUNT_CONFIRM_S``.
                slot = (_kame_paid_from(identity), key)
                if sized_by == "provider" or _KAME_ACCOUNT_HOLDS.get(slot, {}).get("until", 0) > now:
                    account_wide = True
                else:
                    pending = _KAME_ACCOUNT_PENDING.get(slot)
                    if (pending is not None and pending.get("identity") != identity
                            and 0.0 <= now - float(pending.get("at", 0) or 0) <= _KAME_ACCOUNT_CONFIRM_S):
                        account_wide = True
                        _KAME_ACCOUNT_PENDING.pop(slot, None)
                    else:
                        _KAME_ACCOUNT_PENDING[slot] = {"identity": identity, "at": now}
            if account_wide:
                # v1.8.0.0: out of credit belongs to the account, not to the
                # model. The same key is benched on every model of this
                # provider it has been seen on; other keys are untouched.
                # v1.8.1.0: so does a throttle the evidence names account-wide
                # (Codex `usage_limit_reached`, OpenRouter's free-models bucket,
                # a `PerProject` quota) — bounded by the same ceiling, and
                # cleared on every model by this key's next answer.
                provider = _kame_paid_from(identity)
                slot = (provider, key)
                previous = _KAME_ACCOUNT_HOLDS.get(slot, {})
                deadline = max(float(previous.get("until", 0) or 0), now + applied)
                _KAME_ACCOUNT_HOLDS[slot] = {
                    "until": deadline, "kind": kind, "scope": "account", "at": now,
                    # 1.9.0.5 (E1): the re-test leaves a hold alone that money or a stated deadline put there
                    "sized_by": ("provider" if (sized_by == "provider" or previous.get("sized_by") == "provider")
                                 else ""),
                }
                _refresh_account_projections(provider, key)
                if _KJ is not None:
                    _kame_journal_defer("note_hold", identity, key, deadline, kind, "account")   # 1.9.0.6 (0019 A1)
            else:
                previous_until = float(kd.get("model_until", 0) or 0)
                deadline = max(previous_until, now + applied)
                kd["model_until"] = deadline
                if now + applied >= previous_until:
                    kd["model_kind"] = kind
                    kd["model_scope"] = str(scope or "")
                _effective_hold_until(identity, key, kd)
                if _KJ is not None:
                    # 1.9.0.5 (E2): a model-only hold that came from an account LABEL is kept on disk as a model
                    # row. Stored with scope "account" the journal would file it as an account-wide hold, and the
                    # next start (or a new model) would find the whole provider resting on one label.
                    _scope_kept = kd.get("model_scope", "")
                    _kame_journal_defer("note_hold", identity, key, deadline, kd.get("model_kind", kind),
                                        "" if _scope_kept == "account" else _scope_kept)   # 1.9.0.6 (0019 A1)
            _KAME_STATS[kind] = _KAME_STATS.get(kind, 0) + 1
    _kame_journal_drain()
    return applied


def _thaw_server_cooled_keys(identity, exclude_key, new_cooldown=3.0):
    """Fast pool recovery after a server outage (v1.0.3).

    Called when a call SUCCEEDS right after KAME had to sleep on a fully-cold
    pool — i.e. an outage just ended. It brings every OTHER still-cooling key
    that was cooled by a 5xx (``consecutive_server > 0``) FORWARD to a few
    seconds from now, so the whole pool snaps back to healthy almost at once
    instead of trickling back one ~90s cooldown at a time. "Rotate for hours,
    but resume as soon as possible."

    Strictly scoped + conservative:
      * Only ``server``-cooled keys (consecutive_server > 0) are touched —
        daily / per-minute / quota / auth cooldowns (which are REAL per-key
        limits, tracked separately) are NEVER cleared by another key's success.
      * It only ever SHORTENS a cooldown (``min`` with the current value), never
        extends one, and never makes a key sick.
      * The SELECTION path (``_get_best_key``) is untouched. Worst case if the
        recovery was a fluke: a few keys get re-probed a bit early and re-cool —
        bounded, self-correcting.

    Returns the number of keys thawed.
    """
    now = time.time()
    thawed = 0
    with _KAME_LOCK:
        state = _KAME_KEY_HEALTH.get(identity)
        if not state:
            return 0
        for i, (k, kd) in enumerate(state["keys"].items()):
            if k == exclude_key:
                continue
            model_until = _model_hold(kd)
            if (int(kd.get("consecutive_server", 0)) > 0
                    and kd.get("model_kind", "server") == "server"
                    and model_until > now):
                # small per-key stagger so they don't all re-probe in lockstep
                target = now + new_cooldown + (i % 5) * 0.4
                if target < model_until:
                    kd["model_until"] = target
                    kd["model_kind"] = "server"
                    kd["model_scope"] = ""
                    _effective_hold_until(identity, k, kd)
                    if _KJ is not None:
                        _kame_journal_defer("note_hold", identity, k, target, "server", "")   # 1.9.0.6 (0019 A1)
                    thawed += 1
    _kame_journal_drain()
    return thawed


# --- v1.6.0.1: the evidence that was already on the exception ----------------
#
# Everything before this release read `str(exc)` and the response headers. That
# is most of the evidence and not all of it, and the part it missed is the part
# providers have been moving TOWARDS: a parsed error object filed on the
# exception, whose body has already been consumed by the adapter that raised it.
# When that happens `str(exc)` is a human sentence and every machine-readable
# field — the quota id, the reason, the RetryInfo — is sitting one attribute
# away, unread.
#
# Two rules keep this from becoming a fishing expedition:
#
#   1. Only NAMED, structured fields are read. Not `__dict__`, not every
#      attribute — a classifier that reads whatever it finds will eventually
#      match a marker inside something that is not an error description.
#   2. The result is BOUNDED. A provider that returns a megabyte of HTML must
#      not turn every substring check in this file into a scan of it.
_EVIDENCE_ATTRS = ("details", "body", "error", "code", "reason", "status")
_EVIDENCE_MAX_CHARS = 4000


def _evidence_text(exc) -> str:
    """`str(exc)` plus the structured fields, lowercased and length-bounded.

    Used everywhere this file used to call `str(exc).lower()` for a marker
    check, so a marker that lives in a parsed payload is found by exactly the
    same vocabulary that finds it in a sentence.
    """
    parts = [str(exc)]
    try:
        for name in _EVIDENCE_ATTRS:
            value = getattr(exc, name, None)
            if value is None or callable(value):
                continue
            if isinstance(value, (str, int, float)):
                parts.append(str(value))
            elif isinstance(value, (dict, list, tuple)):
                parts.append(repr(value))
        # The response object, when the SDK kept one. Body first: a provider
        # that files its quota id anywhere files it there.
        response = getattr(exc, "response", None)
        if response is not None:
            for name in ("text", "content"):
                raw = getattr(response, name, None)
                if isinstance(raw, (str, bytes)) and raw:
                    parts.append(raw.decode("utf-8", "replace")
                                 if isinstance(raw, bytes) else raw)
                    break
            headers = getattr(response, "headers", None)
            if isinstance(headers, dict):
                parts.append(repr(headers))
    except Exception:
        pass  # evidence gathering must never be the thing that raises
    # " | " rather than " ": a retry hint at the end of one part must not
    # read the next part's digits as more of its duration.
    return " | ".join(parts)[:_EVIDENCE_MAX_CHARS].lower()


def _evidence_status(exc):
    """The HTTP status, walking `__cause__` / `__context__` when it is not here.

    litellm and the OpenAI SDK both re-wrap provider errors, and the wrapper
    does not always carry the status the wrapped one had. Five levels, because
    the chain is short in practice and an unbounded walk on a cyclic chain is a
    hang rather than a bug.
    """
    # Wrapped whole, for the same reason `_evidence_text` is: `getattr` runs
    # arbitrary provider code when the attribute is a property, and an SDK whose
    # `.response` raises once the body is consumed would otherwise turn a
    # recoverable 429 into an exception thrown from inside the classifier — a
    # crash in the code whose entire job is to keep the run alive. Found by
    # `tests/test_v1_6_0_1.py`, not by a provider.
    try:
        seen = set()
        current = exc
        for _ in range(5):
            if current is None or id(current) in seen:
                break
            seen.add(id(current))
            for attr in ("status_code", "code", "http_status"):
                try:
                    value = getattr(current, attr, None)
                except Exception:
                    continue
                if isinstance(value, int) and 100 <= value <= 599:
                    return value
                if isinstance(value, str) and value.isdigit() and 100 <= int(value) <= 599:
                    return int(value)
            try:
                response = getattr(current, "response", None)
                value = getattr(response, "status_code", None)
            except Exception:
                value = None
            if isinstance(value, int) and 100 <= value <= 599:
                return value
            current = (getattr(current, "__cause__", None)
                       or getattr(current, "__context__", None))
    except Exception:
        return None
    return None


# --- v1.8.1.0: the evidence reader both ports judge with ---
# `kame_evidence.py` is the Hermes port's error reader (its catalogue of
# provider field values, its prose tables and its sizing cascade), ported so
# the two hosts give the same verdict on the same payload. It is consulted
# first; when it has nothing to stake a verdict on it returns None and every
# rule below decides exactly as it did before.
try:
    from usr.plugins.api_rotation_by_kame import kame_evidence as _KE
except Exception:
    try:
        import kame_evidence as _KE  # running from the plugin directory, e.g. in tests
    except Exception:
        _KE = None


# v1.8.2.7: the Hermes port's provider quirks (`core/provider_quirks.py`, 82
# providers learned from their own documentation and graded against independent
# answer keys). Evidence only: no rule looks at the provider's name (R01).
try:
    from usr.plugins.api_rotation_by_kame import kame_quirks as _KQ
except Exception:
    try:
        import kame_quirks as _KQ  # running from the plugin directory, e.g. in tests
    except Exception:
        _KQ = None

#: v1.8.2.7 (Hermes decisions/0024): statuses that ARE a timeout, whatever the
#: body says. The key is fine: rest 0 s, rotate once; the second in a row goes
#: back to Agent Zero (or to the next model of the fallback list).
_KAME_TIMEOUT_STATUSES = frozenset({408, 499, 504, 524})


def _quirk_body(exc):
    """The structured body a provider sent, for `kame_quirks` (never raises)."""
    try:
        body = getattr(exc, "body", None)
        if body:
            return body
        response = getattr(exc, "response", None)
        if response is not None:
            raw = getattr(response, "text", None)
            if isinstance(raw, (str, bytes)) and raw:
                return raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    except Exception:
        pass
    return None


def _kame_quirk(exc, kind=""):
    """`kame_quirks.reinterpret` for one exception: a better kind, or None."""
    if _KQ is None or exc is None:
        return None
    try:
        body = _quirk_body(exc)
        said = _KQ.reinterpret(_evidence_status(exc), kind or "other", str(exc), body)
        # 1.9.1.6: a 403 of the host behind an aggregator denies this key nothing
        return None if said == "denied" and _KE is not None and _KE.looks_like_upstream_wrapper(body) else said
    except Exception:
        return None


def _kame_reach(kind, judgment, exc):
    """How far a limit reaches: ``account``, ``per_model`` or no claim. 1.9.1.6: the provider's words are read for the
    kind the engine settled on; before, money found by a quirk (out of credit on a 403) rested one model only."""
    said = judgment.scope if judgment is not None and judgment.family in ("throttle", "billing") else ""
    if _KQ is None:
        return said
    try:
        return _KQ.quota_reach(kind, said, str(exc), _quirk_body(exc))
    except Exception:
        return said


def _kame_closed_door(exc):
    """A 503 / no-instance / local-model-not-loaded: every key meets the same door."""
    if _KQ is None or exc is None:
        return False
    try:
        return bool(_KQ.names_maintenance(_evidence_status(exc), str(exc), _quirk_body(exc)))
    except Exception:
        return False


def _kame_judgment(exc):
    """`kame_evidence.judge()` for one exception, or None. Never raises."""
    if _KE is None or exc is None:
        return None
    try:
        return _KE.judge(exc, status=_evidence_status(exc), now=time.time())
    except Exception:
        return None


_KAME_ACCOUNT_WAIT = re.compile(r'resets_(in_seconds|at)["\']?\s*[:=]\s*["\']?([0-9]+(?:\.[0-9]+)?)')


def _kame_account_wait(exc) -> float:
    """1.9.1.8: the wait an account states inside litellm's text (``"resets_in_seconds": 259200``, or ``resets_at`` as a
    moment), which the evidence reader misses there and drops above 24 h; 0 when none. The account rested the 30 s default
    and was asked again at every step. The user's ceiling (one hour by default) still decides when it is asked again."""
    said = _KAME_ACCOUNT_WAIT.findall(_evidence_text(exc) or str(exc))
    waits = [float(n) - (time.time() if how == "at" else 0.0) for how, n in said]
    return next((w for w in waits if w > 0), 0.0)


def _extract_retry_delay(exc, with_source: bool = False):
    """Extract retry-after from an API error. Falls back to 20s default.

    v1.6.0.1 adds ``with_source``. When true this returns ``(value, source)``
    where source is one of ``attr`` / ``retry_delay`` / ``header`` / ``text`` /
    ``default``. Nothing about the number changes; what changes is that the
    caller can now tell a deadline the PROVIDER stated from one this plugin
    invented, which is the difference between a tally that means something and
    a tally that only counts failures.


    Order: structured attributes -> HTTP headers -> regex on message text.
    Accepted range: 0 < val <= 86400s (24h). The ceiling rejects absurd /
    parse-error values while respecting honest long waits (daily quotas).

    v1.0.1: also reads the structured ``exc.retry_delay`` (Google RetryInfo,
    a Duration-like object with .seconds/.nanos) and parses compound duration
    expressions ("6m 11.52s", "2h 30m") via _parse_duration_to_seconds.
    """
    cap = _KAME_HARD_DELAY_CAP_S

    # 1a. litellm/openai retry_after attribute (usually an int of seconds)
    retry_after = getattr(exc, "retry_after", None)
    if retry_after is not None:
        try:
            val = float(retry_after)
            if 0 < val <= cap:
                return (val, "attr") if with_source else val
        except (ValueError, TypeError):
            pass

    # 1b. v1.0.1: structured retry_delay (Google RetryInfo Duration)
    rd = getattr(exc, "retry_delay", None)
    if rd is not None:
        secs = None
        if hasattr(rd, "seconds") or hasattr(rd, "nanos"):
            try:
                secs = float(getattr(rd, "seconds", 0) or 0) + float(getattr(rd, "nanos", 0) or 0) / 1e9
            except (ValueError, TypeError):
                secs = None
        else:
            try:
                secs = float(rd)
            except (ValueError, TypeError):
                secs = _parse_duration_to_seconds(str(rd))
        if secs is not None and 0 < secs <= cap:
            return (secs, "retry_delay") if with_source else secs

    # 2. HTTP response headers
    headers = (getattr(exc, "headers", None) or getattr(exc, "response_headers", None)
               or getattr(exc, "litellm_response_headers", None)
               or getattr(getattr(exc, "response", None), "headers", None))
    if headers:
        ra = None
        if isinstance(headers, dict):
            ra = headers.get("retry-after") or headers.get("Retry-After")
        elif hasattr(headers, "get"):
            ra = headers.get("retry-after") or headers.get("Retry-After")
        if ra:
            try:
                val = float(ra)
                if 0 < val <= cap:
                    return (val, "header") if with_source else val
            except (ValueError, TypeError):
                pass

    # 3. Parse from error message text. Capture the duration EXPRESSION right
    #    after a retry keyword, then parse it (handles "6m 11.52s", "37s",
    #    "2970.93s", "retryDelay: 1s", "Please try again in 2h 30m").
    #
    #    v1.6.0.3 reads the STRUCTURED evidence here, not just `str(exc)`.
    #    Every other reader in this file moved to `_evidence_text` when it
    #    turned out that adapters spend the response body and leave the
    #    provider's own fields reachable only through the parsed payload or
    #    `exc.response` — and this one, the reader whose whole job is to find
    #    the number, was left behind. On a Gemini 429 that meant
    #    `"retryDelay": "41.3s"` sitting in `exc.response.text`, three lines
    #    from a `quotaId` this file already reads from exactly there, while
    #    the function returned its 20-second default and reported the source
    #    as `default` — so the tally recorded "the provider said nothing"
    #    about a refusal in which the provider had said precisely how long.
    #
    #    The regex is unchanged and still anchors on a retry keyword before
    #    capturing, so widening the haystack cannot turn a model name or an
    #    id into a duration.
    #
    # 2b. v1.8.1.0: every other place a provider states a wait, read the way
    #     the Hermes port reads it — `retry-after-ms`, a `*ratelimit*reset*`
    #     header (an absolute epoch or a duration), Codex's `resets_at` /
    #     `resets_in_seconds` pair, an aggregator's reset header folded into
    #     the body, and a dated moment in the sentence ("regain access on
    #     2026-10-01 at 00:00 UTC").
    if _KE is not None:
        try:
            candidates = _KE.delay_candidates(
                message=str(exc), body=_KE.body_of(exc), headers=_KE.headers_of(exc),
                exc=exc, now=time.time(),
            )
        except Exception:
            candidates = []
        for secs, src in list(candidates) + [(min(_kame_account_wait(exc), cap), "body")]:
            if 0 < secs <= cap:
                tag = ("header" if src.startswith("header") else "body" if src.startswith("body")
                       else "attr" if src.startswith("exception") else "text")
                return (secs, tag) if with_source else secs
    err_msg = _evidence_text(exc) or str(exc)
    match = re.search(
        # v1.8.1.0: a number, its unit, and further number+unit pairs ("6m
        # 11.52s") - never a sentence's full stop followed by the next digits.
        r'(?:retry[_\s-]*(?:after|delay|in)|try\s+again\s+in)[:\s"\']*'
        r'([0-9]+(?:\.[0-9]+)?\s*(?:ms|[hms])?(?:[ \t]*[0-9]+(?:\.[0-9]+)?\s*(?:ms|[hms]))*)',
        err_msg,
        re.IGNORECASE,
    )
    if match:
        dur = _parse_duration_to_seconds(match.group(1))
        if dur is not None and 0 < dur <= cap:
            return (dur, "text") if with_source else dur

    # v1.8.0.2: the owner's measured unsized-throttle rest, not a flat 20.
    rest = _KAME_UNSIZED_THROTTLE_REST_S
    return (rest, "default") if with_source else rest


# --- v1.0.8: permanently DENIED key/project (403) ---
# Distinct from an invalid key (400/401 -> `auth`) and from a quota hit (429).
# A 403 PERMISSION_DENIED means the provider is refusing this key for this
# model on purpose: the project was suspended ("Your project has been denied
# access. Please contact support."), the API was never enabled for it, or the
# model is not authorized for that key's tier. None of that clears in 20s.
# Before v1.0.8 this landed in the generic `other` bucket (20s cooldown), so a
# permanently-dead key came back to the front of the carousel three times a
# minute and burned a full round trip on EVERY user turn — confirmed in a
# 15-key production pool where one denied key was picked first on 8 consecutive
# calls. Now it is quarantined for the daily cooldown like an invalid key, so
# it is re-probed about once an hour (still self-healing if the user fixes the
# project) instead of every 20 seconds.
_PERMANENT_DENIAL_INDICATORS = (
    "permission_denied",
    "permission denied",
    "denied access",
    "consumer_suspended",
    "service_disabled",
    "api_key_service_blocked",
    "has not been used in project",
    "is disabled for this project",
    # --- v1.6.0.1 additions -------------------------------------------------
    # A model outside the tier the key pays for. This is about the PAIRING, not
    # about the credential: the same key is very often the healthiest one in the
    # account on every other model, which is why `denied` is scoped per
    # provider:model and is never allowed to retire a key.
    "model not authorized",
    "model not available",
    # Z.AI 1311: "Your current subscription plan does not yet include access to
    # ${model_name}". Per-model by construction — the plan is fine, this one
    # model is outside it. Both spellings, because a substring match cannot see
    # past the "yet".
    "does not include access to",
    "does not yet include access to",
)

# Deliberately NOT in the tuple above, with the reason attached, because an
# omission nobody wrote down gets "fixed" by the next reader:
#
#   "model not found" — it is about the MODEL NAME, not the credential. The
#     Hermes port had it in this family and its own corpus caught the cost: the
#     host says `model_not_found` (try a different model, do not touch the key),
#     KAME said `auth` and rotated — walking the entire pool over a misspelt
#     model name and benching every key in it. Agent Zero already routes 404 to
#     `_is_terminal_error`, which is the correct answer, and
#     `tests/test_v1_6_0_1.py` asserts it stays that way.
#
#   The exception CLASS names `AuthenticationError` / `PermissionDeniedError` —
#     these are the classes of every 401 and every 403 respectively, not a
#     statement about this key. Mapping them would recreate, by a different
#     road, the exact defect that removing `"unauthorized"` above repairs.
_DENIAL_EXCLUDED_ON_PURPOSE = (
    "model not found",
    "AuthenticationError",
    "PermissionDeniedError",
)


# v1.6.0.1: exception classes that mean "the connection did not happen".
# Curated, never folded into a general lookup — see the note in
# `_classify_error` for why a class name must not be allowed to state a
# provider's verdict. Names only, so litellm/openai/httpx do not have to be
# importable for this to work.
_TRANSPORT_EXCEPTION_CLASSES = frozenset({
    "APIConnectionError",
    "APITimeoutError",
    "ConnectError",
    "ConnectTimeout",
    "ConnectionError",
    "ConnectionResetError",
    "ReadError",
    "ReadTimeout",
    "RemoteProtocolError",
    "WriteError",
    "WriteTimeout",
    "PoolTimeout",
    "ProxyError",
    "SSLError",
    "Timeout",
    "TimeoutException",
})


def _is_permanent_denial(exc: Exception) -> bool:
    """True for a 403-class refusal that another 20s will not fix (v1.0.8).

    Matches on the status code (403) OR on the provider's own textual marker —
    litellm sometimes rewraps a Gemini 403 as a `BadRequestError` whose
    `status_code` is not carried over, so the text check is not redundant.
    Never matches a 429: quota is classified before this in `_classify_error`.
    """
    if _evidence_status(exc) == 403:
        return True
    err_msg = _evidence_text(exc)
    return any(ind in err_msg for ind in _PERMANENT_DENIAL_INDICATORS)


def _is_bare_resource_exhausted(exc) -> bool:
    """v1.8.1.0: exactly Gemini's bare refusal, judged by its payload.

    HTTP 429, a status of RESOURCE_EXHAUSTED, and nothing the provider stated
    about when to come back: no retryDelay, no Retry-After, no quotaId, no
    "retry in N" sentence. Evidence, never the provider's name - any provider
    refusing in exactly this shape is treated the same, and a Gemini refusal
    that carries a number or a quotaId is not.
    """
    try:
        status = _evidence_status(exc)
        text = (_evidence_text(exc) or str(exc)).lower()
    except Exception:
        return False
    if status is not None and status != 429:
        return False
    if status is None and not _STATUS_429_IN_TEXT.search(text):
        return False
    # The STRUCTURED status - the provider's JSON field or the host's own
    # "429 (RESOURCE_EXHAUSTED)" rendering - not the word anywhere in prose,
    # where a relay can quote it about somebody else's refusal.
    #
    # v1.8.1.4: either quote. `_evidence_text` renders a parsed body with
    # repr(), so an SDK that hands the payload over as a dict reads
    # 'status': 'resource_exhausted' -- single quotes, which the JSON-only
    # pattern never matched, and that refusal skipped the 1-2-4s ladder for a
    # flat 30s. The quota-id patterns below already accept both spellings.
    if not re.search(r'["\']status["\']\s*:\s*["\']resource_exhausted["\']|\(resource_exhausted\)|429\s+resource_exhausted', text):
        return False
    # v1.8.1.4: the quota id under all three spellings `_QUOTA_ID_PATTERNS`
    # reads -- a parsed payload files it as `quota_limit`, and a refusal that
    # names `GenerateRequestsPerMinute...` there is a named window, not bare.
    if ("quotaid" in text or "quota_id" in text or "quota_limit" in text or "quotalimit" in text
            or "retrydelay" in text or "retry_delay" in text):
        return False
    try:
        if _extract_retry_delay(exc, with_source=True)[1] != "default":
            return False
    except Exception:
        return False
    return True


def _classify_error(exc):
    """Classify an error into (delay_seconds, kind, status_code).

    kind in: 'timeout', 'per_minute', 'daily', 'insufficient_quota',
             'server', 'denied', 'other'.  (auth is handled separately in the
             loop.)

    Rate-Limit Intelligence:
    - per-minute 429: trust the provider's parsed retryDelay (exact guidance).
    - daily / account 429: the provider's retryDelay is often MISLEADINGLY
      short (e.g. Google sends "1s" on a daily-exhausted key). We detect the
      daily/account marker and floor the cooldown at _KAME_DAILY_COOLDOWN_S,
      ignoring the misleading value. (Adaptive backoff in _mark_key_health is
      the fallback when no marker is present.)
    """
    # Timeouts: the key isn't broken, just slow/busy
    # v1.8.0.0 (Hermes parity): a timeout rotates and does not bench. The
    # provider went quiet; the key is fine and is selectable again at once. The
    # attempt itself already cost the wait, so a zero rest cannot spin.
    if isinstance(exc, (asyncio.TimeoutError, asyncio.CancelledError)):
        return 0, "timeout", None
    err_msg = _evidence_text(exc)
    if "timeout" in err_msg or "timed out" in err_msg:
        # v1.8.2.7: the word only where no status contradicts it. A 403 that
        # says "your IP has been put into timeout" is a refusal (row
        # doc-ai-horde-403-timeout-ip-and-abuse-bans), and a 400 naming a
        # "timeout" parameter is the request's fault.
        _st_t = _evidence_status(exc)
        if _st_t is None or _st_t >= 500 or _st_t in _KAME_TIMEOUT_STATUSES:
            return 0, "timeout", None

    # v1.6.0.1: the class name, for the one failure that carries nothing else.
    # A transport error has no status code and no body, ever — the socket never
    # got far enough to produce one — so every branch below this point finds
    # nothing to read and it used to land in the generic `other` bucket at 20s.
    # `type(exc).__name__` is the only evidence it has, and three seconds is the
    # whole of the right answer: nothing is wrong with the key, the connection
    # simply did not open.
    #
    # Only connection-shaped classes are listed. Classes that describe a
    # PROVIDER verdict (RateLimitError, AuthenticationError,
    # PermissionDeniedError) are deliberately absent — see
    # `_DENIAL_EXCLUDED_ON_PURPOSE`. Reading a verdict off a class name would
    # shadow the status code and the body, which say the same thing better.
    # v1.8.2.7: only when the exception really carries nothing else. LiteLLM
    # raises `APIConnectionError` (status 500 by default) for provider errors
    # it could not map, with the provider's whole body in the message: a 402
    # "insufficient balance" or a mid-stream throttle frame was read as a
    # dropped socket and rested 3 s on every key (774-row gate, LiteLLM shape).
    _st_c = _evidence_status(exc)
    if type(exc).__name__ in _TRANSPORT_EXCEPTION_CLASSES and (_st_c is None or _st_c == 500) \
            and _kame_judgment(exc) is None and _kame_quirk(exc, "other") is None \
            and not _kame_closed_door(exc):
        # v1.8.0.0: a class that names a timeout has already spent its wait and
        # rotates at once. A connection that never opened fails instantly, so
        # it keeps three seconds: with the network down, a zero rest would turn
        # the pool into a tight loop of refused sockets.
        if "timeout" in type(exc).__name__.lower():
            return 0, "timeout", None
        return 3, "timeout", None

    # v1.6.0.1: the status may be on a wrapper's cause rather than on the
    # wrapper. litellm and the OpenAI SDK both re-raise, and the outer object
    # does not always carry the status the inner one had.
    status_code = _evidence_status(exc)

    # v1.8.2.7 (Hermes decisions/0024): 408 / 499 / 504 / 524 are timeouts. 504
    # used to rest 1 s as a "server" error and 408/499/524 fell into `other` at
    # 20 s - a healthy key benched for a slow provider.
    if status_code in _KAME_TIMEOUT_STATUSES:
        _stated_t = _stated_server_delay(exc)
        if _stated_t:
            # A wait the provider named itself still wins (its number rules).
            return _stated_t, "server", status_code
        return 0, "timeout", status_code

    # v1.8.3.0 (the owner's closed rule, "503 never escalates"; Hermes reads a 5xx
    # before any words): a 503 is ALWAYS a busy server, whatever its body says. A
    # 503 whose body said "payment required" was filed as a spent account and
    # rested a healthy key for an hour. A wait the provider names is still obeyed.
    if status_code == 503:
        _stated_503 = _stated_server_delay(exc)
        return (_stated_503 if _stated_503 else _KAME_SERVER_BASE_S), "server", 503

    # v1.8.1.0: the evidence reader speaks first, and only when a field or a
    # sentence it trusts named the failure. See `kame_evidence.judge`.
    judgment = _kame_judgment(exc)
    if judgment is not None and judgment.family == "throttle" and not judgment.source \
            and status_code == 429 and judgment.seconds is None and "overloaded" in err_msg \
            and "rate_limit" not in err_msg:
        # v1.8.2.7 (Hermes classify parity): a bare 429 whose words say the
        # model or engine is overloaded is congestion, not a spent counter; the
        # server rule below rests the key one second. Only when the reader had
        # nothing but the status to go on, and no structured type says rate_limit
        # (Kimi, tests/test_v1_8_1_4.py). Rows: doc-venice-429-model-overloaded-429,
        # doc-naver-clova-429-overloaded-42902, doc-novita-429-engine-overloaded-relayed.
        judgment = None
    if judgment is not None:
        family = judgment.family
        if family == "upstream":
            # An aggregator relaying somebody else's refusal: our key is fine,
            # so it rests like a busy server and the next key is tried.
            return _KAME_SERVER_BASE_S, "server", (status_code or 502)
        if family == "billing":
            return _KAME_DAILY_COOLDOWN_S, "insufficient_quota", (status_code or 402)
        if family == "denial":
            return _KAME_REFUSAL_REST_S, "denied", (status_code or 403)
        if family == "throttle":
            if judgment.seconds is None:
                # A throttle nothing sizes: the unsized rest, or Gemini's
                # bare-RESOURCE_EXHAUSTED ladder in `_mark_key_health`.
                return _extract_retry_delay(exc), "per_minute", (status_code or 429)
            if judgment.window in ("per_day", "per_week", "per_month"):
                return float(judgment.seconds), "daily", (status_code or 429)
            return float(judgment.seconds), "per_minute", (status_code or 429)
        # `auth_dead` is the loop's credential branch: see `_is_auth_error`.

    # Server / transient errors FIRST (v1.0.2). A 5xx is the provider being
    # momentarily overloaded, NOT the key being spent. Some providers (notably
    # Google) put quota / resource_exhausted / daily text in a 503 body; the
    # v1.0.1 order checked that text BEFORE the status code, so such a 503 fell
    # into the daily-quota branch and cooled a HEALTHY key for an hour — taking
    # the whole pool cold while the same keys stayed healthy on other models. A
    # real daily quota is a 429, never a 5xx, so the status code wins here. The
    # 'server' kind gets the gentle escalating cooldown, not the 1h daily floor.
    # 498 (v1.8.1.0): Groq's "flex tier capacity exceeded" — a busy server in
    # a status no standard set lists, which used to land in `other` at 20s.
    #
    # v1.8.1.4 (Hermes parity, found by a cross-port replay): two rules the
    # Hermes table has and this one did not. "overloaded" is a busy server
    # whatever status carries it -- `kame_evidence.judge` already declines a
    # 429 that says so (unless a structured type says rate_limit, the Kimi
    # case, which it returns as a throttle before this line), and without the
    # word here the 429 fell through to the quota branch and rested a healthy
    # key 30s, escalating. And a 5xx that names its own wait is obeyed, like
    # every other refusal that names one: this branch returned 1s even beside
    # `Retry-After: 30`.
    if status_code in (498, 500, 502, 503, 504, 529) \
            or "service unavailable" in err_msg or "serviceunavailable" in err_msg \
            or "internal server error" in err_msg or "bad gateway" in err_msg \
            or "gateway timeout" in err_msg or "overloaded" in err_msg:
        stated = _stated_server_delay(exc)
        if stated is not None:
            return stated, "server", (status_code or 503)
        return _KAME_SERVER_BASE_S, "server", (status_code or 503)

    # Rate limits / quota (only when it is NOT an explicit server 5xx above)
    if status_code == 429 or _names_a_throttle(err_msg):
        parsed = _extract_retry_delay(exc)
        # v1.6.0.3. The provider's own field first, and it settles the question
        # in both directions. A ``PerMinute`` quota id means this is a rolling
        # window whatever words surround it — which is what stops a host
        # footer saying "a few hundred requests/day" from turning a 40-second
        # throttle into an hour — and a ``PerDay`` id means a daily cap even
        # when the prose never says so. Only when the provider files no id at
        # all does the substring heuristic below get to decide.
        named_window = _quota_window_from_id(exc)
        if named_window == "per_minute":
            return parsed, "per_minute", (status_code or 429)
        if named_window == "per_day" or _is_daily_or_account_limit(exc):
            kind = "insufficient_quota" if "insufficient" in err_msg else "daily"
            # v1.0.5: always use the configured daily cooldown interval regardless of
            # Google's retryDelay. The configured 1h cap is intentional — it means
            # "test this key again every hour." Google's retryDelay for daily quotas
            # is often misleading (too short OR too long — we saw both in production).
            # The _KAME_DAILY_COOLDOWN_S setting is the single source of truth for how
            # often we probe exhausted daily-quota keys. (In v1.0.1-1.0.4 we used
            # max(parsed, _KAME_DAILY_COOLDOWN_S) which respected Google's 9h hint;
            # that caused keys to be locked out for ~10h when probing every hour was
            # both correct and what the setting was designed for.)
            delay = _KAME_DAILY_COOLDOWN_S
            return delay, kind, (status_code or 429)
        return parsed, "per_minute", (status_code or 429)

    # v1.0.8: a 403-class refusal (suspended project / API not enabled / model
    # not authorized for this key). Checked AFTER the quota branch so a 429 is
    # never mistaken for it. Quarantined for the daily cooldown, not 20s.
    # v1.6.0.1: the OPENING rest, not the whole story. `denied` is on the
    # doubling ladder in `_mark_key_health`, so a permission that really is
    # permanent reaches the hourly re-probe by itself, while a plan somebody
    # upgrades — or an API somebody switches on — comes back in the seconds it
    # actually took rather than costing an hour of a key that was never broken.
    # The hour was never load-bearing: only the ladder's ceiling is.
    if _is_permanent_denial(exc):
        return _KAME_REFUSAL_REST_S, "denied", (status_code or 403)

    # Everything else
    return 20, "other", status_code


def _kame_rest_for_failure(identity, key, exc, elapsed=None):
    """v1.8.1.0: classify one failure and rest its key - the one path the loop uses.

    Returns ``(applied, kind, status_code, label, sized_by)``. ``label`` names
    the ladder rung (``backoff.3``) when the RESOURCE_EXHAUSTED ladder sized the
    rest, else "". Tests call this exact function, so what is tested is what runs.
    """
    delay, kind, sc = _classify_error(exc)
    # 1.8.4.0 (E6): the daily limit a refusal states is kept for the ring's detail line. Display only:
    # nothing in selection, rest or wait reads it.
    try:
        if _KLIFE is not None and _KE is not None:
            _KLIFE.LIFETIME.note_limit(identity, _KE.body_of(exc))
    except Exception:
        pass
    # v1.8.2.7: what a provider keeps in a status or a phrase the tables missed.
    quirk = None if sc == 503 else _kame_quirk(exc, "auth" if (kind == "other" and _is_auth_error(exc)) else kind)
    if quirk in ("billing", "per_minute", "server") and (sc or _evidence_status(exc)) == 429 \
            and _delay_source(exc, "per_minute") == "provider":
        quirk = None  # a number the provider STATED outranks one a text rule would invent
    if quirk == "denied":
        delay, kind = _KAME_REFUSAL_REST_S, "denied"
    elif quirk == "billing":
        delay, kind = _KAME_DAILY_COOLDOWN_S, "insufficient_quota"
    elif quirk == "per_minute":
        delay, kind = _extract_retry_delay(exc), "per_minute"
    elif quirk == "server":
        _stated_q = _stated_server_delay(exc)
        delay, kind = (_stated_q if _stated_q else _KAME_SERVER_BASE_S), "server"
    if quirk in ("denied", "billing", "per_minute", "server") and sc is None:
        sc = _evidence_status(exc)
    if kind == "timeout" and not delay and elapsed is not None and elapsed < _KAME_REAL_TIMEOUT_MIN_S:
        # A "timeout" that took no time did not wait for anything: never a
        # zero rest, or a fast-failing pool turns into a tight loop.
        delay = _KAME_FAST_FAILURE_REST_S
    sized_by = _delay_source(exc, kind)
    bare = kind == "per_minute" and sized_by != "provider" and _is_bare_resource_exhausted(exc)
    judgment = _kame_judgment(exc)
    scope = _kame_reach(kind, judgment, exc)
    window = ""
    if judgment is not None and judgment.family == "throttle" and judgment.source == "window":
        window = judgment.window
    elif judgment is not None and judgment.family == "throttle" and judgment.window in (
            "per_minute", "tokens_per_minute", "per_hour", "per_day"):
        window = judgment.window
    _kame_note_stated_back(identity, key, kind, delay, sized_by)   # v1.9.0.2 (Hermes H4): wording only
    named = _KQ.account_named(str(exc), _quirk_body(exc)) if _KQ is not None else ""
    applied = _mark_key_health(identity, key, False, delay, kind, sized_by=sized_by, bare=bare,
                               scope=scope, window=window, account=named)
    label = ""
    try:
        with _KAME_LOCK:
            kd = _KAME_KEY_HEALTH.get(identity, {}).get("keys", {}).get(key) or {}
            label = kd.get("rest_label", "") or ""
    except Exception:
        label = ""
    return applied, kind, sc, label, sized_by


def _kame_credential_verdict(exc):
    """The credential branch of ``_kame_decide_failure`` with no side effect: ``(credential, kind, quirk,
    auth_like)``. ``credential`` is True when the KEY was refused (``kind`` "auth" or "revoked"); 1.9.0.7's
    ``_kame_kind`` reads the same verdict, so the pool and the decision core never disagree on a credential."""
    auth_like = _is_auth_error(exc)
    if not auth_like and _KQ is not None and _evidence_status(exc) in (401, 403):
        # v1.8.2.7: "Authentication failed", "API key not provided": the words
        # say the KEY is bad, whatever a 403 would otherwise mean. Rows:
        # doc-baseten-403-authentication-failed, doc-novita-403-invalid-api-key.
        try:
            auth_like = bool(_KQ.names_bad_key(str(exc), _quirk_body(exc)))
        except Exception:
            auth_like = False
    kind = ("revoked" if _is_revoked_key(exc) else "auth") if auth_like else ""
    # v1.8.2.7: a 403 that does not say the key is bad is a refused model, plan
    # or policy (RFC 9110), and money in words is billing; neither retires a key.
    quirk = _kame_quirk(exc, kind or "other")
    credential = (auth_like and quirk not in ("denied", "billing", "per_minute", "server")) or (
        not auth_like and quirk == "auth")
    return credential, (kind or "auth") if credential else "", quirk, auth_like


def _kame_decide_failure(identity, key, exc, elapsed=None):
    """v1.8.1.0: the whole of what the carousel does with one non-terminal failure.

    The credential branch (a key the provider refused) and every other kind,
    in one function the loop calls and the tests and the answer-key gate call
    too. Returns ``(applied, kind, status_code, label, sized_by)``.
    """
    if _kame_is_identical_refusal(exc):
        # 1.9.0.6 (Hermes failures/0034): the REQUEST was refused for being sent too often, on every key and model
        # of the account. No key rests and nothing goes in a model's record; the carousel holds the payload.
        return 0.0, "payload_repeat", (getattr(exc, "status_code", None) or _evidence_status(exc) or 429), "", "provider"
    credential, kind, _quirk, _auth_like = _kame_credential_verdict(exc)
    if credential:
        applied = _mark_key_health(identity, key, False, _KAME_REFUSAL_REST_S, kind)
        # A credential refusal is always KAME's own number: no provider tells
        # you when a rejected key will start working.
        return applied, kind, getattr(exc, "status_code", None) or _evidence_status(exc), "", "kame"
    result = _kame_rest_for_failure(identity, key, exc, elapsed=elapsed)
    # 1.9.0.7: a quota refusal no longer "steps Faster back to Balanced for ten minutes": Faster is Balanced (one rule
    # of the decision core sets when a late reply is raced), so the pause changed nothing and only put "Faster is
    # paused" on the page (as Hermes since H8).
    if result[1] == "per_minute" and _KP is not None:
        # v1.8.2.7 (Hermes 1.8.2.3): the one event that teaches this key's real RPM.
        try:
            _KP.PACER.on_minute_429(identity, key)
        except Exception:
            pass
    if _KL is not None and elapsed:
        try:
            _KL.LATENCY.note_slow_failure(identity, key, float(elapsed))
        except Exception:
            pass
    return result


def _retirement_suffix(identity: str, key: str) -> str:
    """What to add after a refusal line: has this key left rotation, or not yet?

    v1.6.0.1. Two sentences, never one, because they ask the reader for opposite
    things — *act on this* versus *do not act on this yet*. Counts only; the key
    itself is already rendered by the caller through `_key_display_auth`.
    """
    try:
        with _KAME_LOCK:
            pool = _KAME_KEY_HEALTH.get(identity, {}).get("keys", {})
            kd = pool.get(key) or {}
            retired_here = bool(kd.get("retired_at"))
            strikes = int(kd.get("consecutive_refusals") or 0)
            total = len(pool)
            retired_total = sum(1 for v in pool.values() if v.get("retired_at"))
            live = total - retired_total
    except Exception:
        return ""
    if retired_here:
        if live <= 0:
            # The escape hatch. Every key refused means every key is offered
            # again, so saying "left rotation" here would be a lie.
            return (" — every key in this pool has now been refused, so all of "
                    "them are being offered again and the provider's own error "
                    "will come back")
        return (f" — {retired_total} of {total} keys have left rotation, {live} "
                f"still in it. Nothing was deleted: paste a replacement over it "
                f"and it comes back by itself.")
    if strikes:
        return (f" — refusal {strikes} of {_KAME_REFUSALS_BEFORE_RETIRING}; it is "
                f"still being tried, because one refusal is not proof")
    return ""


def _friendly_error_msg(kind, delay, status_code=None, exc=None):
    """Build a clean, honest one-line status from the classified error.

    Shows the REAL error (status + kind + action), e.g.
      "429 per-minute -> wait 37s - next key..."
      "429 daily-quota -> cooling 1h - next key..."
      "insufficient_quota -> cooling 24h - next key..."
    """
    d = _fmt_duration(delay)
    # v1.0.6: for quota errors, append the provider's own quota tag (PerDay /
    # PerMinute / ...) so the classification is verifiable at a glance — if a
    # line ever says "daily-quota" but the tag reads "[quota: PerMinute]", that
    # is a misclassification you can spot without enabling verbose+errors.
    _qm = _extract_quota_marker(exc) if kind in ("per_minute", "daily", "insufficient_quota") else ""
    _qtag = f" [quota: {_qm}]" if _qm else ""
    if kind == "timeout":
        return f"⏳ timeout → key cooled {d} · rotating to next key..."
    if kind == "per_minute":
        sc = status_code or 429
        return f"⏳ {sc} per-minute → key waits {d} · rotating to next key...{_qtag}"
    if kind == "daily":
        sc = status_code or 429
        return f"⏳ {sc} daily-quota → key cooled {d} · rotating to next key...{_qtag}"
    if kind == "insufficient_quota":
        return f"⏳ insufficient_quota → key cooled {d} · rotating to next key...{_qtag}"
    if kind == "server":
        sc = status_code or 503
        return f"⏳ {sc} server-busy → key cooled {d} · rotating to next key..."
    # v1.6.0.1: three sentences, because the three refusals ask the reader for
    # three different things. Saying "invalid key — replace it" about a bare 401
    # was false often enough to cost real keys, and saying it about a 403 that
    # names one model was false twice over.
    if kind == "revoked":
        sc = status_code or 401
        return (f"\U0001f512 {sc} the provider says this is not a valid key → "
                f"out of rotation (nothing was deleted — paste a replacement "
                f"over it and it comes back by itself)")
    if kind == "auth":
        sc = status_code or 401
        return (f"\U0001f512 {sc} refused with no explanation → key rests {d} and "
                f"is offered last · rotating to next key...")
    if kind == "denied":
        sc = status_code or 403
        return (f"\U0001f6ab {sc} this key may not use THIS model → rested {d} "
                f"for this model only; it is untouched everywhere else "
                f"(project suspended, API not enabled, or model outside the "
                f"key's tier)")
    name = type(exc).__name__ if exc is not None else "error"
    return f"⚠️ {name} → cooling {d} · next key..."


def _scrub_for_log(value) -> str:
    """`str(value)` with every credential shape removed, never truncated. v1.8.1.4.

    The journal's scrubber (the same one refusals.jsonl and events use), so a
    console line and a file line agree about what a secret looks like.
    """
    try:
        if _KJ is not None:
            return _KJ.redact(value, limit=0)
    except Exception:
        pass
    return re.sub(r"(?i)\b(?:AIza|sk-|nvapi-|gsk_|xai-|hf_)[A-Za-z0-9_\-]{8,}", "[redacted]", str(value))


def _raw_error_detail(exc, kind=None, applied=None, status_code=None) -> str:
    """Full, untruncated raw-error dump for the debug log (v1.0.3).

    Shows the exception TYPE, status code, any structured retry attributes, and
    the COMPLETE message — beside the classification KAME assigned (kind +
    applied cooldown). Reading the raw error next to the verdict is how you spot
    a MISCLASSIFICATION (e.g. a 503 that is really a quota / network error).
    Never raises (best-effort; logging must not break rotation).
    """
    try:
        parts = [f"type={type(exc).__name__}"]
        sc = status_code if status_code is not None else getattr(exc, "status_code", None)
        if sc is not None:
            parts.append(f"status={sc}")
        if kind is not None:
            parts.append(f"classified={kind}")
        if applied is not None:
            parts.append(f"cooled={_fmt_duration(applied)}")
        for attr in ("retry_after", "retry_delay", "code"):
            v = getattr(exc, attr, None)
            if v is not None:
                parts.append(f"{attr}={v!r}")
        head = " | ".join(parts)
        # FULL — the whole point is to see everything, untruncated. v1.8.1.4:
        # untruncated, not unredacted. Agent Zero masks the secrets it knows,
        # but it knows a pool field as one comma-joined value; a single key in
        # an error (litellm puts Gemini's `?key=` URL in some) is not that
        # value and would reach the log, the bug report and the screenshot.
        body = _scrub_for_log(exc)
        return f"{head}\n      raw: {body}"
    except Exception:
        return f"type={type(exc).__name__ if exc is not None else 'error'} (raw detail unavailable)"


def _maybe_log_full_error(call_type, model_short, key, exc, kind=None, applied=None, status_code=None) -> None:
    """Print the raw error when `kame_log_full_errors` is on (v1.0.3).

    Gated PURELY on the toggle (independent of `kame_log_level`), so it is a true
    debug escape hatch — `silent` + full-errors yields errors-only. Best-effort.
    """
    if not _KAME_LOG_FULL_ERRORS:
        return
    try:
        PrintStyle.warning(
            f"[KAME] {call_type}|{model_short} {_key_display(key)} "
            f"\U0001f50d RAW: {_raw_error_detail(exc, kind, applied, status_code)}"
        )
    except Exception:
        pass


def _storm_tick(identity, kind) -> str:
    """Count one failure into the per-identity storm; decide what to log.

    Returns 'first' (a storm just began or resumed after a quiet gap — print the
    line verbatim), 'summary' (enough time elapsed — print one aggregate line),
    or 'suppress' (collapsed — print nothing). Lock-guarded and fast; the
    aggregate text is built by the caller OUTSIDE the lock, because the pool
    snapshot takes this same (non-reentrant) lock.
    """
    now = time.time()
    with _KAME_LOCK:
        st = _KAME_STORM.get(identity)
        if st is None or (now - st["last_err_at"]) > _KAME_STORM_GAP_S:
            _KAME_STORM[identity] = {
                "count": 1, "first_at": now, "last_err_at": now,
                "last_emit_at": now, "kinds": {kind: 1},
            }
            return "first"
        st["count"] += 1
        st["last_err_at"] = now
        st["kinds"][kind] = st["kinds"].get(kind, 0) + 1
        if (now - st["last_emit_at"]) >= _KAME_STORM_LOG_INTERVAL_S:
            st["last_emit_at"] = now
            return "summary"
        return "suppress"


def _storm_summary_line(identity, all_keys, call_type, model_short):
    """Build the throttled aggregate line for an ongoing storm (call OUTSIDE lock)."""
    now = time.time()
    with _KAME_LOCK:
        st = _KAME_STORM.get(identity)
        if not st:
            return None
        count = st["count"]
        span = now - st["first_at"]
        kinds = dict(st["kinds"])
    top = max(kinds, key=kinds.get) if kinds else "error"  # dominant error kind
    eta = _next_recovery_seconds(identity, all_keys)
    eta_s = _fmt_duration(eta) if eta is not None else "?"
    snap = _pool_snapshot(identity, all_keys)
    return (
        f"[KAME] {call_type}|{model_short} \U0001f300 {top} storm "
        f"×{count} in {_fmt_duration(span)} · {snap} · "
        f"earliest recovery ~{eta_s} · (collapsed — verbose or "
        f"kame_log_full_errors shows every line)"
    )


def _storm_end(identity):
    """Close any active storm for this identity (called on a success).

    Always pops the state (so it never leaks across modes). Returns
    (count, span_seconds) when the storm that just ended had at least
    _KAME_STORM_MIN_FOR_SUMMARY failures, so the caller can print a one-line
    recovery recap; otherwise None.
    """
    now = time.time()
    with _KAME_LOCK:
        st = _KAME_STORM.pop(identity, None)
    if st and st["count"] >= _KAME_STORM_MIN_FOR_SUMMARY:
        return st["count"], now - st["first_at"]
    return None


def _log_failure(call_type, model_short, key, exc, kind, applied, sc, identity, all_keys, label=""):
    """Single funnel for a per-rotation failure line (v1.0.3 storm-collapse).

    Always runs the raw-error dump (its own toggle). Then, for the human line:
      * silent  -> nothing.
      * verbose -> every line, verbatim (full diagnostics, no collapse).
      * normal + collapse OFF (or kame_log_full_errors ON) -> every line.
      * normal + collapse ON -> first failure of a storm verbatim, repeats
        collapsed into a throttled aggregate. `auth` is never collapsed (an
        invalid key is rare and worth seeing every time).
    v1.0.8: `denied` (403) is treated exactly like `auth` here — it is a
    PERMANENT, operator-actionable problem (suspended project / API not
    enabled), so it is never collapsed and is shown even at 'silent', matching
    the documented "silent still shows hard errors" promise.
    The rotation/cooldown decision already happened in the caller; this only
    decides what reaches the log.
    """
    _maybe_log_full_error(call_type, model_short, key, exc, kind, applied, sc)
    if not _lvl_normal() and kind != "denied":
        return
    line = (
        f"[KAME] {call_type}|{model_short} "
        f"{(_key_display_auth if kind == 'denied' else _key_display)(key)} "
        f"{_friendly_error_msg(kind, applied, sc, exc)}"
        f"{(' [' + label + ']') if label else ''}"
    )
    if (_lvl_verbose() or not _KAME_COLLAPSE_STORM_LOGS
            or _KAME_LOG_FULL_ERRORS or kind in ("auth", "denied")):
        PrintStyle.warning(line)
        return
    decision = _storm_tick(identity, kind)
    if decision == "first":
        PrintStyle.warning(line)
    elif decision == "summary":
        summary = _storm_summary_line(identity, all_keys, call_type, model_short)
        if summary:
            PrintStyle.warning(summary)
    # 'suppress' -> collapsed; print nothing


def _kame_pacing_and_latency(identity):
    """The two Hermes 1.8.2.3 selection terms for one pool (never raise)."""
    mono = time.monotonic()
    ready = lambda k: 0  # noqa: E731
    speed = lambda k: 0.0  # noqa: E731
    if _KP is not None:
        try:
            _KP.PACER.sync_identity_settings(identity)
            ready = lambda k: 0 if _KP.PACER.is_ready(identity, k, now=mono) else 1  # noqa: E731
        except Exception:
            pass
    if _KL is not None:
        try:
            speed = lambda k: _KL.LATENCY.get(identity, k, now=mono)  # noqa: E731
        except Exception:
            pass
    return ready, speed


def _kame_is_reserve(identity, key) -> bool:
    """Whether the ``key_reserve`` setting names this key. Never raises; False means 'not a reserve'."""
    if _KP is None or not _KAME_KEY_RESERVE:
        return False
    try:
        _KP.PACER.sync_identity_settings(identity)
        return bool(_KP.PACER.is_reserve(key))
    except Exception:
        return False


def _kame_race_ready(identity) -> bool:
    """1.8.4.0 round 2 (R1): could a race leg on ``identity`` go out on a key that is not a reserve?

    A leg that asks another model of the list, a widened leg and the start probe are backup
    requests, so E4 holds for them: a reserve key is never one. True when no key is reserved,
    when every key of the model is (the setting reads as not set), when KAME has not seen the
    pool yet, or when a key outside the reserve is ready now. Never raises; a failing question
    answers True, as before R1. Same rule as Hermes ``KameTransport._race_ready``."""
    try:
        if not _KAME_KEY_RESERVE:
            return True
        pool_id, keys = _kame_pool_of(identity)
        if not keys:
            return True
        ordinary = [k for k in keys if not _kame_is_reserve(pool_id, k)]
        if not ordinary or len(ordinary) == len(keys):
            return True
        now = time.time()
        with _KAME_LOCK:
            pool = _KAME_KEY_HEALTH.get(pool_id, {}).get("keys", {})
            return any(not (pool.get(k) or {}).get("retired_at")
                       and float((pool.get(k) or {}).get("sick_until") or 0) < now
                       for k in ordinary)
    except Exception:
        return True


def _kame_spend_first(identity, keys):
    """1.8.4.0 (E4): ``keys`` without the reserve keys, unless nothing else is left.

    Every key reserved leaves the list as it was, so the setting can never empty a pool.
    Inside the result every existing rule is untouched."""
    if not _KAME_KEY_RESERVE or len(keys) < 2:
        return keys
    ordinary = [k for k in keys if not _kame_is_reserve(identity, k)]
    return ordinary or keys


def _get_best_key(identity, all_keys):
    """RPM-aware predictive selection: picks the key with most remaining capacity.

    UNCHANGED from v1.0.0. When the call context is a compression call
    (Compress), keys that just transitioned out of sickness within the last
    _KAME_COMPRESS_FRESH_WINDOW_S seconds are de-prioritized - IFF at least one
    fully-rested healthy key remains.
    """
    global _KAME_KEY_HEALTH
    now = time.time()
    cutoff = now - 60  # 60-second sliding window
    is_compress_ctx = "Compress" in (_KAME_CALL_CONTEXT.get() or "")

    with _KAME_LOCK:
        state = _get_identity_state(identity, all_keys)
        pool = state["keys"]

        # 0. v1.6.0.1: RETIREMENT OUTRANKS READINESS, and that is the whole
        #    reason it is worth having.
        #
        #    The demotion in step 3 handles the easy case, where a working key
        #    is sitting there unused. The case it gets wrong is the one that
        #    actually happens: the working key is resting twenty seconds off a
        #    throttle, the refused key's own rest has lapsed, so the refused key
        #    is the only thing "ready" — and the call goes to a credential the
        #    provider has already told us is dead. That spends a request and
        #    hands back an error where waiting twenty seconds would have handed
        #    back an answer.
        #
        #    THE ESCAPE HATCH IS THE WHOLE SAFETY ARGUMENT. The rule applies
        #    only while some key is not retired. If every key in a pool has been
        #    refused, every key is offered again — the request goes out and the
        #    provider's own error comes back, exactly as it would with no plugin
        #    installed. Retiring can never take a pool to zero, so the worst
        #    case of a wrong verdict is no worse than not having the rule.
        candidates = [k for k in all_keys if not pool[k].get("retired_at")]
        if not candidates:
            candidates = list(all_keys)

        # 1. Clean expired request timestamps (>60s old) for all keys
        for k in all_keys:
            pool[k]["request_log"] = [t for t in pool[k]["request_log"] if t > cutoff]

        # 2. Filter healthy keys (not sick/quarantined)
        healthy = [k for k in candidates if pool[k]["sick_until"] < now]

        if not healthy:
            # Eternal fallback: pick the one recovering soonest
            best = min(candidates, key=lambda k: pool[k]["sick_until"])
            return best, "EXHAUSTED_RETRY"

        # 2b. Compression-aware filter (additive, never empties the pool).
        if is_compress_ctx and len(healthy) > 1:
            fresh = [
                k for k in healthy
                if (pool[k].get("last_sick_at") or 0) == 0
                   or (now - pool[k]["last_sick_at"]) > _KAME_COMPRESS_FRESH_WINDOW_S
            ]
            if fresh:
                healthy = fresh

        # 2c. 1.8.4.0 (E4): reserve keys only when no other key is healthy.
        healthy = _kame_spend_first(identity, healthy)

        # 3. RPM-aware selection: fewest recent requests = most remaining capacity
        #    Tie-break: least recently used (LRU) for even spreading
        #
        #    v1.6.0.1 adds the DEMOTION as the first term. A key whose most
        #    recent answer was a refusal is offered LAST among the ready ones —
        #    never removed, so a pool of nothing but refused keys still works,
        #    but never preferred either.
        #
        #    Without it the shorter refusal bench is worse than the hour it
        #    replaced: a key that answered 401 comes back with an empty request
        #    window and the oldest `last_used` in the pool, which is precisely
        #    what the two terms below reach for. The one key known not to work
        #    would be the first one tried, every twenty seconds. There is a test
        #    that fails when this term is removed.
        #
        #    Both counters reset on any success and on any failure of another
        #    kind, so "was refused" means "the last thing it did was refuse",
        #    not "was refused once, an hour ago".
        if _KAME_SPREAD_DISABLED:
            # v1.8.1.0: the first ready key in the order the user wrote them.
            # Health still decides WHICH keys are ready; only the choice among
            # them is given back.
            best_key = min(healthy, key=lambda k: _kame_asked_last(identity, k, now))   # 1.9.1.6: the first of them
        else:
            # v1.8.2.7 (Hermes 1.8.2.3): a key whose learned per-minute limit
            # is reached waits its turn behind one that is not, and between
            # equally free keys the one that answered faster lately goes first.
            # With nothing learned both terms are equal for every key and the
            # order is exactly 1.8.1.8's.
            _ready, _speed = _kame_pacing_and_latency(identity)
            best_key = min(healthy, key=lambda k: (
                1 if (pool[k].get("consecutive_refusals") or pool[k].get("consecutive_denials")) else 0,
                _ready(k),
                _kame_asked_last(identity, k, now),
                len(pool[k]["request_log"]),
                pool[k]["last_used"],
                _speed(k),
            ))

        # 4. Anti-dogpile: mark as used NOW so concurrent calls pick different keys
        pool[best_key]["last_used"] = now

        # 5. Anti-thundering-herd: count as pending NOW so concurrent threads
        #    see this key as "busier" and pick different keys instead
        pool[best_key]["request_log"].append(now)

        return best_key, "SUCCESS"


# --- v1.0.3: invalid / expired KEY markers (provider-agnostic) ---
# A bad key is "terminal for the KEY", NOT for the RUN: KAME must quarantine it
# and rotate to the next key, never abort the whole run. The catch: most
# providers DON'T use 401 for this. Google/Gemini packs an invalid or expired
# key into a 400 (status INVALID_ARGUMENT, reason API_KEY_INVALID, message
# "API key not valid. Please pass a valid API key." or "API key expired. Please
# renew the API key."). A status-code-only check (401) misses these, and
# _is_terminal_error would then treat the 400 as terminal and ABORT the run on a
# single bad key in the pool. These text markers route them to the auth path.
_INVALID_KEY_INDICATORS = (
    "api key not valid",
    "api key expired",
    "api_key_invalid",
    "api key not found",
    "invalid api key",
    "invalid_api_key",
    "please renew the api key",
    # --- v1.6.0.1 additions -------------------------------------------------
    "invalid authentication",
    "incorrect api key",
    "api key is no longer valid",
)

# `"unauthorized"` was in that tuple until v1.6.0.1 and is not any more.
#
# It is the HTTP reason phrase for 401, so it arrives on EVERY bare 401 — a
# proxy in front of the provider, a gateway, an OAuth token one second from
# refreshing. Reading it as "this key is not a key" quarantines a healthy
# credential over a refresh that was going to succeed. The Hermes port measured
# the cost before removing it there in its own 1.4.0: **twenty-one healthy keys
# quarantined for an hour each**, every one of them working again on the next
# call. A provider that has genuinely retired a key always says more than
# "Unauthorized", and each of those sentences is matched above or below.
#
# Removing the word does not make a 401 invisible: `_is_auth_error` still
# returns True on `status_code == 401`. What changes in v1.6.0.1 is what a BARE
# 401 costs — see `_classify_auth_kind` and the `auth` / `revoked` split.

# Two providers state the same fact with the words the other way round, and no
# substring in the tuple above can reach them:
#
#     Anthropic  "API key is invalid."
#     DeepSeek   "Your api key: ****0000 is invalid"
#
# Every entry above reads "invalid key"; neither of those says that, so a
# genuinely dead key on either provider used to be handed back as an ordinary
# failure and rotated forever. The gap is bounded rather than open — the key
# and the verdict must sit in the SAME clause, so a sentence that merely
# mentions a key somewhere and the word "invalid" somewhere else does not
# qualify. Twenty-four characters of slack because the widest real one is
# twelve (DeepSeek's redacted `: ****0000 `), and every character past the
# evidence is a sentence about something else this pattern can reach into.
_INVALID_KEY_PATTERNS = (
    re.compile(
        r"(?:api[\s_-]*)?key\b[^.\n]{0,24}?\b(?:is|was)\s+"
        r"(?:no[\s_-]*longer[\s_-]*valid|not[\s_-]*valid|invalid|revoked|expired)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:api[\s_-]*)?key[\s_-]*(?:has[\s_-]*been[\s_-]*)?"
        r"(?:expired|revoked|deleted|disabled)",
        re.IGNORECASE,
    ),
)


def _no_clock_fixes(exc) -> bool:
    """v1.8.1.2: a billing refusal no wait fixes (evidence only, never a name).

    `usage_not_included` (the plan does not include the service) or
    `FAILED_PRECONDITION` (the free tier is not offered where the account is).
    """
    parts = [str(exc)]
    for attribute in ("body", "message", "response"):
        try:
            value = getattr(exc, attribute, None)
        except Exception:
            value = None
        if value is not None:
            try:
                parts.append(json.dumps(value, default=str) if isinstance(value, (dict, list)) else str(value))
            except Exception:
                pass
    text = " ".join(parts).lower()
    return "usage_not_included" in text or "failed_precondition" in text


def _is_auth_error(exc: Exception) -> bool:
    """Check if this is an authentication / invalid-key error (THIS key is bad).

    Covers a real 401 PLUS the provider variants that do NOT use 401 — notably
    Google/Gemini, which returns a 400 (reason API_KEY_INVALID, message "API key
    not valid" / "API key expired. Please renew the API key.") for a bad or
    expired key. Such a call must be handled as auth (quarantine the key + rotate
    to the next), NOT as a terminal 400 that aborts the run. (v1.0.3)

    v1.6.0.1: this answers "is this about the credential at all". It no longer
    answers "is the credential dead" — `_classify_auth_kind` does that, and the
    two questions have different answers for a bare 401.

    v1.8.1.0: a field the provider filled in settles it first — a key it named
    dead (`API_KEY_INVALID`, `authentication_error`, "Account suspended") is a
    credential problem whatever the status, and an empty balance, a denied
    model, a throttle or an aggregator's relayed failure is not one even on a
    401.
    """
    judgment = _kame_judgment(exc)
    if judgment is not None:
        if judgment.family == "auth_dead":
            return True
        if judgment.family in ("billing", "denial", "throttle", "upstream"):
            return False
    if _evidence_status(exc) == 401:
        return True
    err_msg = _evidence_text(exc)
    if any(ind in err_msg for ind in _INVALID_KEY_INDICATORS):
        return True
    return any(pat.search(err_msg) for pat in _INVALID_KEY_PATTERNS)


def _is_revoked_key(exc: Exception) -> bool:
    """True only when the provider USED THE WORDS: this is not a key.

    The distinction this function exists for is the whole of v1.6.0.1's auth
    story. A bare 401 is ambiguous — it is what a proxy, a gateway and an
    expiring OAuth token all produce. A sentence naming the key as invalid,
    expired or revoked is not ambiguous, and it is the only evidence strong
    enough to take a credential out of rotation on the first refusal.

    Deliberately does NOT look at the status code. A 401 with no explanation is
    exactly the case this must not fire on.
    """
    judgment = _kame_judgment(exc)
    if judgment is not None:
        return judgment.family == "auth_dead"
    err_msg = _evidence_text(exc)
    if any(ind in err_msg for ind in _INVALID_KEY_INDICATORS):
        return True
    return any(pat.search(err_msg) for pat in _INVALID_KEY_PATTERNS)


def _kame_judged_terminal(exc):
    """Whether the refusal's own fields say the request is at fault; ``None`` when they do not say whose fault it is.
    1.9.1.6: an aggregator relays the failure of the model's host, and only these of them are about the request (one was
    asked for ever)."""
    judgment = _kame_judgment(exc)
    if judgment is None or judgment.family not in ("billing", "denial", "auth_dead", "throttle", "upstream"):
        return None
    return judgment.family == "upstream" and _evidence_status(exc) in (400, 404, 413, 422)


def _is_terminal_error(exc: Exception) -> bool:
    """Classify errors as terminal (don't retry) or transient (rotate key)."""
    # v1.8.1.0: a verdict about the KEY or its account is never terminal for
    # the run, whatever status it arrived on — Google's FAILED_PRECONDITION
    # "enable billing" and Anthropic's spend limit both come as a 400 — and a
    # field naming the REQUEST as the problem (`context_length_exceeded`,
    # `model_not_found`, `invalid_prompt`) is terminal whatever status it has.
    # v1.8.2.7: the provider quirks speak first - a request fault dressed as
    # something else is raised; a refused model, a billing word, a busy server
    # or a per-minute counter is never terminal.
    if _kame_closed_door(exc):
        # Maintenance, no instance, no provider for the model, a local model
        # not loaded: every key meets the same closed door. Not terminal here:
        # the carousel sends the call to KAME's fallback list, or rests the
        # whole pool for the door (Agent Zero would end the task on a raise).
        return False
    _q = _kame_quirk(exc, "auth" if _is_auth_error(exc) else "other")
    if _q == "request_fault":
        return True
    if "blockreason" in _evidence_text(exc).replace("_", ""):
        return True  # Gemini `promptFeedback.blockReason`: the prompt was refused
    # 1.8.4.0 (E7): the phrases above name a request no key can answer. Read BEFORE the provider
    # quirks and the auth reading below: a 403 carrying one is the request's fault, not the key's.
    if any(ind in _evidence_text(exc) for ind in _CONTENT_BLOCK_INDICATORS):
        return True
    if _q in ("denied", "billing", "per_minute", "server", "auth"):
        return False
    if _evidence_status(exc) == 416:
        return True  # range not satisfiable: the request, never the key
    if _KE is not None:
        try:
            if _KE.catalog_terminal(exc):
                return True
        except Exception:
            pass
    judged = _kame_judged_terminal(exc)
    if judged is not None:
        return judged
    err_msg = _evidence_text(exc)
    # Rate-limit indicators always mean "try another key", never terminal
    _st = getattr(exc, "status_code", None)
    if _names_a_throttle(err_msg, strict=_st in _REQUEST_FAULT_STATUSES):
        return False
    # v1.0.3: an invalid/expired KEY is terminal for the key, not the run. Gemini
    # packs it into a 400; without this check the 400 branch below would abort the
    # whole run on one bad key instead of quarantining it and rotating. Let it
    # fall through to the auth path. (Checked BEFORE the 400 -> terminal rule.)
    if _is_auth_error(exc):
        return False
    status_code = getattr(exc, "status_code", None)
    if isinstance(status_code, int):
        # 401 = invalid/expired key - not terminal, rotate to next
        if status_code == 401:
            return False
        # v1.8.1.0: the Hermes port's set. 410 is a retired model ("has
        # reached its end of life") and 413 a request too large — no key on
        # earth answers either, so rotating only walks the pool.
        if status_code in (400, 404, 405, 410, 413, 415, 422, 451, 501):
            return True
    # v1.8.1.4: phrases that describe the PROMPT or the RESPONSE being filtered,
    # nothing broader. "response blocked by safety filter" with no status used
    # to be rotated across every key and rested each one 20s; Hermes hands it
    # back at once. Hermes' wider words ("blocked by", "safety", "content
    # policy") are safe there only because a 403 is read as auth before them;
    # here a bare 403 is not, and "API key blocked by admin" or "key suspended
    # for violating our content policy" would have ended a turn that the next
    # key could answer. Both are tested to keep rotating.
    if any(ind in err_msg for ind in _CONTENT_BLOCK_INDICATORS):
        return True
    return False


#: A moderation refusal of the request itself. Mirrors Hermes'
#: `REQUEST_CONTENT_BLOCK_INDICATORS` (1.8.1.4), same phrases in the same order.
#:
#: 1.8.4.0 (E7). After the first entry, the host's own list verbatim (Hermes v0.23.0
#: `_CONTENT_POLICY_BLOCKED_PATTERNS`): a 403 carrying any of them used to be read as a refused key
#: and walked every key. Each phrase is one provider's exact wording, never a generic word. The last
#: entry is a 429 no key can answer (a shorter request can): the host compresses for it only if the
#: error reaches it. `content_policy` is Agent Zero's older, wider spelling of the Hermes entry
#: `content_policy_violation`; it is kept so nothing that stopped before stops later.
#: `tools/host_assumptions.py` fails when the host's list holds a phrase this list does not.
_CONTENT_BLOCK_INDICATORS = (
    "content_policy",
    "content_policy_violation",
    "content filter",
    "content_filter",
    "safety filter",
    "flagged for possible cybersecurity risk",
    "trusted access for cyber",
    "violates our usage policies",
    "violates openai's usage policies",
    "your request was flagged by",
    "prompt was flagged by our safety",
    "responses cannot be generated due to safety",
    "responsibleaipolicyviolation",
    "new_sensitive",
    "content exists risk",
    "data may contain inappropriate content",
    "data_inspection_failed",
    "extra usage is required for long context",
)


def _get_all_api_keys(model_instance) -> list:
    """Extract ALL comma-separated API keys for this model's provider."""
    try:
        if not model_instance.a0_model_conf:
            return []
        provider = model_instance.a0_model_conf.provider
        if not provider:
            return []
    except Exception:
        return []
    return _kame_provider_keys(provider)


def _kame_provider_keys(provider) -> list:
    """The keys in Agent Zero's key field for one provider (1.8.3.0: the lookup `_get_all_api_keys`
    makes at call time, by provider, so the page can count them before any call)."""
    try:
        from helpers import dotenv as _dotenv
        provider = str(provider or "")
        if not provider:
            return []
        raw_key = (
            _dotenv.get_dotenv_value(f"API_KEY_{provider.upper()}")
            or _dotenv.get_dotenv_value(f"{provider.upper()}_API_KEY")
            or _dotenv.get_dotenv_value(f"{provider.upper()}_API_TOKEN")
            or ""
        )
        if "," in raw_key:
            return [k.strip() for k in raw_key.split(",") if k.strip()]
        elif raw_key and raw_key != "None":
            return [raw_key]
        return []
    except Exception:
        return []


# --- v1.0.2: honor user intervention / "nudge" during retries & cooling ---

async def _kame_honor_intervention():
    """Let A0's InterventionException surface during retries / cooling (v1.0.2).

    When the user sends a message or presses "nudge" while KAME is rotating or
    sleeping on a cold pool, there is no active stream to carry A0's
    handle_intervention() check — so the message was slept through. We call it
    here against the agent stashed at monologue start, so the carousel yields
    immediately. ONLY A0 control-flow exceptions propagate; any other error from
    the check is swallowed so it can never break rotation. No-op when there is
    no agent handle or A0 lacks the method (e.g. a standalone test harness).
    """
    if not _KAME_PASSTHROUGH_EXC:
        return
    try:
        agent = _KAME_CURRENT_AGENT.get()
    except Exception:
        agent = None
    if agent is None:
        return

    # v1.0.5: honor chat PAUSE. When the user pauses the chat, A0 sets
    # context.paused = True. KAME's carousel kept running through the pause
    # because it was mid-call inside the eternal sleep loop (log6: ran 10h
    # overnight through a pause). We wait here — in short async slices so we
    # stay cooperative — until the chat is unpaused, then resume normally.
    # This never aborts the carousel or changes cooldowns; it just holds.
    try:
        ctx = getattr(agent, "context", None)
        if ctx is not None and getattr(ctx, "paused", False):
            while getattr(ctx, "paused", False):
                await asyncio.sleep(0.5)
    except Exception:
        pass

    handler = getattr(agent, "handle_intervention", None)
    if handler is None:
        return
    try:
        await handler()
    except _KAME_PASSTHROUGH_EXC:
        raise
    except Exception:
        return


# --- v1.0.9: entry-point discovery + delegation --------------------------------
#
# THE CHANGE THAT MAKES 1.0.9 WORTH SHIPPING.
#
# Up to 1.0.8 KAME re-implemented the whole model call: it built the litellm
# request itself, iterated the raw stream, parsed every chunk with the installed
# A0's parser, and re-assembled the result. That is a COPY of A0's own code living
# inside the plugin, so every A0 release that touched request building, streaming,
# chunk parsing or result assembly could break KAME — and did, repeatedly (1.0.4
# was an emergency fix for exactly that, twice).
#
# 1.0.9 stops copying. KAME now only decides WHICH KEY to use and then calls A0's
# OWN ``unified_call`` / ``unified_turn`` with that key injected. Request building,
# streaming, parsing, the early-stop contract, prompt caching and result assembly
# are A0's job again — whatever A0 does, KAME inherits.
#
# Verified against A0 v1.14, v1.20 and v2.8: all of them
#   * merge the caller's kwargs OVER ``self.kwargs`` when building the litellm call
#     (v1.x: ``{**self.kwargs, **kwargs}``; v2.8: ``_merge_litellm_call_kwargs``),
#     so passing ``api_key=<chosen>`` reliably overrides the key baked in at model
#     construction, and
#   * read a retry budget out of the same kwargs, so KAME can switch A0's internal
#     retry OFF and keep rotation instantaneous (this was the ONLY reason 1.0.4 had
#     to bypass A0's transport — A0's own retry, not the transport itself).
#
# Symbols this removes from KAME's compatibility surface entirely:
#   models._parse_chunk · models.ChatGenerationResult ·
#   helpers.litellm_transport.ChatCompletionsTransport.parse ·
#   helpers.llm_result.LLMResult.from_chat · litellm.acompletion · the whole
#   chunk-mode detection.

# Matches whatever A0 calls its "how many times do I retry internally" knobs, so a
# rename upstream (a0_retry_attempts -> a0_retry_count, ...) does not silently cost
# KAME its fast failover. Falls back to no knob at all, which is still CORRECT —
# just as slow as native A0.
_KAME_RETRY_KNOB_RE = re.compile(r"""pop\(\s*["'](a0_[a-z0-9_]*retry[a-z0-9_]*)["']""")

_KAME_RETRY_KNOBS_CACHE: dict = {}


def _kame_retry_knobs(fn) -> dict:
    """The kwargs that switch A0's OWN retry loop off, for this A0 build (cached).

    KAME rotates to a different key the instant a call fails, so A0 retrying the
    SAME key first would just add dead latency (2 attempts x 1.5s by default). We
    read the knob names straight out of A0's source instead of hardcoding them.
    Anything unexpected -> ``{}``, i.e. leave A0's retry alone.
    """
    cache_key = getattr(fn, "__qualname__", repr(fn))
    if cache_key in _KAME_RETRY_KNOBS_CACHE:
        return _KAME_RETRY_KNOBS_CACHE[cache_key]
    knobs: dict = {}
    try:
        import inspect as _inspect
        src = _inspect.getsource(_inspect.unwrap(fn))
        for name in _KAME_RETRY_KNOB_RE.findall(src):
            # attempts/count -> 0 ; delay/seconds -> 0.0
            knobs[name] = 0.0 if ("delay" in name or "second" in name) else 0
    except Exception:
        knobs = {}
    _KAME_RETRY_KNOBS_CACHE[cache_key] = knobs
    return knobs


def _kame_find_entry_points(cls) -> list:
    """Find A0's model entry points BY SHAPE, not by name (v1.0.9).

    KAME used to hardcode ``unified_call`` / ``unified_turn``. If A0 ever renames
    them, a name-based patch silently stops engaging: KAME prints ACTIVE and never
    rotates again. So we look for what the methods ARE instead — a coroutine on the
    chat wrapper that takes A0's model-call parameters:

        (messages, response_callback, reasoning_callback, tokens_callback, ...)

    Returns the attribute names, in declaration order. Empty list means "shape
    detection found nothing" and the caller falls back to the legacy names.

    The scan walks the whole MRO, not just ``vars(cls)``. A rename alone is caught
    either way, but a rename PLUS a move into a base class would otherwise slip
    past shape detection and drop KAME to layer 3 — the exact scenario this
    function exists to survive. Patching still happens on ``cls`` itself, which
    correctly shadows the inherited method.
    """
    found = []
    try:
        import inspect as _inspect
        seen = set()
        for klass in getattr(cls, "__mro__", (cls,)):
            if klass is object:
                continue
            for name, attr in list(vars(klass).items()):
                if name.startswith("_") or name in seen:
                    continue
                target = _inspect.unwrap(attr) if callable(attr) else None
                if target is None or not _inspect.iscoroutinefunction(target):
                    continue
                try:
                    params = _inspect.signature(target).parameters
                except Exception:
                    continue
                # The distinguishing shape of an A0 model entry point.
                if (
                    "messages" in params
                    and "response_callback" in params
                    and "reasoning_callback" in params
                    and "tokens_callback" in params
                ):
                    seen.add(name)
                    found.append(name)
    except Exception:
        return []
    return found


def _kame_result_is_empty(res) -> bool:
    """True when A0's answer carries no content at all (tuple OR result object).

    ``unified_call`` returns ``(response, reasoning)``; ``unified_turn`` returns an
    LLMResult with ``.response`` / ``.reasoning``. KAME reads both WITHOUT importing
    either type, so neither is part of its compatibility surface any more.
    """
    try:
        if isinstance(res, tuple):
            response = res[0] if len(res) > 0 else ""
            reasoning = res[1] if len(res) > 1 else ""
        else:
            response = getattr(res, "response", "")
            reasoning = getattr(res, "reasoning", "")
        return not (str(response or "").strip() or str(reasoning or "").strip())
    except Exception:
        return False


# --- 1.8.4.0 (E1): prompt caching, by evidence ------------------------------------------------
#
# Free-tier Gemini keys have no cached-content storage and answer the host's cache request with a
# 429 that says so. That one refusal used to switch the cache off for every provider. Now the host's
# request is honoured, and a model that refuses it is remembered (30 days) and sent without it. The
# rule reads the refusal's text, never a provider's name.

_KAME_NO_CACHE = None            # {identity: epoch}, read once at first use
_KAME_NO_CACHE_LOCK = threading.Lock()


def _kame_cache_forget(keep_file=False) -> None:
    """Drop the in-memory set (tests); the file goes too unless ``keep_file``."""
    global _KAME_NO_CACHE
    with _KAME_NO_CACHE_LOCK:
        _KAME_NO_CACHE = None
    if not keep_file and _KJ is not None:
        try:
            _KJ.cache_refusals_save({})
        except Exception:
            pass


def _kame_cache_set() -> dict:
    global _KAME_NO_CACHE
    if _KAME_NO_CACHE is None:
        # 1.9.0.6 (0019 A1): the file is read with the lock released; the first table to be set wins.
        try:
            loaded = dict(_KJ.cache_refusals_load()) if _KJ is not None else {}
        except Exception:
            loaded = {}
        with _KAME_NO_CACHE_LOCK:
            if _KAME_NO_CACHE is None:
                _KAME_NO_CACHE = loaded
    with _KAME_NO_CACHE_LOCK:
        return _KAME_NO_CACHE


def _kame_cache_remembered(identity) -> bool:
    try:
        at = _kame_cache_set().get(str(identity))
        return at is not None and 0 <= time.time() - float(at) < 30 * 86400.0
    except Exception:
        return False


def _kame_cache_remember(identity) -> None:
    try:
        table = _kame_cache_set()
        with _KAME_NO_CACHE_LOCK:
            table[str(identity)] = time.time()
            snapshot = dict(table)
        if _KJ is not None:
            _KJ.cache_refusals_save(snapshot)
    except Exception:
        pass


#: 1.9.0.7 (A1): the markers of a cache refusal, in the classifier's text with spaces and underscores removed. Google's
#: cached content and Anthropic's ``cache_control``, and Google's "Explicit caching is not supported for models/..."
#: (the owner's gemini-4-hydrogen, 2026-11-27/28: 15 of 15 replies ended on it while it was not recognised).
_KAME_CACHE_REFUSAL_MARKERS = ("cachedcontent", "cachecontrol", "explicitcaching", "cachingisnotsupported")


def _kame_is_cache_refusal(exc) -> bool:
    """A 4xx whose text names the provider's cache (Google's cached content and explicit caching, Anthropic's
    ``cache_control``). Reads the same text the classifier reads (lower case). Never raises."""
    try:
        status = _evidence_status(exc)
        if not (isinstance(status, int) and 400 <= status <= 499):
            return False
        text = _evidence_text(exc).replace(" ", "").replace("_", "")
        return any(marker in text for marker in _KAME_CACHE_REFUSAL_MARKERS)
    except Exception:
        return False


def _kame_caching_wanted(ctx) -> bool:
    """Whether this attempt may ask the host for explicit prompt caching."""
    return (bool(ctx.get("explicit_caching")) and _KAME_PROMPT_CACHING == "auto"
            and not _kame_cache_remembered(ctx.get("identity")))


_KAME_KNOCK_S = 3.0


async def _kame_knock(owner, identity) -> None:
    """1.9.1.8: before a request to the user's own server, whether it takes a connection at all. Switched off, litellm's
    client asked it again and again (13 s for Ollama and 8 s for LM Studio, 2026-12-29), and a machine that is off never
    says no. Raises the same ConnectionError a closed door gives; a server that takes the connection has all its time."""
    if identity not in _KAME_LOCAL_SEEN:
        return
    from urllib.parse import urlsplit
    from urllib.request import getproxies
    base = getattr(getattr(owner, "a0_model_conf", None), "api_base", "") or (getattr(owner, "kwargs", None) or {}).get("api_base")
    try:
        url = urlsplit(str(base or ""))
        host, port = url.hostname, url.port or (443 if url.scheme == "https" else 80)
    except ValueError:
        return
    if not host or getproxies():
        return
    try:
        _reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), _KAME_KNOCK_S)
        writer.close()
    except (OSError, asyncio.TimeoutError) as exc:
        raise ConnectionError(f"connection refused: the local server at {host}:{port} is not answering") from exc


async def _kame_attempt_delegated(self, key, ctx):
    """ONE attempt on ONE key — executed by A0's own model method (v1.0.9).

    Two details that are NOT cosmetic:

    * ``messages`` is passed as a FRESH COPY every attempt. A0's ``unified_call``
      does ``messages.insert(0, SystemMessage(...))`` / ``messages.append(...)`` —
      it MUTATES the list it is handed. Re-using one list across carousel attempts
      would duplicate the system prompt and the user message once per rotation.
      For the same reason ``system_message`` / ``user_message`` are passed empty:
      KAME has already merged them into the list.
    * ``explicit_caching`` is what the caller asked for, when the ``prompt_caching`` setting is
      ``auto`` and the model has not refused the cache before (1.8.4.0). Free-tier Gemini/Vertex
      keys have ZERO cached-content storage and answer the cache request with a 4xx that names it:
      that call is repeated once, on the same key, without the cache, nothing is marked, and the
      model is remembered so the next call does not ask. A refusal after text reached the screen is
      not repeated here; it goes to the carousel as any other.
    """
    call_kwargs = dict(ctx["kwargs"])
    if key != _KAME_OWN_KEY:
        call_kwargs["api_key"] = key      # 1.9.0.7: the own-key entry of a list model keeps Agent Zero's own key
    call_kwargs.update(ctx["retry_knobs"])
    await _kame_knock(self, ctx.get("identity"))

    async def call(cache):
        return await ctx["orig"](
            self,
            system_message="",
            user_message="",
            messages=list(ctx.get("attempt_messages") or ctx["messages"]),
            response_callback=ctx["response_callback"],
            reasoning_callback=ctx["reasoning_callback"],
            tokens_callback=ctx["tokens_callback"],
            rate_limiter_callback=ctx["rate_limiter_callback"],
            explicit_caching=cache,
            **call_kwargs,
        )

    if not _kame_caching_wanted(ctx):
        return await call(False)
    try:
        return await call(True)
    except Exception as exc:
        progress = ctx.get("progress") or {}
        # 1.9.0.7 (A1, plan 7.10): thoughts on the page are not an answer - only visible text keeps the call from being
        # sent again here (the carousel's stitch owns that case)
        if progress.get("any") or not _kame_is_cache_refusal(exc):
            raise
        # 1.8.4.1 (K4): the model is remembered (30 days) only once the cache is proven to have been
        # the reason: the call without it returned, or failed for something that is not a cache
        # refusal. When the second call is refused for the cache too, switching it off changed
        # nothing, so nothing is remembered and no event is written; that refusal goes on to the
        # carousel as any other. A leg cancelled during the second call (another leg of the race
        # answered first) is not a cache refusal either: the first refusal named the cache, and
        # forgetting it would pay one refused request on every later reply the other leg wins.
        def proven():
            _kame_cache_remember(ctx.get("identity"))
            _kame_event("cache_off", ctx.get("identity", ""),
                        reason=f"Prompt cache refused by {_kame_model_label(ctx.get('identity'))}: "
                               "sent again without it, and not asked for 30 days.")

        try:
            result = await call(False)
        except BaseException as again:
            if not _kame_is_cache_refusal(again):
                proven()
            raise
        proven()
        return result


# --- THE COMMANDER ---


class _KameSleepState:
    """Carries the cross-iteration sleep/cascade bookkeeping for one carousel run
    (so the ETA-driven sleep can be shared between the unified_call and the V2.1
    unified_turn carousels without duplicating the logic)."""
    __slots__ = ("sleep_count", "cooldown_overhead_s", "long_cool_logged",
                 "last_sleep_log_at", "last_long_heartbeat_at",
                 # v1.2.0 - when the wait began (the age of a wait is shown on the page only)
                 "cold_since",
                 # 1.8.2.9 - the call this run belongs to, and whether it has written the
                 # status line (so every way out of the carousel knows to give it back)
                 "ctx", "line_on",
                 # 1.8.3.1 - a wait was shown and has not been told as "back after ..." yet
                 "waited",
                 # 1.9.0.5 (E1) - re-tests sent in this wait, and when the next is due
                 "retest_n", "retest_due_at", "wake_at")

    def __init__(self):
        self.sleep_count = 0
        self.cooldown_overhead_s = 0.0
        self.long_cool_logged = False
        self.last_sleep_log_at = 0.0
        self.last_long_heartbeat_at = 0.0
        self.cold_since = 0.0
        self.ctx = None
        self.line_on = False
        self.waited = False
        self.retest_n = 0
        self.retest_due_at = 0.0
        self.wake_at = None


def _kame_pool_counts(identity: str, all_keys: list):
    """(healthy, total) for one pool, right now. Counts only — never a key."""
    now = time.time()
    with _KAME_LOCK:
        state = _KAME_KEY_HEALTH.get(identity, {}).get("keys", {})
        total = len(all_keys)
        healthy = sum(
            1 for k in all_keys
            if float((state.get(k) or {}).get("sick_until") or 0) < now
        )
    return healthy, total


# --- 1.8.2.9 (E10): the wait lives on the status line --------------------------------------
#
# Agent Zero shows "A0: Calling LLM..." as the heading of the log item it makes for every
# chat call (`before_main_llm_call/_10_log_for_stream.py`, kept in
# `loop_data.params_temporary["log_item_generating"]`). KAME writes what it waits for into
# that heading and gives Agent Zero's own words back when the wait ends; Agent Zero's stream
# handlers overwrite it the moment text arrives. One time (time LEFT) and one count (physical
# keys, from the same view the chip and the page read). No toast, no extra chat row.

def _kame_frame_agent():
    """The Agent whose chat call is running: ``self`` of the nearest ``call_chat_model`` /
    ``call_chat_model_turn`` frame (a subordinate agent is its own ``A1``, ``A2``...), else the
    agent stashed at monologue start. ``None`` outside a chat (a CLI run, a test). Never raises."""
    try:
        frame = sys._getframe(1)
        depth = 0
        while frame is not None and depth < 80:
            if frame.f_code.co_name in _KAME_CHAT_FRAMES:
                agent = frame.f_locals.get("self")
                if agent is not None and hasattr(agent, "context"):
                    return agent
            frame = frame.f_back
            depth += 1
    except Exception:
        pass
    try:
        return _KAME_CURRENT_AGENT.get()
    except Exception:
        return None


def _kame_fmt_left(seconds, now=None) -> str:
    """The ONE formatter of a time LEFT: ``45 s``, ``12 min``, ``1 h 05 min``, and past three
    hours the clock time it ends (``back at 15:40``) - never decimals of hours."""
    try:
        s = max(0.0, float(seconds))
    except (TypeError, ValueError):
        return "a while"
    if s < 59.5:
        return f"{max(1, int(round(s)))} s"
    if s < 3570:
        return f"{int(round(s / 60.0))} min"
    if s < 3 * 3600:
        hours, minutes = divmod(int(round(s / 60.0)), 60)
        return f"{hours} h {minutes:02d} min"
    now = time.time() if now is None else now
    return "back at " + time.strftime("%H:%M", time.localtime(now + s))


def _kame_totals_phrase(totals) -> str:
    """``1 of 3 keys ready``: the one count every surface says, over physical keys."""
    totals = totals or {}
    return f"{int(totals.get('ready') or 0)} of {int(totals.get('keys') or 0)} keys ready"


def _kame_flight_wait(ctx, since, eta) -> None:
    """What the chip and the page read about a wait: since when, and when it may end."""
    try:
        fl = ctx.get("flight") if isinstance(ctx, dict) else None
        if isinstance(fl, dict):
            fl["waiting"] = True
            fl["waiting_since"] = since
            fl["eta_until"] = (time.time() + float(eta)) if eta is not None else None
    except Exception:
        pass


# --- 1.8.3.1 (D2): one live line, the same words as the Hermes composer line -------------------------
#
# Seven states with icons, in the words of tests/fixtures/live_words_1831.json (byte-identical in the
# Hermes port; both suites run every row through their own function): asking, trying another key, a
# backup key racing, a ladder model answering instead, every key resting (with the time to the next
# one), the answer being continued, and the model being back after a wait. The heading of the chat's
# "Calling LLM..." item becomes "{agent}: {line}".

def _kame_live_duration(seconds) -> str:
    """``45s`` / ``2m 10s`` / ``1h 02m`` - the page's own duration format (``durationWords``)."""
    try:
        total = max(0, int(float(seconds or 0) + 0.5))
    except (TypeError, ValueError):
        total = 0
    if total < 60:
        return f"{total}s"
    minutes = total // 60
    if minutes < 60:
        return f"{minutes}m {total % 60:02d}s"
    return f"{minutes // 60}h {minutes % 60:02d}m"


def _kame_first(activity, *names):
    """The first of ``names`` the activity carries with a value (the shared table's generic names first,
    the other port's own second)."""
    for name in names:
        if activity.get(name) is not None:
            return activity[name]
    return None


def _kame_live_line(activity, now=None) -> str:
    """The one live sentence for an activity; ``""`` when there is nothing to say. Twin of the Hermes
    port's ``state.live_line`` and of its page's ``liveLineText``. ``{model}`` / ``{other}`` are names
    as the user wrote them, without the provider (``_kame_live_name``).

    1.9.0.6 (0019 A5, parity with Hermes 0037 C21): every in-flight state ends with the reply's running time,
    `` · 23s`` / `` · 2m 05s`` (``elapsed_s`` when the activity carries it, else ``now - started_at``; nothing
    when neither is known), and ``ended`` is ``✕ no answer - <reason>`` with no time."""
    if not isinstance(activity, dict):
        return ""
    kind = str(activity.get("phase") or activity.get("kind") or "")
    if kind == "ended":
        reason = str(activity.get("reason") or "").strip()
        return f"✕ no answer - {reason}" if reason else "✕ no answer"
    text = _kame_live_words(activity, kind)
    if not text:
        return ""
    elapsed = activity.get("elapsed_s")
    if elapsed is None and now is not None and activity.get("started_at") is not None:
        try:
            elapsed = max(0.0, float(now) - float(activity["started_at"]))
        except (TypeError, ValueError):
            elapsed = None
    return text if elapsed is None else f"{text} · {_kame_live_duration(elapsed)}"


def _kame_live_words(activity, kind) -> str:
    """The words of one in-flight state, without the running time."""
    model = str(activity.get("model") or "")
    ready = _kame_first(activity, "ready", "healthy")
    keys = activity.get("keys")
    count = f"{'?' if ready is None else ready} of {'?' if keys is None else keys} keys ready"
    if kind == "calling":
        try:
            resting = int(activity.get("attempt") or 1) > 1 or (
                ready is not None and keys is not None and int(ready) < int(keys))
        except (TypeError, ValueError):
            resting = False
        if resting and activity.get("no_time_s") is not None:
            # v1.9.0.2 (Hermes H4): every key refused with no time, for a while - said, nothing invented
            return (f"↻ {model}: every key refused for {_kame_live_duration(activity['no_time_s'])} - "
                    f"the provider gave no time · {count}")
        return f"↻ {model}: trying another key · {count}" if resting else f"⏳ Asking {model} · {count}"
    if kind == "silent":
        # 1.9.0.3 (C2): the reply has had no first word on any leg; the seconds count from the reply's first attempt
        try:
            seconds = max(0, int(float(activity.get("seconds") or 0)))
        except (TypeError, ValueError):
            seconds = 0
        extras = "".join(f"; {extra}" for extra in (activity.get("extras") or []))
        return f"⏳ Waiting on {model} · {count}, no first word yet ({seconds}s){extras}"
    if kind == "racing":
        return f"⚡ {model} is slow to start - a backup key is asking too"
    if kind == "standin":
        return f"↪ {model} can't answer now - {activity.get('other') or ''} is answering instead"
    if kind == "waiting":
        eta = activity.get("eta_s")
        back = activity.get("back") or ""      # v1.9.0.2 (Hermes H4): the provider's own time, when later
        if eta is None:
            return f"⏳ Every key of {model} is resting - waiting for one to come back{back}"
        return f"⏳ Every key of {model} is resting · next key in {_kame_live_duration(eta)}{back}"
    if kind == "retesting":
        # 1.9.0.5 (C): every key rests and the pending request is asked once more on one of them
        tail = str(activity.get("tail") or "")
        who = f"key {tail}" if tail else "one key"
        return f"↻ {model}: every key resting - asking {who} again (re-test {activity.get('n') or 1})"
    if kind == "stitching":
        done, limit = _kame_first(activity, "n", "resume"), _kame_first(activity, "max", "budget")
        tail = f" ({done} of {limit})" if done is not None and limit is not None else ""
        return f"↻ The answer was cut off - continuing it on another key{tail}"
    if kind == "recovered":
        return f"↻ {model} is back after {_kame_live_duration(_kame_first(activity, 'duration_s', 'waited_s'))}"
    return ""


#: LiteLLM's route for a provider whose route is not its name (Agent Zero `google` = LiteLLM `gemini`). 1.9.0.8
#: (issue #1): every chat route of Agent Zero v2.16's `conf/model_providers.yaml` (`litellm_provider`); a local
#: vLLM model read "hosted_vllm/qwen3.8-flash-next" after its first reply and "qwen3.8-flash-next" before. Twin:
#: `ROUTE_ALIASES` in webui/kame-view.js. Display only: matching never reads this map.
_KAME_ROUTE_ALIASES = {"google": "gemini", "vllm": "hosted_vllm", "llama_cpp": "hosted_vllm", "omlx": "hosted_vllm",
                       "other": "openai", "a0_venice": "openai", "ollama_cloud": "openai", "venice": "veniceai",
                       "zai_coding": "zai"}


def _kame_live_name(identity) -> str:
    """A model's name as the user wrote it, without the provider: ``google:gemini/gemini-3.8-flash`` (the
    name LiteLLM gives it) and ``google:gemini-3.8-flash`` (the name in KAME's list) are both
    ``gemini-3.8-flash``. A vendor path that belongs to the model (``openrouter:meta-llama/llama-4``) stays."""
    text = str(identity or "")
    if ":" not in text:
        return text
    provider, label = text.split(":", 1)
    if "/" in label:
        first, rest = label.split("/", 1)
        if first.lower() in (provider.lower(), _KAME_ROUTE_ALIASES.get(provider.lower(), "")):
            return rest
    return label


def _kame_hold_heading(holder, text, key, delay, agent=None) -> None:
    """Keep the last same-state words the one-a-second rule held back and write them at the next allowed
    tick (1.8.3.1, review R11). One timer per line; a newer write or the line's release drops what is held.
    Best-effort: without a running loop the words stay held until the next write. Never raises."""
    try:
        holder._kame_held = (text, key)
        if getattr(holder, "_kame_held_timer", False):
            return
        loop = asyncio.get_running_loop()
        holder._kame_held_timer = True

        def flush():
            try:
                holder._kame_held_timer = False
                held = getattr(holder, "_kame_held", None)
                if held:
                    _kame_write_heading(held[0], held[1], agent)    # a timer has no chat call on its stack
            except Exception:
                pass

        loop.call_later(max(0.0, delay) + 0.001, flush)
    except Exception:
        pass


def _kame_write_heading(text, key=None, agent=None) -> None:
    """Write ``text`` (or Agent Zero's own words, when ``None``) into the heading of the chat's
    "Calling LLM..." item as ``{agent}: {text}``, never past `_KAME_HEADING_MAX` characters (the line is
    cut, the agent's name never is). The same state (``key``) changes at most once per
    `_KAME_STATUS_LINE_EVERY_S`; a different state is written at once; the same words are not written
    twice. A heading Agent Zero's stream handlers took over (text on screen) is never overwritten.
    Without that item (an older host, a task runner) the log's own progress line is used. Never raises."""
    try:
        agent = agent if agent is not None else _kame_frame_agent()
        if agent is None:
            return
        name = getattr(agent, "agent_name", None) or f"A{int(getattr(agent, 'number', 0) or 0)}"
        now = time.time()
        item = None
        try:
            item = agent.loop_data.params_temporary.get("log_item_generating")
        except Exception:
            item = None
        holder = item
        if holder is None:
            holder = getattr(getattr(agent, "context", None), "log", None)
            if holder is None or not callable(getattr(holder, "set_progress", None)):
                return
        state = getattr(holder, "_kame_line", None)    # [text, at, written, key]
        written = None
        if text is None:
            if not state or state[0] is None:
                return              # nothing of ours is on the line: leave Agent Zero's alone
            if item is not None:
                # Agent Zero's stream handlers may have taken the heading over (text started): theirs stays.
                if getattr(item, "heading", state[2]) == state[2]:
                    item.update(heading=f"{name}: Calling LLM...")
            else:
                holder.set_progress("", active=False)
        else:
            if state and state[0] == text:
                return
            if state and state[0] is not None and item is not None \
                    and getattr(item, "heading", state[2]) != state[2]:
                return              # the stream handlers have it: their words stay
            if state and state[0] is not None and state[3] == key and now - state[1] < _KAME_STATUS_LINE_EVERY_S:
                # 1.8.3.1 (review R11): a same-state update inside the second is held, not lost: the last
                # one is written when the second is over.
                _kame_hold_heading(holder, text, key, state[1] + _KAME_STATUS_LINE_EVERY_S - now, agent)
                return
            written = f"{name}: {text}"
            if len(written) > _KAME_HEADING_MAX:
                written = written[:_KAME_HEADING_MAX - 3] + "..."
            if item is not None:
                item.update(heading=written)
            else:
                holder.set_progress(written)
        try:
            holder._kame_line = [text, now, written, key]
            holder._kame_held = None        # review R11: what was held is older than this write
        except Exception:
            pass
    except Exception:
        pass


def _kame_status_put(ctx, text, st=None, key=None) -> None:
    """Keep the live words on the call (the chip and the page read them) and, when the setting is on,
    write them into the heading. ``None`` gives the line back. Never raises."""
    try:
        if isinstance(ctx, dict):
            ctx["status_text"] = text
            fl = ctx.get("flight")
            if isinstance(fl, dict):
                fl["status"] = text
                if text is None:
                    fl["waiting"] = False
                    fl["waiting_since"] = None
                    fl["eta_until"] = None
                    fl.pop("live", None)
                    fl.pop("blocking", None)      # 1.9.0.7 (A6): nothing holds a reply that is not waiting
        if st is not None and text is not None:
            st.line_on = True
    except Exception:
        pass
    if _KAME_WAIT_NOTICE:
        _kame_write_heading(text, key)


def _kame_status_line(ctx, text, st=None) -> None:
    """Say on the status line what a conversation waits for; ``None`` gives the line back.
    The words are kept on the call (the chip and the page read them) and, when the setting is on,
    written into Agent Zero's "Calling LLM..." heading. Never raises."""
    _kame_status_put(ctx, text, st)


def _kame_say(ctx, kind, st=None, **fields) -> None:
    """Say one state of the live line (``calling``, ``racing``, ``standin``, ``waiting``, ``stitching``,
    ``recovered``) for the conversation's call ``ctx``. The model is the call's own unless ``model`` is
    given; ``ready`` / ``keys`` are the call's pool unless given. Only the conversation speaks: a background
    job never rewrites the line of the chat it is not part of, and inside a ladder hop only the outer call
    (the one that hands over) speaks. Never raises."""
    try:
        if isinstance(ctx, dict) and not _kame_main(ctx):
            return
        # 1.8.3.1 (review R17): inside a hop the model that answers instead may itself have to wait for a key;
        # that wait is said (Hermes shows "Every key of <that model> is resting") as well as the stand-in.
        if _KAME_FALLBACK_HOP.get() is not None and kind not in ("standin", "waiting"):
            return
        ctx_d = ctx if isinstance(ctx, dict) else {}
        identity = fields.pop("identity", None) or ctx_d.get("identity") or ""
        activity = {"kind": kind, "model": fields.pop("model", None) or _kame_live_name(identity)}
        if kind in ("calling", "racing", "standin", "silent") and "ready" not in fields:
            keys = ctx_d.get("all_keys") or []
            if keys and identity:
                activity["ready"], activity["keys"] = _kame_pool_counts(identity, keys)
        activity.update(fields)
        fl = ctx_d.get("flight")
        if kind != "silent" and "elapsed_s" not in activity and isinstance(fl, dict) and fl.get("started"):
            # 1.9.0.6 (0019 A5): the reply's running time, counted from its start
            activity["elapsed_s"] = max(0.0, time.time() - float(fl["started"]))
        line = _kame_live_line(activity)
        if not line:
            return
        if isinstance(fl, dict):
            live = {}
            if kind in ("racing", "standin", "stitching", "recovered"):
                live["phase"] = kind
            for want, have in (("other", "other"), ("resume", "n"), ("budget", "max"), ("duration_s", "duration_s")):
                if activity.get(have) is not None:
                    live[want] = activity[have]
            if live:
                fl["live"] = live
            else:
                fl.pop("live", None)
        # the icon tells "asking" from "trying another key": two states, two clocks
        _kame_status_put(ctx, line, st, (kind, activity["model"], activity.get("other"), line[:1]))
    except Exception:
        pass


#: 1.9.0.3 (C2): while a chat reply has no first word on any leg, its line is redrawn this often.
_KAME_SILENT_LINE_EVERY_S = 5.0


def _kame_clock_tick() -> float:
    """The running event loop's clock resolution: how early it may run a timer. 0.0 when unknown."""
    try:
        return max(0.0, float(getattr(asyncio.get_running_loop(), "_clock_resolution", 0.0) or 0.0))
    except Exception:
        return 0.0


def _kame_say_attempt(ctx, st, attempt_no) -> None:
    """The live line for an attempt about to start: the answer being continued, the model back after a
    wait, or asking (trying another key from the second attempt, or while some keys rest)."""
    hop = _KAME_FALLBACK_HOP.get()
    if hop is not None:
        # a ladder hop: the outer call said who is answering; after a wait of the stand-in's own, say it again
        if st.waited and isinstance(hop, dict) and hop.get("origin") and hop.get("to") and not hop.get("aux"):
            st.waited = False
            _kame_say(ctx, "standin", model=_kame_live_name(hop["origin"]), other=_kame_live_name(hop["to"]))
        return
    if ctx.get("kame_retest"):
        # 1.9.0.5 (C): the attempt is a re-test while every key rests
        _kame_say(ctx, "retesting", st, n=ctx["kame_retest"], tail=ctx.get("kame_retest_tail", ""))
    elif ctx.get("stitcher") is not None:
        limit = _KAME_STREAM_RESUME_LIMIT
        _kame_say(ctx, "stitching", st, n=ctx.get("resumes"), max=limit if limit > 0 else None)
    else:
        # 1.8.3.1 (review R12): "recovered" is said once the answer is in (``_kame_say_recovered``), as Hermes
        # does; the attempt that follows a wait is an ordinary one.
        _no_time = _kame_no_time_given(ctx)        # v1.9.0.2 (Hermes H4)
        if _no_time is not None:
            _kame_say(ctx, "calling", st, attempt=attempt_no, no_time_s=_no_time)
        else:
            _kame_say(ctx, "calling", st, attempt=attempt_no)


def _kame_say_recovered(ctx, st, call_started_perf) -> None:
    """The model is back after a wait: said after the answer, measured from the start of the call (1.8.3.1,
    review R12 - Hermes' moment and clock). Only when the call waited for a key."""
    try:
        if st.waited and _KAME_FALLBACK_HOP.get() is None:
            st.waited = False
            _kame_say(ctx, "recovered", st, duration_s=time.perf_counter() - call_started_perf)
    except Exception:
        pass


def _kame_wait_notice_tick(st, identity, all_keys, call_type, model_short, eta=None) -> None:
    """Every key rests: say what the conversation waits for, and for how long, on its status line.

    Called from inside the sleep slices, so the time left counts down. Only the conversation
    speaks here - a background job (a chat title, a memory) that waits does not rewrite the line of
    the chat it is not part of. Best-effort by construction: a line that cannot be written never touches
    rotation. 1.9.0.7: the walk passes ``eta`` - when the decision core asks again; without it, the pool's
    soonest key.
    """
    if not st.cold_since:
        st.cold_since = time.time()
    ctx = st.ctx
    if ctx is not None and not _kame_main(ctx):
        return
    try:
        eta = _next_recovery_seconds(identity, all_keys) if eta is None else eta
        _kame_flight_wait(ctx, st.cold_since, eta)
        st.waited = True
        _back = _kame_provider_back_note(identity, all_keys, eta)   # v1.9.0.2 (Hermes H4)
        if _back:
            _kame_say(ctx, "waiting", st, identity=identity, eta_s=eta, back=_back)
        else:
            _kame_say(ctx, "waiting", st, identity=identity, eta_s=eta)
    except Exception:
        pass


def _kame_provider_back_note(identity, keys, eta) -> str:
    """`` - Google says the quota is back around 05:00`` when EVERY key carries a return the provider named,
    still ahead, and the soonest is later than KAME's next try; otherwise "" (some key may be back sooner)."""
    try:
        if not keys or not _KAME_STATED_BACK:
            return ""
        now = time.time()
        backs = []
        for key in keys:
            back = _KAME_STATED_BACK.get((identity, key), 0.0)
            if back <= now:
                return ""
            backs.append(back)
        back = min(backs)
        if eta is not None and back - now <= float(eta) + 60.0:
            return ""
        provider = (str(identity).split(":", 1)[0] or "the provider").capitalize()
        return f" - {provider} says the quota is back around {time.strftime('%H:%M', time.localtime(back))}"
    except Exception:
        return ""


def _kame_wait_notice_finish(st, outcome: str) -> None:
    """Give the status line back: called on every way out of the carousel, so the chat never keeps
    a "waiting" heading that is no longer true. A no-op when KAME never wrote one (the common
    case: the pool recovered before anybody could wonder). ``outcome`` is 'resumed' or 'stopped'."""
    _kame_status_release(st)


def _kame_status_release(st) -> None:
    """The status line goes back to Agent Zero if this run ever wrote it (a wait, an attempt, or the
    ladder model that answered instead - that one is written by the hand-over, which has no ``st``)."""
    ctx = st.ctx
    if not st.line_on and not (isinstance(ctx, dict) and ctx.get("status_text") is not None):
        return
    st.line_on = False
    _kame_status_line(st.ctx, None)


def _kame_close_row(ctx, error) -> None:
    """One closing row in calls.jsonl for a call that ended without an answer. Never raises.

    1.9.0.2 (H5, the Hermes port's audit F6): only per-attempt rows existed, so a call that was stopped,
    handed to the next model or failed ended on its last ``refused`` row and read like one still running.
    ``outcome`` is ``cancelled`` (a stop: asyncio cancellation), ``handed_over`` (the next model of the
    list takes the reply) or ``raised``; ``key`` and ``kind`` are empty and ``record_type`` is ``close``,
    so the readers that count a key's or a model's failures (``kame_model_health`` reads only ``ok`` or
    kind ``server``/``timeout``) never count it. At most one per call; none after an answer.
    """
    if _KJ is None or not isinstance(ctx, dict):
        return
    try:
        call_id = ctx.get("kame_call_id")
        if not call_id or ctx.get("kame_closed"):
            return
        ctx["kame_closed"] = True
        if isinstance(error, asyncio.CancelledError):
            outcome = "cancelled"
        elif isinstance(error, _KameSwitchModel):
            outcome = "handed_over"
        else:
            outcome = "raised"
        main = _kame_main(ctx)
        extra = {} if main else {"channel": "secondary", "task": ctx.get("aux_task") or "utility"}
        now = time.time()
        _KJ.record_call(identity=str(ctx.get("identity") or ""), key="", attempt=0, outcome=outcome,
                        kind="", status=None, started_at=now, ended_at=now, call_id=call_id,
                        record_type="close", **extra)
    except Exception:
        pass


def _kame_usage(result, asked=None):
    """1.9.1.1 K4: the tokens (prompt, cached, thought, output) and finish reason Agent Zero's own result carries
    (``LLMResult.usage`` / ``finish_reason``), for the calls.jsonl row. Empty when it says nothing; never raises.
    1.9.1.6: an answer that was a call nobody could read (``asked``) ends in that call's shape, not in ``stop``."""
    try:
        said = _KJ.usage_fields(result) if _KJ is not None and hasattr(_KJ, "usage_fields") else {}
        lost = getattr(asked, "unread", "")
        return dict(said, finish="lost call " + lost) if lost else said
    except Exception:
        return {}


def _kame_timing(identity, key, attempt, outcome, kind, status, started_wall, ctx,
                 call_started_perf, st, rest, rest_source, call_id, role="", entry="", conv="", bucket="", passed="") -> None:
    """One row of calls.jsonl for the attempt that just ended. Never raises. 1.9.0.7 (A4): ``role``, ``entry``,
    ``conv`` and ``bucket`` of the request, from the walk."""
    if _KJ is None:
        return
    if outcome == "ok" and isinstance(ctx, dict):
        ctx["kame_closed"] = True      # 1.9.0.2 (H5 parity): answered - no closing row after it
    try:
        progress = ctx.get("progress") or {}
        main = _kame_main(ctx)
        extra = {} if main else {"channel": "secondary", "task": ctx.get("aux_task") or "utility"}
        _KJ.record_call(
            identity=identity, key=key, attempt=attempt, outcome=outcome, kind=kind,
            status=status, started_at=started_wall, ended_at=time.time(),
            first_sign_at=progress.get("first_sign_at"),
            first_text_at=progress.get("first_text_at"),
            # Time the call had already spent before this attempt began.
            elapsed_before_s=max(0.0, (time.perf_counter() - call_started_perf)
                                 - (time.time() - started_wall)),
            pool_waited_before_s=getattr(st, "cooldown_overhead_s", None),
            rest_s=rest, rest_source=rest_source, call_id=call_id,
            # v1.8.4.3 (A4): only a watched reply has these; the answered attempt carries them
            longest_quiet_s=ctx.get("quiet_longest") if outcome == "ok" else None,
            rescued=bool(ctx.get("rescued")) if outcome == "ok" else False,
            rescues_asked=int(ctx.get("rescues_asked") or 0) if outcome == "ok" else 0,
            usage=progress.get("usage") or None,
            **dict(extra, **{name: value for name, value in (("role", role), ("entry", entry), ("conv", conv),
                                                             ("bucket", bucket), ("passed", passed)) if value}),
        )
    except TypeError:   # an older kame_journal.py beside this engine
        try:
            _KJ.record_call(
                identity=identity, key=key, attempt=attempt, outcome=outcome, kind=kind,
                status=status, started_at=started_wall, ended_at=time.time(),
                first_sign_at=(ctx.get("progress") or {}).get("first_sign_at"),
                first_text_at=(ctx.get("progress") or {}).get("first_text_at"),
                rest_s=rest, rest_source=rest_source, call_id=call_id)
        except Exception:
            pass
    except Exception:
        pass


# --- v1.8.2.7: backups, keys asked together, and the model fallback list ------
#
# Three things Hermes 1.8.2.3-1.8.2.7 does that Agent Zero 1.8.1.8 never did,
# built on Agent Zero's own model call (the attempt stays delegated):
#
# * **Backups for a slow first word.** A chat reply still silent after twice
#   its model's usual first-word time gets a backup key, then a third. The
#   first leg that shows any sign of work (text, a tool call, visible
#   reasoning) wins; the other legs are cancelled, which closes their HTTP
#   request. Nothing changes until a backup is needed: a lone call passes
#   straight through. Budgeted (~10% extra requests), never under 429
#   pressure, never for a prompt too large to send twice. A background call
#   that does not stream may get one backup when slower than its usual time.
# * **Keys asked together when a pool runs dry.** After two long refusals in a
#   row (a rest of a minute or more), the next attempts of a chat call ask 4,
#   then 8, then 16 ready keys at once instead of one by one. First answer
#   wins. Off with `hedge_mode: off`. Background calls never do this.
# * **The fallback list.** When the chat model cannot answer - every key
#   resting longer than `failover_after_seconds`, the provider's door closed,
#   two timeouts in a row, every key refused the model, or no wait can fix it
#   - and nothing has been shown yet, KAME answers with the first model of
#   its own list that has a usable key, through Agent Zero's own model class.
#   The next call starts on the configured model again.
#
# Agent Zero ends the task on any error a model call raises
# (`_90_handle_critical_exception`), so on this host "hand it back" is never
# the gentle option it is on Hermes: without a list KAME keeps waiting, as
# 1.8.1.8 did, except where waiting is known to fix nothing.

_KAME_HOP_BOUND_MIN_S = 30.0         # a call on a fallback model gives up after at least this long
_KAME_FALLBACK_SKIP = {}             # identity -> monotonic time until which it is skipped
_KAME_FALLBACK_MODEL_CACHE = {}      # (provider, name, api_base) -> model instance
_KAME_LAST_MODEL_SWITCH = {}         # what the chip shows: from, to, reason, at

# 1.9.0.6 (Agent Zero decisions/0019 A6, parity with Hermes C13): a model that answered 404 "not found" is
# remembered as missing for 6 h. Every picker skips it (the list walk, the start of a reply); the page's list shows it
# with the provider's "did you mean" when the provider gave one. identity -> {"until": wall time, "hint": str}.
_KAME_MISSING = {}
_KAME_MISSING_S = 6 * 3600.0
_KAME_DID_YOU_MEAN = re.compile(r"did you mean[:\s]+[`'\"]?([A-Za-z0-9_./:\-]+)", re.I)


def _kame_is_missing(identity, now=None) -> bool:
    """Is this model remembered as missing (a 404 "not found" in the last 6 h)? Never raises."""
    try:
        now = time.time() if now is None else now
        with _KAME_LOCK:
            for ident, row in list(_KAME_MISSING.items()):
                if row["until"] <= now:
                    _KAME_MISSING.pop(ident, None)
                elif _kame_names_match(ident, identity):
                    return True
    except Exception:
        pass
    return False


def _kame_missing_row(identity, now=None):
    try:
        now = time.time() if now is None else now
        with _KAME_LOCK:
            for ident, row in _KAME_MISSING.items():
                if row["until"] > now and _kame_names_match(ident, identity):
                    return dict(row)
    except Exception:
        pass
    return None


def _kame_note_terminal(identity, exc) -> None:
    """A model refused the REQUEST (terminal). When it answered 404 "model not found" it is remembered as missing
    for 6 h, with the provider's "did you mean" if there is one. Never raises."""
    try:
        if _evidence_status(exc) != 404:
            return
        text = _evidence_text(exc)
        if "not found" not in text and "does not exist" not in text and "no such model" not in text:
            return
        # 1.9.0.6 review (parity with Hermes core/model_missing.detect): a 404 of a route or a page ("404 page not
        # found", a wrong api_base) says nothing about the MODEL; only a refusal that names a model marks it.
        body = str(getattr(exc, "body", "") or "")
        if "model" not in f"{text} {body}".lower():
            return
        hint = _KAME_DID_YOU_MEAN.search(body + " " + str(exc))
        with _KAME_LOCK:
            fresh = identity not in _KAME_MISSING or _KAME_MISSING[identity]["until"] <= time.time()
            _KAME_MISSING[identity] = {"until": time.time() + _KAME_MISSING_S,
                                       "hint": hint.group(1).rstrip(".") if hint else ""}
        if fresh:
            # No event row of its own (the refused request already has its one surfaced row, 1.9.0.3 C1); the page
            # names the model in the fallback list (A6b) and the log says it once, as Hermes does.
            PrintStyle.warning(f"KAME: {_kame_model_label(identity)} does not exist (404): skipped for 6 h"
                               + (f" - did you mean {hint.group(1).rstrip('.')}?" if hint else ""))
    except Exception:
        pass
_KAME_SPEED_STATS = {"backups": 0, "backup_wins": 0, "probe_bursts": 0, "model_switches": 0}


class _KameSwitchModel(Exception):
    """Raised inside a call that is running on a fallback model, to tell the outer
    call this model cannot answer either. Never reaches Agent Zero."""

    def __init__(self, reason, cause=None):
        super().__init__(reason)
        self.reason = reason
        self.cause = cause


def _kame_names_match(a, b) -> bool:
    """v1.8.2.8 (review R5): the same model whether the list wrote it
    ("google:gemini-3.7-flash") or LiteLLM named it ("google:gemini/gemini-3.7-flash")."""
    a, b = str(a or "").lower(), str(b or "").lower()
    if a == b:
        return True
    if ":" not in a or ":" not in b:
        return False
    (pa, ma), (pb, mb) = a.split(":", 1), b.split(":", 1)
    return pa == pb and ma.split("/")[-1] == mb.split("/")[-1]


def _kame_clear_busy(identity) -> None:
    """An answer ends the busy window of this model under either spelling."""
    with _KAME_LOCK:
        for ident in [i for i in _KAME_BUSY_UNTIL if _kame_names_match(i, identity)]:
            _KAME_BUSY_UNTIL.pop(ident, None)
            _KAME_BUSY_WINDOW.pop(ident, None)
            _KAME_BUSY_KIND.pop(ident, None)
        for ident in [i for i in _KAME_PROBED_AT if _kame_names_match(i, identity)]:
            _KAME_PROBED_AT.pop(ident, None)


# --- 1.8.4.2 (S1): remembered trouble --------------------------------------------------------
#
# The busy windows above live in memory and last minutes; a pause of hours and every restart starts
# clean. `kame_model_health.py` keeps each model's last judged outcomes on disk: a model whose latest
# outcome is a failure, with two or more failures among its last ten within a week, is "risky". A risky
# model does not LEAD a reply (the next model of the list starts it, the risky one is asked beside it);
# it is never excluded, and a reply can never be stopped by this memory.

def _kame_health_note(identity, ok, call_id=None) -> None:
    """One judged outcome of ``identity`` (``kame_model_health``). Never raises."""
    try:
        if _KMH is not None and identity:
            _KMH.HEALTH.note(str(identity), bool(ok), call_id=call_id)
    except Exception:
        pass


def _kame_remember_first_word(ctx, identity, reasoning, seconds) -> None:
    """1.9.0.4 (R1): keep this winner's first word on disk (``kame_model_health``), so a restart does not forget how
    fast the model is. Only the conversation's own streamed reply: never a background job, never a call that is not
    a chat stream. Never raises."""
    try:
        if _KMH is None or not identity:
            return
        if ctx.get("call_type") != "Chat" or ctx.get("aux_task") is not None:
            return
        _KMH.HEALTH.note_first_word(str(identity), bool(reasoning), float(seconds))
    except Exception:
        pass


def _kame_entry_risky(identity, retest=False) -> bool:
    """Is any identity of this list entry remembered as failing? (1.8.4.2, S1d; no switch conditions)
    ``retest`` (1.8.4.3, A10): a model whose retest is due does not count - the choices among the models that are
    NOT the one the reply was asked for look at it again. The question about the model in use stays plain."""
    try:
        return bool(_KMH is not None and _KMH.HEALTH.risky_entry(identity, _kame_names_match, retest=retest))
    except Exception:
        return False


def _kame_prefer_not_risky(entries):
    """1.8.4.2 (S1d): the entries a model that is not remembered as failing first, each group in the
    user's own order. Never excludes one: when every entry is risky (or none) the order is today's.

    v1.9.0.2 (A11, Hermes H11, owner 2026-11-15): three groups - the models not remembered as failing, then the
    ones due a second look (1.8.4.3, A10), then the rest. A reply never starts on a model remembered as failing
    while one that is not can start it (live: 14.3 s to a first word that the healthy model gives in two); the
    model due a second look is asked beside the start probe instead (``_kame_retest_beside``)."""
    try:
        if (len(entries) < 2 or _KMH is None or _KMH.disabled()
                or _KAME_NO_MODEL_FALLBACK or _KAME_MODEL_SWITCH == "never"):
            return entries
        plain = [_kame_entry_risky(e["identity"]) for e in entries]
        held = [_kame_entry_risky(e["identity"], retest=True) for e in entries]
        if not any(plain):
            return entries
        healthy = [e for e, f in zip(entries, plain) if not f]
        due = [e for e, f, h in zip(entries, plain, held) if f and not h]
        rest = [e for e, f, h in zip(entries, plain, held) if f and h]
        return healthy + due + rest
    except Exception:
        return entries


def _kame_retest_beside(ctx, identity, start, now=None):
    """v1.9.0.2 (A11, Hermes H11): the model of the list ranked ABOVE ``start`` (the model the reply starts on, in
    the user's own order) that failed and whose second look is due, to be asked beside the start probe from its
    first instant - or None. Not the model the reply was asked for (it has its own probe), not one busy, skipped
    or holding only a reserve key; at most once per 20 s per model across every conversation (claimed here).
    Its leg is kept and judged like the start probe: an answer clears its record, silence or a failure counts."""
    try:
        if _KMH is None or _KMH.disabled() or _KAME_NO_MODEL_FALLBACK or _KAME_MODEL_SWITCH == "never":
            return None
        now = time.time() if now is None else now
        now_m = time.monotonic()
        for entry in _kame_ladder_raw(ctx, identity):
            ident = entry["identity"]
            if _kame_names_match(ident, start["identity"]):
                return None                     # only a model ranked above the start is looked at
            if not _kame_entry_risky(ident) or _kame_entry_risky(ident, retest=True):
                continue                        # healthy (it would have started) or not due yet
            if now_m < _KAME_FALLBACK_SKIP.get(ident, 0.0) or not _kame_entry_free(ident):
                continue
            if not _kame_race_ready(ident):
                continue
            with _KAME_LOCK:
                if not _kame_stamp_is_due(_kame_probed_stamp(ident), now):
                    continue
                _KAME_PROBED_AT[ident] = now
            return entry
        return None
    except Exception:
        return None


def _kame_probed_stamp(identity):
    """The last time ``identity`` was asked beside a reply (a start probe), whether it was busy or not."""
    stamp = None
    for ident, at in list(_KAME_PROBED_AT.items()):
        if _kame_names_match(ident, identity):
            stamp = at if stamp is None else max(stamp, at)
    return stamp


# --- v1.8.2.9 (E1): a busy model is asked on a clock, not once per key ------------------
#
# Until 1.8.2.8 a model KAME knew busy was either skipped for its whole window or hammered
# once per key round trip. Now every busy model - the best one or a list model - is asked at
# most once per `_KAME_PROBE_EVERY_S` across every conversation, and the wait between two
# asks is said on the status line.

_KAME_PROBE_EVERY_S = 20.0
_KAME_PROBED_AT = {}                 # identity -> wall time of the last ask while it was known busy
#: v1.9.0.2 (Hermes H4): (identity, key) -> the wall time the PROVIDER named for that key's return, uncapped
#: (``max_hold_seconds`` caps the rest, never what is said). Wording only: nothing selects or waits on it.
_KAME_STATED_BACK = {}
#: v1.9.0.2 (Hermes H4): how long a call rotates through keys that all refused naming no time before the line
#: says so. Wording only.
_KAME_NO_TIME_AFTER_S = 60.0


def _kame_note_stated_back(identity, key, kind, delay, sized_by) -> None:
    """Keep (or forget) the return time the provider itself named for this key. Never raises."""
    try:
        if sized_by == "provider" and kind not in ("other", "auth", "revoked", "denied") and float(delay or 0) > 0:
            _KAME_STATED_BACK[(identity, key)] = time.time() + float(delay)
        else:
            _KAME_STATED_BACK.pop((identity, key), None)
    except Exception:
        pass


def _kame_note_unsized(ctx, identity, key, kind, sized_by) -> None:
    """Which keys of this model refused THIS call naming no time (Hermes H4). Never raises."""
    try:
        if not isinstance(ctx, dict):
            return
        unsized = ctx.setdefault("unsized", {})
        if kind == "per_minute" and sized_by != "provider":
            unsized.setdefault(identity, set()).add(key)
        else:
            unsized.get(identity, set()).discard(key)
    except Exception:
        pass


def _kame_no_time_given(ctx):
    """Seconds this call has rotated through keys that ALL refused naming no time, past
    ``_KAME_NO_TIME_AFTER_S``; else None. The line then says so instead of only "trying another key"."""
    try:
        identity, keys = ctx.get("identity"), ctx.get("all_keys") or []
        started = ctx.get("kame_started_perf")
        unsized = (ctx.get("unsized") or {}).get(identity) or set()
        if not keys or started is None or not set(keys) <= unsized:
            return None
        elapsed = time.perf_counter() - started
        return elapsed if elapsed >= _KAME_NO_TIME_AFTER_S else None
    except Exception:
        return None
_KAME_STARTED_AT = time.time()       # E8: the tally starts here when that is less than a day ago


def _kame_busy_state(identity, now):
    """``(busy, probed_at)`` for a model under either spelling. Reads only; the caller
    holds ``_KAME_LOCK`` when it needs the answer to stay true."""
    busy = False
    for ident, until in list(_KAME_BUSY_UNTIL.items()):
        if now < until and _kame_names_match(ident, identity):
            busy = True
            break
    if not busy:
        return False, None
    stamp = None
    for ident, at in list(_KAME_PROBED_AT.items()):
        if _kame_names_match(ident, identity):
            stamp = at if stamp is None else max(stamp, at)
    return True, stamp


def _kame_stamp_is_due(stamp, now, every=None) -> bool:
    return stamp is None or now < stamp or now - stamp >= (_KAME_PROBE_EVERY_S if every is None else every)


def _kame_probe_due(identity, now=None) -> bool:
    """True when the model is not known busy, or it was last asked 20 s ago or more."""
    now = time.time() if now is None else now
    busy, stamp = _kame_busy_state(identity, now)
    return (not busy) or _kame_stamp_is_due(stamp, now)


def _kame_pool_of(identity):
    """``(pool identity, its keys)`` as KAME already knows them, under either spelling."""
    with _KAME_LOCK:
        state = _KAME_KEY_HEALTH.get(identity)
        if state is not None:
            return identity, list(state.get("keys") or {})
        for ident, state in _KAME_KEY_HEALTH.items():
            if _kame_names_match(ident, identity):
                return ident, list(state.get("keys") or {})
    return identity, []


def _kame_entry_free(identity, keys=None, now=None) -> bool:
    """A list model that can be asked now: usable keys, and not known busy unless it is due
    another look (Hermes decisions/0032 B4)."""
    now = time.time() if now is None else now
    pool_id, known = _kame_pool_of(identity)
    use = known if keys is None else keys
    return bool(_kame_entry_usable(pool_id if keys is None else identity, use)
                and _kame_probe_due(identity, now))


def _kame_prompt_size(messages) -> tuple:
    """1.9.1.6: ``(tokens, weight)`` of the messages, a picture not counted by its bytes (``prompt_size`` of the core)."""
    try:
        return _KD.prompt_size(list(messages or []))
    except Exception:
        return 0, 0


def _kame_reasoning_call(ctx) -> bool:
    if _KH is None:
        return False
    try:
        model = str(ctx["identity"]).split(":", 1)[-1]
        return bool(_KH.reasoning_model(model, ctx.get("kwargs")))
    except Exception:
        return False


class _KameRace:
    """One raced attempt: legs on different keys, the first to show work wins."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.winner = None          # leg id that claimed the stream
        self.tasks = {}             # leg id -> task
        self.keys = {}              # leg id -> key
        self.started = {}           # leg id -> monotonic start
        self.progress = {}          # leg id -> that leg's progress dict
        self.claimed = asyncio.Event()
        self.claim_at = None        # monotonic time the winner showed its first sign
        self.burst = False          # legs asked together, not backups
        self.last_failure = None    # the last real failure judged inside the race
        self.cross_legs = {}        # v1.8.2.8 (D12): leg id -> the list entry it runs
        self.kept = set()           # 1.8.4.2 (S1e): legs that lost but are heard to their end, not cut
        self.word_at = {}           # 1.8.4.2 (S1e): leg id -> when a kept leg showed its first working token
        self.judging = set()        # 1.8.4.2 (S1e): kept legs a judge was started for
        self.heard = set()          # 1.9.0.7 (R6, MECHANISMS M4): the walk's probe legs, heard to their first word
        # v1.8.4.3 (A3): the quiet watch. ``watch`` is set by the driver; without it nothing below is used and
        # the race is 1.8.4.2's, byte for byte. The provisional leg is the first one to show work (a thought,
        # say): its thoughts reach the screen live, but only a leg's first VISIBLE token is the real claim.
        self.watch = False
        self.provisional = None     # the leg whose thoughts are live and whose sentence is awaited
        self.provisional_at = None  # when it became provisional
        self.rescue_legs = set()    # legs asked again because the provisional went quiet
        self.first_work = {}        # leg -> monotonic time of its first working token
        self.last_work = {}         # leg -> monotonic time of its last working token
        self.max_gap = {}           # leg -> its longest quiet between two working tokens, before the claim
        self.pre_visible = {}       # leg -> how many working tokens it showed before its first visible one
        self.last_work_at = None    # when ANY leg last showed a working token (the quiet clock)
        self.stirred = asyncio.Event()   # a provisional claim was made: the driver starts its quiet clock
        self.busy_cross = None      # v1.8.4.3 (A9): the leg raced from its first instant after a busy refusal
        self.cross_kind = {}        # 1.9.0.4 (R4): leg -> "cross" | "busy" | "probe" (the other kinds are rescues/widens)
        self.cross_hops = {}        # 1.9.0.4 (R4): leg -> the hop dict its call runs in (``key``: the last key it used)
        self.model_keys = {}        # 1.9.0.4 (R4): model identity -> the keys its legs of this race have used
        # 1.9.1.5: an answer has won when it ends, not when it begins (``_KAME_GIVE_WAY_S``)
        self.stay = set()           # legs that may stay open while another's answer is written (free keys)
        self.hold = False           # such an answer is being written: the winner can still give way
        self.waiting = {}           # leg -> (its turn, its text): those that spoke meanwhile, in that order
        self.won = {}               # leg -> what its win told, once (``_kame_walk_won``)

    async def _turn(self, leg, a, b, visible):
        """A leg speaks while another one has the screen. Whether its turn came (1.9.1.5: it waits for it beside an answer
        being written); ``False``: nothing of this chunk is shown."""
        if leg in self.kept:
            if not a:
                return False        # 1.8.4.2 (S1e): an empty delta is no word - keep listening
            # a WORKING token (text or reasoning): the kept probe answered; nothing of it reaches the screen
            self.word_at.setdefault(leg, time.monotonic())
        if leg in self.kept or not self.hold or leg not in self.stay:
            raise asyncio.CancelledError()      # a loser: its task is being cancelled (or judged)
        if not visible or not a:
            return False                        # a thought is no answer yet
        await self.queue(leg, b)
        return True

    def holder(self, walked):
        """The winner's request, while it is open."""
        w = walked.get(self.winner)
        return w if w is not None and not w.done else None

    @property
    def listens(self):
        """Whether a word may change what the walk does: nobody has won, or the winner can still give way."""
        return self.winner is None or self.hold

    def spares(self, w):
        """Whether the reply loses nothing by ``w``: a copy or a try, or any request beside an answer being written."""
        return self.hold or not w.own

    def whole(self, leg, said, shown):
        """``leg`` ended without a claim. ``won``: it answered without streaming, still the answer; ``waits``: beside an
        answer being written, for its turn as a begun one does; ``""``: an empty answer."""
        if self.hold:
            if said:
                self.queue(leg)
            return "waits" if said else ""
        if not (said or shown):
            return ""
        self.winner, self.claim_at = leg, time.monotonic()
        return "won"

    def queue(self, leg, text=None):
        """1.9.1.5: ``leg`` has an answer while another one is being written: its turn comes when that one gives way."""
        if leg not in self.waiting:
            self.word_at.setdefault(leg, time.monotonic())
            self.waiting[leg] = (asyncio.get_running_loop().create_future(), text)
            self.claimed.set()      # the walk looks at once: the other one may have been silent for a while
        return self.waiting[leg][0]

    def give_way(self):
        """1.9.1.5: the winner broke or went silent. The first that spoke meanwhile goes on from its first word, in its
        place on the screen; with none, the race is open again and the next to speak wins it."""
        shown = self.ctx["progress"]
        if shown.get("any") or shown.get("reasoning"):
            self.ctx["shown"] = True
        shown.update(any=False, reasoning=False, first_sign_at=None, first_text_at=None, visible_at=None,
                     last_item_at=None)
        self.winner, self.hold, self.provisional = None, False, None
        self.claimed.clear()
        while self.waiting:
            leg = next(iter(self.waiting))
            turn, text = self.waiting.pop(leg)
            if not turn.done():
                self.winner, self.hold = leg, text is None or _kame_redrawn(self.ctx, text)
                self.claim_at = time.monotonic()
                self.claimed.set()
                turn.set_result(None)
                return

    def keeps(self, other, winner):
        """1.8.4.2 (S1e): is ``other`` the start probe (the busy or failing best model, leg 0) that lost to a
        list model's leg? It is heard to its end instead of being cut, so a model that recovered is learned.
        v1.9.0.2 (A11): so is the leg of a model asked beside it for its second look, whoever won.
        1.9.0.7 (R6, MECHANISMS M4): so is a probe leg of the walk: cut at the win it could never show that its model
        serves again (one 503 kept the main off the list for good, live A/B 2026-12-04)."""
        if self.burst or other == winner:
            return False
        if other in self.heard:
            return True
        if not self.ctx.get("probe_primary"):
            return False
        if other == 0:
            return winner in self.cross_legs
        return self.is_retest(other)

    def is_retest(self, leg):
        """v1.9.0.2 (A11): is ``leg`` the leg of the model asked beside the start probe for its second look?"""
        retest = self.ctx.get("probe_retest")
        entry = self.cross_legs.get(leg)
        return bool(retest and entry and _kame_names_match(entry.get("identity", ""), retest))

    def keep_probe_if_lost(self):
        """The winner is decided: mark the start probe (and a second look beside it) as kept when it lost and is
        still running."""
        if self.winner is None:
            return
        for leg in [0] + list(self.cross_legs):
            if self.keeps(leg, self.winner):
                task = self.tasks.get(leg)
                if task is not None and not task.done():
                    self.kept.add(leg)

    def _claim(self, leg, text=None):
        if self.winner is None:
            self.winner = leg
            self.claim_at = time.monotonic()
            self.claimed.set()
            self.hold = _kame_redrawn(self.ctx, text)
            for other, task in self.tasks.items():
                if other != leg and not task.done():
                    if self.hold and other in self.stay:
                        continue                   # 1.9.1.5: open until this answer is whole
                    if self.keeps(other, leg):
                        self.kept.add(other)       # 1.8.4.2 (S1e): not cut - its shim says its first word
                        continue
                    task.cancel()
        return self.winner == leg

    def _claim_provisional(self, leg):
        """v1.8.4.3 (A3): the first leg to show work (not yet a sentence) is the provisional one. Every leg that
        has shown no sign of work is cut, as ``_claim`` cuts them (a kept start probe excepted); the provisional
        leg's thoughts go on to Agent Zero live. ``claimed`` is NOT set: only the real claim sets it."""
        self.provisional = leg
        self.provisional_at = time.monotonic()
        for other, task in self.tasks.items():
            if other != leg and not task.done() and other not in self.first_work:
                if self.keeps(other, leg):
                    self.kept.add(other)
                    continue
                task.cancel()
        self.stirred.set()

    def shims(self, leg, progress):
        """Callbacks for one leg: the first chunk claims the race; only the
        winner's chunks reach Agent Zero (through the call's own shims).

        v1.8.4.3 (A3): while the quiet watch is on, a thought is not the claim: the first working leg is
        provisional and its thoughts pass live; a sentence (``response_callback``, or ``tokens_callback`` of a
        call that has no ``response_callback``) is the real claim."""
        outer = self.ctx

        def make(name, marks_answer):
            target = outer.get(name)
            if target is None:
                return None
            visible = (name == "response_callback"
                       or (name == "tokens_callback" and outer.get("response_callback") is None))

            async def shim(a, b):
                watching = self.watch and self.winner is None
                if watching and not a:
                    # v1.8.4.3 (A3): an empty delta is no work and no sign: it moves nothing
                    return await target(a, b) if leg == self.provisional else None
                if watching and leg in self.kept:
                    # a kept start probe speaks: its word is heard by its judge, nothing of it is shown
                    self.word_at.setdefault(leg, time.monotonic())
                    raise asyncio.CancelledError()
                now = time.time()
                if not progress.get("first_sign_at"):
                    progress["first_sign_at"] = now
                if marks_answer:
                    progress["any"] = True
                    if not progress.get("first_text_at"):
                        progress["first_text_at"] = now
                else:
                    progress["reasoning"] = True
                if watching:
                    # the work-time record: how long each leg stayed quiet between two working tokens
                    mono = time.monotonic()
                    before = self.last_work.get(leg)
                    if before is not None:
                        self.max_gap[leg] = max(self.max_gap.get(leg, 0.0), mono - before)
                    self.first_work.setdefault(leg, mono)
                    self.last_work[leg] = mono
                    self.last_work_at = mono
                    if not visible:
                        self.pre_visible[leg] = self.pre_visible.get(leg, 0) + 1
                        if self.provisional is None:
                            self._claim_provisional(leg)
                        if leg == self.provisional:
                            return await target(a, b)      # live: the thoughts of the leg awaited
                        return None                        # a rescue (or any other leg) thinking: nothing is shown
                if not self._claim(leg, b if visible else None) and not await self._turn(leg, a, b, visible):
                    return None
                return await target(a, b)
            return shim

        return (make("response_callback", True), make("reasoning_callback", False),
                make("tokens_callback", True))

    def start(self, owner, leg, key):
        _kame_count_request(self.ctx, self.ctx.get("identity"))   # 1.8.2.9 (E8)
        progress = {"any": False, "reasoning": False, "first_sign_at": None, "first_text_at": None}
        leg_ctx = dict(self.ctx)
        leg_ctx["progress"] = progress
        (leg_ctx["response_callback"], leg_ctx["reasoning_callback"],
         leg_ctx["tokens_callback"]) = self.shims(leg, progress)
        self.keys[leg] = key
        self.progress[leg] = progress
        self.started[leg] = time.monotonic()
        self.tasks[leg] = asyncio.ensure_future(self.ctx["attempt"](owner, key, leg_ctx))
        return self.tasks[leg]

    def start_with(self, leg, key, run, identity=None, heard=False, free=False):
        """1.9.0.7 (A3): one request of the walk. ``run(leg_ctx)`` is its coroutine: the call's own model's attempt,
        or a list model's own entry point. Its callbacks go through this race's shims like every other leg.
        ``heard`` (R6, MECHANISMS M4): a probe, heard to its first word when it loses, never cut. ``free`` (1.9.1.5): its
        key costs nothing more, so it may stay open beside an answer being written, as one sent beside a silent answer may."""
        if heard:
            self.heard.add(leg)
        if free or self.hold:
            self.stay.add(leg)
        _kame_count_request(self.ctx, identity or self.ctx.get("identity"))
        progress = {"any": False, "reasoning": False, "first_sign_at": None, "first_text_at": None}
        leg_ctx = dict(self.ctx)
        leg_ctx["progress"] = progress
        (leg_ctx["response_callback"], leg_ctx["reasoning_callback"],
         leg_ctx["tokens_callback"]) = self.shims(leg, progress)
        if identity:
            leg_ctx["identity"] = identity
        self.keys[leg] = key
        self.progress[leg] = progress
        self.started[leg] = time.monotonic()
        self.tasks[leg] = asyncio.ensure_future(run(leg_ctx))
        return self.tasks[leg]

    def start_cross(self, owner, leg, entry, probe=False, race_leg=True, why=None, ledger_kind="race",
                    kind=None, avoid=None):
        """v1.8.2.8 (Hermes D12): a leg that asks the NEXT MODEL of the list - a whole
        KAME call on that model, inside a fallback hop, its words shown only if it
        shows work first. Its failure is its own: never judged on this pool's keys.
        ``probe`` (1.8.2.9): the model was known busy and this ask is its probe.
        ``race_leg`` (1.8.4.0 round 2, F2): True for the cross launch and the start probe, False
        for the widen. It goes into the hop as ``"race"``: a race leg is a backup request, so its
        carousel never rotates onto a reserve key (E4).
        ``why`` / ``ledger_kind`` (1.8.4.3): a rescue leg says "stopped mid-thought" in the reply row and is
        counted as a rescue, not as a race.
        ``kind`` / ``avoid`` (1.9.0.4, R4): what sort of race leg this is, and the keys of the model its call may not
        pick (a replacement asks ANOTHER key than the failed leg used)."""
        ctx = self.ctx
        _kame_ledger(ledger_kind)   # 1.8.2.9: the next model beside the reply is an extra request
        progress = {"any": False, "reasoning": False, "first_sign_at": None, "first_text_at": None}
        rc, rsc, tc = self.shims(leg, progress)

        hop = {"origin": ctx["identity"], "to": entry["identity"],
               "probe": bool(probe),
               "race": bool(race_leg),
               # 1.8.3.1 (D3): the reply row says why (as `_kame_cross_won` words it)
               # (1.8.4.2: a start that is only remembered trouble says no "busy")
               "why": (why if why is not None else
                       "" if ctx.get("probe_risky") else
                       "busy" if ctx.get("probe_primary") else "slow"),
               # 1.9.0.4 (R4): the keys this model's legs have used in this race, and the ones this leg must not pick
               "used": self.model_keys.setdefault(entry["identity"], set()),
               "avoid": frozenset(avoid or ()),
               "key": [None]}

        async def run():
            token = _KAME_FALLBACK_HOP.set(hop)
            main_token = _KAME_RACED_MAIN.set(True)
            try:
                model = _kame_fallback_model(owner, entry)
                method = getattr(model, ctx["entry_name"])
                kwargs = dict(ctx.get("kwargs") or {})
                kwargs.pop("previous_response_id", None)
                kwargs.pop("responses_input_items", None)
                return await method(system_message="", user_message="", messages=list(ctx["messages"]),
                                    response_callback=rc, reasoning_callback=rsc, tokens_callback=tc,
                                    rate_limiter_callback=ctx.get("rate_limiter_callback"),
                                    explicit_caching=bool(ctx.get("explicit_caching")), **kwargs)
            finally:
                _KAME_RACED_MAIN.reset(main_token)
                _KAME_FALLBACK_HOP.reset(token)

        self.keys[leg] = self.keys.get(0)
        self.progress[leg] = progress
        self.started[leg] = time.monotonic()
        self.cross_legs[leg] = entry
        self.cross_hops[leg] = hop
        if kind:
            self.cross_kind[leg] = kind
        self.tasks[leg] = asyncio.ensure_future(run())
        return self.tasks[leg]

    def running(self):
        return [leg for leg, t in self.tasks.items() if not t.done()]

    async def cancel_all(self, except_leg=None):
        # 1.8.4.2 (S1e): a kept probe is the judge's to end, never cut here
        pending = [t for leg, t in self.tasks.items()
                   if leg != except_leg and leg not in self.kept and not t.done()]
        for t in pending:
            t.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)


# --- v1.8.2.7: Hermes parity helpers (retry hints, first token, continuation) ---

#: Hermes 1.8.2.3 `_with_retry_hint`, ported with Agent Zero's kind words. An
#: error KAME hands back reaches the agent itself (Agent Zero puts the error
#: text in front of the model when it retries the turn, and a tool that called
#: a model returns it as the tool's result), so the text says which of three
#: things it is: passes on its own (retry), a spent quota (do not hammer it),
#: or something only a person fixes. Unknown kinds get no hint: a confident
#: wrong hint is worse than silence.
_KAME_TRANSIENT_KINDS = frozenset({"timeout", "server", "per_minute", "rate_limit", "empty"})
_KAME_QUOTA_WALL_KINDS = frozenset({"daily", "insufficient_quota", "quota"})
_KAME_PERMANENT_KINDS = frozenset({"auth", "revoked", "denied", "billing", "permission"})
_KAME_RETRY_HINT = (
    "\n\n\u26a0\ufe0f This appears to be a temporary API issue.  "
    "Retrying the same tool call will very likely succeed."
)
_KAME_QUOTA_HINT = (
    "\n\n\u26d4 This is a spent daily/monthly quota, not a temporary failure.  "
    "Do NOT keep retrying this model now \u2014 switch model or wait for the quota "
    "to roll over."
)
_KAME_PERMANENT_HINT = (
    "\n\n\u26d4 This failure will repeat until its cause is fixed (a bad or "
    "unauthorised key, or a model this key may not use).  Retrying will not help."
)
_KAME_HINT_MARKERS = ("Retrying the same tool call", "Do NOT keep retrying", "Retrying will not help")


def _kame_with_retry_hint(exc, kind="", quota_window=""):
    """Append the hint that matches what the error is. Never a new exception:
    ``args`` change in place, so type, status and traceback are kept. Idempotent."""
    try:
        msg = str(exc)
        if any(marker in msg for marker in _KAME_HINT_MARKERS):
            return exc
        if kind in _KAME_QUOTA_WALL_KINDS or quota_window in ("per_day", "per_month"):
            hint = _KAME_QUOTA_HINT
        elif kind in _KAME_TRANSIENT_KINDS:
            hint = _KAME_RETRY_HINT
        elif kind in _KAME_PERMANENT_KINDS:
            hint = _KAME_PERMANENT_HINT
        else:
            return exc
        exc.args = (msg + hint,) + tuple(exc.args[1:])
        # LiteLLM's exceptions build str() from `.message`, not `args`; Agent
        # Zero's `_error_retry` hands the agent `format_error(exc)`, i.e. str().
        if isinstance(getattr(exc, "message", None), str) and hint not in exc.message:
            exc.message = exc.message + hint
    except Exception:
        pass
    return exc


def _kame_api_base(owner, ctx):
    try:
        base = (ctx.get("kwargs") or {}).get("api_base") or (getattr(owner, "kwargs", None) or {}).get("api_base")
        if not base:
            conf = getattr(owner, "a0_model_conf", None)
            base = getattr(conf, "api_base", "") if conf is not None else ""
        return str(base or "")
    except Exception:
        return ""


def _kame_first_word_stats(identity, reasoning):
    try:
        if _KH is None:
            return None
        return _KH.HEDGE_TRACKER.first_word_stats(identity, reasoning=bool(reasoning))
    except Exception:
        return None


def _kame_identity_with_region(identity, owner, kwargs, model, keys):
    """Hermes 1.8.2.3 PC-01: a regional provider (Vertex, Bedrock, Azure) meters a
    key per region, so the region is the identity's third segment. ``global``
    adds nothing: a flat provider keeps the two-part identity 1.8.1.8 wrote."""
    if _KR is None:
        return identity
    try:
        base = (kwargs or {}).get("api_base") or (getattr(owner, "kwargs", None) or {}).get("api_base")
        if not base:
            conf = getattr(owner, "a0_model_conf", None)
            base = getattr(conf, "api_base", "") if conf is not None else ""
        region, source = _KR.parse_region(str(base or ""), str(model or ""))
        if _KAME_KEY_REGION_OVERRIDES:
            for k in keys or []:
                override = _KR.region_from_overrides(_KAME_KEY_REGION_OVERRIDES, _key_short_id(k))
                if override:
                    region, source = _KR.parse_region("", "", override=override)
                    break
        segment = _KR.identity_segment(region, source)
        return f"{identity}:{segment}" if segment else identity
    except Exception:
        return identity


#: v1.8.2.8 (Hermes decisions/0028 D6): the last replies of the conversation
#: for the panel, and per Agent Zero context the steps of the turn in flight,
#: for the one line shown when the turn ends.
_KAME_REPLIES = collections.deque(maxlen=30)
#: 1.9.1.4 (owner, 2026-12-17): the background jobs' own last answers (the utility model and its list), for the
#: menu's "Last replies" while its switch is on Utility. Kept apart: the conversation's rows, the reply line, the
#: lifetime counters and the speed ledger stay the chat's only.
_KAME_UTILITY_REPLIES = collections.deque(maxlen=30)
_KAME_UTILITY_FAILED_ROWS = {}
#: 1.8.3.1 (review R8): ``chat|model -> (when, row)`` of the failed-reply row written last, and how long a
#: repeat of the same failure is the same reply (Agent Zero retries; Hermes: 90 s as well).
_KAME_FAILED_ROWS = {}
_KAME_FAILED_ROW_WINDOW_S = 90.0
_KAME_TURNS = {}
_KAME_TURNS_KEEP = 64

#: 1.8.3.1 (D3, Hermes `_REPLY_WAITED_NOTE_S`): a wait for a key shorter than this is not told in "Last replies".
_KAME_REPLY_WAITED_NOTE_S = 5.0


#: 1.9.0.6 (0019 A5): conversation id -> (when, reason) of its last reply that ended without an answer.
_KAME_LAST_END: dict = {}
#: How long the page says "✕ no answer - <reason>" before the line clears (parity with Hermes 0037 C21).
_KAME_END_SHOWN_S = 10.0


def _kame_note_end(ctx, at, reason) -> None:
    """Keep the end state of this conversation's reply (called under ``_KAME_LOCK``). Never raises."""
    try:
        chat = str((ctx.get("flight") or {}).get("context") or "")
        _KAME_LAST_END[chat] = (at, str(reason)[:80])
        while len(_KAME_LAST_END) > 64:
            _KAME_LAST_END.pop(next(iter(_KAME_LAST_END)), None)
    except Exception:
        pass


def _kame_note_failed(ctx, error) -> None:
    """A conversation's reply that ended without an answer gets a row too (1.8.3.1, D3:
    ``no answer: <reason>``). Not a stop, not a hand-over to the next model (a plan, not a failure), not a
    background job, not a call inside a ladder hop. The reason is one of three fixed sentences, never the
    provider's own text, which can carry anything."""
    try:
        if not isinstance(ctx, dict) or _KAME_FALLBACK_HOP.get() is not None:
            return
        background = not _kame_main(ctx)
        if not isinstance(error, Exception) or isinstance(error, (_KameSwitchModel, asyncio.CancelledError)):
            return
        if _KAME_PASSTHROUGH_EXC and isinstance(error, _KAME_PASSTHROUGH_EXC):
            return
        status = getattr(error, "status_code", None)
        name = type(error).__name__.lower()
        if isinstance(status, int) and not isinstance(status, bool):
            reason = f"the provider answered {status}"
        elif "timeout" in name or "timed out" in str(error).lower():
            reason = "it timed out"
        elif "cancel" in name or "interrupt" in name:
            return
        else:
            reason = "the request failed"
        identity = ctx.get("identity")
        if background:
            _kame_note_utility_failed(ctx, identity, reason)
            return
        # 1.8.3.1 (review R8): Agent Zero retries a failed reply, each retry a new call - one reply, one row.
        # The same chat failing on the same model again within the window refreshes the row (Hermes does the same).
        chat = getattr(getattr(_kame_frame_agent(), "context", None), "id", "") or ""
        key = f"{identity}|{chat}"
        now = time.time()
        with _KAME_LOCK:
            held = _KAME_FAILED_ROWS.get(key)
            if held is not None and now - held[0] < _KAME_FAILED_ROW_WINDOW_S:
                _kame_note_end(ctx, now, reason)    # 1.9.0.6 (0019 A5)
                held[1].update({"at": now, "reason": reason})
                _KAME_FAILED_ROWS[key] = (now, held[1])
                return
            _kame_note_end(ctx, now, reason)        # 1.9.0.6 (0019 A5): the live line's end state
            row = {"at": now, "model": _kame_model_label(identity), "for": "",
                   "first_s": None, "total_s": None, "failed": True, "reason": reason,
                   "name": _kame_live_name(identity)}
            _KAME_REPLIES.append(row)
            _KAME_FAILED_ROWS[key] = (now, row)
            for old in [k for k, (at, _row) in _KAME_FAILED_ROWS.items() if now - at >= _KAME_FAILED_ROW_WINDOW_S]:
                _KAME_FAILED_ROWS.pop(old, None)
    except Exception:
        pass


def _kame_model_label(identity) -> str:
    s = str(identity or "")
    return s.split(":", 1)[1] if ":" in s else s


def _kame_after_answer(identity, ctx, call_started_perf) -> None:
    """An answer: the provider is not busy any more, and the reply is named."""
    if ctx.get("answered_by"):
        # D12: the next model won the race; its own call (inside the hop) already
        # named the reply "for" this model, and this model stays left alone.
        return
    _kame_clear_busy(identity)
    # 1.8.4.2 (S1b): an answer is evidence, a background job's too (a title that answered counts)
    _kame_health_note(identity, True, ctx.get("kame_call_id"))
    if not _kame_main(ctx):
        _kame_note_utility_reply(identity, ctx, call_started_perf)   # 1.9.1.4: the Utility switch's last replies
        return
    _kame_ledger("replies")   # 1.8.2.9: one answered reply of the conversation
    try:
        now_perf = time.perf_counter()
        total = now_perf - float(call_started_perf)
        progress = ctx.get("progress") or {}
        first = progress.get("first_text_at") or progress.get("first_sign_at")
        started_wall = time.time() - total
        first_s = (float(first) - started_wall) if first else None
        hop = _KAME_FALLBACK_HOP.get()
        row = {"at": time.time(), "model": _kame_model_label(identity),
               "for": _kame_model_label(hop.get("origin")) if hop else "",
               "first_s": first_s if (first_s is None or first_s >= 0) else None,
               "total_s": total,
               # 1.8.3.0: the conversation's own model, as Hermes' reply row carries it
               "main": _kame_main_pair(hop.get("origin") if hop else identity)}
        # 1.8.3.1 (D3): what the chip's "Last replies" tells besides the model and the time. ``name`` is the
        # model as the user wrote it (the page's word; ``model`` is the label LiteLLM gave it).
        row["name"] = _kame_live_name(identity)
        if hop and hop.get("origin"):
            row["for_name"] = _kame_live_name(hop.get("origin"))
            if hop.get("why"):
                row["why"] = str(hop["why"])
        facts = ctx.get("facts") or {}
        if int(facts.get("attempts") or 0) > 1:
            row["attempts"] = int(facts["attempts"])         # answered on the Nth key of this call
        if int(ctx.get("resumes") or 0) > 0:
            row["cut"] = True                                 # cut off, finished on another key
        if float(facts.get("waited_s") or 0.0) >= _KAME_REPLY_WAITED_NOTE_S:
            row["waited_s"] = round(float(facts["waited_s"]), 1)
        if ctx.get("backup_won"):
            row["backup"] = True                              # a backup key of the same model answered first
        if ctx.get("rescued"):
            row["rescued"] = True                             # 1.8.4.3: it stopped mid-thought, another leg answered
        # 1.8.4.0 (E5): the lifetime line. "Saved" = a chat reply answered after at least one failed
        # attempt in this call (another key, a stand-in model, or a cut finished elsewhere). A race the
        # next model won by being faster is a stand-in, but nothing failed, and the line says "provider
        # error". Display only.
        attempts = int(facts.get("attempts") or 0)
        stand_in = bool(hop and hop.get("origin"))
        failed_over = stand_in and str(hop.get("why") or "") != "slow"
        _kame_life("reply", saved=attempts > 1 or failed_over or int(ctx.get("resumes") or 0) > 0,
                   key_switches=max(0, attempts - 1), model_switches=1 if stand_in else 0)
        with _KAME_LOCK:
            _KAME_REPLIES.append(row)
        agent = _KAME_CURRENT_AGENT.get()
        context = getattr(agent, "context", None)
        if context is not None:
            with _KAME_LOCK:
                turn = _KAME_TURNS.get(id(context))
                if turn is not None:
                    turn["steps"].append(row)
            _kame_time_of_step(context, ctx, total, row["name"])      # 1.9.1.6
    except Exception:
        pass


def turn_started(agent) -> None:
    """Agent Zero's ``monologue_start`` for the top agent: a new turn begins."""
    try:
        if agent is None or int(getattr(agent, "number", 0) or 0) != 0:
            return
        context = getattr(agent, "context", None)
        if context is None:
            return
        with _KAME_LOCK:
            _KAME_TURNS[id(context)] = {"started": time.time(), "steps": []}
            while len(_KAME_TURNS) > _KAME_TURNS_KEEP:
                _KAME_TURNS.pop(next(iter(_KAME_TURNS)))
        if _KAME_REPLY_TIMES is not None:
            _KAME_REPLY_TIMES.started(getattr(context, "id", "") or "")      # 1.9.1.6
    except Exception:
        pass


# 1.9.1.6 (owner, 2026-12-21): the agent itself knows KAME's state (``kame_awareness``, one file in both ports).
try:
    from usr.plugins.api_rotation_by_kame import kame_awareness as _KA
except Exception:
    try:
        import kame_awareness as _KA  # running from the plugin directory, e.g. in tests
    except Exception:
        _KA = None
_KAME_REPLY_TIMES = _KA.Turns() if _KA is not None else None


def _kame_time_of_step(context, ctx, total_s, model="") -> None:
    """One step of the conversation was answered: its time until the first sign of life, a thought included; its model."""
    if _KAME_REPLY_TIMES is None:
        return
    progress, facts = ctx.get("progress") or {}, ctx.get("facts") or {}
    sign = progress.get("first_sign_at") or progress.get("first_text_at")
    _KAME_REPLY_TIMES.answered(getattr(context, "id", "") or "", total_s,
                               float(sign) - (time.time() - total_s) if sign else None,
                               facts.get("sent") or facts.get("attempts"), model=model, conv=ctx.get("conv") or "")


def agent_used_tool(context_id, tool) -> None:
    """Agent Zero ran a tool the last step asked for: its name, for "which model did what". ``kame_state`` notes itself,
    before it answers. Never raises."""
    try:
        if _KAME_REPLY_TIMES is not None and tool != _KA.TOOL:
            _KAME_REPLY_TIMES.used(context_id or "", tool)
    except Exception:
        pass


def _kame_agent_views(context_id):
    now = time.time()
    alone = {c.entry for c in (_KAME_CHAT_CANDS[0] if _KAME_CHAT_CANDS else ()) if c.patient}      # 1.9.1.8: an account
    entries = [dict(e, name=_kame_live_name(e["identity"]), account=not e.get("local") and any(_kame_names_match(e["identity"], a) for a in alone))
               for e in _kame_fallback_view(now, context_id)["entries"]]
    listed = _KA.models(entries, _kame_key_view(now)["pools"], now, _kame_names_match)
    return listed, _KAME_REPLY_TIMES.last(context_id or ""), now


def agent_line(context_id) -> str:
    """The line the agent gets with a message, or "" (with KAME off nothing it knows is of now). Never raises."""
    try:
        return "" if _KA is None or _KAME_ROTATION_DISABLED else _KA.line(*_kame_agent_views(context_id))
    except Exception:
        return ""


def _kame_agent_records(subject, context_id) -> dict:
    """1.9.1.8: what one subject of the tool reads beyond the views: the files that survive a restart, lists, settings."""
    if subject == "now":
        return {"next": _kame_next_model()}
    if subject == "changes":
        return {"changes": _KA.lines_of(_KJ.files(_KJ.CHANGES_FILE), 40)}
    if subject != "setup":
        return {"rows": _KA.lines_of(_KJ.files(_KJ.CALLS_FILE))}
    view, values = lanes_view(context_id), current_settings()

    def named(rows):
        return ", ".join(r["name"] for r in rows) or "none"

    def marked(ids):
        return ", ".join(map(_KA.model_name, ids)) or "none"
    lists = [("Main list, in order", named(view[LANE_MAIN])), ("Utility list, in order", named(view[LANE_UTILITY])),
             ("Reserve", marked(view["reserve"])), ("Never passes to another", marked(view["no_fallback"])),
             ("Presets", ", ".join(p["name"] + (f" ({p['state']})" if p.get("state") else "")
                                   for p in view.get("fallback_presets") or ()) or "none")]
    table = _kame_optional("kame_settings")
    skip = set(table.LANE_SETTINGS) | set(table.HIDDEN) | {"fallback_models"}
    return {"lists": lists, "settings": [(row[6], table.choice_labels_now(name).get(str(values[name]), values[name]))
                                         for name, row in table.SETTINGS.items() if name in values and name not in skip]}


def agent_detail(context_id, about="") -> str:
    """What the ``kame_state`` tool answers: the summary, or one subject (1.9.1.8)."""
    _KAME_REPLY_TIMES.used(context_id or "", _KA.TOOL)
    listed, replies, now = _kame_agent_views(context_id)
    subject = str(about or "").strip().lower()
    if subject in _KA.SUBJECTS:
        return _KA.about(subject, {
            "version": KAME_VERSION, "now": now, "listed": listed, "replies": replies, "answers": replies_report(),
            "background": utility_replies_report(), "conv": _KAME_REPLY_TIMES.conv(context_id or ""), "core": _KD,
            "host": "Agent Zero", **_kame_agent_records(subject, context_id)})
    return _KA.detail(KAME_VERSION, listed, replies, replies_report(), now, utility_replies_report())


def _kame_secs(seconds) -> str:
    if seconds is None:
        return "-"
    if seconds < 60:
        return f"{seconds:.1f} s"
    m, s = divmod(int(round(seconds)), 60)
    return f"{m} min {s:02d} s"


def reply_line(agent):
    """The one line shown when the top agent's turn ends, or ``None``:
    the model(s) that answered, how many steps each, and the turn's time.
    `reply_notice`: always / switches (only when a fallback model answered) /
    never. Shown in Agent Zero's log, never in the model's history."""
    try:
        if agent is None or int(getattr(agent, "number", 0) or 0) != 0:
            return None
        context = getattr(agent, "context", None)
        with _KAME_LOCK:
            turn = _KAME_TURNS.pop(id(context), None) if context is not None else None
        if not turn or not turn["steps"] or _KAME_REPLY_NOTICE == "never":
            return None
        steps = turn["steps"]
        stand_in = any(s.get("for") for s in steps)
        if _KAME_REPLY_NOTICE == "switches" and not stand_in:
            return None
        order, counts = [], {}
        for s in steps:
            name = s["model"] + (f" for {s['for']}" if s.get("for") else "")
            if name not in counts:
                order.append(name)
                counts[name] = 0
            counts[name] += 1
        parts = [f"{name}" + (f" ({counts[name]} steps)" if counts[name] > 1 else "") for name in order]
        first = steps[0].get("first_s")
        took = time.time() - float(turn["started"])
        line = " · ".join(parts)
        tail = f"{_kame_secs(took)}" + (f" · first word {_kame_secs(first)}" if first is not None else "")
        return f"⏱ {tail} · {line}"
    except Exception:
        return None


def _kame_main_pair(identity) -> dict:
    """``provider:model`` as ``{"provider", "model"}`` (empty when the identity has no provider)."""
    text = str(identity or "")
    provider, sep, model = text.partition(":")
    return {"provider": provider, "model": model} if sep else {"provider": "", "model": text}


def replies_report() -> list:
    with _KAME_LOCK:
        rows = list(_KAME_REPLIES)
    return [dict(r) for r in reversed(rows[-12:])]


def _kame_utility_job(ctx) -> str:
    return str((ctx.get("flight") or {}).get("job") or "utility")


def _kame_note_utility_reply(identity, ctx, call_started_perf) -> None:
    """1.9.1.4 (owner, 2026-12-17): a background job answered - one row for the Utility switch's "Last replies":
    the model, the model it stood in for (the utility list), the job and its time. Display only. Never raises."""
    try:
        total = time.perf_counter() - float(call_started_perf)
        hop = _KAME_FALLBACK_HOP.get()
        origin = hop.get("origin") if hop else None
        row = {"at": time.time(), "model": _kame_model_label(identity), "name": _kame_live_name(identity),
               "for": _kame_model_label(origin) if origin else "",
               "first_s": None, "total_s": total, "job": _kame_utility_job(ctx), "task": ctx.get("aux_task") or ""}
        if origin:
            row["for_name"] = _kame_live_name(origin)
        with _KAME_LOCK:
            _KAME_UTILITY_REPLIES.append(row)
    except Exception:
        pass


def _kame_note_utility_failed(ctx, identity, reason) -> None:
    """A background job that ended without an answer: its row, refreshed (not repeated) when Agent Zero asks the
    same job of the same model again within the window, as for the chat's rows (1.8.3.1, R8). Never raises."""
    try:
        key = f"{identity}|{_kame_utility_job(ctx)}"
        now = time.time()
        with _KAME_LOCK:
            held = _KAME_UTILITY_FAILED_ROWS.get(key)
            if held is not None and now - held[0] < _KAME_FAILED_ROW_WINDOW_S:
                held[1].update({"at": now, "reason": reason})
                _KAME_UTILITY_FAILED_ROWS[key] = (now, held[1])
                return
            row = {"at": now, "model": _kame_model_label(identity), "name": _kame_live_name(identity), "for": "",
                   "first_s": None, "total_s": None, "failed": True, "reason": reason, "job": _kame_utility_job(ctx),
                   "task": ctx.get("aux_task") or ""}
            _KAME_UTILITY_REPLIES.append(row)
            _KAME_UTILITY_FAILED_ROWS[key] = (now, row)
            for old in [k for k, (at, _row) in _KAME_UTILITY_FAILED_ROWS.items()
                        if now - at >= _KAME_FAILED_ROW_WINDOW_S]:
                _KAME_UTILITY_FAILED_ROWS.pop(old, None)
    except Exception:
        pass


def utility_replies_report() -> list:
    """1.9.1.4: the background jobs' last answers, newest first (the menu shows the first four)."""
    with _KAME_LOCK:
        rows = list(_KAME_UTILITY_REPLIES)
    return [dict(r) for r in reversed(rows[-12:])]


def _kame_learn_key(identity, key, ctx, started_wall):
    """An answered attempt teaches the pacer (one dispatch in this key's window)
    and the latency tiebreak (time to the first sign for a stream, the whole
    call otherwise) - Hermes `_learn_latency` / `PACER.stamp`."""
    try:
        if _KP is not None:
            _KP.PACER.stamp(identity, key)
    except Exception:
        pass
    try:
        if _KL is None:
            return
        progress = ctx.get("progress") or {}
        if ctx.get("call_type") == "Chat":
            first = progress.get("first_text_at") or progress.get("first_sign_at")
            if not first:
                return
            sample = float(first) - float(started_wall)
        else:
            sample = time.time() - float(started_wall)
        _KL.LATENCY.record(identity, key, sample)
    except Exception:
        pass


def _kame_can_continue(owner, ctx) -> bool:
    """Hermes 1.1.1 / 1.8.2.7 stitching, where Agent Zero allows it: a chat
    stream on the Chat Completions transport (Agent Zero's default; a
    Responses-API call keeps provider state that a continuation would break),
    the stitcher and an assistant message type available, the switch on, and
    the continuation budget not spent. Otherwise the answer starts again, as
    in 1.8.1.8."""
    if _KS is None or AIMessage is None or _KAME_STREAM_STITCH_DISABLED or _KAME_STREAM_RESUME_LIMIT == 0:
        return False
    if ctx.get("call_type") != "Chat":
        return False
    if 0 < _KAME_STREAM_RESUME_LIMIT <= int(ctx.get("resumes") or 0):
        return False
    kwargs = ctx.get("kwargs") or {}
    mode = kwargs.get("a0_api_mode") or (getattr(owner, "kwargs", None) or {}).get("a0_api_mode") or ""
    if str(mode).lower().strip() in ("response", "responses", "responses_api"):
        return False
    if kwargs.get("a0_responses_function_tools") or kwargs.get("previous_response_id"):
        return False
    return True


def _kame_redrawn(ctx, seen) -> bool:
    """1.9.1.5: whether the cut answer is Agent Zero's own reply, the JSON object its agent loop asks for. Agent Zero
    draws its screen from the whole text at every chunk (``agent.py`` ``stream_callback``), so a new answer takes the
    place of the cut one, and any model may write it: the reply does not wait for the model that just failed. Joined to
    the cut one, the new JSON landed inside its open string and Agent Zero read half a message (six replies of his chat
    of 2026-12-16; ``kame_stitch`` knows a new start only by repeated words). Writing it again costs 1 to 2 s."""
    return _kame_main(ctx) and str(seen or "").lstrip().startswith(("{", "```"))


def _kame_anyone_goes_on(ctx) -> None:
    """1.9.1.9: the requests of a cut answer from here on end in a user turn, a shape every provider takes: another model
    than the one that was writing may be asked (``others_go_on``)."""
    messages = ctx.get("attempt_messages")
    if messages and len(messages) == len(ctx["messages"]) + 1:       # ends in the text so far: no user turn yet
        ctx["attempt_messages"] = messages + [HumanMessage(content=_KS.CONTINUE_INSTRUCTION)]


def _kame_walk_act(ctx, cs, cands, entries, ledger, stats, reasoning, now):
    """The core's next action over ``cands``. 1.9.1.9: with a cut plain-text answer on the screen they are its own model
    alone; once that one had its time the whole list is asked to go on with it."""
    if cs.seen and ctx.get("cut_at") is not None:
        whole = _kame_walk_candidates(entries, ledger, reasoning, bool(cs.legs))
        act = _KD.others_go_on(cs, whole, ledger, stats, now, ctx["cut_at"])
        if act is not None:
            ctx["anyone_goes_on"] = True
            _kame_anyone_goes_on(ctx)
            return act
    return _KD.next_action(cs, cands, ledger, stats, now)


def _kame_prepare_continuation(owner, ctx, identity):
    """Before an attempt: continue the answer the user already saw, or start clean."""
    ctx.pop("stitcher", None)
    ctx.pop("attempt_messages", None)
    seen = ctx.get("stitch_seen") or ""
    if not seen.strip() or not _kame_can_continue(owner, ctx):
        return
    try:
        messages = list(ctx["messages"]) + [AIMessage(content=seen.rstrip())]
        ctx["attempt_messages"] = messages
        if identity in _KAME_NO_PREFILL or ctx.get("anyone_goes_on"):
            _kame_anyone_goes_on(ctx)
        ctx["stitcher"] = _KS.Stitcher(seen)
        ctx["resumes"] = int(ctx.get("resumes") or 0) + 1
    except Exception:
        ctx.pop("stitcher", None)
        ctx.pop("attempt_messages", None)


def _kame_stitched_result(result, text):
    """Agent Zero's own result with the whole answer the user saw."""
    try:
        if isinstance(result, tuple):
            return (text,) + tuple(result[1:]) if result else (text, "")
        cls = type(result)
        if getattr(result, "mode", "") == "chat_completions" and hasattr(cls, "from_chat") \
                and not getattr(result, "function_calls", None):
            rebuilt = cls.from_chat(
                response=text, reasoning=getattr(result, "reasoning", "") or "",
                usage=getattr(result, "usage", None), input_items=getattr(result, "input_items", None),
                provider_model_key=getattr(result, "provider_model_key", "") or "",
                capability=getattr(result, "capability", None))
            if getattr(result, "history_extras", ""):
                rebuilt.history_extras = result.history_extras
            return rebuilt
        result.response = text
    except Exception:
        pass
    return result


async def _kame_finish_continuation(ctx, result):
    """A continued answer ended: show what the stitcher still held, and hand
    Agent Zero one whole answer."""
    stitcher = ctx.pop("stitcher", None)
    ctx.pop("attempt_messages", None)
    if stitcher is None:
        return result
    seen = ctx.pop("stitch_seen", "") or ""
    try:
        # 1.8.4.0 round 2 (F7): no answer at all is a cut (the next key continues); a returned answer ended
        # by itself, and a short continuation of it is text, not a repeat of the start.
        tail = stitcher.flush(cut=result is None)
        callback = ctx.get("a0_response_callback")
        if tail and callback is not None:
            await callback(tail, seen + stitcher.forwarded)
        if result is None:
            # 1.8.4.0 round 2 (R4): no answer at all is not the end of the continuation. The carousel
            # asks the next key, and that key has to continue what the user has read; with the seen
            # text dropped here it started the answer again and "Hello " then "Hello world" went to
            # the screen's chunks twice (tools/chaos.py, seed 78).
            ctx["stitch_seen"] = seen + stitcher.forwarded
            return result
        _kame_event("stitch", ctx.get("identity", ""),
                    reason=f"cut answer continued ({stitcher.mode or 'new'}), shown once")
        return _kame_stitched_result(result, seen + stitcher.forwarded)
    except Exception:
        return result


_KAME_QUIET_SEEDED = set()


def _kame_seed_quiet(identity) -> None:
    """v1.8.4.3 (A4): once per model per process, the quiet bound learns the longest quiet of the answered
    watched replies already in calls.jsonl, as the first-word times are learned (``kame_model_health``)."""
    if _KH is None or _KJ is None or identity in _KAME_QUIET_SEEDED:
        return
    _KAME_QUIET_SEEDED.add(identity)
    try:
        history = getattr(_KJ, "quiet_history", None)
        samples = (history() or {}).get(identity) if history is not None else None
        if samples:
            _KH.HEDGE_TRACKER.seed_quiet(identity, samples)
    except Exception:
        pass


def _kame_learn_quiet(ctx, race, leg, entry) -> None:
    """v1.8.4.3 (A4), on the walk: the winner's longest quiet before its first visible token is its model's quiet
    sample, when it showed at least two working tokens first (one odd reply never moves the bound). The reply's row
    carries it (``ms_longest_quiet``). Never raises."""
    try:
        if _KH is not None and race.pre_visible.get(leg, 0) >= 2 and leg in race.max_gap:
            gap = race.max_gap[leg]
            _KH.HEDGE_TRACKER.record_quiet(entry, gap)
            ctx["quiet_longest"] = gap
    except Exception:
        pass


def _kame_watch_finish(ctx, race, winner, identity, stream, reasoning) -> None:
    """v1.8.4.3 (A4): what a watched race learns and says once its answering leg is known. Never raises.

    * the winner's longest quiet before its first visible token is the model's quiet sample (when it showed at
      least two working tokens first - one odd reply never moves the bound);
    * a cut leg that HAD worked teaches its own first sign, uncensored (a stalled leg had a normal first word;
      the censored bound ``_kame_race_learn`` gives a silent leg would be false data for it);
    * a rescue leg that answered first is counted and said."""
    try:
        if _KH is None:
            return
        entry = race.cross_legs.get(winner)
        pool = entry["identity"] if entry else identity
        if race.pre_visible.get(winner, 0) >= 2 and winner in race.max_gap:
            gap = race.max_gap[winner]
            _KH.HEDGE_TRACKER.record_quiet(pool, gap)
            ctx["quiet_longest"] = gap
        if stream:
            for leg, first in race.first_work.items():
                if leg == winner:
                    continue
                other = race.cross_legs.get(leg)
                _KH.HEDGE_TRACKER.record_latency(other["identity"] if other else identity,
                                                 max(0.0, first - race.started[leg]),
                                                 stream=True, reasoning=reasoning)
        if winner in race.rescue_legs:
            ctx["rescued"] = True
            _kame_ledger("rescue_won")
            _kame_event("model_switch" if entry else "backup", identity,
                        reason=f"the rescue answered first, {time.monotonic() - race.started[0]:.1f}s after the "
                               "first request - the quiet one was cut")
    except Exception:
        pass


def _kame_leg_said_busy(race, leg) -> bool:
    """1.9.0.6: did this leg end refused BUSY by the provider (a 5xx, overloaded)? A 429 is not. Never raises."""
    try:
        task = race.tasks.get(leg)
        if task is None or not task.done() or task.cancelled():
            return False
        exc = task.exception()
        if exc is None:
            return False
        cause = exc.cause if isinstance(exc, _KameSwitchModel) else exc
        if cause is None or isinstance(cause, (asyncio.CancelledError, _KameSwitchModel)):
            return False
        _delay, kind, status = _classify_error(cause)
        return bool(_kame_busy_failure("", None, kind, status))
    except Exception:
        return False


def _kame_cross_won(ctx, identity, race):
    """The next model of the list answered first (D12): name it, leave the slow
    model alone like a busy one so the next replies go straight on."""
    entry = race.cross_legs.get(race.winner) or {}
    ctx["answered_by"] = entry.get("identity")
    # 1.8.3.1 (review R14): the next model leads the race - the chat's line says who answers instead
    if entry.get("identity"):
        _kame_say(ctx, "standin", model=_kame_live_name(identity), other=_kame_live_name(entry["identity"]))
    rescued = race.winner in race.rescue_legs      # 1.8.4.3 (A4): the home model stopped mid-thought, it is not busy
    # 1.8.4.3 (review 5): only a rescue of a HOME leg says the home model is not busy; a rescue of a raced-in leg
    # won after the home model had lost to it, as in any cross win
    quiet_was_home = rescued and race.provisional not in race.cross_legs
    # 1.9.0.4 (R3, review): a faster model of the list joins at ITS usual first word, so it often answers while this
    # model is still inside its own usual time. That is not this model being slow: no busy window, no failure in its
    # record (two would leave it "remembered failing" and move every later reply off the model the user put first).
    won_at = time.monotonic() - race.started[0]
    _late = ctx.get("kame_home_late")
    # 1.9.0.6: "beaten inside its usual time" is about a model still thinking, never one whose own leg said busy
    _home_busy = any(_kame_leg_said_busy(race, leg) for leg in list(race.tasks)
                     if leg not in race.cross_legs and leg != race.winner)
    beaten_early = bool(
        not rescued and not _home_busy and not ctx.get("probe_primary") and not ctx.get("probe_risky")
        and not (race.busy_cross and entry.get("identity") == race.busy_cross)
        and isinstance(_late, tuple) and _late[0] == identity and won_at < float(_late[1]))
    if not ctx.get("probe_primary") and not quiet_was_home and not beaten_early:
        # 1.8.2.9 (E2): losing the START probe is not proof the model is still busy.
        _kame_note_busy(identity, call_id=ctx.get("kame_call_id"))
    def _at_start(other):
        return any(_kame_names_match(other.get("identity", ""), e["identity"])
                   for e, _at in (ctx.get("probe_cross") or []))

    def _failed(leg):
        # 1.9.0.6: a leg that FAILED is noted busy only when it failed busy (503): a 429 is not busy (1.8.4.2 L1).
        # Leaving the 503 out too (the first fix) forgot every busy model of a walk, and each reply of a storm walked
        # the list again from the top (Hermes fake-provider comparison: 5-10 s a reply, 2 s in 1.9.0.5).
        task = race.tasks.get(leg)
        try:
            if task is None or not task.done() or task.cancelled() or task.exception() is None:
                return False
            return not _kame_leg_said_busy(race, leg)
        except Exception:
            return False

    for leg, other in race.cross_legs.items():   # raced in before the winner and still silent
        # 1.8.4.3 (6.35): a rescue leg that lost was asked late and says nothing about its model; a leg that
        # worked was not silent
        if (leg != race.winner and leg not in race.rescue_legs and leg not in race.first_work
                and not _failed(leg)
                and leg not in race.kept     # v1.9.0.2 (A11): a second look is its judge's to note
                # v1.9.0.2 (A11): the second look won; the model the reply started on was asked at the same instant
                and not (race.is_retest(race.winner) and _at_start(other))
                and not race.progress.get(leg, {}).get("first_sign_at")
                # 1.9.0.6: "beaten early" spares the reply's own model; a raced model that said busy is busy
                and (not beaten_early or _kame_leg_said_busy(race, leg))):
            _kame_note_busy(other["identity"], call_id=ctx.get("kame_call_id"))
    why = ("stopped mid-thought" if rescued else
           "faster" if beaten_early else
           "your model said it is busy" if (race.busy_cross and entry.get("identity") == race.busy_cross) else
           "your best model keeps failing" if ctx.get("probe_risky") else
           "your provider is busy" if ctx.get("probe_primary") else "slower than usual")
    with _KAME_LOCK:
        _KAME_SPEED_STATS["model_switches"] = _KAME_SPEED_STATS.get("model_switches", 0) + 1
        _KAME_LAST_MODEL_SWITCH.update({"from": identity, "to": entry.get("label", ""),
                                        "reason": f"{why}: raced", "at": time.time()})
    if rescued:
        return                  # the rescue's own words were said when it won (_kame_watch_finish)
    if beaten_early:
        _kame_event("model_switch", identity,
                    reason=f"{entry.get('label', 'the next model')} answered first, "
                           f"{_fmt_duration(won_at)} after the request - inside {_kame_model_label(identity)}'s "
                           "usual time, so it is not marked slow")
        return
    _kame_event("model_switch", identity,
                reason=f"{why}: {entry.get('label', 'the next model')} answered first, "
                       f"{_fmt_duration(time.monotonic() - race.started[0])} after the request")


def _kame_race_learn(ctx, race, winner, stream, reasoning):
    """Teach the latency tracker: the winner's time to first sign (stream) or to
    the answer, and every cut leg as a lower bound (censored)."""
    if _KH is None:
        return
    try:
        identity = ctx["identity"]
        now = time.monotonic()
        w_started = race.started[winner]
        first = race.progress[winner].get("first_sign_at")
        if stream and first:
            took = max(0.0, first - (time.time() - (now - w_started)))
        else:
            took = now - w_started
        _KH.HEDGE_TRACKER.record_latency(identity, took, stream=stream, reasoning=reasoning)
        if stream and first and winner not in race.rescue_legs:
            # 1.9.0.4 (R1): a rescue's first word is the quiet leg's, not this model's
            _kame_remember_first_word(ctx, identity, reasoning, took)
        if race.burst:
            return  # legs asked together started at once: a loser says nothing new
        for leg, started in race.started.items():
            if leg == winner or leg in race.first_work:
                continue       # 1.8.4.3: a cut leg that had worked taught its own first sign (_kame_watch_finish)
            else:
                # A cut leg was slower than the winner's FIRST SIGN, not than
                # its whole answer: the lower bound is taken at the cut.
                cut_at = race.claim_at if race.claim_at is not None else now
                if race.provisional_at is not None and started <= race.provisional_at:
                    cut_at = race.provisional_at   # 1.8.4.3 (review 3): cut when a thought showed, not at the claim
                bound = max(0.0, cut_at - started)
                # Only a real lower bound: a backup cut 0.1 s after it started
                # says nothing about a model the winner needed 0.3 s for, and
                # stored as a sample it would pull the trigger down (second review N3).
                if bound >= took * 0.95:   # started with the winner (clock noise aside)
                    _KH.HEDGE_TRACKER.record_latency(identity, bound, stream=stream,
                                                     reasoning=reasoning, censored=True)
    except Exception:
        pass


def _kame_fallback_model(owner, entry):
    """A model instance for one list entry, built by Agent Zero's own factory."""
    cache_key = (entry["provider"], entry["name"], entry.get("api_base", ""))
    model = _KAME_FALLBACK_MODEL_CACHE.get(cache_key)
    if model is not None:
        return model
    import models as _models  # Agent Zero's module; never imported at load time
    base_conf = getattr(owner, "a0_model_conf", None)
    mc = _models.ModelConfig(
        type=_models.ModelType.CHAT, provider=entry["provider"], name=entry["name"],
        api_base=entry.get("api_base", "") or "",
        ctx_length=int(getattr(base_conf, "ctx_length", 0) or 0),
        vision=bool(getattr(base_conf, "vision", False)),
    )
    model = _models.get_chat_model(entry["provider"], entry["name"], model_config=mc, **mc.build_kwargs())
    _KAME_FALLBACK_MODEL_CACHE[cache_key] = model
    return model


def _kame_identity_of(model) -> str:
    """The pool identity KAME's wrapper gives this model (``provider:model_name``)."""
    conf = getattr(model, "a0_model_conf", None)
    provider = (getattr(conf, "provider", "") if conf is not None else "") or "unknown"
    return f"{str(provider).lower()}:{(getattr(model, 'model_name', '') or 'unknown').lower()}"


#: v1.8.2.8 (Hermes decisions/0028). A busy provider: failures of these kinds
#: on two different keys in one call, or a throttle resting its key this short.
_KAME_PROVIDER_TIMEOUT_STATUSES = frozenset({408, 499, 504, 524})
_KAME_BUSY_FIRST_S = 30.0
_KAME_BUSY_MAX_S = 300.0
_KAME_BUSY_UNTIL = {}
_KAME_BUSY_WINDOW = {}
_KAME_BUSY_KIND = {}      # identity -> "busy" (the provider said so) or "slow" (no first word)
#: "Automatic" switch: about three times the usual first word, within these.
_KAME_AUTO_SWITCH_MIN_S = 6.0
_KAME_AUTO_SWITCH_MAX_S = 20.0
_KAME_AUTO_SWITCH_COLD_S = 10.0


def _kame_lane_switch_on(ctx) -> bool:
    """1.9.0.9: the lane's own switch. The chat follows "Fallback" (``model_switch``); the utility lane its own
    switch (``utility_fallback``, read in ``_kame_lane_list``). "Ignore my fallback list" stops both."""
    if _kame_lane(ctx) == LANE_MAIN:
        return _kame_switch_on()
    return _KAME_UTILITY_FALLBACK and not _KAME_NO_MODEL_FALLBACK


def _kame_switch_on() -> bool:
    if _KAME_MODEL_SWITCH == "never" or _KAME_NO_MODEL_FALLBACK:
        return False
    return _KAME_MODEL_SWITCH == "auto" or _KAME_FAILOVER_AFTER_S > 0


def _kame_switch_threshold(identity, ctx=None) -> float:
    """Seconds of the user's wait after which the next model answers; 0 = never."""
    if _KAME_MODEL_SWITCH == "never":
        return 0.0
    if _KAME_MODEL_SWITCH == "timed":
        return float(_KAME_FAILOVER_AFTER_S)
    if ctx:
        reasoning = _kame_reasoning_call(ctx)
    else:
        try:
            reasoning = bool(_KH and _KH.reasoning_model(str(identity).split(":", 1)[-1], None))
        except Exception:
            reasoning = False
    stats = _kame_first_word_stats(identity, reasoning)
    if not stats:
        return _KAME_AUTO_SWITCH_COLD_S
    return float(min(_KAME_AUTO_SWITCH_MAX_S, max(_KAME_AUTO_SWITCH_MIN_S, 3.0 * stats[0])))


def _kame_busy_failure(identity, key, kind, status=None) -> bool:
    """The PROVIDER says it is busy: a 5xx / "overloaded", or a timeout it
    answered with itself (408 / 499 / 504 / 524). Not a cut on our side (KAME's
    first-token wait, a client timeout - review H2) and not a throttle, which
    can be one key's own quota (review M5)."""
    if kind == "server":
        return True
    if kind == "timeout":
        try:
            return int(status) in _KAME_PROVIDER_TIMEOUT_STATUSES
        except (TypeError, ValueError):
            return False
    return False


def _kame_note_busy(identity, first=None, ceiling=None, kind="busy", call_id=None) -> None:
    """Open, or double, the busy (or slow) window. It doubles when the model is caught
    again within one window of the last one ending, not only 30 s.

    1.8.4.2 (S1b): every such proof is also a failure of that model in the remembered record
    (``kame_model_health``), once per call (``call_id``)."""
    _kame_health_note(identity, False, call_id)
    first = _KAME_BUSY_FIRST_S if first is None else first
    ceiling = _KAME_BUSY_MAX_S if ceiling is None else ceiling
    now = time.time()
    with _KAME_LOCK:
        until = _KAME_BUSY_UNTIL.get(identity, 0.0)
        window = _KAME_BUSY_WINDOW.get(identity, 0.0)
        window = min(ceiling, max(first, window * 2.0)) \
            if (window and now < until + max(_KAME_BUSY_FIRST_S, window)) else first
        _KAME_BUSY_WINDOW[identity] = window
        _KAME_BUSY_UNTIL[identity] = now + window
        _KAME_BUSY_KIND[identity] = kind    # 1.8.2.9: the page says busy or slow
        # 1.8.2.9: the failure that proves a model busy is its last ask; it is asked again
        # on the probe clock (`_KAME_PROBE_EVERY_S`), not once per key round trip.
        _KAME_PROBED_AT[identity] = now


def _kame_stamp_item(progress, visible) -> None:
    """v1.9.0.1 (A14): the host handed KAME an item (a delta, even an empty one): the stream is alive. ``visible``
    is text the user can read; the first one arms the answer watch, every item after it moves its deadline."""
    now = time.monotonic()
    progress["last_item_at"] = now
    if visible and progress.get("visible_at") is None:
        progress["visible_at"] = now
    watch = progress.get("answer_watch")
    if watch is not None and progress.get("visible_at") is not None:
        try:
            cm, quiet_s, loop = watch
            cm.reschedule(loop.time() + quiet_s)
        except Exception:
            pass


class _KameAnswerQuiet(ConnectionError):
    """v1.9.0.1 (A14): KAME cut an answer that had shown text and then said nothing for the quiet limit. A
    ``ConnectionError`` on purpose: classified as a timeout and continued as a connection the provider dropped."""


def _kame_looks_local(base) -> bool:
    """A model that runs on this machine (a long prefill or a slow CPU is not a stall)."""
    base = str(base or "").lower()
    return any(mark in base for mark in ("localhost", "127.0.0.1", "0.0.0.0", "[::1]", "host.docker.internal"))


def _kame_answer_quiet_for(owner, ctx) -> float:
    """v1.9.0.1 (A14): seconds an answer that has begun may stay silent before KAME cuts it, or 0 - no watch.

    A chat stream only (not a background job, not a request Agent Zero reads as one answer), never a model that
    runs on this machine. Never raises."""
    try:
        if ctx.get("call_type") != "Chat" or ctx.get("aux_task") is not None or _KAME_CAROUSEL_DISABLED:
            return 0.0
        if _kame_looks_local(_kame_api_base(owner, ctx)):
            return 0.0
        return _kame_answer_quiet_s()
    except Exception:
        return 0.0


async def _kame_with_answer_watch(owner, ctx, make_attempt, shown=False):
    """v1.9.0.1 (A14, R4): run one attempt; once its answer has begun (the first visible text) and nothing arrives
    for the quiet limit, cut the attempt and raise ``_KameAnswerQuiet``, which the walk judges as a timeout and
    continues through the mid-answer path (what the user read stays, the next request carries on from it).

    1.9.0.7: the walk reads the winning leg's answer through this watch (``make_attempt`` returns the leg's task),
    with ``shown`` True: the win was the first visible text, so the deadline is armed at once from the last item.
    The deadline is ``asyncio.timeout``, moved by every item the host hands to KAME (``_kame_stamp_item``). F1: ANY
    item stamps the clock - a word, a thought, an empty delta. Without a watch the attempt is simply awaited."""
    quiet_s = _kame_answer_quiet_for(owner, ctx)
    if quiet_s <= 0.0 or not hasattr(asyncio, "timeout"):
        # review (2026-11-14): ``asyncio.timeout`` is Python 3.11+; on an older Python the watch steps aside
        return await make_attempt()
    progress = ctx["progress"]
    if not shown:
        progress["visible_at"] = None
        progress["last_item_at"] = None
    cm = None
    try:
        async with asyncio.timeout(None) as cm:
            loop = asyncio.get_running_loop()
            progress["answer_watch"] = (cm, quiet_s, loop)
            if shown and progress.get("visible_at") is not None:
                last = progress.get("last_item_at") or progress["visible_at"]
                cm.reschedule(loop.time() + max(0.0, quiet_s - (time.monotonic() - last)))
            return await make_attempt()
    except TimeoutError:
        if cm is not None and cm.expired():
            raise _KameAnswerQuiet(f"KAME: read timed out - the answer was silent for {quiet_s:.0f}s after it "
                                   "had begun; cut, to be continued")
        raise
    finally:
        progress.pop("answer_watch", None)


#: 1.9.0.6 (Hermes failures/0034, the owner's test of 2026-11-24): the words a provider uses for a refusal of the
#: payload itself. Google: "The query-per-second (QPS) limit for identical or near-identical request payloads has been
#: exceeded" - on every key and every model of the account. Rotating into it renewed it: one Hermes reply sent 184
#: copies of the same request in two minutes and never answered.
_KAME_IDENTICAL_PAYLOAD_WORDS = (
    "identical or near-identical request",
    "near-identical request",
    "identical request payload",
    "duplicate request payload",
)


def _kame_is_identical_refusal(exc) -> bool:
    try:
        low = f"{exc} {getattr(exc, 'message', '') or ''}".lower()
    except Exception:
        return False
    return any(w in low for w in _KAME_IDENTICAL_PAYLOAD_WORDS)


def _kame_entry_usable(identity, keys) -> bool:
    if not keys:
        return True  # one key or none: Agent Zero calls it as it is
    if _pool_has_ready_key(identity, keys):
        return True
    eta = _next_recovery_seconds(identity, keys)
    if eta is None:
        # never tried: every key is ready
        with _KAME_LOCK:
            known = identity in _KAME_KEY_HEALTH
        return not known
    return eta <= max(_KAME_HOP_BOUND_MIN_S, _kame_switch_threshold(identity))


#: The Agent Zero methods a conversation turn is made from, and the ones a
#: background job is. A utility call or the chat compactor may stream too
#: (`call_utility_model(callback=...)`, `_chat_compaction`), so streaming alone
#: does not make a call the conversation (review 2026-10-17, M4).
_KAME_CHAT_FRAMES = frozenset({"call_chat_model", "call_chat_model_turn"})
_KAME_BACKGROUND_FRAMES = frozenset({"call_utility_model", "summarize_messages", "summarize",
                                     "compact_chat", "_compact_single_pass", "_compact_large_history"})


_KAME_RACED_MAIN = contextvars.ContextVar("kame_raced_main", default=False)


def _kame_is_main_chat(stream) -> bool:
    """Whether the running call is the conversation itself (Agent Zero's
    `call_chat_model` / `call_chat_model_turn` on the stack, nearest wins)."""
    if not stream or "Compress" in (_KAME_CALL_CONTEXT.get() or ""):
        return False
    if _KAME_RACED_MAIN.get():
        return True   # review R6: a next model racing the reply runs in its own task
    try:
        import sys as _sys
        frame = _sys._getframe(1)
    except Exception:
        return bool(stream)
    depth = 0
    while frame is not None and depth < 60:
        name = frame.f_code.co_name
        if name in _KAME_CHAT_FRAMES:
            return True
        if name in _KAME_BACKGROUND_FRAMES:
            return False
        frame = frame.f_back
        depth += 1
    return False


def _kame_main(ctx) -> bool:
    return bool(ctx.get("main_chat", ctx.get("call_type") == "Chat"))


def _kame_slot_identity(slot) -> str:
    """``provider:name`` (lower case) of one `_model_config` slot dict, ``""`` when it names no model."""
    if not isinstance(slot, dict):
        return ""
    provider, name = str(slot.get("provider") or "").strip(), str(slot.get("name") or "").strip()
    return f"{provider}:{name}".lower() if provider and name else ""


def _kame_main_model_entry(agent):
    """1.8.3.1 (D1): the MAIN model - the chat slot of the preset Agent Zero has configured for the
    chat's scope - as an entry ``_kame_fallback_model`` accepts (``provider``, ``name``, ``api_base``,
    ``label``, ``identity``), or ``None`` when the seam names nothing.

    Read from Agent Zero's own resolver (`plugins._model_config.helpers.model_config`, v2.12 and
    later), never from its files. The entry is the user's own words (the model he configured), so
    KAME never builds a model nobody wrote. Raises when the seam is absent: the caller treats that
    as "no main model known" - the 1.8.2.9 order, never a silent loss of the fallback list."""
    import importlib
    mc = importlib.import_module("plugins._model_config.helpers.model_config")
    if hasattr(mc, "get_config"):
        slot = (mc.get_config(agent) or {}).get("chat_model")
    else:
        preset = mc.resolve_preset(mc.get_configured_preset_name(agent))
        slot = (preset or {}).get("chat")
    identity = _kame_slot_identity(slot)
    if not identity:
        return None
    provider, name = str(slot["provider"]).strip().lower(), str(slot["name"]).strip()
    return {"provider": provider, "name": name, "api_base": str(slot.get("api_base") or "").strip(),
            "label": f"{provider}/{name}", "identity": identity}


def _kame_main_entry(ctx):
    """1.8.3.1 (D1): the main model for THIS reply, read once (kept on ``ctx``) and only for the
    conversation, only when there is a list to walk. ``None`` for a background job, with no list, with
    no Agent Zero on the stack (a CLI run, a test) and where the seam is absent, fails or names no
    model. Settled where the reply starts, with its chat on the stack (`_kame_note_call`)."""
    if not _kame_main(ctx) or not _kame_lane_list(ctx):
        return None
    if "main_entry" in ctx:
        return ctx["main_entry"]
    entry = None
    try:
        agent = _kame_frame_agent()
        if agent is not None:
            entry = _kame_main_model_entry(agent)
    except Exception:
        entry = None
    ctx["main_entry"] = entry
    return entry


def _kame_ladder_after(ctx, identity=None) -> list:
    """1.8.3.1 (D1): the entries that may answer a reply that STARTED on ``identity`` (default: this
    call's model), in order: the main model first, then KAME's list in the user's order; the model in
    use and duplicates (``_kame_names_match``) removed. ``[]`` with no list. A background job has the
    list alone: it has no main model to go back to. Every place that used "the list" - the hand-over, the
    race of the next model, the widen, the start probe, the circle back - walks this."""
    return _kame_prefer_not_risky(_kame_ladder_raw(ctx, identity))   # 1.8.4.2 (S1d): not failing first


#: 1.9.0.6 (issue #1, a user's llama.cpp): providers that run a model on the user's own machine. Twin of
#: Hermes' ``core/fallback_chain.LOCAL_PROVIDERS``.
_KAME_LOCAL_PROVIDERS = frozenset({"ollama", "llama_cpp", "llamacpp", "llama.cpp", "llama-cpp", "lmstudio",
                                   "lm_studio", "lm-studio", "vllm", "sglang", "localai", "koboldcpp", "tabbyapi",
                                   "oobabooga", "text-generation-webui", "jan", "gpt4all", "mlx", "local"})
_KAME_PRIVATE_HOST = re.compile(r"://(localhost|127\.|0\.0\.0\.0|\[::1\]|host\.docker\.internal|10\.|192\.168\.|"
                                r"172\.(1[6-9]|2\d|3[01])\.|[^/:]+\.local\b)", re.I)


def _kame_entry_is_local(entry) -> bool:
    """1.9.0.6 (issue #1): a model served on the user's own machine or network. It has no key to rotate and
    no rate limit, and a request it was not expecting can make the server load another model for minutes:
    KAME never moves a reply to one the user did not put in the fallback list."""
    try:
        if str((entry or {}).get("provider") or "").strip().lower() in _KAME_LOCAL_PROVIDERS:
            return True
        return bool(_KAME_PRIVATE_HOST.search(str((entry or {}).get("api_base") or "")))
    except Exception:
        return False


def _kame_ladder(ctx, identity=None) -> list:
    """``[origin] + _kame_ladder_after(...)`` as identities (the twin of Hermes' ``ladder``)."""
    origin = identity or ctx.get("identity") or ""
    return ([origin] if origin else []) + [e["identity"] for e in _kame_ladder_after(ctx, origin)]


def _kame_ladder_raw(ctx, identity=None) -> list:
    """``_kame_ladder_after`` in the user's own order, before the models remembered as failing are moved back."""
    lane_list = _kame_lane_list(ctx)      # 1.9.0.9 (P17): this call's lane only, never another lane's list
    if not lane_list:
        return []
    origin = identity or ctx.get("identity") or ""
    main = _kame_main_entry(ctx)
    if main and _kame_entry_is_local(main):
        # 1.9.0.6 (issue #1): a local main model is a switch target only when the user wrote it in the list
        # (then it comes from the list below, in the user's order).
        main = None
    # 1.8.3.1 (review R7): inside a ladder hop, a model this reply already left (the model it started on and
    # every entry the walk tried before this one) is not a candidate again - like Hermes' `after()`.
    hop = _KAME_FALLBACK_HOP.get()
    visited = list((hop or {}).get("visited") or [])
    out = []
    for entry in ([main] if main else []) + list(lane_list):
        if _kame_names_match(entry["identity"], origin):
            continue
        if _kame_is_missing(entry["identity"]):      # 1.9.0.6 (0019 A6): a 404 in the last 6 h
            continue
        if any(_kame_names_match(entry["identity"], v) for v in visited):
            continue
        if any(_kame_names_match(entry["identity"], e["identity"]) for e in out):
            continue
        # 1.8.4.2 (L1): a model whose race leg was refused busy in this very reply is not handed the same reply
        if any(_kame_names_match(entry["identity"], b) for b in (ctx.get("leg_busy") or ())):
            continue
        # 1.9.0.7 (A2): a model that refused this very request (a 400, a 404 ...) is not asked it again
        if any(_kame_names_match(entry["identity"], b) for b in (ctx.get("refused_here") or ())):
            continue
        out.append(entry)
    return out


# --- v1.8.2.9 (E7): background jobs get a budget ----------------------------------------

class KameAuxTimeout(TimeoutError):
    """A background job (chat naming, memory, compression ...) used up its budget. Agent Zero
    catches every such call and goes on without it; the keys are kept for the chat."""


_KAB = _kame_optional("kame_aux")
_KAME_AUX_UNBOUNDED = False            # KAME_AUX_UNBOUNDED=1 brings 1.8.2.8 back
_KAME_AUX_MEMO = {}                    # (identity, class) -> wall time until which a stopped job answers "stopped"
_KAME_AUX_STOPPED = collections.Counter()   # task -> jobs stopped, for the readout


def set_aux_unbounded(raw) -> None:
    """KAME_AUX_UNBOUNDED=1 (environment): background calls wait like the chat, as in 1.8.2.8."""
    global _KAME_AUX_UNBOUNDED
    flag = _kame_flag(raw)
    if flag is not None:
        _KAME_AUX_UNBOUNDED = flag


#: Agent Zero's own jobs by the function that makes the call (nearest frame wins).
_KAME_AUX_FRAMES = {
    "generate_name": "title_generation", "change_name": "title_generation",
    "search_memories": "memory_recall",
    "_extract_search_keywords": "memory_consolidation",
    "_analyze_memory_consolidation": "memory_consolidation",
    "summarize_messages": "compression", "summarize": "compression",
    "_compact_single_pass": "compression", "_compact_large_history": "compression",
    "_kame_summarize_messages": "compression", "_kame_bulk_summarize": "compression",
    "document_qa": "document_query", "_answer_questions_from_content": "document_query",
    "_run_check": "infection_check",
}
#: `memorize` exists in two extensions; the module that holds it says which job it is.
_KAME_AUX_MEMORIZE = {"_50_memorize_fragments": "memorize_fragments",
                      "_51_memorize_solutions": "memorize_solutions"}


def _kame_aux_task():
    """``(task, known)`` of the background call running now, read from the call stack the same way
    `_kame_is_main_chat` reads it. A job nobody recognises is ``("utility", False)``: it is NOT
    budgeted (review H2) - only the frames of the table were read and are known to catch the
    stop; an agent tool, a mail handler or a third-party plugin may not, and would end a turn."""
    try:
        import sys as _sys
        frame = _sys._getframe(1)
    except Exception:
        return "utility", False
    depth = 0
    while frame is not None and depth < 80:
        name = frame.f_code.co_name
        task = _KAME_AUX_FRAMES.get(name)
        if task:
            return task, True
        if name == "memorize":
            where = f"{frame.f_globals.get('__name__', '')} {frame.f_code.co_filename}"
            for stem, job in _KAME_AUX_MEMORIZE.items():
                if stem in where:
                    return job, True
        frame = frame.f_back
        depth += 1
    if "Compress" in (_KAME_CALL_CONTEXT.get() or ""):
        return "compression", True
    return "utility", False


class _KameAux:
    """What one background call has spent: requests and seconds."""

    def __init__(self, budget, task, known):
        self.budget, self.task, self.known = budget, task, known
        self.started = time.monotonic()
        self.requests = 0           # the requests that count toward a cosmetic job's cap
        self.sent = 0               # the requests really sent, for the words (review N2)
        self.round_at = self.started    # when the job's latest pass over the keys began (review N6)
        self.paced = False
        self.busy_last = False      # review H1: the last attempt ended on the provider's "busy"

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def remaining(self) -> float:
        return max(0.0, self.budget.total_s - self.elapsed())

    def spent(self) -> bool:
        # review N6: an important job is bounded by TIME (total_s), not by a count of requests or of
        # waits; only chat naming keeps its few requests
        capped = self.budget.klass == "cosmetic" and self.requests >= self.budget.max_requests
        return capped or self.elapsed() >= self.budget.total_s


def _kame_aux_begin(ctx):
    """The budget of this call, or ``None`` for the chat, for ``KAME_AUX_UNBOUNDED``, when the
    module is missing and for a job the stack does not name (review H2). Sets ``ctx["aux_task"]``
    and ``ctx["aux_known"]`` for every background call, and ``ctx["aux"]`` for a budgeted one."""
    if _KAME_AUX_UNBOUNDED or _KAB is None or _KAME_CAROUSEL_DISABLED or _kame_main(ctx):
        return None
    task, known = _kame_aux_task()
    ctx["aux_task"], ctx["aux_known"] = task, known
    if known:
        _KAME_TASK.set(task)
        if isinstance(ctx.get("flight"), dict):
            ctx["flight"]["task"] = task
    if not known:
        return None     # review H2: a job nobody vetted keeps the 1.8.2.8 wait (no budget, still no backups)
    budget = _KAB.budget_for(task, known, None, _KAME_MAX_TOTAL_WAIT_S)
    hop = _KAME_FALLBACK_HOP.get()
    carried = hop.get("aux") if hop else None
    if carried:     # a stopped job asking the list: what is left of the same budget
        budget = _KAB.Budget(budget.klass, max(_KAB.FLOOR_S, float(carried["deadline"]) - time.monotonic()),
                             max(1, int(carried["requests"])), budget.may_wait)
    aux = _KameAux(budget, task, known)
    ctx["aux"] = budget
    return aux


async def _kame_aux_stop(owner, ctx, aux, identity, memo=True, rest=False):
    """A background job is over budget: say so and raise `KameAuxTimeout`. 1.9.0.7: an important job walked the
    list inside its own call already (``_kame_walk_entries``, A5), so the stop is the end. The stop is remembered
    for 30 s (the next call of the same class is turned away without a request). An important job writes that memo
    only when the stop found every key resting past what was left of its budget (``rest``, review N1/H1): a busy
    provider or a spent request count says nothing about the keys, and the next important job must be asked."""
    klass = aux.budget.klass
    elapsed = aux.elapsed()
    if memo:
        if rest or klass != "important":
            _KAME_AUX_MEMO[(identity, klass)] = time.time() + _KAB.MEMO_S
        with _KAME_LOCK:
            _KAME_AUX_STOPPED[aux.task] += 1
        _kame_event("gave_up", identity, reason=(
            f"background job {aux.task} stopped after {aux.sent} tries in {int(elapsed)}s - "
            "its keys are kept for your chat"))
    raise KameAuxTimeout(_KAB.stop_message(aux.task, _kame_model_label(identity), aux.sent, elapsed))


# --- v1.8.2.9 (E8): where the quota went -------------------------------------------------

_KAME_REQUESTS = {}          # hour -> {identity: [main, side]}
_KAME_REQUEST_TASKS = {}     # hour -> {(identity, task): n}   (background requests only)


def _kame_count_request(ctx, identity=None, now=None) -> None:
    """One request sent to a model, counted as the chat's (`main`) or a background job's (`side`).
    Counts only; never a key, a prompt or an answer. Never raises."""
    try:
        now = time.time() if now is None else now
        identity = identity or ctx.get("identity") or ""
        _kame_life("sent", identity)     # 1.8.4.0 (E6): the same request, counted per hour
        main = _kame_main(ctx)
        task = ctx.get("aux_task") or ("chat" if main else "utility")
        hour = int(now // 3600)
        with _KAME_LOCK:
            row = _KAME_REQUESTS.setdefault(hour, {}).setdefault(identity, [0, 0])
            row[0 if main else 1] += 1
            if not main:
                tasks = _KAME_REQUEST_TASKS.setdefault(hour, {})
                tasks[(identity, task)] = tasks.get((identity, task), 0) + 1
            for table in (_KAME_REQUESTS, _KAME_REQUEST_TASKS):
                for old in [h for h in table if h < hour - 24]:
                    table.pop(old, None)
    except Exception:
        pass


def quota_use_view(now=None) -> dict:
    """The last 24 hours of requests per model: ``{since, models: {identity: {main, side, tasks}},
    stopped, suggestion}`` (the Hermes `quota_use` shape)."""
    now = time.time() if now is None else now
    horizon = now - 24 * 3600.0
    models = {}
    with _KAME_LOCK:
        for hour, rows in _KAME_REQUESTS.items():
            if (hour + 1) * 3600 <= horizon:
                continue
            for identity, (main, side) in rows.items():
                row = models.setdefault(identity, {"main": 0, "side": 0, "tasks": {}})
                row["main"] += main
                row["side"] += side
        for hour, rows in _KAME_REQUEST_TASKS.items():
            if (hour + 1) * 3600 <= horizon:
                continue
            for (identity, task), n in rows.items():
                row = models.setdefault(identity, {"main": 0, "side": 0, "tasks": {}})
                row["tasks"][task] = row["tasks"].get(task, 0) + n
        stopped = {task: n for task, n in _KAME_AUX_STOPPED.items() if n}
    since = max(_KAME_STARTED_AT, horizon)
    return {"since": since, "models": models, "stopped": stopped,
            "suggestion": _kame_quota_suggestion(models, since)}


def _kame_quota_suggestion(models, since):
    """One read-only sentence, or ``None`` (see `kame_aux.suggest`). The best model is the one that
    has both chat and background requests; the model named is always one of the owner's own list."""
    try:
        if _KAB is None or not _KAME_FALLBACK_MODELS:
            return None
        ranked = sorted((row["side"], ident) for ident, row in models.items()
                        if row.get("main") and row.get("side"))
        if not ranked:
            return None
        primary = ranked[-1][1]
        chain = [e["identity"] for e in _KAME_FALLBACK_MODELS]
        return _KAB.suggest(models, primary, chain, lambda ident: _kame_model_label(ident), since)
    except Exception:
        return None


#: v1.8.2.7 (Hermes 1.8.2.6 "still waiting"): every call KAME is running, so
#: the panel can say which job has been waiting, on which model, for how long,
#: and after how many refusals. Counts and KAME's own words only.
_KAME_IN_FLIGHT = {}
_KAME_IN_FLIGHT_SHOW_AFTER_S = 60.0


def _kame_in_flight_rows(now=None, min_age=_KAME_IN_FLIGHT_SHOW_AFTER_S) -> list:
    now = time.time() if now is None else now
    rows = []
    with _KAME_LOCK:
        flights = [dict(v) for v in _KAME_IN_FLIGHT.values()]
    for f in flights:
        age = now - float(f.get("started") or now)
        if age >= min_age:
            f["seconds"] = round(age, 1)
            rows.append(f)
    rows.sort(key=lambda r: -r["seconds"])
    return rows[:20]


def speed_report() -> dict:
    """For the panel: backups, bursts, model switches and the last switch."""
    with _KAME_LOCK:
        out = dict(_KAME_SPEED_STATS)
        out["last_model_switch"] = dict(_KAME_LAST_MODEL_SWITCH)
    out["hedge_mode"] = _KAME_HEDGE_MODE
    out["fallback_models"] = [dict(e) for e in _KAME_FALLBACK_MODELS]
    out["failover_after_seconds"] = _KAME_FAILOVER_AFTER_S
    # 1.8.2.9 (Hermes `_speed_view`): the mode in force, what it may spend, where Faster is
    # stepped back, and what the last hour really spent. 1.9.0.7: `cap_pct` stays in the snapshot as in Hermes, but
    # nothing on screen shows it (nothing reads the budget), and nothing steps Faster back any more, so
    # `paused_until` stays empty; the panel shows only what the hour and the session really spent.
    mode = _kame_hedge_mode()
    out["mode"] = mode
    out["cap_pct"] = 0
    out["paused_until"] = {}
    out["hour"] = {"replies": 0, "backup": 0, "race": 0, "burst": 0, "circle": 0,
                   "rescue": 0, "rescue_won": 0, "extra_pct": None,
                   "limited": 0, "limited_pct": None}
    out["since_start"] = dict(out["hour"])
    if _KH is not None:
        try:
            balanced, faster = _KH.speed_multipliers(_KH.SETTINGS.get("hedge_budget_pct", 10.0))
            out["cap_pct"] = {"off": 0, "adaptive": round((balanced - 1.0) * 100),
                              "max": round((faster - 1.0) * 100)}.get(mode, 0)
            out["paused_until"] = _KH.HEDGE_TRACKER.faster_paused_until()
            out.update(_KH.SPEED_LEDGER.view())
        except Exception:
            pass
    return out


# --- 1.9.0.7 (A3): the decision core in Agent Zero ----------------------------------------------------------------
#
# Every call is walked by ONE decision core, ``kame_decide.py`` (byte-identical to the Hermes port's
# ``core/decide.py``; PLAN_1.9.0.7.md section 1). Each refusal becomes the one action the owner's logs justify - a
# key refusal moves the key, a 503 moves the model (no other key of it in this call), the identical-payload lock
# holds the conversation on its domain, a request fault goes to each other model once - and a ledger keeps what those
# actions need: the day's quota per key and Google bucket, model states with their probe schedule, the lock ledger
# per conversation, key rests, slow windows (R1a). Legs are opened by L1-L10 and a silent paid leg is never cut while
# no leg has won (L7). Each send is ONE request: the call's own model through ``ctx["attempt"]``, a model of the list
# through its class's own entry point (``_kame_attempt_delegated``, the cache rule of A1 included) - never a nested
# KAME call, so a list model's refusal comes back to this walk and the core decides what is next (plan 2.2 A3).
# The pool's own record (key rests for the page, events, refusal rows) is kept as in 1.8.x.

try:
    from usr.plugins.api_rotation_by_kame import kame_decide as _KD
except Exception:
    try:
        import kame_decide as _KD  # running from the plugin directory, e.g. in tests
    except Exception:
        _KD = None
_kame_sync_daily_cooldown()

#: 1.9.1.6: the keys to ask last (their order only) when a provider does not say whose limit it is.
_KAME_LIMITS = _KD.KeyLimits() if _KD is not None else None


def _kame_asked_last(identity, key, now):
    """Whether a limit met on another model, or on another key of the same account, may hold for this key too."""
    return _KAME_LIMITS is not None and _KAME_LIMITS.last(_kame_paid_from(identity), key, identity, now)


def _kame_limit_group(identity):
    """For the screens: models with the same name here share each key's limit; "" when the provider never said so."""
    return _KAME_LIMITS.shared(_kame_paid_from(identity)) if _KAME_LIMITS is not None else ""


def _kame_note_limit(identity, key, kind, reach, account, now, until):
    """What an outcome teaches the order: a refusal (``until`` when it rests), or an answer (``until`` 0)."""
    if _KAME_LIMITS is None:
        return
    provider = _kame_paid_from(identity)
    if until:
        _KAME_LIMITS.refused(provider, key, identity, kind, reach, account, until)
    else:
        _KAME_LIMITS.answered(provider, key, identity, now)


_KAME_MISMATCH_SAID = {"n": 0}


def _kame_say_bucket_mismatch() -> None:
    """1.9.0.7 (B0.6): a daily refusal whose body names another model than the one asked is counted by the core
    (``BUCKET_MISMATCHES``) and teaches it nothing; the port says so once per process (never a key). Never raises."""
    try:
        seen = _KD.BUCKET_MISMATCHES if _KD is not None else None
        if not seen or int(seen.get("n", 0)) <= 0 or _KAME_MISMATCH_SAID["n"]:
            return
        _KAME_MISMATCH_SAID["n"] = 1
        PrintStyle.warning(f"[KAME] a daily refusal named another model than the one asked ({seen.get('last', '')}); "
                           "it rests only the key and model that were asked")
    except Exception:
        pass

#: Google's endpoint: every Gemini model of the free tier shares its identical-payload lock (plan 1.2).
_KAME_GOOGLE_HOST = "generativelanguage.googleapis.com"
_KAME_GOOGLE_PROVIDERS = frozenset({"google", "gemini"})
_KAME_LEG_ROLE = contextvars.ContextVar("kame_leg_role", default=None)
_KAME_WALK_TICK_S = 1.0          # the longest the walk sleeps before it looks again (a nudge, the live line)
_KAME_WALK_MONO = {"last": None}  # the monotonic clock last seen: a clock that went back makes a new ledger


def _kame_leg_role():
    """1.9.0.7 (A4): the role of the request being made in this task (lead, leg, probe, retry), or ``None``."""
    return _KAME_LEG_ROLE.get()


#: 1.9.1.5: the request being made in this task is the reply's own chat, whose answer Agent Zero reads as a JSON object
#: (``_kame_read_lost_call``); a utility call, or a call outside the walk, is not.
_KAME_JSON_REPLY = contextvars.ContextVar("kame_json_reply", default=False)


class _KameAsked:
    """1.9.1.6: what ``_KAME_JSON_REPLY`` holds for one request of a chat reply: the conversation it was asked with, and the
    shape of a call in its answer that could not be read (for its row in the log)."""

    def __init__(self, messages):
        self.messages, self.unread = messages, ""

    def told(self) -> str:
        out = []
        for m in _kame_message_dicts(self.messages):
            content = m["content"]
            pieces = content if isinstance(content, list) else [content]
            out += [str(p.get("text") or "") if isinstance(p, dict) else str(p or "") for p in pieces]
        return "\n".join(out)


_KAME_LEG_WHY = contextvars.ContextVar("kame_leg_why", default=None)


def _kame_leg_why():
    """The core's reason for the request being made in this task (``stall``, ``trigger``...), or ``None``: the
    comparator tells a stall leg, due on the retry cap, from a leg (decisions/0008 section 8)."""
    return _KAME_LEG_WHY.get()


def _kame_decide_internal_errors() -> int:
    """Internal errors the core answered with a short wait (it never raises); 0 without the core."""
    try:
        return int(_KD.INTERNAL_ERRORS.get("n", 0)) if _KD is not None else 0
    except Exception:
        return 0


def _kame_key_fp(key) -> str:
    """A key as the core and ``ledger.json`` see it: a long hash, never the key."""
    try:
        if _KJ is not None:
            return _KJ._long_hash(str(key))
    except Exception:
        pass
    return hashlib.sha256(("kame:" + str(key or "")).encode("utf-8", errors="replace")).hexdigest()[:16]


def _kame_ledger_get():
    """The process's ledger (``ledger.json``). A monotonic clock that went back (a test's virtual clock starting
    again) leaves the windows meaningless: a new ledger is made from the file. ``None`` without the core."""
    if _KD is None:
        return None
    try:
        now = time.monotonic()
        last = _KAME_WALK_MONO["last"]
        _KAME_WALK_MONO["last"] = now
        if _KJ is None:
            led = _KAME_WALK_MONO.get("ledger")
            if led is None or (last is not None and now < last - 1.0):
                led = _KD.Ledger(lambda: time.monotonic(), lambda: time.time())
                _KAME_WALK_MONO["ledger"] = led
        else:
            if last is not None and now < last - 1.0:
                _KJ.ledger_forget()
            led = _KJ.ledger_get(lambda: _KD.Ledger(lambda: time.monotonic(), lambda: time.time()))
        # the pool and KAME's own memory in the ledger (key rests, busy states, slow windows) start again together:
        # a pool replaced whole is a pool that starts again (the lock and the day are the provider's, kept)
        pool_id = id(_KAME_KEY_HEALTH)
        if _KAME_WALK_MONO.get("pool") not in (None, pool_id) and led is not None:
            led.clear_pool()
        _KAME_WALK_MONO["pool"] = pool_id
        return led
    except Exception:
        return None


def _kame_ledger_touch() -> None:
    try:
        if _KJ is not None:
            _KJ.ledger_touch()
    except Exception:
        pass


def _kame_ledger_clear_pool() -> None:
    """Clear pool (``reset_pool``, the page's thread): the ledger's KAME-own memory, written at once so a restart
    cannot bring the rests back. The lock and the day stay."""
    try:
        led = _kame_ledger_get()
        if led is not None:
            led.clear_pool()
            if _KJ is not None:
                _KJ._ledger_flush()
    except Exception:
        pass


class _KameStats:
    """The core's ``Stats`` over ``kame_model_health``: judged outcomes (an answer is a success; a 503, a dead leg and
    a loser silent past its p95 are failures) and remembered first words of the call's class."""

    def __init__(self, reasoning):
        self.reasoning = bool(reasoning)
        self._words = {}

    def answer_rate(self, entry):
        if _KMH is None:
            return (0, 0)
        # 1.9.0.9 (owner point 102): a storm's record stops ranking a model after the core's RATE_FRESH_S
        failed, total = _KMH.HEALTH.summary(str(entry), max_age_s=getattr(_KD, "RATE_FRESH_S", None) if _KD else None)
        return (max(0, int(total) - int(failed)), int(total))

    def first_word_q(self, entry, q):
        words = self._words.get(entry)
        if words is None:
            words = _KMH.HEALTH.first_words(str(entry), self.reasoning) if _KMH is not None else []
            self._words[entry] = words
        if len(words) < 5:
            return None
        return float(words[min(len(words) - 1, int(len(words) * float(q)))])

    def forget(self, entry):
        self._words.pop(entry, None)


def _kame_domain_of(provider, api_base="") -> str:
    """The lock domain of an entry: the endpoint host (plan 1.2) - Google's for every Gemini model."""
    try:
        base = str(api_base or "").strip()
        if base:
            host = re.sub(r"^[a-z]+://", "", base, flags=re.I).split("/", 1)[0].split(":", 1)[0].lower()
            if host:
                return host
        name = str(provider or "").strip().lower()
        return _KAME_GOOGLE_HOST if name in _KAME_GOOGLE_PROVIDERS else name
    except Exception:
        return str(provider or "")


def _kame_message_dicts(messages) -> list:
    """Messages as plain dicts for the conversation's fingerprint (role and content; a plain string is a user turn)."""
    out = []
    for m in messages or []:
        if isinstance(m, dict):
            out.append({"role": m.get("role"), "content": m.get("content")})
            continue
        kind = getattr(m, "type", None) or type(m).__name__
        role = {"human": "user", "ai": "assistant", "system": "system", "tool": "tool",
                "HumanMessage": "user", "AIMessage": "assistant", "SystemMessage": "system"}.get(str(kind), str(kind))
        out.append({"role": role, "content": getattr(m, "content", m if isinstance(m, str) else str(m))})
    return out


def _kame_entry_method(model, entry_name):
    """The model class's OWN entry point (KAME's wrapper unwrapped): one plain request, never a nested KAME call."""
    fn = getattr(type(model), entry_name, None)
    binding = getattr(fn, "_kame_binding", None)
    if isinstance(binding, dict) and binding.get("original") is not None:
        return binding["original"]
    return fn


#: A list model whose provider has no key KAME can see is still asked, with Agent Zero's own key (1.8.x: "one key or
#: none: Agent Zero calls it as it is"). It is one entry with this one stand-in key; the pool never records it.
_KAME_OWN_KEY = ""


class _KameWalkEntry:
    """One candidate of the walk: its model, its keys (fingerprint -> key) and how one request is made on it."""

    def __init__(self, identity, model, keys, domain, run_for_key, label=""):
        self.identity = identity
        self.model = model
        self.keys = list(keys)
        self.fp = {k: _kame_key_fp(k if k != _KAME_OWN_KEY else f"own:{identity}") for k in self.keys}
        self.key_of = {fp: k for k, fp in self.fp.items()}
        self.domain = domain
        self.run_for_key = run_for_key
        self.label = label or _kame_model_label(identity)


def _kame_walk_entries(owner, ctx, aux):
    """The call's candidates, in the core's order of input: this call's own model (the lead, R1), then the main model
    when another one is in use, then KAME's list (the user's order; local main, missing and refused models left out
    by ``_kame_ladder_raw``). A background job gets its list per A5 (``_kame_aux_entries``)."""
    identity = ctx["identity"]
    home_keys = list(ctx.get("all_keys") or [])
    base = ""
    try:
        base = str(getattr(getattr(owner, "a0_model_conf", None), "api_base", "") or "")
    except Exception:
        base = ""

    def home_run(key):
        return lambda leg_ctx: ctx["attempt"](owner, key, leg_ctx)

    entries = [_KameWalkEntry(identity, owner, home_keys, _kame_domain_of(identity.split(":", 1)[0], base),
                              home_run, _kame_model_label(identity))]
    if not (_kame_lane_list(ctx) and _kame_lane_switch_on(ctx) and not _KAME_CAROUSEL_DISABLED
            and ctx.get("entry_name")):
        return entries
    seen = {identity}
    for entry in _kame_ladder_raw(ctx, identity):
        try:
            model = _kame_fallback_model(owner, entry)
        except Exception as exc:
            _kame_event("surfaced", entry.get("identity", ""), reason="fallback model could not be built: skipped",
                        detail=f"{type(exc).__name__}: {exc}", error_type=type(exc).__name__)
            continue
        ident = _kame_identity_of(model)
        if ident in seen or any(_kame_names_match(ident, s) for s in seen):
            continue
        method = _kame_entry_method(model, ctx["entry_name"])
        if method is None:
            continue
        try:
            keys = list(_get_all_api_keys(model) or [])
        except Exception:
            keys = []
        if not keys:
            keys = [_KAME_OWN_KEY]      # no key KAME can rotate: one request with Agent Zero's own
        seen.add(ident)
        kwargs = dict(ctx.get("kwargs") or {})
        # the previous answer's provider-side state belongs to the configured model; the list model reads the whole
        # conversation instead
        kwargs.pop("previous_response_id", None)
        kwargs.pop("responses_input_items", None)
        knobs = _kame_retry_knobs(method)

        def list_run(key, _model=model, _method=method, _kwargs=kwargs, _knobs=knobs, _ident=ident):
            async def run(leg_ctx):
                leg_ctx.update(orig=_method, kwargs=dict(_kwargs), retry_knobs=_knobs, identity=_ident)
                return await _kame_attempt_delegated(_model, key, leg_ctx)
            return run

        entries.append(_KameWalkEntry(ident, model, keys, _kame_domain_of(entry.get("provider"), entry.get("api_base")),
                                      list_run, entry.get("label") or _kame_model_label(ident)))
    return entries


#: 1.9.0.7 (A5, plan H10): the models the conversation itself was asked on. Their quota buckets, with those of
#: KAME's list and of Agent Zero's chat model, are the chat's; a background job keeps off them.
_KAME_CHAT_IDS = set()
_KAME_CHAT_IDS_MAX = 64
#: An important job may use a chat bucket only while half its learned day is left (or nothing is known of it).
_KAME_AUX_CHAT_SPARE = 0.5


def _kame_bucket_name(ledger, identity) -> str:
    """A quota bucket as one comparable name: Agent Zero names Google ``gemini`` or ``google``, and a model may carry
    its provider twice (``google:gemini/gemini-3.5-flash``, the list's ``google/gemini-3.5-flash``)."""
    ident = str(identity or "").strip().lower()
    provider, _, model = ident.partition(":")
    if "/" in model:
        model = model.rsplit("/", 1)[1]
    if provider == "gemini":
        provider = "google"
    ident = f"{provider}:{model}" if model else provider
    try:
        name = str(ledger.bucket_of(ident) or ident).strip().lower()
    except Exception:
        name = ident
    if name.startswith("gemini:"):
        name = "google:" + name.split(":", 1)[1]
    return name


def _kame_chat_buckets(ctx, ledger) -> set:
    """The chat's quota buckets: the models it was asked on, Agent Zero's chat model, and KAME's list."""
    ids = set(_KAME_CHAT_IDS)
    try:
        agent = _kame_frame_agent()
        main = _kame_main_model_entry(agent) if agent is not None else None
        if main:
            ids.add(main.get("identity", ""))
    except Exception:
        pass
    for entry in list(_KAME_FALLBACK_MODELS):
        ids.add(entry.get("identity", ""))
    return {_kame_bucket_name(ledger, i) for i in ids if i}


def _kame_note_chat_model(identity) -> None:
    if identity and len(_KAME_CHAT_IDS) < _KAME_CHAT_IDS_MAX:
        _KAME_CHAT_IDS.add(identity)


def _kame_aux_entries(entries, aux, ledger, ctx):
    """1.9.0.7 (A5, plan H10, as the Hermes port reads it): what a background job may ask, before the core ranks
    anything.

    * compression never changes model (0025 D6);
    * a cosmetic job (the chat's name) asks its own model, plus entries off the chat's buckets. Every entry of
      KAME's list is a chat bucket, so on Agent Zero that is its own model alone - as in 1.9.0.6, where a cosmetic job
      never walked the list. Hermes stops such a job before any request only when Hermes' own auxiliary fallback
      moved it onto a chat model; Agent Zero has no such hop, and a title on Agent Zero's utility model (often the
      chat's own model) still runs there;
    * an important job (memory, a document, vision) asks its own model first; another entry only off the chat's
      buckets, or on one that still has half its day (or nothing is known of it)."""
    if not entries:
        return entries
    if getattr(aux, "task", "") == "compression":
        return entries[:1]
    chat = _kame_chat_buckets(ctx, ledger)
    home, rest = entries[0], entries[1:]
    klass = getattr(getattr(aux, "budget", None), "klass", "important")
    if klass == "cosmetic":
        return [home] + [e for e in rest if _kame_bucket_name(ledger, e.identity) not in chat]
    kept = [home]
    for e in rest:
        if _kame_bucket_name(ledger, e.identity) not in chat:
            kept.append(e)
            continue
        try:
            spare = ledger.spare(ledger.bucket_of(e.identity), tuple(e.fp[k] for k in e.keys))
        except Exception:
            spare = None
        if spare is None or spare >= _KAME_AUX_CHAT_SPARE:
            kept.append(e)
    return kept


def _kame_aux_leg(act, cs, ledger, aux, entry, now, stream, reasoning):
    """Plan H10: a cosmetic job's one leg on its own bucket - another key of its own model - when its request is
    silent past the model's usual time (learned p90; cold, the class's cold number), within its requests. Returns
    the core's action, or one that sends this leg, or one that waits for it."""
    try:
        if act.do != "wait" or len(cs.legs) != 1 or aux.requests >= aux.budget.max_requests:
            return act
        leg = cs.legs[0]
        if leg.entry != entry.identity or leg.first_sign_at is not None:
            return act
        p90 = None
        if _KH is not None:
            p90 = _KH.HEDGE_TRACKER.threshold(entry.identity, stream=bool(stream), reasoning=bool(reasoning))
        p90 = float(p90) if p90 else (_KD.COLD_LEG_REASONING_S if reasoning else _KD.COLD_LEG_S)
        at = leg.started_at + p90
        if now < at:
            until = at if act.until is None else min(act.until, at)
            return _KD.Action("wait", until=max(until, now + _KD.MIN_WAIT_S), why=act.why)
        bucket = ledger.bucket_of(entry.identity)
        busy = {x.key for x in cs.legs}
        free = tuple(fp for fp in (entry.fp[k] for k in entry.keys)
                     if fp not in busy and not ledger.spent(fp, bucket) and ledger.rest_until(fp, bucket) <= now
                     and not _KD.refused_key(cs.bad_keys, entry.identity, fp))
        if not free:
            return act
        return _KD.Action("send", entry=entry.identity, key=free[0], role=_KD.LEG, why="aux_same_bucket", keys=free,
                          domain=entry.domain, bucket=bucket)
    except Exception:
        return act


def _kame_key_retired(identity, key) -> bool:
    try:
        return bool(((_KAME_KEY_HEALTH.get(identity) or {}).get("keys") or {}).get(key, {}).get("retired_at"))
    except Exception:
        return False


def _kame_patient(e) -> bool:
    """1.9.1.8: a main with one door of its own: an account or any model KAME holds no key for, or a server on the user's
    machine. It is never left for being slow and nothing is asked beside it; the list answers when it refuses or breaks."""
    return e.keys == [_KAME_OWN_KEY] or (len(e.keys) == 1 and e.identity in _KAME_LOCAL_SEEN)


def _kame_walk_candidates(entries, ledger, reasoning, legs_open):
    """The core's candidates. Keys the pool retired (a refused credential) are left out while another key is not; a
    leg never takes a reserve key (1.8.4.0 E4/R1), so with legs open the reserve keys are left out. In turns (1.9.1.8):
    the call's own model, with the list or before it when it is an account or a local one; then the ones marked "Reserve"."""
    cands, alone = [], bool(entries) and _kame_patient(entries[0])
    for i, e in enumerate(entries):
        keys = [k for k in e.keys if not _kame_key_retired(e.identity, k)] or list(e.keys)
        if legs_open and _KAME_KEY_RESERVE:
            keys = [k for k in keys if not _kame_is_reserve(e.identity, k)]
        cands.append(_KD.Candidate(e.identity, domain=e.domain, keys=tuple(e.fp[k] for k in keys), main=(i == 0),
                                   reasoning=bool(reasoning), patient=(i == 0 and alone),
                                   turn=(int(alone) + int(_kame_reserved(e.identity))) if i else 0))
    return cands


def _kame_walk_pool_holds(entries, now):
    """The keys the pool holds back now (a rest ``_kame_decide_failure`` wrote, an account hold, a hold read back from
    disk, the page's own rest), as the core's ``(entry, key)`` pairs, and when the first of them comes back
    (monotonic; 0 when none). Mirrored into the call's view each step, as Hermes' walk does."""
    held, wake = set(), 0.0
    wall = time.time()
    try:
        with _KAME_LOCK:
            for e in entries:
                real = [k for k in e.keys if k != _KAME_OWN_KEY]
                if not real:
                    continue
                pool = (_get_identity_state(e.identity, real) or {}).get("keys") or {}
                for k in e.keys:
                    if k == _KAME_OWN_KEY:
                        continue
                    until = float((pool.get(k) or {}).get("sick_until") or 0)
                    if until > wall:
                        held.add((e.identity, e.fp[k]))
                        at = now + (until - wall)
                        wake = at if not wake else min(wake, at)
    except Exception:
        return set(), 0.0
    return held, wake


def _kame_walk_pick(entry, fps, role, why=""):
    """The pool's pick among the keys the core allows (its spread and its own record); a leg never a reserve key. A spent key
    asked again (``WHY_AGAIN``) is the core's own pick: the pool still rests it for its day."""
    keys = [entry.key_of[fp] for fp in fps if fp in entry.key_of]
    if not keys:
        return None
    if keys == [_KAME_OWN_KEY] or why == _KD.WHY_AGAIN:
        return keys[0]
    if role != "lead" and _KAME_KEY_RESERVE:
        keys = [k for k in keys if not _kame_is_reserve(entry.identity, k)] or []
        if not keys:
            return None
    try:
        key, status = _get_best_key(entry.identity, keys)
        if key in keys:
            return key
    except Exception:
        pass
    return keys[0]


_KAME_BUCKET_NAMED = re.compile(r"quota_?dimensions\W+\{?\W*model\W+([A-Za-z0-9_.\-/]+)", re.I)


#: 1.9.1.8: the models of this process seen running on the user's own machine or network (``_kame_home_keys``).
_KAME_LOCAL_SEEN: set = set()


def _kame_no_connection(entry) -> str:
    """The core's kind for a request that never reached a server. One on the user's machine is switched off: it rests as an
    overloaded model does (30, 60, 120 s ...), not a few seconds, or a task knocks on the closed door at every step."""
    local = entry in _KAME_LOCAL_SEEN or _kame_entry_is_local({"provider": str(entry or "").split(":", 1)[0]})
    return _KD.MODEL_BUSY if local else _KD.DEAD_CONNECTION


def _kame_minute_kind(exc):
    """A refusal worded "per minute", as ``_kame_kind`` answers it. 1.9.1.9: no minute lasts an hour. "limit: 0 ... per
    minute", back in 6 h, is a key out for the day: the next model is asked at once (D1), where a minute's refusal walked
    all fourteen keys first. Hermes: ``core/walk._as_stated``."""
    try:
        stated, source = _extract_retry_delay(exc, with_source=True)
        retry = None if stated is None else float(stated)     # 1.9.1.6: the user's 0 is a rest of 0, not "unknown"
    except Exception:
        return _KD.MINUTE_SPENT, None, None
    day = bool(retry) and source != "default" and retry >= _KD.DAY_STATED_S
    return (_KD.DAY_SPENT if day else _KD.MINUTE_SPENT), retry, None


def _kame_kind(exc, entry="", tokens=0):
    """1.9.0.7 (A3, as H1): one refusal as the core's kind: ``(kind, retry_after_s, bucket_named)``. Reads A0's own
    readers (``_is_terminal_error``, ``_classify_error``, the identical-payload and cache words). Never raises."""
    D = _KD
    try:
        if isinstance(exc, asyncio.CancelledError):
            return D.USER_STOP, None, None
        if _kame_is_identical_refusal(exc):
            return D.IDENTICAL_LOCK, None, None
        status, text = _evidence_status(exc), _evidence_text(exc)
        if _KQ is not None and _KQ.names_broken_answer(status, text):
            return D.BROKEN_ANSWER, None, None
        if _is_terminal_error(exc):
            if _kame_is_missing(entry):
                return D.MODEL_MISSING, None, None
            if status == 413 or any(words in text for words in ("context_length_exceeded", "context length",
                                                                "maximum context", "too many tokens")):
                return D.TOO_BIG, None, None
            # a cache refusal that came out of the attempt was refused again without the cache (A1 resends once):
            # the request's own fault on this model
            return D.REQUEST_FAULT, None, None
        credential, _ckind, cquirk, auth_like = _kame_credential_verdict(exc)
        if credential:
            return D.CREDENTIAL, None, None
        _delay, kind, status = _classify_error(exc)
        quirk = None
        try:
            # the same reading as ``_kame_rest_for_failure`` (a 503 is never a quirk)
            quirk = None if status == 503 else _kame_quirk(exc, "auth" if (kind == "other" and auth_like) else kind)
        except Exception:
            quirk = None
        if kind in ("auth", "revoked"):
            return D.CREDENTIAL, None, None
        if quirk == "denied" or cquirk == "denied" or kind == "denied":
            # 1.8.2.7: this key may not use THIS model (a plan, a policy): the walk keeps the key off the model for
            # the call; the core sees a key rest on the pool's own time, never a dead key for every model
            return D.MINUTE_SPENT, float(_KAME_REFUSAL_REST_S), None
        if quirk == "billing" or kind == "insufficient_quota":
            if _no_clock_fixes(exc):
                return D.BILLING, None, None
            # 1.8.1.2: an empty balance may be topped up - the key rests on the pool's own time and is asked again
            return D.MINUTE_SPENT, float(_KAME_DAILY_COOLDOWN_S), None
        if kind == "daily":
            named = None
            m = _KAME_BUCKET_NAMED.search(_evidence_text(exc))
            if m:
                named = m.group(1).strip().strip("'\"")
            # B0.6: the return time the provider states (a header, "retry in 11h52m") is for display only - the core
            # rests the key and model for its re-test interval whatever it says
            stated = None
            try:
                value, source = _extract_retry_delay(exc, with_source=True)
                stated = float(value) if value and source != "default" else None
            except Exception:
                stated = None
            return D.DAY_SPENT, stated, named
        if kind in ("per_minute", "rate_limit") or quirk == "per_minute":
            return _kame_minute_kind(exc)
        if kind == "server" or quirk == "server":
            return D.MODEL_BUSY, None, None
        if kind == "timeout":
            st = status or _evidence_status(exc)
            if st in _KAME_PROVIDER_TIMEOUT_STATUSES:
                return D.MODEL_BUSY, None, None
            return _kame_no_connection(entry), None, None
        if _kame_closed_door(exc):
            return D.MODEL_BUSY, None, None
        return D.DEAD_CONNECTION, None, None
    except Exception:
        return (D.DEAD_CONNECTION if D is not None else "dead_connection"), None, None


def _kame_core_refusal(kind, w, exc, retry, named, tokens=0):
    """The core's ``Refusal`` for one refused request, with what a quota refusal says of who pays and of the requests a
    day, in the provider's own words (1.9.1.5, ``quota_words``: only keys the provider called free carry copies)."""
    free, limit = "", 0
    if kind in (_KD.DAY_SPENT, _KD.MINUTE_SPENT):
        free, limit = _KD.quota_words(_evidence_text(exc))
    return _KD.Refusal(kind, w.entry, w.fp, at=time.monotonic(), retry_after_s=retry, bucket=named, tokens=tokens,
                       free=free, limit=limit)


class _KameWalked:
    """One request of the walk: where it went and in which role."""

    def __init__(self, leg_no, entry, key, fp, domain, started_wall, started_mono, cs_leg, bucket=""):
        self.leg_no, self.entry, self.key, self.fp = leg_no, entry, key, fp
        self.domain = domain
        self.started_wall, self.started_mono = started_wall, started_mono
        self.cs_leg = cs_leg
        self.bucket = bucket or ""
        self.done = False
        self.asked = False              # 1.9.1.6: its ``_KameAsked``, when it is a chat reply's

    @property
    def role(self):
        """The role its row is written with, as the core has it now (a copy that took a refused request's place has that
        one's), or ``try`` for a model asked because nobody has timed it (1.9.1.5), so the log tells it from the
        reply's own copies (``fan``)."""
        return _KD.WHY_TRY if self.cs_leg.why == _KD.WHY_TRY else self.cs_leg.role

    @property
    def own(self) -> bool:
        """Whether it is one of the reply's own requests: not a copy of one (the fan), not a try (sent as a copy is)."""
        return self.cs_leg.role != _KD.FAN


def _kame_to_hear(why, role) -> bool:
    """Whether a request that lost the race is heard to its first word, not cut: a probe (R6, MECHANISMS M4), or a model
    nobody has timed or marked busy, asked beside the reply (1.9.1.5): cut, it would never be timed, nor come back."""
    return role == _KD.PROBE or why == _KD.WHY_TRY


def _kame_walk_count_extra(act, own_model) -> None:
    """1.9.0.7: only a request sent beside an open one is extra (as Hermes' ``Walk._note_send``); a retry of a busy model
    with nothing else to ask replaces the reply's request, it does not add one."""
    if act.role in (_KD.LEG, _KD.PROBE, _KD.FAN):
        _kame_ledger("backup" if own_model or act.why == _KD.FAN else "race")


def _kame_legs_cap() -> int:
    """How many requests of one call may be open at once under the user's speed settings: 1 when nothing races
    (``hedge_mode: off``, one attempt per call), else ``hedge_max_legs`` (stock 3, the core's own MAX_LEGS)."""
    if _KH is None or _kame_hedge_mode() == "off" or _KAME_CAROUSEL_DISABLED:
        return 1
    return max(1, int(_KAME_HEDGE_MAX_LEGS))


async def _kame_carousel(self, ctx):
    """1.9.0.7 (A3): the call, walked by the decision core (see the section above). Returns Agent Zero's own result
    object. Without ``kame_decide.py`` (a half-copied plugin: ``integrity.py`` names it required, so the page says
    so) the call is one request on the pool's best key, its error handed to Agent Zero as it came."""
    if _KD is None:
        key, _status = _get_best_key(ctx["identity"], ctx["all_keys"])
        return await ctx["attempt"](self, key, ctx)
    D = _KD
    identity = ctx["identity"]
    stream = ctx["call_type"] == "Chat"
    call_started = time.perf_counter()
    ctx.setdefault("kame_started_perf", call_started)
    st = _KameSleepState()
    st.ctx = ctx
    call_id = secrets.token_hex(8)
    ctx["kame_call_id"] = call_id
    reasoning = _kame_reasoning_call(ctx)

    aux = _kame_aux_begin(ctx)
    if aux is not None:
        _memo_until = _KAME_AUX_MEMO.get((identity, aux.budget.klass), 0.0)
        if _memo_until > time.time():
            # the host's own retry of a job that was just stopped costs no request
            await _kame_aux_stop(self, ctx, aux, identity, memo=False)

    ledger = _kame_ledger_get()
    if ledger is None:
        ledger = D.Ledger(lambda: time.monotonic(), lambda: time.time())
    stats = _KameStats(reasoning)
    if aux is None and _kame_main(ctx):
        _kame_note_chat_model(identity)
    entries = _kame_walk_entries(self, ctx, aux)
    if aux is not None:
        entries = _kame_aux_entries(entries, aux, ledger, ctx)
    by_id = {e.identity: e for e in entries}
    _kame_note_chat_cands(ctx, aux, entries, ledger, reasoning, stats)     # 1.9.1.0 defect E
    conv = ctx["conv"] = D.conversation_fp(_kame_message_dicts(ctx.get("messages")))
    max_wait = float(_KAME_MAX_TOTAL_WAIT_S) if _KAME_MAX_TOTAL_WAIT_S > 0 else None
    cross = _kame_cross_allowed(ctx)
    tokens, weight = _kame_prompt_size(ctx.get("messages"))
    cs = D.CallState(conv=conv, started_at=time.monotonic(), stream=stream,
                     aux=(aux.budget.klass if aux is not None else None), max_wait_s=max_wait,
                     tokens=tokens, weight=weight, cross=cross,
                     fan=D.fan_copies(stream, aux is not None or not _kame_main(ctx), _kame_legs_cap()))
    state = {"empty_budget": _KAME_EMPTY_RETRY_BUDGET, "attempt_no": 0, "first_error": None, "last_exc": None,
             "last_kind": "", "race": None, "wait_since": None, "failures": 0,
             "silent_next": time.monotonic() + _KAME_SILENT_LINE_EVERY_S,
             "call_bad": set(), "held": set(), "wake": 0.0, "last_failed": None, "no_fix": set(), "denied": {}, "marks": set(),
             "sends": {}}           # per model: the reply's own requests; its copies (the fan) are apart
    empty_counts = {}
    walked = {}                 # leg number -> _KameWalked, of the race in ``state["race"]``
    said = set()                # what the live line and the events have said (once each)

    def legs_open():
        return [w for w in walked.values() if not w.done]

    def candidates():
        # the call's own refusals (a credential, an empty answer) plus, for this step, every key the pool holds back
        # the call's own marks (a refused credential or billing on any model, an empty answer) plus, for this call, a
        # key denied THIS model (1.8.2.7: the key skips the model and keeps working on the others)
        state["call_bad"] = set(cs.bad_keys) - state["held"]
        for (entry, key) in state["denied"]:
            e = by_id.get(entry)
            if e is not None and key in e.fp:
                state["call_bad"].add((entry, e.fp[key]))
        state["held"], state["wake"] = _kame_walk_pool_holds(entries, time.monotonic())
        cs.bad_keys = set(state["call_bad"]) | state["held"]
        cands = _kame_walk_candidates(entries, ledger, reasoning, bool(cs.legs))
        if cs.seen and cs.seen_entry:
            # text on the screen keeps the reply on its model (the core's own pool rule); handing the core only that
            # model also gives it the one-model retry clock (ONLY_RETRY_S: 15 s, 30 s ...) instead of the list's probe
            # clock (60 s, 120 s), which no other model of this reply could use
            cands = [c for c in cands if c.entry == cs.seen_entry] or cands
        elif cs.legs and not cross:
            # no other model beside an open request here (G1): the core is shown the open one's only, so it asks that
            # model's other keys instead of waiting for a leg the filter below would hold
            cands = [c for c in cands if any(leg.entry == c.entry for leg in cs.legs)] or cands
        state["cands"] = cands
        return state["cands"]

    def row(w, outcome, kind="", status=None, rest=None, rest_source="", progress=None):
        _kame_walk_row(ctx, w, outcome, kind, status, rest, rest_source, call_started, st, call_id,
                       state["attempt_no"], progress, cs)

    def close_leg(w):
        w.done = True
        cs.close(w.entry, w.fp, w.cs_leg)     # its own leg: S1 may open two on one key and model (decisions/0006)

    def judge_fault(w, exc, kind, sc, prog):
        """``judge_refusal`` for a model that refused the request itself: its event, row and log. Returns the kind (a model
        that is not there is known only now)."""
        _kame_note_terminal(w.entry, exc)
        if kind == D.REQUEST_FAULT and _kame_is_missing(w.entry):
            kind = D.MODEL_MISSING
        if state["first_error"] is None:
            state["first_error"] = exc
        again = _kame_asks_again(cs, w.entry, kind)
        _kame_event("rotation" if again else "surfaced", w.entry, w.key, code=sc, detail=str(exc),
                    reason="answer the provider could not read" if again else "request", error_type=type(exc).__name__)
        row(w, "refused" if again else "terminal", kind if again else "", sc, progress=prog)
        if _KJ is not None:
            _KJ.record_refusal(identity=w.entry, key=w.key, exc=exc, status=sc, kind=kind if again else "terminal")
        state["last_kind"] = "request"
        return kind

    def judge_refusal(w, exc, elapsed):
        """A refused leg: the pool's record (rests for the page, events, rows) and the core's (ledger, call). The leg
        leaves the core's call state in ``cs.refused``, which reads its start: a request refused at the door is not one
        of the call's copies (L5), as in Hermes' walk. Closed here first, every fast 503 stayed a copy and the next
        model's leg waited for the 60 s copy window (1.9.0.7 S1 walk test). An error on the way ends the call. A copy's
        refusal (the fan) rests its key and moves the reply nowhere: no failed attempt of the reply, no key takes over
        from it."""
        w.done = True
        own = w.own
        state["failures"] += own
        kind, retry, named = _kame_kind(exc, w.entry, cs.tokens)
        terminal = kind in D.REQUEST_KINDS
        sc = _evidence_status(exc)
        prog = (state["race"].progress.get(w.leg_no) if state["race"] is not None else None) or {}
        if terminal:
            kind = judge_fault(w, exc, kind, sc, prog)
        else:
            applied, akind, sc2, rung, sized_by = _kame_decide_failure(w.entry, w.key, exc, elapsed=elapsed)
            _tally_failure(w.entry, akind, sc2, sized_by)
            _kame_note_unsized(ctx, w.entry, w.key, akind, sized_by)
            moves = _kame_walk_say_refusal(w, akind, sc2, applied, exc, rung or sized_by)
            row(w, "refused", akind, sc2, applied, rung or sized_by, progress=prog)
            if _KJ is not None:
                _KJ.record_refusal(identity=w.entry, key=w.key, exc=exc, status=sc2, kind=akind,
                                   rest=applied, sized_by=rung or sized_by)
            if moves:
                state["last_failed"] = (w.entry, w.key)
            _kame_note_closed(state, (w.entry, w.key), akind, exc, sc2)
            _log_failure(ctx["call_type"], ctx.get("model_short", ""), w.key, exc, akind, applied, sc2, w.entry,
                         by_id[w.entry].keys if w.entry in by_id else [w.key], label=rung)
            state["last_kind"] = akind
            if akind in ("auth", "revoked"):
                PrintStyle.warning(f"[KAME] {ctx['call_type']}|{ctx.get('model_short', '')} "
                                   f"{_key_display_auth(w.key)} {_friendly_error_msg(akind, applied, sc2, exc)}"
                                   f"{_retirement_suffix(w.entry, w.key)}")
        state["last_exc"] = exc
        fl = ctx.get("flight")
        if isinstance(fl, dict) and own:
            fl["refusals"] = int(fl.get("refusals") or 0) + 1
            fl["last"] = _KAME_EVENT_REASON.get(state["last_kind"], state["last_kind"])
        r = _kame_core_refusal(kind, w, exc, retry, named, cs.tokens)
        pool = len(by_id[w.entry].keys) if w.entry in by_id else None
        carried = cs.carried
        sign = D.note_refusal(cs, ledger, r, leg=w.cs_leg, domain=w.domain, pool_size=pool)
        if cs.carried > carried:
            # a copy already out took its place: the reply's next request, and no key "takes over" later
            state["sends"][w.entry] = state["sends"].get(w.entry, 0) + 1
            state["last_failed"] = None
        close_leg(w)            # the core closed it; nothing is left to close unless it no longer had it
        if kind in (D.CREDENTIAL, D.BILLING):
            state["marks"] |= {("*", w.fp), (D.paid_from(w.entry), w.fp), (w.entry, w.fp)}
        if terminal or kind in (D.CREDENTIAL, D.BILLING):
            _kame_walk_unstick(cs, entries, state["marks"])
        if kind == D.MODEL_BUSY and sign:
            _kame_health_note(w.entry, False, call_id)
            stats.forget(w.entry)
            if aux is not None and aux.budget.klass != "cosmetic":
                aux.requests = max(0, aux.requests - 1)    # 1.8.2.9 review H1: a busy answer costs no quota
        _kame_ledger_touch()

    def close_open(outcome):
        """Every request still open gets its one row (A4) as it is closed without an answer."""
        race = state["race"]
        for w in legs_open():
            try:
                row(w, outcome, progress=(race.progress.get(w.leg_no) if race is not None else None) or {})
            except Exception:
                pass
            close_leg(w)

    def overdue(w):
        """L7's one exception: a leg silent past its ceiling (or quiet past its bound after a thought) is a dead
        connection."""
        race = state["race"]
        w.done = True
        task = race.tasks.get(w.leg_no) if race is not None else None
        if task is not None and not task.done():
            task.cancel()
        r = D.Refusal(D.DEAD_CONNECTION, w.entry, w.fp, at=time.monotonic())
        if D.note_refusal(cs, ledger, r, leg=w.cs_leg, domain=w.domain,
                          pool_size=len(by_id[w.entry].keys) if w.entry in by_id else None):
            _kame_health_note(w.entry, False, call_id)
        close_leg(w)            # the core closed it, unless it no longer had it
        row(w, "refused", "timeout", None,
            progress=(race.progress.get(w.leg_no) if race is not None else None) or {})
        _kame_event("failure", w.entry, w.key,
                    reason=f"no answer after {_fmt_duration(time.monotonic() - w.started_mono)} - the connection "
                           "is taken as dead and another is asked")
        _kame_ledger_touch()

    async def won(w):
        """An answer is being written: it is noted, and the requests that may not stay beside it are closed."""
        _kame_walk_won(ctx, state["race"], w, cs, ledger, stats, entries, reasoning, state["sends"])
        await _kame_walk_close_losers(ctx, state["race"], walked, w, cs, ledger, stats, entries, reasoning, call_id,
                                      row, state["race"].stay)

    def lose(w):
        """An answer that went silent gives way to one that spoke meanwhile: it lost, and says nothing of its model."""
        state["race"].tasks[w.leg_no].cancel()
        row(w, "lost", progress=state["race"].progress[w.leg_no])
        close_leg(w)

    async def finish(leg_no, result=None):
        return await _kame_walk_finish(self, ctx, state["race"], walked, leg_no, cs, ledger, stats, entries,
                                       identity, st, call_started, call_id, state["attempt_no"], reasoning, stream,
                                       state["failures"], result=result, sends=state["sends"])

    async def look():
        """What happened since the last look: first signs, a win, legs that ended, legs past their ceiling. Returns
        the call's result when it is over, else ``_KAME_WALK_AGAIN``."""
        race = state["race"]
        if race is None:
            return _KAME_WALK_AGAIN
        now = time.monotonic()
        for w in legs_open():
            prog = race.progress.get(w.leg_no) or {}
            if prog.get("first_sign_at") and w.cs_leg.first_sign_at is None:
                cs.sign(w.entry, w.fp, now - max(0.0, time.time() - float(prog["first_sign_at"])), leg=w.cs_leg)
        _kame_hear_lost(race, walked, cs, ledger, stats, by_id, call_id, row)     # R6 (M4): kept at a claim
        # the winner: its first visible chunk claimed the race, and its answer is read (1.9.1.5: at its end, when it may
        # still give way to another)
        if race.holder(walked) is not None and not await _kame_walk_hold(self, ctx, race, walked, won, lose):
            return await finish(race.winner)
        for leg_no in sorted(walked):
            w = walked[leg_no]
            task = race.tasks.get(leg_no)
            if w.done or task is None or not task.done():
                continue
            if task.cancelled():
                if race.provisional is None and race.winner is None:
                    # nobody in the race closed it: the request itself was stopped (the host's cancel), and the call
                    # stops with it (1.8.2.7 N10) - its row says so
                    row(w, "user_stop", progress=race.progress.get(leg_no) or {})
                    close_leg(w)
                    raise asyncio.CancelledError()
                # closed by the race itself: a leg that thought first closes the silent ones (the provisional
                # winner); it lost, and its request is written (A4)
                row(w, "lost", progress=race.progress.get(leg_no) or {})
                close_leg(w)
                continue
            exc = task.exception()
            if exc is None:
                result = task.result()
                prog = dict(race.progress.get(leg_no) or {}, usage=_kame_usage(result, w.asked))     # 1.9.1.1 K4
                verdict = race.whole(leg_no, not _kame_result_is_empty(result), prog.get("any"))
                if verdict == "waits":
                    continue
                if verdict:
                    return await finish(leg_no, result=result)
                # an empty answer (no content at all): the key is fine, the next one is asked; bounded
                beside = race.spares(w) and len(legs_open()) > 1
                close_leg(w)
                if beside:
                    # a copy (the fan) or a try came back empty while the reply's own request is out: nothing is lost
                    row(w, "empty", progress=prog)
                    if w.role == D.WHY_TRY:
                        _kame_health_note(w.entry, False, call_id)      # nothing to time: not tried on every reply
                    continue
                if state["empty_budget"] <= 0:
                    row(w, "empty", progress=prog)
                    close_open("lost")
                    await _kame_walk_cancel(race)
                    return result
                state["empty_budget"] -= 1
                empty_counts[w.key] = empty_counts.get(w.key, 0) + 1
                row(w, "empty", progress=prog)
                if empty_counts[w.key] >= 2:
                    _mark_key_health(w.entry, w.key, False, 3, "other")
                cs.refused(D.Refusal(D.EMPTY, w.entry, w.fp, at=time.monotonic()), leg=w.cs_leg)
                # 1.0.6 / 1.0.9, unchanged: an empty answer moves to the next key; with no other key this reply may
                # use (one key; or text on the screen and its model's keys all tried), the same key is asked again
                # - the budget above bounds it, and its second empty rests it 3 s. Never a wait with nothing to ask.
                state["marks"].add((w.entry, w.fp))
                _kame_walk_unstick(cs, entries, state["marks"])
                continue
            if _KAME_PASSTHROUGH_EXC and isinstance(exc, _KAME_PASSTHROUGH_EXC):
                await _kame_walk_cancel(race)
                raise exc
            if isinstance(exc, (asyncio.CancelledError, _KameSwitchModel)):
                row(w, "lost", progress=race.progress.get(leg_no) or {})
                close_leg(w)
                continue
            if (ctx.get("stitcher") is not None and _KS is not None and w.entry not in _KAME_NO_PREFILL
                    and _KS.refuses_prefill(_evidence_text(exc))):
                # a provider that will not continue from the model's own turn: learnt once, continued with a user turn
                _KAME_NO_PREFILL.add(w.entry)
                close_leg(w)
                _kame_event("recovery", w.entry, w.key, reason="provider refuses a prefill: continuing with a user turn")
                continue
            judge_refusal(w, exc, time.monotonic() - w.started_mono)
            if _KAME_CAROUSEL_DISABLED:
                # 1.8.1.0: the key is sized and rested; what happens next is Agent Zero's own retry
                await _kame_walk_cancel(race)
                _kame_wait_notice_finish(st, "stopped")
                raise _kame_with_retry_hint(exc, state["last_kind"])
            hopeless = _kame_walk_hopeless(cs, entries, ledger, state["no_fix"], state["denied"])
            if hopeless is not None and not race.hold:
                await _kame_walk_cancel(race)
                _kame_wait_notice_finish(st, "stopped")
                _kame_event("surfaced", w.entry, w.key, reason=f"{hopeless}; handed to Agent Zero",
                            code=_evidence_status(exc), detail=str(exc), error_type=type(exc).__name__)
                raise _kame_with_retry_hint(exc, state["last_kind"])
        # L7: only a leg silent past its ceiling is ever closed while no leg has won
        for leg in D.overdue_legs(cs, stats, now):
            w = next((x for x in legs_open() if x.cs_leg is leg), None)
            if w is not None:
                overdue(w)
        # a leg that showed thoughts and then went quiet past its quiet bound (1.8.4.3) is a dead connection too
        if race.provisional is not None and race.winner is None and race.provisional in walked \
                and not walked[race.provisional].done and race.last_work_at is not None:
            w = walked[race.provisional]
            bound = _kame_quiet_bound(w.entry, reasoning)
            bound = D.leg_ceiling_s(w.entry, stats) if bound is None else max(float(bound), 1.0)
            if now - race.last_work_at >= bound:
                overdue(w)
                race.provisional = None
                # the thoughts that reached the screen are not an answer: the reply may still move on
                ctx["progress"]["reasoning"] = False
        if stream and _kame_main(ctx) and aux is None and legs_open() and now >= state["silent_next"] \
                and race.provisional is None and race.winner is None:
            state["silent_next"] = now + _KAME_SILENT_LINE_EVERY_S
            _kame_say(ctx, "silent", st, seconds=max(0.0, time.perf_counter() - call_started),
                      extras=[f"{_kame_live_name(x)} is asking too"
                              for x in dict.fromkeys(w.entry for w in legs_open() if w.entry != identity)])
        return _KAME_WALK_AGAIN

    try:
        while True:
            out = await look()
            if out is not _KAME_WALK_AGAIN:
                return out
            if await _kame_walk_written(self, ctx, state["race"], walked):
                continue
            if aux is not None and aux.spent() and not cs.legs:
                await _kame_walk_cancel(state["race"])
                return await _kame_aux_stop(self, ctx, aux, identity)
            _kame_flight_asking(ctx, [x.entry for x in legs_open()])
            now = time.monotonic()
            act = _kame_walk_act(ctx, cs, candidates(), entries, ledger, stats, reasoning, now)
            if aux is not None and aux.budget.klass == "cosmetic" and entries:
                act = _kame_aux_leg(act, cs, ledger, aux, entries[0], now, stream, reasoning)
            act = _kame_walk_filter(act, cs, ledger, stats, now, cross=cross)
            if act.do == "send":
                e = by_id.get(act.entry)
                key = _kame_walk_pick(e, act.keys, act.role, act.why) if e is not None else None
                if key is None:
                    if act.role == D.FAN and e is not None:
                        # a copy that finds no key is skipped: the key it wanted is the one the reply asks next
                        cs.copied(e.identity)
                        continue
                    # the pool could not give a key the core allowed (a leg and only a reserve key): no leg now
                    await asyncio.sleep(_KAME_WALK_TICK_S)
                    continue
                race = state["race"]
                if race is None or not legs_open():
                    # a new attempt: the answer the user saw is continued, or started clean. A request of the old race
                    # still running is only being heard (R6) and nobody waits for it: joined to that race, whose winner
                    # was the cut answer, every new answer was thrown away (1.9.0.7 to 1.9.1.4: 12 good ones of 12)
                    if race is not None:
                        _kame_walk_close_race(race)
                    state["attempt_no"] += 1
                    walked.clear()
                    race = state["race"] = _KameRace(ctx)
                    race.watch = stream
                    ctx.pop("quiet_longest", None)
                    _kame_prepare_continuation(e.model, ctx, e.identity)
                    if ctx["progress"].get("any") or ctx["progress"].get("reasoning"):
                        ctx["shown"] = True
                    ctx["progress"]["any"] = False
                    ctx["progress"]["reasoning"] = False
                    ctx["progress"]["first_sign_at"] = None
                    ctx["progress"]["first_text_at"] = None
                    if state["attempt_no"] > 1:
                        await _kame_honor_intervention()
                    if state["wait_since"] is not None:
                        _kame_wait_notice_finish(st, "resumed")
                        state["wait_since"] = None
                if stream:
                    _kame_seed_quiet(e.identity)     # 1.8.4.3 (A4): the quiet bound's history, once
                fp = e.fp[key]
                leader = cs.leader()
                lead = leader.entry if leader is not None else None
                at = time.monotonic()
                ledger.sent(act.entry, fp, cs.conv, act.domain, at=at, role=act.role, bucket=act.bucket, lead=lead)
                cs_leg = cs.open(act, fp, at)
                state["sends"][e.identity] = state["sends"].get(e.identity, 0) + (not cs_leg.copy)
                ctx["sent"] = ctx.get("sent", 0) + 1          # 1.9.1.6: all of them, what the agent is told it cost
                leg_no = len(race.tasks)
                w = _KameWalked(leg_no, e.identity, key, fp, act.domain, time.time(), at, cs_leg,
                                bucket=act.bucket or ledger.bucket_of(e.identity))
                walked[leg_no] = w
                token, why_token = _KAME_LEG_ROLE.set(act.role), _KAME_LEG_WHY.set(act.why)
                w.asked = _kame_main(ctx) and _KameAsked(ctx.get("messages"))
                json_token = _KAME_JSON_REPLY.set(w.asked)
                try:
                    race.start_with(leg_no, key, e.run_for_key(key), identity=e.identity,
                                    heard=_kame_to_hear(act.why, act.role), free=ledger.is_free(fp, w.bucket))
                finally:
                    _KAME_JSON_REPLY.reset(json_token)
                    _KAME_LEG_WHY.reset(why_token)
                    _KAME_LEG_ROLE.reset(token)
                if aux is not None:
                    aux.requests += 1
                    aux.sent += 1
                _kame_walk_count_extra(act, e.identity == identity)
                lf = state["last_failed"]
                if lf is not None and lf[0] == e.identity and lf[1] != key and w.own:
                    # v1.8.1.0: the half of the story the timeline used to miss - which key took over
                    _kame_event("switch", e.identity, key, reason="took over")
                    state["last_failed"] = None
                _kame_walk_say_send(ctx, st, w, identity, state["attempt_no"], said, by_id, lead, cs.raced)
                fl = ctx.get("flight")
                if isinstance(fl, dict):
                    fl["attempt"] = state["attempt_no"]
                    if w.own:
                        fl["key"] = _key_short_id(key)
                    fl["racing"] = list(dict.fromkeys(by_id[x.entry].label for x in legs_open() if x.entry != identity))
                _kame_flight_asking(ctx, [x.entry for x in legs_open()])
                _kame_ledger_touch()
                await asyncio.sleep(0)
                continue
            if act.do == "raise" and not _kame_answer_open(state["race"]):
                close_open("lost")
                await _kame_walk_cancel(state["race"])
                raise _kame_walk_raise(act, ctx, identity, state["first_error"], state["last_exc"],
                                       state["last_kind"], st)
            # wait: a leg ends, the race is claimed, or the core's time comes
            until = act.until if act.until is not None else time.monotonic() + _KAME_WALK_TICK_S
            if state["wake"] and time.monotonic() < state["wake"] < until:
                until = state["wake"]           # a key the pool held comes back first
            if not cs.legs:
                if state["wait_since"] is None:
                    state["wait_since"] = time.time()
                    if not st.cold_since:
                        st.cold_since = state["wait_since"]
                    st.sleep_count += 1
                    st.waited = True
                blk = None
                if aux is None and _kame_main(ctx):
                    blk_cands = state.get("cands") or candidates()
                    blk = _kame_blocking_view(D.blocking(blk_cands, ledger, cs.conv, time.monotonic()), ledger,
                                              blk_cands)
                shown = act
                if act.why == D.B_RESTS and state["wake"] and state["wake"] > float(act.until or 0.0):
                    # keys held by the pool (not by the ledger): the line says when the first of them is back
                    shown = D.Action("wait", until=state["wake"], why=act.why)
                _kame_walk_say_wait(ctx, st, shown, said, state["wait_since"], blk)
                back = float(shown.until) if shown.until is not None else until
                if aux is not None and max(until, back) - time.monotonic() > aux.remaining():
                    # the memo (the next job of the class turned away) only when keys rest past the budget: a busy
                    # model or a lock says nothing about the keys (review N1/H1)
                    return await _kame_aux_stop(self, ctx, aux, identity, rest=(shown.why == D.B_RESTS))
            slice_s = max(0.0, min(until - time.monotonic(), _KAME_WALK_TICK_S))
            if 0.0 < slice_s < _kame_clock_tick():
                slice_s += _kame_clock_tick()
            race = state["race"]
            waiters, claim_waiter = [], None
            if race is not None and cs.legs:
                waiters = [race.tasks[w.leg_no] for w in legs_open() if not race.tasks[w.leg_no].done()]
                if race.listens:
                    claim_waiter = asyncio.ensure_future(race.claimed.wait())
                    waiters.append(claim_waiter)
            try:
                if waiters:
                    await asyncio.wait(waiters, timeout=slice_s, return_when=asyncio.FIRST_COMPLETED)
                else:
                    await asyncio.sleep(slice_s)
            finally:
                if claim_waiter is not None and not claim_waiter.done():
                    claim_waiter.cancel()
            if not cs.legs:
                await _kame_honor_intervention()
    except BaseException as stop:
        # A4: every request still open ends with its row - the user's stop (a cancel, Agent Zero's intervention)
        # writes ``user_stop``, anything else ``lost``
        user = isinstance(stop, asyncio.CancelledError) or bool(
            _KAME_PASSTHROUGH_EXC and isinstance(stop, _KAME_PASSTHROUGH_EXC))
        close_open("user_stop" if user else "lost")
        _kame_wait_notice_finish(st, "stopped")
        await _kame_walk_cancel(state["race"], quiet=True)
        raise
    finally:
        _kame_ledger_touch()


#: ``_kame_walk_finish`` says the answer was cut after text and the walk goes on (the stitch).
_KAME_WALK_AGAIN = object()

#: 1.9.1.5: an answer has won when it ends, not when it begins. Of 425 that began in the owner's Agent Zero 47 broke, most
#: with a 503 within 2 s of the first word, 11 silent until the 45 s cut; the first word had closed every other request, so
#: each break started the wait again from zero (his step of 2026-12-20 14:24: 860 s), and what another model said meanwhile
#: was thrown away. While an answer of Agent Zero's own (``_kame_redrawn``) is written, the requests on keys their provider
#: called free stay open (they are paid for, and end with it; on other keys their words would cost money: closed as before).
#: It gives way to one that spoke meanwhile when it breaks, or says nothing for this long and for as long as it had been
#: written (what writing it again costs) ...
_KAME_GIVE_WAY_S = 3.0
#: ... and with nobody to take its place it is a silent request again after this long: the reply asks beside it.
_KAME_ASK_AGAIN_S = 6.0


def _kame_written(owner, ctx, race, now):
    """How the answer being written stands (``race.hold``) and, while it ``goes on``, until when it may be silent. ``over``:
    it ended, or was silent for the quiet limit (A14), and is read now; ``gives way``; ``silent``."""
    if race.tasks[race.winner].done():
        return "over", now
    quiet_s = _kame_answer_quiet_for(owner, ctx)
    if quiet_s <= 0.0:
        return "goes on", float("inf")
    last = ctx["progress"].get("last_item_at") or race.claim_at
    if any(not turn.done() for turn, _text in race.waiting.values()):
        then, limit = "gives way", max(_KAME_GIVE_WAY_S, last - race.claim_at)
    else:
        then, limit = "silent", _KAME_ASK_AGAIN_S
    if now - last >= quiet_s:
        return "over", now
    return ("goes on", last + min(limit, quiet_s)) if now - last < limit else (then, now)


async def _kame_walk_hold(owner, ctx, race, walked, won, lose) -> bool:
    """The walk's look at an answer being written. ``False``: there is none, or it is over."""
    if not race.hold:
        return False
    race.claimed.clear()
    if race.winner not in race.won:
        await won(walked[race.winner])
    how, _until = _kame_written(owner, ctx, race, time.monotonic())
    if how == "gives way":
        lose(walked[race.winner])
        race.give_way()
    return how != "over"


def _kame_answer_open(race) -> bool:
    """Whether an answer is being written, silent or not: it may go on, so nothing ends the reply meanwhile."""
    return race is not None and race.hold


async def _kame_walk_written(owner, ctx, race, walked) -> bool:
    """While an answer is being written nothing is asked: this waits for the end of a request, one that speaks, or the
    moment its silence counts. ``False``: there is something to ask (no answer is being written, or it went silent with
    nobody to take its place: the core is shown a request silent since its last word)."""
    if not _kame_answer_open(race):
        return False
    now = time.monotonic()
    how, until = _kame_written(owner, ctx, race, now)
    if how == "silent":
        leg = walked[race.winner].cs_leg
        leg.first_sign_at, leg.asked_at = None, ctx["progress"].get("last_item_at") or race.claim_at
        return False
    if how == "goes on":
        spoke = asyncio.ensure_future(race.claimed.wait())
        running = [race.tasks[w.leg_no] for w in walked.values() if not w.done and not race.tasks[w.leg_no].done()]
        try:
            await asyncio.wait([spoke, *running], timeout=min(until - now, _KAME_WALK_TICK_S) + _kame_clock_tick(),
                               return_when=asyncio.FIRST_COMPLETED)
        finally:
            spoke.cancel()
    return True


def _kame_walk_won(ctx, race, w, cs, ledger, stats, entries, reasoning, sends):
    """A leg won. L10: the core judges R1a and notes the answer before the losers are closed; once per leg. Returns its first
    word's wait and the reply row's "answered on the Nth ask"."""
    if w.leg_no in race.won:
        return race.won[w.leg_no]
    D, now = _KD, time.monotonic()
    prog = race.progress.get(w.leg_no) or {}
    first = prog.get("first_text_at") or prog.get("first_sign_at")
    first_s = max(0.0, float(first) - w.started_wall) if first else max(0.0, now - w.started_mono)
    # a copy (the fan): the reply waited since the request it copies left, and that is how long its model took
    first_s += max(0.0, w.cs_leg.started_at - w.cs_leg.asked_at)
    # the requests this call sent to the model that answered. Its copies are the same ask on other keys, but one that
    # answered when every request it copies had failed is the next ask
    asks = int((sends or {}).get(w.entry, 1))
    if w.cs_leg.role == D.FAN and not any(x.entry == w.entry for x in cs.own_legs()):
        asks += 1
    cands = _kame_walk_candidates(entries, ledger, reasoning, True)
    D.note_win(cs, cands, ledger, stats, w.entry, w.fp, now, first_word_s=first_s)
    _kame_flight_asking(ctx, [w.entry])       # 1.9.1.3: from here the reply is this model's
    _kame_ledger_touch()
    _kame_learn_quiet(ctx, race, w.leg_no, w.entry)
    race.won[w.leg_no] = (first_s, asks)
    return race.won[w.leg_no]


async def _kame_walk_close_losers(ctx, race, walked, w, cs, ledger, stats, entries, reasoning, call_id, row,
                                  stay=frozenset()) -> None:
    """The requests that lost: closed at the win (they are paid), each with its row, but those that ``stay`` beside an
    answer being written; a probe is heard, never cut (R6, M4)."""
    now = time.monotonic()
    cands = _kame_walk_candidates(entries, ledger, reasoning, True)
    if not stay:
        _kame_hear_lost(race, walked, cs, ledger, stats, {e.identity: e for e in entries}, call_id, row,
                        winner=w.leg_no)
    for other in walked.values():
        if other is w or other.done or other.leg_no in stay:
            continue
        other.done = True
        cs.close(other.entry, other.fp, other.cs_leg)
        otask = race.tasks.get(other.leg_no)
        if otask is not None and not otask.done():
            otask.cancel()
        oprog = race.progress.get(other.leg_no) or {}
        row(other, "lost", progress=oprog)
        if not other.own or other.entry == w.entry:
            continue        # 1.9.1.5: a model that answered on another key is not late, and a copy is not judged: the
            #                 request it copies is
        p95 = stats.first_word_q(other.entry, 0.95)
        silent_for = now - other.started_mono
        cand = next((c for c in cands if c.entry == other.entry), None)
        limit = p95 if p95 is not None else (_KD.trigger_s(cand, stats) if cand is not None else 30.0)
        if not oprog.get("first_sign_at") and silent_for >= limit:
            _kame_health_note(other.entry, False, call_id)      # silent past its p95 while another answered
    await _kame_walk_cancel(race, keep=w.leg_no, spare=race.heard | stay)


async def _kame_walk_finish(owner, ctx, race, walked, leg_no, cs, ledger, stats, entries, identity, st, call_started,
                            call_id, attempt_no, reasoning, stream, failures, result=None, sends=None):
    """A leg won (its first visible chunk, or a whole answer): the losers are closed, then the winner's stream is read to
    its end. A stream cut after text is continued by the walk on the same model (``_KAME_WALK_AGAIN``). 1.9.1.5: an answer
    written beside other requests (``race.hold``) is here at its end: cut, it gives way to them, else they are closed."""
    D = _KD
    w = walked[leg_no]
    prog = race.progress.get(leg_no) or {}
    first = prog.get("first_text_at") or prog.get("first_sign_at")
    by_id = {e.identity: e for e in entries}
    first_s, asks = _kame_walk_won(ctx, race, w, cs, ledger, stats, entries, reasoning, sends)

    def row(x, outcome, kind="", status=None, rest=None, rest_source="", progress=None):
        _kame_walk_row(ctx, x, outcome, kind, status, rest, rest_source, call_started, st, call_id, attempt_no,
                       progress, cs)
    held = race.hold
    if not held:
        await _kame_walk_close_losers(ctx, race, walked, w, cs, ledger, stats, entries, reasoning, call_id, row)
    task = race.tasks[leg_no]
    if result is None:
        try:
            # v1.9.0.1 (A14): an answer that began and went silent is cut here and continued below
            result = await _kame_with_answer_watch(owner, ctx, lambda: task, shown=True)
        except BaseException as exc:
            if _KAME_PASSTHROUGH_EXC and isinstance(exc, _KAME_PASSTHROUGH_EXC):
                raise
            if isinstance(exc, asyncio.CancelledError):
                # the call itself was stopped while the answer streamed (the user's stop, the host's cancel): never a
                # cut to continue - the stop goes on as it came, with the answer's own request closed
                if not task.done():
                    task.cancel()
                w.done = True
                cs.close(w.entry, w.fp, w.cs_leg)
                _kame_walk_row(ctx, w, "user_stop", "", None, None, "", call_started, st, call_id, attempt_no, prog,
                               cs)
                raise
            # the answer was cut after text: plain text is continued on the same model (the stitch; 1.9.1.9: on any model
            # of the list after ``CUT_OWN_S``), Agent Zero's own JSON reply is written again by whichever answers first
            w.done = True
            if ctx["progress"].get("any"):
                _KAME_COUNTS["stream_drops"] += 1
                seen = ctx["progress"].get("full_text") or ctx.get("stitch_seen", "")
                if _kame_redrawn(ctx, seen):
                    ctx.pop("stitch_seen", None)
                    _kame_event("stitch", w.entry, w.key,
                                reason="the answer was cut - it is written again from the start, in place of the cut one")
                else:
                    ctx["stitch_seen"] = seen
                    cs.seen, cs.seen_entry = True, w.entry
                    ctx["cut_at"], ctx["anyone_goes_on"] = time.monotonic(), False
                ctx["text_shown"] = True
            stitcher = ctx.get("stitcher")
            if stitcher is not None:
                if ctx["progress"].get("first_sign_at") and not stitcher.forwarded:
                    ctx["resume_noprogress"] = int(ctx.get("resume_noprogress") or 0) + 1
                    if ctx["resume_noprogress"] >= 2:
                        ctx.pop("stitch_seen", None)
                elif stitcher.forwarded:
                    ctx["resume_noprogress"] = 0
            kind, retry, named = _kame_kind(exc, w.entry, cs.tokens)
            if kind in D.REQUEST_KINDS:
                kind = D.DEAD_CONNECTION         # text was shown, so the request itself is fine: asked again
            applied, akind, sc, rung, sized_by = _kame_decide_failure(w.entry, w.key, exc,
                                                                     elapsed=time.monotonic() - w.started_mono)
            _kame_walk_row(ctx, w, "refused", akind, sc, applied, rung or sized_by, call_started, st, call_id,
                           attempt_no, prog, cs)
            D.note_refusal(cs, ledger, _kame_core_refusal(kind, w, exc, retry, named), leg=w.cs_leg, domain=w.domain,
                           pool_size=len(by_id[w.entry].keys) if w.entry in by_id else None)
            cs.close(w.entry, w.fp, w.cs_leg)
            cs.new_race()
            if held:
                race.give_way()                   # 1.9.1.5: the others are still out: nothing starts again from zero
            if _lvl_normal():
                PrintStyle.warning(f"[KAME] {ctx['call_type']}|{ctx.get('model_short', '')} {_key_display(w.key)} "
                                   "⚠️ mid-stream drop after partial output → rotating + retrying")
            return _KAME_WALK_AGAIN
    if held:
        await _kame_walk_close_losers(ctx, race, walked, w, cs, ledger, stats, entries, reasoning, call_id, row)
    w.done = True
    cs.close(w.entry, w.fp, w.cs_leg)
    if ctx.get("stitcher") is not None:
        result = await _kame_finish_continuation(ctx, result)
    # the pool's record of an answer (1.8.x), for the model that answered
    other = w.entry != identity
    ctx["facts"] = {"attempts": max(1, asks), "sent": int(ctx.get("sent") or 1),
                    "waited_s": (time.time() - st.cold_since) if (st.sleep_count and st.cold_since) else 0.0}
    _kame_say_recovered(ctx, st, call_started)
    _kame_status_release(st)
    _mark_key_health(w.entry, w.key, True)
    _kame_learn_key(w.entry, w.key, dict(ctx, progress=prog), w.started_wall)
    if _KH is not None:
        try:
            _KH.HEDGE_TRACKER.record_latency(w.entry, first_s, stream=stream, reasoning=reasoning)
        except Exception:
            pass
    if stream and first:
        _kame_remember_first_word(ctx, w.entry, reasoning, first_s)
    token = None
    if other:
        token = _KAME_FALLBACK_HOP.set({"origin": identity, "to": w.entry, "why": _kame_walk_why(cs, identity)})
    try:
        _kame_after_answer(w.entry, ctx, call_started)
    finally:
        if token is not None:
            _KAME_FALLBACK_HOP.reset(token)
    _kame_walk_row(ctx, w, "ok", "", None, None, "", call_started, st, call_id, attempt_no,
                   dict(prog, usage=_kame_usage(result)), cs)        # 1.9.1.1 K4
    if other:
        with _KAME_LOCK:
            _KAME_SPEED_STATS["model_switches"] += 1
            _KAME_LAST_MODEL_SWITCH.clear()
            _KAME_LAST_MODEL_SWITCH.update({"from": identity, "to": _kame_model_label(w.entry),
                                            "reason": _kame_walk_why(cs, identity) or "faster", "at": time.time()})
    elif w.role == "leg":
        ctx["backup_won"] = True
        with _KAME_LOCK:
            _KAME_SPEED_STATS["backup_wins"] += 1
    if failures:
        _kame_event("recovery", w.entry, w.key, reason=f"answered on attempt {max(attempt_no, asks)}")
    recap = _storm_end(w.entry)
    if recap and _lvl_normal() and not _lvl_verbose() and _KAME_COLLAPSE_STORM_LOGS and not _KAME_LOG_FULL_ERRORS:
        PrintStyle.success(f"[KAME] {ctx['call_type']}|{ctx.get('model_short', '')} ☀️ storm over — "
                           f"{recap[0]} failures over {_fmt_duration(recap[1])} · resuming")
    if st.sleep_count > 0:
        _kame_wait_notice_finish(st, "resumed")
    if _lvl_verbose():
        PrintStyle(font_color="#85C1E9").print(
            f"[KAME] {ctx['call_type']}|{ctx.get('model_short', '')} ✅ {_key_display(w.key)} "
            f"in {time.perf_counter() - call_started:.1f}s")
    return result


def _kame_walk_why(cs, identity) -> str:
    """Why the reply is answered by another model than its own, in the reply row's words."""
    kinds = [r.kind for r in cs.refusals if r.entry == identity]
    if any(k == _KD.MODEL_BUSY for k in kinds):
        return "busy"
    if any(k in _KD.REQUEST_KINDS for k in kinds):
        return "refused"
    if any(k in (_KD.DAY_SPENT, _KD.MINUTE_SPENT) for k in kinds):
        return "quota"
    return "slow"


def _kame_cross_allowed(ctx) -> bool:
    """1.8.2.9 (G1): on Agent Zero's Responses transport with native function tools a Gemini function-call turn needs
    its own signature, so no other model may be asked BESIDE the reply. The sequential walk to the next model (after
    a refusal) is unchanged."""
    kwargs = ctx.get("kwargs") or {}
    if kwargs.get("responses_input_items") or kwargs.get("previous_response_id"):
        return False
    if kwargs.get("a0_responses_function_tools"):
        return False
    return str(kwargs.get("a0_api_mode") or "").lower() != "responses"


def _kame_walk_filter(act, cs, ledger, stats, now, cross=True):
    """The user's settings over the core's action: ``hedge_mode: off`` opens no leg beside an open one,
    ``hedge_max_legs`` caps the open legs below the core's own MAX_LEGS (its default, 3, is the core's), and
    ``model_switch: never`` was applied to the candidates already. ``cross`` False (G1, ``_kame_cross_allowed``):
    a leg beside an open one stays on a model already open. At the stock cap a stalled call's leg passes, as it
    passes the core's L8 (S1); a cap the user lowered holds it too."""
    try:
        other_model = bool(cs.legs) and all(leg.entry != act.entry for leg in cs.legs)
        cap = _kame_legs_cap()
        # the fan's copies hold no place, and a lowered cap gets none (``kame_decide.fan_copies``)
        over = act.role != _KD.FAN and len(cs.own_legs()) >= cap \
            and not (act.why == _KD.WHY_STALL and cap >= _KD.MAX_LEGS)
        if act.do == "send" and cs.legs and (over or (not cross and other_model)):
            waits = [leg.started_at + _KD.leg_ceiling_s(leg.entry, stats) for leg in cs.legs
                     if leg.first_sign_at is None]
            until = min(waits) if waits else now + _KD.IDLE_CHECK_S
            return _KD.Action("wait", until=max(until, now + _KD.MIN_WAIT_S), why="legs")
    except Exception:
        pass
    return act


def _kame_walk_any_free(cs, entries) -> bool:
    """Is any key of this reply's candidates free of the call's own marks (and of the pool's holds, mirrored into
    them)? With text on the screen, only its model counts; a model that refused the request is asked no more. Never raises."""
    try:
        gone = cs.refused_entries()
        pool = [x for x in entries if x.identity not in gone
                and not (cs.seen and cs.seen_entry and x.identity != cs.seen_entry)]
        return any(not _KD.refused_key(cs.bad_keys, x.identity, fp) for x in pool for fp in x.fp.values())
    except Exception:
        return True


def _kame_asks_again(cs, entry, kind) -> bool:
    """1.9.1.6: whether a model whose own answer broke stays in the reply (the first time). Nothing is handed to Agent Zero
    then: the page and the log said "surfaced" of a reply that went on and was answered."""
    return kind == _KD.BROKEN_ANSWER and not any(r.kind == kind and r.entry == entry for r in cs.refusals)


def _kame_walk_unstick(cs, entries, marks) -> None:
    """Plan 1.1 "today's handling, unchanged": a call's own marks never leave a reply with nothing to ask (tools/chaos.py: one
    key, a 401, a wait for ever). With no key free, those a bad credential, an empty balance or an empty answer put on one are
    taken off: it rests on the pool's own (escalating) time and is asked again. 1.9.1.6: also when it is the last free MODEL
    that goes, refusing the request; and every such mark, not the last one's alone."""
    if marks and not _kame_walk_any_free(cs, entries):
        cs.bad_keys -= marks
        marks.clear()


#: 1.9.1.6: a key denied one model by name (its other models stay), in place of the status of a bare denial.
_KAME_ONE_MODEL = "model"


def _kame_denied_how(exc, status):
    """What a denial closes for its key: this model, when its words name it, or the key (its status: a bare one)."""
    return _KAME_ONE_MODEL if _KQ is not None and _KQ.names_one_model(_evidence_text(exc)) else status


def _kame_note_closed(state, pair, kind, exc, status) -> None:
    """What this refusal says of its key and model for the rest of the reply: nothing a clock fixes (``no_fix``), a denial
    (``denied``), or neither any more. Read by ``_kame_closed_doors``."""
    if kind == "insufficient_quota" and _no_clock_fixes(exc):
        state["no_fix"].add(pair)
    else:
        state["no_fix"].discard(pair)
    if kind == "denied" or (pair[1] == _KAME_OWN_KEY and kind in ("auth", "revoked")):
        # Agent Zero's own key, refused at its door: KAME has no other for this model, and no rest for it either
        state["denied"][pair] = _kame_denied_how(exc, status)
    else:
        state["denied"].pop(pair, None)


def _kame_closed_doors(pairs, no_fix, denied):
    """Why each key still in this call can answer nothing, or ``None`` for one that may. STATE 70 (Hermes 1.8.2.7 H1): a bare
    denial counts for every model of the call (else a two-model chain waited for ever); 1.9.1.6: one that names its model,
    for that model, and one of Agent Zero's own key, which is another key at each provider, too."""
    bare = {k for (_e, k), how in denied.items() if how != _KAME_ONE_MODEL and k != _KAME_OWN_KEY}
    with _KAME_LOCK:
        # 1.8.x, unchanged: a key refused at the door three times (a bad or revoked key) is retired
        retired = {(e, k) for e, k in pairs
                   if (((_KAME_KEY_HEALTH.get(e) or {}).get("keys") or {}).get(k) or {}).get("retired_at")}
    return {"plan" if p in no_fix else "denied" if p in denied or p[1] in bare else "bad" if p in retired else None
            for p in pairs}


def _kame_walk_hopeless(cs, entries, ledger, no_fix, denied):
    """What no wait can fix (1.8.1.2 and 1.8.2.7): every key of every model still in this call said its plan or country
    does not include the service (``usage_not_included``, Google's FAILED_PRECONDITION), was denied this model, or was
    retired (``_kame_closed_doors``). A credential refused for the first time or an empty balance is not here: the key rests
    on the pool's own time and is asked again. ``None`` while anything else could still answer."""
    try:
        now = time.monotonic()
        refused = cs.refused_entries()
        live = [e for e in entries if ledger.missing_until(e.identity) <= now and e.identity not in refused]
        pairs = [(e.identity, k) for e in live for k in e.keys]
        why = _kame_closed_doors(pairs, no_fix, denied)
        if not pairs or None in why:
            return None
        return _KAME_HOPELESS[why.pop()] if len(why) == 1 else "no key may use a model of this reply (bad keys, denied keys)"
    except Exception:
        return None


#: ... with one reason for every key; with several (one bad key beside keys denied the model: 1.9.1.5 waited for ever, asking
#: nothing) nothing can answer either until a person fixes the keys.
_KAME_HOPELESS = {"plan": "every key: plan or country does not allow this", "denied": "every key refused this model",
                  "bad": "every key was refused at the door (a bad or revoked key)"}


def _kame_walk_raise(act, ctx, identity, first_error, last_exc, last_kind, st):
    """The core says raise: every candidate refused the request (the FIRST model's error), or the user's own
    ``max_total_wait_seconds`` ended the wait (the provider's words)."""
    _kame_wait_notice_finish(st, "stopped")
    if act.why == "max_wait":
        _kame_event("surfaced", identity,
                    reason=f"stopped waiting after {_fmt_duration(_KAME_MAX_TOTAL_WAIT_S)} (max_total_wait_seconds)",
                    detail=str(last_exc) if last_exc is not None else "",
                    error_type=type(last_exc).__name__ if last_exc is not None else "")
        if last_exc is not None:
            return _kame_with_retry_hint(last_exc, last_kind)
        return RuntimeError(f"KAME: no model of {identity} could answer; stopped waiting after "
                            f"{_fmt_duration(_KAME_MAX_TOTAL_WAIT_S)} (max_total_wait_seconds). "
                            "They come back on their own; retrying later will very likely succeed.")
    if first_error is not None:
        try:
            _kame_with_retry_hint(first_error, _classify_error(first_error)[1])
        except Exception:
            pass
        return first_error
    if last_exc is not None:
        return last_exc
    return RuntimeError(f"KAME: no model can take this request ({act.why})")


#: 1.9.0.7 (R6, MECHANISMS M4): how often a probe heard after it lost is looked at, and the judges alive (a bare task
#: may be collected before it ends).
_KAME_HEAR_STEP_S = 0.1
_KAME_HEARING = set()


def _kame_hear_lost(race, walked, cs, ledger, stats, by_id, call_id, row, winner=None) -> None:
    """R6 (MECHANISMS M4): the walk's probes that lost leave the call and are heard, never cut: at a win every one but
    the ``winner``; before it, those the race kept at a provisional claim (L7's quiet guard closes the silent legs)."""
    for w in walked.values():
        if w.done or w.leg_no == winner or w.leg_no not in race.heard:
            continue
        if winner is None and w.leg_no not in race.kept:
            continue
        w.done = True
        cs.close(w.entry, w.fp, w.cs_leg)
        _kame_hear(race, w, ledger, stats, cs.conv, by_id, call_id, row)


def _kame_hear(race, w, ledger, stats, conv, by_id, call_id, row) -> None:
    """R6 (MECHANISMS M4; 1.8.4.2 S1e, which the 1.9.0.7 walk lost): a probe that lost the race is heard, never cut. Its
    first word comes after the reply's own, so cut at the win it could never show that its model serves again: one 503
    kept the main off the list for good (live A/B 2026-12-04). A task of its own hears it until its first working token
    (text or reasoning; nothing of it reaches the screen: the race's shim ends it there), its end, its error, or
    ``hear_s`` of silence; then it is closed and the verdict noted. The reply never waits for it. Never raises."""
    try:
        race.kept.add(w.leg_no)     # its shim notes its first working token and ends it (a win without a claim too)
        pool = len(by_id[w.entry].keys) if w.entry in by_id else None
        task = asyncio.ensure_future(_kame_heard(race, w, ledger, stats, conv, pool, call_id, row))
        _KAME_HEARING.add(task)
        task.add_done_callback(_KAME_HEARING.discard)
    except Exception:
        pass


def _kame_heard_seen(race, w, task):
    """R6: what a heard probe has shown: ``("ok", None)`` at its first WORKING token (text or reasoning), before the
    win (``first_work``) or after it (``word_at``) - a role chunk or an empty delta is no word, a model can open a
    stream and hang (S1e); ``("failed", exc)`` at its error; ``("end", None)`` at an end with no word or a cut by
    someone else (a stop): no verdict; ``None`` while it is still silent."""
    if race.word_at.get(w.leg_no) or race.first_work.get(w.leg_no):
        return ("ok", None)
    if task is None or task.cancelled():
        return ("end", None)
    if not task.done():
        return None
    if task.exception() is not None:
        return ("failed", task.exception())
    return ("end", None) if _kame_result_is_empty(task.result()) else ("ok", None)


def _kame_heard_answer(race, w, stats, first_at, faster) -> None:
    """A request that lost was heard to its first word. 1.9.1.5: a model nobody had timed is timed by it (its silence is
    no busy sign, only an answer it did not give, which ends the tries a while); a busy one answered again, and leads
    the next reply unless ``faster`` beat it clearly (R1a)."""
    if w.role == _KD.WHY_TRY:
        if first_at is not None:
            _kame_remember_first_word(race.ctx, w.entry, stats.reasoning, first_at - w.started_mono)
        return
    then = "- the next reply starts on it"
    if faster:
        other = _kame_model_label(faster)
        then = f", but slower than {other} - the next replies start on {other} for a while"
    _kame_event("recovery", w.entry, w.key, reason=f"{_kame_model_label(w.entry)} answered again beside the last reply"
                                                   + (then if faster else f" {then}"))


async def _kame_heard(race, w, ledger, stats, conv, pool, call_id, row) -> None:
    D = _KD
    task = race.tasks.get(w.leg_no)

    def heard_row(x, *args, **kw):
        kw.setdefault("progress", race.progress.get(w.leg_no) or {})
        return row(x, *args, **kw)

    seen = None
    deadline = w.started_mono + D.hear_s(w.entry, stats)
    try:
        while True:
            seen = _kame_heard_seen(race, w, task)
            left = deadline - time.monotonic()
            if seen is not None or left <= 0:
                break                               # its verdict, or silent past its hearing time (``None``)
            await asyncio.wait([task], timeout=min(_KAME_HEAR_STEP_S, left))
    except BaseException:
        seen = ("end", None)
    finally:
        if task is not None and not task.done():
            task.cancel()
            try:
                await asyncio.gather(task, return_exceptions=True)
            except BaseException:
                pass
    try:
        if seen is not None and seen[0] == "failed":
            _kame_heard_failure(w, seen[1], ledger, conv, pool, call_id, heard_row)
            return
        verdict = D.HEARD_SILENT if seen is None else (D.HEARD_OK if seen[0] == "ok" else None)
        tried = w.role == D.WHY_TRY
        # 1.9.1.3: when its first working token came, so a main back but slower than the winner does not lead again
        first_at = race.first_work.get(w.leg_no) or race.word_at.get(w.leg_no) or None
        faster = D.note_heard(ledger, w.entry, w.fp, verdict if verdict == D.HEARD_OK or not tried else None, conv,
                              w.domain, at=time.monotonic(), first_at=first_at, sent_at=w.started_mono)
        if verdict is not None or tried:
            _kame_health_note(w.entry, verdict == D.HEARD_OK, call_id)
        if verdict == D.HEARD_OK:
            _kame_heard_answer(race, w, stats, first_at, faster)
        heard_row(w, "lost")
        _kame_ledger_touch()
    except Exception:
        pass


def _kame_heard_failure(w, exc, ledger, conv, pool, call_id, row) -> None:
    """R6: a heard probe that failed after the win is read as any refusal of its model and key (the pool's rests,
    the events, its row, the ledger: the walk's ``judge_refusal``); the call, answered already, learns nothing. A
    refusal of the request itself, or a switch or stop, is not its model's trouble."""
    D = _KD
    if isinstance(exc, _KameSwitchModel) or (_KAME_PASSTHROUGH_EXC and isinstance(exc, _KAME_PASSTHROUGH_EXC)):
        row(w, "lost")
        return
    kind, retry, named = _kame_kind(exc, w.entry, 0)
    if kind in D.REQUEST_KINDS:
        row(w, "terminal", "", _evidence_status(exc))
        return
    applied, akind, sc2, rung, sized_by = _kame_decide_failure(w.entry, w.key, exc,
                                                             elapsed=time.monotonic() - w.started_mono)
    _tally_failure(w.entry, akind, sc2, sized_by)
    _kame_event(_kame_event_kind(akind), w.entry, w.key, reason=_KAME_EVENT_REASON.get(akind, akind),
                code=sc2, seconds=applied, detail=str(exc), sized_by=rung or sized_by)
    row(w, "refused", akind, sc2, applied, rung or sized_by)
    if _KJ is not None:
        _KJ.record_refusal(identity=w.entry, key=w.key, exc=exc, status=sc2, kind=akind,
                           rest=applied, sized_by=rung or sized_by)
    ledger.refused(_kame_core_refusal(kind, w, exc, retry, named), conv, w.domain, pool_size=pool)
    if kind == D.MODEL_BUSY:
        _kame_health_note(w.entry, False, call_id)
    _kame_ledger_touch()


async def _kame_walk_cancel(race, keep=None, quiet=False, spare=()):
    """Close every running leg of ``race`` but ``keep`` (a stop, a raise, a win) and ``spare`` (at a win, the probes
    being heard: R6, M4)."""
    if race is None:
        return
    try:
        pending = [t for leg, t in race.tasks.items() if leg != keep and leg not in spare and not t.done()]
        for t in pending:
            t.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
    except BaseException:
        if not quiet:
            raise


def _kame_walk_close_race(race, walked=None) -> None:
    """A race nobody waits for any more: every exception retrieved (no 'never retrieved' warning), and no answer of its
    own from here on. A request still being heard (R6) after thoughts were cut before a word claimed it when it spoke,
    and its words went to the screen beside the new answer's (1.9.1.5)."""
    if race.winner is None:
        race.winner = -1
    try:
        for t in race.tasks.values():
            if t.done() and not t.cancelled():
                t.exception()
    except Exception:
        pass


def _kame_walk_row(ctx, w, outcome, kind, status, rest, rest_source, call_started, st, call_id, attempt_no,
                   progress, cs) -> None:
    """One row of calls.jsonl for one request of the walk (A4 adds its role, entry, conversation and bucket)."""
    leg_ctx = dict(ctx)
    leg_ctx["progress"] = dict(progress or {})
    _kame_timing(w.entry, w.key, attempt_no, outcome, kind, status, w.started_wall, leg_ctx, call_started, st,
                 rest, rest_source, call_id, role=(w.role if _kame_main(ctx) else "aux"), entry=w.entry,
                 conv=(getattr(cs, "conv", "") or "")[:8], bucket=w.bucket, passed=getattr(cs, "passed", None) or "")
    if outcome == "ok":
        ctx["kame_closed"] = True      # answered: no closing row after it (1.9.0.2, H5 parity)


def _kame_walk_say_refusal(w, kind, status, rest, exc, sized_by) -> bool:
    """The Events row of one refusal, and whether another key takes over from it (a request of the reply's own). A key
    already shown as used up and asked again (``WHY_AGAIN``) gets no second row, and nothing takes over from it."""
    if w.cs_leg.why == _KD.WHY_AGAIN:
        return False
    _kame_event(_kame_event_kind(kind), w.entry, w.key, reason=_KAME_EVENT_REASON.get(kind, kind), code=status,
                seconds=rest, detail=str(exc), sized_by=sized_by)
    return w.own


def _kame_walk_say_send(ctx, st, w, identity, attempt_no, said, by_id, lead, raced=0) -> None:
    """The live line and the events for one send. ``raced``: how many requests of this race asked another model."""
    try:
        if w.cs_leg.why == _KD.WHY_AGAIN and ("again", w.entry) not in said:
            said.add(("again", w.entry))
            _kame_event("switch", w.entry, w.key,
                        reason="today's quota looked used up - its keys are asked again, one at a time")
        if w.role in ("lead", "retry") and w.entry == identity:
            _kame_say_attempt(ctx, st, attempt_no)
        elif w.role in ("lead", "retry"):
            if ("standin", w.entry) not in said:
                said.add(("standin", w.entry))
                _kame_event("model_switch", identity, reason=f"answering with {by_id[w.entry].label}")
            _kame_say(ctx, "standin", model=_kame_live_name(identity), other=_kame_live_name(w.entry))
        elif w.role == "probe":
            _kame_event("model_switch", w.entry,
                        reason=f"{by_id[w.entry].label} is due another look - asked beside the reply; "
                               "the first to answer is shown")
        elif w.cs_leg.why == _KD.WHY_AGAIN:
            pass
        elif not w.own and w.cs_leg.why != _KD.FAN:     # another model of the list: one row for the first, one for the rest
            which = "race" if raced < 2 else "list"
            if which not in said:
                said.add(which)
                label = by_id[w.entry].label
                _kame_event("model_switch", w.entry,
                            reason=f"{label} is asked beside the reply - the first to answer is shown" if which == "race"
                            else f"no answer yet - more of your list is asked too, {label} first; "
                                 "the first to answer is shown")
        elif w.role == _KD.FAN:
            if ("copies", w.entry) not in said:     # one row for all the copies of a model: a row each would bury the rest
                said.add(("copies", w.entry))
                _kame_event("backup", w.entry, w.key,
                            reason="also asked on other free keys - the first to answer is shown")
        else:
            if w.entry == (lead or identity):
                _kame_event("backup", w.entry, w.key, reason="no first word yet: backup key started")
                with _KAME_LOCK:
                    _KAME_SPEED_STATS["backups"] += 1
                _kame_say(ctx, "racing", st)
            else:
                _kame_event("model_switch", identity,
                            reason=f"{by_id[w.entry].label} (your list) is asked beside the reply; "
                                   "the first to answer is shown")
    except Exception:
        pass


def _kame_walk_say_wait(ctx, st, act, said, wait_since, blocking=None) -> None:
    """Nothing can be asked now: say what holds the reply (the core's ``blocking``, A6) and when it is asked again.
    Only the conversation speaks on its line and on the page; a background job that waits writes its event only."""
    try:
        eta = max(0.0, float(act.until) - time.monotonic()) if act.until is not None else None
        if ("wait", act.why) not in said:
            said.add(("wait", act.why))
            _kame_event("wait", ctx["identity"], reason=_kame_walk_wait_reason(act.why), seconds=eta)
        if not _kame_main(ctx):
            return
        fl = ctx.get("flight")
        if isinstance(fl, dict):
            if blocking:
                fl["blocking"] = blocking
            else:
                fl.pop("blocking", None)
        if not st.cold_since:
            st.cold_since = wait_since or time.time()
        _kame_wait_notice_tick(st, ctx["identity"], list(ctx.get("all_keys") or []), ctx.get("call_type", ""),
                               ctx.get("model_short", ""), eta=eta)
    except Exception:
        pass


def _kame_blocking_view(b, ledger=None, cands=()):
    """1.9.0.7 (A6, H11): the core's ``Blocking`` as the page reads it (wall-clock end, the model's own name), or
    ``None``. The words are the page's (``blocking_words_1907.json``). A spent day (B0.6): the core asks again after
    its re-test interval; when the provider stated a return time, the page's "back at" is that time (``stated``), shown
    in the viewer's own clock - display only, it never moves a rest."""
    if b is None:
        return None
    try:
        view = {"kind": str(b.kind), "until": time.time() + max(0.0, float(b.until) - time.monotonic()),
                "clear_pool_helps": bool(b.clear_pool_helps), "n": int(b.n), "m": int(b.m),
                "model": _kame_model_label(b.entry) if b.entry else ""}
        if b.kind == _KD.B_DAY and ledger is not None and b.entry:
            bucket = ledger.bucket_of(b.entry)
            stated = [ledger.stated_until(k, bucket) for c in cands if c.entry == b.entry for k in c.keys]
            stated = [t for t in stated if t > time.time()]
            if stated:
                view["until"], view["stated"] = min(stated), True
        return view
    except Exception:
        return None


def _kame_walk_wait_reason(why) -> str:
    return {"lock": "the provider limits repeated identical requests - the reply waits for its own time",
            "busy": "every model of your list is busy - each is asked again on its own time",
            "day": "today's free quota is used on every key - waiting for the reset",
            "rests": "every key is resting on the provider's own time",
            "copy_gap": "a copy of this conversation just left - the next one waits two seconds",
            }.get(str(why), "waiting for a model or a key to come back")


def _kame_wrap_callbacks(ctx, response_callback, reasoning_callback, tokens_callback):
    """Shim A0's streaming callbacks so KAME can tell "nothing streamed yet" from
    "it died halfway through the answer" (v1.0.9).

    KAME no longer owns the stream, so it cannot count chunks. It watches the
    callbacks instead. The shims are transparent: the RETURN VALUE of
    ``response_callback`` is passed straight back, which is what carries A0's
    early-stop signal ("a complete tool request has streamed, stop now").

    v1.6.0.4 stopped counting REASONING as output. ``progress["any"]`` gates
    two things and both are about the answer: whether an empty result may be
    retried on another key, and whether the log may say "after partial output".
    A thinking model reasons on every turn and then, sometimes, returns nothing
    at all -- Gemini spending its whole budget on thoughts is exactly the
    empty-answer case this plugin exists to rotate around, and reasoning was
    switching that rotation off on precisely the models that need it. Thoughts
    now record ``progress["reasoning"]``, which nothing gates on and which is
    there so a reader of the ctx can still tell a silent model from a thinking
    one. The Hermes port carried the same confusion with a worse consequence
    and fixed it in the same release.
    """
    progress = ctx["progress"]
    ctx["a0_response_callback"] = response_callback

    if response_callback is None:
        wrapped_response = None
    else:
        async def wrapped_response(delta, full):
            _kame_stamp_item(progress, bool(delta))      # 1.9.0.1 (A14)
            stitcher = ctx.get("stitcher")
            if stitcher is not None:
                # v1.8.2.7: a continuation. The stitcher drops what repeats the
                # answer already on screen; Agent Zero sees one growing answer.
                if not progress.get("first_sign_at"):
                    progress["first_sign_at"] = time.time()
                shown = stitcher.feed(delta or "")
                if not shown:
                    return None
                delta, full = shown, (ctx.get("stitch_seen") or "") + stitcher.forwarded
            progress["any"] = True
            progress["full_text"] = full
            if not progress.get("first_text_at"):
                progress["first_text_at"] = time.time()
            if not progress.get("first_sign_at"):
                progress["first_sign_at"] = progress["first_text_at"]
            return await response_callback(delta, full)

    if reasoning_callback is None:
        wrapped_reasoning = None
    else:
        async def wrapped_reasoning(delta, full):
            _kame_stamp_item(progress, False)            # 1.9.0.1 (A14)
            progress["reasoning"] = True
            if not progress.get("first_sign_at"):
                progress["first_sign_at"] = time.time()
            return await reasoning_callback(delta, full)

    if tokens_callback is None:
        wrapped_tokens = None
    else:
        async def wrapped_tokens(text, tokens):
            _kame_stamp_item(progress, bool(text))       # 1.9.0.1 (A14)
            progress["any"] = True
            if not progress.get("first_text_at"):
                progress["first_text_at"] = time.time()
            if not progress.get("first_sign_at"):
                progress["first_sign_at"] = progress["first_text_at"]
            return await tokens_callback(text, tokens)

    return wrapped_response, wrapped_reasoning, wrapped_tokens


def _kame_home_keys(owner, identity, keys, callbacks) -> list:
    """1.9.1.8: the keys of the call's own model. One KAME holds no key for (an account, Copilot, a local server) has Agent
    Zero's own when the call's lane has a list to answer in its place: until then the call went back to Agent Zero, the list
    was never asked and the task died at the plan's limit. No list: ``[]``, the call is handed back, as before."""
    conf = getattr(owner, "a0_model_conf", None)
    if _kame_entry_is_local({"provider": getattr(conf, "provider", ""), "api_base": getattr(conf, "api_base", "")}):
        _KAME_LOCAL_SEEN.add(identity)
    if keys:
        return keys
    lane = {"identity": identity, "main_chat": _kame_is_main_chat(any(c is not None for c in callbacks))}
    return [_KAME_OWN_KEY] if _kame_lane_list(lane) and _kame_lane_switch_on(lane) and not _KAME_CAROUSEL_DISABLED else []


def _kame_make_entry_wrapper(entry_name, original, binding=None):
    """Build KAME's replacement for ONE A0 model entry point (v1.0.9).

    The same wrapper serves ``unified_call`` (returns a ``(response, reasoning)``
    tuple) and ``unified_turn`` (returns an LLMResult) — and any future entry point
    with the same shape — because KAME returns A0's own result object untouched
    instead of rebuilding it.
    """

    async def _kame_entry(
        self,
        system_message="",
        user_message="",
        messages: List[Any] | None = None,
        response_callback=None,
        reasoning_callback=None,
        tokens_callback=None,
        rate_limiter_callback=None,
        explicit_caching=False,
        **kwargs,
    ):
        # An outer extension may retain this callable after uninstall. Leave
        # that extension intact while making our captured layer a passthrough.
        if binding is not None and not binding["active"]:
            return await original(
                self, system_message=system_message, user_message=user_message,
                messages=messages, response_callback=response_callback,
                reasoning_callback=reasoning_callback, tokens_callback=tokens_callback,
                rate_limiter_callback=rate_limiter_callback,
                explicit_caching=explicit_caching, **kwargs)
        provider = (self.a0_model_conf.provider if getattr(self, "a0_model_conf", None) else "unknown").lower()
        model = (getattr(self, "model_name", "") or "unknown").lower()
        identity = f"{provider}:{model}"

        all_keys = _get_all_api_keys(self)
        identity = _kame_identity_with_region(identity, self, kwargs, model, all_keys)

        # v1.8.1.0: `rotation_disabled` hands every call back exactly as if
        # KAME were not installed — the same door as a single-key config.
        all_keys = _kame_home_keys(self, identity, all_keys, (reasoning_callback, response_callback, tokens_callback))
        if not all_keys or _KAME_ROTATION_DISABLED:
            # No multi-key config - nothing to rotate. Hand the call straight back
            # to A0, unchanged, as if KAME were not installed.
            return await original(
                self,
                system_message=system_message, user_message=user_message,
                messages=messages, response_callback=response_callback,
                reasoning_callback=reasoning_callback, tokens_callback=tokens_callback,
                rate_limiter_callback=rate_limiter_callback,
                explicit_caching=explicit_caching, **kwargs,
            )

        # Merge system/user into ONE message list here, once. Each attempt then gets
        # a fresh copy of it (A0 mutates the list it is given - see
        # _kame_attempt_delegated) and empty system_message/user_message, so a
        # rotation can never duplicate the prompt.
        active_msgs = list(messages) if messages else []
        if system_message:
            active_msgs.insert(0, SystemMessage(content=system_message))
        if user_message:
            active_msgs.append(HumanMessage(content=user_message))

        stream = (
            reasoning_callback is not None
            or response_callback is not None
            or tokens_callback is not None
        )

        # Logging labels - Chat streams, Utility doesn't
        call_type = "Chat" if stream else "Util"
        model_short = model.split("/")[-1][:25]

        # 1.8.4.0 (E1): what the caller asked for is remembered in ctx["explicit_caching"] and
        # decided per attempt in _kame_attempt_delegated (setting, and the models that refused
        # the cache before). The raw flag stays stripped from what is forwarded.
        forwarded = dict(kwargs)
        asked_cache = bool(explicit_caching) or bool(forwarded.pop("a0_explicit_prompt_caching", False))

        ctx = {
            "identity": identity,
            "all_keys": all_keys,
            "call_type": call_type,
            "model_short": model_short,
            "explicit_caching": asked_cache,
            "orig": original,
            "attempt": _kame_attempt_delegated,
            "messages": active_msgs,
            "kwargs": forwarded,
            "rate_limiter_callback": rate_limiter_callback,
            "retry_knobs": _kame_retry_knobs(original),
            "progress": {"any": False, "reasoning": False},
            # v1.8.2.7: which entry point this is, so a fallback model is
            # called through the same one (unified_call / unified_turn).
            "entry_name": entry_name,
        }
        (ctx["response_callback"],
         ctx["reasoning_callback"],
         ctx["tokens_callback"]) = _kame_wrap_callbacks(
            ctx, response_callback, reasoning_callback, tokens_callback
        )

        ctx["main_chat"] = _kame_is_main_chat(stream)
        _job = "chat" if ctx["main_chat"] else (
            "compress" if "Compress" in (_KAME_CALL_CONTEXT.get() or "") else "utility")
        _job_token = _KAME_JOB.set(_job)
        _task_token = _KAME_TASK.set("")
        _flight_id = secrets.token_hex(6)
        ctx["flight"] = {"job": _job, "identity": identity, "started": time.time(),
                         "refusals": 0, "last": "", "fallback": bool(_KAME_FALLBACK_HOP.get())}
        _hop_flight = _KAME_FALLBACK_HOP.get()
        if _hop_flight and _job == "chat" and not _KAME_RACED_MAIN.get() and not _hop_flight.get("aux"):
            # 1.8.3.1 (D2): a ladder model answering for the model the reply started on
            ctx["flight"]["origin"] = _hop_flight.get("origin")
            ctx["flight"]["live"] = {"phase": "standin", "other": _kame_live_name(identity)}
        if _KJ is not None:
            getattr(_KJ, "preload_health", lambda: None)()        # 1.9.0.6 (0019 A1): the first read of pool-health.json happens here, not under _KAME_LOCK
        _kame_note_call(ctx, self, identity)
        with _KAME_LOCK:
            _KAME_IN_FLIGHT[_flight_id] = ctx["flight"]
            if _job == "chat":
                _KAME_LAST_END.pop(str(ctx["flight"].get("context") or ""), None)   # 1.9.0.6 (0019 A5)
        try:
            return await _kame_carousel(self, ctx)
        except BaseException as _exc:
            _kame_close_row(ctx, _exc)          # 1.9.0.2 (H5 parity): one closing row in calls.jsonl
            _kame_note_failed(ctx, _exc)        # 1.8.3.1 (D3): "no answer: ..." in the last replies
            raise
        finally:
            with _KAME_LOCK:
                _KAME_IN_FLIGHT.pop(_flight_id, None)
            if ctx.get("status_text") is not None:
                _kame_status_line(ctx, None)    # 1.8.3.1: every way out gives Agent Zero's words back
            _KAME_JOB.reset(_job_token)
            _KAME_TASK.reset(_task_token)

    _kame_entry.__name__ = f"_kame_{entry_name}"
    _kame_entry.__qualname__ = f"_kame_{entry_name}"
    _kame_entry.__doc__ = (
        f"KAME rotation carousel wrapping Agent Zero's {entry_name}(). "
        f"Selects the healthiest API key, then delegates the actual call to A0."
    )
    return _kame_entry


# --- SHIELDS: COMPRESSION TIMEOUT GUARD ---

async def _kame_summarize_messages(self, messages):
    """KAME-patched Topic.summarize_messages - Trust the Connection.

    No artificial timeout: the eternal carousel rotates keys on real errors
    only. Massive compressions (90k+ tokens) run for however long the provider
    needs. On total failure, a best-effort fallback summary is generated.
    """
    _ctx_token = _KAME_CALL_CONTEXT.set('\U0001f4e6 Compress')
    try:
        msg_txt = [m.output_text() for m in messages]
        try:
            summary = await self.history.agent.call_utility_model(
                system=self.history.agent.read_prompt("fw.topic_summary.sys.md"),
                message=self.history.agent.read_prompt("fw.topic_summary.msg.md", content=msg_txt),
            )
        except Exception as e:
            if _KAME_PASSTHROUGH_EXC and isinstance(e, _KAME_PASSTHROUGH_EXC):
                raise
            PrintStyle.error(f"[KAME] Compression failed: {_scrub_for_log(e)}")
            summary = "[Summary unavailable - " + " | ".join(str(t)[:200] for t in msg_txt[:3]) + "]"
        return summary
    finally:
        _KAME_CALL_CONTEXT.reset(_ctx_token)


async def _kame_bulk_summarize(self):
    """KAME-patched Bulk.summarize - Trust the Connection.

    Same philosophy as _kame_summarize_messages: no artificial timeout.
    """
    _ctx_token = _KAME_CALL_CONTEXT.set('\U0001f4e6 Compress')
    try:
        content = self.output_text()
        try:
            self.summary = await self.history.agent.call_utility_model(
                system=self.history.agent.read_prompt("fw.topic_summary.sys.md"),
                message=self.history.agent.read_prompt("fw.topic_summary.msg.md", content=content),
            )
        except Exception as e:
            if _KAME_PASSTHROUGH_EXC and isinstance(e, _KAME_PASSTHROUGH_EXC):
                raise
            PrintStyle.error(f"[KAME] Bulk compression failed.")
            self.summary = "[Bulk summary unavailable]"
        return self.summary
    finally:
        _KAME_CALL_CONTEXT.reset(_ctx_token)


# --- SHIELD: RATE LIMITER DEADLOCK FIX ---

def _patch_rate_limiters():
    """Apply the lock shield once, retaining enough state for clean removal."""
    try:
        from helpers.rate_limiter import RateLimiter
        import models
        import weakref
        previous = vars(RateLimiter).get("_kame_rate_limiter_state")
        if previous and previous["active"]:
            return True
        state = {"active": True, "locks": weakref.WeakKeyDictionary()}
        RateLimiter._kame_rate_limiter_state = state

        def convert(instance):
            old = getattr(instance, "_lock", None)
            if not isinstance(old, asyncio.Lock):
                return
            lock = threading.Lock()
            try:
                state["locks"][instance] = (old, lock)
            except TypeError:
                return  # A future non-weakrefable host instance stays native.
            instance._lock = lock

        def owns_lock(instance):
            try:
                pair = state["locks"].get(instance)
                return pair is not None and instance._lock is pair[1]
            except TypeError:
                return False

        def init_factory(original, binding):
            def initialize(instance, *args, **kwargs):
                original(instance, *args, **kwargs)
                if state["active"] and binding["active"]:
                    convert(instance)
            return initialize

        def cleanup_factory(original, binding):
            async def cleanup(instance):
                if not state["active"] or not binding["active"] or not owns_lock(instance):
                    return await original(instance)
                with instance._lock:
                    cutoff = time.time() - instance.timeframe
                    for key in instance.values:
                        instance.values[key] = [(t, v) for t, v in instance.values[key] if t > cutoff]
            return cleanup

        def total_factory(original, binding):
            async def get_total(instance, key):
                if not state["active"] or not binding["active"] or not owns_lock(instance):
                    return await original(instance, key)
                with instance._lock:
                    return sum(value for _, value in instance.values.get(key, []))
            return get_total

        for name, factory in (("__init__", init_factory), ("cleanup", cleanup_factory),
                              ("get_total", total_factory)):
            _kame_bind_owned(RateLimiter, name, factory)
        if hasattr(models, "rate_limiters"):
            for rl in models.rate_limiters.values():
                if isinstance(rl, RateLimiter):
                    convert(rl)
        return True
    except Exception:
        _unpatch_rate_limiters()
        return False


def _unpatch_rate_limiters():
    """Restore owned methods and only the instance locks we actually replaced."""
    try:
        from helpers.rate_limiter import RateLimiter
        state = vars(RateLimiter).get("_kame_rate_limiter_state")
        if state:
            state["active"] = False
            for instance, (original, owned) in list(state["locks"].items()):
                if getattr(instance, "_lock", None) is owned:
                    instance._lock = original
            state["locks"].clear()
            delattr(RateLimiter, "_kame_rate_limiter_state")
        _kame_unbind_owned(RateLimiter)
    except Exception:
        pass


# --- 1.9.0.9 (decisions/0009 item 5, RULES P17): the embedding lane -------------------------------------------
# A provider embedding model rotates across ITS OWN keys: a refusal of a key (quota, rate, busy, credential) asks the
# next key of the same model, one pass. Never another embedding model: different vectors would corrupt memory and
# knowledge search. A local model (sentence-transformers) is another class and is never touched.

_KAME_EMBED_REST = {}            # (identity, key fingerprint) -> wall time until which the key rests for this model
_KAME_EMBED_REST_S = {"minute_spent": 60.0, "model_busy": 15.0, "credential": 3600.0, "billing": 3600.0}
_KAME_EMBED_USE = {}             # identity -> {"sent": n, "answered": n, "refused": n, "last": wall, "key": fp}


def _kame_embed_rest_s(kind, retry) -> float:
    if _KD is not None and kind == _KD.DAY_SPENT:
        return float(_KAME_DAILY_COOLDOWN_S)        # P5: the re-test interval, never a provider clock
    if retry:
        try:
            return max(1.0, float(retry))
        except Exception:
            pass
    return float(_KAME_EMBED_REST_S.get(str(kind), 0.0))


def _kame_embed_order(identity, keys, now=None):
    """The keys of an embedding model in the order to ask them: not resting first, the least recently refused."""
    now = time.time() if now is None else now
    fresh = [k for k in keys if _KAME_EMBED_REST.get((identity, _kame_key_fp(k)), 0.0) <= now]
    resting = sorted((k for k in keys if k not in fresh),
                     key=lambda k: _KAME_EMBED_REST.get((identity, _kame_key_fp(k)), 0.0))
    return fresh + resting


def _kame_embed(self, inputs, _original):
    """``LiteLLMEmbeddingWrapper.embed`` with its own key rotation (see above). With one key, no key KAME can see,
    or rotation off, Agent Zero's own call runs unchanged."""
    if _KAME_CAROUSEL_DISABLED or _KD is None:
        return _original(self, inputs)
    try:
        provider, _, name = str(getattr(self, "model_name", "") or "").partition("/")
        identity = f"{provider}:{name}".lower()
        keys = [k for k in (_kame_provider_keys(provider) or []) if k]
    except Exception:
        return _original(self, inputs)
    if len(keys) < 2:
        return _original(self, inputs)
    import copy as _copy
    use = _KAME_EMBED_USE.setdefault(identity, {"sent": 0, "answered": 0, "refused": 0, "last": 0.0, "key": ""})
    last = None
    for key in _kame_embed_order(identity, keys):
        fp = _kame_key_fp(key)
        twin = _copy.copy(self)
        twin.kwargs = dict(getattr(self, "kwargs", {}) or {}, api_key=key)
        use["sent"] += 1
        use["last"], use["key"] = time.time(), fp[:8]
        try:
            out = _original(twin, inputs)
            use["answered"] += 1
            _KAME_EMBED_REST.pop((identity, fp), None)
            return out
        except Exception as exc:
            kind, retry, _named = _kame_kind(exc)
            if kind not in (_KD.DAY_SPENT, _KD.MINUTE_SPENT, _KD.MODEL_BUSY, _KD.CREDENTIAL, _KD.BILLING):
                raise
            use["refused"] += 1
            rest = _kame_embed_rest_s(kind, retry)
            _KAME_EMBED_REST[(identity, fp)] = time.time() + rest
            _kame_event("rotation", identity, key=key, reason=(
                f"embedding: {kind.replace('_', ' ')} on this key - the next key of {name} (never another model)"),
                seconds=rest)
            last = exc
    raise last if last is not None else RuntimeError("kame: no embedding key answered")


def _kame_embed_factory(original, binding):
    def wrapped(self, inputs):
        if not binding["active"]:
            return original(self, inputs)
        return _kame_embed(self, inputs, original)
    wrapped._kame_implementation = _kame_embed
    return wrapped


def embedding_view() -> list:
    """The embedding lane for the panel: ``[{identity, sent, answered, refused, resting, keys}]``. Counts only."""
    out = []
    now = time.time()
    for identity, use in list(_KAME_EMBED_USE.items()):
        resting = sum(1 for (ident, _fp), until in list(_KAME_EMBED_REST.items()) if ident == identity and until > now)
        out.append({"identity": identity, "sent": use["sent"], "answered": use["answered"],
                    "refused": use["refused"], "resting": resting, "last": use["last"]})
    return out


def _kame_read_lost_call(reader, chunk) -> None:
    """1.9.1.5: put a tool call that came in the finish message back into the answer. Agent Zero describes its tools in
    words and asks for a JSON object; Gemini may call the tool its own way instead, and Google, which was given no such
    tool, ends the answer ``MALFORMED_FUNCTION_CALL`` with no text and the whole call in ``finishMessage``. LiteLLM drops
    that message: Agent Zero saw an empty answer, KAME asked again and held the model back (48 of 103 answers of
    gemini-4-hydrogen in his log; 15 of 15 on his long chat of 2026-12-16; read back 7 of 8, 2026-12-18).

    Only the reply's own chat request, which declared no tools, and only when nothing else was said."""
    candidate = (chunk.get("candidates") or [None])[0]
    if not isinstance(candidate, dict):
        return
    content = candidate.get("content")
    parts = list((content.get("parts") if isinstance(content, dict) else None) or [])
    if any(isinstance(p, dict) and ("functionCall" in p or (p.get("text") and not p.get("thought"))) for p in parts):
        reader._kame_said = True
    message = candidate.get("finishMessage")
    if (not message or _KQ is None or getattr(reader, "_kame_said", False) or getattr(reader, "is_function_call", False)
            or not _KAME_JSON_REPLY.get()):
        return
    asked = _KAME_JSON_REPLY.get()
    call = _KQ.lost_call(message, getattr(asked, "told", None))
    if call is None:
        if isinstance(asked, _KameAsked):
            asked.unread = _KQ.call_shape(message)
        return
    said = json.dumps({"tool_name": call[0], "tool_args": call[1]}, ensure_ascii=False)
    candidate["content"] = {"role": "model", "parts": parts + [{"text": said}]}
    candidate["finishReason"] = "STOP"
    reader._kame_said = True
    _KAME_COUNTS["calls_read"] += 1


def _kame_lost_call_factory(original, binding):
    def wrapped(self, chunk, *args, **kwargs):
        if binding["active"]:
            try:
                _kame_read_lost_call(self, chunk)
            except Exception:
                pass                    # an answer is never lost to the attempt to save one
        return original(self, chunk, *args, **kwargs)
    return wrapped


# --- PATCH APPLICATION ---

# v1.0.9: the entry points KAME looked for by name before shape-detection existed.
# Only used as the layer-2 fallback (see _kame_bind_entry_points).
_KAME_LEGACY_ENTRY_NAMES = ("unified_turn", "unified_call")


def _kame_bind_owned(cls, name, factory):
    """Own one binding, not the whole host class or another extension's layer."""
    registry = vars(cls).get("_kame_owned_bindings")
    if registry is None:
        registry = {}
        setattr(cls, "_kame_owned_bindings", registry)
    previous = registry.get(name)
    original = getattr(cls, name)
    before = original
    stash = f"_kame_original_{name}"
    if previous and original is previous["wrapper"]:
        state = dict(previous)
        original = state["original"]
    else:
        state = {"had_local": name in vars(cls), "local_value": vars(cls).get(name),
                 "had_stash": stash in vars(cls), "stash_value": vars(cls).get(stash)}
        inherited = getattr(original, "_kame_binding", None)
        if inherited and inherited.get("wrapper") is original:
            # A subclass needs its own lease, not a second rotation through
            # the inherited wrapper. The parent's lease remains active.
            original = inherited["original"]
    state.update(active=True, original=original)
    wrapper = factory(original, state)
    state["wrapper"] = wrapper
    wrapper._kame_binding = state
    try:
        setattr(cls, name, wrapper)
        setattr(cls, stash, original)
    except Exception:
        state["active"] = False
        if getattr(cls, name, None) is wrapper:
            setattr(cls, name, before)
        raise
    if previous:
        previous["active"] = False
    registry[name] = state
    return wrapper


def _kame_unbind_owned(cls):
    registry = vars(cls).get("_kame_owned_bindings", {})
    for name, state in list(registry.items()):
        state["active"] = False
        if getattr(cls, name, None) is state["wrapper"]:
            if state["had_local"]:
                setattr(cls, name, state["local_value"])
            else:
                delattr(cls, name)
        stash = f"_kame_original_{name}"
        if vars(cls).get(stash) is state["original"]:
            if state["had_stash"]:
                setattr(cls, stash, state["stash_value"])
            else:
                delattr(cls, stash)
        registry.pop(name, None)
    if vars(cls).get("_kame_owned_bindings") is registry and not registry:
        delattr(cls, "_kame_owned_bindings")


def _kame_accessory_factory(implementation):
    def factory(original, binding):
        async def wrapped(self, *args, **kwargs):
            fn = implementation if binding["active"] else original
            return await fn(self, *args, **kwargs)
        wrapped._kame_implementation = implementation
        return wrapped
    return factory


def _kame_bind_entry_points(cls) -> int:
    """Wrap A0's model entry points with KAME's carousel. Returns the layer engaged.

    Layer 1 — found the entry points BY SHAPE (a coroutine on the model class that
              takes messages + the three streaming callbacks). This is what keeps
              working when upstream renames `unified_call`/`unified_turn`.
    Layer 2 — shape detection found nothing (A0 refactored the signature); fall back
              to the two historical names.
    Layer 3 — neither worked. Nothing is wrapped and the caller must leave A0 exactly
              as it found it.

    Binding is all-or-nothing per entry point and each original is stashed under
    `_kame_original_<name>` so `remove_kame_patch()` can always undo it.
    """
    global _KAME_BOUND_ENTRY_POINTS

    names = _kame_find_entry_points(cls)
    layer = 1
    if not names:
        names = [n for n in _KAME_LEGACY_ENTRY_NAMES if callable(getattr(cls, n, None))]
        layer = 2
    if not names:
        _KAME_BOUND_ENTRY_POINTS = []
        return 3

    bound = []
    for name in names:
        try:
            _kame_bind_owned(cls, name, lambda original, binding, n=name:
                             _kame_make_entry_wrapper(n, original, binding))
            bound.append(name)
        except Exception:
            continue

    _KAME_BOUND_ENTRY_POINTS = bound
    _kame_check_host_seams(cls, bound, layer)
    return layer if bound else 3


#: v1.8.2.7 (Hermes 1.8.2.3 `check_host_seams`): what KAME found when it bound,
#: named on the panel. The parameters it calls Agent Zero's model method with;
#: one gone means a change upstream the upgrade checker would also flag.
_KAME_SEAM_PARAMS = ("messages", "response_callback", "reasoning_callback", "tokens_callback",
                     "rate_limiter_callback", "explicit_caching")
_KAME_HOST_SEAMS = {}


def _kame_check_host_seams(cls, bound, layer) -> None:
    import inspect as _inspect
    _KAME_HOST_SEAMS.clear()
    _KAME_HOST_SEAMS["layer"] = layer
    _KAME_HOST_SEAMS["entry_points"] = {}
    for name in bound:
        try:
            original = getattr(cls, f"_kame_original_{name}", None) or getattr(cls, name)
            params = _inspect.signature(_inspect.unwrap(original)).parameters
            names = set(params)
            missing = [p for p in _KAME_SEAM_PARAMS if p not in names]
            takes_kwargs = any(p.kind is _inspect.Parameter.VAR_KEYWORD for p in params.values())
            if not takes_kwargs:
                missing.append("**kwargs (api_key)")
            _KAME_HOST_SEAMS["entry_points"][name] = {"ok": not missing, "missing": missing}
        except Exception as exc:
            _KAME_HOST_SEAMS["entry_points"][name] = {"ok": False, "missing": [f"unreadable: {type(exc).__name__}"]}
    try:
        import models as _models  # the fallback list's factory
        _KAME_HOST_SEAMS["fallback_factory"] = bool(getattr(_models, "get_chat_model", None)
                                                    and getattr(_models, "ModelConfig", None))
    except Exception:
        _KAME_HOST_SEAMS["fallback_factory"] = False


def host_seams() -> dict:
    out = dict(_KAME_HOST_SEAMS)
    out["entry_points"] = {k: dict(v) for k, v in (_KAME_HOST_SEAMS.get("entry_points") or {}).items()}
    return out


def _kame_unbind_entry_points(cls) -> None:
    """Restore every entry point KAME wrapped (used by both uninstall and rollback)."""
    global _KAME_BOUND_ENTRY_POINTS
    _kame_unbind_owned(cls)
    _KAME_BOUND_ENTRY_POINTS = []


def apply_kame_patch():
    global _KAME_PATCHED, _KAME_LAYER
    if _KAME_PATCHED:
        return False

    # --- CORE (Shields 1-4): rotation. If this fails, KAME does not install. ---
    try:
        from models import LiteLLMChatWrapper
        _KAME_LAYER = _kame_bind_entry_points(LiteLLMChatWrapper)
    except Exception as e:
        _KAME_LAYER = 3
        PrintStyle.error(f"[KAME v{KAME_VERSION}] Patch Failed: {e}")
        return False

    if _KAME_LAYER == 3:
        # v1.0.9: layer 3 is a DELIBERATE, SAFE end state. We could not identify
        # A0's model entry points, so we wrap nothing at all — Agent Zero runs
        # natively and the user loses rotation, but never gets a half-patched,
        # error-spewing runtime. Announced once, in the console, on purpose:
        # KAME does not send mail and does not phone home.
        PrintStyle.warning(
            f"[KAME v{KAME_VERSION}] This Agent Zero build changed its model layer "
            f"in a way KAME does not recognize, so KAME stayed OUT of the way — "
            f"Agent Zero is running natively and unmodified (no rotation). "
            f"Please report this at https://github.com/Kame696/kame-api-rotation-for-agent-zero/issues"
        )
        return False

    # --- ACCESSORY SHIELDS: each isolated. A failure here degrades one feature, ---
    # --- never the rotation core, and never leaves A0 half-patched (v1.0.9).    ---
    try:
        # Shield 5: Compression Timeout Guard (summarize calls only)
        from helpers.history import Topic, Bulk
        _kame_bind_owned(Topic, "summarize_messages", _kame_accessory_factory(_kame_summarize_messages))
        _kame_bind_owned(Bulk, "summarize", _kame_accessory_factory(_kame_bulk_summarize))
    except Exception:
        pass

    try:
        # Shield 6: Rate Limiter Deadlock Fix
        _patch_rate_limiters()
    except Exception:
        pass

    try:
        # 1.9.0.9: the embedding lane rotates its own keys (never another model)
        from models import LiteLLMEmbeddingWrapper
        if callable(getattr(LiteLLMEmbeddingWrapper, "embed", None)):
            _kame_bind_owned(LiteLLMEmbeddingWrapper, "embed", _kame_embed_factory)
    except Exception:
        pass

    try:
        # 1.9.1.5: an answer that came as a tool call Google could not read (LiteLLM's reader of Gemini's stream)
        from litellm.llms.vertex_ai.gemini.vertex_and_google_ai_studio_gemini import ModelResponseIterator
        _kame_bind_owned(ModelResponseIterator, "chunk_parser", _kame_lost_call_factory)
    except Exception:
        pass

    _KAME_PATCHED = True
    _kame_bind_voice()
    # v1.0.8: the banner is COSMETIC — it must never decide whether KAME is
    # considered installed. On a non-UTF-8 console (a native Windows run
    # with a cp1252 code page) the emoji in the shield banner raises
    # UnicodeEncodeError; before this guard that exception escaped into the
    # outer handler, which printed "Patch Failed" and returned False even
    # though every patch above had already been applied successfully.
    if _KAME_LOG_LEVEL != "silent":
        try:
            _print_shield_status()
        except Exception:
            pass
    return True


def remove_kame_patch():
    """Clean uninstall: restore all original methods.

    v1.0.9: mirrors apply_kame_patch()'s isolation. Each revert stands alone, so
    one unimportable module can no longer leave the model entry points wrapped
    while the plugin folder is being deleted — which is the one state that WOULD
    break a running Agent Zero. Returns True only if the rotation core came off.
    """
    global _KAME_PATCHED, _KAME_LAYER
    unbound = False
    try:
        from models import LiteLLMChatWrapper
        _kame_unbind_entry_points(LiteLLMChatWrapper)
        unbound = True
    except Exception:
        pass

    try:
        from helpers.history import Topic, Bulk
        _kame_unbind_owned(Topic)
        _kame_unbind_owned(Bulk)
    except Exception:
        pass

    _unpatch_rate_limiters()

    try:
        from models import LiteLLMEmbeddingWrapper
        _kame_unbind_owned(LiteLLMEmbeddingWrapper)
    except Exception:
        pass

    try:
        from litellm.llms.vertex_ai.gemini.vertex_and_google_ai_studio_gemini import ModelResponseIterator
        _kame_unbind_owned(ModelResponseIterator)
    except Exception:
        pass

    if _KVOICE is not None:
        _KVOICE.leave()

    _KAME_LAYER = 3
    _KAME_PATCHED = False

    # Best-effort: print a final session summary if anything happened.
    try:
        if _lvl_verbose() and _KAME_CALL_COUNT > 0:
            PrintStyle(font_color="#96E").print(_session_summary_line())
    except Exception:
        pass
    return unbound


def _kame_a0_version() -> str:
    """The Agent Zero version KAME is running inside, or '' when it cannot tell."""
    try:
        from helpers.git import get_version
        v = str(get_version() or "").strip()
        return "" if v in ("", "unknown") else v
    except Exception:
        pass
    try:
        from helpers.git import get_git_info
        return str((get_git_info() or {}).get("short_tag", "") or "").strip()
    except Exception:
        return ""


def _kame_verified_against() -> str:
    """The A0 version this KAME build was actually tested against (a0_compat.json)."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "a0_compat.json"), "r", encoding="utf-8") as fh:
            return str(json.load(fh).get("verified_against", "") or "").strip()
    except Exception:
        return ""


def _print_shield_status():
    PrintStyle(font_color="#96E").print("=" * 55)
    PrintStyle(font_color="#96E").print(f"  \U0001f422⚡ KAME v{KAME_VERSION} — ACTIVE")
    # v1.6.0.1: the version beside the build. The version is what somebody
    # typed into plugin.yaml; the build is a hash of the modules that are
    # actually on this disk. The one check worth making after an upgrade is
    # whether this string changed, and it belongs where the upgrade is watched.
    try:
        _b = _build_report()
        _line = f"     build {_b.get('fingerprint', '?')}"
        if _b.get("complete") is False:
            _line += f"  ⚠ INCOMPLETE — missing: {', '.join(_b.get('missing') or [])}"
        elif _b.get("degraded"):
            _line += f"  ({len(_b['degraded'])} optional file(s) absent)"
        PrintStyle(font_color="#96E").print(_line)
    except Exception:
        pass
    shields = [
        "Identity-Aware Health",
        "Eternal Carousel Rotation",
        "RPM-Aware Predictive Selection",
        "Anti-Dogpile Guard",
        "Anti-Thundering-Herd (Pending Counter)",
        "Trust the Connection (No Artificial Timeouts)",
        "KAME-Aware Compression Guard",
        "Hybrid Learning (Parsed retry-delay + ETA-driven sleep)",
        "Daily-Quota & Account-Limit Aware (multi-provider)",
        "Adaptive Backoff (provider-agnostic safety net)",
        "Agent Zero V2.1+ Aware (turn-based calls + free-tier cache-safe)",
        "Rate Limiter Lock Fix",
        "Token Callback Support",
        "Friendly Error Reporting (real status + kind)",
        "Delegated Execution (Agent Zero makes the call, KAME picks the key)",
    ]
    for s in shields:
        PrintStyle.success(f"  ✓ {s}")

    # --- v1.0.9: how KAME attached itself, and to what. Console only. -----------
    # This block is the ENTIRE "is it still compatible?" report. There is no email,
    # no webhook, no telemetry and no background check — if you can see the banner,
    # you have the answer.
    try:
        _bound = ", ".join(_KAME_BOUND_ENTRY_POINTS) or "none"
        if _KAME_LAYER == 1:
            PrintStyle.success(
                f"  ✓ Bound to Agent Zero's model layer by shape: {_bound}"
            )
        elif _KAME_LAYER == 2:
            PrintStyle.warning(
                f"  ! Bound by legacy name: {_bound} — this Agent Zero build changed "
                f"its model signature. Rotation is fully active; please report it."
            )
        _a0 = _kame_a0_version()
        _verified = _kame_verified_against()
        if _a0 and _verified and _a0 != _verified:
            PrintStyle(font_color="#96E").print(
                f"  Agent Zero {_a0} detected (this KAME was verified on {_verified}). "
                f"KAME delegates the call to Agent Zero itself, so this is normally fine."
            )
    except Exception:
        pass

    if _KAME_KEY_LOG_STYLE == "fingerprint":
        PrintStyle(font_color="#96E").print(
            "  Note: keys are shown as anonymized ids (e.g. 'k3f9a1') — NOT your real keys."
        )
    PrintStyle(font_color="#96E").print("  KAME API Rotation, made by KAME — https://github.com/Kame696")
    PrintStyle(font_color="#96E").print("=" * 55)
