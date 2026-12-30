"""1.9.1.6 (owner point 276, 2026-12-24): KAME's own fallback presets.

A fallback preset is a main model (0) with its fallbacks in order, and the utility model's list, saved under a name the
person chose. Agent Zero's own model presets are another thing (its chat picks them) and are neither listed nor written
here. They live in ``usr/plugin-data/api_rotation_by_kame/fallback-presets.json``, as Hermes' live in ``lanes.json``:

    {"active": "Daily", "presets": {"Daily": {"model": {...} or null, "main": [rows], "utility": [rows]}}}

Provider names, model names and the main model's plain numbers (its context size, its rate limits) only: never a key,
never the free-form ``kwargs`` of a model. Nothing here changes a setting: `api/kame_fallback_set.py` does.
"""
from __future__ import annotations

import json
import os
import threading
from typing import Any, Dict, List, Optional, Tuple

try:
    from usr.plugins.api_rotation_by_kame import kame_journal as _KJ
except Exception:
    try:
        import kame_journal as _KJ  # running from the plugin directory, e.g. in tests
    except Exception:
        _KJ = None

FILE = "fallback-presets.json"
NAME_MAX = 60
#: what follows the main model into a preset besides its name: Agent Zero's own fields that hold a number or a yes/no
SLOT_FIELDS = ("ctx_length", "ctx_history", "vision", "rl_requests", "rl_input", "rl_output")
_LOCK = threading.RLock()
_CACHE: Dict[str, Any] = {"stamp": None, "data": None}


def _path():
    return _KJ._path(FILE) if _KJ is not None else None


def _row(row: Any) -> Optional[Dict[str, str]]:
    if not isinstance(row, dict):
        return None
    provider, name = str(row.get("provider") or "").strip().lower(), str(row.get("name") or "").strip()
    if not provider or not name:
        return None
    return {"provider": provider, "name": name, "api_base": str(row.get("api_base") or "").strip()}


def _rows(rows: Any) -> List[Dict[str, str]]:
    return [one for one in map(_row, rows if isinstance(rows, list) else []) if one]


def model_of(slot: Any) -> Optional[Dict[str, Any]]:
    """The part of one of Agent Zero's model slots a preset keeps, or None when it names no model."""
    out: Optional[Dict[str, Any]] = _row(slot)
    if out is not None:
        out.update({k: slot[k] for k in SLOT_FIELDS if isinstance(slot.get(k), (bool, int, float))})
    return out


def _clean(data: Any) -> Dict[str, Any]:
    presets: Dict[str, Any] = {}
    for name, one in dict(data.get("presets") or {}).items():
        label = str(name).strip()[:NAME_MAX]
        if label and isinstance(one, dict):
            presets[label] = {"model": model_of(one.get("model")), "main": _rows(one.get("main")),
                              "utility": _rows(one.get("utility"))}
            if isinstance(one.get("reserve"), list):          # 1.9.1.8: the models of its lists marked "Reserve"
                presets[label]["reserve"] = sorted({str(x).strip().lower() for x in one["reserve"] if str(x).strip()})
    active = str(data.get("active") or "")
    return {"active": active if active in presets else "", "presets": presets}


def load() -> Optional[Dict[str, Any]]:
    """The saved presets (read once per change of the file); None when the file is there and cannot be read, so a save
    never writes over presets it did not see."""
    path = _path()
    if path is None or not path.exists():
        return {"active": "", "presets": {}}
    try:
        stat = path.stat()
        stamp = (str(path), stat.st_mtime_ns, stat.st_size)
        with _LOCK:
            if _CACHE["stamp"] != stamp:
                _CACHE.update(data=_clean(json.loads(path.read_text(encoding="utf-8"))), stamp=stamp)
            return json.loads(json.dumps(_CACHE["data"]))
    except Exception:
        return None


def _write(data: Dict[str, Any]) -> Tuple[bool, str]:
    path = _path()
    if path is None:
        return False, "Agent Zero's data folder was not found"
    try:
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(temporary, path)
        _CACHE["stamp"] = None          # 1.9.1.9: two writes in the same instant, of the same size, look like one
        return True, ""
    except Exception as exc:
        return False, f"could not save: {type(exc).__name__}"


def _known(data: Dict[str, Any], name: Any) -> str:
    """The stored spelling of a name ("daily" finds "Daily"), "" when there is none."""
    wanted = str(name or "").strip()[:NAME_MAX].casefold()
    return next((k for k in data["presets"] if k.casefold() == wanted), "")


def _change(edit) -> Tuple[bool, str]:
    """Read, ``edit(data)`` (gives ``(ok, message)``), write; nothing is written when it refuses."""
    with _LOCK:
        data = load()
        if data is None:
            return False, "the saved presets could not be read, so nothing was changed"
        ok, message = edit(data)
        if not ok:
            return False, message
        ok, problem = _write(data)
        return ok, message if ok else problem


def get(name: Any) -> Optional[Dict[str, Any]]:
    data = load() or {"presets": {}}
    known = _known(data, name)
    return {"name": known, **data["presets"][known]} if known else None


def save(name: Any, setup: Dict[str, Any]) -> Tuple[bool, str]:
    """The setup in use now under ``name``; a name that exists takes it."""
    def edit(data):
        label = _known(data, name) or str(name or "").strip()[:NAME_MAX]
        if not label:
            return False, "a preset needs a name"
        if not setup.get("model") and not setup.get("main"):
            return False, "there is no model to save yet"
        data["presets"][label] = {k: setup.get(k) for k in ("model", "main", "utility", "reserve")}
        data["active"] = label
        return True, f"“{label}” saved"
    return _change(edit)


def rename(name: Any, to: Any) -> Tuple[bool, str]:
    def edit(data):
        old, new = _known(data, name), str(to or "").strip()[:NAME_MAX]
        if not old or not new:
            return False, "no such preset" if not old else "a preset needs a name"
        if _known(data, new) not in ("", old):
            return False, f"another preset is named “{new}”"
        data["presets"] = {new if k == old else k: v for k, v in data["presets"].items()}    # it keeps its place
        data["active"] = new if data["active"] == old else data["active"]
        return True, f"“{old}” is now “{new}”"
    return _change(edit)


def delete(name: Any) -> Tuple[bool, str]:
    def edit(data):
        known = _known(data, name)
        if not known:
            return False, "no such preset"
        data["presets"].pop(known)
        data["active"] = "" if data["active"] == known else data["active"]
        return True, f"“{known}” deleted; your models stay as they are"
    return _change(edit)


def mark_used(name: Any) -> Tuple[bool, str]:
    def edit(data):
        data["active"] = _known(data, name)
        return bool(data["active"]), f"“{data['active']}” is in use" if data["active"] else "no such preset"
    return _change(edit)


# -- what the page and the small menu show --------------------------------------------------------------------------

def _id(row: Optional[Dict[str, Any]]) -> str:
    return f"{row['provider']}:{row['name']}".lower() if row else ""


def _chain(preset: Dict[str, Any]) -> Dict[str, Any]:
    """``0 gemini-3.8-flash → 1 gemini-3.7-flash``: 0 is the main model; without one the list keeps its numbers."""
    main = preset.get("model")
    rows = [main, *(r for r in preset.get("main") or [] if _id(r) != _id(main))]
    line = " → ".join(f"{i} {r['name']}" for i, r in enumerate(rows) if r)
    n = len(preset.get("utility") or [])
    return {"line": line + (f" · utility: {n} {'fallback' if n == 1 else 'fallbacks'}" if n else ""),
            "ids": [f"{r['provider']}/{r['name']}" for r in rows if r]}


def _same_lists(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    same = all([_id(r) for r in a.get(lane) or []] == [_id(r) for r in b.get(lane) or []] for lane in ("main", "utility"))
    return same and (a.get("reserve") is None or b.get("reserve") is None or a["reserve"] == b["reserve"])


def models_of(preset: Dict[str, Any]) -> set:
    """Every model a preset names in its lists: whose Reserve marks it carries."""
    return {_id(r) for lane in ("main", "utility") for r in preset.get(lane) or []}


def setup(slot: Any, lists: Dict[str, Any], reserve: Any = ()) -> Dict[str, Any]:
    """The setup in use, as a preset: the chat's model slot, the lists in force (``lane_lists``) and their Reserve marks."""
    now = {"model": model_of(slot), "main": _rows(lists.get("main")), "utility": _rows(lists.get("utility"))}
    return {**now, "reserve": sorted(models_of(now) & set(reserve))}


def view(now: Dict[str, Any]) -> Dict[str, Any]:
    """Each preset with its models in order and how ``now`` (:func:`setup`) stands to it: "in use"; "fallbacks in use"
    when only the main model is another one (it is changed in Agent Zero's chat); "changed" when a list differs."""
    data = load() or {"active": "", "presets": {}}
    out = []
    for name, preset in data["presets"].items():
        main_on = not preset["model"] or _id(preset["model"]) == _id(now["model"])
        state = ""
        if name == data["active"]:
            state = "changed" if not _same_lists(preset, now) else "in use" if main_on else "fallbacks in use"
        out.append({"name": name, "state": state, "main_on": main_on, "model": preset["model"], **_chain(preset)})
    return {"fallback_presets": out}
