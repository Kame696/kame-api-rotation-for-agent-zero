r"""1.9.1.6 in Agent Zero: the tool call a model wrote with no marks at all is read too.

His chat of 2026-12-21, one step of it sent again on 2026-12-22 (hermes/research/1.9.1.5/tools/call_shapes.py): gemini-helium ended
``MALFORMED_FUNCTION_CALL`` with ``call:code_execution_tool{code:ls -la /a0/usr/ ...,reset:true,runtime:terminal,session:0}``: names
and texts bare, the marks around the text dropped on the way. 1.9.1.5's reader left it, so a finished answer was booked empty
(4 of 66 replies that day, each waiting 1 to 93 s for another request). A text cut in the wrong place would be run as a command, so
it is split only at the arguments Agent Zero itself showed the model for that tool, and left alone at the first doubt.
"""
from __future__ import annotations

import asyncio
import json

import pytest

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401
from test_v1_9_0_7_decide_wiring import vt, world as plain_world  # noqa: F401  (fixtures, by name)
from test_v1_9_1_5_lost_call import Reader, last, said
from test_v1_9_1_5_walk_fan import reply, rows_on, world  # noqa: F401
import kame_engine as K
import kame_quirks as Q

CODE = ("ls -la /a0/usr/ /a0/logs/ /tmp/ 2>/dev/null | head -n 60\necho \"=== LISTENING PORTS ===\"\n"
        "find /a0/usr -maxdepth 3 -not -path '*/chats/*' 2>/dev/null | sort | head -n 40")
BARE = "Malformed function call: call:code_execution_tool{code:%s,reset:true,runtime:terminal,session:0}"
WANT = ("code_execution_tool", {"code": CODE, "reset": True, "runtime": "terminal", "session": 0})
#: Agent Zero's own words for the tool (2.16, plugins/_code_execution/prompts), and one more tool
SHOWN = '''### code_execution_tool
~~~json
{
    "thoughts": ["Need to do..."],
    "tool_name": "code_execution_tool",
    "tool_args": {
        "runtime": "terminal",
        "session": 0,
        "reset": false,
        "code": "apt-get install zip"
    }
}
~~~
### response
{"tool_name": "response", "tool_args": {"text": "Answer", "n": 1}}
{"tool_name": "broken", "tool_args": {"oops"
{"tool_name": "deep", "tool_args": {"value": {"a": 1}, "any": 1}}
{"tool_name": "deep", "tool_args": {"any": "words"}}
'''


def test_the_answer_he_lost_is_read_whole():
    assert Q.lost_call(BARE % CODE, lambda: SHOWN) == WANT


@pytest.mark.parametrize("message, want", [
    ("call:response{text:It is 28 degrees, sunny: go out}", ("response", {"text": "It is 28 degrees, sunny: go out"})),
    ("call:response{text:42 apples,n:2}", ("response", {"text": "42 apples", "n": 2})),
    ("call:response{ n: 2, text: hi }", ("response", {"n": 2, "text": "hi"})),
    ("call:deep{any:7}", ("deep", {"any": 7})), ("call:deep{any:seven}", ("deep", {"any": "seven"})),
    # ``command{a:1,b:2}`` is text: no argument of the tool is named so
    ("call:code_execution_tool{code:f({a:1,b:2}),session:0}", ("code_execution_tool", {"code": "f({a:1,b:2})", "session": 0})),
])
def test_other_calls_with_nothing_marked(message, want):
    assert Q.lost_call(message, lambda: SHOWN) == want


@pytest.mark.parametrize("message", [
    "call:code_execution_tool{code:curl -d '{x:1,session:5}' localhost,session:0}",        # one name in two places
    "call:code_execution_tool{code:curl -d '{x:1,session:5}' localhost,runtime:terminal}",  # a number that is not one
    "call:code_execution_tool{code:ls,timeout:5,session:0}",                                # an argument nobody showed
    "call:code_execution_tool{ls -la,session:0}",                                           # it does not begin with a name
    "call:code_execution_tool{}x", "call:code_execution_tool{code:ls",                      # cut
    "call:nobody_showed_it{code:ls,session:0}", "call:broken{oops:1x}",
    "call:deep{value:{a:<ctrl46>1<ctrl46>x}}",                                              # an object is never read from bare text
])
def test_at_the_first_doubt_it_goes_on_as_it_came(message):
    assert Q.lost_call(message, lambda: SHOWN) is None


def test_the_conversation_is_read_only_for_a_bare_call():
    def never():
        raise AssertionError("asked")

    assert Q.lost_call('call:t{"a": 1}', never) == ("t", {"a": 1})
    assert Q.lost_call("call:t{a:<ctrl46>x<ctrl46>}", never) == ("t", {"a": "x"})
    assert Q.lost_call(BARE % CODE) is None, "with nothing shown, nothing is split"


# ------------------------------------------------------------------------------------------------ the engine
@pytest.fixture
def bound():
    K._kame_bind_owned(Reader, "chunk_parser", K._kame_lost_call_factory)
    yield Reader
    K._kame_unbind_owned(Reader)


@pytest.mark.parametrize("content", [SHOWN, [{"type": "text", "text": SHOWN}]])
def test_the_reply_gets_the_call_agent_zero_asks_for(bound, content):
    asked = K._KameAsked([{"role": "system", "content": content}, {"role": "user", "content": "oi"}])
    token = K._KAME_JSON_REPLY.set(asked)
    try:
        out = bound().chunk_parser(last(message=BARE % CODE))
        assert json.loads(said(out)) == {"tool_name": WANT[0], "tool_args": WANT[1]} and not asked.unread
        kept = bound().chunk_parser(last(message="call:code_execution_tool{secret words 123}"))
        assert said(kept) == "" and asked.unread == "a:a_a_a{a a 0}"
    finally:
        K._KAME_JSON_REPLY.reset(token)


def test_what_stays_unread_leaves_its_shape_in_the_log_and_never_its_words(world, rows_on):  # noqa: F811
    """An answer lost for a form nobody knows: the row says ``lost call`` and the punctuation, so the next form is learnt from it."""
    real, n = world.serve, {"n": 0}

    async def serve(who, key, ctx):
        n["n"] += 1
        if n["n"] == 1:
            world.log.append({"t": world.vt.elapsed(), "who": who, "key": key, "outcome": "empty", "end": None, "cut": None})
            K._KAME_JSON_REPLY.get().unread = Q.call_shape("call:tool[secret words, 'x']")
            await asyncio.sleep(0.5)
            return ("", "")
        return await real(who, key, ctx)
    world.serve = serve
    reply(world)
    rows = rows_on()
    assert [r.get("finish") for r in rows if r["outcome"] == "empty"] == ["lost call a:a[a a, 'a']"]
    assert "secret" not in json.dumps(rows)


def test_the_shape_is_short():
    assert Q.call_shape("x" * 5000) == "a" and len(Q.call_shape("a,1;" * 500)) <= 100
