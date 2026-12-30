"""1.9.1.6 (owner, 2026-12-21): what the agent itself knows of KAME: a line with each message, the rest by its tool.

Asked how the keys were, his Agent Zero read files for 6 minutes and answered that all was smooth, in the middle of a
storm (142 refusals in two hours): neither port told the agent anything. His measure of a bottleneck is any time in which
no token is being generated, so that is what is counted here, by cause.

It only reads: it decides nothing, asks nothing of a provider, and holds no key and no text of a chat. It never says when a
model or a key will be back (KAME does not know a provider's clock, REJECTED R1).

One file in both ports, byte-identical (guard G5): Hermes ``core/awareness.py``, Agent Zero ``kame_awareness.py``.
Standard library only.
"""
from __future__ import annotations

import json
import os
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

TOOL = "kame_state"
TOOL_WHEN = ("Read-only state of KAME API Rotation, the plugin that chooses the API key and the model of every request here: "
             "models overloaded now, keys free, where the time of the last replies went, which model gave each answer and used "
             "each tool. Use it when the user asks about API keys, quota, which model you are or did what, switches, slow "
             "or stuck replies, or KAME; do not search files or logs for that.")
#: 1.9.1.8 (owner point 400): the agent lives inside KAME and may ask about any part of it; one subject costs 70 to 400 tokens.
SUBJECTS = {
    "now": "models, keys free, who is overloaded, who is asked next",
    "me": "which model wrote each of your steps here and used each tool, and where the time went",
    "why": "who was asked in your last steps, who refused, why that model answered and not the first of the list",
    "capacity": "before a long task: requests of the last 24 h, keys whose day is over",
    "rules": "how KAME decides, with the numbers in force",
    "setup": "lists, Reserve marks, presets, settings and where the user changes them",
    "today": "per model: asked, answered, refused and why, usual first word",
    "changes": "what the user changed lately",
    "limits": "what KAME does not know or do",
}
ABOUT = "One subject, for a short exact answer: " + "; ".join("%s (%s)" % x for x in SUBJECTS.items()) + ". Empty: a summary."
HOW_IT_WORKS = (
    "How it works, in short (about \"rules\" tells it all): the chat's model is asked first, on a free key; when it refuses or "
    "is late, the models of the list that usually speak quickly are asked in the user's order, then the others. A key refused "
    "for its quota rests and the next one is asked at once. An overloaded model (503) is asked again now and then and comes "
    "back as soon as it answers. KAME does not know when a provider recovers: do not promise a time. The user changes the "
    "list and the settings in KAME's own menu; this tool changes nothing. For more call it with about = "
    + ", ".join(SUBJECTS) + "."
)
#: ``KAME_NO_AGENT_LINE=1`` keeps the line out of the messages (about 100 tokens each, sent to the provider with them); the
#: tool stays.
LINE_OFF = "KAME_NO_AGENT_LINE"
_CHATS = 64
_REPLIES = 4
#: Which model did what: the steps kept of a reply, the runs of one model told of it, and Agent Zero's tool that is the answer.
_STEPS = 60
_RUNS = 8
_ANSWER_TOOL = "response"


def _new_turn(started: float, ended: float) -> Dict[str, Any]:
    return {"started": started, "ended": ended, "steps": 0, "requests": 0, "silent_s": 0.0, "answer_s": 0.0, "by": []}


class Turns:
    """Where the time of each chat's last replies went, and which model did each step. A reply is every step from the user's
    message to the last answer. In memory only; of a tool, its name alone."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._chats: "OrderedDict[str, List[Dict[str, Any]]]" = OrderedDict()

    def started(self, chat: str, now: Optional[float] = None) -> None:
        now = time.time() if now is None else now
        with self._lock:
            turns = self._chats.setdefault(str(chat), [])
            self._chats.move_to_end(str(chat))
            if turns and not turns[-1]["steps"]:
                turns.pop()                       # a message that got no answer has no time to tell
            turns.append(_new_turn(now, now))
            del turns[:-_REPLIES]
            while len(self._chats) > _CHATS:
                self._chats.popitem(last=False)

    def answered(self, chat: str, total_s: Any, first_s: Any, requests: Any = 1, now: Optional[float] = None,
                 model: str = "", conv: str = "") -> None:
        """One step answered: its whole time, the time until its first sign of life (a thought is a token too), its model."""
        now = time.time() if now is None else now
        total = max(0.0, float(total_s or 0.0))
        with self._lock:
            turns = self._chats.setdefault(str(chat), [])
            if not turns:
                turns.append(_new_turn(now - total, now))
            turn = turns[-1]
            turn["ended"] = now
            turn["steps"] += 1
            turn["requests"] += max(1, int(requests or 1))
            turn["silent_s"] += total if first_s is None else min(total, max(0.0, float(first_s)))
            turn["answer_s"] += total
            turn["by"].append((str(model or ""), []))
            del turn["by"][:-_STEPS]
            turn["conv"] = str(conv or "") or turn.get("conv", "")

    def conv(self, chat: str) -> str:
        """This chat's mark in ``calls.jsonl`` (the core's ``conversation_fp``), ``""`` before an answer of KAME's in it."""
        with self._lock:
            return next((t["conv"] for t in reversed(self._chats.get(str(chat), [])) if t.get("conv")), "")

    def used(self, chat: str, tool: Any) -> bool:
        """The step answered last in this chat called ``tool``. ``False`` when this chat has no such step."""
        with self._lock:
            turns = self._chats.get(str(chat))
            if not tool or not turns or not turns[-1]["by"]:
                return False
            tools = turns[-1]["by"][-1][1]
            if len(tools) < _STEPS:
                tools.append(str(tool)[:60])
            return True

    def last(self, chat: str) -> List[Dict[str, Any]]:
        """This chat's replies that have an answer, the newest first."""
        with self._lock:
            return [_spent(t) for t in reversed(self._chats.get(str(chat), [])) if t["steps"]]


def _spent(turn: Dict[str, Any]) -> Dict[str, Any]:
    whole = max(0.0, turn["ended"] - turn["started"])
    return {"ended": turn["ended"], "whole_s": max(whole, turn["answer_s"]), "steps": turn["steps"],
            "requests": turn["requests"], "silent_s": turn["silent_s"],
            "words_s": turn["answer_s"] - turn["silent_s"], "between_s": max(0.0, whole - turn["answer_s"]),
            "by": [(model, list(tools)) for model, tools in turn["by"]]}


def _who(by: Sequence[Any]) -> str:
    """"model: tool x2, tool; model: the written answer", in the order it happened; the steps in a row of one model together."""
    runs: List[Any] = []
    for n, (model, tools) in enumerate(by):
        done = ["the written answer" if t == _ANSWER_TOOL else t for t in tools]
        if not runs or runs[-1][0] != model:
            runs.append((model, OrderedDict()))
        for what in done or ["the written answer" if n == len(by) - 1 else "text"]:
            runs[-1][1][what] = runs[-1][1].get(what, 0) + 1
    said = []
    for model, did in runs[-_RUNS:]:
        names = ["%s x%d" % (what, times) if times > 1 else what for what, times in did.items()]
        if len(names) > _RUNS:
            names = ["%d other tools" % (len(names) - _RUNS), *names[-_RUNS:]]
        said.append("%s: %s" % (model, ", ".join(names)))
    return ("(earlier steps left out) " if len(runs) > _RUNS else "") + "; ".join(said)


def _secs(seconds: float) -> str:
    return "%.0f s" % seconds if seconds < 600 else "%.0f min" % (seconds / 60.0)


def model_name(identity: Any) -> str:
    """The model of ``provider:model``, without the region Hermes adds; OpenRouter's ``:free`` is part of the name."""
    return str(identity or "").split(":", 1)[-1].removesuffix(":global")


def models(entries: Sequence[Dict[str, Any]], pools: Sequence[Dict[str, Any]], now: float,
           same: Callable[[str, str], bool]) -> List[Dict[str, Any]]:
    """The models of the list in its order: name, keys free, keys, overloaded now or earlier. From the views the panel
    reads, with its two words: a mark stays until the model is asked again, for days if nobody asks it (21 h, 2026-12-22).
    ``same(pool, entry)`` is the port's own way to tell that two names are one model."""
    out: List[Dict[str, Any]] = []
    for entry in entries:
        slow, waits = entry.get("busy_kind") == "slow", float(entry.get("busy_until") or 0.0) > now + 1.0
        held = bool(entry.get("marked")) or entry.get("busy_kind") == "busy"
        identity = str(entry.get("identity") or "")
        pool = next((p for p in pools if same(str(p.get("identity")), identity)), None)
        if identity and not any(m["identity"] == identity for m in out):
            out.append({"identity": identity, "name": entry.get("name") or model_name(identity),
                        "free": pool.get("healthy") if pool else None, "keys": pool.get("keys") if pool else None,
                        "account": bool(entry.get("account")),
                        "busy": held and waits and not slow, "before": held and not waits})
    return out


def line(listed: Sequence[Dict[str, Any]], replies: Sequence[Dict[str, Any]], now: float) -> str:
    """What the agent is told with a message, or ``""`` when KAME has nothing to say yet. No key, no promise."""
    if not listed or os.environ.get(LINE_OFF, "").strip().lower() in ("1", "true", "yes", "on"):
        return ""
    main, said = listed[0], []
    if main.get("account"):                 # 1.9.1.8: an account has no key to count
        said.append("this chat's model is %s, the user's account" % main["name"])
    elif main["keys"]:
        said.append("%s of %s keys free for %s" % (main["free"], main["keys"], main["name"]))
    wrote = replies[0]["by"][-1][0] if replies and replies[0].get("by") else ""
    if wrote and wrote != main["name"]:
        said.append("the last step was written by %s" % wrote)
    busy, before = ([m["name"] for m in listed if m[k]] for k in ("busy", "before"))
    said.append("overloaded at the provider now: " + ", ".join(busy) if busy else "no model overloaded now")
    if before:
        said.append("overloaded earlier, not asked since: " + ", ".join(before))
    if replies:
        r = replies[0]
        said.append("last reply %s, %s of it with no token (%s waiting for first words, %s between steps)" % (
            _secs(r["whole_s"]), _secs(r["silent_s"] + r["between_s"]), _secs(r["silent_s"]), _secs(r["between_s"])))
    return "[KAME API Rotation, %s: %s. For you to know, not to mention unless asked; detail: tool %s.]" % (
        time.strftime("%H:%M", time.localtime(now)), "; ".join(said), TOOL)


def detail(version: str, listed: Sequence[Dict[str, Any]], replies: Sequence[Dict[str, Any]],
           answers: Sequence[Dict[str, Any]], now: float, background: Sequence[Dict[str, Any]] = ()) -> str:
    """What the tool answers: the models, where the time went and which model did what, the last answers of the chats and of
    the ``background`` jobs, how KAME works."""
    out = ["KAME API Rotation %s, read at %s from the running process." % (
        version, time.strftime("%H:%M:%S", time.localtime(now))), "", *_listed(listed, answers), "", *_replied(replies)]
    out += ["", "Last answers of any chat, the newest first:"]
    for a in list(answers)[:6]:
        out.append("- %s %s" % (time.strftime("%H:%M", time.localtime(a.get("at") or now)), _answer(a)))
    out += ["(none yet)"] if not answers else []
    out += _jobs(background, now)
    return "\n".join(out + ["", HOW_IT_WORKS])


def _listed(listed: Sequence[Dict[str, Any]], answers: Sequence[Dict[str, Any]] = ()) -> List[str]:
    out = ["Models of the user's list, in order:"]
    answered = {a.get("name") or model_name(a.get("model")) for a in answers}
    for n, m in enumerate(listed, 1):
        keys = "%s of %s keys free" % (m["free"], m["keys"]) if m["keys"] else "the user's account, no key of KAME" \
            if m.get("account") else "answers, with no key KAME knows of" if m["name"] in answered else \
            "not asked since KAME started"
        out.append("%d. %s: %s%s" % (n, m["name"], keys, ", overloaded at the provider now" if m["busy"] else
                                     ", overloaded earlier, asked again before it is used" if m["before"] else ""))
    return out if listed else out + ["(none yet)"]


def _replied(replies: Sequence[Dict[str, Any]]) -> List[str]:
    out = ["This chat's last replies, the newest first: where the time went (no token = a bottleneck) and which model did "
           "each thing (this is the record; a model's own idea of its name is not; what is written after this was read is not "
           "here yet, and another model may write it):"]
    for r in replies:
        out.append("- %s: %s in %d step(s), %d request(s): %s waiting for first words (the provider), %s of words arriving, "
                   "%s between steps (your tools and commands)" % (
                       time.strftime("%H:%M", time.localtime(r["ended"])), _secs(r["whole_s"]), r["steps"], r["requests"],
                       _secs(r["silent_s"]), _secs(r["words_s"]), _secs(r["between_s"])))
        out += ["  by " + _who(r["by"])] if r.get("by") else []
    return out if replies else out + ["(no reply measured in this chat yet)"]


def _jobs(background: Sequence[Dict[str, Any]], now: float) -> List[str]:
    out = ["", "Last background jobs (title, memory, summary...), the newest first:"] if background else []
    for a in list(background)[:4]:
        out.append("- %s %s: %s" % (time.strftime("%H:%M", time.localtime(a.get("at") or now)),
                                    a.get("task") or a.get("job") or "job", _answer(a)))
    return out


# -- one subject (1.9.1.8) ----------------------------------------------------------------------------------------------
# ``v`` is what the port knows, every key optional: ``version``, ``now``, ``listed``, ``next``, ``replies``, ``answers``,
# ``background``, ``rows`` (calls.jsonl, both generations, the oldest first: the record that survives a restart), ``conv`` (this
# chat's mark in it), ``changes``, ``lists`` and ``settings`` (``(title, value)``), ``core`` (the decision core, whose own
# numbers the rules quote), ``host``.

_ROLE = {"lead": "first choice", "retry": "asked again", "leg": "a second request, the first was late",
         "fan": "sent beside the first", "probe": "asked to see whether it was back"}
_WON = ("answered", "ok")
_LOST = {"lost": "another spoke first", "empty": "empty answer", "user_stop": "stopped by the user", "cancelled": "stopped"}
_KIND = {"server": "overloaded", "overloaded": "overloaded", "daily": "the day's quota of that key", "timeout": "no sign",
         "rate_limit": "quota per minute", "quota": "quota", "auth": "key not accepted", "connection": "connection dropped"}
_WHY_STEPS = 4
_DAY_S = 24 * 3600.0


def _asked(row: Dict[str, Any]) -> str:
    return model_name(row.get("entry") or row.get("identity") or "?")


def _refusal(row: Dict[str, Any]) -> str:
    """Why this request gave nothing; ``""`` when it answered."""
    if row.get("outcome") in _WON:
        return ""
    return _LOST.get(str(row.get("outcome")), "") or _KIND.get(str(row.get("kind")), str(row.get("kind") or "refused"))


def _steps(v: Dict[str, Any]) -> Tuple[List[List[Dict[str, Any]]], bool]:
    """The answered steps of the conversations, the newest first, and whether they are this chat's alone."""
    calls: "OrderedDict[str, List[Dict[str, Any]]]" = OrderedDict()
    for row in v.get("rows") or ():
        if row.get("entry") and row.get("role") != "aux" and row.get("channel") != "secondary":
            calls.setdefault(str(row.get("call_id")), []).append(row)
    done = [rows for rows in reversed(calls.values()) if any(r.get("outcome") in _WON for r in rows)]
    mine = [rows for rows in done if v.get("conv") and rows[0].get("conv") == str(v["conv"])[:8]]
    return mine or done, bool(mine)


def _stamp(at: Any) -> str:
    return time.strftime("%m-%d %H:%M", time.localtime(float(at or 0.0)))


def _about_now(v: Dict[str, Any]) -> List[str]:
    out = _listed(v.get("listed") or (), v.get("answers") or ())
    return out + ["The next reply begins on %s." % model_name(v["next"])] if v.get("next") else out


def _about_me(v: Dict[str, Any]) -> List[str]:
    replies = v.get("replies") or ()
    if replies:
        return _replied(replies)
    steps, mine = _steps(v)
    by: "OrderedDict[str, int]" = OrderedDict()
    for rows in steps[:20]:
        name = _asked(next(r for r in rows if r.get("outcome") in _WON))
        by[name] = by.get(name, 0) + 1
    return ["No reply measured since the app started. From the record, the last %d steps %s were written by: %s." % (
        min(20, len(steps)), "of this chat" if mine else "of any chat",
        ", ".join("%s (%d)" % x for x in by.items()) or "nobody yet")]


def _about_why(v: Dict[str, Any]) -> List[str]:
    steps, mine = _steps(v)
    out = ["The last answered steps %s, the newest first: who was asked and why that model answered." % (
        "of this chat" if mine else "of any chat (this one has none on record yet)")]
    for rows in steps[:_WHY_STEPS]:
        won = next(r for r in rows if r.get("outcome") in _WON)
        first = won.get("ms_to_first_sign") or won.get("ms_total") or 0
        text = "- %s %s, %s, first word in %s." % (_stamp(won.get("at")), _asked(won), _ROLE.get(str(won.get("role")), "asked"),
                                                  _secs(first / 1000.0))
        passed = next((r["passed"] for r in rows if r.get("passed")), "")
        if passed:
            text += " Not asked first: %s." % "; ".join(model_name(x) for x in passed.split("; "))
        also: "OrderedDict[str, int]" = OrderedDict()
        for r in rows:
            if r is not won:
                what = "%s %s" % (_asked(r), _refusal(r) or "answered too")
                also[what] = also.get(what, 0) + 1
        out.append(text + (" Also asked: %s." % "; ".join(
            what + (" x%d" % n if n > 1 else "") for what, n in also.items()) if also else ""))
    return out if steps else out + ["(none yet)"]


def _of_the_day(v: Dict[str, Any]) -> "Dict[str, List[Dict[str, Any]]]":
    """The requests of the last 24 h, by model, the most asked first."""
    seen: Dict[str, List[Dict[str, Any]]] = {}
    for row in v.get("rows") or ():
        if float(row.get("at") or 0.0) > v["now"] - _DAY_S and row.get("record_type") != "close":
            seen.setdefault(_asked(row), []).append(row)
    return dict(sorted(seen.items(), key=lambda x: -len(x[1])))


def _about_capacity(v: Dict[str, Any]) -> List[str]:
    out = ["Before a long task, what is known of the room left:"]
    keys = {m["name"]: m for m in v.get("listed") or ()}
    day = _of_the_day(v)
    for name in [*keys, *(n for n in day if n not in keys)]:
        rows, m = day.get(name, []), keys.get(name) or {}
        over = len({r.get("key") for r in rows if r.get("kind") == "daily"})
        out.append("- %s: %d requests in 24 h%s%s" % (
            name, len(rows), ", %d key(s) said their day is over" % over if over else "",
            ", %s of %s keys free now" % (m["free"], m["keys"]) if m.get("keys") else ""))
    return out + ["A step of a task is one request or more. A limit is known only when a provider states it or refuses, so this "
                  "is what was used, not what is left."]


def _about_rules(v: Dict[str, Any]) -> List[str]:
    d = v["core"]
    return [
        "How a model is chosen, with the numbers in force:",
        "1. The chat's model is asked first, on a free key. An account or a local server is asked alone, and is left only when it "
        "refuses, never for being slow.",
        "2. When it refuses or is late, the models whose usual first word is %.0f s or less come first, in the user's order; "
        "then the others by speed and by how often they answer. So a quick model at the end of the list may write most steps."
        % d.QUICK_S,
        "3. A model marked Reserve is asked only when the models without the mark cannot answer, or after %.0f s with no word. "
        "After such a reply it starts the next ones for %.0f s (longer while it goes on), with one of the others asked beside it: "
        "they lead again when that one answers within %.0f s." % (d.RESERVE_S, d.SLOW_S[0], d.RESERVE_S),
        "4. A model that answers under %.0f%% of its last requests goes to the end." % (d.SICK_RATE * 100),
        "5. An overloaded model (503) is asked again after %s s, beside a reply, and is back when it answers."
        % ", ".join("%.0f" % s for s in d.PROBE_S),
        "6. The chat's model gives up the first place for %.0f to %.0f s after another beat it by far." % (d.SLOW_S[0], d.SLOW_S[-1]),
        "7. While a reply is silent, other requests may leave beside it, up to %d more on free keys; the first to speak is "
        "the reply. Once its text is on the screen the model changes only if the text stops halfway: its own model has %.0f s "
        "to go on, then another one does." % (d.FAN_COPIES, d.CUT_OWN_S),
        "8. A key refused for its day rests %.0f min and is then asked again: that is how KAME learns that its day is back. The "
        "next key is asked at once." % (min(d.DAILY_COOLDOWN_S, d.MAX_HOLD_S) / 60),
    ]


def _about_setup(v: Dict[str, Any]) -> List[str]:
    out = ["What the user has set (you cannot change it; the user does, in KAME's menu beside the message box: Fallback models "
           "for the lists, Reserve and presets, Settings for the rest):"]
    out += ["- %s: %s" % (title, value) for title, value in v.get("lists") or ()]
    return out + ["Settings: " + "; ".join("%s = %s" % (title, value) for title, value in v.get("settings") or ()) + "."]


def _about_today(v: Dict[str, Any]) -> List[str]:
    out = ["Per model, the last 24 h: requests asked, answered, refused and why, usual first word."]
    for name, rows in _of_the_day(v).items():
        no: Dict[str, int] = {}
        for r in rows:
            if r.get("outcome") not in _WON and r.get("outcome") not in _LOST:
                no[_refusal(r)] = no.get(_refusal(r), 0) + 1
        first = sorted(r["ms_to_first_sign"] for r in rows if r.get("ms_to_first_sign"))
        out.append("- %s: %d asked, %d answered%s%s" % (
            name, len(rows), sum(r.get("outcome") in _WON for r in rows),
            ", refused: " + ", ".join("%d %s" % (n, k) for k, n in sorted(no.items(), key=lambda x: -x[1])[:3]) if no else "",
            ", first word %s" % _secs(first[len(first) // 2] / 1000.0) if first else ""))
    out = out if len(out) > 1 else out + ["(nothing asked)"]
    return out + _jobs(v.get("background") or (), v["now"])


def _about_changes(v: Dict[str, Any]) -> List[str]:
    rows = [r for r in v.get("changes") or () if r.get("detail") or r.get("key")]
    out = ["What changed lately, the newest first (the user or the app, never you). KAME now: %s." % v.get("version")]
    return out + (["- %s %s%s" % (_stamp(r.get("at")), str(r.get("detail") or r.get("key"))[:160],
                                 "" if r.get("ok", True) else " (refused)") for r in reversed(rows[-6:])] or ["(nothing on record)"])


def _about_limits(v: Dict[str, Any]) -> List[str]:
    host = v.get("host") or "the app"
    return [
        "What KAME does not know or do:",
        "- when a provider comes back, or how much of a limit is left: it learns a limit when a provider states it or refuses;",
        "- the limit of an account's plan: it sees the refusal, and the time in it when the provider says one;",
        "- logins: signing in, and changing the account, are %s's; KAME changes keys and models, never a login;" % host,
        "- a model the user picks in a chat, and a change of model %s makes by itself, are %s's;" % (host, host),
        "- what a model is good at: it counts answers and seconds, never quality;",
        "- it keeps names, times and outcomes, never a key or a chat's text, and this tool changes nothing.",
    ]


_TELL = {"now": _about_now, "me": _about_me, "why": _about_why, "capacity": _about_capacity, "rules": _about_rules,
         "setup": _about_setup, "today": _about_today, "changes": _about_changes, "limits": _about_limits}


def about(subject: Any, v: Dict[str, Any]) -> Optional[str]:
    """One subject, or ``None`` for the summary (an unknown word, or none)."""
    tell = _TELL.get(str(subject or "").strip().lower())
    return None if tell is None else "\n".join(tell(v))[:3200]


def lines_of(paths: Sequence[Any], keep: int = 0) -> List[Dict[str, Any]]:
    """The rows of a record's files, the oldest first; an unreadable line or file is left out."""
    out: List[Dict[str, Any]] = []
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                for text in handle:
                    try:
                        row = json.loads(text)
                    except ValueError:
                        continue
                    if isinstance(row, dict):
                        out.append(row)
        except OSError:
            continue
    return out[-keep:]


def _answer(a: Dict[str, Any]) -> str:
    name = str(a.get("name") or a.get("model") or "").removesuffix(":global")
    if a.get("failed"):
        return "%s: no answer, %s" % (name, a.get("reason") or "the request failed")
    said = [name + (" in place of %s" % (a.get("for_name") or a["for"]) if a.get("for") else "")]
    if a.get("first_s") is not None:
        said.append("first word %s" % _secs(a["first_s"]))
    if a.get("total_s") is not None:
        said.append("whole answer %s" % _secs(a["total_s"]))
    if int(a.get("attempts") or 1) > 1:
        said.append("%d requests" % a["attempts"])
    return ", ".join(said)
