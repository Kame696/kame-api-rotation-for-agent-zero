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

import os
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Dict, List, Optional, Sequence

TOOL = "kame_state"
TOOL_WHEN = ("Read-only state of KAME API Rotation, the plugin that chooses the API key and the model of every request here: "
             "models overloaded now, keys free, where the time of the last replies went, which model gave each answer and used "
             "each tool. Use it when the user asks about API keys, quota, which model you are or did what, switches, slow "
             "or stuck replies, or KAME; do not search files or logs for that.")
HOW_IT_WORKS = (
    "How it works: each request goes out on one key of the first model of the user's list that can answer. A key refused "
    "for its quota rests and the next one is asked at once. A model its provider calls overloaded (503) gives way to the "
    "next model of the list, is asked again now and then, and comes back as soon as it answers. While a reply is silent, a "
    "second request may leave beside it and the first to speak is the reply; refused requests count in a key's day on some "
    "providers. KAME does not know when a provider recovers: do not promise a time. The user changes the list and the "
    "settings in KAME's own menu; this tool changes nothing."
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
                 model: str = "") -> None:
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
                        "busy": held and waits and not slow, "before": held and not waits})
    return out


def line(listed: Sequence[Dict[str, Any]], replies: Sequence[Dict[str, Any]], now: float) -> str:
    """What the agent is told with a message, or ``""`` when KAME has nothing to say yet. No key, no promise."""
    if not listed or os.environ.get(LINE_OFF, "").strip().lower() in ("1", "true", "yes", "on"):
        return ""
    main, said = listed[0], []
    if main["keys"]:
        said.append("%s of %s keys free for %s" % (main["free"], main["keys"], main["name"]))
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
        version, time.strftime("%H:%M:%S", time.localtime(now))), "", "Models of the user's list, in order:"]
    answered = {a.get("name") or model_name(a.get("model")) for a in answers}
    for n, m in enumerate(listed, 1):
        keys = "%s of %s keys free" % (m["free"], m["keys"]) if m["keys"] else \
            "answers, with no key KAME knows of" if m["name"] in answered else "not asked since KAME started"
        out.append("%d. %s: %s%s" % (n, m["name"], keys, ", overloaded at the provider now" if m["busy"] else
                                     ", overloaded earlier, asked again before it is used" if m["before"] else ""))
    out += ["(none yet)"] if not listed else []
    out += ["", "This chat's last replies, the newest first: where the time went (no token = a bottleneck) and which model did "
            "each thing (this is the record; a model's own idea of its name is not; what is written after this was read is not "
            "here yet, and another model may write it):"]
    for r in replies:
        out.append("- %s: %s in %d step(s), %d request(s): %s waiting for first words (the provider), %s of words arriving, "
                   "%s between steps (your tools and commands)" % (
                       time.strftime("%H:%M", time.localtime(r["ended"])), _secs(r["whole_s"]), r["steps"], r["requests"],
                       _secs(r["silent_s"]), _secs(r["words_s"]), _secs(r["between_s"])))
        out += ["  by " + _who(r["by"])] if r.get("by") else []
    out += ["(no reply measured in this chat yet)"] if not replies else []
    out += ["", "Last answers of any chat, the newest first:"]
    for a in list(answers)[:6]:
        out.append("- %s %s" % (time.strftime("%H:%M", time.localtime(a.get("at") or now)), _answer(a)))
    out += ["(none yet)"] if not answers else []
    out += ["", "Last background jobs (title, memory, summary...), the newest first:"] if background else []
    for a in list(background)[:4]:
        out.append("- %s %s: %s" % (time.strftime("%H:%M", time.localtime(a.get("at") or now)),
                                    a.get("task") or a.get("job") or "job", _answer(a)))
    return "\n".join(out + ["", HOW_IT_WORKS])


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
