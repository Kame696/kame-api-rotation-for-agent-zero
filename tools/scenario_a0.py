r"""The speed gate's scenarios on Agent Zero: KAME's real entry point against the shared fake Google, in virtual time
(1.9.0.7 A7).

    python tools/scenario_a0.py --plugin <agent-zero/current of a version> --scen lock [--seed 0] [--json]
    python tools/scenario_a0.py --compare --new <dir> --old <dir> [--scenarios lock storms ...] [--bands <file>]

One run is one plugin version, one scenario, one seed, in one interpreter (two versions of ``kame_engine`` cannot share
one). It binds KAME to a stand-in ``models.LiteLLMChatWrapper`` exactly as ``apply_kame_patch`` does (the pattern of
``tools/race_chaos.py``), on an event loop whose clock jumps to the next timer, with ``tools/fake_google.py`` (S1)
behind an async ``unified_call``: no network, no key, no sleep; a 45-minute replay runs in seconds.

The host is Agent Zero's own turn as the owner's logs show it: ``call_chat_model`` per tool step (so KAME reads it as the
conversation), and Agent Zero's monologue retry (``plugins/_error_retry``): an error that reaches the monologue is
"Critical error occurred, retrying...", a warning joins the history, the call is made again 3 s later, and a second
error ends the reply. The owner's patience per API call is 600 s on the calibrated scenarios and 120 s on the old nine
(then the call is stopped; its open requests are ``stopped_open``, not ``cut_alone``).

Scenarios: the old nine (``OldGoogle``), the four calibrated (``Calibrated``), ``mixed`` (``replay`` plus a calm second
provider on its own lock domain), ``single`` (``storms`` with the main model alone), ``fewkeys`` (``storms`` on one key),
and ``cache400`` (Agent Zero only: ``replay``'s storms and nearly spent day with no lock, the host asks the prompt
cache, and gemini-4-hydrogen refuses any cache request with Google's "Explicit caching is not supported for
models/gemini-4-hydrogen." 400 after its first-word time: the owner's 15 calls of 2026-11-27/28).

Every request the fake receives is recorded (race legs, probes and background legs included) and the summary line
carries ``inv``: the invariants of ``tools/decide_sim.py`` (the gate's definitions, B0.3/B0.4 C9) plus Agent Zero's own
``critical`` (errors that reached the monologue: "Critical error occurred, retrying...") and ``died`` (replies the
second error ended). ``try_again`` is ``critical``: on Agent Zero the monologue's retry is what the user sees in place of
Hermes' "try again".

``--compare`` runs both versions on each scenario (one subprocess per run) and applies PLAN_1.9.0.7.md section 3: the
invariants at 0, the old nine against 1.9.0.6 (requests per answer + 0.1, first-word median max(1.1 x old, old + 0.3 s),
every call answered), the calibrated and new scenarios against 1.9.0.6's same run or 1.9.0.7's own per-run band
(``decide_sim.py`` at 300 seeds), with the SEED=1, SEED=2 re-run rule, and cache400 answered with no Critical error.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import logging
import os
import random
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
KTOOLS = HERE.parents[2] / "tools"                # 04_plugins/kame/tools: the shared fake and simulator
MAIN = "gemini-4-hydrogen"
LIST = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash"]
PROVIDER = "google"
OTHER_PROVIDER, OTHER_MODEL = "other", "calm-model"
GOOGLE_DOMAIN = "generativelanguage.googleapis.com"
OTHER_DOMAIN = "api.other.example"
OLD = ("calm", "main503", "storm", "identical", "daily", "onespent", "midspent", "thinking", "trickle")
CALIBRATED = ("lock", "storms", "quota", "replay")
#: name -> (the fake's scenario, keys, main only, a second provider, the host asks the cache)
SCENARIOS = {name: (name, None, False, False, False) for name in OLD + CALIBRATED}
SCENARIOS.update({"mixed": ("replay", None, False, True, False), "single": ("storms", None, True, False, False),
                  "fewkeys": ("storms", 1, False, False, False), "cache400": ("replay", None, False, False, True)})
#: cache400 is the owner's evening of 2026-11-27 (refusals.jsonl): the list in 11-25's storms with the day nearly spent
#: (replay's ``storms`` and ``used``), no lock (a separate cause), and the host asking the prompt cache on every call
NO_LOCK = {"cache400"}
OLD_CAP_S, CAL_CAP_S, OLD_GAP_S = 120.0, 600.0, 0.5
HOST_RETRY_S = 3.0              # Agent Zero's _error_retry: RETRY_DELAY_SECONDS
HOST_RETRIES = 1                # ... DEFAULT_MAX_RETRIES
CACHE_TEXT = "Explicit caching is not supported for models/gemini-4-hydrogen."
IDENT = ("The query-per-second (QPS) limit for identical or near-identical request payloads has been exceeded. "
         "See https://ai.dev/rate-limit to manage your rate limits.")
WALL0, MONO0 = 1795655580.0, 5_000.0              # decide_sim's WALL0: 2026-11-25 22:13 BRT


# ================================================================================================ the fake provider
class Refusal(Exception):
    """A provider refusal the way litellm hands Agent Zero one: the Google JSON in the message, the status on it."""

    def __init__(self, status, message, details=(), kind="", label=""):
        body = {"error": {"code": status, "message": message,
                          "status": {429: "RESOURCE_EXHAUSTED", 400: "INVALID_ARGUMENT", 404: "NOT_FOUND"}.get(
                              status, "UNAVAILABLE"), "details": list(details)}}
        super().__init__(f"litellm.{label or 'APIError'}: GeminiException {label} - {json.dumps(body)}")
        self.status_code = status
        self.body = body
        self.message = str(self)
        self.response = types.SimpleNamespace(text=json.dumps(body), status_code=status, headers={})


def daily(model):
    return Refusal(429, "You exceeded your current quota", [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{
            "quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
            "quotaDimensions": {"model": model}, "quotaValue": "20"}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "58317s"}], label="RateLimitError")


def per_minute(model):
    return Refusal(429, "You exceeded your current quota", [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{
            "quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier",
            "quotaDimensions": {"model": model}, "quotaValue": "5"}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "20s"}], label="RateLimitError")


def busy(model):
    return Refusal(503, f"{model} is currently experiencing high demand, spikes in demand are usually temporary. "
                        "Please try again later.", label="ServiceUnavailableError")


def identical():
    return Refusal(429, IDENT, label="RateLimitError")


def cache_refused():
    return Refusal(400, CACHE_TEXT, label="BadRequestError")


class Msg:
    """A message as Agent Zero's langchain messages carry it (``type`` and ``content``)."""

    def __init__(self, role, content="", **extra):
        self.role, self.content = role, content
        self.type = {"user": "human", "assistant": "ai"}.get(role, role)
        self.extra = extra

    def as_dict(self):
        out = {"role": self.role, "content": self.content}
        out.update(self.extra)
        return out


class AIMessage(Msg):
    def __init__(self, content="", **extra):
        super().__init__("assistant", content, **extra)


class HumanMessage(Msg):
    def __init__(self, content="", **extra):
        super().__init__("user", content, **extra)


class SystemMessage(Msg):
    def __init__(self, content="", **extra):
        super().__init__("system", content, **extra)


def entry_of(provider, name):
    """The simulator's entry name (``gemini:<model>``, ``other:calm-model``): the invariants read it."""
    model = str(name).split("/")[-1]
    return f"other:{model}" if provider == OTHER_PROVIDER else f"gemini:{model}"


# ====================================================================================================== one run
class Run:
    def __init__(self, plugin, scen, seed):
        self.plugin, self.scen, self.seed = Path(plugin).resolve(), scen, int(seed)
        base, keys_n, main_only, mixed, cache = SCENARIOS[scen]
        self.base, self.mixed, self.cache = base, mixed, cache
        self.calibrated = base in CALIBRATED
        n_keys = keys_n or (15 if self.calibrated else 14)
        self.keys = [f"AIzaSyFAKEA0{i:02d}" + "x" * 26 for i in range(n_keys)]
        self.other_keys = [f"sk-otherA0{i:02d}" + "y" * 24 for i in range(3)]
        self.models = [MAIN] if main_only else [MAIN] + LIST
        self.requests, self.calls = [], []
        self.host = 0
        self.stopping = set()
        self.loop = None
        self.critical = self.died = 0

    # -- the clock ---------------------------------------------------------------------------------------------
    def now(self):
        return self.loop._virtual if self.loop is not None else 0.0

    # -- the plugin --------------------------------------------------------------------------------------------
    def load(self):
        home = tempfile.mkdtemp(prefix="kame-a0-scenario-")
        os.chdir(home)
        os.environ["KAME_RECORDER_DISABLED"] = "1"
        os.environ.pop("KAME_NO_REMEMBERED_TROUBLE", None)       # stock: remembered trouble is part of the product
        logging.disable(logging.CRITICAL)
        sys.path[:0] = [str(self.plugin / "tests"), str(self.plugin), str(KTOOLS)]
        importlib.import_module("test_v1_8_1_1_reliability")      # stands in for Agent Zero's modules
        self.FG = importlib.import_module("fake_google")
        self.DS = importlib.import_module("decide_sim")
        K = self.K = importlib.import_module("kame_engine")
        if K.AIMessage is None:
            K.AIMessage = AIMessage
        K.HumanMessage = HumanMessage
        K.SystemMessage = SystemMessage
        loop = self.loop = VirtualLoop()
        asyncio.set_event_loop(loop)
        time.time = lambda: WALL0 + loop._virtual
        time.monotonic = lambda: MONO0 + loop._virtual
        time.perf_counter = lambda: MONO0 + loop._virtual
        if getattr(K, "_KMH", None) is not None:
            K._KMH.HEALTH.configure(directory=home, calls_path=os.path.join(home, "no-calls.jsonl"))
        run = self

        def provider_keys(provider):
            name = str(provider).lower()
            if name == PROVIDER:
                return list(run.keys)
            return list(run.other_keys) if name == OTHER_PROVIDER else []
        K._kame_provider_keys = provider_keys

        async def no_intervention(*_a, **_k):
            return None
        K._kame_honor_intervention = no_intervention
        K.set_log_level("silent")
        K.set_wait_notice(False)
        listing = [f"{PROVIDER}/gemini/{m}" for m in self.models[1:]]
        if self.mixed:
            listing.append(f"{OTHER_PROVIDER}/{OTHER_MODEL}")
        K.set_fallback_models("\n".join(listing))
        wrapper = self.wrapper_class()
        models = types.ModuleType("models")
        models.LiteLLMChatWrapper = wrapper
        models.ModelType = type("ModelType", (), {"CHAT": "Chat"})
        models.ModelConfig = type("ModelConfig", (), {"__init__": lambda s, **kw: s.__dict__.update(kw),
                                                      "build_kwargs": lambda s: {}})
        models.get_chat_model = lambda provider, name, model_config=None, **kw: wrapper(provider, name)
        sys.modules["models"] = models
        bound = K._kame_bind_entry_points(wrapper)
        assert bound in (1, 2), "KAME did not bind the stand-in model"
        clock = self.now
        if self.calibrated:
            self.cfg = dict(self.FG.CAL[self.base])
            if self.scen in NO_LOCK:
                self.cfg.update(lock=False, start_locked=False)
            self.google = self.FG.Calibrated(self.cfg, clock, random.Random(1907 + self.seed))
        else:
            self.google = self.FG.OldGoogle(self.base, clock, random.Random(7 + self.seed), main=MAIN)
        self.other = self.DS.OtherProvider(random.Random(99 + self.seed)) if self.mixed else None
        self.cache_rng = random.Random(4000 + self.seed)
        self.wrapper = wrapper

    def wrapper_class(self):
        run = self

        class LiteLLMChatWrapper:
            def __init__(self, provider, name):
                self.a0_model_conf = types.SimpleNamespace(provider=provider, api_base="")
                self.model_name = name

            async def unified_call(self, system_message="", user_message="", messages=None, response_callback=None,
                                   reasoning_callback=None, tokens_callback=None, rate_limiter_callback=None,
                                   explicit_caching=False, **kwargs):
                return await run.ask(self, messages, response_callback, explicit_caching, kwargs)
        return LiteLLMChatWrapper

    # -- one request -------------------------------------------------------------------------------------------
    async def ask(self, model_obj, messages, response_callback, explicit_caching, kwargs):
        provider = str(model_obj.a0_model_conf.provider).lower()
        name = str(model_obj.model_name).split("/")[-1]
        key = kwargs.get("api_key") or ""
        entry = entry_of(provider, name)
        msgs = [m.as_dict() if isinstance(m, Msg) else {"role": "user", "content": str(getattr(m, "content", m))}
                for m in (messages or [])]
        K = self.K
        role = why = None
        getter = getattr(K, "_kame_leg_role", None)
        if callable(getter):
            try:
                role = getter()
            except Exception:  # noqa: BLE001
                role = None
        getter = getattr(K, "_kame_leg_why", None)       # decisions/0008 section 8: a stall leg's due is the retry cap
        if callable(getter):
            try:
                why = getter()
            except Exception:  # noqa: BLE001
                why = None
        other = provider == OTHER_PROVIDER
        req = {"i": len(self.requests), "t": self.now(), "entry": entry, "host": self.host,
               "key": (self.other_keys.index(key) if other and key in self.other_keys
                       else self.keys.index(key) if key in self.keys else -1),
               "stem": self.FG.stem(msgs), "domain": OTHER_DOMAIN if other else GOOGLE_DOMAIN,
               "outcome": "open", "end": None, "first": None, "cut": None, "role": role, "why": why,
               "bucket": self._truth_bucket(entry), "cache": bool(explicit_caching)}
        self.requests.append(req)
        host = self.host
        if self.cache and name == MAIN and explicit_caching:
            # the cache is created before the model is asked: Google refuses it for this model (it never reaches
            # the day, lock or load checks), after the time the owner's calls show for its first word
            outcome, delay = "cache400", self.FG._sample(self.FG.FIRST_WORD[MAIN], self.cache_rng.random())
        elif other:
            outcome, delay = self.other.ask(entry, req["key"], msgs)
        else:
            outcome, delay = self.google.ask(name, req["key"], msgs)
        try:
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            self._close(req, host)
            raise
        if outcome != "answer":
            req.update(outcome=outcome, end=self.now())
            if outcome == "503":
                raise busy(name)
            if outcome == "ident":
                raise identical()
            if outcome == "minute":
                raise per_minute(name)
            if outcome == "cache400":
                raise cache_refused()
            raise daily(self.FG.QUOTA_BUCKET.get(name, name) if self.calibrated else name)
        text = f"{name} ok"
        if response_callback is not None:
            try:
                await response_callback(text, text)
            except asyncio.CancelledError:
                self._close(req, host)              # a loser: another leg's word reached the page first
                raise
        req.update(outcome="answered", first=self.now(), end=self.now())
        return text, ""

    def _close(self, req, host):
        if req["outcome"] != "open":
            return
        stopped = host in self.stopping
        req.update(outcome="stopped" if stopped else "cut", cut=self.now(), end=self.now(), stopped=stopped)

    def _truth_bucket(self, entry):
        model = entry.split(":", 1)[-1]
        if entry.startswith("other:"):
            return entry
        return "gemini:" + (self.FG.QUOTA_BUCKET.get(model, model) if self.calibrated else model)

    # -- the host: Agent Zero's turn ---------------------------------------------------------------------------
    async def api_call(self, owner, history, cap):
        """One call as Agent Zero's monologue makes it: KAME's call; an error is "Critical error occurred,
        retrying...", a warning in the history, the same call 3 s later; a second error ends the reply. The owner
        stops the call after ``cap`` seconds."""
        self.host = len(self.calls)
        start = self.now()
        result = {"host": self.host, "answered": False, "first": None, "outcome": "", "path": [], "start": start,
                  "critical": 0}
        box = {}
        retries = 0
        msgs = list(history)

        async def on_text(delta, full):
            if delta and "first" not in box:
                box["first"] = self.now()
            return None

        while True:
            async def call_chat_model(_msgs=msgs):
                return await owner.unified_call(messages=list(_msgs), response_callback=on_text,
                                                reasoning_callback=None, explicit_caching=self.cache)
            task = asyncio.ensure_future(call_chat_model())
            left = start + cap - self.now()
            done, _ = await asyncio.wait({task}, timeout=max(left, 0.0))
            if not done:
                self.stopping.add(self.host)
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                result["outcome"] = f"stopped by the owner after {int(cap)}s"
                break
            exc = task.exception()
            if exc is None and "first" in box:
                result.update(answered=True, first=box["first"] - start, outcome="ok")
                break
            if exc is None:
                result["outcome"] = "empty answer"
                break
            result["critical"] += 1
            self.critical += 1
            if retries >= HOST_RETRIES:
                self.died += 1
                result["outcome"] = f"Critical error ended the reply ({type(exc).__name__}: {str(exc)[:80]})"
                break
            retries += 1
            await asyncio.sleep(HOST_RETRY_S)
            msgs = msgs + [Msg("user", f"[warning] Critical error: {type(exc).__name__}")]
        path = []
        for r in self.requests:
            if r["host"] == result["host"]:
                s = self.DS.short(r["entry"])
                if not path or path[-1] != s:
                    path.append(s)
        result["path"] = path
        self.calls.append(result)
        return result

    async def session(self):
        owner = self.wrapper(PROVIDER, f"gemini/{MAIN}")
        history = [SystemMessage("Session scenario_a0")]
        turns = []
        if self.calibrated:
            cfg = self.cfg
            for number, steps in enumerate(cfg["steps"][:int(os.environ.get("TURNS", "6"))], start=1):
                history.append(HumanMessage(f"pergunta {number}"))
                n_before, started, first, outcome = len(self.requests), self.now(), None, "ok"
                for step in range(1, steps + 1):
                    res = await self.api_call(owner, history, CAL_CAP_S)
                    if first is None and res["answered"]:
                        first = res["first"] + res["start"] - started
                    if not res["answered"]:
                        outcome = res["outcome"]
                        break
                    if step < steps:
                        tid = f"t{number}_{step}"
                        history.append(AIMessage("", tool_calls=[{"id": tid, "type": "function", "function": {
                            "name": "terminal", "arguments": "{}"}}]))
                        history.append(Msg("tool", f"result {number}.{step}", tool_call_id=tid))
                    else:
                        history.append(AIMessage("ok"))
                turns.append({"turn": number, "first": first and round(first, 2), "outcome": outcome[:90],
                              "requests": len(self.requests) - n_before})
                await asyncio.sleep(cfg["gap"])
        else:
            for number in range(1, int(os.environ.get("TURNS", "6")) + 1):
                history.append(HumanMessage(f"pergunta {number}"))
                n_before = len(self.requests)
                res = await self.api_call(owner, history, OLD_CAP_S)
                history.append(AIMessage("ok"))
                turns.append({"turn": number, "first": res["first"] and round(res["first"], 2),
                              "outcome": res["outcome"][:90], "requests": len(self.requests) - n_before})
                if not res["answered"]:
                    break
                await asyncio.sleep(OLD_GAP_S)
        return turns

    def summary(self):
        one = len(self.models) == 1 and not self.mixed
        sched, cap = (0.0,), None
        try:
            D = self.DS.load_decide(self.plugin / "kame_decide.py") if (self.plugin / "kame_decide.py").is_file() \
                else self.DS.load_decide(Path(__file__).resolve().parents[1] / "kame_decide.py")
            sched = tuple(D.ONLY_RETRY_S) if one else tuple(D.PROBE_S)
            gap = float(D.MIN_COPY_GAP_S)
            cap = getattr(D, "RETRY_CAP_S", None)
        except Exception:  # noqa: BLE001
            sched, gap = (60.0, 120.0, 240.0, 480.0, 900.0), 2.0
        reqs = [dict(r) for r in self.requests]
        inv = self.DS.invariants(reqs, self.calls, self.calibrated, gap, sched, one, stall_cap_s=cap)
        inv["critical"] = self.critical
        inv["died"] = self.died
        inv["try_again"] = self.critical
        inv["firsts"] = [round(c["first"], 3) for c in self.calls if c["answered"]]
        errors = getattr(self.K, "_kame_decide_internal_errors", None)
        inv["internal_errors"] = int(errors()) if callable(errors) else 0
        inv["cache_requests"] = sum(1 for r in reqs if r.get("cache"))
        inv["cache400"] = sum(1 for r in reqs if r["outcome"] == "cache400")
        refused = sorted((r["end"], r["entry"]) for r in reqs if r["outcome"] == "cache400")
        inv["cache_after_refusal"] = sum(1 for r in reqs if r.get("cache") and any(
            r["entry"] == entry and r["t"] > at for at, entry in refused))
        if self.mixed and self.calls:
            first_call = self.calls[0]
            sends = [r for r in reqs if r["host"] == 0 and r["entry"].startswith("other:")]
            inv["other_first_send_s"] = round(sends[0]["t"] - first_call["start"], 3) if sends else None
            inv["other_first_answered"] = bool(sends) and sends[0]["outcome"] == "answered"
            won = [r for r in reqs if r["host"] == 0 and r["outcome"] == "answered"]
            inv["first_call_by"] = self.DS.short(won[0]["entry"]) if won else None
            inv["first_call_lag_s"] = (round(first_call["first"] - (won[0]["first"] - won[0]["t"]), 3)
                                       if won and first_call["answered"] else None)
        return inv

    def run(self):
        self.load()
        try:
            turns = self.loop.run_until_complete(self.session())
            # the legs a call left running (a kept probe's judge) end on their own
            self.loop.run_until_complete(asyncio.sleep(60.0))
        finally:
            pending = [t for t in asyncio.all_tasks(self.loop) if not t.done()]
            for t in pending:
                t.cancel()
            if pending:
                self.loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        return turns, self.summary()


class VirtualLoop(asyncio.SelectorEventLoop):
    """An event loop whose clock is a number: it jumps to the next timer whenever nothing is ready."""

    def __init__(self):
        super().__init__()
        self._virtual = 0.0

    def time(self):
        return self._virtual

    def _run_once(self):
        if not self._ready and self._scheduled:
            due = self._scheduled[0]._when
            if due > self._virtual:
                self._virtual = due
        super()._run_once()


def one_run(plugin, scen, seed, as_json):
    turns, inv = Run(plugin, scen, seed).run()
    if str(KTOOLS) not in sys.path:
        sys.path.insert(0, str(KTOOLS))
    ram = importlib.import_module("ram")               # the shared tools load by name, as fake_google and decide_sim
    inv = dict(inv, peak_mb=ram.memory_mb()[1])        # P14: this process ran this version alone
    tag = str(plugin)
    if not as_json:
        for t in turns:
            print(json.dumps(dict(t, scen=scen)), flush=True)
    answered = sum(1 for t in turns if t["outcome"] == "ok")
    print(json.dumps({"plugin": tag, "scen": scen, "seed": seed, "summary": True, "answered_turns": answered,
                      "turns": len(turns), "inv": inv}), flush=True)


# ================================================================================================== the comparator
def run_sub(plugin, scen, seed, timeout=900):
    """One run in its own interpreter; returns its summary's ``inv``."""
    argv = [sys.executable, "-B", str(Path(__file__).resolve()), "--plugin", str(plugin), "--scen", scen,
            "--seed", str(seed), "--json"]
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                          env=env)
    for line in reversed(proc.stdout.splitlines()):
        if line.startswith("{") and '"summary": true' in line:
            return json.loads(line)["inv"]
    raise RuntimeError(f"{scen} seed {seed} on {plugin}: no summary\n{proc.stdout[-1500:]}\n{proc.stderr[-3000:]}")


def pooled(invs):
    """Several runs of one scenario as one: totals, pooled first words."""
    DS = importlib.import_module("decide_sim")
    calls = sum(i["calls"] for i in invs)
    answers = sum(i["answers"] for i in invs)
    requests = sum(i["requests"] for i in invs)
    firsts = [f for i in invs for f in i["firsts"]]
    out = {"calls": calls, "answers": answers, "requests": requests,
           "req_per_answer": round(requests / answers, 3) if answers else None,
           "first_med": DS._q(firsts, 0.5), "first_p90": DS._q(firsts, 0.9)}
    for name in ("try_again", "critical", "died", "cut_alone", "stopped_open", "copy_gap", "leg_to_busy",
                 "spent_again", "into_lock", "walk_503", "walk_503_scheduled", "internal_errors", "lock_max_s",
                 "lock_over_60s", "sick_before_36", "cache400"):
        values = [i.get(name) for i in invs if isinstance(i.get(name), (int, float))]
        if values:
            out[name] = sum(values) if name not in ("lock_max_s",) else max(values)
    for name in ("other_first_send_s", "first_call_lag_s"):
        values = [i.get(name) for i in invs if i.get(name) is not None]
        out[name] = max(values) if values else None
    out["other_first_answered"] = all(i.get("other_first_answered") for i in invs) if invs and "other_first_answered" in invs[0] else None
    out["first_call_by"] = sorted({i.get("first_call_by") for i in invs if i.get("first_call_by")})
    peaks = [i["peak_mb"] for i in invs if i.get("peak_mb") is not None]
    out["peak_mb"] = max(peaks) if peaks else None                  # P14: the most one run of it held
    return out


#: section 3's zero rules, on every scenario (the new version)
ZERO = ("try_again", "cut_alone", "copy_gap", "leg_to_busy", "spent_again", "into_lock", "internal_errors")
#: section 3's answered shares where not every call (B0.4 restated)
SHARE = {"storms": 0.999, "replay": 0.98, "single": 0.87, "fewkeys": 0.999}


def bands_for(scenarios, path, seeds=300):
    """1.9.0.7's own per-run bands (decide_sim at 300 seeds, the A0 copy of the core), cached in ``path``."""
    path = Path(path)
    cached = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    want = [s for s in scenarios if s not in cached and s in importlib.import_module("decide_sim").SCENARIOS]
    if want:
        DS = importlib.import_module("decide_sim")
        D = DS.load_decide(Path(__file__).resolve().parents[1] / "kame_decide.py")
        table = DS.run_all(D, DS.snapshot(D), seeds, scenarios=want)
        for s, agg in table.items():
            cached[s] = agg["band"]
        path.write_text(json.dumps(cached, indent=1), encoding="utf-8")
    return cached


def judge(scen, new, old, band):
    """Section 3 for one scenario: the misses (empty: it passes)."""
    miss = []
    for name in ZERO:
        if new.get(name):
            miss.append(f"{name} {new[name]}")
    fast = (new.get("walk_503") or 0) - (new.get("walk_503_scheduled") or 0)
    if fast > 0:
        miss.append(f"walk_503 immediate {fast}")
    more = importlib.import_module("ram").more_memory(new.get("peak_mb"), old.get("peak_mb"))  # P14: never more RAM
    if more:
        miss.append(more)
    share = SHARE.get(scen, 1.0)
    if new["answers"] < share * new["calls"] - 1e-9 and scen not in CALIBRATED + ("mixed", "single", "fewkeys"):
        miss.append(f"answered {new['answers']}/{new['calls']}")
    if scen == "cache400":
        if new["answers"] < new["calls"]:
            miss.append(f"answered {new['answers']}/{new['calls']}")
        if new.get("critical"):
            miss.append(f"Critical error {new['critical']}")
        return miss
    if scen in OLD:
        if old.get("req_per_answer") is not None and new.get("req_per_answer") is not None \
                and round(new["req_per_answer"], 1) > round(old["req_per_answer"], 1) + 0.1 + 1e-9:
            miss.append(f"req/ans {new['req_per_answer']} > {old['req_per_answer']} + 0.1")
        if old.get("first_med") is not None and new.get("first_med") is not None \
                and new["first_med"] > max(1.1 * old["first_med"], old["first_med"] + 0.3) + 1e-9:
            miss.append(f"first median {new['first_med']} > max(1.1 x {old['first_med']}, +0.3)")
        if new["answers"] < new["calls"]:
            miss.append(f"answered {new['answers']}/{new['calls']}")
        return miss
    b = band or {}
    for name, bname in (("req_per_answer", "rpa_p90"), ("first_med", "med_p90"), ("first_p90", "p90_p90")):
        nv, ov, bv = new.get(name), old.get(name), b.get(bname)
        if nv is None:
            continue
        if not ((ov is not None and nv <= ov + 1e-9) or (bv is not None and nv <= bv + 1e-9)):
            miss.append(f"{name} {nv} > 1.9.0.6 {ov} and band {bv}")
    nshare = new["answers"] / new["calls"] if new["calls"] else 0.0
    oshare = old["answers"] / old["calls"] if old.get("calls") else 0.0
    bshare = b.get("answered_p10")
    if nshare < oshare - 1e-9 or (bshare is not None and nshare < bshare - 1e-9):
        miss.append(f"answered {new['answers']}/{new['calls']} (1.9.0.6 {old.get('answers')}/{old.get('calls')}, "
                    f"band {bshare})")
    if scen == "mixed":
        lag = new.get("other_first_send_s")
        if lag is None or lag > 2.0:
            miss.append(f"second provider asked {lag} s after the opening call started (> 2 s)")
    return miss


def compare(args):
    sys.path.insert(0, str(KTOOLS))
    scenarios = args.scenarios or list(OLD + CALIBRATED + ("mixed", "single", "fewkeys", "cache400"))
    bands = bands_for([s for s in scenarios if s not in OLD and s != "cache400"], args.bands) if args.bands else {}
    rows, failed = [], []
    for scen in scenarios:
        new_runs = [run_sub(args.new, scen, 0)]
        old_runs = [run_sub(args.old, scen, 0)]
        new, old = pooled(new_runs), pooled(old_runs)
        miss = judge(scen, new, old, bands.get(scen))
        reran = False
        if miss and scen not in OLD and scen != "cache400" and any(
                m.split(" ")[0] in ("req_per_answer", "first_med", "first_p90", "answered") for m in miss):
            reran = True
            for seed in (1, 2):
                new_runs.append(run_sub(args.new, scen, seed))
                old_runs.append(run_sub(args.old, scen, seed))
            new, old = pooled(new_runs), pooled(old_runs)
            miss = judge(scen, new, old, bands.get(scen))
        rows.append({"scen": scen, "new": new, "old": old, "misses": miss, "reran": reran})
        if miss:
            failed.append(scen)
        line = (f"{scen:9} new ans {new['answers']}/{new['calls']} rpa {new['req_per_answer']} "
                f"first {new['first_med']}/{new['first_p90']} crit {new.get('critical', 0)} "
                f"peak {new.get('peak_mb')} MB | "
                f"1.9.0.6 ans {old['answers']}/{old['calls']} rpa {old['req_per_answer']} "
                f"first {old['first_med']}/{old['first_p90']} crit {old.get('critical', 0)} "
                f"peak {old.get('peak_mb')} MB "
                f"leg_to_busy {old.get('leg_to_busy')} into {old.get('into_lock')} | "
                f"{'rerun x3 ' if reran else ''}misses: {'; '.join(miss) or '-'}")
        print(line, flush=True)
    if args.out:
        Path(args.out).write_text(json.dumps({"rows": rows, "bands": bands}, indent=1, default=list),
                                  encoding="utf-8")
    print(f"scenarios {len(scenarios)}, failed {len(failed)}: {' '.join(failed) or '-'}")
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plugin", default=str(HERE.parent))
    ap.add_argument("--scen", default="lock")
    ap.add_argument("--seed", type=int, default=int(os.environ.get("SEED", "0")))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--new", default=str(HERE.parent))
    ap.add_argument("--old", default=None)
    ap.add_argument("--scenarios", nargs="*", default=None)
    ap.add_argument("--bands", default=None, help="a JSON file of 1.9.0.7's per-run bands (made when missing)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    if not (KTOOLS / "fake_google.py").is_file():
        print("the shared fake (04_plugins/kame/tools/fake_google.py) is not beside this port", file=sys.stderr)
        return 2
    if args.compare:
        if not args.old:
            ap.error("--compare needs --old <agent-zero/current of the last release>")
        return compare(args)
    if args.scen not in SCENARIOS:
        ap.error(f"unknown scenario {args.scen}; known: {' '.join(SCENARIOS)}")
    one_run(args.plugin, args.scen, args.seed, args.json)
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)
