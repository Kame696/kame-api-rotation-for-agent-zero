"""What KAME keeps beyond the current process — v1.8.1.2 (A0 port).

The Hermes port has four instruments this one lacked until 1.8.1.0, and each is
ported here with the same contract, the same file names and the same row shape,
so one reader (``tools/a0_expected_gate.py``, the corpus tools) reads both:

``Events``
    The last 150 decisions, newest first: which key was refused and why, which
    key took over, when the pool waited, when a setting changed. A ring in
    memory, never on disk. ``/kame events`` and the status chip read it.

``refusals.jsonl``
    One line per refusal a provider sent: status, type, code, message, body and
    an allowlisted header block, **redacted before it touches disk**. Decides
    nothing. Rotates at 4 MB (``refusals.1.jsonl`` keeps the previous 4 MB).
    Off with ``refusal_recorder_disabled`` / ``KAME_RECORDER_DISABLED``.

``calls.jsonl``
    One line per attempt: durations, outcome, rest, a key fingerprint. No key,
    no prompt, no answer text. Rotates at 2 MB (``calls.1.jsonl`` keeps the
    previous 2 MB). Off with ``call_timings_disabled`` /
    ``KAME_CALL_TIMINGS_DISABLED``.

Both logs rotate instead of stopping (1.8.2.9): until 1.8.2.8 a log that reached
its ceiling went quiet without a word. Now the current file and ONE previous
generation are kept, the disk total is what it was, and every rotation and every
failure prints one console line.

``pool-health.json``
    Holds that survive restarting Agent Zero. Keyed by a hash of the key, never
    the key. A hold read back is never longer than the ceiling allows, and a
    file that is missing, half-written or not this shape reads as "nothing
    known" — memory only, exactly as before 1.8.1.0. Off with
    ``share_pool_health: false`` / ``KAME_SHARE_POOL_HEALTH=0``.

Where the files live: ``usr/plugin-data/api_rotation_by_kame/`` — outside the
plugin directory, because the Plugin Hub updates that directory with
``git pull`` and a data file inside it would be a local change in the way of
every update. ``KAME_DATA_DIR`` overrides it (tests use this).

Framework-free and never raises: every public function sits under
``except Exception``. Writing evidence is never worth the price of a turn.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

PLUGIN_NAME = "api_rotation_by_kame"
REFUSALS_FILE = "refusals.jsonl"
CALLS_FILE = "calls.jsonl"
CHANGES_FILE = "settings-changes.jsonl"
HEALTH_FILE = "pool-health.json"
#: 1.8.2.9: the size at which a log rotates. Current + one previous generation
#: are kept, so the disk total is the old 8 MB / 4 MB.
REFUSALS_CEILING = 4 * 1024 * 1024
CALLS_CEILING = 2 * 1024 * 1024
#: The size is looked at on the first write after start and then every this many.
_CHECK_EVERY = 64

# Switches. Set by the engine's setters; read on every write.
RECORDER_ON = True
TIMINGS_ON = True
SHARE_HEALTH_ON = True


# ---------------------------------------------------------------------------
# Where
# ---------------------------------------------------------------------------
def data_dir() -> Optional[Path]:
    """``usr/plugin-data/api_rotation_by_kame``, or None when it cannot be named.

    The plugin sits at ``<a0>/usr/plugins/api_rotation_by_kame``; ``usr`` is two
    levels up. Anywhere else (a test, a copy on a desktop) there is no Agent
    Zero to write beside, and None means "write nothing".
    """
    try:
        override = os.environ.get("KAME_DATA_DIR", "").strip()
        if override:
            return Path(override)
        here = Path(__file__).resolve().parent
        if here.parent.name == "plugins" and here.parent.parent.name == "usr":
            return here.parent.parent / "plugin-data" / PLUGIN_NAME
    except Exception:
        pass
    return None


def _path(name: str) -> Optional[Path]:
    folder = data_dir()
    if folder is None:
        return None
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except Exception:
        return None
    return folder / name


def fingerprint(key: str) -> str:
    """The same 6-character id the logs and the chip already show."""
    if not key:
        return "------"
    hold(key)
    return "k" + hashlib.sha256(key.encode("utf-8", errors="replace")).hexdigest()[:5]


def _long_hash(key: str) -> str:
    """A longer hash for the health file: six characters collide across pools."""
    hold(key)
    return hashlib.sha256(("kame:" + (key or "")).encode("utf-8", errors="replace")).hexdigest()[:16]


# ---------------------------------------------------------------------------
# Redaction — port of Hermes core/redact.py and recorder._redact
# ---------------------------------------------------------------------------
_PREFIXED = re.compile(
    r"\b("
    r"AIzaSy[A-Za-z0-9_\-]{4,}"
    r"|sk-[A-Za-z0-9_\-*]{4,}"
    r"|nvapi-[A-Za-z0-9_\-*]{4,}"
    r"|gsk_[A-Za-z0-9_\-*]{4,}"
    r"|xai-[A-Za-z0-9_\-*]{4,}"
    r"|hf_[A-Za-z0-9_\-*]{4,}"
    r"|glpat-[A-Za-z0-9_\-*]{4,}"
    r"|Bearer\s+[A-Za-z0-9._\-]{8,}"
    r")",
    re.I,
)
_LONG_TOKEN = re.compile(
    # quotaId is provider evidence, not an opaque credential. Prefix/field
    # redaction still runs first, even inside this field.
    r'''(?P<quota>["']?\bquotaId["']?\s*[:=]\s*(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,;}]+))'''
    r"|\b(?=[A-Za-z0-9_\-]*\d)[A-Za-z0-9_\-]{32,}\b",
    re.I,
)
#: 1.8.1.4, as in the Hermes port: a credential in a URL query parameter
#: (Google's ?key=, and api_key/token elsewhere) is a secret by position.
_QUERY_SECRET = re.compile(
    r"([?&](?:key|api[_-]?key|apikey|access[_-]?token|token|auth)=)[^&\s#\"'<>]+",
    re.I,
)
# 1.8.1.4: `x-api-key` / `x-goog-api-key` are header names that carry the key
# itself; the lookbehind below kept them out when they appeared as JSON fields.
_SECRET_FIELD = re.compile(
    r'''((?<![\w-])["']?(?:(?:x-(?:goog-)?)?api[_-]?key|authorization|access[_-]?token|refresh[_-]?token'''
    r'''|secret|password|token|bearer)["']?\s*[:=]\s*)'''
    r'''(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|(?:Bearer[ \t]+)?[^\s,;&}\]"']+)''',
    re.I,
)
_KEY = re.compile(r"\b(?:AIza|sk-|nvapi-|gsk_|xai-|sk-ant-|hf_)[A-Za-z0-9_\-]{12,}", re.I)
_KEY_FIELD = re.compile(
    r"((?:api[_-]?key|access[_-]?token|authorization|bearer|secret)\s*[=:\"']{1,3}\s*)"
    r"([^\s,;&\"']{8,})",
    re.I,
)


#: 1.9.1.6, as in Hermes' core/redact.py: the keys KAME asks with, and each part of one written in two (``id.secret``): a
#: provider that repeats one leaves nothing of it, whatever its shape. In memory only, the newest ones.
_HELD: Dict[str, None] = {}
_HELD_MOST = 1024
_HELD_SHORTEST = 12


def hold(key: Any) -> None:
    """Take this exact key out of everything ``redact`` sees from now on (both ways KAME names a key call it). Never raises."""
    whole = str(key or "")
    if whole.startswith("own:"):
        return          # Agent Zero's own key, named by its model (``_KameWalkEntry``): no key, and its name is to be read
    for part in (whole, *whole.split(".")):
        if len(part) >= _HELD_SHORTEST and part not in _HELD:
            for oldest in tuple(_HELD)[:len(_HELD) + 1 - _HELD_MOST] if len(_HELD) >= _HELD_MOST else ():
                _HELD.pop(oldest, None)
            _HELD[part] = None


def _without_held(raw: str) -> str:
    for part in tuple(_HELD):
        if part in raw:
            raw = raw.replace(part, "[redacted]")
    return raw


def redact(text: Any, limit: int = 600) -> str:
    """Scrub a payload of anything shaped like a credential, then bound it."""
    try:
        if text is None:
            return ""
        # 1.8.1.2: the same shapes as Hermes' core/redact.py, so both ports'
        # refusals.jsonl read alike: containers as JSON, bytes decoded, any
        # other object by str() — never JSON-quoted.
        if isinstance(text, (bytes, bytearray)):
            text = bytes(text).decode("utf-8", "replace")
        if isinstance(text, (dict, list, tuple)):
            raw = json.dumps(text, ensure_ascii=False, default=str)
        else:
            raw = text if isinstance(text, str) else str(text)
        if raw.lstrip().startswith(("{", "[")):
            try:
                raw = json.dumps(_scrub_fields(json.loads(raw)), ensure_ascii=False, default=str)
            except (ValueError, TypeError):
                pass
        raw = _QUERY_SECRET.sub(lambda m: m.group(1) + "[redacted]", _without_held(raw))
        raw = _SECRET_FIELD.sub(r'\1"[redacted]"', raw)
        raw = re.sub(r"\bBearer[ \t]+[^\s,;\"'}\]]+", "Bearer [redacted]", raw, flags=re.I)
        raw = _KEY.sub("[redacted]", raw)
        raw = _PREFIXED.sub("[redacted]", raw)
        raw = _LONG_TOKEN.sub(lambda m: m.group(0) if m.group("quota") else "[redacted]", raw)
        raw = raw.strip()
        if limit and len(raw) > limit:
            return raw[:limit].rstrip() + " …"
        return raw
    except Exception:
        return ""


def _redact_corpus(text: str) -> str:
    """Use the same credential scrubber for events and disk evidence."""
    return redact(text, limit=0)


def _scrub_fields(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): "[redacted]" if re.fullmatch(
            r"api[_-]?key|authorization|access[_-]?token|refresh[_-]?token|secret|password|token|cookie|set-cookie",
            str(k), re.I) else _scrub_fields(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_scrub_fields(v) for v in value]
    if isinstance(value, str):
        return redact(value, limit=0)
    return value


# ---------------------------------------------------------------------------
# Events — port of Hermes core/events.py
# ---------------------------------------------------------------------------
MAX_EVENTS = 150
ROTATION = "rotation"
SWITCH = "switch"
QUARANTINE = "quarantine"
INVALID_KEY = "invalid_key"
DENIED_MODEL = "denied_model"
STORM = "storm"
STREAM_DROP = "stream_drop"
WAIT = "wait"
RECOVERY = "recovery"
SURFACED = "surfaced"
SETTING = "setting"
#: 1.8.2.7: KAME answered with the next model of its own fallback list.
MODEL_SWITCH = "model_switch"
#: 1.8.2.7: a backup request (a slow first word) or keys asked together (a dry pool).
BACKUP = "backup"
#: 1.8.2.9: a background job used up its budget and was stopped (its keys are kept for the chat).
GAVE_UP = "gave_up"
#: 1.8.3.0: an answer that was cut short was continued on another key and joined back up.
STITCH = "stitch"
#: 1.8.4.0: a model refused the provider's prompt cache and is sent without it for 30 days.
CACHE_OFF = "cache_off"
#: 1.9.0.5: every key rested on a label, so the pending request was sent to one of them again.
RETEST = "retest"
_KINDS = frozenset({ROTATION, SWITCH, QUARANTINE, INVALID_KEY, DENIED_MODEL,
                    STORM, STREAM_DROP, WAIT, RECOVERY, SURFACED, SETTING,
                    MODEL_SWITCH, BACKUP, GAVE_UP, STITCH, CACHE_OFF, RETEST})
GOOD_KINDS = frozenset({SWITCH, RECOVERY, WAIT, SETTING, MODEL_SWITCH, BACKUP, STITCH, CACHE_OFF, RETEST})
#: 1.8.2.7: which job an event belongs to. `chat` is the conversation; the
#: others are Agent Zero's background calls (memory, titles, summaries).
JOBS = ("chat", "utility", "compress", "")


class Events:
    """A fixed-size, thread-safe record of what the carousel decided."""

    def __init__(self, limit: int = MAX_EVENTS) -> None:
        self._lock = threading.Lock()
        self._items: Deque[Dict[str, Any]] = deque(maxlen=max(1, int(limit)))
        self._seq = 0

    def add(self, kind: str, *, identity: str = "", key: str = "",
            reason: str = "", code: Optional[int] = None,
            seconds: Optional[float] = None, at: Optional[float] = None,
            detail: str = "", sized_by: str = "", job: str = "", task: str = "",
            error_type: str = "") -> Dict[str, Any]:
        """Record one event. ``key`` must already be a fingerprint; it is
        truncated anyway, so a raw key passed by mistake is useless, not leaked.
        """
        try:
            row = {
                "seq": 0,
                "at": float(time.time() if at is None else at),
                "kind": str(kind if kind in _KINDS else ROTATION),
                "identity": str(identity or ""),
                "key": str(key or "")[:8],
                # 1.8.4.3: 200, not 120 - the sentences of a rescue and of a busy retry name two models and would
                # be cut in the middle of "the first to answer is shown"
                "reason": str(reason or "")[:200],
                "code": int(code) if isinstance(code, int) and not isinstance(code, bool) else None,
                "seconds": round(float(seconds), 1) if seconds is not None else None,
                "detail": redact(detail) if detail else "",
                "sized_by": str(sized_by or "")[:24],
                "job": str(job) if job in JOBS else "",
                # 1.8.3.0: which background job (title_generation, compression ...) made the call
                "task": str(task or "")[:40],
            }
            # 1.9.0.3 (C1): the class name of the error a ``surfaced`` row carries ("NotFoundError"), so a row the
            # provider sent no text with can still be read. Only on the rows that have one.
            if error_type:
                row["error_type"] = str(error_type)[:60]
        except Exception:
            return {}
        with self._lock:
            self._seq += 1
            row["seq"] = self._seq
            self._items.append(row)
            return dict(row)

    def recent(self, limit: int = MAX_EVENTS) -> List[Dict[str, Any]]:
        with self._lock:
            rows = list(self._items)
        rows.reverse()
        return rows[: max(0, int(limit))]

    def clear(self) -> None:
        with self._lock:
            self._items.clear()

    @property
    def total(self) -> int:
        with self._lock:
            return self._seq


EVENTS = Events()


# ---------------------------------------------------------------------------
# refusals.jsonl — port of Hermes recorder.py
# ---------------------------------------------------------------------------
_HEADER_ALLOW = re.compile(
    r"^(?:retry-after(?:-ms)?|date|(?:x-)?request-id|.*(?:rate-?limit|quota|usage)[a-z0-9\-]*)$",
    re.I,
)
_HEADER_DENY_MARKERS = ("authorization", "api-key", "apikey", "cookie", "secret",
                        "credential", "password", "bearer")
_OPAQUE_VALUE = re.compile(r"^[A-Za-z0-9_\-\.]{40,}$")
_HEX_TOKEN = re.compile(r"^[0-9a-f]{24,}$", re.I)
_ADDRESS = re.compile(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}")


def _safe_attr(obj: Any, name: str) -> Any:
    try:
        return getattr(obj, name, None)
    except Exception:
        return None


def _raw_headers(error: Any) -> Any:
    headers = _safe_attr(error, "headers")
    if headers is None:
        headers = _safe_attr(error, "response_headers")
    if headers is None:
        response = _safe_attr(error, "response")
        if response is not None:
            headers = _safe_attr(response, "headers")
    return headers


def _header_items(headers: Any) -> List[Tuple[str, Any]]:
    if headers is None:
        return []
    try:
        if hasattr(headers, "items"):
            return [(str(k), v) for k, v in headers.items()]
        if isinstance(headers, (list, tuple)):
            return [(str(k), v) for k, v in headers if k is not None]
    except Exception:
        return []
    return []


def safe_headers(headers: Any) -> Dict[str, str]:
    """Allowlist first, deny second, cap last — as on Hermes."""
    kept: Dict[str, str] = {}
    for name, value in _header_items(headers):
        if len(kept) >= 20:
            break
        clean = str(name or "").strip()[:80]
        if not clean or not _HEADER_ALLOW.match(clean):
            continue
        lowered = clean.lower()
        text = str(value if value is not None else "")
        stripped = text.strip()
        if (any(m in lowered for m in _HEADER_DENY_MARKERS) or _KEY.search(text)
                or _OPAQUE_VALUE.match(stripped) or _HEX_TOKEN.match(stripped)
                or _ADDRESS.search(stripped)):
            continue
        kept[lowered] = _redact_corpus(text)[:200]
    return kept


def _safe_text(value: Any, limit: int = 20000) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        try:
            value = json.dumps(value, ensure_ascii=False, default=str)
        except Exception:
            value = str(value)
    return _redact_corpus(str(value))[:limit]


_APPEND_LOCK = threading.Lock()
_WRITES: Dict[str, int] = {}
#: What is already failing, so a failure that repeats on every row is said once.
_FAILING: set = set()
_BLOCKED: set = set()       # logs past twice their ceiling that could not be rotated (review L3)


def previous_name(name: str) -> str:
    """``calls.jsonl`` -> ``calls.1.jsonl``: the one previous generation of a log."""
    stem, dot, ext = name.rpartition(".")
    return f"{stem}.1.{ext}" if dot else f"{name}.1"


def generations(name: str) -> List[Path]:
    """The files that hold ``name``'s rows and exist, OLDEST FIRST.

    Every reader (``first_word_history``, ``tools/speed.py``) goes through this, so
    none of them can miss the rows a rotation moved to the previous generation.
    """
    found: List[Path] = []
    for each in (previous_name(name), name):
        path = _path(each)
        try:
            if path is not None and path.is_file():
                found.append(path)
        except OSError:
            pass
    return found


def _say(line: str) -> None:
    """One console line. Never raises."""
    try:
        print(f"[KAME] {line}", flush=True)
    except Exception:
        pass


def _failed(name: str, what: str, exc: BaseException) -> None:
    """Say a failure once; it is said again only after the thing worked in between."""
    token = f"{name}:{what}"
    if token in _FAILING:
        return
    _FAILING.add(token)
    detail = (f"{type(exc).__name__}: {exc}")[:160]
    _say(f"{name} could not {what} ({detail})")


def _rotate_if_full(name: str, path: Path, ceiling: int) -> bool:
    """Move a full log to its previous generation. False when it is past twice its
    ceiling and could not be rotated: that row is dropped, the disk stays bounded."""
    try:
        size = path.stat().st_size
    except OSError:
        return True              # not there yet
    if size < ceiling:
        return True
    try:
        os.replace(str(path), str(path.with_name(previous_name(name))))
    except Exception as exc:
        _failed(name, "rotate", exc)
        return size < 2 * ceiling
    _FAILING.discard(f"{name}:rotate")
    _say(f"{name} rotated ({size / (1024 * 1024):.1f} MB)")
    return True


def _append(name: str, ceiling: int, row: Dict[str, Any]) -> bool:
    """Append one JSON line, rotating first when the file has reached ``ceiling``.

    The size is looked at on the first write after start and then every
    ``_CHECK_EVERY`` writes, so a row costs one ``open`` and no ``stat``. False only
    when nothing could be written (no data directory, a failed write, or a log that
    cannot be rotated and has grown to twice its ceiling); the reason was said on
    the console, once.
    """
    path = _path(name)
    if path is None:
        return False
    with _APPEND_LOCK:
        count = _WRITES.get(name, 0)
        _WRITES[name] = count + 1
        # review L3: a log that could not be rotated past twice its ceiling is looked at on every
        # write until a rotation works again, so the 63 writes between two checks cannot grow it
        if count % _CHECK_EVERY == 0 or name in _BLOCKED:
            if not _rotate_if_full(name, path, ceiling):
                _BLOCKED.add(name)
                return False
            _BLOCKED.discard(name)
        try:
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        except Exception as exc:
            _failed(name, "write", exc)
            return False
        _FAILING.discard(f"{name}:write")
    return True


def record_refusal(*, identity: str = "", key: str = "", exc: Any = None,
                   status: Any = None, message: str = "", body: Any = None,
                   kind: str = "", rest: Optional[float] = None,
                   sized_by: str = "") -> None:
    """Write one refusal down. Decides nothing, never raises."""
    try:
        if not RECORDER_ON:
            return
        hold(key)
        provider, _, model = str(identity or "").partition(":")
        row: Dict[str, Any] = {
            "at": round(time.time(), 3),
            "provider": _safe_text(provider, 256),
            "model": _safe_text(model, 256),
            "status": status if isinstance(status, int) and not isinstance(status, bool) else None,
            "type": type(exc).__name__ if exc is not None else "",
            "code": _safe_text(_safe_attr(exc, "code"), 256) if exc is not None else "",
            "message": _safe_text(message or (str(exc) if exc is not None else "")),
            "body": _safe_text(body if body is not None else _safe_attr(exc, "body")),
            "response": "",
            "host": "agent-zero",
            "key": fingerprint(key),
            "kind": str(kind or ""),
            "rest_s": round(float(rest), 1) if rest is not None else None,
            "sized_by": str(sized_by or ""),
        }
        headers = safe_headers(_raw_headers(exc))
        if headers:
            row["headers"] = headers
        _append(REFUSALS_FILE, REFUSALS_CEILING, row)
    except Exception:
        pass


def _ms(seconds: Optional[float]) -> Optional[int]:
    if seconds is None:
        return None
    try:
        value = float(seconds)
    except (TypeError, ValueError):
        return None
    if value != value or value < 0:
        return None
    return int(round(value * 1000.0))


#: 1.8.2.7 (Hermes 1.8.2.5 `timings.first_word_history`): what the backup
#: trigger is seeded from after a restart.
HISTORY_PER_IDENTITY = 200
HISTORY_MAX_AGE_S = 7 * 24 * 3600.0


def first_word_history(now: Optional[float] = None) -> Dict[str, List[float]]:
    """``{identity: [seconds to the first sign, oldest first]}`` from calls.jsonl.

    Answered attempts only (``outcome == "ok"``), the last
    ``HISTORY_PER_IDENTITY`` per model, none older than ``HISTORY_MAX_AGE_S``.
    Reads only; any failure returns what was read so far (usually nothing).
    """
    now = time.time() if now is None else now
    out: Dict[str, Deque[float]] = {}
    # 1.8.2.9: the previous generation first, so "oldest first" holds across a rotation.
    for path in generations(CALLS_FILE):
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if row.get("outcome") != "ok":
                        continue
                    if row.get("channel") == "secondary":
                        continue   # 1.8.2.9: a background job's first word says nothing about the chat's
                    if row.get("rescued") is True:
                        # 1.8.4.3: a rescue answered. The row's first sign is what the user first saw (the
                        # quiet leg's thoughts), and that leg may be another model's: not this identity's.
                        continue
                    ms = row.get("ms_to_first_sign") or row.get("ms_to_first_text")
                    at = row.get("at")
                    identity = row.get("identity")
                    if not identity or not isinstance(ms, (int, float)) or ms <= 0:
                        continue
                    if isinstance(at, (int, float)) and now - at > HISTORY_MAX_AGE_S:
                        continue
                    out.setdefault(identity, deque(maxlen=HISTORY_PER_IDENTITY)).append(ms / 1000.0)
        except OSError:
            continue
    return {identity: list(samples) for identity, samples in out.items()}


def quiet_history(now: Optional[float] = None) -> Dict[str, List[float]]:
    """``{identity: [longest quiet in seconds, oldest first]}`` from calls.jsonl (1.8.4.3, A4).

    The twin of :func:`first_word_history` for the rows a watched reply wrote (``ms_longest_quiet``), so the
    quiet bound a model has learned survives a restart. Answered chat rows only, the same window and cap per
    model. Reads only; any failure returns what was read so far."""
    now = time.time() if now is None else now
    out: Dict[str, Deque[float]] = {}
    for path in generations(CALLS_FILE):
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if row.get("outcome") != "ok" or row.get("channel") == "secondary":
                        continue
                    ms = row.get("ms_longest_quiet")
                    at = row.get("at")
                    identity = row.get("identity")
                    if not identity or not isinstance(ms, (int, float)) or isinstance(ms, bool) or ms <= 0:
                        continue
                    if isinstance(at, (int, float)) and now - at > HISTORY_MAX_AGE_S:
                        continue
                    out.setdefault(identity, deque(maxlen=HISTORY_PER_IDENTITY)).append(ms / 1000.0)
        except OSError:
            continue
    return {identity: list(samples) for identity, samples in out.items()}


#: 1.9.1.1 K4: the usage fields a row may carry (Hermes ``timings.USAGE_FIELDS``, same names).
USAGE_FIELDS = ("tokens_in", "tokens_cached", "tokens_thought", "tokens_out", "finish")


def _field(obj: Any, name: str) -> Any:
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj.get(name)
    return getattr(obj, name, None)


def _count(value: Any) -> Optional[int]:
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0 else None


def _put_usage(row: Dict[str, Any], usage: Optional[Dict[str, Any]]) -> None:
    """K4: the known usage fields into ``row``; anything else (never text) is left out."""
    for name, value in (usage or {}).items():
        if name in USAGE_FIELDS and value is not None:
            row[name] = value


def usage_fields(payload: Any) -> Dict[str, Any]:
    """1.9.1.1 K4: the usage an answer carries: Agent Zero's ``LLMResult`` (``usage`` dict, ``finish_reason``) or an
    OpenAI-shaped chunk/answer (``usage.prompt_tokens``, ``prompt_tokens_details.cached_tokens``,
    ``completion_tokens_details.reasoning_tokens``, ``completion_tokens``, ``choices[0].finish_reason``). Only the
    fields it has; never raises."""
    out: Dict[str, Any] = {}
    try:
        usage = _field(payload, "usage")
        if usage is not None:
            for name, value in (
                    ("tokens_in", _field(usage, "prompt_tokens")),
                    ("tokens_cached", _field(_field(usage, "prompt_tokens_details"), "cached_tokens")),
                    ("tokens_thought", _field(_field(usage, "completion_tokens_details"), "reasoning_tokens")),
                    ("tokens_out", _field(usage, "completion_tokens"))):
                n = _count(value)
                if n is not None:
                    out[name] = n
        reason = _field(payload, "finish_reason")
        if not reason:
            choices = _field(payload, "choices") or []
            reason = _field(choices[0], "finish_reason") if choices else None
        if isinstance(reason, str) and reason:
            out["finish"] = reason[:24]
    except Exception:
        pass
    return out


def record_call(*, identity: str = "", key: str = "", attempt: int = 0,
                outcome: str = "", kind: str = "", status: Any = None,
                started_at: Optional[float] = None, ended_at: Optional[float] = None,
                first_sign_at: Optional[float] = None,
                first_text_at: Optional[float] = None,
                elapsed_before_s: Optional[float] = None,
                pool_waited_before_s: Optional[float] = None,
                rest_s: Optional[float] = None, rest_source: str = "",
                call_id: str = "", channel: str = "main", task: str = "chat",
                longest_quiet_s: Optional[float] = None, rescued: bool = False,
                rescues_asked: int = 0, record_type: str = "", role: str = "", entry: str = "",
                conv: str = "", bucket: str = "", usage: Optional[Dict[str, Any]] = None, passed: str = "") -> None:
    """One attempt, as durations. Never a key, a prompt or an answer.

    1.8.2.9: ``channel`` is ``main`` (the conversation) or ``secondary`` (a background job of Agent
    Zero), and ``task`` names the job (``chat`` for the conversation).

    1.9.0.7 (A4 = Hermes H9): every request of a call writes one row when it ends - the lead, each leg, a probe, a
    retry. Additive fields, written only when known: ``role`` (lead, leg, probe, retry; ``aux`` for a background
    job), ``entry`` (the model asked), ``conv`` (8 hex of the conversation) and ``bucket`` (its quota bucket). The
    fields every row had keep their values; a leg that lost is ``lost``, one closed by the user's stop
    ``user_stop``."""
    try:
        if not TIMINGS_ON:
            return
        start = started_at if started_at is not None else ended_at
        row: Dict[str, Any] = {
            "at": round(time.time(), 3),
            "host": "agent-zero",
            "call": str(call_id or ""),
            "identity": str(identity or ""),
            "key": fingerprint(key) if key else "",
            "attempt": int(attempt or 0),
            "channel": "secondary" if channel == "secondary" else "main",
            "task": str(task or ("chat" if channel != "secondary" else "utility"))[:40],
            "outcome": str(outcome or ""),
            "kind": str(kind or ""),
            "status": status if isinstance(status, int) and not isinstance(status, bool) else None,
            "ms_to_first_sign": _ms(first_sign_at - start) if (first_sign_at and start) else None,
            "ms_to_first_text": _ms(first_text_at - start) if (first_text_at and start) else None,
            "ms_total": _ms(ended_at - start) if (ended_at and start) else None,
            "ms_elapsed_before": _ms(elapsed_before_s),
            "ms_pool_waited_before": _ms(pool_waited_before_s),
        }
        if rest_s is not None:
            row["rest_s"] = round(float(rest_s), 1)
            if rest_source:
                row["rest_source"] = str(rest_source)
        # 1.8.4.3 (A4): only a watched reply has these. ``ms_longest_quiet`` is the answering leg's longest
        # quiet before its first visible token, ``rescued`` that another leg answered a reply that stopped
        # mid-thought, ``rescues_asked`` how many rescue legs (0-2) were asked, so waste can be counted.
        if longest_quiet_s is not None or rescued:
            row["ms_longest_quiet"] = _ms(longest_quiet_s)
            row["rescued"] = bool(rescued)
        if isinstance(rescues_asked, int) and not isinstance(rescues_asked, bool) and rescues_asked > 0:
            row["rescues_asked"] = int(rescues_asked)
        if record_type:
            # 1.9.0.2 (H5 parity): ``close`` - the one row of a call that ended without an answer.
            row["record_type"] = str(record_type)[:24]
        # ``passed`` (1.9.1.8): the models before the one that began the reply, and why
        for name, value, most in (("role", role, 12), ("entry", entry, 120), ("conv", conv, 8), ("bucket", bucket, 120),
                                  ("passed", passed, 400)):
            if value:
                row[name] = str(value)[:most]
        # 1.9.1.1 K4 (= Hermes timings): what the provider said the request was, only when it said it
        _put_usage(row, usage)
        _append(CALLS_FILE, CALLS_CEILING, row)
    except Exception:
        pass


def files(name: str) -> List[Path]:
    """The files that hold this log's rows and exist, the oldest first (1.9.1.8, for the agent's tool)."""
    path = _path(name)
    if path is None:
        return []
    return [p for p in (path.with_name(name.replace(".jsonl", ".1.jsonl")), path) if p.is_file()]


def record_change(what: str) -> None:
    """1.9.1.8 (= Hermes' settings-changes.jsonl): one setting the user changed, so it is still known after a restart."""
    try:
        _append(CHANGES_FILE, 1024 * 1024, {"at": time.time(), "detail": str(what)[:400], "ok": True})
    except Exception:
        pass


# ---------------------------------------------------------------------------
# pool-health.json — holds that survive a restart
# ---------------------------------------------------------------------------
_HEALTH_LOCK = threading.Lock()
_HEALTH_IO_LOCK = threading.Lock()      # 1.9.0.6 (0019 A1): one disk writer; never taken while _HEALTH_LOCK is held
_HEALTH: Dict[str, Dict[str, Dict[str, Any]]] = {}
_ACCOUNT_HEALTH: Dict[str, Dict[str, Dict[str, Any]]] = {}
_HEALTH_LOADED = False
_HEALTH_DIRTY = False
_HEALTH_LAST_WRITE = 0.0
_HEALTH_WRITE_EVERY_S = 1.0
_HEALTH_MAX_ENTRIES = 4096
_HEALTH_SCHEMA = 2


class ForgetHoldsResult(int):
    """Integer-compatible reset count with persistence status attached."""

    def __new__(cls, value: int, persistence_ok: bool = True, error: str = ""):
        result = int.__new__(cls, int(value))
        result.persistence_ok = bool(persistence_ok)
        result.error = str(error or "")
        return result


def _provider(identity: str) -> str:
    """Whose limit a whole-key hold is (1.9.1.6): the provider's, its free models apart, as the engine reads it."""
    try:
        from usr.plugins.api_rotation_by_kame import kame_decide as core
    except Exception:
        import kame_decide as core  # running from the plugin directory, e.g. in tests
    return core.paid_from(identity)


def _clean_health_row(row: Any, now: float, *, account: bool = False) -> Optional[Dict[str, Any]]:
    """Return one live, bounded-shape row; malformed/expired rows are ignored."""
    if not isinstance(row, dict):
        return None
    try:
        raw_until = row.get("until", 0)
        if isinstance(raw_until, bool):
            return None
        until = float(raw_until)
        if not (until > now and until < float("inf")):
            return None
        raw_at = row.get("at", now)
        at = float(raw_at) if not isinstance(raw_at, bool) else now
        if not (at == at and abs(at) < float("inf")):
            at = now
    except Exception:
        return None
    return {
        "until": until,
        "kind": str(row.get("kind", "") or "")[:24],
        "scope": "account" if account else str(row.get("scope", "") or "")[:12],
        "at": at,
    }


def _remember_row(store: Dict[str, Dict[str, Dict[str, Any]]], outer: str,
                  key_hash: str, row: Dict[str, Any]) -> None:
    """Keep the longest duplicate when schema-1 account rows collapse by provider."""
    rows = store.setdefault(str(outer), {})
    current = rows.get(str(key_hash))
    if current is None or float(row.get("until", 0)) >= float(current.get("until", 0)):
        rows[str(key_hash)] = row


def _load_health() -> None:
    global _HEALTH_LOADED, _HEALTH, _ACCOUNT_HEALTH
    if _HEALTH_LOADED:
        return
    _HEALTH_LOADED = True
    path = _path(HEALTH_FILE)
    if path is None:
        return
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return  # missing, half-written, not JSON: memory only
    if not isinstance(document, dict) or document.get("schema") not in (1, _HEALTH_SCHEMA):
        return
    holds = document.get("holds")
    if not isinstance(holds, dict):
        return
    now = time.time()
    for identity, rows in holds.items():
        if not isinstance(rows, dict):
            continue
        for key_hash, row in rows.items():
            clean = _clean_health_row(
                row,
                now,
                account=isinstance(row, dict) and row.get("scope") == "account",
            )
            if clean is None:
                continue
            if clean["scope"] == "account":
                _remember_row(_ACCOUNT_HEALTH, _provider(str(identity)), str(key_hash), clean)
            else:
                _remember_row(_HEALTH, str(identity), str(key_hash), clean)
    if document.get("schema") == _HEALTH_SCHEMA:
        account_holds = document.get("account_holds", {})
        if isinstance(account_holds, dict):
            for provider, rows in account_holds.items():
                if not isinstance(rows, dict):
                    continue
                for key_hash, row in rows.items():
                    clean = _clean_health_row(row, now, account=True)
                    if clean is not None:
                        _remember_row(_ACCOUNT_HEALTH, str(provider), str(key_hash), clean)


def _flush_health(force: bool = False) -> Tuple[bool, str]:
    """Write pool-health.json. Call with ``_HEALTH_LOCK`` NOT held.

    1.9.0.6 (Agent Zero decisions/0019 A1): the table is copied under ``_HEALTH_LOCK`` (memory only) and the disk
    is touched with it released, so a context reading a hold (``hold_for``, which the engine does under its own
    shared lock) never waits for a slow disk. ``_HEALTH_IO_LOCK`` keeps one writer at a time and is taken before
    the copy, so the last file written is always the latest table."""
    global _HEALTH_DIRTY, _HEALTH_LAST_WRITE
    with _HEALTH_IO_LOCK:
        with _HEALTH_LOCK:
            now = time.time()
            if not _HEALTH_DIRTY or (not force and now - _HEALTH_LAST_WRITE < _HEALTH_WRITE_EVERY_S):
                return True, ""
            folder = data_dir()
            if folder is None:
                # No host data directory means the journal is memory-only.
                _HEALTH_DIRTY = False
                return True, ""
            path = _path(HEALTH_FILE)
            if path is None:
                return False, "pool-health data directory is unavailable"
            holds: Dict[str, Dict[str, Dict[str, Any]]] = {}
            account_holds: Dict[str, Dict[str, Dict[str, Any]]] = {}
            count = 0
            for source, target in ((_HEALTH, holds), (_ACCOUNT_HEALTH, account_holds)):
                for outer, rows in source.items():
                    live: Dict[str, Dict[str, Any]] = {}
                    for key_hash, row in rows.items():
                        clean = _clean_health_row(row, now, account=(source is _ACCOUNT_HEALTH))
                        if clean is not None:
                            live[str(key_hash)] = clean
                    if live:
                        target[str(outer)] = live
                        count += len(live)
            if count > _HEALTH_MAX_ENTRIES:
                return False, "pool-health entry limit exceeded"
            _HEALTH_DIRTY = False        # a note from now on is dirty again and schedules its own write
        temporary: Optional[str] = None
        try:
            handle, temporary = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump({"schema": _HEALTH_SCHEMA, "holds": holds,
                           "account_holds": account_holds}, stream, sort_keys=True)
            os.replace(temporary, path)
            with _HEALTH_LOCK:
                _HEALTH_LAST_WRITE = now
            return True, ""
        except Exception as exc:
            if temporary:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
            with _HEALTH_LOCK:
                _HEALTH_DIRTY = True     # not on disk: the next flush tries again
            return False, (f"{type(exc).__name__}: {exc}")[:240]


def flush_health() -> Tuple[bool, str]:
    """Write the holds now, if any changed. Never raises. Used by the engine after it releases its own lock."""
    try:
        return _flush_health(force=True)
    except Exception as exc:
        return False, (f"{type(exc).__name__}: {exc}")[:240]


def preload_health() -> None:
    """Read pool-health.json now (once), so the first ``hold_for`` under the engine's lock does no disk read."""
    try:
        if not SHARE_HEALTH_ON or data_dir() is None:
            return
        with _HEALTH_LOCK:
            _load_health()
    except Exception:
        pass


def note_hold(identity: str, key: str, until: float, kind: str = "",
              scope: str = "") -> None:
    """Remember a hold so the next process sees it. Never raises."""
    global _HEALTH_DIRTY
    try:
        if not SHARE_HEALTH_ON or data_dir() is None:
            return
        with _HEALTH_LOCK:
            _load_health()
            deadline = float(until)
            now = time.time()
            digest = _long_hash(key)
            account = str(scope or "") == "account"
            store = _ACCOUNT_HEALTH if account else _HEALTH
            outer = _provider(identity) if account else str(identity)
            rows = store.setdefault(outer, {})
            if deadline > now and deadline < float("inf"):
                rows[digest] = {
                    "until": deadline,
                    "kind": str(kind or "")[:24],
                    "scope": "account" if account else str(scope or "")[:12],
                    "at": now,
                }
            else:
                rows.pop(digest, None)
            _HEALTH_DIRTY = True
        _flush_health(force=True)
    except Exception:
        pass


def note_answer(identity: str, key: str) -> None:
    """Clear this model hold plus this provider/key account hold, and only those."""
    global _HEALTH_DIRTY
    try:
        if not SHARE_HEALTH_ON or data_dir() is None:
            return
        with _HEALTH_LOCK:
            _load_health()
            digest = _long_hash(key)
            model_rows = _HEALTH.get(str(identity)) or {}
            account_rows = _ACCOUNT_HEALTH.get(_provider(identity)) or {}
            changed = digest in model_rows or digest in account_rows
            model_rows.pop(digest, None)
            account_rows.pop(digest, None)
            if changed:
                # Written at once: a release lost to a restart would keep a
                # working key out for up to the ceiling. Rare - only a key
                # that was actually held gets here.
                _HEALTH_DIRTY = True
        if changed:
            _flush_health(force=True)
    except Exception:
        pass


def hold_for(identity: str, key: str) -> Optional[Dict[str, Any]]:
    """Effective hold plus independent ``model`` and ``account`` components."""
    global _HEALTH_DIRTY
    try:
        if not SHARE_HEALTH_ON or data_dir() is None:
            return None
        with _HEALTH_LOCK:
            _load_health()
            now = time.time()
            digest = _long_hash(key)
            model_rows = _HEALTH.get(str(identity)) or {}
            account_rows = _ACCOUNT_HEALTH.get(_provider(identity)) or {}
            model = _clean_health_row(model_rows.get(digest), now)
            account = _clean_health_row(account_rows.get(digest), now, account=True)
            if model is None and digest in model_rows:
                model_rows.pop(digest, None)
                _HEALTH_DIRTY = True
            if account is None and digest in account_rows:
                account_rows.pop(digest, None)
                _HEALTH_DIRTY = True
            if model is None and account is None:
                return None
            effective = model
            if effective is None or (account is not None and account["until"] > effective["until"]):
                effective = account
            result = dict(effective or {})
            result["model"] = dict(model) if model is not None else None
            result["account"] = dict(account) if account is not None else None
            return result
    except Exception:
        pass
    return None


def forget_holds() -> ForgetHoldsResult:
    """Drop every hold; return an int-compatible count plus persistence status."""
    global _HEALTH_DIRTY
    try:
        with _HEALTH_LOCK:
            _load_health()
            count = (sum(len(r) for r in _HEALTH.values())
                     + sum(len(r) for r in _ACCOUNT_HEALTH.values()))
            _HEALTH.clear()
            _ACCOUNT_HEALTH.clear()
            _HEALTH_DIRTY = True
        ok, error = _flush_health(force=True)
        return ForgetHoldsResult(count, ok, error)
    except Exception as exc:
        return ForgetHoldsResult(0, False, (f"{type(exc).__name__}: {exc}")[:240])


# ---------------------------------------------------------------------------
# 1.8.4.0 (E1): the models that refused the provider's prompt cache
# ---------------------------------------------------------------------------
_CACHE_FILE = "no-explicit-cache.json"
#: A key can become paid, so a refusal is only believed this long.
CACHE_REFUSAL_TTL_S = 30 * 86400.0


def cache_refusals_load(now: Optional[float] = None) -> Dict[str, float]:
    """``{identity: epoch}`` of the models remembered as refusing the cache; entries older than
    30 days are left out. An unreadable file is an empty set. Never raises."""
    try:
        path = _path(_CACHE_FILE)
        if path is None or not path.exists():
            return {}
        raw = json.loads(path.read_text(encoding="utf-8"))
        now = time.time() if now is None else now
        out: Dict[str, float] = {}
        if isinstance(raw, dict):
            for identity, at in raw.items():
                try:
                    at = float(at)
                except (TypeError, ValueError):
                    continue
                if isinstance(identity, str) and 0 <= now - at < CACHE_REFUSAL_TTL_S:
                    out[identity] = at
        return out
    except Exception:
        return {}


def cache_refusals_save(table: Dict[str, float]) -> None:
    """Write the remembered set, atomically. Nothing here raises."""
    try:
        path = _path(_CACHE_FILE)
        if path is None:
            return
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps(table, separators=(",", ":"), sort_keys=True), encoding="utf-8")
        os.replace(temporary, path)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# 1.9.0.7 (A3): the decision core's ledger (``kame_decide.Ledger``), one per process, persisted beside the other
# files as ``ledger.json``: the day's quota per key and Google bucket, the buckets learned, model states, slow
# windows, live identical-payload locks, key rests. Keys are long hashes, never the key. Written on a timer thread,
# at most every LEDGER_SAVE_EVERY_S (the request's thread never writes). An unreadable file is an empty ledger.
# ``share_pool_health`` off (SHARE_HEALTH_ON False) keeps it in memory only, as it does the pool's holds.
# ---------------------------------------------------------------------------
LEDGER_FILE = "ledger.json"
LEDGER_SAVE_EVERY_S = 2.0
_LEDGER: Dict[str, Any] = {"obj": None, "dir": None, "timer": None, "last": 0.0}
_LEDGER_LOCK = threading.Lock()


def ledger_load() -> Dict[str, Any]:
    """The saved ledger document, or ``{}`` (also with ``share_pool_health`` off). Never raises."""
    try:
        if not SHARE_HEALTH_ON:
            return {}
        path = _path(LEDGER_FILE)
        if path is None or not path.exists():
            return {}
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def ledger_get(factory: Callable[[], Any]) -> Any:
    """The process's one ledger: built by ``factory()`` and filled from ``ledger.json`` the first time (and again when
    the data folder changed, a test's). Never raises: a ledger that cannot be built is ``None``."""
    try:
        folder = str(data_dir() or "")
        with _LEDGER_LOCK:
            if _LEDGER["obj"] is not None and _LEDGER["dir"] == folder:
                return _LEDGER["obj"]
        obj = factory()
        doc = ledger_load()
        if doc:
            obj.from_json(doc)
        with _LEDGER_LOCK:
            if _LEDGER["obj"] is None or _LEDGER["dir"] != folder:
                _LEDGER["obj"], _LEDGER["dir"] = obj, folder
            return _LEDGER["obj"]
    except Exception:
        return None


def ledger_forget() -> None:
    """Drop the in-memory ledger (the next ``ledger_get`` builds a new one from the file)."""
    with _LEDGER_LOCK:
        _LEDGER["obj"], _LEDGER["dir"] = None, None
        timer = _LEDGER["timer"]
        _LEDGER["timer"] = None
    if timer is not None:
        try:
            timer.cancel()
        except Exception:
            pass


def ledger_touch() -> None:
    """Something in the ledger changed: write ``ledger.json`` within LEDGER_SAVE_EVERY_S, on a timer thread."""
    try:
        with _LEDGER_LOCK:
            if _LEDGER["obj"] is None or _LEDGER["timer"] is not None:
                return
            wait = min(LEDGER_SAVE_EVERY_S, max(0.05, LEDGER_SAVE_EVERY_S - (time.monotonic() - _LEDGER["last"])))
            timer = threading.Timer(wait, _ledger_flush)
            timer.daemon = True
            _LEDGER["timer"] = timer
        timer.start()
    except Exception:
        with _LEDGER_LOCK:
            _LEDGER["timer"] = None


def _ledger_flush() -> None:
    try:
        with _LEDGER_LOCK:
            _LEDGER["timer"] = None
            _LEDGER["last"] = time.monotonic()
            obj, folder = _LEDGER["obj"], _LEDGER["dir"]
        if obj is None or not folder or not SHARE_HEALTH_ON:
            return
        doc = obj.to_json()
        path = Path(folder) / LEDGER_FILE
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps(doc, separators=(",", ":"), sort_keys=True), encoding="utf-8")
        os.replace(temporary, path)
    except Exception:
        pass


def _reset_for_tests() -> None:
    global _HEALTH_LOADED, _HEALTH_DIRTY, _HEALTH_LAST_WRITE
    ledger_forget()          # 1.9.0.7 (A3): the decision ledger is the process's state too
    with _HEALTH_LOCK:
        _HEALTH.clear()
        _ACCOUNT_HEALTH.clear()
        _HEALTH_LOADED = False
        _HEALTH_DIRTY = False
        _HEALTH_LAST_WRITE = 0.0
    with _APPEND_LOCK:
        _WRITES.clear()
        _FAILING.clear()
        _BLOCKED.clear()
    EVENTS.clear()
