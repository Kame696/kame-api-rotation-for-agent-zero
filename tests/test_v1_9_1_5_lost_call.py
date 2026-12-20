"""1.9.1.5 in Agent Zero: an answer that came as a tool call Google could not read is read back, not thrown away.

His chat of 2026-12-16, sent again on 2026-12-18: 15 of 15 answers of gemini-4-hydrogen had no text, finish reason
``MALFORMED_FUNCTION_CALL`` and the whole call in ``finishMessage``. LiteLLM 1.104 drops that message (checked with its
own reader: ``hermes/research/1.9.1.5/PHASE1_FINDINGS.md`` E), so every step of that chat waited for other requests.
No LiteLLM here: a reader of the same shape.
"""
from __future__ import annotations

import json
import types

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401
from test_v1_9_0_7_decide_wiring import vt, world as plain_world  # noqa: F401  (fixtures, by name)
from test_v1_9_1_5_walk_fan import reply, world  # noqa: F401
import kame_engine as K
import kame_quirks as Q

ARGS = {"code": "import json\nprint({'a': [1, 2]})", "runtime": "python", "session": 0, "reset": False}
LOST = "Malformed function call: call:code_execution_tool" + json.dumps(ARGS)


class Reader:
    """LiteLLM's ``ModelResponseIterator`` as far as KAME touches it."""
    is_function_call = False

    def chunk_parser(self, chunk):
        return chunk


@pytest.fixture
def reader():
    token = K._KAME_JSON_REPLY.set(True)
    K._kame_bind_owned(Reader, "chunk_parser", K._kame_lost_call_factory)
    yield Reader()
    K._kame_unbind_owned(Reader)
    K._KAME_JSON_REPLY.reset(token)


def last(message=LOST, parts=None, reason="MALFORMED_FUNCTION_CALL"):
    return {"candidates": [{"content": {"parts": parts} if parts else {}, "finishReason": reason, "index": 0,
                            **({"finishMessage": message} if message else {})}],
            "usageMetadata": {"promptTokenCount": 45274}}


def said(chunk):
    cand = chunk["candidates"][0]
    return "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts") or [] if not p.get("thought"))


def test_the_call_is_read_as_the_json_agent_zero_asks_for(reader):
    before = K._KAME_COUNTS["calls_read"]
    out = reader.chunk_parser(last(parts=[{"text": "let me run it", "thought": True}]))
    assert json.loads(said(out)) == {"tool_name": "code_execution_tool", "tool_args": ARGS}
    assert out["candidates"][0]["finishReason"] == "STOP"
    assert out["candidates"][0]["content"]["parts"][0]["thought"], "its thoughts stay"
    assert K._KAME_COUNTS["calls_read"] == before + 1


@pytest.mark.parametrize("message, want", [
    (LOST, ("code_execution_tool", ARGS)),
    ('Malformed function call: call:default_api:response{"text": "It is sunny {today}."}',
     ("response", {"text": "It is sunny {today}."})),
    ('call:server.tool {"q": "line one\nline two"}\n', ("server.tool", {"q": "line one\nline two"})),
    # the model's own writing of a call, keys bare, text between its marks (live 2026-12-19: four lost in one step)
    ("Malformed function call: call:code_execution_tool{code:<ctrl46>print({'a': 1}, \"b\")\nx<ctrl46>,reset:false,session:0}",
     ("code_execution_tool", {"code": "print({'a': 1}, \"b\")\nx", "reset": False, "session": 0})),
    ("call:default_api:t{a:[1,-2.5,<escape>z<escape>],b:{c:null,d:{}},e:[]}", ("t", {"a": [1, -2.5, "z"], "b": {"c": None, "d": {}}, "e": []})),
    ('call:t{a: "x \\"y\\"", "b": true}', ("t", {"a": 'x "y"', "b": True})),
    ("call:t{content: some words nobody marked}", None), ("call:t{code:<ctrl46>cut off", None), ("call:t{a:1} and more", None),
    # the older models' writing: a line of Python
    ("Malformed function call: print(default_api.response(text='hi'))", ("response", {"text": "hi"})),
    ("Malformed function call:\nprint(default_api.read(path='a', n=[1, {'b': None}]))\nprint(default_api.read(path='b'))",
     ("read", {"path": "a", "n": [1, {"b": None}]})),
    ("print(default_api.f(x=open('y')))", None), ("print(28 > 30)", None), ("print(default_api.f('no name'))", None),
    ("Malformed function call: print(default_api.f(", None),
    ('Malformed function call: call:response["hi"]', None),
    ("", None), (None, None), ({"not": "text"}, None)])
def test_only_a_whole_call_is_read(message, want):
    assert Q.lost_call(message) == want


@pytest.mark.parametrize("case", ["words before", "a real call before", "tools were declared", "not the chat",
                                  "nothing to read", "no candidate", "a chunk of another shape"])
def test_everything_else_goes_on_as_it_came(reader, case):
    first, chunk = None, last()
    if case == "words before":
        first = {"candidates": [{"content": {"parts": [{"text": "I will look it up. "}]}}]}
    elif case == "a real call before":
        first = {"candidates": [{"content": {"parts": [{"functionCall": {"name": "x", "args": {}}}]}}]}
    elif case == "tools were declared":
        reader.is_function_call = True
    elif case == "not the chat":
        K._KAME_JSON_REPLY.set(False)
    elif case == "nothing to read":
        chunk = last(message="Malformed function call: call:x{oops")
    elif case == "no candidate":
        chunk = {"usageMetadata": {}}
    elif case == "a chunk of another shape":
        chunk = {"candidates": "none today"}
    if first is not None:
        reader.chunk_parser(first)
    before = json.dumps(chunk)
    assert json.dumps(reader.chunk_parser(chunk)) == before


def test_turned_off_the_reader_is_litellms_own_again(reader):
    K._kame_unbind_owned(Reader)
    chunk = last()
    assert said(reader.chunk_parser(chunk)) == "" and not hasattr(Reader, "_kame_owned_bindings")


def test_only_the_replys_own_chat_is_read(world):
    """The requests of a chat reply carry the mark, whoever is asked; a utility call has none."""
    seen = []
    world.plan["home"] = lambda key, n: seen.append(K._KAME_JSON_REPLY.get()) or ("answer", 1.0)
    reply(world)
    assert seen and all(seen) and K._KAME_JSON_REPLY.get() is False
    del seen[:]
    reply(world, main_chat=False, call_type="Utility")
    assert seen and not any(seen)


def test_a_closed_race_shows_nothing_more():
    """Thoughts were shown and cut, a new race began; a request of the old one still being heard spoke, claimed it and
    wrote on the screen beside the new answer."""
    race = types.SimpleNamespace(tasks={}, winner=None)
    K._kame_walk_close_race(race)
    assert race.winner is not None and not K._KameRace._claim(race, 2)
    race.winner = 1
    K._kame_walk_close_race(race)
    assert race.winner == 1
