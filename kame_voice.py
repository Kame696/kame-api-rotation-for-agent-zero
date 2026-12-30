"""Agent Zero's voice on the user's own Gemini keys (1.9.1.8; the owner, 2026-12-29: "in Agent Zero too, quick, without
loading the computer").

Agent Zero listens with a local Whisper and speaks with a local Kokoro or Paradee, all on the user's processor. With
"Voice on my Gemini keys" on, the same microphone button and the same speaker go through KAME: the recording or the
sentence is sent to Gemini, a refused key or a silent model is followed by the next (``kame_beside``), and no local model
is loaded. Agent Zero's own screens, its silence settings and its "draft or send" choice stay as they are.

Off by default: with it on, the recording goes to Google. A Whisper the user already has loaded still answers when no key
can; a sentence nobody could speak goes back to Agent Zero, whose browser voice says it.

No key, no audio and no transcript is printed, logged or kept.
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import sys
import threading
import time
import wave

try:
    import httpx
except ImportError:                         # Agent Zero carries it; without it Agent Zero's own voice stays (``_active``)
    httpx = None

LISTEN_MODEL = "gemini-3.5-flash-lite"      # measured 2026-12-29: 2.6 s three times of three, others 16 s or silent
SPEAK_MODELS = ("gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts")
VOICE = "Kore"
#: for a sentence the model would not speak as it is, as in Hermes. `Say: "..."` was read aloud in 14 of 16 sentences
FRAME = "Synthesize speech from the TRANSCRIPT only.\n\n#### TRANSCRIPT\n"
BASE = "https://generativelanguage.googleapis.com/v1beta"
SAMPLE_RATE = 24000
MAX_BYTES = 15 * 1024 * 1024
LISTEN_BUDGET_S, SPEAK_BUDGET_S = 30.0, 60.0
BESIDE_S, BESIDE_PER_S, SPEAK_BESIDE_S = 4.0, 0.1, 6.0
REQUEST_S = 25.0
MOST_OUT = 5                                # 1.9.1.9: of one recording. Three silent ones held every place for 15 s and nothing was asked
PROMPT = ("Transcribe this audio verbatim. Reply with the transcript only, no comments. Write each word in the "
          "language it was spoken in, even when languages are mixed; never translate.")
LISTEN_AT, SPEAK_AT = "plugins._whisper_stt.helpers.runtime", "plugins._kokoro_tts.helpers.runtime"

ON = False
_ENGINE = None                              # kame_engine, given by ``bind``
_REST = {}                                  # (model, key fingerprint) -> monotonic time it rests until
USE = {"listened": 0, "spoken": 0, "refused": 0, "failed": 0, "last_s": 0.0, "model": ""}
_CLIENT = None
_LOCK = threading.Lock()


class VoiceError(RuntimeError):
    """No key could listen or speak now; the text is shown by Agent Zero (never a key)."""


class _NotSpoken(VoiceError):
    """An answer with no sound in it: about the sentence, not the key."""


class _Refusal(Exception):
    """A refusal in the shape the engine's reader takes: status, the response, the provider's words."""

    def __init__(self, response) -> None:
        self.status_code, self.response = response.status_code, response
        try:
            said = str((response.json().get("error") or {}).get("message") or "")
        except Exception:
            said = ""
        self.message = f"Gemini API error (HTTP {response.status_code}): {said[:300]}"
        super().__init__(self.message)


def _http():
    global _CLIENT
    with _LOCK:
        if _CLIENT is None:
            _CLIENT = httpx.Client(timeout=httpx.Timeout(REQUEST_S, connect=10.0))
        return _CLIENT


def _post(model, key, body):
    response = _http().post(f"{BASE}/models/{model}:generateContent", json=body, headers={"x-goog-api-key": key})
    if response.status_code != 200:
        raise _Refusal(response)
    return response.json()


def _keys() -> list:
    return [k for k in dict.fromkeys(_ENGINE._kame_provider_keys("google") or _ENGINE._kame_provider_keys("gemini")) if k]


def _listen_models() -> list:
    """The quick one, then the Gemini models of the user's own list, in its order."""
    names = [LISTEN_MODEL]
    try:
        listed = [_ENGINE._kame_primary_identity()] + [e["identity"] for e in _ENGINE.lane_lists(None)[_ENGINE.LANE_MAIN]]
    except Exception:
        listed = []
    for identity in listed:
        provider, _, rest = str(identity or "").partition(":")
        name = rest.split(":")[0].rsplit("/", 1)[-1]        # 1.9.1.9: the main comes with LiteLLM's route ("gemini/..."): a 404
        if provider in ("google", "gemini") and name.startswith("gemini") and name not in names:
            names.append(name)
    return names


class _Sentence:
    """One recording or sentence: what is asked next (``next_try``) and one request (``ask``)."""

    def __init__(self, models, body, read) -> None:
        self.keys, self.body, self.read = _keys(), body, read
        # refused as overloaded, silent or still out: the next model goes first. The older speech model takes 22 s a
        # sentence, so two keys of the quick one go before it.
        self.busy = {m: 2 * i if models is SPEAK_MODELS else 0 for i, m in enumerate(models)}
        self.quick = None if models is SPEAK_MODELS else models[0]
        self.sent, self.dead, self.said, self.out = set(), set(), "", dict.fromkeys(models, 0)
        if not self.keys:
            raise VoiceError("no Gemini key in Agent Zero's key field for Google")

    def next_try(self, out):
        now = time.monotonic()

        # 1.9.1.9: beside silent requests the quick model goes again, unless one of its own is out or it refused more
        # often than there are silent ones (his recording of 2026-12-30, lost behind three silent models)
        def turn(m):
            return -1 if m == self.quick and not self.out[m] and self.busy[m] <= out > 0 else self.busy[m]

        for model in sorted((m for m in self.busy if m not in self.dead), key=turn):
            for key in sorted(self.keys, key=lambda k: _REST.get((model, _ENGINE._kame_key_fp(k)), 0.0)):
                if (model, key) in self.sent or _REST.get((model, _ENGINE._kame_key_fp(key)), 0.0) > now:
                    continue
                self.sent.add((model, key))
                self.busy[model] += 1
                self.out[model] += 1
                return model, key
        return None

    def ask(self, one):
        model, key = one
        try:
            value = self._read(model, key)
        except Exception as error:  # noqa: BLE001 - every failure asks the next one
            self._refused(model, key, error)
            raise _beside().Refused(str(error)) from None
        finally:
            self.out[model] -= 1
        _REST[(model, _ENGINE._kame_key_fp(key))] = time.monotonic()     # the key used last goes last
        return model, value

    def _read(self, model, key):
        """1.9.1.9: a sentence goes as it is; framed only when the speech model would not speak it. Framed from the start, it
        read the frame aloud in 7 of 25 sentences (his Agent Zero, 2026-12-30)."""
        try:
            return self.read(self._send(model, key))
        except (_NotSpoken, _Refusal) as error:
            if isinstance(error, _Refusal) and not (error.status_code == 400 and "tried to generate text" in error.message):
                raise
            return self.read(_post(model, key, self.body(model, framed=True)))

    def _send(self, model, key):
        try:
            return _post(model, key, self.body(model))
        except _Refusal as error:
            if error.status_code == 400 and "think" in error.message.lower():
                return _post(model, key, self.body(model, thinking=False))
            raise

    def _refused(self, model, key, error) -> None:
        self.said = _ENGINE._KJ.redact(str(error), 300) if _ENGINE._KJ is not None else ""      # Google repeats a refused key
        kind, retry, _named = _ENGINE._kame_kind(error)
        rest = float(_ENGINE._kame_embed_rest_s(kind, retry) or 0.0)
        if getattr(error, "status_code", None) in (400, 404):
            self.dead.add(model)                # about the model or the request, never the key
            rest = 0.0
        elif rest and getattr(error, "status_code", 0) < 500:
            self.busy[model] -= 1               # only this key: the model keeps its place
        _REST[(model, _ENGINE._kame_key_fp(key))] = time.monotonic() + rest
        USE["refused"] += 1
        _ENGINE._kame_event("rotation", f"google:{model}", key=key, reason=f"voice: {str(kind).replace('_', ' ')} - the next one is asked", seconds=rest)


def _beside():
    return _ENGINE._KBES


def _run(models, body, read, budget_s, beside_s, counted):
    one, began = _Sentence(models, body, read), time.monotonic()
    try:
        model, value = _beside().first_answer(one.next_try, one.ask, budget_s, beside_s, most=MOST_OUT if one.quick else _beside().MOST)
    except _beside().Late:
        USE["failed"] += 1
        raise VoiceError("no Gemini key answered in time") from None
    except _beside().NothingLeft:
        USE["failed"] += 1
        raise VoiceError("every Gemini key is resting or refused" + (f": {one.said}" if one.said else "")) from None
    USE[counted] += 1
    USE["last_s"], USE["model"] = round(time.monotonic() - began, 1), model
    return value


# -- listening ---------------------------------------------------------------------------------------------------------------

def _mime(audio) -> str:
    if audio[:4] == b"\x1a\x45\xdf\xa3":
        return "audio/webm"
    if audio[:4] == b"OggS":
        return "audio/ogg"
    if audio[4:8] == b"ftyp":
        return "audio/mp4"
    return "audio/mp3" if audio[:3] == b"ID3" or audio[:2] in (b"\xff\xfb", b"\xff\xf3") else "audio/wav"


def _text_of(answer) -> str:
    candidate = (answer.get("candidates") or [None])[0]
    if candidate is None:
        raise VoiceError("Gemini gave no transcript")
    parts = (candidate.get("content") or {}).get("parts") or []         # none: silence
    return "".join(str(p.get("text") or "") for p in parts if not p.get("thought")).strip()


def listen(audio_b64, language="") -> str:
    """The words of one recording. ``language`` is Agent Zero's own setting; its default, English, is not a hint."""
    audio = base64.b64decode(str(audio_b64).split(",", 1)[-1])
    if len(audio) > MAX_BYTES:
        raise VoiceError("the recording is larger than 15 MB")
    mime, data = _mime(audio), base64.b64encode(audio).decode("ascii")
    tag = str(language or "").strip().lower()
    prompt = PROMPT + (f" The speaker's language is probably {tag}." if tag not in ("", "auto", "en") else "")

    def body(_model, thinking=True):
        config = {"temperature": 0, **({"thinkingConfig": {"thinkingLevel": "minimal"}} if thinking else {})}
        return {"contents": [{"role": "user", "parts": [{"text": prompt}, {"inlineData": {"mimeType": mime, "data": data}}]}],
                "generationConfig": config}

    seconds = len(audio) / (32000.0 if mime == "audio/wav" else 2000.0)
    return _run(_listen_models(), body, _text_of, LISTEN_BUDGET_S, BESIDE_S + min(60.0, seconds) * BESIDE_PER_S, "listened")


# -- speaking ----------------------------------------------------------------------------------------------------------------

def _pcm_of(answer) -> bytes:
    parts = ((answer.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
    sound = b"".join(base64.b64decode(p["inlineData"]["data"]) for p in parts if (p.get("inlineData") or {}).get("data"))
    if not sound:
        raise _NotSpoken("Gemini gave no sound")
    return sound


def speak(text) -> str:
    """One sentence as a WAV file in base64, as Agent Zero's page plays it."""
    def body(_model, thinking=True, framed=False):
        return {"contents": [{"parts": [{"text": FRAME + text if framed else text}]}],
                "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}}}}

    pcm, out = _run(SPEAK_MODELS, body, _pcm_of, SPEAK_BUDGET_S, SPEAK_BESIDE_S, "spoken"), io.BytesIO()
    with wave.open(out, "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(SAMPLE_RATE)
        sound.writeframes(pcm)
    return base64.b64encode(out.getvalue()).decode("ascii")


# -- in the place of Agent Zero's own -------------------------------------------------------------------------------------

def _active() -> bool:
    return bool(ON and httpx is not None and _ENGINE is not None and _beside() is not None and not _ENGINE._KAME_ROTATION_DISABLED and _keys())


def _listen_factory(original, binding):
    async def transcribe(audio_bytes_b64, config=None):
        if not (binding["active"] and _active()):
            return await original(audio_bytes_b64, config)
        runtime = sys.modules.get(LISTEN_AT)
        language = str((config or runtime.get_config()).get("language") or "") if runtime else ""
        try:
            return {"text": await asyncio.to_thread(listen, audio_bytes_b64, language), "language": ""}
        except VoiceError:
            if runtime is not None and runtime.get_loaded_model_name():     # already in memory: it costs nothing more
                return await original(audio_bytes_b64, config)
            raise
    return transcribe


def _speak_factory(original, binding):
    async def synthesize_sentences(sentences, config=None):
        if not (binding["active"] and _active()):
            return await original(sentences, config)
        text = "\n".join(s.strip() for s in sentences if s and s.strip())
        return await asyncio.to_thread(speak, text) if text else ""
    return synthesize_sentences


class _Arrival:
    """Agent Zero loads its voice engines when a page first asks for them: they are bound the moment they load, before the
    first word. Live, 2026-12-29: bound later, the first recording went to the local Whisper (23 s, and English unread)."""

    kame_voice = True

    def find_spec(self, name, path=None, target=None):
        if name not in (LISTEN_AT, SPEAK_AT):
            return None
        for finder in sys.meta_path:
            spec = None if finder is self or not hasattr(finder, "find_spec") else finder.find_spec(name, path, target)
            if spec is not None:
                self._then_bind(spec.loader)
                return spec
        return None

    @staticmethod
    def _then_bind(loader) -> None:
        run = loader.exec_module

        def exec_module(module):
            run(module)
            try:
                bind(_ENGINE)
            except Exception:
                pass
        loader.exec_module = exec_module


def leave() -> None:
    """KAME switched off: nothing more is bound, and what was bound is Agent Zero's own again."""
    sys.meta_path[:] = [f for f in sys.meta_path if not getattr(f, "kame_voice", False)]
    for name in (LISTEN_AT, SPEAK_AT):
        if sys.modules.get(name) is not None and _ENGINE is not None:
            _ENGINE._kame_unbind_owned(sys.modules[name])


def start(engine) -> None:
    leave()
    sys.meta_path.insert(0, _Arrival())
    bind(engine)


def bind(engine) -> list:
    """Stand in for the two local engines Agent Zero has loaded, and no other: importing them here would load Whisper's
    libraries for a user who never speaks."""
    global _ENGINE
    _ENGINE, bound = engine, []
    for name, function, factory in ((LISTEN_AT, "transcribe", _listen_factory), (SPEAK_AT, "synthesize_sentences", _speak_factory)):
        module = sys.modules.get(name)
        if module is None or not callable(getattr(module, function, None)):
            continue
        engine._kame_bind_owned(module, function, factory)
        bound.append(name)
    return bound


def view() -> dict:
    return {"on": ON, "keys": len(_keys()) if _ENGINE is not None else 0, **json.loads(json.dumps(USE))}
