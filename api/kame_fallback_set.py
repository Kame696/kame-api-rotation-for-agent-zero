"""`POST /plugins/api_rotation_by_kame/kame_fallback_set` - save a fallback list from its rows.

1.8.2.9. The "Fallback models" tab edits the list as numbered rows (provider, model, an X to
remove, "+ Add fallback model"). The rows are merged here, on the server, with the text that is
saved: a row that matches a saved line keeps that line as written (a hand-written
`@ api_base` stays), and a saved line nobody can read as an entry (a comment, a note) is kept
after the list. Only rows with a provider AND a model are saved; at most 12.

1.9.0.9 (decisions/0009, RULES P17): one list per lane. ``lane`` is ``main`` (the chat model's list,
`fallback_models`) or ``utility`` (the utility model's own list, `utility_fallback_models`). With a
``preset`` (an Agent Zero model preset's name) the list is that preset's own (`preset_lists`);
``op: "use_plain"`` drops a preset's own list so it uses the plain one again. ``op: "no_fallback"``
with ``model`` and ``on`` is the per-model "no fallback" switch (`no_fallback_models`), ``op: "reserve"`` the per-model
"Reserve" (`reserve_models`, 1.9.1.8).

1.9.1.6 (owner point 276): KAME's own fallback presets (`kame_presets.py`), by ``name``: ``op: "save_preset"`` keeps the
main model and the lists in force for the chat on screen (``context_id``), ``"use_preset"`` writes a preset's lists where
the lists in force live, ``"rename_preset"`` (``to``) and ``"delete_preset"``. The main model itself is Agent Zero's
setting: the page changes it through Agent Zero's own API before it asks for the lists (`webui/kame-view.js`).

Saved through the same path as `kame_settings_set` and applied at once. It receives and returns
provider names and model names only, never a key.
"""

import json

from helpers.api import ApiHandler, Input, Output, Request

PLUGIN = "api_rotation_by_kame"
LANE_KEYS = {"main": "fallback_models", "utility": "utility_fallback_models"}


def _presets(config) -> dict:
    try:
        data = json.loads(config.get("preset_lists") or "{}")
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _preset_name(presets: dict, name: str) -> str:
    """The stored spelling of a preset (names are matched without case, as the engine reads them)."""
    return next((k for k in presets if str(k).casefold() == name.casefold()), name)


#: the per-model marks: the setting each one lives in, and what is said when it is put and taken away
MARKS = {"no_fallback": ("no_fallback_models", "never falls back", "may fall back"),
         "reserve": ("reserve_models", "is a reserve: it answers when the others cannot, or take more than 5 s",
                     "answers in its place in the list")}


def _mark(engine, config: dict, op: str, model: str, on: bool) -> dict:
    key, put, taken = MARKS[op]
    ids = engine.parse_no_fallback(config.get(key, ""))
    one = engine.parse_no_fallback(model)
    if not one:
        return {"ok": False, "message": "which model?"}
    # 1.9.1.9: the mark is the model's: the menu may name it as LiteLLM does ("google:gemini/..."), the list as he wrote it
    ids = {i for i in ids if not any(engine._kame_names_match(i, o) for o in one)} | (one if on else set())
    config[key] = "\n".join(sorted(ids))
    return {"ok": True, "message": f"{next(iter(one))} {put if on else taken}", op: sorted(ids)}


def _use_plain(config: dict, preset: str, lane: str) -> dict:
    """A preset drops its own list for ``lane`` and uses the default list again."""
    presets = _presets(config)
    name = _preset_name(presets, preset)
    own = presets.get(name) or {}
    own.pop(lane, None)
    if own:
        presets[name] = own
    else:
        presets.pop(name, None)
    config["preset_lists"] = json.dumps(presets, sort_keys=True) if presets else ""
    return {"ok": True, "message": f"{preset or 'this preset'} uses the plain {lane} list again"}


def _keep_preset(engine, op: str, body: dict) -> dict:
    """Save, rename or delete one of KAME's fallback presets: its own file changes, no setting does."""
    from usr.plugins.api_rotation_by_kame import kame_presets

    name = body.get("name")
    if op == "save_preset":
        agent = engine._kame_context_agent(body.get("context_id"))
        lists = engine.lane_lists(engine._kame_effective_preset(agent) if agent is not None else "")
        ok, message = kame_presets.save(name, engine.fallback_setup(agent, lists))
    elif op == "rename_preset":
        ok, message = kame_presets.rename(name, body.get("to"))
    else:
        ok, message = kame_presets.delete(name)
    return {"ok": ok, "message": message}


class KameFallbackSet(ApiHandler):
    async def process(self, input: Input, request: Request) -> Output:
        try:
            from usr.plugins.api_rotation_by_kame import kame_engine as engine
            from usr.plugins.api_rotation_by_kame import kame_settings as table
        except Exception as exc:  # pragma: no cover - import shape is host-side
            return {"ok": False, "message": f"{type(exc).__name__}: {exc}"}
        body = input or {}
        op = str(body.get("op") or "list")
        if op in ("save_preset", "rename_preset", "delete_preset"):
            return _keep_preset(engine, op, body)
        lane = str(body.get("lane") or "main")
        preset = str(body.get("preset") or "").strip()
        if lane not in LANE_KEYS:
            return {"ok": False, "message": "lane must be main or utility."}
        rows = body.get("rows")
        if op == "list" and not isinstance(rows, list):
            return {"ok": False, "message": "rows must be a list."}
        try:
            from helpers.plugins import get_plugin_config, save_plugin_config

            config = dict(get_plugin_config(PLUGIN, agent=None) or {})
            if op == "use_preset":
                out = self._use_preset(engine, table, config, body)
            elif op in MARKS:
                out = _mark(engine, config, op, str(body.get("model") or ""), bool(body.get("on")))
            elif op == "use_plain":
                out = _use_plain(config, preset, lane)
            else:
                out = self._list(engine, table, config, rows, lane, preset)
            if not out["ok"]:
                return out
            save_plugin_config(PLUGIN, "", "", config)
        except Exception as exc:
            return {"ok": False, "message": f"could not save: {type(exc).__name__}: {exc}"}
        try:
            from usr.plugins.api_rotation_by_kame.kame_activation import activate

            activate(None)
        except Exception:
            pass
        return out

    def _use_preset(self, engine, table, config: dict, body: dict) -> dict:
        """Both lists of a fallback preset, each written where the list in force for the chat on screen lives (the
        plain setting, or the list tied to that chat's Agent Zero preset). Says when the chat kept another main model."""
        from usr.plugins.api_rotation_by_kame import kame_presets

        wanted = kame_presets.get(body.get("name"))
        if wanted is None:
            return {"ok": False, "message": "no such preset"}
        agent = engine._kame_context_agent(body.get("context_id"))
        theirs = engine._kame_effective_preset(agent) if agent is not None else ""
        tied = _presets(config)
        own = tied.get(_preset_name(tied, theirs)) or {}
        for lane in LANE_KEYS:
            out = self._list(engine, table, config, wanted[lane], lane, theirs if lane in own else "")
            if not out["ok"]:
                return out
        if wanted.get("reserve") is not None:             # None: saved before 1.9.1.8, says nothing of the marks
            marks = engine.parse_no_fallback(config.get("reserve_models", "")) - kame_presets.models_of(wanted)
            config["reserve_models"] = "\n".join(sorted(marks | set(wanted["reserve"])))
        ok, message = kame_presets.mark_used(wanted["name"])
        now = engine.fallback_setup(agent, engine.lane_lists(theirs))["model"]
        if body.get("lists_only"):
            message = f"the fallbacks of “{wanted['name']}” are in use; your main model stays"
        elif ok and wanted["model"] and kame_presets._id(now) != kame_presets._id(wanted["model"]):
            message = (f"the fallbacks of “{wanted['name']}” are in use, but this chat kept its main model: "
                       "its project or profile chooses it")
        return {"ok": ok, "message": message}

    @staticmethod
    def _list(engine, table, config: dict, rows, lane: str, preset: str) -> dict:
        presets = _presets(config) if preset else {}
        name = _preset_name(presets, preset) if preset else ""
        existing = (presets.get(name) or {}).get(lane, "") if preset else config.get(LANE_KEYS[lane], "")
        merged = engine.merge_fallback_rows(rows, existing)
        ok, value, message = table.parse(LANE_KEYS[lane], merged["text"])
        if not ok:
            return {"ok": False, "message": message}
        if preset:
            presets.setdefault(name, {})[lane] = value
            ok, text, message = table.parse("preset_lists", json.dumps(presets, sort_keys=True))
            if not ok:
                return {"ok": False, "message": message}
            config["preset_lists"] = text
        else:
            config[LANE_KEYS[lane]] = value
        words = [f"{merged['saved']} model{'' if merged['saved'] == 1 else 's'} saved"]
        if merged["incomplete"]:
            words.append(f"{merged['incomplete']} row{'' if merged['incomplete'] == 1 else 's'} left out - "
                         "choose a provider and a model")
        if merged["left_out"]:
            words.append(f"{merged['left_out']} left out - the list holds at most 12")
        return {"ok": True, "text": merged["text"], "entries": merged["entries"], "saved": merged["saved"],
                "incomplete": merged["incomplete"], "left_out": merged["left_out"], "lane": lane,
                "preset": name, "message": "; ".join(words)}
