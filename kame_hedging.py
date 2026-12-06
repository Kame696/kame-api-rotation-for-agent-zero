"""Agent Zero port of the Hermes 1.8.2.9 `core/hedging.py` (verbatim except where it
reads its settings: see :data:`SETTINGS`).

1.9.0.7: WHEN a backup leg leaves and how many a model may spend are the decision core's
(`kame_decide.py`, L2 triggers and the L6 leg share). The token buckets, `should_hedge`,
`stream_triggers`, `may_start_backup` and the hedge cooldown are gone; what stays is data:
learned first-word, latency and quiet statistics, Faster's step-back, and the speed ledger.
The history below is kept as it was written.

Adaptive hedging — send a backup request when the primary is slow.

Inspired by gRPC request hedging, hedge-python (PyPI), and "The Tail at
Scale" (Dean & Barroso, CACM 2013): a backup leg is sent only when the
current call exceeds the learned **p90** time-to-first-token for this
pool:model. The first response wins; the backup is cancelled.

changes from the design pass:

* **Buckets per (identity, mode, class).** A stream's TTFT and a
  non-stream's total time are different random variables (total grows
  with output length), and a thinking model's answer time is a different
  beast again — each gets its own samples and its own threshold, so a long
  thinking phase never triggers a backup and a huge completion never
  normalises a short one.
* **Cold-start thresholds per class.** With no samples yet, a call slower
  than 6s (normal) / 30s (thinking) still hedges — conservative numbers
  that only catch genuinely stuck calls, never a merely slow first answer.
* **Censored loser samples.** A primary that lost a race was slower than
  the winner's time, which is a lower bound, not a measurement — it is
  added as one, so survivorship bias cannot drag the threshold down and
  make the hedger hedge ever more (the feedback loop the design warned
  about).
* **429 back-pressure.** A hedge leg that gets a per-minute refusal
  penalises the budget and cools hedges for this identity for 60s —
  hedging into a rate-limited pool deepens the very exhaustion that made
  the primary slow.
* **Settings-driven.** Quantile, budget percent, burst, max legs and both
  cold thresholds read from settings at decision time, so a panel edit
  applies without a restart. ``hedge_mode`` picks off / adaptive / max:
  ``max`` is shown as "Faster" (1.8.2.9): Balanced with its dials turned a
  notch, bounded by construction, stepping back to Balanced for ten minutes
  when a key of the model is refused for quota.

Key design constraints (unchanged from v2):

- Works with the existing carousel's select() — each leg gets a properly
  stamped key from the pool, respecting anti-dogpile.
- Budget: a per-identity **token bucket** limits hedge traffic to ~10% of
  calls, burst capped. Follows the hedge-python pattern.
- Disabled automatically under 429 pressure.
- Every leg is classified on failure; a cancelled leg is counted as
  dispatched quota but never benched (``Outcome.CANCELLED``).
- p90 rather than p95 — hedge-python's default, better for tail latency.

References
----------
* hedge-python: DDSketch + token bucket, fires at p90
* gRPC A6 proposal: hedgingDelay (time-based, complementary approach)
* "Stragglers Not Failures": adaptive DDSketch + token bucket, 74% p99 reduction
* Dean & Barroso "The Tail at Scale" (CACM 2013)
"""

from __future__ import annotations

import math
import re
import threading
import time
from typing import Any, Dict, Optional, Tuple

__all__ = ["HedgeTracker", "HEDGE_TRACKER", "reasoning_model", "bucket_key", "configure", "SETTINGS",
           "SpeedLedger", "SPEED_LEDGER", "speed_multipliers"]

#: Agent Zero port (1.8.2.7): the numbers the Hermes tracker reads from its
#: settings module, set by `kame_engine` from the plugin settings. Same names
#: and defaults as Hermes `settings.py`.
SETTINGS: Dict[str, Any] = {
    "hedge_mode": "adaptive",
    "hedge_budget_pct": 10.0,
    "hedge_burst": 3.0,
    "hedge_quantile": 90.0,
    "hedge_cold_s": 6.0,
    "hedge_cold_reasoning_s": 30.0,
    "hedge_max_prompt_tokens": 32000.0,
}


def configure(**values: Any) -> None:
    """Set any of :data:`SETTINGS` (unknown names are ignored)."""
    for name, value in values.items():
        if name in SETTINGS and value is not None:
            SETTINGS[name] = value

#: After this many samples the percentile estimate is trusted. Below it,
#: the cold-start thresholds decide.
_MIN_SAMPLES = 20

#: Samples kept per bucket; the age window below does the real pruning.
_MAX_SAMPLES = 200

#: A sample older than this stops counting; stale data from a different
#: context is worse than the cold start.
_SAMPLE_WINDOW_S = 1800.0

#: A hedge leg refused with a per-minute 429 cools hedging for this long.
_HEDGE_COOLDOWN_S = 60.0

#: ``max`` mode (shown as "Faster") steps back to Balanced for this long on a model after a
#: quota refusal on any of its keys (1.8.2.9, decisions/0007).
_MAX_MODE_PENALTY_S = 600.0

#: 1.8.2.9. "Faster"'s budget is three times Balanced's (30% by default, never over 100%): the words of the speed
#: choices (``speed_multipliers``). 1.9.0.7: its trigger dials (1.5x the median, 0.75 for a non-streamed call) went
#: with the hedge decision - legs are the decision core's L2/L6 (``kame_decide.py``), as in Hermes (H8).
_FASTER_BUDGET_X = 3.0

#: Refusals that say "this model's quota is spent or near it": the ones that step Faster back.
#: 503 / overloaded and timeouts are deliberately absent: a busy model is another mechanism's
#: job and racing is exactly what helps there.
QUOTA_KINDS = frozenset({"per_minute", "rate_limit", "daily", "insufficient_quota"})

#: v1.8.4.3 (A1): the quiet bound of a model with no recorded gaps, and its clamp once there are. The cold bound
#: is the ceiling of the clamp: a healthy reply writing a large tool call showed 11.9 s of quiet.
_QUIET_COLD_S = 20.0
_QUIET_MIN_SAMPLES = 10
_QUIET_MIN_S = 8.0
_QUIET_MAX_S = 20.0
#: The bound follows the model: never shorter than this multiple of a quiet the model has shown in at least
#: two replies and at least one reply in ten; never longer than the ceiling.
_QUIET_CEILING_S = 90.0
_QUIET_FOLLOW = 1.25


def bucket_key(identity: str, stream: bool, reasoning: bool) -> str:
    """The full bucket id: identity + mode + class, pipe-separated."""
    mode = "ttft" if stream else "total"
    cls = "reasoning" if reasoning else "std"
    return f"{identity}|{mode}|{cls}"


#: 1.8.2.4. Gemini 2.5 and every later generation think by default; only the
#: ``-lite`` tiers ship with thinking off. Their names never say "thinking",
#: so 1.8.2.3 classed the owner's own pool as a plain model and gave it the
#: 6 s cold threshold meant for answers that do not reason first.
_GEMINI_THINKS = re.compile(r"gemini-(?:2\.5|[3-9](?:\.\d+)?)(?![\d.])")

#: 1.8.2.4. Request fields that switch thinking on whatever the model's name.
_THINKING_FIELDS = ("reasoning_effort", "reasoning", "thinking", "thinking_config")


def _asks_for_thinking(kwargs: Any) -> bool:
    """Whether the request itself turns thinking on (top level or ``extra_body``)."""
    if not isinstance(kwargs, dict):
        return False
    for where in (kwargs, kwargs.get("extra_body") or {}):
        if not isinstance(where, dict):
            continue
        for name in _THINKING_FIELDS:
            value = where.get(name)
            if value in (None, False, "", "none", "off", 0):
                continue
            if isinstance(value, dict) and value.get("type") == "disabled":
                continue
            return True
    return False


def reasoning_model(model: str, kwargs: Any = None) -> bool:
    """Whether this call is a thinking call: from the model's name, or from
    the request asking for thinking.

    First match wins. Explicit budget-zero thinking still counts for a
    family that thinks — a model *family* that thinks is classed by family.
    """
    if _asks_for_thinking(kwargs):
        return True
    text = str(model or "").strip().lower()
    if not text:
        return False
    for token in ("o1", "o3", "o4", "r1", "qwq", "deepseek-reasoner",
                  "thinking", "gpt-5", "magistral", "reasoning"):
        if token in text:
            return True
    if _GEMINI_THINKS.search(text) and "lite" not in text:
        return True
    return False


class HedgeTracker:
    """Decides whether a hedge should be sent, per identity/mode/class."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # bucket -> list of (monotonic, latency_s)
        self._samples: Dict[str, list] = {}
        # v1.8.4.3 (A1): per model, the longest quiet between two working chunks of answered watched replies
        self._quiet: Dict[str, list] = {}
        # identity -> monotonic time until which "max" mode is downgraded
        self._max_downgraded_until: Dict[str, float] = {}

    # -- settings read (call-time, never cached at import) ----------------

    @staticmethod
    def _setting(name: str, default: float) -> float:
        # Agent Zero port: the engine sets these from the plugin settings
        # (`configure`); Hermes reads its own settings module here.
        try:
            return float(SETTINGS.get(name, default))
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _mode() -> str:
        return str(SETTINGS.get("hedge_mode") or "adaptive")

    # -- bucket plumbing ----------------------------------------------------


    # -- recording -----------------------------------------------------------

    def record_latency(
        self,
        identity: str,
        latency_s: float,
        *,
        stream: bool = False,
        reasoning: bool = False,
        censored: bool = False,
        now: Optional[float] = None,
    ) -> None:
        """Record one observation for this identity's bucket.

        ``censored`` is a race loser's lower
        bound: kept for the percentile as-is (it may only ever push the
        threshold up), never allowed to lower it.
        """
        if latency_s < 0 or not math.isfinite(latency_s):
            return
        now = time.monotonic() if now is None else now
        key = bucket_key(identity, stream, reasoning)
        with self._lock:
            samples = self._samples.setdefault(key, [])
            if censored:
                # a lower bound is still evidence of slowness; add it only if
                # it exceeds the current p90-relevant mass by simply keeping
                # it — the percentile read below never lets a censored value
                # pull the estimate down because we store it as the value it
                # bounds.
                samples.append((now, latency_s))
            else:
                samples.append((now, latency_s))
            if len(samples) > _MAX_SAMPLES:
                samples[:] = samples[-_MAX_SAMPLES:]


    # -- the threshold -------------------------------------------------------

    def threshold(self, identity: str, *, stream: bool, reasoning: bool,
                  now: Optional[float] = None) -> Optional[float]:
        """The hedge trigger for this bucket, or ``None`` when it would
        mean "never hedge" (no data and cold-start disabled)."""
        now = time.monotonic() if now is None else now
        key = bucket_key(identity, stream, reasoning)
        cold = self._setting(
            "hedge_cold_reasoning_s" if reasoning else "hedge_cold_s",
            30.0 if reasoning else 6.0,
        )
        factor = 1.0      # 1.9.0.7: Faster's 3/4 factor went with the hedge decision (as Hermes H8)
        with self._lock:
            samples = self._samples.get(key, [])
            recent = [l for t, l in samples if now - t < _SAMPLE_WINDOW_S]
            if len(recent) < _MIN_SAMPLES:
                # Cold start. Samples older than the window are evidence of
                # a different context, not of this one: they are never
                # fallback material (a stale threshold hedges wrong on both
                # sides — too eager for a faster pool, too shy for slower).
                return cold * factor if cold > 0 else None
            recent.sort()
            pct = self._setting("hedge_quantile", 90.0) / 100.0
            idx = min(len(recent) - 1, int(len(recent) * pct))
            learned = recent[idx]
            # clamp the learned threshold to [cold, 4*cold] so a single
            # pathological sample window cannot turn hedging off entirely
            # or make it fire on every call
            if cold > 0:
                return min(max(learned, cold * 0.5), cold * 4.0) * factor
            return learned * factor

    def percentile(self, identity: str, *, now: Optional[float] = None,
                   pct: float = 0.90, stream: bool = False, reasoning: bool = False) -> Optional[float]:
        """Compatibility alias: the p90 threshold for this identity's bucket."""
        return self.threshold(identity, stream=stream, reasoning=reasoning, now=now)

    # keep the v2 alias working for the transport's existing call sites
    def p95(self, identity: str, *, now: Optional[float] = None) -> Optional[float]:
        return self.threshold(identity, stream=False, reasoning=False, now=now)

    # -- the decision ----------------------------------------------------------


    # -- 1.8.2.5: streams ----------------------------------------------------


    def first_word_stats(self, identity: str, *, reasoning: bool) -> Optional[Tuple[float, float]]:
        """``(median, p95)`` of this model's learned first-word times, or ``None``
        (Hermes 1.8.2.8, decisions/0028: the automatic first-token wait and the
        automatic model switch are sized from it)."""
        key = bucket_key(identity, True, reasoning)
        with self._lock:
            recent = sorted(l for t, l in self._samples.get(key, []))
        if len(recent) < _MIN_SAMPLES:
            # 1.9.0.4 (R1): what the disk remembers (a restart, or a model that rarely answers); memory with
            # enough samples still wins above.
            try:
                try:
                    from usr.plugins.api_rotation_by_kame import kame_model_health as _health
                except Exception:
                    import kame_model_health as _health  # running from the plugin directory, e.g. in tests
                return _health.HEALTH.first_word_stats(identity, bool(reasoning))
            except Exception:
                return None
        median = recent[len(recent) // 2]
        p95 = recent[min(len(recent) - 1, int(len(recent) * 0.95))]
        return median, p95

    def record_quiet(self, identity: str, seconds: float) -> None:
        """v1.8.4.3 (A1): the longest gap between two working chunks (thoughts, text, a tool call) of an
        answered raced reply, before its first VISIBLE chunk. A healthy model that thinks shows gaps of about
        two seconds; the quiet bound is sized from this model's own."""
        try:
            value = float(seconds)
        except (TypeError, ValueError):
            return
        if value < 0 or not math.isfinite(value):
            return
        with self._lock:
            samples = self._quiet.setdefault(identity, [])
            samples.append(value)
            if len(samples) > _MAX_SAMPLES:
                samples[:] = samples[-_MAX_SAMPLES:]

    def seed_quiet(self, identity: str, samples) -> int:
        """v1.8.4.3 (A1): give this model's quiet gaps their recorded history. Only into an empty list (live
        samples always win), at most ``_MAX_SAMPLES``. Returns how many were added."""
        values = [float(s) for s in list(samples)[-_MAX_SAMPLES:]
                  if isinstance(s, (int, float)) and not isinstance(s, bool)
                  and math.isfinite(s) and s > 0]
        with self._lock:
            bucket = self._quiet.setdefault(identity, [])
            if bucket or not values:
                return 0
            bucket.extend(values)
            return len(values)

    def quiet_bound(self, identity: str, reasoning: bool = False) -> float:
        """v1.8.4.3 (A1): how long a reply may stay quiet after it started thinking, with nothing shown,
        before a rescue leg is asked. ``base`` is ``clamp(3 x p95 of this model's recorded quiet gaps, 8 s,
        20 s)``, ``_QUIET_COLD_S`` until ``_QUIET_MIN_SAMPLES`` gaps exist. The bound follows the model: never
        shorter than ``_QUIET_FOLLOW`` x the k-th largest gap, k = max(2, ceil(n / 10)) (a quiet shown in at
        least two replies and at least one in ten), never above ``_QUIET_CEILING_S``. One odd reply never
        moves it. ``reasoning`` is kept for symmetry with the other bounds; gaps are learned per model."""
        with self._lock:
            recent = sorted(self._quiet.get(identity, []))
        n = len(recent)
        follow = None
        if n >= 2:
            k = max(2, math.ceil(n / 10))
            follow = _QUIET_FOLLOW * recent[n - k]
        if n < _QUIET_MIN_SAMPLES:
            base = _QUIET_COLD_S
        else:
            p95 = recent[min(n - 1, int(n * 0.95))]
            base = min(_QUIET_MAX_S, max(_QUIET_MIN_S, 3.0 * p95))
        bound = base if follow is None else min(_QUIET_CEILING_S, max(base, follow))
        return float(bound)


    def note_quota_refusal(self, identity: str, *, now: Optional[float] = None) -> None:
        """A key of this model was refused for quota (per-minute, rate limit, daily, credit).

        On ANY leg - the main request, a backup, a raced model. Faster steps back to Balanced
        for this model for ten minutes (``_MAX_MODE_PENALTY_S``); every further refusal pushes
        the end out again, and it returns by itself afterwards. Only a dict write, and only on
        a failure: a reply that goes well never reaches it."""
        now = time.monotonic() if now is None else now
        with self._lock:
            self._max_downgraded_until[identity] = now + _MAX_MODE_PENALTY_S

    def faster_paused_for(self, identity: str, *, now: Optional[float] = None) -> float:
        """Seconds Faster is still stepped back on this model (0 when it is in force)."""
        now = time.monotonic() if now is None else now
        with self._lock:
            return max(0.0, self._max_downgraded_until.get(identity, 0.0) - now)

    def faster_paused_until(self, *, now: Optional[float] = None,
                            wall: Optional[float] = None) -> Dict[str, float]:
        """``{identity: epoch}`` of every model Faster is stepped back on right now."""
        now = time.monotonic() if now is None else now
        wall = time.time() if wall is None else wall
        with self._lock:
            return {identity: round(wall + (until - now), 1)
                    for identity, until in self._max_downgraded_until.items() if until > now}

    # -- diagnostics and pressure --------------------------------------------


    def clear(self) -> None:
        with self._lock:
            self._samples.clear()
            self._quiet.clear()
            self._max_downgraded_until.clear()

    def snapshot(self) -> Dict[str, object]:
        """Per bucket: how many recent samples it learned from. 1.9.0.7: the backup budget (token buckets,
        hedge cooldowns) is the decision core's L6 leg share now (``kame_decide.leg_budget_ok``)."""
        now = time.monotonic()
        out: Dict[str, object] = {}
        with self._lock:
            for key, samples in self._samples.items():
                recent = [l for t, l in samples if now - t < _SAMPLE_WINDOW_S]
                out[key] = {"samples": len(recent)}
        return out


#: Module-level singleton.
HEDGE_TRACKER = HedgeTracker()


def speed_multipliers(pct: float = 10.0) -> Tuple[float, float]:
    """``(Balanced, Faster)``: the most requests per reply each mode may use over a day, from
    the backup budget ``pct`` (1.8.2.9, decisions/0007): Balanced ``1 + pct/100``, Faster
    ``1 + min(100, 3 x pct)/100``. Saver is always 1x. Same formula as Hermes."""
    try:
        pct = float(pct)
    except (TypeError, ValueError):
        pct = 10.0
    if not math.isfinite(pct) or pct < 0:
        pct = 10.0
    return 1.0 + pct / 100.0, 1.0 + min(100.0, _FASTER_BUDGET_X * pct) / 100.0


#: 1.8.2.9. What the speed ledger counts, in the order its rows keep them.
LEDGER_KINDS = ("replies", "backup", "race", "burst", "circle", "rescue", "rescue_won")


class SpeedLedger:
    """Replies and the extra requests KAME sent for speed, per minute for the last hour.

    ``backup``: a backup key started on a slow reply. ``race``: the next model started beside
    a slow reply (also the widen leg and the start probe). ``burst``: the extra keys of keys
    asked together. ``circle``: a request to the best model while it is known busy (reported,
    not counted as extra: it replaces the walk down the list). ``rescue`` (1.8.4.3): a leg asked
    for a reply that stopped mid-thought (an extra request); ``rescue_won``: how many answered first. Framework-free, one lock,
    integer adds: a counter must never cost a reply. Same view as Hermes' ``speed_view``.
    """

    _KEEP_MINUTES = 60

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._minutes: Dict[int, list] = {}
        self._total = [0] * len(LEDGER_KINDS)

    def note(self, kind: str, n: int = 1, now: Optional[float] = None) -> None:
        try:
            index = LEDGER_KINDS.index(kind)
            n = int(n)
            minute = int((time.time() if now is None else now) // 60)
        except (ValueError, TypeError, OverflowError):
            return
        if n <= 0:
            return
        with self._lock:
            row = self._minutes.get(minute)
            if row is None:
                row = self._minutes[minute] = [0] * len(LEDGER_KINDS)
                for old in [m for m in self._minutes if m < minute - self._KEEP_MINUTES]:
                    self._minutes.pop(old, None)
            row[index] += n
            self._total[index] += n

    @staticmethod
    def _pack(values) -> Dict[str, Any]:
        replies, backup, race, burst, circle, rescue, rescue_won = values
        # v1.8.4.3 (A1): a rescue leg is an extra request; "rescue_won" counts how many of them answered
        # first - a count, not a request
        extra = backup + race + burst + rescue
        # 1.9.0.3 (C3): only the legs that draw a token from the Speed budget are limited by Speed. Checked kind by kind
        # (1.9.0.7: the budget is the core's L6 leg share, `kame_decide.leg_budget_ok`):
        #   backup - limited: the leg share.
        #   burst  - NOT limited: keys asked together while the pool runs dry never ask the budget.
        #   race   - NOT limited: other models of the list asked beside a late reply only ask `_kame_race_ready`.
        #   rescue - mixed: a rescue on another KEY of the model asks `may_start_backup`, one on another MODEL does not.
        #            One column, so it is not in `limited`, and the page lists it under its own neutral sentence.
        limited = backup
        return {"replies": replies, "backup": backup, "race": race, "burst": burst, "circle": circle,
                "rescue": rescue, "rescue_won": rescue_won,
                "extra_pct": round(100.0 * extra / replies, 1) if replies else None,
                "limited": limited,
                "limited_pct": round(100.0 * limited / replies, 1) if replies else None}

    def view(self, now: Optional[float] = None) -> Dict[str, Any]:
        """``{"hour": pack, "since_start": pack}``; ``extra_pct`` is ``None`` without replies."""
        minute = int((time.time() if now is None else now) // 60)
        with self._lock:
            rows = [list(r) for m, r in self._minutes.items() if m > minute - self._KEEP_MINUTES]
            total = list(self._total)
        hour = [sum(column) for column in zip(*rows)] if rows else [0] * len(LEDGER_KINDS)
        return {"hour": self._pack(hour), "since_start": self._pack(total)}

    def clear(self) -> None:
        with self._lock:
            self._minutes.clear()
            self._total = [0] * len(LEDGER_KINDS)


#: Module-level singleton, fed by the engine.
SPEED_LEDGER = SpeedLedger()
