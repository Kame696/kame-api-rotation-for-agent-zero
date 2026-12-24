"""1.9.1.6 in Agent Zero: a key KAME holds is in nothing it writes or says, whatever the key looks like (review of 2026-12-23,
K4, K6, K7 and K11). Every key here is invented. Hermes' twin: test_1_9_1_6_a_key_is_never_told, with the reasons.
"""
from __future__ import annotations

import http.server
import json
import random
import string
import sys
import threading
import types

import pytest

from test_v1_8_2_7_speed_fallback import Refusal, clean  # noqa: F401
import kame_engine as K
import kame_journal as J
import kame_keys as KK

_R = random.Random(1916)


def letters(n, of=string.ascii_letters + string.digits):
    return "".join(_R.choice(of) for _ in range(n))


KEYS = {"fireworks": "fw_" + letters(24), "a gateway's 20": "gw" + letters(18), "letters only": letters(40, string.ascii_letters),
        "z.ai": letters(32, "0123456789abcdef") + "." + letters(16),
        "ollama cloud": letters(32, "0123456789abcdef") + "." + letters(24), "google": "AIzaSy" + letters(33)}
SAY = ["Incorrect API key provided: {k}. You can find it in the console.", "Invalid token '{k}'",
       '{{"error": {{"message": "The key {k} was not found", "code": 401}}}}', "Consumer 'api_key:{k}' has been suspended."]


def left(key, text):
    """The longest piece of the key that is still in the text."""
    return max((n for n in range(6, len(key) + 1) for i in range(len(key) - n + 1) if key[i:i + n] in text), default=0)


@pytest.mark.parametrize("name", list(KEYS))
@pytest.mark.parametrize("words", SAY)
def test_the_exact_key_is_taken_out_of_what_a_provider_said(monkeypatch, tmp_path, name, words):
    monkeypatch.setenv("KAME_DATA_DIR", str(tmp_path))
    key, text = KEYS[name], words.format(k=KEYS[name])
    J.record_refusal(identity="p:m", key=key, exc=Refusal(text, 401, {"error": {"message": text}}), status=401, kind="auth")
    row = "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("refusals*.jsonl"))
    assert row and left(key, row) == 0, row
    assert left(key, json.dumps(J.EVENTS.add("rotation", identity="p:m", key=J.fingerprint(key), detail=text))) == 0
    half = key.split(".")[-1]
    assert left(half, J.redact(f"unknown key {half}")) == 0


def test_what_is_held_is_bounded_and_short_words_are_not():
    for n in range(3000):
        J.hold(f"invented-key-number-{n:06d}")
    J.hold("ollama")
    K._KameWalkEntry("openrouter:meta-llama/llama-3.1-70b-instruct:free", "m", [K._KAME_OWN_KEY], "d", None)
    assert "3.1-70b-instruct:free" in J.redact("llama-3.1-70b-instruct:free is overloaded"), "a model's name is no key"
    assert len(J._HELD) <= J._HELD_MOST and J.redact("ollama is not running") == "ollama is not running"


def test_a_refused_key_is_named_by_its_end_when_it_is_short(clean):  # noqa: F811
    assert K._key_display_auth(KEYS["google"]) == f"{KEYS['google'][:10]}...{KEYS['google'][-4:]}"
    for key in ("k1234567", KEYS["a gateway's 20"], KEYS["fireworks"]):
        assert K._key_display_auth(key) == "..." + key[-4:]


@pytest.fixture
def command(monkeypatch, tmp_path):
    env = tmp_path / ".env"
    env.write_text("", encoding="utf-8")
    dotenv = types.SimpleNamespace(get_dotenv_file_path=lambda: str(env), save_dotenv_value=lambda *a: None)
    package = types.ModuleType("usr.plugins.api_rotation_by_kame")
    package.kame_keys, package.kame_engine = KK, K
    helpers = types.ModuleType("helpers")
    helpers.dotenv = dotenv
    for name, module in (("usr", types.ModuleType("usr")), ("usr.plugins", types.ModuleType("usr.plugins")),
                         ("usr.plugins.api_rotation_by_kame", package), ("helpers", helpers)):
        monkeypatch.setitem(sys.modules, name, module)
    from commands import kame_keys_command
    return lambda typed: json.dumps(kame_keys_command.run({"invocation": {"raw_arguments": typed}}))


@pytest.mark.parametrize("typed", ["{k}", "{k},{k}2", "import {k}", "import google {k}"])
@pytest.mark.parametrize("name", list(KEYS))
def test_a_key_pasted_in_the_wrong_place_is_not_repeated(command, typed, name):
    out = command(typed.format(k=KEYS[name]))
    assert left(KEYS[name].lower(), out.lower()) == 0 and "import" in out.lower() + typed, out


def test_a_key_pasted_into_a_setting_is_not_repeated():
    import kame_settings as S
    for name in ("max_hold_seconds", "rotation_disabled", "model_switch"):
        words = S.parse(name, KEYS["letters only"])[2]
        assert words and left(KEYS["letters only"], words) == 0, words
    for key in KEYS.values():
        assert left(key, S.parse(key, "1")[2]) == 0
    assert S.parse("max_hold_secs", "1")[2].startswith("`max_hold_secs` is not"), "a name typed wrong is said back"


def test_the_key_check_does_not_carry_the_key_to_another_address():
    got = []

    class Asked(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            got.append((self.server is first, self.headers.get("x-goog-api-key")))
            self.send_response(302 if self.server is first else 200)
            if self.server is first:
                self.send_header("Location", f"http://localhost:{second.server_port}/x")
            self.end_headers()

        def log_message(self, *_a):
            pass
    first, second = (http.server.HTTPServer(("127.0.0.1", 0), Asked) for _ in range(2))
    for server in (first, second):
        threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        KK.http_status(f"http://127.0.0.1:{first.server_port}/v1", {"x-goog-api-key": "INVENTED"}, 5)
    finally:
        for server in (first, second):
            server.shutdown()
            server.server_close()
    assert got[0] == (True, "INVENTED") and (False, "INVENTED") not in got, got
