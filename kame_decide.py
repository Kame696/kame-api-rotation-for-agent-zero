"""KAME's decision core (1.9.0.7): what to do after every refusal, and the state those decisions need.

One file, byte-identical in both ports (Hermes ``core/decide.py``, Agent Zero ``kame_decide.py``). Pure: standard
library only, no I/O, no logging, no clock of its own and no provider's reset hour. Every time comes in as an argument,
or through the two clocks given to ``Ledger`` (a monotonic clock for windows and rests, a wall clock that only turns
them into saved times and keeps a provider's stated return time for display).

A port reads a provider's refusal its own way and maps it onto one of the ``KINDS``. It then asks ``next_action`` what
to do: send a request (to which entry, on which keys, in which role), wait (until when, and why), or raise (the user
stopped, or every candidate refused the request itself). It notes every request it sends (``Ledger.sent``), every
refusal (``Ledger.refused`` and ``CallState.refused``) and every win (``note_win``, which judges whether a silent
main was slow and then notes the answer with ``Ledger.answered``).

The rules (refusal kind -> action, the quota, lock and model ledgers, the ranked list R1-R6 with R1a, the legs
L1-L10, the waits) are the ones of the 1.9.0.7 design, section 1, each measured on the owner's logs of 2026-11-24..28
and amended by the B0.4 architect decision and the B0.6 correction (``audit/2026-11-30-decide-sweep.md``): the quota is
per (key, model), learned from that key and model's own refusals only, and a daily refusal is re-tested after
``DAILY_COOLDOWN_S``; a count is the sends of the last 24 hours (B0.7).

Never raises: an internal error answers a short wait and counts in ``INTERNAL_ERRORS`` for the port to log once.
Keys are always fingerprints here; this module never sees a secret.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
from collections import deque
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

SCHEMA = 1

# ---------------------------------------------------------------------------------------------------- refusal kinds
DAY_SPENT = "day_spent"              # 429, the day's quota of this key and model: next key of the same model at once
MINUTE_SPENT = "minute_spent"        # 429 per minute / rate: next key at once, the key rests on the bucket
MODEL_BUSY = "model_busy"            # 5xx, overloaded, provider timeout: next ranked model at once, model busy
IDENTICAL_LOCK = "identical_lock"    # 429 identical payload: the conversation holds on the domain
DEAD_CONNECTION = "dead_connection"  # connect error, reset, closed before a byte, silent past the ceiling: next key
CACHE_REFUSED = "cache_refused"      # 4xx naming the cache: once more on the same key without it
TOO_BIG = "too_big"                  # 413, context length: next model whose window is not known too small
MODEL_MISSING = "model_missing"      # 404 for the model: skip it for MISSING_S
REQUEST_FAULT = "request_fault"      # another 400/422/410, a blocked prompt: each other model once
CREDENTIAL = "credential"            # 401/403: next key (the port's own key handling is unchanged)
BILLING = "billing"                  # billing: next key (the port's own key handling is unchanged)
EMPTY = "empty"                      # an empty 200: next key (the port's empty-answer budget is unchanged)
BROKEN_ANSWER = "broken_answer"      # 400, the model's own answer was unreadable: as empty, but asked only once more
USER_STOP = "user_stop"              # the host's or the user's stop: stop at once
KINDS = (DAY_SPENT, MINUTE_SPENT, MODEL_BUSY, IDENTICAL_LOCK, DEAD_CONNECTION, CACHE_REFUSED, TOO_BIG,
         MODEL_MISSING, REQUEST_FAULT, CREDENTIAL, BILLING, EMPTY, BROKEN_ANSWER, USER_STOP)
#: Refusals of the request itself: no key rests by one, and the reply ends with the first when every model gave one.
REQUEST_KINDS = (REQUEST_FAULT, TOO_BIG, MODEL_MISSING, BROKEN_ANSWER)
#: Refusals of a request's own key: a copy of it already out on another key (the fan) takes its place.
KEY_KINDS = (DAY_SPENT, MINUTE_SPENT, DEAD_CONNECTION, CREDENTIAL, BILLING)
#: Refusals of a copy that say nothing of the reply while its own request is out: only the ledger learns them.
COPY_KINDS = (DAY_SPENT, MINUTE_SPENT, DEAD_CONNECTION, CACHE_REFUSED)

# ------------------------------------------------------------------------------------------------------------ roles
LEAD = "lead"        # the request that carries the reply when no other is open
LEG = "leg"          # an extra request beside an open one (a trigger leg, or the replacement of a refused leg)
PROBE = "probe"      # a busy model asked again beside the reply, because it would lead when calm
RETRY = "retry"      # a busy model asked again because nothing else can answer (or a cache-free resend)
FAN = "fan"          # a request beside the reply's own path, on a free key (1.9.1.5); as a why, a copy of that request
ROLES = (LEAD, LEG, PROBE, RETRY, FAN)

# ----------------------------------------------------------------------------------------------- what rank() says
R_LEAD, R_HEALTHY, R_COLD, R_SICK = "lead", "healthy", "cold", "sick"           # usable, in this order (R1-R4)
R_FASTER = "faster"          # R1a: the entry that beat a slow main leads before it while the main's window runs
R_PROBE_DUE = "probe_due"                                                         # busy, its probe is due (R6)
R_EMPTY = "empty_held"       # 1.9.1.1 K1: answered empty in this conversation; usable, after every other usable one
USABLE = (R_LEAD, R_FASTER, R_HEALTHY, R_COLD, R_SICK, R_EMPTY)
#: Excluded (R5): busy, missing, spent (every key's day), resting (every free key rests), in_use (every free key
#: already carries a leg of this call), window (too big), refused (this request), lock, foreign (not servable here).
TERMINAL = ("refused", "missing", "window")

# ------------------------------------------------------------------------------------------- what blocking() says
B_LOCK, B_BUSY, B_DAY, B_RESTS = "lock", "busy", "day", "rests"
BLOCKING_KINDS = (B_LOCK, B_BUSY, B_DAY, B_RESTS)

# ------------------------------------------------------------------------------------------------- the parameters
# Module globals, read at call time (the virtual-time sweep sets them). Starred in the design: swept by B0.3.
LOCK_HOLD_S = 40.0           # * after an identical refusal (refused share 55% at 20-40 s, 12% at 40-120 s)
LOCK_MEMORY_S = 120.0        # a lock entry is forgotten this long after its last event (refused share 0 after 120 s)
MIN_COPY_GAP_S = 2.0         # * between two copies of one call's request on one model (decisions/0003: it held
#                              every model and call; a copy right after a 503 is refused "identical" no more often)
MAX_COPIES_60S = 2           # * copies of a conversation on a domain in COPY_WINDOW_S before a leg may add one (B0.3)
COPY_WINDOW_S = 60.0         # the lock trigger is 3% for a copy within 60 s of another, 0.6% beyond
FAST_REFUSAL_S = 6.0         # a lead or leg refused this soon (a fast 503, a daily 429) is not one of the call's
#                              copies under MAX_COPIES_60S; a probe or an identical-payload 429 always is (STATE 70)
LEG_Q = 0.85                 # * the leader's first-word quantile that opens a leg (and at least 2 x its median)
LEG_SHARE = 0.10             # legs per lead call of an entry, over its last LEG_SHARE_CALLS calls
LEG_SHARE_CALLS = 50
MAX_LEGS = 3                 # open legs per call
LEG_CEILING_MIN_S = 600.0    # a silent leg is a dead connection past max(this, 3 x p95)
PROBE_S = (30.0, 60.0, 120.0, 240.0, 480.0)          # * a busy model is asked again after these, one by one (STATE 73)
ONLY_RETRY_S = (15.0, 30.0, 60.0, 120.0, 120.0)      # * the same, when the list holds one model (B0.3: from 15 s)
RETRY_CAP_S = 10.0           # with nothing usable, every busy model is asked again at most this long after its 503
#                              (STATE 73: 120 s left the reply idle for minutes in a live storm of every model;
#                              decisions/0007: at 30 s one busy model alone answered fewer replies than 1.9.0.6)
PROBE_HEAR_S = 30.0          # R6: a probe that lost the race is heard at least this long for its first working chunk
#                              (1.8.4.2 S1e's judge; its model's p95 first word when longer, ``hear_s``)
HEARD_OK, HEARD_SILENT = "ok", "silent"     # R6: what hearing a lost probe found (a failure is read as any refusal)
SPARE_SHARE = 0.2            # * an optional leg needs this share of its bucket's learned day left (or unknown)
SICK_RATE = 0.5              # a warm model under this answer rate (a+1)/(n+2) is sick (R4)
WARM_MIN = 5                 # judged outcomes before a model is warm
RATE_FRESH_S = 3 * 3600.0    # 1.9.0.9: the answer rate the ranking reads counts only outcomes this recent (point 102)
WINDOW_SHARE = 0.95          # a prompt this share of a known window or more is too big for it
MINUTE_REST_S = 60.0         # minute_spent with no stated retry
DROP_REST_S = 30.0           # dead_connection
DROP_REST_SMALL_POOL_S = 5.0
DEAD_TWICE_S = 600.0         # a second dead request on a model within this is its busy sign (STATE 73)
SMALL_POOL = 3
MISSING_S = 6 * 3600.0       # model_missing
EMPTY_HOLD_S = 600.0         # 1.9.1.1 K1: a model that answered empty waits behind in that conversation; doubles
EMPTY_HOLD_MAX_S = 3600.0    # while it repeats, up to this; an answer of it there ends it (owner point 117)
DAY_WALK_KEYS = 4            # D1: keys of a main refused for the day asked per call, beside the reply (0003)
COLD_LEG_S = 6.0             # the leg trigger of a model with no first words learned (1.9.0.6 stream_triggers)
COLD_LEG_REASONING_S = 30.0  # the same for a model that thinks
MIN_LEG_TRIGGER_S = 1.0
# L2's late point (B0.4 C2): 1.9.0.6's cross-model leg time ``_home_late_s``, 3 x the median within half its slow
# bound, so no leg leaves later than 1.9.0.6's did. Index 0 plain, 1 thinking.
LATE_MIN_S = 8.0             # the late point is at least this
LATE_X = 3.0                 # times the leader's median first word
COLD_LATE_S = 12.0           # the late point of a model with no first words learned
LATE_FLOOR_S = (10.0, 12.5)  # half of 1.9.0.6's slow bound, 3 x median clamped to (20, 45) plain, (25, 60) thinking
LATE_CAP_S = (22.5, 30.0)
# L2's speed point (B0.4 C3): 1.9.0.4 R3, a clearly faster model joins at its own usual first word.
CROSS_FAST_MIN_S = 2.0       # a speed leg never leaves before this
SPEED_RATIO = 2.0            # the target's median times this is at most the leader's (also the slow verdict's margin)
# R1a (B0.4 C1): a main beaten clearly by a faster model yields the lead to it for this long, doubling while it keeps
# losing (1.9.0.6 _BUSY_FIRST_S 30 s doubling to _BUSY_MAX_S 300 s; 0028 D12). A win of the main clears it.
SLOW_S = (30.0, 60.0, 120.0, 240.0, 300.0)
# S1 (1.9.0.7 live A/B #2, decisions/0005): a streaming call whose every open leg is silent past this many times its
# own late point is stalled, and its next leg leaves as a lead would; at most MAX_STALL_LEGS such legs per call, each
# once every open leg, the last stall leg too, is silent past that point (decisions/0008: with one, a call whose every
# request hung sent nothing for 79 s, live A/B 2026-12-06).
STALL_LATE_X = 2.0
MAX_STALL_LEGS = 3
# decisions/0007: on a key the call already uses (one key, decisions/0006) the stall leg is the reply's only help, so it
# leaves at the late point itself, where L2 would have sent its leg had there been a free key. Only as the call's first
# stall leg (MAX_REUSE_STALLS): on one key every request spends the same day (decisions/0008: three cost answers).
REUSE_STALL_X = 1.0
MAX_REUSE_STALLS = 1
# The race (1.9.1.5, decisions/0011): the request that carries the reply does not wait alone. Beside it leaves the model
# of the user's list, or another key of the same one, whose answer is expected to save the most, and it leaves when the
# seconds it saves are worth what it takes from the day (``_race_leg``); the first to speak is the reply. Every request
# counts in a free key's day, one cut while it waits too, so the extra ones live on a purse: FAN_PURSE of each model's day,
# and more as the day ends and the replies need less of the rest. His 21 days through this core (research/1.9.1.5/tools/
# day_sim.py, FINDINGS R) choose the numbers; they sit on a plateau, not on a peak. Only on keys the provider itself called
# free (``Ledger.is_free``): no bill grows.
FAN_COPIES = 16              # requests a call may send beside the reply's own path in all
FAN_WAIT_S = 7.0             # a silent reply is expected to wait this much longer,
FAN_WAIT_X = 0.8             # plus this many times the silence so far: the longer it lasted, the longer it lasts
FAN_LATE_Q = 0.9             # but a reply not yet later than this share of its model's is expected within it
FAN_PRICE_S = 4.0            # the seconds a request must save while its model's purse is whole; an emptier one asks more
FAN_CHEAP_S = 2.0            # and never under this, however much the day has left: a burst of ten saves no more than four
FAN_PURSE = 0.3              # the share of a model's day these requests may use; the rest is the replies' own
FAN_DAY = 300                # what a busy day's replies ask of one model; past it nothing is kept for them
FAN_DAY_S = 20 * 3600.0      # they have all been made this long after the day began
FAN_USUAL_S = 5.0            # the first word expected of a model nobody has timed
COMPANY = 2                  # 1.9.1.6: requests that may leave with the reply itself while the day has room (``_company``)
FAN_AGAIN_X = 0.5            # each 503 of a model in this call halves what another request to it is expected to give
COPIES_UNHEARD = 3           # requests of one model out and silent, all younger than COPIES_HEAR_S, before another copy of
COPIES_HEAR_S = 3.0          # it leaves: a refusal takes 1.0 to 3.5 s to arrive (research/1.9.1.6/copies_and_refusal_times.py)
FAN_BIG_TOKENS = 150_000     # prompts this big leave FAN_BIG_GAP_S apart: each is uploaded whole beside the request (his
FAN_BIG_GAP_S = 4.0          # line: four of 350 kB at once cost the first 0.3 s, research/1.9.1.5/tools/upload_cost.py)
PICTURE_TOKENS = 1_600       # 1.9.1.6: what a picture takes of a model's window, whatever its bytes (``prompt_size``)
# A free key's day does not close at once: after the refusal that called it over, Google served his keys about 7 requests
# more, one try in two at first (tools/after_day_over.py). So while a reply is silent such a key is asked again, one at a
# time, this long after its refusal and twice as long after each further one, up to SPENT_AGAIN_MAX_S.
SPENT_AGAIN_S = 20.0
SPENT_AGAIN_MAX_S = 600.0
FREE_MARK_S = 30 * 24 * 3600.0   # a key is free for this long after its provider last said so
FREE_OUTGROWN_X = 2          # a key that served this many times its stated free day in 24 h is on another plan now
DAY_STATED_S = 3600.0        # a return a daily refusal states at least this far ahead is when that day ends
# 1.9.1.5 (owner point 161): a model whose usual first word is within this is quick. Among the quick ones the list's
# order stands, so the reply goes to the user's smartest of those that answer now, not to the fastest by a second.
QUICK_S = 4.0
IDLE_CHECK_S = 15.0          # with nothing timed ahead, ask again after this (the keep-alive cadence)
MIN_WAIT_S = 0.05            # a wait always ends after now
INTERNAL_WAIT_S = 0.5        # the answer to an internal error
LIMITS_KEPT = 7              # learned daily limits kept per bucket (their median is the limit)
#: 1.9.1.3: a probe heard to its first working chunk is kept against the reply that beat it this long at most; a probe
#: heard later is judged by nothing (its model simply serves again, as before).
BACK_KEPT_S = 600.0
# B0.6: a daily refusal rests that key and model for the re-test interval, then the key is asked again when it is next
# selected: how KAME finds out the quota is back, for any provider, trusting no one's clock (1.9.0.6's re-test:
# carousel DAILY_COOLDOWN_S 3600, the setting ``daily_quota_cooldown_seconds``, which the port writes here). A return
# time the refusal states ("retry in 11h52m", ``retry-after``) is kept for display only (``Ledger.stated_until``).
DAILY_COOLDOWN_S = 3600.0
# 1.9.1.6: no key rests longer than this after a refusal, whatever the provider states (the setting ``max_hold_seconds``,
# which the port writes here): past it the key is asked again. From 1.9.0.7 to 1.9.1.5 the walk did not read it.
MAX_HOLD_S = 3600.0
# B0.7: a (key, model) count is the requests KAME sent on it in the last COUNT_WINDOW_S, a rolling window of its own
# send times (never a provider's clock or reset hour); a daily refusal and the first answer after a rest still restart
# it. Sends are kept as [first send, n]: a send within COUNT_WINDOW_S / SENDS_KEPT of the newest entry's first send
# joins it, so at most SENDS_KEPT entries cover the window whatever the rate (a limit past the bound is counted and
# learned in full), and an entry leaves the window with its first send (the later ones in it at most that grain early).
COUNT_WINDOW_S = 24 * 3600.0
SENDS_KEPT = 64
#: The quota bucket of a model, when a provider documents that a model spends another's quota. A row is allowed only
#: with a citation of that provider's own docs beside it; there is none. Every model is its own bucket. Google counts
#: per project ("Rate limits are applied per project, not per API key", ai.google.dev/gemini-api/docs/rate-limits, now
#: aistudio.google.com/docs/rate-limits, read 2026-11-30) and per model (its daily 429 says "Rate limit exceeded for
#: model <model> (limit: N requests per day ...)", and 3.5 answered on keys whose 3.6 day was spent, the owner's
#: logs); the core counts per (key, model) and never infers that keys share a project or that models share a quota.
#: A daily 429 whose body names another model rests nothing but its own key and model (``BUCKET_MISMATCHES``); that the
#: two spend one day is the provider's word, kept for the race's purse only (``Ledger._shares``, 1.9.1.5).
DEFAULT_BUCKETS: Dict[str, str] = {}

#: Internal errors, for the port to log once: ``{"n": count, "last": "Type: message"}``.
INTERNAL_ERRORS: Dict[str, Any] = {"n": 0, "last": ""}
#: Daily refusals whose body names another model than the entry's, for the port to log once: ``{"n": count, "last":
#: "<entry> named <model>"}`` (never a key). No limit is learned from them; only their own key and model rest.
BUCKET_MISMATCHES: Dict[str, Any] = {"n": 0, "last": ""}

WHY_TRIGGER = "trigger"      # an L2 leg at the tail trigger or the late point: the call gains a slot
WHY_SPEED = "speed"          # an L2 leg at the speed point (never held by the leg share): the call gains a slot
WHY_REPLACE = "replace"      # an L9 replacement
WHY_SAME_MODEL = "same_model"
WHY_CACHE = "cache"
WHY_STALL = "stall"          # S1: a stalled call's next model (every open leg silent past its own late point)
WHY_SECOND_KEY = "second_key"   # R7: a model's first 503 since it answered, once more on another key (decisions/0008)
WHY_LIST = "list"            # 1.9.1.5: another model of the user's list, asked beside the reply (``_race_leg``)
WHY_TRY = "try"              # the same, of a model nobody has timed or one marked busy: heard after the reply, as a probe
WHY_AGAIN = "again"          # a free key whose day was called over, asked again (``_spent_again``); the port asks that very key


def _internal(exc: BaseException) -> None:
    try:
        INTERNAL_ERRORS["n"] = int(INTERNAL_ERRORS.get("n", 0)) + 1
        INTERNAL_ERRORS["last"] = f"{type(exc).__name__}: {exc}"[:300]
    except Exception:  # noqa: BLE001 - the counter itself must never fail a reply
        pass


# ------------------------------------------------------------------------------------------------------ data types
@dataclass(frozen=True)
class Refusal:
    kind: str
    entry: str
    key: str = ""
    at: float = 0.0
    retry_after_s: Optional[float] = None   # minute_spent: the rest; day_spent: the stated return, display only
    bucket: Optional[str] = None      # the model a daily 429 names (another model than the entry's: a mismatch)
    tokens: int = 0                   # the prompt size a too_big refusal was given
    free: str = ""                    # who pays, when a quota refusal says it: "*" the key is free, "model" this model is
    limit: int = 0                    # the requests a day it states (0: none stated); both read by ``quota_words``
    one_model: bool = False           # a denial, or an allowance over, whose words are about this model: the key's others stay


@dataclass(frozen=True)
class Candidate:
    entry: str                        # the model as the port names it (e.g. "gemini:gemini-3.6-flash")
    domain: str = ""                  # the lock domain: the endpoint host
    bucket: Optional[str] = None      # None: the ledger's bucket_of(entry)
    keys: Tuple[str, ...] = ()        # key fingerprints, in the pool's order
    main: bool = False                # the call's lead model (the one the user picked)
    window: Optional[int] = None      # the context window in tokens, when the profile knows it
    servable: bool = True             # False: the port cannot serve it inside this call ("foreign")
    reasoning: bool = False           # a thinking model (its cold leg trigger is longer)
    turn: int = 0                     # the models of a later turn are asked when those before them cannot answer (1.9.1.8)
    patient: bool = False             # an account or a model on the user's machine: never left for being slow (1.9.1.8)


@dataclass(frozen=True)
class Action:
    do: str                           # "send" | "wait" | "raise"
    entry: Optional[str] = None
    key: Optional[str] = None         # a default pick: the first allowed key
    role: Optional[str] = None
    until: Optional[float] = None     # for a wait: when to ask again at the latest (monotonic)
    why: str = ""
    keys: Tuple[str, ...] = ()        # the keys allowed for this send (the port's carousel picks among them)
    domain: str = ""
    bucket: Optional[str] = None


@dataclass
class Leg:
    entry: str
    key: str
    role: str
    started_at: float
    domain: str = ""
    first_sign_at: Optional[float] = None
    why: str = ""                     # the Action's why (a stall leg refused at the door gives its turn back)
    copy: bool = False                # it left as a copy (the fan), whatever role it took over since
    asked_at: float = 0.0             # when the request it copies left (its own ``started_at`` when it is no copy): a
    #                                   first word is the wait the reply had, so a copy sent at 8 s that speaks at 9
    #                                   does not teach the model a 1 s first word

    def __post_init__(self) -> None:
        self.asked_at = self.asked_at or self.started_at


@dataclass
class CallState:
    conv: str = ""
    started_at: float = 0.0
    legs: List[Leg] = field(default_factory=list)
    refusals: List[Refusal] = field(default_factory=list)
    seen: bool = False                # text already shown: its own model goes on with it, then the list (``others_go_on``)
    seen_entry: Optional[str] = None
    stream: bool = True
    aux: Optional[str] = None
    max_wait_s: Optional[float] = None
    nonstream_budget_s: Optional[float] = None
    stopped: bool = False
    tokens: int = 0                   # what the prompt takes of a model's window, about; 0: not known, or not trusted
    weight: int = 0                   # the same with each picture whole, as it is uploaded (``prompt_size``)
    slots: int = 1                    # legs the call has decided to run (L2 adds one, L9 refills them)
    sends: int = 0
    stalls: int = 0                   # S1 legs sent, but those refused at the door (at most MAX_STALL_LEGS)
    cache_retried: set = field(default_factory=set)
    bad_keys: set = field(default_factory=set)        # (entry or "*", key) refused for this call
    copies: List[Tuple[float, str]] = field(default_factory=list)   # (sent at, domain): this call's own copies (L5)
    second_keys: set = field(default_factory=set)     # R7: the models this call asked on a second key after a 503
    empty_noted: set = field(default_factory=set)     # K1: the models whose empty answer the ledger holds (once)
    fan: int = 0                      # requests it may send beside the reply's path (``fan_copies``; 0: one at a time)
    fans: Dict[str, int] = field(default_factory=dict)    # entry -> how many of them went to it
    raced: int = 0                    # how many of them asked another model of the list (``_race_leg``)
    skipped: set = field(default_factory=set)         # the models the port had no key for in this race
    raced_keys: Dict[str, int] = field(default_factory=dict)   # entry -> its keys refused for their quota in the race
    carried: int = 0                  # refused requests whose place a copy took: each copy is the reply's next request
    turn: int = 0                     # the last turn of models in this reply's pool (``_open_pool``)
    turn_at: Optional[float] = None   # when it opened
    passed: Optional[str] = None      # for the record only (``_passed_over``); "" when the first model began the reply
    cross: bool = True                # another model may be asked beside the reply (not on Agent Zero's Responses route)

    def empty_entries(self) -> set:
        """K1: the models that gave this call nothing it can use, empty or broken: asked again after every other one."""
        return {r.entry for r in self.refusals if r.kind in (EMPTY, BROKEN_ANSWER)}

    def own_legs(self) -> List[Leg]:
        """The open requests that hold a place of the call: all but the fan's copies."""
        return [x for x in self.legs if x.role != FAN]

    def open(self, action: Action, key: str, at: float) -> Leg:
        """Note a request the port sent for ``action`` on ``key``. A copy (the fan) takes no place of the call: it is
        none of its L5 copies and adds no slot."""
        leg = Leg(action.entry or "", key, action.role or LEAD, at, domain=action.domain, why=action.why)
        if leg.role == FAN:
            leg.copy, leg.asked_at = True, min((x.asked_at for x in self.legs if x.entry == leg.entry), default=at)
            self.fans[leg.entry] = self.fans.get(leg.entry, 0) + 1
            self.raced += leg.why != FAN
        else:
            self.copies.append((at, action.domain))
        self.legs.append(leg)
        self.sends += 1
        if action.why in (WHY_TRIGGER, WHY_SPEED, WHY_SAME_MODEL, WHY_STALL):
            self.slots += 1
        if action.why == WHY_STALL:
            self.stalls += 1
        if action.why == WHY_CACHE:
            self.cache_retried.add(action.entry)
        if action.why == WHY_SECOND_KEY:
            self.second_keys.add(action.entry)
        return leg

    def copied(self, entry: str) -> None:
        """A port that has no key for a request beside the reply says so: that model is not asked for again in this race."""
        self.skipped.add(entry)

    def new_race(self) -> None:
        """Each race of the reply has requests of its own beside it: after a cut the silence is on the screen again."""
        self.fans, self.raced, self.raced_keys, self.skipped = {}, 0, {}, set()

    def copies_until(self, domain: str, now: float) -> float:
        """L5: when a leg of this call may add a copy on ``domain`` (0.0: now). It needs fewer than MAX_COPIES_60S of
        this call's own copies there in the last COPY_WINDOW_S (the lock trigger is flat in the number of earlier
        copies, so other calls' copies lower no risk and are not counted, B0.4 C4)."""
        mine = sorted(t for t, d in self.copies if d == domain and now - t < COPY_WINDOW_S)
        if len(mine) < MAX_COPIES_60S:
            return 0.0
        until = mine[len(mine) - MAX_COPIES_60S] + COPY_WINDOW_S
        return until if until > now else 0.0

    def sign(self, entry: str, key: str, at: float, leg: Optional[Leg] = None) -> None:
        """The leg showed its first sign (a reasoning chunk, text or a tool call). ``leg``: the one ``open`` returned,
        when the port has it (two legs of one call may share a model and a key: S1 on one key, decisions/0006); else
        every leg of ``entry`` on ``key``."""
        for x in self.legs:
            if (x is leg or (leg is None and x.entry == entry and x.key == key)) and x.first_sign_at is None:
                x.first_sign_at = at

    def close(self, entry: str, key: str, leg: Optional[Leg] = None) -> Optional[Leg]:
        """Close ``leg`` (the one ``open`` returned), or without it the first leg of ``entry`` on ``key``."""
        for i, x in enumerate(self.legs):
            if x is leg or (leg is None and x.entry == entry and x.key == key):
                return self.legs.pop(i)
        return None

    def refused(self, r: Refusal, leg: Optional[Leg] = None) -> Optional[Leg]:
        """Note a refusal of one of this call's requests: its leg closes. A lead or leg refused within FAST_REFUSAL_S
        (but an identical lock) leaves the call's copies: refused at the door, it holds no leg of this call (L5). A
        quota refusal (day or minute) is at the door however long it took to come back: a slow one held the next
        model's leg and the main's keys were asked one by one (2026-12-03). A probe still counts: it is optional, and
        a spent model's keys must not be probed one after another; R7's second key does not (once per call and model,
        decisions/0008). A stall leg refused at the door never was the reply's path: it gives its turn back
        (decisions/0007). ``leg``: the refused one, as in ``close``.

        The fan (1.9.1.5): a request refused on its own key's account hands its place to a copy of it that is out (the
        next key, asked already); a copy's refusal of that sort is the ledger's alone (the reply's request is out)."""
        place = self._place(r.entry, r.key, leg)
        leg = self.close(r.entry, r.key, leg)
        if leg is not None and leg.role == FAN and r.kind in COPY_KINDS:
            self._race_again(leg, r.kind)
            return leg
        if leg is not None and (leg.role not in (PROBE, FAN) or leg.why == WHY_SECOND_KEY) and r.kind != IDENTICAL_LOCK \
                and (r.kind in (DAY_SPENT, MINUTE_SPENT) or 0.0 <= r.at - leg.started_at <= FAST_REFUSAL_S):
            try:
                self.copies.remove((leg.started_at, leg.domain))
            except ValueError:
                pass
            if leg.why == WHY_STALL and self.stalls > 0:
                self.stalls -= 1
        if leg is not None and r.kind in KEY_KINDS:
            self._hand_over(leg, place)
        self.refusals.append(r)
        self._mark(r)
        return leg

    def _mark(self, r: Refusal) -> None:
        """What a refusal closes for the rest of the call: its key (everywhere, where its money is, or for one model), or
        the call."""
        if r.kind == CREDENTIAL:
            self.bad_keys.add((r.entry if r.one_model else "*", r.key))
        elif r.kind == BILLING:
            self.bad_keys.add((r.entry if r.one_model else paid_from(r.entry), r.key))
        elif r.kind == EMPTY:
            self.bad_keys.add((r.entry, r.key))
        elif r.kind == USER_STOP:
            self.stopped = True

    def _race_again(self, leg: Leg, kind: str) -> None:
        """A quota refusal of a race's request is its key's alone and says nothing of the model's other keys (two apps on
        the same keys meet it often): its turn is given back, and the model may be asked on its next key, one at a time,
        DAY_WALK_KEYS in a race (no burst on a spent model, REJECTED R15)."""
        if kind not in (DAY_SPENT, MINUTE_SPENT) or leg.entry not in self.fans:
            return
        self.raced_keys[leg.entry] = self.raced_keys.get(leg.entry, 0) + 1
        self.raced -= leg.why != FAN
        self.fans[leg.entry] -= 1
        if not self.fans[leg.entry]:
            del self.fans[leg.entry]

    def _place(self, entry: str, key: str, leg: Optional[Leg]) -> int:
        """Where ``close`` would take a leg from."""
        return next((i for i, x in enumerate(self.legs)
                     if x is leg or (leg is None and x.entry == entry and x.key == key)), 0)

    def _hand_over(self, gone: Leg, place: int) -> None:
        """The fan: the first copy of the closed request ``gone`` still out takes its role, its why and its place."""
        x = next((x for x in self.legs if x.role == FAN and x.entry == gone.entry), None)
        if x is None or gone.role == FAN:
            return
        x.role, x.why = gone.role, gone.why
        self.carried += 1
        self.legs = [y for y in self.legs if y is not x]
        self.legs.insert(place, x)
        if (gone.started_at, gone.domain) not in self.copies:
            self.copies.append((x.started_at, x.domain))

    def leader(self) -> Optional[Leg]:
        """The request that carries the reply: the first open one that is no copy, else the first copy."""
        return next(iter(self.own_legs() or self.legs), None)

    def refused_entries(self) -> set:
        out, once = set(), set()
        for r in self.refusals:
            if r.kind in (CACHE_REFUSED, BROKEN_ANSWER):
                if (r.kind, r.entry) in once:
                    out.add(r.entry)         # again without the cache, or broken again: the request's own fault
                once.add((r.kind, r.entry))
            elif r.kind in REQUEST_KINDS:
                out.add(r.entry)
        return out


@dataclass(frozen=True)
class Blocking:
    kind: str                         # one of BLOCKING_KINDS
    until: float                      # monotonic: when it may end
    clear_pool_helps: bool
    n: int
    m: int
    entry: Optional[str] = None


# ---------------------------------------------------------------------------------------------------- conversation
def conversation_fp(messages: Any) -> str:
    """SHA-1 of the messages up to and including the first user message, the system message included: the scope of
    Google's identical-payload lock (it follows the conversation a tool step later)."""
    head = []
    for message in messages or []:
        head.append(message)
        if isinstance(message, dict) and message.get("role") == "user":
            break
    return hashlib.sha1(json.dumps(head, sort_keys=True, default=str).encode()).hexdigest()


def prompt_size(*parts: Any) -> Tuple[int, int]:
    """1.9.1.6: ``(tokens, weight)`` of a prompt, about, at four characters a token. ``tokens`` is what it takes of a model's
    window: a picture is PICTURE_TOKENS, however many bytes (a screenshot of 250 kB read as 85,000 tokens before).
    ``weight`` is what is uploaded, each picture whole. Every wire's shape: a data URL, or ``data`` beside its type."""
    text = media = pictures = 0
    stack: List[Any] = list(parts)
    while stack:
        item = stack.pop()
        if isinstance(item, str):
            if item.startswith("data:"):
                pictures, media = pictures + 1, media + len(item)
            else:
                text += len(item)
        elif isinstance(item, dict):
            raw = item.get("data")
            if isinstance(raw, str) and any(name in item for name in ("media_type", "mime_type", "mimeType")):
                pictures, media = pictures + 1, media + len(raw)
                item = {name: value for name, value in item.items() if name != "data"}
            stack.extend(item.values())
        elif isinstance(item, (list, tuple)):
            stack.extend(item)
        elif hasattr(item, "content"):
            stack.append(item.content)
    return text // 4 + pictures * PICTURE_TOKENS, (text + media) // 4


# --------------------------------------------------------------------------------------------------------- buckets
def _split_entry(entry: str) -> Tuple[str, str]:
    text = str(entry or "")
    cut = max(text.rfind(":"), text.rfind("/"))
    return (text[:cut + 1], text[cut + 1:]) if cut >= 0 else ("", text)


#: ``provider:model:free``: OpenRouter and NagaAI count the models with such an id apart from the paid ones of the same key:
#: a free day that is over leaves the paid models, credit that is gone leaves the free ones (sources and cases:
#: ``tests/test_1_9_1_6_free_models.py``).
_FREE_ID = re.compile(r"[^:]+:.+:free(?::|$)", re.I)


def paid_from(entry: str) -> str:
    """What a limit of the whole key covers for this model: its provider's models, the free ones apart."""
    entry = str(entry or "")
    provider = entry.split(":", 1)[0]
    return provider + ":free" if _FREE_ID.match(entry) else provider


def refused_key(bad: Any, entry: str, key: str) -> bool:
    """Whether this call may not ask ``key`` for this model: bad for all, its credit gone, or refused on the model."""
    return ("*", key) in bad or (entry, key) in bad or (paid_from(entry), key) in bad


def _parts(text: str) -> set:
    return {p for p in str(text or "").strip().lower().replace("/", ":").split(":") if p}


def _since_text(wall: float) -> str:
    """When a quota count last restarted, as a fixed-width string that sorts like the time (the saved row's third
    field: a store merging two profiles keeps the later one, ``core/ledger_store.py``)."""
    return "%017.3f" % max(0.0, float(wall or 0.0))


def _window_count(sends: Sequence[Sequence[float]], now: float, window_s: Optional[float] = None) -> int:
    """The sends of a quota row in the last ``window_s`` (the rolling window) at ``now`` (entries: ``[first send, n]``)."""
    window_s = COUNT_WINDOW_S if window_s is None else window_s
    return sum(int(n) for t, n in sends if now - t < window_s)


def _add_send(sends: List[List[float]], now: float) -> None:
    """Note one send: the window's old entries leave, a send within the grain of the newest entry joins it, and at
    most ``SENDS_KEPT`` entries stay (the oldest go first)."""
    sends[:] = [s for s in sends if now - s[0] < COUNT_WINDOW_S]
    if sends and now - sends[-1][0] < COUNT_WINDOW_S / max(1, int(SENDS_KEPT)):
        sends[-1][1] += 1
    else:
        sends.append([now, 1])
    del sends[:-max(1, int(SENDS_KEPT))]


#: Who pays, in a provider's own words: "free tier" is said of the key's account, "free-models-per-day" (OpenRouter) of
#: the free models only, on a key that also serves paid ones.
_FREE_KEY = re.compile(r"free[ _-]?tier", re.I)
_FREE_MODEL = re.compile(r"\bfree[ -]models?[ -]per[ -](?:day|min)", re.I)
_PAID_KEY = re.compile(r"paid[ _-]?tier", re.I)
#: The requests a day a quota refusal states. Google's two routes and OpenAI's and Groq's wording (the texts are in
#: ``tests/test_1_9_1_5_fan.py``); a number of tokens, of a minute or of an offer ("unlock 1000 ...") is none of these.
_DAY_LIMIT = (re.compile(r"\blimit:?\s{0,4}([\d,]{1,12})\s{1,4}requests?\s{1,4}per\s{1,4}day\b", re.I),
              re.compile(r"\brequests? per day\b[^.:\n]{0,24}:\s{0,4}limit\s{1,4}([\d,]{1,12})", re.I),
              re.compile(r"\blimit:\s{0,4}([\d,]{1,12}),\s{0,4}model:[^\n]{0,200}?\brequests? per day\b", re.I),
              re.compile(r"Requests\w{0,40}PerDay[^{}]{0,400}?quotaValue\W{1,8}([\d,]{1,12})", re.I))


def quota_words(text: str) -> Tuple[str, int]:
    """``(free, limit)`` of a quota refusal's own words, for ``Refusal``: "*" (the key is on a free plan), "model" (this
    model is free on it), "paid" or "" (not said), and the requests a day it states (0: none). The port gives the
    provider's text only, never what its host added to it. Any provider: what it does not say is not known."""
    text = str(text or "")[:8000]
    free = "*" if _FREE_KEY.search(text) else "model" if _FREE_MODEL.search(text) \
        else "paid" if _PAID_KEY.search(text) else ""
    found = next((m for m in (p.search(text) for p in _DAY_LIMIT) if m), None)
    digits = found.group(1).replace(",", "") if found else ""
    return free, int(digits) if digits else 0


def _names_own(named: Optional[str], entry: str, bucket: str) -> bool:
    """Whether a daily 429 body's model (``models/gemini-3.6-flash``, ``gemini-3.6-flash``, a full entry) is the
    entry's own, or its bucket's: the last part of the name is one of their parts. No name is no mismatch."""
    name = str(named or "").strip().lower().replace("/", ":")
    if not name:
        return True
    last = name.split(":")[-1]
    return not last or last in (_parts(entry) | _parts(bucket))


# ---------------------------------------------------------------------------------------------------------- Ledger
class Ledger:
    """The state the decisions need, for one process: the quota per (key, model), the model states, the lock ledger
    per (domain, conversation), key rests, missing models, no-cache models, known windows and the leg share.
    ``clock()`` is monotonic seconds (windows and rests); ``wall()`` epoch seconds (saved times, a stated return for
    display). A lock guards the in-memory updates only; nothing here does I/O (``to_json`` / ``from_json`` give and
    take a dict).

    The quota of a (key, model) is learned from its own refusals only (B0.6): a daily refusal rests it for
    ``DAILY_COOLDOWN_S`` (the re-test), and its count is the sends of the last ``COUNT_WINDOW_S`` (B0.7), restarting at
    its last daily refusal and at its first answer after a rest, so no clock or reset hour of any provider is needed.
    Nothing is ever skipped by inference from another key or another model."""

    def __init__(self, clock, wall):
        self.clock = clock
        self.wall = wall
        self._lk = threading.RLock()        # ``join`` holds it around a save's picture and its return
        # (key, bucket) -> [sends ([first send (monotonic), n], at most SENDS_KEPT), rest until (monotonic), stated
        # return (wall, display), when the count last restarted (wall; 0.0: since this ledger began)]
        self._q: Dict[Tuple[str, str], List[Any]] = {}
        self._limits: Dict[str, List[int]] = {}                # bucket -> learned daily limits
        # bucket -> [requests a day a refusal stated, when (wall), when it said that day ends (wall; 0.0: it did not)]
        self._day_limits: Dict[str, List[float]] = {}
        # bucket -> the bucket whose day it spends, as its provider's own refusal named it (the race's purse only)
        self._shares: Dict[str, str] = {}
        # (key, bucket) -> (daily refusals in a row, the last one, monotonic): when a spent key is asked again
        self._again: Dict[Tuple[str, str], Tuple[int, float]] = {}
        # (key, bucket or "*") -> when its provider last called it free (wall); below zero: when that stopped being so
        self._free: Dict[Tuple[str, str], float] = {}
        # main entry -> [its probe sent at (monotonic), the winner's own first word f_w, winner, noted at]: a probe
        # still silent when another entry won its call (1.9.1.3, ``note_win``), until it is heard (``note_heard``)
        self._back: Dict[str, List[Any]] = {}
        # entry -> [since, n, last] while busy; n 0: the busy state ended at ``last`` (an answer, a probe heard, Clear
        # pool), kept so that a save and a load keep whichever is later, the end or a busy row (``_keep_later``)
        self._models: Dict[str, List[float]] = {}
        self._dead: Dict[str, float] = {}                       # entry -> its last dead request (STATE 73)
        self._locks: Dict[Tuple[str, str], Dict[str, Any]] = {}  # (domain, conv) -> refused, last, sends
        self._rests: Dict[Tuple[str, str], float] = {}         # (key, bucket or "*") -> until (monotonic)
        self._missing: Dict[str, float] = {}                   # entry -> until (monotonic)
        self._nocache: set = set()
        self._window: Dict[str, int] = {}                      # entry -> a prompt size it refused
        self._legs: Dict[str, deque] = {}                      # lead entry -> legs per lead call (last N calls)
        self._slow: Dict[str, List[Any]] = {}                  # main entry -> [since, n, last, by] (R1a); n 0: ended
        self._empty: Dict[Tuple[str, str], List[float]] = {}   # (entry, conv) -> [held until (monotonic), n] (K1)
        self._cleared = 0.0                                     # when Clear pool last ran (wall; 0.0: never)

    # -- time ----------------------------------------------------------------------------------------------------
    def _now(self, at: Optional[float]) -> float:
        return float(self.clock()) if at is None else float(at)

    def _to_wall(self, mono: float) -> float:
        return float(self.wall()) - (float(self.clock()) - mono)

    def _to_mono(self, wall_t: float) -> float:
        return float(self.clock()) - (float(self.wall()) - wall_t)

    # -- buckets -------------------------------------------------------------------------------------------------
    def bucket_of(self, entry: str) -> str:
        """The quota bucket of an entry: the entry itself (each model its own quota), unless a cited seed says
        otherwise (``DEFAULT_BUCKETS``, empty). Never learned from a refusal's body."""
        try:
            prefix, model = _split_entry(entry)
            if model in DEFAULT_BUCKETS:
                return prefix + DEFAULT_BUCKETS[model]
            return str(entry)
        except Exception as exc:  # noqa: BLE001
            _internal(exc)
            return str(entry)

    # -- notes ---------------------------------------------------------------------------------------------------
    def sent(self, entry: str, key: str, conv: str, domain: str, at: Optional[float] = None, role: str = LEAD,
             bucket: Optional[str] = None, lead: Optional[str] = None) -> None:
        """A request left: it counts on its key and bucket whatever comes back, and it is a copy of the
        conversation on the domain."""
        try:
            now = self._now(at)
            b = bucket or self.bucket_of(entry)
            with self._lk:
                row = self._q.setdefault((key, b), [[], 0.0, 0.0, 0.0])
                _add_send(row[0], now)
                self._outgrown(key, b, row[0], now)
                lk = self._locks.setdefault((domain, conv), {"refused": None, "last": now, "sends": []})
                lk["sends"] = [s for s in lk["sends"] if now - s[0] < COPY_WINDOW_S] + [(now, entry, key)]
                lk["last"] = max(lk["last"], now)
                if role == LEAD:
                    self._legs.setdefault(entry, deque(maxlen=LEG_SHARE_CALLS)).append(0)
                elif role == LEG and lead:
                    dq = self._legs.setdefault(lead, deque(maxlen=LEG_SHARE_CALLS))
                    if not dq:
                        dq.append(0)
                    dq[-1] += 1
                self._prune_locks(now)
        except Exception as exc:  # noqa: BLE001
            _internal(exc)

    def refused(self, r: Refusal, conv: str, domain: str, pool_size: Optional[int] = None) -> None:
        """Write what a refusal teaches (section 1.1). Kinds with nothing to remember beyond the call are ignored."""
        try:
            now = self._now(r.at if r.at else None)
            k = r.kind
            if k == DAY_SPENT:
                # B0.6: this key and model only, for the re-test interval; a stated return is for display. A body
                # naming another model teaches nothing (the 1.9.0.6 mislabelling): counted, the port logs it once.
                b = self.bucket_of(r.entry)
                own = _names_own(r.bucket, r.entry, b)
                if not own:
                    BUCKET_MISMATCHES["n"] = int(BUCKET_MISMATCHES.get("n", 0)) + 1
                    BUCKET_MISMATCHES["last"] = f"{r.entry} named {str(r.bucket).strip()}"[:300]
                stated = 0.0
                if r.retry_after_s is not None and float(r.retry_after_s) > 0:
                    stated = self._to_wall(now) + float(r.retry_after_s)
                with self._lk:
                    self._heed(r, b, own, now)
                    n, at = self._again.get((r.key, b)) or (0, now)
                    self._again[(r.key, b)] = (n + 1 if now - at <= DAILY_COOLDOWN_S else 1, now)
                    row = self._q.setdefault((r.key, b), [[], 0.0, 0.0, 0.0])
                    passed = _window_count(row[0], now) - 1   # the refused request was counted when it left
                    if passed > 0 and own:
                        limits = self._limits.setdefault(b, [])
                        limits.append(passed)
                        del limits[:-LIMITS_KEPT]
                    row[0] = []                        # the count runs from this refusal
                    row[1] = max(float(row[1]), now + max(0.0, min(float(DAILY_COOLDOWN_S), float(MAX_HOLD_S))))
                    row[2] = stated
                    row[3] = self._to_wall(now)
                    self._forget_copy(conv, domain, r.entry, r.key)
            elif k == MINUTE_SPENT:
                b = self.bucket_of(r.entry)
                rest = MINUTE_REST_S if r.retry_after_s is None else max(0.0, min(float(r.retry_after_s), float(MAX_HOLD_S)))
                with self._lk:
                    self._heed(r, b, _names_own(r.bucket, r.entry, b), now)
                    self._rests[(r.key, b)] = max(self._rests.get((r.key, b), 0.0), now + rest)
                    self._forget_copy(conv, domain, r.entry, r.key)
            elif k == MODEL_BUSY:
                with self._lk:
                    self._strike(r.entry, now)
            elif k == IDENTICAL_LOCK:
                with self._lk:
                    lk = self._locks.setdefault((domain, conv), {"refused": None, "last": now, "sends": []})
                    lk["refused"] = now if lk["refused"] is None else max(lk["refused"], now)
                    lk["last"] = max(lk["last"], now)
            elif k == DEAD_CONNECTION:
                self.dropped(r.key, now, pool_size)
                with self._lk:
                    # STATE 73: the first dead request moves the key; a second one on the same model within
                    # DEAD_TWICE_S also counts as the model's busy sign (as a 503), so the walk moves on and the model
                    # is asked again on PROBE_S. Without it a main model that stays silent (Google's 90 s silences of
                    # 2026-12-01) was asked again every rest for an hour while the list could answer.
                    last = self._dead.get(r.entry)
                    self._dead[r.entry] = now
                    if last is not None and now - last <= DEAD_TWICE_S:
                        self._strike(r.entry, now)
            elif k == CACHE_REFUSED:
                with self._lk:
                    self._nocache.add(r.entry)
            elif k == TOO_BIG:
                if r.tokens:
                    with self._lk:
                        old = self._window.get(r.entry)
                        self._window[r.entry] = int(r.tokens) if old is None else min(old, int(r.tokens))
            elif k == MODEL_MISSING:
                with self._lk:
                    self._missing[r.entry] = now + MISSING_S
            elif k in (CREDENTIAL, BILLING):
                with self._lk:
                    self._forget_copy(conv, domain, r.entry, r.key)   # refused at the door: not a copy either
            with self._lk:
                self._prune_locks(now)
        except Exception as exc:  # noqa: BLE001
            _internal(exc)

    def dropped(self, key: str, now: float, pool_size: Optional[int] = None) -> None:
        """A dead connection rests its key (less in a small pool), whatever it says of the model."""
        small = pool_size is not None and int(pool_size) < SMALL_POOL
        rest = DROP_REST_SMALL_POOL_S if small else DROP_REST_S
        with self._lk:
            self._rests[(key, "*")] = max(self._rests.get((key, "*"), 0.0), now + rest)

    def signed_since(self, entry: str, at: float) -> bool:
        """Whether a busy sign or a dead request of the model was noted at ``at`` or later (the fan's copies of one
        request are one sign of it: ``note_refusal``)."""
        m = self._models.get(entry)
        return bool(m is not None and m[1] >= 1 and m[2] >= at) or self._dead.get(entry, float("-inf")) >= at

    def _heed(self, r: Refusal, bucket: str, own: bool, now: float) -> None:
        """What a quota refusal says beside "no" (1.9.1.5; the lock is held): that its key is free, or this model on it,
        how many requests a day the model gets and when that day ends. One that calls the key paid, or states a day
        without calling it free, ends its mark. A free key's refusal that names another model is of the day the two share:
        the number is that one's (``_shares``)."""
        limit = int(r.limit or 0)
        if r.free == "*" or (r.free == "model" and own):
            self._free[(r.key, "*" if r.free == "*" else bucket)] = self._to_wall(now)
        elif r.free == "paid" or (limit > 0 and not r.free):
            self._end_free(r.key, bucket, now)
        if not own and r.free and limit > 0:
            named = _split_entry(bucket)[0] + _split_entry(str(r.bucket).strip())[1]
            if self._shares.get(named) != bucket:
                self._shares[bucket] = bucket = named
                own = True
        if own and limit > 0:
            at, back = self._to_wall(now), float(r.retry_after_s or 0.0)
            ends = at + back if r.kind == DAY_SPENT and back >= DAY_STATED_S else self._day_ends(bucket)
            self._day_limits[bucket] = [limit, at, ends]

    def _outgrown(self, key: str, bucket: str, sends: Sequence[Sequence[float]], now: float) -> None:
        """A key that served FREE_OUTGROWN_X times its stated free day with no refusal is on another plan: free no more
        until its provider says so again (the lock is held)."""
        told = self._day_limits.get(bucket)
        if told and _window_count(sends, now) > FREE_OUTGROWN_X * told[0]:
            self._end_free(key, bucket, now)

    def _end_free(self, key: str, bucket: str, now: float) -> None:
        """The key's free marks end. The end is kept (below zero), so a saved older mark cannot bring one back."""
        for scope in ("*", bucket):
            if self._free.get((key, scope), 0.0) > 0.0:
                self._free[(key, scope)] = -self._to_wall(now)

    def answered(self, entry: str, key: str, conv: str, domain: str, first_word_s: Optional[float] = None,
                 at: Optional[float] = None, bucket: Optional[str] = None, sent_at: Optional[float] = None,
                 still_slow_by: Optional[str] = None) -> None:
        """An answer: the model is ok again, the key's day on that bucket is evidently not spent (the first answer after
        a rest starts the new day's count at this request), and a slow window of the entry ends (it won a call: R1a).
        A request ``sent_at`` before the day refusal it would clear proves nothing about the day after it: two requests
        of one call on one key and model (S1 on one key, decisions/0006), the later one refused, the earlier one
        answering; the rest stays.

        1.9.1.3: ``still_slow_by`` (``note_win``): the main won its first reply after a slow window but was still slow
        against that entry; its window starts again one step longer instead of ending."""
        try:
            b = bucket or self.bucket_of(entry)
            now = self._now(at)
            with self._lk:
                self._end(self._models, entry, now)
                if not still_slow_by:
                    self._end(self._slow, entry, now, slow=True)
                self._empty.pop((entry, conv), None)          # K1: it answered in this conversation
                row = self._q.get((key, b))
                if row is not None and (row[1] or row[2]) and (sent_at is None or self._to_wall(sent_at) >= row[3]):
                    # 1.9.1.5: before the end its provider stated, this is a request over the day, not a new day's first
                    over = row[2] > self._to_wall(now) and b in self._day_limits
                    row[0] = [[now, int(self._day_limits[b][0]) if over else 1]]
                    self._again.pop((key, b), None)
                    row[1] = 0.0
                    row[2] = 0.0
                    row[3] = self._to_wall(now)
            if still_slow_by:
                self.slow(entry, str(still_slow_by), at=now)
        except Exception as exc:  # noqa: BLE001
            _internal(exc)

    def empty(self, entry: str, conv: str, at: Optional[float] = None) -> None:
        """K1 (1.9.1.1, owner point 117): ``entry`` answered empty in ``conv``: it waits behind every other usable
        model there for ``EMPTY_HOLD_S``, doubled each time it repeats (at most ``EMPTY_HOLD_MAX_S``); an answer of it
        in that conversation ends the hold. Once per call (``next_action`` notes it)."""
        try:
            now = self._now(at)
            with self._lk:
                row = self._empty.get((entry, conv))
                n = 1.0 if row is None else row[1] + 1.0
                hold = min(EMPTY_HOLD_MAX_S, EMPTY_HOLD_S * 2.0 ** (n - 1.0))
                self._empty[(entry, conv)] = [now + hold, n]
                for k, v in list(self._empty.items()):
                    if v[0] + EMPTY_HOLD_MAX_S < now:
                        del self._empty[k]                  # long over: forget, so the table stays small
        except Exception as exc:  # noqa: BLE001
            _internal(exc)

    def empty_until(self, entry: str, conv: str, now: Optional[float] = None) -> float:
        row = self._empty.get((entry, conv))
        return row[0] if row is not None else 0.0

    def serving(self, entry: str) -> None:
        """R6: a probe that lost the race was heard to its first working chunk (text, a tool call or reasoning): its
        model serves again, so its busy state ends and the next reply ranks it in its place (1.8.4.2 S1e's "ok"). A
        slow window stays: a lost race is no proof of speed."""
        try:
            with self._lk:
                self._end(self._models, entry, float(self.clock()))
        except Exception as exc:  # noqa: BLE001
            _internal(exc)

    def beat_probe(self, entry: str, sent_at: float, f_w: float, by: str, at: Optional[float] = None) -> None:
        """1.9.1.3: ``entry``'s probe, sent at ``sent_at``, was still silent when ``by`` won the call ``f_w`` seconds
        after its own send. ``heard_back`` compares the probe's first working chunk with it."""
        try:
            now = self._now(at)
            with self._lk:
                for e, row in list(self._back.items()):
                    if now - float(row[3]) > BACK_KEPT_S:
                        del self._back[e]
                self._back[entry] = [float(sent_at), max(0.0, float(f_w)), str(by), now]
        except Exception as exc:  # noqa: BLE001
            _internal(exc)

    def heard_back(self, entry: str, first_at: float) -> Optional[str]:
        """1.9.1.3: ``entry``'s probe was heard to its first working chunk at ``first_at``. When it took at least
        SPEED_RATIO times the winner's first word, the main is slow (``slow``, R1a): the winner leads the next replies
        while the window runs, the main second. Returns the winner then; else ``None`` (the main leads again)."""
        try:
            with self._lk:
                row = self._back.pop(entry, None)
            if row is None or float(first_at) - float(row[3]) > BACK_KEPT_S:
                return None
            if float(first_at) - float(row[0]) >= SPEED_RATIO * float(row[1]):
                self.slow(entry, str(row[2]), at=float(first_at))
                return str(row[2])
            return None
        except Exception as exc:  # noqa: BLE001
            _internal(exc)
            return None

    def _strike(self, entry: str, now: float) -> None:
        """One more busy sign of ``entry`` (the lock is held): a busy state starts, or counts one more. An end later
        than this sign stands (the model answered after it)."""
        m = self._models.get(entry)
        if m is None or m[1] < 1:
            if m is None or m[2] <= now:
                self._models[entry] = [now, 1.0, now]
        else:
            m[1] += 1.0
            m[2] = max(m[2], now)

    @staticmethod
    def _end(table: Dict[str, List[Any]], entry: str, now: float, slow: bool = False) -> None:
        """A busy state (``_models``) or slow window (``_slow``, ``slow`` True) of ``entry`` ends now (the lock is
        held). The end is kept as a row with n 0, timed no earlier than the state it ends: what a save writes and a load
        compares (``_keep_later``), so a saved busy row can never bring an ended state back."""
        row = table.get(entry)
        at = max(now, float(row[2])) if row is not None else now
        table[entry] = [at, 0, at, ""] if slow else [at, 0.0, at]

    def slow(self, entry: str, by: str, at: Optional[float] = None) -> None:
        """R1a: the main ``entry`` was beaten clearly by ``by``. Its window starts again, one step longer each time
        (n + 1) until the main wins a call."""
        try:
            now = self._now(at)
            with self._lk:
                row = self._slow.get(entry)
                if row is None or int(row[1]) < 1:
                    if row is None or float(row[2]) <= now:     # a win later than this beat ended it already
                        self._slow[entry] = [now, 1, now, str(by)]
                else:
                    row[1] = int(row[1]) + 1
                    row[2] = max(float(row[2]), now)
                    row[3] = str(by)
        except Exception as exc:  # noqa: BLE001
            _internal(exc)

    def slow_over(self, entry: str, at: Optional[float] = None) -> None:
        """The slow window of ``entry`` ends, kept as an end (``_end``); one that has none gets no row."""
        now = self._now(at)
        with self._lk:
            if entry in self._slow:
                self._end(self._slow, entry, now, slow=True)

    def slow_state(self, entry: str, now: Optional[float] = None) -> Optional[Tuple[bool, str, float]]:
        """``(in_window, by, until)`` of a main judged slow, ``until = last + SLOW_S[n - 1]`` (the last step after
        that); ``None`` when it is not slow (never was, or won since)."""
        try:
            now = self._now(now)
            row = self._slow.get(entry)
            if row is None or int(row[1]) < 1:
                return None
            until = float(row[2]) + SLOW_S[min(max(int(row[1]), 1) - 1, len(SLOW_S) - 1)]
            return (now < until, str(row[3]), until)
        except Exception as exc:  # noqa: BLE001
            _internal(exc)
            return None

    def _forget_copy(self, conv: str, domain: str, entry: str, key: str) -> None:
        """A request refused at the quota check never reached the lock check: it was not a copy."""
        lk = self._locks.get((domain, conv))
        if not lk:
            return
        for i in range(len(lk["sends"]) - 1, -1, -1):
            if lk["sends"][i][1] == entry and lk["sends"][i][2] == key:
                del lk["sends"][i]
                return

    def _prune_locks(self, now: float) -> None:
        for key, lk in list(self._locks.items()):
            last = max(lk["last"], lk["refused"] if lk["refused"] is not None else lk["last"])
            if now - last >= LOCK_MEMORY_S:
                del self._locks[key]

    # -- reads ---------------------------------------------------------------------------------------------------
    def count(self, key: str, bucket: str) -> int:
        """Requests sent on the key and bucket in the last ``COUNT_WINDOW_S`` (KAME's own send times, never a
        provider's day), since its last daily refusal or its first answer after a rest."""
        row = self._q.get((key, bucket))
        return _window_count(list(row[0]), float(self.clock())) if row is not None else 0

    def spent_until(self, key: str, bucket: str) -> float:
        """When the re-test of a key and bucket told "daily" is due (monotonic); 0.0 when it is not resting."""
        row = self._q.get((key, bucket))
        if row is None or not row[1] or row[1] <= float(self.clock()):
            return 0.0
        return float(row[1])

    def stated_until(self, key: str, bucket: str) -> float:
        """The return time the last daily refusal of the key and bucket stated (wall epoch), for the live line and the
        panel only; 0.0 when none was stated, or after an answer. Never a rest."""
        row = self._q.get((key, bucket))
        if row is None or not row[2] or row[2] <= float(self.wall()):
            return 0.0
        return float(row[2])

    def spent(self, key: str, bucket: str) -> bool:
        try:
            return self.spent_until(key, bucket) > 0.0
        except Exception as exc:  # noqa: BLE001
            _internal(exc)
            return False

    def rest_until(self, key: str, bucket: str) -> float:
        return max(self._rests.get((key, bucket), 0.0), self._rests.get((key, "*"), 0.0))

    def is_free(self, key: str, bucket: str) -> bool:
        """Whether the key's own provider called it (or this model on it) free in the last FREE_MARK_S."""
        now = float(self.wall())
        said = (self._free.get((key, scope), 0.0) for scope in ("*", bucket))
        return any(t > 0.0 and now - t < FREE_MARK_S for t in said)

    def learned_limit(self, bucket: str) -> Optional[int]:
        """The requests a day of the bucket: the number its last refusal stated (1.9.1.5), else the median of what KAME
        had sent before its daily refusals. Two apps on the same keys each count their own sends: his ledger had learned
        4, 1 and 5 for a model that gets 20."""
        if bucket in self._day_limits:
            return int(self._day_limits[bucket][0])
        limits = sorted(self._limits.get(bucket) or [])
        return limits[len(limits) // 2] if limits else None

    def _day_ends(self, bucket: str) -> float:
        """When the bucket's day ends, as its provider last stated it (wall; 0.0: it never did)."""
        told = self._day_limits.get(bucket) or ()
        return float(told[2]) if len(told) > 2 else 0.0

    def day_ahead(self, bucket: str) -> float:
        """The share of the bucket's day still to come, counted from the end its provider itself stated; 1.0 when it never
        did. It paces the requests beside a reply and nothing else: no key rests or is skipped by it (REJECTED R1)."""
        ends = self._day_ends(bucket)
        return (((ends - float(self.wall())) % COUNT_WINDOW_S) / COUNT_WINDOW_S if ends else 1.0) or 1.0

    def again_at(self, key: str, bucket: str) -> float:
        """When a free key whose day was called over may be asked again (monotonic, SPENT_AGAIN_S): its refusals in a row
        are this process's own; one read back from disk is the first."""
        n, at = self._again.get((key, bucket)) or (1, self._to_mono(float(self._q[(key, bucket)][3])))
        return at + min(SPENT_AGAIN_MAX_S, SPENT_AGAIN_S * 2.0 ** (min(n, 20) - 1))

    def day_of(self, bucket: str) -> str:
        """The bucket whose day this one spends (``_shares``): itself, unless its provider named another."""
        return self._shares.get(bucket, bucket)

    def spare(self, bucket: str, keys: Sequence[str]) -> Optional[float]:
        """The share of the bucket's learned day left over ``keys``; ``None`` while no daily 429 taught a limit. 1.9.1.5:
        what was sent since that day began, when its provider stated the end of one (by the last 24 h a morning still
        paid for the evening before), by every model that spends it (``day_of``), and nothing is left on a key whose stated
        return is still ahead."""
        try:
            bucket = self.day_of(bucket)
            one = [bucket] + [b for b, day in self._shares.items() if day == bucket]
            limit = self.learned_limit(bucket)
            if not limit or not keys:
                return None
            now, left = float(self.clock()), 0
            window_s = COUNT_WINDOW_S * (1.0 - self.day_ahead(bucket)) or COUNT_WINDOW_S
            for k in keys:
                if not any(self.spent(k, b) or self.stated_until(k, b) for b in one):
                    rows = [self._q[(k, b)] for b in one if (k, b) in self._q]
                    left += max(0, limit - sum(_window_count(list(row[0]), now, window_s) for row in rows))
            return left / float(limit * len(keys))
        except Exception as exc:  # noqa: BLE001
            _internal(exc)
            return None

    def model_state(self, entry: str, schedule: Optional[Sequence[float]] = None) -> Dict[str, Any]:
        m = self._models.get(entry)
        if m is None or m[1] < 1:
            return {"state": "ok", "since": None, "n": 0, "last": None, "probe_due": None}
        sched = tuple(schedule or PROBE_S)
        step = sched[min(int(m[1]) - 1, len(sched) - 1)]
        return {"state": "busy", "since": m[0], "n": int(m[1]), "last": m[2], "probe_due": m[2] + step}

    def missing_until(self, entry: str) -> float:
        return float(self._missing.get(entry, 0.0))

    def no_cache(self, entry: str) -> bool:
        return entry in self._nocache

    def window_le(self, entry: str) -> Optional[int]:
        return self._window.get(entry)

    def lock_until(self, domain: str, conv: str, now: Optional[float] = None) -> float:
        now = self._now(now)
        lk = self._locks.get((domain, conv))
        if not lk or lk["refused"] is None:
            return 0.0
        until = lk["refused"] + LOCK_HOLD_S
        return until if until > now else 0.0

    def lock_seen(self, domain: str, conv: str, now: Optional[float] = None) -> bool:
        """S1: the conversation had an identical refusal on ``domain`` within LOCK_MEMORY_S. A copy sent then may
        renew the lock (refused share 12-85%), so a stalled call's leg does not go there."""
        now = self._now(now)
        lk = self._locks.get((domain, conv))
        return bool(lk and lk["refused"] is not None and now - lk["refused"] < LOCK_MEMORY_S)

    def copy_gap_until(self, domain: str, conv: str, now: Optional[float] = None, entry: Optional[str] = None,
                       since: float = 0.0) -> float:
        """When the next copy of the conversation may leave for the domain (0.0: now): MIN_COPY_GAP_S after the last
        copy sent at or after ``since`` (the call's start) on ``entry`` (decisions/0003: another model, or a new call,
        leaves at once; ``None``: every model, every call). A leg also needs room under its own call's copies
        (``CallState.copies_until``, L5)."""
        now = self._now(now)
        lk = self._locks.get((domain, conv))
        if not lk:
            return 0.0
        times = [s[0] for s in lk["sends"] if now - s[0] < COPY_WINDOW_S and s[0] >= since
                 and (entry is None or s[1] == entry)]
        if not times:
            return 0.0
        until = max(times) + MIN_COPY_GAP_S
        return until if until > now else 0.0

    def leg_budget_ok(self, lead_entry: str) -> bool:
        """L6: legs stay under LEG_SHARE of the entry's last LEG_SHARE_CALLS lead calls (this one included), and one
        leg is always allowed when none is in the window."""
        dq = self._legs.get(lead_entry)
        used = sum(dq) if dq else 0
        calls = len(dq) if dq else 1
        return used < max(1.0, LEG_SHARE * calls)

    # -- Clear pool ----------------------------------------------------------------------------------------------
    def clear_pool(self) -> None:
        """KAME's own memory only: key rests, busy states, probe backoffs and slow windows. Never the lock ledger or
        the daily refusals' re-test rests, which follow the provider's own refusals. Busy states and slow windows end
        as an answer ends them (``_end``), and ``_cleared`` tells a save that the file's older rests are gone too."""
        with self._lk:
            now = float(self.clock())
            self._rests.clear()
            for entry in list(self._models):
                self._end(self._models, entry, now)
            self._dead.clear()
            for entry in list(self._slow):
                self._end(self._slow, entry, now, slow=True)
            self._cleared = float(self.wall())

    # -- persistence ---------------------------------------------------------------------------------------------
    def to_json(self) -> Dict[str, Any]:
        try:
            now = float(self.clock())
            with self._lk:
                self._prune_locks(now)
                return {
                    "schema": SCHEMA,
                    "saved_at": float(self.wall()),
                    # when Clear pool last ran here (wall; 0.0: never): a save drops the rests of a file saved before
                    "cleared": float(self._cleared),
                    # [key, bucket, since, count, re-test due (wall, 0.0 none)]: ``since`` is when the count last
                    # restarted, a fixed-width string, so a store that merges two profiles' rows keeps the later one;
                    # the count is the window's at the save, for reading: a load counts the "sends" table (B0.7)
                    "quota": [[k, b, _since_text(row[3]), _window_count(row[0], now),
                               self._to_wall(row[1]) if row[1] else 0.0] for (k, b), row in self._q.items()],
                    "stated": [[k, b, float(row[2])] for (k, b), row in self._q.items() if row[2]],
                    # [key, bucket, [[first send (wall), n], ...]]: the window's entries, at most SENDS_KEPT
                    "sends": [[k, b, [[round(self._to_wall(t), 3), int(n)] for t, n in row[0]
                                      if now - t < COUNT_WINDOW_S]]
                              for (k, b), row in self._q.items() if _window_count(row[0], now)],
                    "limits": {b: list(v) for b, v in self._limits.items()},
                    "models": [[e, self._to_wall(m[0]), int(m[1]), self._to_wall(m[2])]
                               for e, m in self._models.items()],
                    "locks": [[d, c, None if lk["refused"] is None else self._to_wall(lk["refused"]),
                               self._to_wall(lk["last"]), [[self._to_wall(t), e, k] for t, e, k in lk["sends"]]]
                              for (d, c), lk in self._locks.items()],
                    "rests": [[k, b, self._to_wall(u)] for (k, b), u in self._rests.items() if u > now],
                    "missing": [[e, self._to_wall(u)] for e, u in self._missing.items() if u > now],
                    "no_cache": sorted(self._nocache),
                    "window_le": dict(self._window),
                    "legs": {e: list(dq) for e, dq in self._legs.items()},
                    "slow": [[e, self._to_wall(s[0]), int(s[1]), self._to_wall(s[2]), s[3]]
                             for e, s in self._slow.items()],
                    **self._said(),
                }
        except Exception as exc:  # noqa: BLE001
            _internal(exc)
            return {"schema": SCHEMA}

    def _said(self) -> Dict[str, Any]:
        """What the providers said of their keys, for a save (wall times): the free marks (below zero: ended) and the
        stated days. ``later_said`` merges two of these."""
        return {"shares": dict(self._shares),
                "free": [[k, b, round(t, 3)] for (k, b), t in self._free.items()],
                "day_limits": {b: [int(v[0]), round(float(v[1]), 3), round(self._day_ends(b), 3)]
                               for b, v in self._day_limits.items()}}

    def _load_said(self, data: Dict[str, Any]) -> None:
        with self._lk:
            marks, limits = later_said(self._said(), data)
            self._free.update({(k, b): t for k, b, t in marks})
            self._day_limits.update(limits)
            shares = data.get("shares")
            for b, day in shares.items() if isinstance(shares, dict) else []:
                self._shares.setdefault(str(b), str(day))

    def join(self, merge: Callable[[Dict[str, Any]], Dict[str, Any]]) -> Dict[str, Any]:
        """Load ``merge(what is known here)`` and return it, as one step: what the walk learned between the picture and the
        load was undone (1.9.0.7 to 1.9.1.5: a refusal of the day, forgotten, was asked again). ``merge`` reads no file."""
        with self._lk:
            merged = merge(self.to_json())
            self.from_json(merged)
            return merged

    def from_json(self, data: Any) -> "Ledger":
        """Load a ``to_json`` dict. A file of another schema, or a malformed row, is skipped: never an error."""
        if not isinstance(data, dict) or data.get("schema") != SCHEMA:
            return self
        self._load_said(data)

        def rows(name):
            value = data.get(name)
            return value if isinstance(value, (list, dict)) else []

        with self._lk:
            # A B0-era row ([key, bucket, "YYYY-MM-DD", count, until]: a day where ``since`` is) and a learned
            # "buckets" alias are skipped: no alias and no day comes back from an old file (B0.6). A row's count is
            # not read: the count comes from the "sends" table (B0.7), so a B0.6 row (no send times, a count that
            # could never age out) brings back its rest and no count.
            for row in rows("quota") if isinstance(rows("quota"), list) else []:
                try:
                    k, b, since, n, due = row
                    if isinstance(n, bool) or not isinstance(n, (int, float)):
                        continue
                    self._q[(str(k), str(b))] = [[], self._to_mono(float(due)) if due else 0.0, 0.0, float(since)]
                except Exception:  # noqa: BLE001
                    continue
            for row in rows("stated") if isinstance(rows("stated"), list) else []:
                try:
                    k, b, when = row
                    self._q.setdefault((str(k), str(b)), [[], 0.0, 0.0, 0.0])[2] = float(when)
                except Exception:  # noqa: BLE001
                    continue
            now = float(self.clock())
            for row in rows("sends") if isinstance(rows("sends"), list) else []:
                try:
                    k, b, entries = row
                    q = self._q.setdefault((str(k), str(b)), [[], 0.0, 0.0, 0.0])
                    # sends before the row's restart (another profile's daily refusal, Hermes' store) do not count
                    kept = sorted([self._to_mono(float(t)), int(n)] for t, n in entries
                                  if float(t) >= float(q[3]) - 0.01 and int(n) > 0)
                    q[0] = [s for s in kept if now - s[0] < COUNT_WINDOW_S][-max(1, int(SENDS_KEPT)):]
                except Exception:  # noqa: BLE001
                    continue
            limits = rows("limits")
            for b, v in (limits.items() if isinstance(limits, dict) else []):
                try:
                    self._limits[str(b)] = [int(x) for x in v][-LIMITS_KEPT:]
                except Exception:  # noqa: BLE001
                    continue
            for row in rows("models") if isinstance(rows("models"), list) else []:
                try:
                    e, since, n, last = row
                    _keep_later(self._models, str(e),
                                [self._to_mono(float(since)), float(max(0, int(n))), self._to_mono(float(last))])
                except Exception:  # noqa: BLE001
                    continue
            for row in rows("locks") if isinstance(rows("locks"), list) else []:
                try:
                    d, c, refused, last, sends = row
                    self._locks[(str(d), str(c))] = {
                        "refused": None if refused is None else self._to_mono(float(refused)),
                        "last": self._to_mono(float(last)),
                        "sends": [(self._to_mono(float(t)), str(e), str(k)) for t, e, k in sends]}
                except Exception:  # noqa: BLE001
                    continue
            for row in rows("rests") if isinstance(rows("rests"), list) else []:
                try:
                    k, b, until = row
                    self._rests[(str(k), str(b))] = self._to_mono(float(until))
                except Exception:  # noqa: BLE001
                    continue
            for row in rows("missing") if isinstance(rows("missing"), list) else []:
                try:
                    e, until = row
                    self._missing[str(e)] = self._to_mono(float(until))
                except Exception:  # noqa: BLE001
                    continue
            for e in rows("no_cache") if isinstance(rows("no_cache"), list) else []:
                if isinstance(e, str):
                    self._nocache.add(e)
            windows = rows("window_le")
            for e, n in (windows.items() if isinstance(windows, dict) else []):
                try:
                    self._window[str(e)] = int(n)
                except Exception:  # noqa: BLE001
                    continue
            legs = rows("legs")
            for e, v in (legs.items() if isinstance(legs, dict) else []):
                try:
                    self._legs[str(e)] = deque((int(x) for x in v), maxlen=LEG_SHARE_CALLS)
                except Exception:  # noqa: BLE001
                    continue
            for row in rows("slow") if isinstance(rows("slow"), list) else []:
                try:
                    e, since, n, last, by = row
                    _keep_later(self._slow, str(e),
                                [self._to_mono(float(since)), max(0, int(n)), self._to_mono(float(last)), str(by)])
                except Exception:  # noqa: BLE001
                    continue
        return self


def later_said(*saved: Dict[str, Any]) -> Tuple[List[List[Any]], Dict[str, List[float]]]:
    """``(marks, limits)`` of several saves of what the providers said (``Ledger._said``): of each key's free mark and
    of each model's stated day the later one stands, an ended mark included. A malformed row is skipped."""
    marks: Dict[Tuple[str, str], float] = {}
    limits: Dict[str, List[float]] = {}
    for data in saved:
        rows, days = data.get("free"), data.get("day_limits")
        for row in rows if isinstance(rows, list) else []:
            try:
                k, b, t = str(row[0]), str(row[1]), float(row[2])
                marks[(k, b)] = max(t, marks.get((k, b), 0.0), key=abs)
            except Exception:  # noqa: BLE001
                continue
        for b, v in days.items() if isinstance(days, dict) else []:
            try:
                said = [int(v[0]), float(v[1]), float(v[2]) if len(v) > 2 else 0.0]
                limits[str(b)] = max(said, limits.get(str(b), [0, 0.0, 0.0]), key=lambda x: x[1])
            except Exception:  # noqa: BLE001
                continue
    return [[k, b, t] for (k, b), t in marks.items()], limits


def _keep_later(table: Dict[str, List[Any]], entry: str, row: List[Any]) -> None:
    """A loaded busy-state or slow-window row replaces the one held unless that one is later: of an end (n 0) and a
    busy row of one entry the later stands, so loading an older file (Hermes' save loads the merged file back) never
    undoes an answer, and a 503 after the end is never lost."""
    held = table.get(entry)
    if held is None or float(row[2]) >= float(held[2]):
        table[entry] = row


class KeyLimits:
    """1.9.1.6: the keys to ask last, because a limit met elsewhere may hold here too. The ORDER only: nothing rests by
    it, and a key put last is asked when no other is left. While the rests they came from run, two things put one last:

    - two other models were refused on the key (one, when the words call the limit the key's) and nothing says that the
      provider counts per model. A refusal that names the model says so, and so does an answer on such a key: the rule
      is then off for that provider (the owner's Google, where two models do run out on one key and a third answers);
    - the refusals name the account the keys belong to, and another key of that account was refused on this model.

    Half of the documented limits of a whole key say only "Too Many Requests" (research/1.9.1.6/PLAN.md, section 7)."""

    LIMITS = frozenset({"daily", "per_minute", "rate_limit"})

    def __init__(self) -> None:
        self.clear()

    def clear(self) -> None:
        self._refused: Dict[Tuple[str, str], Dict[str, Tuple[float, int]]] = {}   # (provider, key) -> model -> until, weight
        self._per_model: set = set()                                              # providers known to count per model
        self._account: Dict[Tuple[str, str], str] = {}                            # (provider, key) -> the account it named
        self._spent: Dict[Tuple[str, str, str], float] = {}                       # (provider, account, model) -> until
        self._whole: set = set()                                                  # providers that said "the whole key"

    def shared(self, provider: str) -> str:
        """For the screens only: ``provider`` when its own words said a limit is the key's and nothing said otherwise
        since, else ""."""
        return provider if provider in self._whole and provider not in self._per_model else ""

    def refused(self, provider: str, key: str, model: str, kind: str, reach: str, account: str, until: float) -> None:
        if kind not in self.LIMITS:
            return
        if account:
            self._account[(provider, key)] = account
            slot = (provider, account, model)
            self._spent[slot] = max(until, self._spent.get(slot, 0.0))
        if reach == "per_model":
            self._per_model.add(provider)
        else:
            if reach == "account":
                self._whole.add(provider)
            self._refused.setdefault((provider, key), {})[model] = (until, 2 if reach == "account" else 1)

    def answered(self, provider: str, key: str, model: str, now: float) -> None:
        if self._doubtful(provider, key, model, now):
            self._per_model.add(provider)
        self._refused.pop((provider, key), None)
        self._spent.pop((provider, self._account.get((provider, key), ""), model), None)

    def last(self, provider: str, key: str, model: str, now: float) -> bool:
        if self._spent.get((provider, self._account.get((provider, key), ""), model), 0.0) > now:
            return True
        return provider not in self._per_model and self._doubtful(provider, key, model, now)

    def _doubtful(self, provider: str, key: str, model: str, now: float) -> bool:
        held = self._refused.get((provider, key), {})
        return sum(weight for m, (until, weight) in held.items() if m != model and until > now) >= 2


# ------------------------------------------------------------------------------------------------------- the stats
class _OneRead:
    """1.9.1.1: one decision reads each model's record once. K3 and the three or four rankings of one decision asked
    the port's record (Hermes: a path and a file stat each time) up to 666 times in one storm turn, about 50 ms a
    request (tests/test_1_9_1_1_one_read_per_decision.py). The record cannot change inside one decision; nothing is
    kept between decisions. A read that raises is not kept (the caller reads it as nothing known, as before)."""

    __slots__ = ("_stats", "_seen")

    def __init__(self, stats: Any) -> None:
        self._stats = stats
        self._seen: Dict[Tuple[Any, ...], Any] = {}

    def answer_rate(self, entry: str) -> Any:
        k = ("rate", entry)
        if k not in self._seen:
            self._seen[k] = self._stats.answer_rate(entry)
        return self._seen[k]

    def first_word_q(self, entry: str, q: float) -> Any:
        k = ("words", entry, q)
        if k not in self._seen:
            self._seen[k] = self._stats.first_word_q(entry, q)
        return self._seen[k]

    def __getattr__(self, name: str) -> Any:
        return getattr(self._stats, name)


def _one_read(stats: Any) -> Any:
    return stats if stats is None or isinstance(stats, _OneRead) else _OneRead(stats)


def _rate(stats: Any, entry: str) -> Tuple[float, int]:
    """(answer rate (a+1)/(n+2), judged outcomes n). A stats object that fails reads as nothing known."""
    try:
        a, n = stats.answer_rate(entry) if stats is not None else (0, 0)
        a, n = int(a), int(n)
        return (a + 1.0) / (n + 2.0), n
    except Exception:  # noqa: BLE001
        return 0.5, 0


def _q(stats: Any, entry: str, q: float) -> Optional[float]:
    try:
        value = stats.first_word_q(entry, q) if stats is not None else None
        return None if value is None else float(value)
    except Exception:  # noqa: BLE001
        return None


def _e(stats: Any, entry: str) -> float:
    """E = median first word / answer rate (lower is better); unknown is last."""
    median = _q(stats, entry, 0.5)
    rate, _n = _rate(stats, entry)
    if median is None or rate <= 0:
        return float("inf")
    return median / rate


def _warm_sick(stats: Any, entry: str) -> bool:
    rate, n = _rate(stats, entry)
    return n >= WARM_MIN and rate < SICK_RATE


def _quick(stats: Any, entry: str) -> Optional[float]:
    """The usual first word of a quick model (QUICK_S), ``None`` for any other and for one that keeps failing lately."""
    usual = _q(stats, entry, 0.5)
    return usual if usual is not None and usual <= QUICK_S and _rate(stats, entry)[0] >= SICK_RATE else None


def trigger_s(cand: Candidate, stats: Any) -> float:
    """Seconds of silence on the leader before the next leg (L2): its LEG_Q first word and at least twice its median;
    cold, 1.9.0.6's cold trigger of its class."""
    q = _q(stats, cand.entry, LEG_Q)
    median = _q(stats, cand.entry, 0.5)
    if q is None or median is None:
        return COLD_LEG_REASONING_S if cand.reasoning else COLD_LEG_S
    return max(MIN_LEG_TRIGGER_S, q, 2.0 * median)


def late_s(cand: Candidate, stats: Any) -> float:
    """L2's late point (B0.4 C2): 1.9.0.6's cross-model leg time, so no leg leaves later than 1.9.0.6's did. Cold
    COLD_LATE_S; warm, with m the median first word, min(max(LATE_MIN_S, LATE_X x m), min(cap, max(floor, 1.5 x m)))
    of the model's class (``_home_late_s``: 3 x median, 8 s at least, within half its slow bound)."""
    median = _q(stats, cand.entry, 0.5)
    if median is None:
        return COLD_LATE_S
    r = 1 if cand.reasoning else 0
    return min(max(LATE_MIN_S, LATE_X * median), min(LATE_CAP_S[r], max(LATE_FLOOR_S[r], 1.5 * median)))


def speed_at_s(leader: Candidate, target: Candidate, stats: Any) -> Optional[float]:
    """L2's speed point (B0.4 C3, 1.9.0.4 R3): when ``target`` has a median first word (warm) and the leader has none
    or one at least SPEED_RATIO times longer, a leg joins at max(CROSS_FAST_MIN_S, the target's median); else None.
    On medians such a leg answers no later than the leader's own median."""
    mt = _q(stats, target.entry, 0.5)
    if mt is None:
        return None
    ml = _q(stats, leader.entry, 0.5)
    if ml is not None and SPEED_RATIO * mt > ml:
        return None
    return max(CROSS_FAST_MIN_S, mt)


def leg_ceiling_s(entry: str, stats: Any) -> float:
    p95 = _q(stats, entry, 0.95)
    return max(LEG_CEILING_MIN_S, 3.0 * p95 if p95 else 0.0)


def hear_s(entry: str, stats: Any) -> float:
    """R6: how long a probe that lost the race is heard for its first working chunk: PROBE_HEAR_S, or its model's p95
    first word when longer (a thinking model's usual silence is no busy sign)."""
    return max(PROBE_HEAR_S, _q(stats, entry, 0.95) or 0.0)


def overdue_legs(call_state: CallState, stats: Any, now: float) -> List[Leg]:
    """Open legs still silent past their ceiling: the port ends each as a ``dead_connection``. Nothing else ever
    cuts a silent paid leg while no leg has won (L7)."""
    try:
        return [leg for leg in call_state.legs
                if leg.first_sign_at is None and now - leg.started_at >= leg_ceiling_s(leg.entry, stats)]
    except Exception as exc:  # noqa: BLE001
        _internal(exc)
        return []


# ---------------------------------------------------------------------------------------------------------- rank
def _schedule(cands: Sequence[Candidate]) -> Tuple[float, ...]:
    return tuple(ONLY_RETRY_S) if len(cands) == 1 else tuple(PROBE_S)


def _retry_schedule(schedule: Sequence[float]) -> Tuple[float, ...]:
    """The probe schedule on the retry path (no leg open, nothing usable): capped at RETRY_CAP_S (B0.4 C6, 1.5)."""
    return tuple(min(float(s), RETRY_CAP_S) for s in schedule)


def _bucket(c: Candidate, ledger: Ledger) -> str:
    return c.bucket or ledger.bucket_of(c.entry)


def _free_keys(c: Candidate, ledger: Ledger, now: float, call: Optional[CallState],
               reuse: bool = False) -> Tuple[List[str], str]:
    """The keys this candidate may use now, and the reason when there are none. L8: never a key the call already
    uses, but with ``reuse`` (S1 when no target has a free key, ``_reuse_targets``)."""
    keys = tuple(c.keys) or ("",)
    bucket = _bucket(c, ledger)
    in_use = {leg.key for leg in call.legs} if call is not None and not reuse else set()
    bad = call.bad_keys if call is not None else set()
    free, spent, resting = [], 0, 0
    for k in keys:
        if ledger.spent(k, bucket):
            spent += 1
        elif ledger.rest_until(k, bucket) > now or refused_key(bad, c.entry, k):
            resting += 1
        elif k not in in_use:
            free.append(k)
    if free:
        return free, ""
    if spent == len(keys):
        return [], "spent"
    if resting:
        return [], "resting"
    return [], "in_use"


def _exclusion(c: Candidate, ledger: Ledger, now: float, call: Optional[CallState], conv: str,
               schedule: Sequence[float], reuse: bool = False) -> Optional[str]:
    if not c.servable:
        return "foreign"
    if ledger.missing_until(c.entry) > now:
        return "missing"
    if call is not None and c.entry in call.refused_entries():
        return "refused"
    tokens = call.tokens if call is not None else 0
    if tokens:
        known = ledger.window_le(c.entry)
        if (known and tokens >= WINDOW_SHARE * known) or (c.window and tokens >= WINDOW_SHARE * c.window):
            return "window"
    if ledger.lock_until(c.domain, conv, now) > now:
        return "lock"
    free, why = _free_keys(c, ledger, now, call, reuse)
    if not free:
        return why
    st = ledger.model_state(c.entry, schedule)
    if st["state"] == "busy":
        return R_PROBE_DUE if st["probe_due"] <= now else "busy"
    return None


def _calm_key(c: Candidate, stats: Any, i: int, main: Optional[bool] = None) -> Tuple[int, float, int]:
    """The calm order of R1-R4 as one key (lower first), ``i`` the list index: ``(0)`` the main, ``(1, E)`` warm
    healthy, ``(2, -rate)`` cold (rate (a+1)/(n+2), 0.5 never judged, so unmeasured models keep the user's order),
    ``(3, E)`` warm sick. R3, R6's probe test and the probe-due order all use it (B0.4 C5). ``main`` False places a
    main candidate by its record (a second main of the list, after the first has the lead).

    1.9.1.1 K3 (owner point 125, study C6): a model cold in the last RATE_FRESH_S whose first words are remembered (the
    last 20 of 7 days) is placed among the warm healthy ones by E with its prior rate (an unjudged model's E is twice
    its median): his 12-13, 3.6 (3 s median on 12-12) asked twice while legs went to a warm 3.8 at 20 s.

    1.9.1.5: the quick ones (QUICK_S) come first, all equal, in the list's order."""
    if c.main if main is None else main:
        return (0, 0.0, i)
    rate, n = _rate(stats, c.entry)
    if n < WARM_MIN and _q(stats, c.entry, 0.5) is None:
        return (2, -rate, i)
    if n >= WARM_MIN and rate < SICK_RATE:
        return (3, _e(stats, c.entry), i)
    return (1, _e(stats, c.entry) if _quick(stats, c.entry) is None else 0.0, i)


def _r1a(ranked: List[Tuple[Candidate, str]], main: str, ledger: Ledger, now: float) -> None:
    """R1a: a slow main yields first place, while its window runs, to the usable entry that beat it; the main is
    second and nothing else moves. When that entry is excluded, or held for an empty answer (K1), R1 holds."""
    st = ledger.slow_state(main, now)
    if st is not None and st[0]:
        j = next((j for j, (c, w) in enumerate(ranked) if j > 0 and c.entry == st[1] and w != R_EMPTY), None)
        if j is not None:
            c, _w = ranked.pop(j)
            ranked.insert(0, (c, R_FASTER))


def _rank(cands, ledger, stats, now, call=None, conv=None, schedule=None, reuse=False):
    conv = call.conv if call is not None else (conv or "")
    schedule = tuple(schedule) if schedule else _schedule(cands)
    lead, usable, due, out = [], [], [], []
    held = call.empty_entries() if call is not None else set()
    for i, c in enumerate(cands):
        why = _exclusion(c, ledger, now, call, conv, schedule, reuse)
        if why is None and (c.entry in held or ledger.empty_until(c.entry, conv) > now):
            usable.append(((4, 0.0, i), c, R_EMPTY))             # K1: behind every other usable model
            continue
        if why is None:
            if c.main and not lead:
                lead.append(c)                                   # R1
                continue
            key = _calm_key(c, stats, i, main=False)             # R2 healthy, R3 cold, R4 sick
            usable.append((key, c, (R_HEALTHY, R_COLD, R_SICK)[key[0] - 1]))
        elif why == R_PROBE_DUE:
            due.append((_calm_key(c, stats, i), c))              # among themselves, the order they would have calm
        else:
            out.append((c, why))
    ranked = [(c, R_LEAD) for c in lead]
    ranked += [(c, why) for _k, c, why in sorted(usable, key=lambda t: t[0])]
    if lead:
        _r1a(ranked, lead[0].entry, ledger, now)
    ranked += [(c, R_PROBE_DUE) for _k, c in sorted(due, key=lambda t: t[0])]
    return ranked + out


def rank(cands: Sequence[Candidate], ledger: Ledger, stats: Any, now: float, call: Optional[CallState] = None,
         conv: Optional[str] = None, schedule: Optional[Sequence[float]] = None) -> List[Tuple[Candidate, str]]:
    """Every candidate with its place (R1-R4 usable, then R6 probe-due, then R5 excluded with the reason)."""
    try:
        return _rank(list(cands), ledger, _one_read(stats), now, call=call, conv=conv, schedule=schedule)
    except Exception as exc:  # noqa: BLE001
        _internal(exc)
        return []


def next_lead(cands: Sequence[Candidate], ledger: Ledger, stats: Any, now: float) -> Optional[str]:
    """The entry the next reply would start on: the first usable place of ``rank`` (R1-R4, R1a), ``None`` when none is
    usable or nothing is known. For the panel only (1.9.1.0 defect E: the menu named a busy model whose probe was due,
    which the core only probes; tests/test_1_9_1_0_next_model.py). A later turn of models (1.9.1.8) comes after, and (1.9.1.9)
    after a model of an earlier turn whose old overload is over too: the reply asks that one first (``_before_reserve``);
    while those before it are remembered as silent, it is the one the reply starts on (``_starts_behind``)."""
    pool = _open_pool(CallState(conv="", started_at=now), cands, ledger, stats, now)[0]
    if all(c.turn > min(x.turn for x in cands) for c in pool):
        cands = pool
    ranked = sorted(rank(cands, ledger, stats, now), key=lambda row: row[0].turn)
    for c, place in ranked:
        if place in USABLE:
            return next((x.entry for x, why in ranked if x.turn < c.turn and why == R_PROBE_DUE), c.entry)
    return None


# ---------------------------------------------------------------------------------------------------- next_action
def _send(c: Candidate, keys: Sequence[str], role: str, why: str, ledger: Ledger) -> Action:
    keys = tuple(keys)
    return Action("send", entry=c.entry, key=keys[0] if keys else "", role=role, why=why, keys=keys,
                  domain=c.domain, bucket=_bucket(c, ledger))


def _ends(c: Candidate, why: str, ledger: Ledger, conv: str, now: float, schedule: Sequence[float]) -> List[float]:
    """When the exclusion of one candidate may end."""
    ends: List[float] = []
    bucket = _bucket(c, ledger)
    keys = tuple(c.keys) or ("",)
    if why == "lock":
        ends.append(ledger.lock_until(c.domain, conv, now))
    elif why in ("busy", R_PROBE_DUE):
        due = ledger.model_state(c.entry, schedule)["probe_due"]
        if due is not None:
            ends.append(due)
    elif why == "spent":
        retests = [ledger.spent_until(k, bucket) for k in keys]
        retests = [r for r in retests if r > 0]
        if retests:
            ends.append(min(retests))
    elif why == "resting":
        rests = [ledger.rest_until(k, bucket) for k in keys]
        rests = [r for r in rests if r > now]
        if rests:
            ends.append(min(rests))
    elif why == "missing":
        ends.append(ledger.missing_until(c.entry))
    return [e for e in ends if e > now]


def _blocking_of(ranked, ledger, conv, now, schedule) -> Optional[Blocking]:
    if not ranked:
        return None
    locked = [c for c, why in ranked if why == "lock"]
    if locked:
        until = min(ledger.lock_until(c.domain, conv, now) for c in locked)
        return Blocking(B_LOCK, until, False, len(locked), len(ranked), locked[0].entry)
    groups = []
    busy = [c for c, why in ranked if why == "busy"]
    if busy:
        until = min(e for c in busy for e in _ends(c, "busy", ledger, conv, now, schedule) or [now + IDLE_CHECK_S])
        groups.append((until, 0, Blocking(B_BUSY, until, False, len(busy), len(ranked), busy[0].entry)))
    spent = [c for c, why in ranked if why == "spent"]
    if spent:
        first = spent[0]
        bucket = _bucket(first, ledger)
        keys = tuple(first.keys) or ("",)
        ends = [e for c in spent for e in _ends(c, "spent", ledger, conv, now, schedule)]
        until = min(ends) if ends else now + IDLE_CHECK_S
        n = sum(1 for k in keys if ledger.spent(k, bucket))
        groups.append((until, 1, Blocking(B_DAY, until, False, n, len(keys), first.entry)))
    resting = [c for c, why in ranked if why == "resting"]
    if resting:
        ends = [e for c in resting for e in _ends(c, "resting", ledger, conv, now, schedule)]
        until = min(ends) if ends else now + IDLE_CHECK_S
        all_keys, rest_keys = set(), set()
        for c in resting:
            bucket = _bucket(c, ledger)
            for k in tuple(c.keys) or ("",):
                all_keys.add(k)
                if ledger.rest_until(k, bucket) > now:
                    rest_keys.add(k)
        groups.append((until, 2, Blocking(B_RESTS, until, True, len(rest_keys), len(all_keys), resting[0].entry)))
    if not groups:
        return None
    return sorted(groups, key=lambda g: (g[0], g[1]))[0][2]


def _first_terminal(cs: CallState) -> Optional[Refusal]:
    for r in cs.refusals:
        if r.kind == CACHE_REFUSED or r.kind in REQUEST_KINDS:
            return r
    return None


def _worth_probe(c: Candidate, lead_c: Optional[Candidate], stats: Any, index: Dict[str, int]) -> bool:
    """R6: a probe-due model joins as a probe leg only when, calm, it would rank above the current leader under the
    calm order of R1-R4 (``_calm_key``; B0.4 C5: a cold model by its rate too)."""
    if lead_c is None:
        return True
    return _calm_key(c, stats, index.get(c.entry, len(index))) < \
        _calm_key(lead_c, stats, index.get(lead_c.entry, len(index)))


def _spare_ok(c: Candidate, ledger: Ledger) -> bool:
    spare = ledger.spare(_bucket(c, ledger), tuple(c.keys) or ("",))
    return spare is None or spare >= SPARE_SHARE


def _leg_gap(c: Candidate, cs: CallState, ledger: Ledger, now: float, own: bool = True) -> float:
    """L5 for a leg: the copy gap (every copy of the conversation, all calls) and room under this call's own copies
    on the candidate's domain (B0.4 C4); ``own`` False (a stalled call's leg, S1): the copy gap only, as a lead.
    0.0: now."""
    until = ledger.copy_gap_until(c.domain, cs.conv, now, c.entry, cs.started_at)
    if own:
        until = max(until, cs.copies_until(c.domain, now))
    return until if until > now else 0.0


def _leg_to(targets, cs, ledger, stats, now, lead_c, why, charge,
            stall=False, reuse=False) -> Tuple[Optional[Action], List[float]]:
    """The best target for a new leg (L3: another lock domain first), within L5 (copies) and L6 (spare, share; a leg
    with ``charge`` False is free of the share). A stalled call's leg (``stall``, S1) is held as a lead is (L1): by
    the copy gap, never by the call's own copies (L5) or the spare (L6); it never goes to a domain whose copies of
    the conversation were refused as identical lately (``Ledger.lock_seen``: it would renew the lock). ``reuse``: on
    a key the call already uses (``_reuse_targets``)."""
    waits: List[float] = []
    open_domains = {leg.domain for leg in cs.legs}
    ordered = [c for c in targets if c.domain not in open_domains] + [c for c in targets if c.domain in open_domains]
    leader = cs.leader()
    if charge and leader is not None and not ledger.leg_budget_ok(leader.entry) \
            and not (lead_c is not None and _warm_sick(stats, lead_c.entry)):
        return None, waits
    for c in ordered:
        if not stall and not _spare_ok(c, ledger):
            continue
        if stall and ledger.lock_seen(c.domain, cs.conv, now):
            continue
        gap = _leg_gap(c, cs, ledger, now, own=not stall)
        if gap > now:
            waits.append(gap)
            continue
        free, _why = _free_keys(c, ledger, now, cs, reuse)
        if free:
            return _send(c, free, LEG, why, ledger), waits
    return None, waits


def _day_told(cs: CallState) -> set:
    """The models refused for the day in this call."""
    return {r.entry for r in cs.refusals if r.kind == DAY_SPENT}


def _busy_told(cs: CallState) -> Dict[str, set]:
    """The keys each model was refused busy on in this call: one is sporadic, two are a storm (R7)."""
    told: Dict[str, set] = {}
    for r in cs.refusals:
        if r.kind == MODEL_BUSY:
            told.setdefault(r.entry, set()).add(r.key)
    return told


def _day_walker(cs: CallState, cands: Sequence[Candidate]) -> Optional[Candidate]:
    """The model of this call's first refusal for the day (the main or a list model), when it is a candidate."""
    first = next((r.entry for r in cs.refusals if r.kind == DAY_SPENT), None)
    return next((c for c in cands if c.entry == first), None) if first is not None else None


def _day_walk(cs, pool, usable, racing, ledger, stats, now,
              lead_c) -> Tuple[Optional[Action], List[float], bool]:
    """D1 (decisions/0003): once a key of a model is refused for the day in this call (the walker: the main, or a list
    model the reply moved to), its other keys are asked one at a time BESIDE the reply, never before it: the next
    usable model not refused for the day in this call races the walk at once, and the walk goes on while the walker
    has a free key, at most DAY_WALK_KEYS of its keys per call. A spent model costs one refusal before the reply
    starts, not one per key (14 keys: about 11 s live, once an hour per model), and the first of its keys whose day is
    back still answers for the reply. When every model is spent, each other model is asked once, not walked twice.
    ``(action, waits, on)``: ``on`` while a walk is on (it owns the replacement of a refused leg). A background job
    keeps the walk alone."""
    walker = _day_walker(cs, pool)
    if walker is None or cs.seen or cs.aux:
        return None, [], False
    told_models = _day_told(cs)
    if not any(leg.entry != walker.entry for leg in cs.legs):
        others = [c for c in usable if c.entry not in told_models and c.entry not in racing]
        act, waits = _leg_to(others, cs, ledger, stats, now, lead_c, WHY_REPLACE, charge=False)
        return act, waits, True
    told = sum(1 for r in cs.refusals if r.kind == DAY_SPENT and r.entry == walker.entry)
    if walker.entry not in racing and walker in usable and told < DAY_WALK_KEYS:
        act, waits = _leg_to([walker], cs, ledger, stats, now, lead_c, WHY_REPLACE, charge=False)
        return act, waits, True
    return None, [], True


def _replace_leg(cs, pool, usable, racing, targets, main_legs, ledger, stats, now,
                 lead_c) -> Tuple[Optional[Action], List[float]]:
    """D1's walk beside a model refused for the day first (while on, it owns the replacement: L9 beside it walked
    a second spent model at the same pace), then L9: a refused leg is replaced at once (while the call has a slot)."""
    act, waits, on = _day_walk(cs, pool, usable, racing, ledger, stats, now, lead_c)
    if act is not None or on or main_legs >= cs.slots:
        return act, waits
    act, w = _leg_to(targets, cs, ledger, stats, now, lead_c, WHY_REPLACE, charge=False)
    return act, waits + w


def fan_copies(stream: bool, background: bool, legs_cap: int) -> int:
    """How many copies a call may send in all, for ``CallState.fan``: none for a background job, a call that answers
    whole, or a user who lowered KAME's extra requests (``legs_cap``: 1 one at a time, else the open requests allowed;
    under MAX_LEGS the copies would take the next model's place)."""
    return FAN_COPIES if stream and not background and legs_cap >= MAX_LEGS else 0


def _free_of(c: Candidate, ledger: Ledger, now: float, cs: CallState) -> Tuple[List[str], List[str]]:
    """The keys of ``c`` its provider called free, and those of them usable now."""
    marked = [k for k in c.keys if ledger.is_free(k, _bucket(c, ledger))]
    return marked, [k for k in _free_keys(c, ledger, now, cs)[0] if k in marked] if marked else []


def _purse(c: Candidate, marked: Sequence[str], ledger: Ledger) -> float:
    """The share of the day of ``c`` that requests beside the reply may still use: what is left of it but what the replies
    to come will ask (FAN_DAY, less as the day goes by; never more than the day less FAN_PURSE, so a small pool has its
    purse too). A day nobody told yet is a whole purse."""
    bucket = ledger.day_of(_bucket(c, ledger))
    left, day = ledger.spare(bucket, marked), (ledger.learned_limit(bucket) or 0) * len(marked)
    if left is None or not day:
        return FAN_PURSE
    return left - min(1.0 - FAN_PURSE, FAN_DAY * _to_come(bucket, ledger) / day)


def _to_come(bucket: str, ledger: Ledger) -> float:
    """The share of a busy day's replies still to come (FAN_DAY_S), counted from the end its provider stated."""
    return max(0.0, 1.0 - (1.0 - ledger.day_ahead(bucket)) * COUNT_WINDOW_S / FAN_DAY_S)


def _day_covers(pool: Sequence[Candidate], ledger: Ledger) -> bool:
    """Whether the whole list has more left than the replies of a busy day still ask (FAN_DAY), or a day nobody told: with
    fewer (few keys, few models) a request beside the reply takes one from a later reply, which then waits for good."""
    left = ask = 0.0
    for bucket, c in {ledger.day_of(_bucket(c, ledger)): c for c in pool}.items():
        share, limit = ledger.spare(bucket, c.keys), ledger.learned_limit(bucket)
        if share is None or not limit:
            return True
        left, ask = left + share * limit * len(c.keys), max(ask, FAN_DAY * _to_come(bucket, ledger))
    return left > ask


def _company(pool: Sequence[Candidate], ledger: Ledger, stats: Any) -> Tuple[int, set]:
    """1.9.1.6: how many requests may leave with the reply, before it is late (COMPANY at most), and to which models. One for
    each time over that what the list has left on its free keys covers what a busy day's replies still ask (FAN_DAY;
    ``_purse`` keeps all of those for each model alone: at noon of a day with nine tenths unused it had nothing to give);
    to the models that answer now, while they keep FAN_PURSE of their own day. What a day leaves unused is worth nothing at
    its end; a day nobody told, or a small one, has no room."""
    left, ask, room, days = 0.0, 1.0, set(), set()
    for c in pool:
        bucket = ledger.day_of(_bucket(c, ledger))
        marked = [k for k in c.keys if ledger.is_free(k, _bucket(c, ledger))]
        share, limit = ledger.spare(bucket, marked) or 0.0, ledger.learned_limit(bucket) or 0
        if bucket not in days:          # two models of one day: the day is counted once, and either may be the company
            days.add(bucket)
            left, ask = left + share * limit * len(marked), max(ask, FAN_DAY * _to_come(bucket, ledger))
        if share >= FAN_PURSE and _rate(stats, c.entry)[0] > 0.5 and ledger.model_state(c.entry)["state"] != "busy":
            room.add(c.entry)
    return min(COMPANY, int(left / ask) - 1), room


def _leaves_with(cs: CallState, pool: Sequence[Candidate], ledger: Ledger, stats: Any, late: float,
                 found: Sequence[Tuple[Candidate, List[str]]]) -> List[Tuple[float, Candidate, List[str]]]:
    """1.9.1.6: the company of a reply not late yet, when one in ten of its model's replies takes FAN_PRICE_S more than usual
    and FAN_CHEAP_S more than this request is expected to: another model first, then another key. His Agent Zero, 2026-12-23:
    8 of a step's 10 s were its request's own silence, and the first one beside it left 7 to 13 s in."""
    usual = _q(stats, min(cs.legs, key=lambda x: x.asked_at).entry, 0.5)
    if usual is None or not usual + FAN_PRICE_S <= late < float("inf"):
        return []
    number, room = _company(pool if cs.cross else [c for c, _free in found], ledger, stats)
    if len(cs.legs) > number:
        return []
    out = [x.entry for x in cs.legs]
    fit = [(c.entry in out, _e(stats, c.entry), i) for i, (c, _free) in enumerate(found)
           if c.entry in room and _e(stats, c.entry) + FAN_CHEAP_S <= late]
    return [(0.0, *found[min(fit)[2]])] if fit else []


def _not_alone(cs: CallState, pool: Sequence[Candidate], ledger: Ledger, stats: Any, now: float, late: float, waits: List[float],
               priced: Sequence[Tuple[float, int, Candidate, List[str]]]) -> List[Tuple[float, Candidate, List[str]]]:
    """1.9.1.6 (P2, failures/0051): a reply whose requests are all silent, the newest for FAN_WAIT_S times the models asked,
    gets one more model beside them, the one the race would send first, COPIES_HEAR_S after the last refusal. ``_leaves_with``
    asks the models that answer now: with every other one marked busy it had nobody, and the race priced them by the storm that
    marked them, days ago (his Agent Zero, 2026-12-24: 33 of an "oi"'s 44 s on one request; his Hermes the same day: 45 s on
    two). Being asked is how such a model shows it is quick again. As there, only beside a model late at times, or late now,
    and while the day has room."""
    asked = {x.entry for x in cs.legs}
    usual = _q(stats, cs.legs[0].entry, 0.5)
    others = [x for x in priced if x[2].entry not in asked]
    if not others or (usual is not None and usual + FAN_PRICE_S > late) or _company(pool, ledger, stats)[0] < 1:
        return []
    at = max([max(x.started_at for x in cs.legs) + FAN_WAIT_S * len(asked)] + [r.at + COPIES_HEAR_S for r in cs.refusals])
    if at > now:
        waits.append(at)
        return []
    return [(0.0, *min(others, key=lambda x: x[:2])[2:])]


def _nobody_else(cs: CallState, pool: Sequence[Candidate], ledger: Ledger, stats: Any, now: float, schedule: Sequence[float],
                 waits: List[float], short: bool = False) -> List[Tuple[float, Candidate, List[str]]]:
    """1.9.1.8 (P2, P4): every model this reply may ask has a silent request out. The race sends no copy of a busy one
    (``_storm``) and prices the others by their usual wait, which the hangs themselves had made 39 s: with one model, or a cut
    answer only its own may finish, the reply hung on that request with the other keys free (his Hermes, 2026-12-29, one model
    alone: 10 steps of 13 over 15 s so, the worst 76 s). One more leaves on another free key, FAN_WAIT_S after the newest for
    each one tried, or what its quickest first words take when longer (a model always slow is not doubled at once), up to 21 s;
    never into an identical lock (R14) nor a hold for an empty answer (K1), and while SPARE_SHARE of its day is left.
    ``short``: one model alone never has the day the race asks for (``_day_covers``: 14 free keys of 20 a day are 280, a busy
    day asks 300), so this one leaves all the same, FAN_WAIT_S later: a small pool is not doubled for a short silence."""
    out = {x.entry for x in cs.legs}
    mine = [c for c in pool if c.entry in out]
    if not mine or any(c.entry not in out and _exclusion(c, ledger, now, cs, cs.conv, schedule) in (None, "busy", R_PROBE_DUE)
                       for c in pool):
        return []
    since = min(x.started_at for x in cs.legs)
    tried = len(cs.legs) + sum(1 for r in cs.refusals if r.at > since)       # each refusal puts the next one further
    soon = min(_q(stats, mine[0].entry, 0.1) or 0.0, 3 * FAN_WAIT_S)     # a storm's own hangs had made its median 53 s, its
    # quickest quarter 38 (live, 2026-12-29): so the quickest tenth, and never more than three times FAN_WAIT_S
    at = max([x.started_at for x in cs.legs] + [r.at for r in cs.refusals]) + max(FAN_WAIT_S * (tried + short), soon)
    if at > now:
        waits.append(at)
        return []
    for c in sorted(mine, key=lambda c: sum(x.entry == c.entry for x in cs.legs)):
        free = _spare_keys(c, cs, ledger, now)
        if free:
            return [(0.0, c, free)]
    return []


def _spare_keys(c: Candidate, cs: CallState, ledger: Ledger, now: float) -> List[str]:
    """The free keys ``_nobody_else`` may ask ``c`` on; none under a hold, or with less than SPARE_SHARE of its day left."""
    if ledger.empty_until(c.entry, cs.conv) > now or ledger.lock_seen(c.domain, cs.conv, now):
        return []
    share = ledger.spare(_bucket(c, ledger), c.keys)
    return _free_of(c, ledger, now, cs)[1] if share is None or share >= SPARE_SHARE else []


def _storm(c: Candidate, cs: CallState, ledger: Ledger) -> bool:
    """A model marked busy, or refused busy in this call, with a request out already: the race sends no copy of it. In a
    storm the copies of one model on several keys are refused together and each spends a request of the day (his Agent
    Zero, 2026-12-20: helium and three copies, 3.6-flash and five); its one request is how it comes back."""
    return any(x.entry == c.entry for x in cs.legs) and (
        ledger.model_state(c.entry)["state"] == "busy" or c.entry in _busy_told(cs))


def _too_soon(c: Candidate, cs: CallState, ledger: Ledger, now: float, waits: List[float]) -> bool:
    """No copy of ``c`` now: its storm (``_storm``), or 1.9.1.6: COPIES_UNHEARD requests to it are out and have told nothing
    yet, so its next copy waits (``waits``) until the first of them is COPIES_HEAR_S old. Thirteen left in 1.1 s in his
    storm of 2026-12-21, before the first refusal could teach ``_storm`` anything, and eleven were refused. The other
    models are asked meanwhile."""
    if _storm(c, cs, ledger):
        return True
    left = sorted(x.started_at for x in cs.legs if x.entry == c.entry)
    at = left[-COPIES_UNHEARD] + COPIES_HEAR_S if len(left) >= COPIES_UNHEARD else now
    if at > now:
        waits.append(at)
    return at > now


def _race_leg(cs: CallState, pool: Sequence[Candidate], ledger: Ledger, stats: Any, now: float,
              schedule: Sequence[float], waits: List[float]) -> Optional[Action]:
    """The race (1.9.1.5): the request beside the reply that is worth most now, or ``None`` and when one will be (``waits``).

    A silent reply is expected to wait FAN_WAIT_S more and FAN_WAIT_X of its silence, at least what its own request usually
    takes, and no more than nine in ten of its model's replies took until it is later than those: a model that always
    speaks at once is not doubled for nothing. A request to ``c`` saves what its usual first word is short of that, as
    often as ``c`` answers, shared with the requests already open. It costs FAN_PRICE_S while the purse of its day is
    whole (``_purse``), four times that with half of it, FAN_CHEAP_S when the day ends with plenty. Whichever model and
    key: another model is usually the better draw (a first word is a queue at the provider, one per model), the same one
    when it alone is quick.

    1.9.1.6: while the day has room, a model that is late at times has company from the start (``_leaves_with``), and a
    reply whose requests all stay silent keeps asking one model more (``_not_alone``).

    It takes no place of the call and the next model's times do not know it (R17). A model marked busy is asked too: an
    answer is how it comes back, and it and one nobody has timed are heard after the reply (WHY_TRY). With nothing open,
    every model being busy, the same choice fills the wait for the next try (P2)."""
    short = cs.cross and not cs.seen and not _day_covers(pool, ledger)
    if sum(cs.fans.values()) >= cs.fan or (short and any(c.entry != pool[0].entry for c in pool)):
        return None                 # a route or a cut answer held to one model shows only that one: its own purse decides
    at = max([x.started_at for x in cs.legs if max(cs.tokens, cs.weight) >= FAN_BIG_TOKENS] or [float("-inf")]) + FAN_BIG_GAP_S
    if at > now:
        waits.append(at)            # big prompts leave one at a time
        return None
    offers = _nobody_else(cs, pool, ledger, stats, now, schedule, waits, True) if short \
        else _race_offers(cs, pool, ledger, stats, now, schedule, waits)
    if not offers:
        return None
    _worth, c, free = max(offers, key=lambda x: x[0])
    if any(x.entry == c.entry for x in cs.legs):
        return _send(c, free, FAN, FAN, ledger)
    heard = _q(stats, c.entry, 0.5) is None or ledger.model_state(c.entry)["state"] == "busy"
    return _send(c, free, FAN, WHY_TRY if heard else WHY_LIST, ledger)


def _race_offers(cs: CallState, pool: Sequence[Candidate], ledger: Ledger, stats: Any, now: float, schedule: Sequence[float],
                 waits: List[float]) -> List[Tuple[float, Candidate, List[str]]]:
    """The requests worth sending beside the reply now: (what each saves, its model, the keys it may use)."""
    silent, late, wait = _race_wait(cs, stats, now, waits)
    out = max(1.0, sum(_rate(stats, x.entry)[0] for x in cs.legs))
    offers: List[Tuple[float, Candidate, List[str]]] = []
    found: List[Tuple[Candidate, List[str]]] = []
    priced: List[Tuple[float, int, Candidate, List[str]]] = []
    for c in pool:
        if _too_soon(c, cs, ledger, now, waits):
            continue
        purse, free = _race_keys(c, cs, ledger, now, schedule)
        if not free:
            continue
        found.append((c, free))
        if purse <= 0.0:
            continue
        chance, needs = _race_offer(c, cs, stats, purse, out)
        priced.append((needs, len(priced), c, free))
        if needs <= wait:
            offers.append((chance * (wait - needs), c, free))
        elif cs.legs:
            waits.append(now + max(MIN_WAIT_S, _race_at(needs, late) - silent))
    if offers or not cs.legs:
        return offers
    return _leaves_with(cs, pool, ledger, stats, late, found) or _not_alone(cs, pool, ledger, stats, now, late, waits, priced) \
        or _nobody_else(cs, pool, ledger, stats, now, schedule, waits)


def _race_wait(cs: CallState, stats: Any, now: float, waits: Sequence[float]) -> Tuple[float, float, float]:
    """How long the reply is silent, when its model's own history says it is late (``inf``: it is, or has no history), and how
    long it is expected to wait still (``_race_leg``)."""
    reply = min(cs.legs, key=lambda x: x.asked_at, default=None)
    if reply is None:
        return 0.0, float("inf"), max(FAN_WAIT_S, min(waits) - now + FAN_USUAL_S if waits else 0.0)
    silent = now - reply.asked_at
    late = _q(stats, reply.entry, FAN_LATE_Q)
    if late is None or silent >= late:
        late = float("inf")
    usual = [e for e in (_e(stats, x.entry) for x in cs.legs) if e < float("inf")]
    return silent, late, min(late, max(FAN_WAIT_S + FAN_WAIT_X * silent, min(usual or [0.0])))


def _race_at(needs: float, late: float) -> float:
    """The silence at which the expected wait (``_race_wait``) reaches ``needs``."""
    at = (needs - FAN_WAIT_S) / FAN_WAIT_X
    return at if needs <= late else max(at, late)


def _race_offer(c: Candidate, cs: CallState, stats: Any, purse: float, out: float) -> Tuple[float, float]:
    """A request to ``c``: its chance to bring the answer beside those open (``out``, the sum of their answer rates), and the
    wait from which it is worth its price."""
    first = _q(stats, c.entry, 0.5)
    busy = sum(1 for r in cs.refusals if r.kind == MODEL_BUSY and r.entry == c.entry)
    chance = _rate(stats, c.entry)[0] * FAN_AGAIN_X ** busy / out
    price = max(FAN_CHEAP_S, FAN_PRICE_S * (FAN_PURSE / purse) ** 2)
    return chance, (FAN_USUAL_S if first is None else first) + price / chance


def _race_keys(c: Candidate, cs: CallState, ledger: Ledger, now: float, schedule: Sequence[float]) -> Tuple[float, List[str]]:
    """The purse of ``c`` and its free keys a request beside the reply may use now; no keys when it may not be asked: another
    model on a route that takes none beside the reply, one refused for its day on the reply's own path with no request out (D1
    walks it then; 1.9.1.6: its next key, asked and silent, has company as any other: 45 s alone in his Hermes, 2026-12-23) or
    DAY_WALK_KEYS times in this race, one the port had no key for, held for an empty answer here (K1), a conversation
    refused as identical lately, or one free key left: a key answers one request at a time, and that one is
    the next model's (L2)."""
    out = any(x.entry == c.entry for x in cs.legs)
    if not cs.cross and cs.legs and not out:
        return 0.0, []
    if (c.entry in _day_told(cs) and not out) or c.entry in cs.skipped or cs.raced_keys.get(c.entry, 0) >= DAY_WALK_KEYS \
            or ledger.empty_until(c.entry, cs.conv) > now or ledger.lock_seen(c.domain, cs.conv, now) \
            or _exclusion(c, ledger, now, cs, cs.conv, schedule) not in (None, "busy", R_PROBE_DUE):
        return 0.0, []
    marked, free = _free_of(c, ledger, now, cs)
    purse = _purse(c, marked, ledger) if free else 0.0
    return purse, free if len(free) > 1 or not cs.legs else []


def _spent_from(c: Candidate, cs: CallState, ledger: Ledger, now: float) -> Optional[float]:
    """From when this call may ask a spent key of ``c`` again; ``None``: it may not. Beside an open request, never a model
    that said busy in the call, nor one the race walked, nor into a lock seen. 1.9.1.7 (owner point 304): with nothing open
    those are no reason for silence (P2; every model of his list had said busy and day over: 19 minutes without a request,
    and a key still served). The model waits RETRY_CAP_S after its own last 503, and the lock its hold."""
    busy = [r.at for r in cs.refusals if r.kind == MODEL_BUSY and r.entry == c.entry]
    if not cs.legs:
        return max([ledger.lock_until(c.domain, cs.conv, now)] + [at + RETRY_CAP_S for at in busy])
    beside = not busy and cs.raced_keys.get(c.entry, 0) < DAY_WALK_KEYS and not ledger.lock_seen(c.domain, cs.conv, now)
    return now if beside else None


def _spent_due(c: Candidate, cs: CallState, ledger: Ledger, now: float) -> List[Tuple[float, str]]:
    """The free keys of ``c`` whose day was called over and when each may be asked again, the first due first; none while it
    has a key left, or when this call may not ask it."""
    since = _spent_from(c, cs, ledger, now)
    if since is None or any(x.entry == c.entry for x in cs.legs) or c.entry in cs.refused_entries() \
            or ledger.missing_until(c.entry) > now or not c.servable or _free_keys(c, ledger, now, cs)[0]:
        return []
    # a mark on this model alone is the port's hold of a resting key too, and the hour a day's end rests it is what this passes
    # over: only the call's own refusals of the model count
    bucket = _bucket(c, ledger)
    bad = {k for e, k in cs.bad_keys if e in ("*", paid_from(c.entry))}
    bad.update(r.key for r in cs.refusals if r.one_model and r.entry == c.entry)
    return sorted((max(since, ledger.again_at(k, bucket), ledger.rest_until(k, bucket)), k) for k in c.keys
                  if k not in bad and ledger.spent(k, bucket) and ledger.is_free(k, bucket))


def _spent_again(cs: CallState, pool: Sequence[Candidate], ledger: Ledger, stats: Any, now: float,
                 waits: List[float]) -> Optional[Action]:
    """A free key whose day was called over, asked again (SPENT_AGAIN_S): the day does not close at once, and a refusal costs
    0.4 s and no quota. Of a model with no key left, the longest at rest first, one key at a time (REJECTED R15). Beside a
    silent reply: the models expected to speak before its own, none refused busy in this call. With nothing open: the
    main first; the times of the keys not due yet are appended to ``waits``, so a list spent for the day is not an hour
    of silence (P2)."""
    first = min(cs.legs, key=lambda x: x.asked_at) if cs.legs else None
    if any(x.why == WHY_AGAIN for x in cs.legs):
        return None
    for c in sorted(pool, key=lambda c: (first is None and not c.main, _e(stats, c.entry))):
        if first is not None and _e(stats, c.entry) >= _e(stats, first.entry):
            return None
        due = _spent_due(c, cs, ledger, now)
        if due and due[0][0] <= now:
            return _send(c, [due[0][1]], FAN if cs.legs else RETRY, WHY_AGAIN, ledger)
        if due and first is None:
            waits.append(due[0][0])
    return None


def _same_model_leg(cs, leader, lead_c, by_entry, main_legs, ledger, stats,
                    now) -> Tuple[Optional[Action], List[float]]:
    """L3's exception: the same model on another key once the leader is silent past its own p95 (the hanging 503);
    a cold leader (no p95) gets one backup at its cold trigger, as 1.9.0.6 (decisions/0004: else one model with no
    list waited for the dead-connection ceiling). The caller checked that no other model is usable."""
    p95 = _q(stats, leader.entry, 0.95)
    if p95 is None and main_legs < 2:
        p95 = trigger_s(lead_c, stats)
    if p95 is None:
        return None, []
    when = leader.started_at + p95
    if now < when:
        return None, [when]
    c = by_entry[leader.entry]
    if not (_spare_ok(c, ledger) and (ledger.leg_budget_ok(leader.entry) or _warm_sick(stats, leader.entry))):
        return None, []
    gap = _leg_gap(c, cs, ledger, now)
    free, _why = _free_keys(c, ledger, now, cs)
    if gap <= now and free:
        return _send(c, free, LEG, WHY_SAME_MODEL, ledger), []
    return None, [gap] if gap > now else []


def _stall_at(cs: CallState, by_entry: Dict[str, Candidate], stats: Any, x: float = STALL_LATE_X) -> Optional[float]:
    """S1 (1.9.0.7 live A/B #2): when a streaming call is stalled, every open leg silent past ``x`` (STALL_LATE_X;
    REUSE_STALL_X on a reused key) times its own model's late point (L2's ``late_s``). Its requests hang (the A/B:
    3.8 and 3.7 said nothing for 120 s while 3.6 answered in 1 s), so the next leg is the reply's path, not insurance.
    ``None``: the call does not stream (its silence is its whole answer being written), a leg showed a sign (L2: no new
    leg then), or the call already sent its MAX_STALL_LEGS.

    1.9.0.9 (owner point 102): a leg on a WARM model whose late point is longer than the lead's is held to the lead's
    late point (his 08:52 reply: 3.6's ~25 s late point kept 3.5 back until +76 s). A cold leg keeps its own (S1's
    calibration, decisions/0005). 1.9.1.5: a copy (the fan) sent later than its request moves no stall point."""
    if not cs.stream or not cs.legs or cs.stalls >= MAX_STALL_LEGS \
            or any(leg.first_sign_at is not None for leg in cs.legs):
        return None
    legs = cs.own_legs() or cs.legs
    lead = next((leg for leg in legs if leg.role == LEAD), legs[0])
    lead_late = late_s(by_entry.get(lead.entry) or Candidate(lead.entry, lead.domain), stats)
    at = 0.0
    for leg in legs:
        own = late_s(by_entry.get(leg.entry) or Candidate(leg.entry, leg.domain), stats)
        if own > lead_late and _q(stats, leg.entry, 0.5) is not None:
            own = lead_late
        at = max(at, leg.started_at + x * own)
    return at


def _probe_leg(cs, due, pool, racing, lead_c, ledger, stats, now, schedule, waits) -> Optional[Action]:
    """R6: a busy model that would lead is asked beside the reply once its probe is due; until then its due time is
    one of ``waits`` (appended here). Never held by the spare (L6): a probe is one request on a key not resting, and
    it is how the main comes back (1.9.1.0 defect B: learned limits of 4 against Google's 20 read 0.0 spare and kept
    his main off for 11 h after one 503; tests/test_1_9_1_0_main_comes_back.py)."""
    index = {c.entry: i for i, c in reversed(list(enumerate(pool)))}
    for c in due:
        if c.entry in racing or not _worth_probe(c, lead_c, stats, index):
            continue
        gap = _leg_gap(c, cs, ledger, now)
        if gap > now:
            waits.append(gap)
            continue
        free, _why = _free_keys(c, ledger, now, cs)
        if free:
            return _send(c, free, PROBE, PROBE, ledger)
    for c in pool:
        if c.entry not in racing and _worth_probe(c, lead_c, stats, index):
            due_at = ledger.model_state(c.entry, schedule)["probe_due"]
            if due_at is not None and due_at > now:
                waits.append(due_at)
    return None


def _second_key(cs, ranked, racing, lead_c, pool, ledger, stats, now, waits) -> Optional[Action]:
    """R7 (decisions/0008): a model refused busy in this call, its first busy sign since it last answered (busy count
    1), that would lead is asked once more in this call, on a key not refused in it, beside the next model's leg: a
    probe, heard to the end, held by the copy gap only, as a stall leg is (S1), never by the call's own copies (L5): a
    503 slower than FAST_REFUSAL_S stays one of them, and in his Agent Zero (2026-12-06) it held the second key 60 s
    while the busy list was asked one by one, 41 s to the first word that the key gave in 7 s. On the live A/B of
    2026-12-06 1.9.0.4 asked that key and it answered in 2-7 s, three times of three, while the build that moved to the
    next models alone waited 40-157 s. Never as the reply's only request: alone it hung there (the calibrated replay:
    p90 +7 s over 48 seeds), and on his storm days the next key after a first 503 answered within 10 s 5 times in 161
    (1.9.0.6, turns_db). A second 503 is a storm sign, the one a copy of the request got (the fan) too: no third
    request before its probe. A gap not yet passed is one of ``waits`` (appended here)."""
    told = _busy_told(cs)
    index = {c.entry: i for i, c in reversed(list(enumerate(pool)))}
    for c, why in ranked:
        if why not in ("busy", R_PROBE_DUE) or len(told.get(c.entry, ())) != 1 or c.entry in racing \
                or c.entry in cs.second_keys or ledger.model_state(c.entry)["n"] != 1 \
                or not _worth_probe(c, lead_c, stats, index):
            continue
        gap = _leg_gap(c, cs, ledger, now, own=False)
        if gap > now:
            waits.append(gap)
            continue
        free = [k for k in _free_keys(c, ledger, now, cs)[0] if k not in told[c.entry]]
        if free:
            return _send(c, free, PROBE, WHY_SECOND_KEY, ledger)
    return None


def _best_back(cs, ranked, racing, ledger, stats, now, waits) -> Optional[Action]:
    """1.9.1.6: every open request is to a model that mostly refuses, and one that mostly answers was refused busy: it is asked
    again RETRY_CAP_S after its last refusal, as with nothing open, not on PROBE_S. One silent request to a poor model was
    enough to leave his main out for 60 s, and it answered in 10 (his Hermes, 2026-12-23 09:59; ten of 393 steps, 20 to 76 s).
    Asked soon after a refusal, a model that mostly answers refuses again about 3 times in 10, one that mostly refuses 75 to
    97 in a hundred (research/1.9.1.6/storm_rate_2026_12_23.py), and each refusal lowers its rate, so this ends by itself.
    Only on keys called free: elsewhere an answer beside the reply's own is money, and PROBE_S stays the clock."""
    if not cs.fan or not cs.cross or any(_rate(stats, x.entry)[0] > 0.5 for x in cs.legs):
        return None
    for c, why in ranked:
        if why not in ("busy", R_PROBE_DUE) or c.entry in racing or _rate(stats, c.entry)[0] <= 0.5:
            continue
        free = [k for k in _free_keys(c, ledger, now, cs)[0] if ledger.is_free(k, _bucket(c, ledger))]
        at = max((ledger.model_state(c.entry)["last"] or now) + RETRY_CAP_S, _leg_gap(c, cs, ledger, now, own=False))
        if free and at > now:
            waits.append(at)
        elif free:
            return _send(c, free, PROBE, PROBE, ledger)
    return None


def _due_wakes(cs, pool, racing, ledger, now, schedule) -> List[float]:
    """S1 with no stall target yet: the probe-due times of the models not racing, so a call whose every request is
    silent wakes when one of them becomes its next stall target (``_stall_targets``), not at the legs' ceiling. Empty
    while the call cannot stall (no stream, a sign, or its MAX_STALL_LEGS sent)."""
    if not cs.stream or cs.stalls >= MAX_STALL_LEGS or any(leg.first_sign_at is not None for leg in cs.legs):
        return []
    dues = [ledger.model_state(c.entry, schedule)["probe_due"] for c in pool if c.entry not in racing]
    return [d for d in dues if d is not None and d > now]


def _leg_targets(ranked, racing: set, lead_c: Candidate, pool: Sequence[Candidate], ledger: Ledger, stats: Any,
                 schedule: Sequence[float]) -> List[Candidate]:
    """Where a new leg may go (L2, L9, S1): the usable models not racing, in their calm order. Beside a leader whose
    model is not marked busy, a model whose probe is due and that R6 leaves (calm, it would not lead) takes its calm
    place among them, asking it being its probe (M4). Without it a list model marked in a storm stayed busy for as long
    as the main answered, and a silent main waited for the 600 s ceiling (the owner's list after a storm: 617 s,
    against 13.5 s with no mark left; point 33, "never chose the other models of his list"). On the retry path (the
    leader itself marked busy) a due model waits for S1 (``_stall_targets``), as before."""
    usable = [(c, why) for c, why in ranked if why in USABLE and c.entry not in racing]
    if ledger.model_state(lead_c.entry, schedule)["state"] == "busy":
        return [c for c, _why in usable]
    index = {c.entry: i for i, c in reversed(list(enumerate(pool)))}
    due = [c for c, why in ranked if why == R_PROBE_DUE and c.entry not in racing
           and not _worth_probe(c, lead_c, stats, index)]
    if not due:
        return [c for c, _why in usable]

    def place(c: Candidate, why: str) -> Tuple[int, float, int]:
        if why in (R_LEAD, R_FASTER):
            return (-1, 0.0, 0)                          # a main or a faster entry not racing keeps its first place
        return _calm_key(c, stats, index.get(c.entry, len(index)), main=False)

    merged = [(place(c, why), c) for c, why in usable] + [(place(c, R_PROBE_DUE), c) for c in due]
    return [c for _k, c in sorted(merged, key=lambda t: t[0])]


def _stall_targets(targets: List[Candidate], due: List[Candidate], racing: set) -> List[Candidate]:
    """S1 asks as a lead is asked (L1): the next target (``_leg_targets``); when there is none (no model usable, or
    every usable one already races) the next model whose probe is due, asking it being its probe (M4, M5). Without it
    a call whose every model read busy waited for its one silent request (the owner's "oi" of 2026-12-05: 215 s on
    hydrogen, four models never asked), and one whose every usable model raced, each silent, asked nothing more
    (decisions/0008)."""
    return targets or [c for c in due if c.entry not in racing]


def _reuse_targets(cs, pool, racing, lead_c, ledger, stats, now, schedule) -> List[Candidate]:
    """S1 when no model has a free key (one key, or every key the call may use already carries one of its legs): the
    stall leg may use a key the call already uses, to the next model as S1 asks it, else to the leader's own model.
    Without it a one-key user's silent request waited for the dead-connection ceiling, where 1.9.0.6 asked again
    (decisions/0006). L8 still holds every other leg: on one key every leg spends the same day (B0.4 N4). A due model
    is a target here only when no model is usable: beside a racing usable one it cost answers (decisions/0008)."""
    ranked = _rank(pool, ledger, stats, now, call=cs, schedule=schedule, reuse=True)
    usable = [c for c, why in ranked if why in USABLE]
    targets = _leg_targets(ranked, racing, lead_c, pool, ledger, stats, schedule)
    if not targets and not usable:
        targets = _stall_targets(targets, [c for c, why in ranked if why == R_PROBE_DUE], racing)
    return targets or [c for c in usable if c.entry == lead_c.entry]


def _stall_plan(cs, pool, targets, usable, due, racing, lead_c, by_entry, ledger, stats, now,
                schedule) -> Tuple[List[Candidate], bool, Optional[float]]:
    """S1's targets, whether they reuse a key the call already uses, and the stall point (None: no stall leg). A key is
    reused only when no model is usable: a racing model with a free key gets L3's same-model leg instead. On a reused
    key the stall point is the late point itself (REUSE_STALL_X, decisions/0007), for the call's first stall leg only
    (MAX_REUSE_STALLS, decisions/0008)."""
    stall_to, reuse = _stall_targets(targets, due, racing), False
    if not stall_to and not usable and cs.stream and cs.stalls < MAX_REUSE_STALLS:
        stall_to = _reuse_targets(cs, pool, racing, lead_c, ledger, stats, now, schedule)
        reuse = bool(stall_to)
    x = REUSE_STALL_X if reuse else STALL_LATE_X
    return stall_to, reuse, (_stall_at(cs, by_entry, stats, x) if stall_to else None)


def _l2_leg(cs, targets, ranked, by_entry, leader, lead_c, main_legs, ledger, stats, now,
            stall, stall_to, reuse=False) -> Tuple[Optional[Action], List[float]]:
    """L2: a leg when every open leg is silent past the leg time, the earliest of the leader's tail trigger, its late
    point (never later than 1.9.0.6's cross-model leg) and the speed point of a clearly faster first target (B0.4 C2,
    C3); the k-th leg at k times it. A speed leg is free of the share (L6, ruling 13). When L5, L6 or L8 would hold
    the leg of a stalled call (S1), it leaves as a lead would (WHY_STALL), to ``stall_to`` (``_stall_plan``; on a key
    the call already uses with ``reuse``). L3: the same model on another key only when no other model is usable
    (decisions/0004)."""
    leg_s, why, charge = min(trigger_s(lead_c, stats), late_s(lead_c, stats)), WHY_TRIGGER, True
    speed = speed_at_s(lead_c, targets[0], stats) if targets else None
    if speed is not None and speed < leg_s:
        leg_s, why, charge = speed, WHY_SPEED, False
    at = leader.asked_at + max(1, main_legs) * leg_s
    if now < at:
        return None, [at]
    act, waits = None, []
    if len(cs.own_legs()) < MAX_LEGS:
        act, waits = _leg_to(targets, cs, ledger, stats, now, lead_c, why, charge=charge)
    if act is None and stall:
        act, waits = _leg_to(stall_to, cs, ledger, stats, now, lead_c, WHY_STALL, charge=False, stall=True,
                             reuse=reuse)
    if act is not None:
        return act, waits
    reasons = {c.entry: r for c, r in ranked}
    if not targets and leader.entry in by_entry and reasons.get(leader.entry) in USABLE:
        act, w = _same_model_leg(cs, leader, lead_c, by_entry, main_legs, ledger, stats, now)
        return act, waits + w
    return None, waits


def _beside(cs, pool, ranked, usable, due, racing, targets, leader, lead_c, by_entry, stall, stall_to, reuse, ledger,
            stats, now, schedule, waits) -> Optional[Action]:
    """What leaves beside open requests that are all silent, in this order: the replacement of a refused one (D1, L9),
    a faster model's spent key (``_spent_again``), the race (``_race_leg``), a busy model's second key (R7), a busy
    main's probe (R6), the next model's leg (L2, L3, S1). Times still ahead are appended to ``waits``.
    MAX_LEGS counts the requests that hold a place of the call, not those of the race."""
    own = cs.own_legs()
    main_legs = sum(1 for leg in own if leg.role != PROBE)
    room = len(own) < MAX_LEGS
    act = None
    if room:
        act, w = _replace_leg(cs, pool, usable, racing, targets, main_legs, ledger, stats, now, lead_c)
        waits += w
    if act is None and cs.fan:
        others = pool if cs.cross else [lead_c]
        act = _spent_again(cs, others, ledger, stats, now, waits) \
            or _race_leg(cs, pool, ledger, stats, now, schedule, waits)
    if act is None and room:
        act = _second_key(cs, ranked, racing, lead_c, pool, ledger, stats, now, waits) \
            or _best_back(cs, ranked, racing, ledger, stats, now, waits)
    if act is not None or not (room or stall):
        return act
    if not stall:       # S1: a stalled call asks its next usable model before a busy one's probe
        act = _probe_leg(cs, due, pool, racing, lead_c, ledger, stats, now, schedule, waits)
    if act is None:
        act, w = _l2_leg(cs, targets, ranked, by_entry, leader, lead_c, main_legs, ledger, stats, now, stall,
                         stall_to, reuse)
        waits += w
    return act


def _rank_of_call(cs, pool, ledger, stats, now, schedule) -> List[Tuple[Candidate, str]]:
    """1.9.1.6: ``_rank``, where a size alone never ends a reply. The size is KAME's own estimate: it keeps a prompt from a
    model known too small while another may take it. With every model closed by it and none that refused this request,
    the reply ended with nothing asked and an error no host knows; now they are asked, and the provider's own "too long"
    is what makes the host shorten the conversation."""
    ranked = _rank(pool, ledger, stats, now, call=cs, schedule=schedule)
    whys = {why for _c, why in ranked}
    if cs.tokens and "window" in whys and whys <= set(TERMINAL) and _first_terminal(cs) is None:
        cs.tokens = 0
        ranked = _rank(pool, ledger, stats, now, call=cs, schedule=schedule)
    return ranked


def _next_action(cs: CallState, cands: Sequence[Candidate], ledger: Ledger, stats: Any, now: float) -> Action:
    if cs.stopped:
        return Action("raise", why=USER_STOP)
    deadline = cs.started_at + cs.max_wait_s if cs.max_wait_s is not None else None
    if deadline is not None and now >= deadline:
        return Action("raise", why="max_wait")
    cands = list(cands)
    schedule = _schedule(cands)
    pool = [c for c in cands if c.entry == cs.seen_entry] if cs.seen and cs.seen_entry else cands
    if not pool:
        return Action("raise", why="no_candidates")
    by_entry = {c.entry: c for c in pool}

    # cache_refused: once more on the same key without the cache (the port strips it: ledger.no_cache)
    for r in cs.refusals:
        if r.kind == CACHE_REFUSED and r.entry not in cs.cache_retried and r.entry in by_entry \
                and len(cs.own_legs()) < MAX_LEGS and r.key not in {leg.key for leg in cs.legs}:
            return _send(by_entry[r.entry], (r.key,), RETRY, WHY_CACHE, ledger)

    ranked = _rank_of_call(cs, pool, ledger, stats, now, schedule)
    usable = [c for c, why in ranked if why in USABLE]
    due = [c for c, why in ranked if why == R_PROBE_DUE]
    if not cs.legs and not usable and not due:
        # the retry path: nothing else can answer, so every busy model is due at most RETRY_CAP_S after its 503
        schedule = _retry_schedule(schedule)
        ranked = _rank(pool, ledger, stats, now, call=cs, schedule=schedule)
        due = [c for c, why in ranked if why == R_PROBE_DUE]
        if not due and cs.seen and ledger.model_state(cs.seen_entry or "")["n"] == 1:
            # only its own model may go on with a cut answer (I4), and it was serving a moment ago: once more at once,
            # not after RETRY_CAP_S with half an answer on the screen. A second busy sign is a storm (R7)
            due = [c for c, why in ranked if why == "busy"]

    if not cs.legs:
        if not usable and not due:
            if ranked and all(why in TERMINAL for _c, why in ranked):
                first = _first_terminal(cs)
                return Action("raise", entry=first.entry if first else None,
                              why=first.kind if first else MODEL_MISSING)
            ends = [e for c, why in ranked for e in _ends(c, why, ledger, cs.conv, now, schedule)]
            if not cs.aux:
                act = _spent_again(cs, pool, ledger, stats, now, ends) \
                    or _race_leg(cs, pool, ledger, stats, now, schedule, ends)
                if act is not None:
                    return act
            if deadline is not None:
                ends.append(deadline)
            until = min(ends) if ends else now + IDLE_CHECK_S
            block = _blocking_of(ranked, ledger, cs.conv, now, schedule)
            return Action("wait", until=max(until, now + MIN_WAIT_S), why=block.kind if block else "blocked")
        role, choices = (LEAD, usable) if usable else (RETRY, due)
        gaps = []
        for c in choices:
            gap = ledger.copy_gap_until(c.domain, cs.conv, now, c.entry, cs.started_at)
            if gap <= now:
                free, _why = _free_keys(c, ledger, now, cs)
                return _send(c, free, role, role, ledger)
            gaps.append(gap)
        return Action("wait", until=max(min(gaps), now + MIN_WAIT_S), why="copy_gap")

    # legs are open
    leader = cs.leader() or cs.legs[0]
    lead_c = by_entry.get(leader.entry) or Candidate(leader.entry, leader.domain)
    racing = {leg.entry for leg in cs.legs}
    waits: List[float] = [leg.started_at + leg_ceiling_s(leg.entry, stats) for leg in cs.legs
                          if leg.first_sign_at is None]
    if deadline is not None:
        waits.append(deadline)
    targets = _leg_targets(ranked, racing, lead_c, pool, ledger, stats, schedule)
    # S1 asks a busy model as the retry path does: due RETRY_CAP_S after its 503, never at its long probe step (his
    # Hermes, 2026-12-06 17:43: 213 s with nothing sent while every request was silent; decisions/0008 section 8)
    stall_sched = _retry_schedule(schedule)
    stall_due = [c for c, why in _rank(pool, ledger, stats, now, call=cs, schedule=stall_sched) if why == R_PROBE_DUE]
    stall_to, reuse, stall_at = _stall_plan(cs, pool, targets, usable, stall_due, racing, lead_c, by_entry, ledger,
                                            stats, now, schedule)
    stall = stall_at is not None and now >= stall_at
    if stall_at is not None and not stall:
        waits.append(stall_at)
    elif stall_at is None:
        waits += _due_wakes(cs, pool, racing, ledger, now, stall_sched)
    if all(leg.first_sign_at is None for leg in cs.legs):
        act = _beside(cs, pool, ranked, usable, due, racing, targets, leader, lead_c, by_entry, stall, stall_to, reuse,
                      ledger, stats, now, schedule, waits)
        if act is not None:
            return act
    future = [w for w in waits if w > now]
    until = min(future) if future else now + IDLE_CHECK_S
    return Action("wait", until=max(until, now + MIN_WAIT_S), why="legs")


RESERVE_S = 5.0                 # a reply silent this long opens the next turn of models (the user's Reserve)


def _patient_alone(cs: CallState, cands: Sequence[Candidate]) -> bool:
    """Whether every open request of the reply is to a ``patient`` model (an account, a model on the user's machine): it
    keeps its turn, however slow, and nothing is asked beside it. Beside another model's request it is one of the race."""
    patient = {c.entry for c in cands if c.patient}
    return bool(cs.legs) and all(leg.entry in patient for leg in cs.legs)


def _open_pool(cs: CallState, cands: Sequence[Candidate], ledger: Ledger, stats: Any, now: float
               ) -> Tuple[List[Candidate], Optional[float]]:
    """The models this reply may ask now, and when the next turn of them opens by time (``None``: not by time).

    A turn opens when no model before it can be asked, or after RESERVE_S with nothing heard; never by time over a
    ``patient`` model. A cut answer (``cs.seen``) already has its model: the pool is whole. With one turn only (no mark,
    no patient main) nothing is filtered: the same pool, the same decisions as before 1.9.1.8."""
    turns = sorted({c.turn for c in cands})
    if len(turns) < 2 or cs.seen:
        return list(cands), None
    if cs.turn_at is None:
        cs.turn, cs.turn_at = turns[0], cs.started_at
    while True:
        front = [c for c in cands if c.turn <= cs.turn]
        later = [t for t in turns if t > cs.turn]
        alone = _starts_behind(cs, cands, cs.turn, ledger, stats, now)
        if alone:
            return alone, None
        if not later or _patient_alone(cs, cands) or any(leg.first_sign_at is not None for leg in cs.legs):
            return front, None
        at = _opens_at(cs, cs.turn_at, front, ledger, stats, now)
        if now < at and not _starts_behind(cs, cands, later[0], ledger, stats, now) \
                and (cs.legs or any(why in ASKABLE for _c, why in _rank(front, ledger, stats, now, call=cs))):
            return front, at
        cs.turn, cs.turn_at = later[0], now


#: 1.9.1.9: a model whose overload mark is old is asked again before a later turn opens: a mark is no trouble of now
ASKABLE = USABLE + (R_PROBE_DUE,)
RESERVE_ASK_S = 2.5             # a silent reply asks one other model of its turn here,
RESERVE_REST_S = 4.2            # and the rest of them from here on, only if both stay silent (all at 2.5 s cost three times
RESERVE_GAP_S = 0.15            # the requests on a calm day), this far apart, so all were asked before RESERVE_S
RESERVE_STORM_S = 1.0           # when every one of them is marked overloaded: all at once from here on
RESERVE_TROUBLE_S = 1.5         # half of them refuse now: the rest is asked at once, the later turn may open from here on (``_opens_at``)
SILENT_MARK = "silent:"         # their rows among the slow windows (``Ledger.slow``: 30 s, longer each time, saved with them)
SILENT_ONCE = SILENT_MARK + "once"      # the row of one reply that may be such a silence (``_silent_again``)


def _silent_lately(front: Sequence[Candidate], ledger: Ledger, now: float) -> bool:
    """1.9.1.9: whether every model of ``front`` gave no word for RESERVE_S in a reply of a moment ago (``_note_silence``).
    Side by side with 1.9.1.7 on his keys in a storm (2026-12-30), 15 steps of 32 gave them their 5 s right after a step
    that had: 6.8 s of wait a step against 3.6. A model new in the list has no row: it has its 5 s."""
    states = [ledger.slow_state(SILENT_MARK + c.entry, now) for c in front if not c.patient]
    return bool(states) and all(st is not None and st[0] for st in states)


def _starts_behind(cs: CallState, cands: Sequence[Candidate], turn: int, ledger: Ledger, stats: Any, now: float
                   ) -> List[Candidate]:
    """1.9.1.9 (the owner, 2026-12-30): the models of ``turn`` when the reply starts on them with nothing waited, else none:
    those before it were silent a moment ago (``_silent_lately``), none was asked in this reply, no patient one can be, and
    one of ``turn`` can. On his keys the Reserve answered 19 of 21 such steps, after 2 s that bought nothing. One of those
    before is asked beside it (``_one_behind``) and heard after it lost (``note_heard``): that is how they lead again."""
    front, tried = [c for c in cands if c.turn < turn], {r.entry for r in cs.refusals}
    if cs.legs or not _silent_lately(front, ledger, now) or any(c.entry in tried and not c.patient for c in front):
        return []
    mine = [c for c in cands if c.turn == turn]
    place = {c.entry: why for c, why in _rank(front + mine, ledger, stats, now, call=cs)}
    can = any(place.get(c.entry) in USABLE for c in mine)
    return mine if can and not any(c.patient and place.get(c.entry) in ASKABLE for c in front) else []


def _one_behind(cs: CallState, front: Sequence[Candidate], asked: Set[str], ledger: Ledger, now: float) -> Set[str]:
    """The models before the turn the reply started on (``_starts_behind``), until one of them was asked beside it."""
    behind = [c for c in front if c.turn < cs.turn and not c.patient]
    names = {c.entry for c in behind}
    return names if _silent_lately(behind, ledger, now) and not asked & names and sum(cs.fans.values()) < cs.fan else set()


def _silent_again(ledger: Ledger, mute: int, entry: str, now: float) -> bool:
    """Of a long list most are asked too late to be silent for long when the later turn answers: ``mute`` of two is an overload
    from the second such reply on, with no good answer in time between them (simulated: when one was enough, 12 % of a calm
    day's replies began on the Reserve, against 7 %; with none, a wholly silent storm cost its 5 s at every reply)."""
    once = ledger.slow_state(SILENT_ONCE, now)
    if mute < 2 or (once is not None and now - once[2] <= SLOW_S[-1]):
        return mute >= 2
    ledger.slow(SILENT_ONCE, entry, now)
    return False


def _in_time(cands: Sequence[Candidate], ledger: Ledger, entry: str, now: float) -> None:
    """``entry`` began a reply inside RESERVE_S: it is silent no more, and one of the turns before the last ends the doubt."""
    ledger.slow_over(SILENT_MARK + entry, now)
    if any(c.entry == entry and c.turn < max(x.turn for x in cands) for c in cands):
        ledger.slow_over(SILENT_ONCE, now)


def _note_silence(cs: CallState, cands: Sequence[Candidate], ledger: Ledger, entry: str, now: float) -> None:
    """At a reply's first word (``note_win``), when its models have turns: past RESERVE_S with a later turn open, and most of
    the models before that turn refusing or silent for RESERVE_ASK_S (one late reply of a calm day is no storm), or
    ``_silent_again``, they all get their row; one that began the reply sooner loses its own. Only a reply that gave them their RESERVE_S makes the next
    window longer, and a window long over starts again at the first: an old silence is no trouble of now."""
    if cs.turn_at is None:
        return
    if now - cs.started_at < RESERVE_S:
        return _in_time(cands, ledger, entry, now)
    front = [c for c in cands if c.turn < cs.turn and not c.patient]
    mute = {x.entry for x in cs.legs if x.entry != entry and now - x.started_at >= RESERVE_ASK_S}
    if not _most_in_trouble(cs, front, ledger, now, mute) and not _silent_again(ledger, len(mute & {c.entry for c in front}), entry, now):
        return
    for name in [SILENT_MARK + c.entry for c in front]:
        was = ledger.slow_state(name, now)
        if was is not None and now - was[2] > SLOW_S[-1]:
            ledger.slow_over(name, now)
        if was is None or not was[0]:
            ledger.slow(name, entry, now)


def _most_in_trouble(cs: CallState, front: Sequence[Candidate], ledger: Ledger, now: float, mute: Optional[Set[str]] = None
                     ) -> bool:
    """Whether half the models of ``front`` or more refused in this reply, or so lately that their next try is still ahead
    (or are of ``mute``)."""
    refused = {r.entry for r in cs.refusals} | (mute or set())
    states = [(c.entry, ledger.model_state(c.entry)) for c in front]
    bad = sum(e in refused or (st["state"] == "busy" and (st["probe_due"] or 0.0) > now) for e, st in states)
    return 0 < len(front) <= bad * 2


def _opens_at(cs: CallState, since: float, front: Sequence[Candidate], ledger: Ledger, stats: Any, now: float) -> float:
    """When the later turn opens by time: RESERVE_S after these began (``since``). Sooner when most of ``front`` is in trouble
    and none of it is left to ask, but not before every open request had the time its model usually takes (live in his
    Agent Zero, 2026-12-29 20:27: at 1.5 s flat the Reserve beat two good models in 7 steps of 7)."""
    most = since + RESERVE_S
    if not cs.legs or not _most_in_trouble(cs, front, ledger, now) or _left(cs, front, ledger, stats, now, now)[0]:
        return most
    usual = max(leg.asked_at + (_q(stats, leg.entry, 0.5) or 0.0) for leg in cs.legs)
    return min(most, max(since + RESERVE_TROUBLE_S, usual))


def _not_asked(cs: CallState, front: Sequence[Candidate], ledger: Ledger, now: float, opens: Optional[float]) -> Set[str]:
    """The models this reply has yet to ask: those of the open turns while a later turn waits (``opens``), else those of the
    turn that just opened, until one of them was asked; then ``_one_behind``."""
    if not cs.legs or not cs.fan or cs.seen or cs.turn_at is None:
        return set()
    asked = {leg.entry for leg in cs.legs} | {r.entry for r in cs.refusals} | set(cs.fans) | set(cs.skipped)
    if opens is not None:
        return {c.entry for c in front} - asked if sum(cs.fans.values()) < cs.fan else set()
    mine = {c.entry for c in front if c.turn == cs.turn}
    if any(x.first_sign_at is not None for x in cs.legs) or all(c.turn == cs.turn for c in front):
        return set()
    return _one_behind(cs, front, asked, ledger, now) if asked & mine else mine


def _reserve_at(cs: CallState, left: int, healthy: bool, stats: Any, opens: Optional[float], trouble: bool) -> float:
    """When the next of the ``left`` models of ``_not_asked`` is asked (``trouble``: ``_most_in_trouble``, so at once)."""
    since = cs.turn_at if cs.turn_at is not None else cs.started_at
    lead = min(cs.legs, key=lambda x: x.asked_at)
    beside = len(set(cs.fans) - {lead.entry})
    at = since + RESERVE_STORM_S
    if trouble:
        at = since
    elif opens is None:             # a model still within the time it usually takes is in no trouble, when that time ends within
        #                             RESERVE_S more: waiting longer buys nothing (live 2026-12-30 17:41, 10 s for a 20 s model)
        usual = lead.asked_at + (_q(stats, lead.entry, 0.5) or 0.0)
        at = usual if usual <= since + RESERVE_S else since
    elif healthy and not beside:
        at = since + RESERVE_ASK_S
    elif healthy:
        at = since + RESERVE_REST_S + min(RESERVE_GAP_S, (RESERVE_S - RESERVE_REST_S) / (beside + left)) * (beside - 1)
    if max(cs.tokens, cs.weight) >= FAN_BIG_TOKENS:         # big prompts leave one at a time (``_race_leg``)
        at = max(at, max(leg.started_at for leg in cs.legs) + FAN_BIG_GAP_S)
    return at


def _beside_keys(c: Candidate, cs: CallState, ledger: Ledger, now: float, opens: Optional[float]) -> List[str]:
    """The keys to ask ``c`` on: a free one, else one this reply uses on another model (a user with one to three keys). None
    with little of its day left, but for the turn that opened."""
    share = ledger.spare(_bucket(c, ledger), c.keys)
    if opens is not None and share is not None and share < SPARE_SHARE:
        return []
    return _free_keys(c, ledger, now, cs)[0] or _free_keys(c, ledger, now, cs, True)[0]


def _left(cs: CallState, front: Sequence[Candidate], ledger: Ledger, stats: Any, now: float, opens: Optional[float]
          ) -> Tuple[List[Tuple[Candidate, List[str]]], bool]:
    """The models of ``_not_asked`` that can be asked now, best first, each with its keys, and whether any of ``front`` is
    free of trouble."""
    asks = _not_asked(cs, front, ledger, now, opens)
    ranked = _rank(list(front), ledger, stats, now, call=cs) if asks else []
    left = [(c, _beside_keys(c, cs, ledger, now, opens)) for c, why in ranked if why in ASKABLE + ("in_use",) and c.entry in asks]
    return [(c, free) for c, free in left if free], any(why in USABLE for _c, why in ranked)


def _reserve_again(cs: CallState, front: Sequence[Candidate], ledger: Ledger, stats: Any, now: float, opens: Optional[float]
                   ) -> Tuple[Optional[Action], Optional[float]]:
    """1.9.1.9: a later turn opened over silent requests, and its own only request is silent too: one more of it, on another
    key, RESERVE_ASK_S after it, or the time it usually takes (RESERVE_S at most). The race prices it beside every request
    out, the silent ones before it too, and sent none for 5 to 10 s (8 steps of 32 in his storm of 2026-12-30). At once when
    that one was refused as overloaded: ``_second_key`` is for the models that lead, and the reply waited for the silent ones."""
    c, key, since = _asked_once(cs, front) if opens is None and sum(cs.fans.values()) < cs.fan else (None, "", None)
    if c is None:
        return None, None
    at = now if since is None else since + min(RESERVE_S, max(RESERVE_ASK_S, _q(stats, c.entry, 0.5) or 0.0))
    if max(cs.tokens, cs.weight) >= FAN_BIG_TOKENS:
        at = max(at, max(leg.started_at for leg in cs.legs) + FAN_BIG_GAP_S)
    free = [] if _storm(c, cs, ledger) else [k for k in _beside_keys(c, cs, ledger, now, now) if k != key]
    if not free:
        return None, None
    return (None, at) if now < at else (_send(c, free, FAN, FAN, ledger), None)


def _asked_once(cs: CallState, front: Sequence[Candidate]) -> Tuple[Optional[Candidate], str, Optional[float]]:
    """The model of the turn that opened with one request in this silent reply, beside those of the turns before: it, that
    request's key, and when it left (``None``: it was refused as overloaded)."""
    mine = {c.entry: c for c in front if c.turn == cs.turn}
    legs = [x for x in cs.legs if x.entry in mine]
    told = [r for r in cs.refusals if r.entry in mine and r.kind == MODEL_BUSY]
    if cs.seen or len(legs) + len(told) != 1 or len(cs.legs) == len(legs) or any(x.first_sign_at is not None for x in cs.legs):
        return None, "", None
    return (mine[legs[0].entry], legs[0].key, legs[0].started_at) if legs else (mine[told[0].entry], told[0].key, None)


def _before_reserve(cs: CallState, front: Sequence[Candidate], ledger: Ledger, stats: Any, now: float, opens: Optional[float]
                    ) -> Tuple[Optional[Action], Optional[float]]:
    """1.9.1.9 (the owner's rule, 2026-12-29): before a later turn opens by time (``opens``), every model of the open turns is
    asked in this reply, beside its silent request; once one opened, a model of it is asked, however many are out. Beside a
    reply that started on it, one model of the turns before is asked at once, to be heard (``WHY_TRY``) after it lost.
    The request to send now, or when the next one is due (``None``: none is left)."""
    left, healthy = _left(cs, front, ledger, stats, now, opens)
    if not left:
        return _reserve_again(cs, front, ledger, stats, now, opens)
    before = [c for c in front if opens is not None or c.turn < cs.turn]
    lately = opens is None and _silent_lately(before, ledger, now)
    at = _reserve_at(cs, len(left), healthy, stats, opens, lately or _most_in_trouble(cs, before, ledger, now))
    if now < at:
        return None, at
    c, free = left[0]
    new = (lately and c.turn < cs.turn) or _q(stats, c.entry, 0.5) is None or ledger.model_state(c.entry)["state"] == "busy"
    return _send(c, free, FAN, WHY_TRY if new else WHY_LIST, ledger), None


#: why a model of the list did not begin a reply that a later one began, in words the agent and a person can read
PASSED = {R_LEAD: "slower", R_FASTER: "slower", R_HEALTHY: "slower", R_COLD: "slower", R_SICK: "answers little",
          R_EMPTY: "answered empty here", R_PROBE_DUE: "overloaded", "busy": "overloaded", "spent": "day's quota used",
          "resting": "keys resting", "in_use": "keys in use", "window": "prompt too big for it", "lock": "provider's hold",
          "missing": "not found at the provider", "foreign": "not usable here"}


def _passed_over(cs: CallState, cands: Sequence[Candidate], act: Action, ledger: Ledger, stats: Any, now: float) -> str:
    """1.9.1.8, for the record only: the models of the list before the one that begins the reply, and why each did not.
    Decides nothing; the agent is asked "why did that model answer?" and nothing kept the answer."""
    at = next((i for i, c in enumerate(cands) if c.entry == act.entry), 0)
    if not at:
        return ""
    place = {c.entry: why for c, why in _rank(list(cands), ledger, stats, now, call=cs)}
    return "; ".join("%s: %s" % (c.entry, "reserve" if c.turn > cands[at].turn else "silent a moment ago"
                                 if c.turn < cands[at].turn and _silent_lately([c], ledger, now) else PASSED.get(place.get(c.entry, ""), "not asked")) for c in cands[:at][:6])


def next_action(call_state: CallState, cands: Sequence[Candidate], ledger: Ledger, stats: Any, now: float) -> Action:
    """The one thing to do now for this call (sections 1.3-1.5). Never raises."""
    try:
        for r in call_state.refusals:                      # K1: an empty answer holds its model in this conversation
            if r.kind == EMPTY and r.entry not in call_state.empty_noted:
                call_state.empty_noted.add(r.entry)
                ledger.empty(r.entry, call_state.conv, at=r.at)
        read = _one_read(stats)
        pool, opens = _open_pool(call_state, cands, ledger, read, now)
        if _patient_alone(call_state, cands) and not call_state.stopped:
            until = min(leg.started_at + leg_ceiling_s(leg.entry, read) for leg in call_state.legs)
            return Action("wait", until=until if until > now else now + IDLE_CHECK_S, why="legs")
        act = _next_action(call_state, pool, ledger, read, now)
        if act.do == "wait":
            beside, due = _before_reserve(call_state, pool, ledger, read, now, opens)
            ends = min((t for t in (opens, due) if t is not None), default=None)
            if beside is not None:
                act = beside
            elif ends is not None and (act.until is None or act.until > ends):
                act = replace(act, until=max(ends, now + MIN_WAIT_S))
        if act.do == "send" and call_state.passed is None:
            call_state.passed = _passed_over(call_state, cands, act, ledger, read, now)
        return act
    except Exception as exc:  # noqa: BLE001
        _internal(exc)
        return Action("wait", until=now + INTERNAL_WAIT_S, why="internal")


CUT_OWN_S = 5.0                 # an answer cut after its first words is its own model's this long, then the whole list's


def others_go_on(cs: CallState, cands: Sequence[Candidate], ledger: Ledger, stats: Any, now: float, since: float
                 ) -> Optional[Action]:
    """1.9.1.9: the request that asks another model to go on with an answer cut after its first words (``cs.seen``), once its
    own model did not in CUT_OWN_S from ``since``; ``None``: not now. Its own request stays open, and from this one on the
    reply is a silent one as any other. The turns of models count from now: a Reserve still waits for those before it. His
    Hermes, 2026-12-30: an overloaded model was asked alone for 154 s, with six others and every key free."""
    if not cs.seen or now - since < CUT_OWN_S or (cs.legs and not cs.cross) or _patient_alone(cs, cands) \
            or any(leg.first_sign_at is not None for leg in cs.legs):
        return None
    others = [c for c in cands if c.entry != cs.seen_entry]
    if not others:
        return None
    view = replace(cs, seen=False, seen_entry=None, legs=[], turn=min(c.turn for c in others), turn_at=now)
    act = next_action(view, others, ledger, stats, now)
    if act.do != "send":
        return None
    cs.seen, cs.seen_entry, cs.turn, cs.turn_at = False, None, view.turn, view.turn_at
    return act


def note_refusal(call_state: CallState, ledger: Ledger, r: Refusal, leg: Optional[Leg] = None, domain: str = "",
                 pool_size: Optional[int] = None) -> bool:
    """A port notes a refusal of one of the call's requests here: what it teaches (``Ledger.refused``) and the call's own
    part (``CallState.refused``). The copies of one request (the fan) are one sign of their model: three 503 of one
    reply, counted as three, would send every other conversation to another model for two minutes. So a copy's 503 or
    dead connection is no sign while another request of that model is out in the call (it may still answer), nor when
    one was noted since the copy left. Returns whether it was a sign, for the port's own record of the model. Never
    raises."""
    sign = True
    try:
        if leg is not None and leg.copy and r.kind in (MODEL_BUSY, DEAD_CONNECTION):
            sign = not (any(x is not leg and x.entry == leg.entry for x in call_state.legs)
                        or ledger.signed_since(leg.entry, leg.started_at))
        if sign:
            ledger.refused(r, call_state.conv, domain, pool_size)
        elif r.kind == DEAD_CONNECTION:
            ledger.dropped(r.key, r.at, pool_size)
    except Exception as exc:  # noqa: BLE001
        _internal(exc)
    call_state.refused(r, leg=leg)
    return sign


def note_win(call_state: CallState, cands: Sequence[Candidate], ledger: Ledger, stats: Any, entry: str, key: str,
             now: float, first_word_s: Optional[float] = None) -> None:
    """L10: the port calls this at every win (the first visible chunk), before it closes the losers, instead of
    ``Ledger.answered``. R1a first: when the call's lead leg of the main candidate is still without a first sign and
    another entry won with ``f_w`` (the winner's own time to its first visible chunk) at or under the main's late
    point, and max(the main's silence, its median first word) is at least SPEED_RATIO x f_w, the main is slow
    (``Ledger.slow``). A main that streams reasoning has a first sign and is never judged. Then the answer is noted.
    Never raises."""
    winner = None
    still_slow_by = None
    try:
        winner = next((leg for leg in call_state.legs if leg.entry == entry and leg.key == key), None)
        if winner is not None:
            f_w = now - winner.asked_at              # a copy (the fan): the wait since the request it copies left
            by_entry = {c.entry: c for c in cands}
            # D1: a model refused for the day in this call is spent, not slow
            skip = {entry} | _day_told(call_state)
            for leg in call_state.legs:
                if leg is winner or leg.entry in skip or leg.role != LEAD or leg.first_sign_at is not None:
                    continue
                c = by_entry.get(leg.entry)
                if c is None or not c.main or f_w > late_s(c, stats):
                    continue
                median = _q(stats, leg.entry, 0.5) or 0.0
                if max(now - leg.asked_at, median) >= SPEED_RATIO * f_w:
                    ledger.slow(leg.entry, entry, now)
            # 1.9.1.3 (owner point 112's side effect): a probe of the main still silent at the win is heard after it
            # (R6); its first working chunk is then held against this winner's (``note_heard``), so a main that comes
            # back slow does not take the lead back from a clearly faster model. Nothing waits for it.
            for leg in call_state.legs:
                if leg is winner or leg.entry in skip or leg.role != PROBE or leg.first_sign_at is not None:
                    continue
                c = by_entry.get(leg.entry)
                if c is not None and c.main:
                    ledger.beat_probe(leg.entry, leg.started_at, f_w, entry, at=now)
            # 1.9.1.3: when a main judged slow (R1a) leads again after its window and wins, its own first working
            # chunk is held against the median first word of the entry that beat it: at SPEED_RATIO times that or
            # more it is still slow and its window starts again one step longer (SLOW_S); faster, it ends as always.
            c = by_entry.get(entry)
            st = ledger.slow_state(entry, now) if c is not None and c.main and winner.role in (LEAD, FAN) else None
            if st is not None and not st[0] and st[1] and st[1] != entry:
                f_m = (winner.first_sign_at if winner.first_sign_at is not None else now) - winner.asked_at
                m_by = _q(stats, st[1], 0.5)
                if m_by is not None and m_by > 0 and f_m >= SPEED_RATIO * m_by:
                    still_slow_by = st[1]
    except Exception as exc:  # noqa: BLE001
        _internal(exc)
    try:
        cand = next((c for c in cands if c.entry == entry), None)
        _note_silence(call_state, cands, ledger, entry, now)
    except Exception:  # noqa: BLE001
        cand = None
    try:
        domain = winner.domain if winner is not None else (cand.domain if cand is not None else "")
        ledger.answered(entry, key, call_state.conv, domain, first_word_s=first_word_s, at=now,
                        bucket=cand.bucket if cand is not None else None,
                        sent_at=getattr(winner, "started_at", None), still_slow_by=still_slow_by)
    except Exception as exc:  # noqa: BLE001
        _internal(exc)


def note_heard(ledger: Ledger, entry: str, key: str, verdict: Optional[str], conv: str, domain: str,
               at: Optional[float] = None, first_at: Optional[float] = None, sent_at: Optional[float] = None) -> Optional[str]:
    """R6 (MECHANISMS M4): a port does not cut a probe that lost the race; it hears it until its first working chunk
    (HEARD_OK), its error, or ``hear_s`` of silence (HEARD_SILENT), closes it and notes the verdict here. Its first word
    comes after the reply's own, so a probe cut at the win could never show that its model serves again: one 503 kept
    the main off the list for good (the 1.9.0.7 walk, live A/B 2026-12-04). HEARD_OK ends the busy state; HEARD_SILENT
    is a busy sign (the next probe one step later); a failure is the port's to read as any refusal; ``None`` (a probe
    cut by a stop, or one that ended with no word) teaches nothing.

    1.9.1.3: ``first_at`` is when the probe showed its first working chunk (``at`` when not given). A main probe that
    was silent when another entry won (``note_win``) and took at least SPEED_RATIO times that winner's first word is
    slow (R1a): the winner leads the next replies while the window runs. Returns that winner, else ``None``. Never
    raises.

    1.9.1.9: with that first word inside RESERVE_S of ``sent_at``, when it left, the model is silent no more
    (``_silent_lately``): the next reply starts on it and its turn again."""
    try:
        if verdict == HEARD_OK:
            ledger.serving(entry)
            heard = first_at if first_at is not None else (at if at is not None else float(ledger.clock()))
            if sent_at is not None and float(heard) - float(sent_at) < RESERVE_S:
                ledger.slow_over(SILENT_MARK + entry, float(heard))
            return ledger.heard_back(entry, float(heard))
        ledger.heard_back(entry, float("inf"))         # forget the bar: a silent or failed probe is judged as before
        if verdict == HEARD_SILENT:
            ledger.refused(Refusal(MODEL_BUSY, entry, key, float(ledger.clock()) if at is None else float(at)),
                           conv, domain)
    except Exception as exc:  # noqa: BLE001
        _internal(exc)
    return None


def blocking(cands: Sequence[Candidate], ledger: Ledger, conv: str, now: float) -> Optional[Blocking]:
    """What holds a reply when no candidate can be asked now (``None`` when one can): the lock, every model busy,
    the day spent, or keys resting; and whether Clear pool can help (only for KAME's own key rests)."""
    try:
        cands = list(cands)
        cs = CallState(conv=conv, started_at=now)
        schedule = _retry_schedule(_schedule(cands))     # what blocks a reply is the retry path's (C6)
        ranked = _rank(cands, ledger, None, now, call=cs, schedule=schedule)
        if any(why in USABLE or why == R_PROBE_DUE for _c, why in ranked):
            return None
        return _blocking_of(ranked, ledger, conv, now, schedule)
    except Exception as exc:  # noqa: BLE001
        _internal(exc)
        return None
