"""Every KAME setting, once — v1.8.1.0.

One table read by `/kame get|set|reset`, by the settings page's tests and by
the docs, so a setting added in one place and forgotten in another shows up as
a failing test rather than as a switch nobody can find. The Hermes port keeps
the same table in its `settings.py` (META, ALL_FLAGS, ALL_NUMBERS); the names
and the environment variables here are the same wherever the two hosts share a
setting.

Framework-free: no Agent Zero import. Parsing and validation live here; saving
lives in the command, which is the only side that can reach Agent Zero.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

# name: (type, default, low, high, choices, env, title, sentence)
#   type is "flag", "number", "choice" or "text" (1.8.2.7).
#
# 1.8.3.0 (A6): title, sentence, order, ranges, defaults and environment names are the Hermes ones word for word
# (`tests/fixtures/hermes_1829_ui_strings.json`, made from the Hermes `describe_all()`); only the host's name and the
# clauses that name a Hermes-only thing are different, and `tests/test_v1_8_3_0_settings_words.py` lists each one.
SETTINGS: Dict[str, tuple] = {
    "fallback_models": (
        "text", "", None, None, None, "KAME_FALLBACK_MODELS",
        "Fallback models",
        (
            "When your chat model cannot answer, API Rotation answers with the first of these that can, one "
            "provider/model per line. Empty: never switch.")),
    # 1.9.0.9 (decisions/0009, RULES P17): the utility model's own lane. Agent Zero only: Hermes' secondaries keep
    # their lists in `secondary_fallbacks` (its background models are per task, Agent Zero has one utility model).
    "utility_fallback_models": (
        "text", "", None, None, None, "KAME_UTILITY_FALLBACK_MODELS",
        "Utility fallback models",
        (
            "When your utility model cannot answer a background job (naming a chat, memory, compression, a "
            "document), API Rotation answers with the first of these that can, one provider/model per line. "
            "Empty: the utility model's own keys only. Your chat model and its list are never used for these "
            "jobs unless you write them here.")),
    "utility_fallback": (
        "choice", "on", None, None, ("on", "off"), "KAME_UTILITY_FALLBACK",
        "Utility fallback",
        (
            "On: a background job your utility model cannot answer moves down the utility's own list. Off: it "
            "stays on the utility model and still rotates its keys.")),
    "no_fallback_models": (
        "text", "", None, None, None, "KAME_NO_FALLBACK_MODELS",
        "Models that never fall back",
        (
            "A reply or a job that starts on one of these models stays on it, one provider/model per line: API "
            "Rotation still rotates its keys, it never moves to a list.")),
    "reserve_models": (
        "text", "", None, None, None, "KAME_RESERVE_MODELS",
        "Reserve models",
        (
            "Models of your lists that answer only when the models without this mark fail or take more than 5 s, one "
            "provider/model per line. The model of the chat itself is never one.")),
    "preset_lists": (
        "text", "", None, None, None, "KAME_PRESET_LISTS",
        "Fallback lists per model preset",
        (
            "The fallback lists kept for each of Agent Zero's model presets, edited in the Fallback models tab: "
            "choosing a preset in Agent Zero also chooses its lists.")),
    "model_switch": (
        "choice", "auto", None, None, ("auto", "timed", "never"), "KAME_MODEL_SWITCH",
        "Fallback",
        (
            "Uses the fallback models in the Fallback models tab, as one big pool where your best model "
            "comes first. A reply starts on your best model while it answers well, and uses all of its keys. Your next "
            "model is asked at once when your model says it is busy, is out of today's quota or has every key "
            "resting, and beside a reply that is late; the first to answer is shown. Late is about "
            "twice the model's usual first word, at most 22 s (30 s for a model that thinks), learned on this "
            "computer (6 s before it is measured, 12 s for a model that thinks). Off: always wait for "
            "this model's keys. The next reply starts on your best "
            "model again; one API Rotation knows is still busy, resting or much slower than the next is passed down "
            "without spending a request. Nothing switches after part of an answer is on screen.")),
    "failover_after_seconds": (
        "number", 60, 0, 3600, None, "KAME_FAILOVER_AFTER",
        "Fallback after (seconds)",
        (
            "No longer used: Fallback is on or off. Kept for an older configuration, where 0 still turns "
            "Fallback off; any other number changes nothing.")),
    "reply_notice": (
        "choice", "never", None, None, ("always", "switches", "never"), "KAME_REPLY_NOTICE",   # 1.9.0.9: off by default
        "Show which model answered",
        (
            "After a reply, a short notice says the model that wrote it and how long it took, and when a "
            "model from your fallback list answered. Never part of the conversation the model reads.")),
    "max_total_wait_seconds": (
        "number", 0, 0, 604800, None, "KAME_MAX_TOTAL_WAIT",
        "Give up after (seconds)",
        (
            "Default: a chat never gives up, it waits for a key or uses your fallback list. A number here"
            " makes it give up with an error after that long, which ends Agent Zero's task; 0 never gives"
            " up.")),
    "never_fall_back_to_another_model": (
        "flag", False, None, None, None, "KAME_NO_MODEL_FALLBACK",
        "Ignore my fallback list",
        (
            "Off (default): the fallback models in the Fallback models tab take over when your keys are "
            "out; on: always wait for your keys.")),
    "hedge_mode": (
        "choice", "adaptive", None, None, ("off", "adaptive", "max"), "KAME_HEDGE_MODE",
        'Save requests (one at a time)',
        (
            'Off (default): when a model is slow, API Rotation asks other keys or models beside it and '
            'shows the first answer. On: one request at a time, never more.')),
    "first_token_wait": (
        "choice", "auto", None, None, ("auto", "timed", "off"), "KAME_FIRST_TOKEN_WAIT",
        "Wait for the first token",
        (
            # 1.9.0.7 (Hermes settings.py, same core): the numbers of kame_decide.py (COLD_LEG_S, COLD_LATE_S,
            # COLD_LEG_REASONING_S, LEG_CEILING_MIN_S; measured on the core 2026-12-06). Since 1.9.0.7 nothing here
            # reads the mode or the seconds (the lone cut `_kame_silence_for` is gone, SILENCE), so Set time and Off
            # work as Automatic; Hermes still sets a request's read timeout from them.
            "How long a key may stay silent before API Rotation gives up on it. Automatic never cuts a silent "
            "request on a timer: a second request races it instead, and the first to answer wins. With another "
            "model in your list, that model is asked at about twice your model's usual first word (6 s before it "
            "is measured, 12 s for one that thinks; at most 22 s, 30 s thinking), or at its own usual time when it "
            "is usually much faster. Alone, another key of the same model is asked after 6 s for a model not "
            "measured yet, 30 s for thinking models, then at its slowest usual first word. A request still silent "
            "after 600 s at least is ended as a dead connection. Never for a model on this computer. Since 1.9.0.7 "
            "Set time and Off work as Automatic here: no silent request is cut on a timer.")),
    "stream_silence_timeout_seconds": (
        "number", 0, 0, 3600, None, "KAME_STREAM_SILENCE_TIMEOUT",
        "First-token wait (no longer used)",
        (
            "Not read here since 1.9.0.7: no silent request is cut on a timer, whatever 'Wait for the first "
            "token' says (a second request races it instead). This entry stays only so an older configuration "
            "that sets it still loads.")),
    "hedge_max_legs": (
        "number", 3, 1, 3, None, "KAME_HEDGE_MAX_LEGS",
        "Most parallel requests per call",
        (
            "1 turns requests beside a reply off. 2 allows one request beside a reply. 3 lets a reply that is "
            "still silent ask a third (your next models first). At 3, a reply whose every request stays silent "
            "far past its usual time may ask up to three more, one at a time, and a reply on free keys may ask "
            "several models at once (see 'Save requests').")),
    "probe_burst_max_legs": (
        "number", 16, 0, 32, None, "KAME_PROBE_BURST",
        "Quota-run burst (no longer used)",
        ("Not read since 1.9.0.7: requests beside a reply come from the decision core (one more model when the first is late, within a tenth of a model's requests); 'Speed' and 'Most parallel requests per call' still turn them off or cap them. This entry stays only so an older configuration that sets it still loads.")),
    "hedge_budget_pct": (
        "number", 10, 0, 50, None, "KAME_HEDGE_BUDGET_PCT",
        "Backup budget (no longer used)",
        ("Not read since 1.9.0.7: requests beside a reply come from the decision core (one more model when the first is late, within a tenth of a model's requests); 'Speed' and 'Most parallel requests per call' still turn them off or cap them. This entry stays only so an older configuration that sets it still loads.")),
    "hedge_burst": (
        "number", 3, 1, 10, None, "KAME_HEDGE_BURST",
        "Backup burst allowance (no longer used)",
        ("Not read since 1.9.0.7: requests beside a reply come from the decision core (one more model when the first is late, within a tenth of a model's requests); 'Speed' and 'Most parallel requests per call' still turn them off or cap them. This entry stays only so an older configuration that sets it still loads.")),
    "hedge_quantile": (
        "number", 90, 50, 99, None, "KAME_HEDGE_QUANTILE",
        # 1.9.0.7: these three are read only by `_kame_aux_leg` (plan H10: the chat's name, a cosmetic background
        # job, gets one more key of its own model when its request is silent past this); Hermes reads them nowhere
        # and says "no longer used". A chat reply is timed by the decision core (kame_decide.trigger_s, late_s).
        "Background job backup percentile",
        (
            "Since 1.9.0.7 read only when Agent Zero names a chat (a background job): the percentile of its "
            "model's learned response times that request must pass before one more key of that model is asked. "
            "A reply in the chat is timed from each model's own first words instead (see 'Wait for the first "
            "token').")),
    "hedge_cold_s": (
        "number", 6, 0.5, 120, None, "KAME_HEDGE_COLD_S",
        "Background job backup while learning",
        (
            "Since 1.9.0.7 read only when Agent Zero names a chat (a background job): before its model's speed "
            "is learned, that request gets one more key of the model after this long. A reply in the chat is "
            "timed from each model's own first words instead (see 'Wait for the first token').")),
    "hedge_cold_reasoning_s": (
        "number", 30, 2, 300, None, "KAME_HEDGE_COLD_REASONING_S",
        "Background job backup, thinking",
        (
            "The same, for naming a chat on a model that thinks before it answers. A reply in the chat is timed "
            "from each model's own first words instead (see 'Wait for the first token').")),
    # 1.8.4.3 (A2): unset = learned for each model. The default is empty so that a reset (and a page that has never
    # saved it) leaves the model to learn its own limit; 0 turns the watch off. Hermes shows 20 here (what a model
    # uses before it has learned), which a reset would turn into a fixed number.
    "thought_quiet_s": (
        "number", "", 0, 120, None, "KAME_THOUGHT_QUIET_S",
        "Quiet limit while thinking",
        (
            "How long a reply may stay quiet after it started thinking, with nothing shown yet, before API Rotation "
            "asks it again: on your next model first, or on another key of the same model when no other model "
            "can answer. Its thoughts keep showing live meanwhile. Left alone, API Rotation learns it for each model: 8 to 20 seconds, longer for "
            "a model that is quiet by nature, never above 90. A number replaces that; 0 turns the watch "
            "off.")),
    # 1.9.0.1 (A14): same name, default and words as Hermes' answer_quiet_s.
    "answer_quiet_s": (
        "number", 45, 0, 600, None, "KAME_ANSWER_QUIET_S",
        "Quiet limit while answering",
        (
            "How long a reply that has already started to show its answer may stay completely silent (the "
            "provider sends nothing at all) before API Rotation cuts it and asks again to continue it, on another key or on "
            "the same key when it is the only one. What you already read stays; nothing is repeated. 45 seconds "
            "by default; 0 turns the watch off. A model running on your own machine is never cut.")),
    "hedge_max_prompt_tokens": (
        "number", 32000, 1000, 1000000, None, "KAME_HEDGE_MAX_PROMPT_TOKENS",
        "Long-prompt limit (no longer used)",
        ("Not read since 1.9.0.7: requests beside a reply come from the decision core (one more model when the first is late, within a tenth of a model's requests); 'Speed' and 'Most parallel requests per call' still turn them off or cap them. This entry stays only so an older configuration that sets it still loads.")),
    "share_pool_health": (
        "flag", True, None, None, None, "KAME_SHARE_POOL_HEALTH",
        "Keep key health across restarts",
        (
            "On: holds are kept on disk (a hash of each key, never the key), so restarting Agent Zero "
            "does not spend calls on keys already known to be out.")),
    "key_reserve": (
        "text", "", None, None, None, "KAME_KEY_RESERVE",
        "Reserve keys",
        (
            "Keys listed here are used only when every other key of that model cannot "
            "answer, and are never used for a backup request. Put your paid keys here "
            "to spend your free quota first.")),
    "pacing_rpm_overrides": (
        "text", "", None, None, None, "KAME_PACING_RPM_OVERRIDES",
        "Per-model requests-per-minute limits",
        (
            "Tell the pacer what a provider really allows, e.g. 'google:gemini/gemini-2.5-flash=10, "
            "groq:*=30'. It is the most API Rotation will assume; a real per-minute refusal can still lower it, "
            "and nothing learned can raise it above this. Leave empty to let it learn from real answers "
            "and refusals.")),
    "key_region_overrides": (
        "text", "", None, None, None, "KAME_KEY_REGION_OVERRIDES",
        "Region per key",
        (
            "For regional providers (Vertex, Bedrock), name a key's region, e.g. 'key:a1b2c3=us-central1'"
            " — the key as the Events tab shows it (the six characters alone also work). It sets the "
            "region of the whole model on that endpoint, so refusals there do not rest the same model "
            "elsewhere. Auto-detected from the endpoint URL when left empty.")),
    "daily_quota_cooldown_seconds": (
        "number", 3600, 1, 86400, None, "KAME_DAILY_COOLDOWN",
        "Daily quota cooldown",
        (
            "How long a key rests after a daily or account-level refusal — a quota that is genuinely "
            "spent. The provider's own retry hint is ignored for these on purpose: for a spent daily "
            "quota it is often far too short. It does not govern a key the provider *refused* (a 401, a"
            " revoked key): that rests twenty seconds and is then offered last, because waiting is not "
            "what repairs one — and a key the provider names dead leaves rotation instead of resting.")),
    "max_hold_seconds": (
        "number", 3600, 60, 86400, None, "KAME_MAX_HOLD",
        "Ceiling on any hold",
        (
            "No credential sits out longer than this, whatever set the rest — a provider's own stated "
            "wait, the daily cooldown above, or this plugin's own escalation. Past it the key returns to "
            "selection and is probed; a refusal that repeats is held again, so a genuinely long outage "
            "costs about one refused request per interval instead of a healthy key sitting out for "
            "however long a provider claimed.")),
    "unsized_throttle_backoff": (
        "flag", True, None, None, None, "KAME_UNSIZED_BACKOFF",
        "Short ladder: bare RESOURCE_EXHAUSTED",
        (
            "Applies to one error only: an HTTP 429 whose structured status is RESOURCE_EXHAUSTED and "
            "that carries no retry number and no quotaId (Gemini's bare refusal). On, each consecutive "
            "repeat on the same key and model doubles that key's rest: 1s, then 2, 4, 8, 16, 32... up to "
            "the cap below, and never less than 'Rest after an unsized throttle'. With that rest at its "
            "30s default the key rests 30s for the first five refusals in a row, then 32 and 64; with it "
            "at 0 it rests 1, 2, 4... It resets the moment that key answers, or when a refusal carries a "
            "number the provider stated; a stated number is never multiplied. Every other throttle keeps "
            "the flat rest. Off, the rest never grows.")),
    "unsized_throttle_rest_seconds": (
        "number", 30, 0, 300, None, "KAME_UNSIZED_REST",
        "Rest after an unsized throttle",
        (
            "How long a credential rests after a per-minute or rate-limit refusal that never once named a"
            " number - no retry hint, no window. Measured on real traffic: a refused key retried within "
            "30s answered 0 of 73 times, and over the whole recorded corpus 30s avoids 388 of 413 "
            "avoidable refused calls while delaying 6 answers - the best return of any rest tried. Set to"
            " 0 to offer the credential again immediately instead (Gemini's bare RESOURCE_EXHAUSTED then "
            "follows the short ladder: 1, 2, 4... seconds). Clamped to 0-300; past 300 this is no longer "
            "an unsized throttle's business.")),
    "unsized_backoff_max_seconds": (
        "number", 64, 1, 3600, None, "KAME_UNSIZED_BACKOFF_MAX",
        "Where the ladder stops",
        (
            "The longest rest the bare RESOURCE_EXHAUSTED ladder above will reach. The default, 64, runs "
            "1, 2, 4, 8, 16, 32, 64 seconds and then holds at 64 (the steps under 'Rest after an unsized "
            "throttle' last as long as that rest): the fastest measured recovery for this error is "
            "23-34s, so going far past 64 only keeps a key out longer than it needed. Set it to 3600 for "
            "the uncapped doubling, up to an hour. The ceiling on any hold still bounds it. Clamped to "
            "1-3600.")),
    "stream_resume_limit": (
        "number", -1, -1, 10, None, "KAME_STREAM_RESUME_LIMIT",
        "Resume attempts per turn",
        (
            "Minus one (the default) continues while the answer makes progress; no-progress repetition "
            "still stops on evidence. Zero switches stitching off entirely. Explicit ceilings from one to"
            " ten retain their operator-selected limit. This is for plain text: Agent Zero's own chat reply is"
            " written again from the start, in place of the cut one, by the first model that answers.")),
    "kame_log_level": (
        "choice", "normal", None, None, ("silent", "normal", "verbose", "verbose+errors"), "",
        "Log verbosity",
        "How much API Rotation writes to the Agent Zero console."),
    "key_log_style": (
        "choice", "fingerprint", None, None, ("fingerprint", "prefix8"), "",
        "How keys appear in logs",
        "A fingerprint never leaks; prefix8 shows the first 8 characters."),
    "kame_log_full_errors": (
        "flag", False, None, None, None, "",
        "Show the full raw error",
        "Every failure also logs the provider's untruncated message."),
    "kame_unusable_response_limit": (
        "number", 5, 0, 100, None, "",
        "Floor for Agent Zero's unusable-response limit",
        (
            "Agent Zero stops a turn after this many unparseable answers in a row; API Rotation raises its limit "
            "to at least this. 0 leaves it alone.")),
    "voice_on_keys": (
        "flag", False, None, None, None, "KAME_VOICE_ON_KEYS",
        "Voice on my Gemini keys",
        (
            "The microphone and the spoken replies of Agent Zero use your Google keys instead of a model on your "
            "computer: about 3 seconds each, in the language you speak, and nothing heavy is loaded. What you say is "
            "sent to Google. Agent Zero's Whisper STT and Local TTS plugins stay on: their buttons are the ones used.")),
    "rotation_disabled": (
        "flag", False, None, None, None, "KAME_ROTATION_DISABLED",
        "Turn API Rotation off",
        (
            "Every call keeps the key Agent Zero resolved and failures follow Agent Zero's own retry "
            "rules. The plugin stays installed and does nothing.")),
    "spread_disabled": (
        "flag", False, None, None, None, "KAME_SPREAD_DISABLED",
        "Give back key selection",
        (
            "Cooldown sizing stays, but each call carries the first healthy key in the pool's order (the "
            "order you wrote them) instead of the least-loaded one.")),
    "carousel_disabled": (
        "flag", False, None, None, None, "KAME_CAROUSEL_DISABLED",
        "Stop rotating per call",
        (
            "Agent Zero's own key, retry ceiling and rotation rules come back. Cooldown sizing stays. "
            "This is the switch that stops a failed call trying the next key.")),
    "storm_collapse_disabled": (
        "flag", False, None, None, None, "KAME_STORM_COLLAPSE_DISABLED",
        "Log every failure during an outage",
        (
            "Repeated identical failures are written in full instead of being collapsed into a periodic "
            "count. Louder logs, same rotation.")),
    "live_status_disabled": (
        "flag", False, None, None, None, "KAME_LIVE_STATUS_DISABLED",
        "Hide the status line",
        (
            "Pool health and the recovery countdown stop appearing on the chat's status line. Rotation is"
            " unchanged.")),
    "stream_stitch_disabled": (
        "flag", False, None, None, None, "KAME_STREAM_STITCH_DISABLED",
        "Stop continuing cut answers",
        (
            "A plain-text answer cut off mid-stream starts again from the beginning instead of API Rotation"
            " continuing it on another key. Agent Zero's own chat reply always starts again, in place of the cut"
            " one.")),
    "refusal_recorder_disabled": (
        "flag", False, None, None, None, "KAME_RECORDER_DISABLED",
        "Stop recording refusals",
        (
            "API Rotation writes each refusal a provider sends to refusals.jsonl beside its own state — status, "
            "message and body, with API keys removed first — and decides nothing from it. It is there "
            "because the field that tells a per-minute quota from a per-day one could not be read before "
            "1.7.0.0, so it appears in no older log and no rule about it can be checked against real "
            "traffic. Writes only, never interrupts a call, and keeps the last ~8 MB (the file rotates). "
            "Turn this on to stop the writing.")),
    "call_timings_disabled": (
        "flag", False, None, None, None, "KAME_CALL_TIMINGS_DISABLED",
        "Stop timing calls",
        (
            "API Rotation writes one line per attempt to calls.jsonl beside its own state: how long until "
            "anything came back, how long until the answer started, how long the attempt took in total, "
            "and how much of the turn had already been spent waiting for a key. It exists so “is it slow,"
            " and whose fault is it” can be answered with numbers rather than from memory — a turn that "
            "took two minutes is a quota problem or a slow model, and those look identical from outside. "
            "No key, no prompt and no answer text is written; only durations, a model name and the same "
            "key fingerprint the panel already shows. Writes only, never interrupts a call, and keeps the"
            " last ~4 MB (the file rotates). Turn this on to stop the writing.")),
    "prompt_caching": (
        "choice", "auto", None, None, ("auto", "off"), "KAME_PROMPT_CACHING",
        "Prompt cache",
        (
            "Lets Agent Zero use the provider's prompt cache, which makes repeated long prompts much "
            "cheaper. Automatic turns it off by itself for a model that refuses it. Off never uses it.")),
    "hedging_disabled": (
        "flag", False, None, None, None, "KAME_HEDGING_DISABLED",
        "Stop adaptive hedging",
        (
            "When a reply is late, API Rotation asks your next model beside it (another key of the same model when "
            "no other model can answer) and uses whichever answers first: the moment one starts answering, the "
            "others are cut. Turn this on to stop every request beside a reply, everywhere: one request at a "
            "time, as 'Save requests (one at a time)' does.")),
}

#: 1.8.3.0 (A6): how much one setting changes what a person notices (Hermes `IMPACT`): high = every conversation,
#: medium = one situation, low = fine-tuning, escape = takes a job away from KAME, for diagnosis only.
IMPACT: Dict[str, str] = {
    "fallback_models": "high",
    "utility_fallback_models": "medium",
    "utility_fallback": "medium",
    "no_fallback_models": "low",
    "reserve_models": "medium",
    "preset_lists": "low",
    "model_switch": "high",
    "failover_after_seconds": "medium",
    "reply_notice": "medium",
    "max_total_wait_seconds": "high",
    "never_fall_back_to_another_model": "low",
    "hedge_mode": "high",
    "first_token_wait": "medium",
    "stream_silence_timeout_seconds": "low",
    "hedge_max_legs": "medium",
    "probe_burst_max_legs": "low",
    "hedge_budget_pct": "medium",
    "hedge_burst": "low",
    "hedge_quantile": "low",
    "hedge_cold_s": "low",
    "hedge_cold_reasoning_s": "low",
    "thought_quiet_s": "low",
    "answer_quiet_s": "low",
    "hedge_max_prompt_tokens": "low",
    "share_pool_health": "medium",
    "key_reserve": "low",
    "pacing_rpm_overrides": "low",
    "key_region_overrides": "low",
    "prompt_caching": "low",
    "daily_quota_cooldown_seconds": "medium",
    "max_hold_seconds": "medium",
    "unsized_throttle_backoff": "medium",
    "unsized_throttle_rest_seconds": "low",
    "unsized_backoff_max_seconds": "low",
    "stream_resume_limit": "low",
    "kame_log_level": "low",
    "key_log_style": "low",
    "kame_log_full_errors": "low",
    "kame_unusable_response_limit": "low",
    "voice_on_keys": "low",
    "rotation_disabled": "escape",
    "spread_disabled": "escape",
    "carousel_disabled": "escape",
    "storm_collapse_disabled": "escape",
    "live_status_disabled": "escape",
    "stream_stitch_disabled": "escape",
    "refusal_recorder_disabled": "escape",
    "call_timings_disabled": "escape",
    "hedging_disabled": "escape",
}

#: 1.8.3.0 (A6): one sentence per setting saying WHEN to change it (Hermes `_WHEN`). The help says what a setting does.
WHEN: Dict[str, str] = {
    "fallback_models": (
        "Add the models you would accept when yours is busy or out of quota. Put your best second "
        "choice first."),
    "model_switch": "Leave it on. Off if you would rather always wait for the model you picked.",
    "utility_fallback_models": "Add cheap models you would accept for background jobs when your utility model is busy.",
    "utility_fallback": "Leave on. Off if background jobs must always run on your utility model.",
    "no_fallback_models": "Only for a model whose replies must never come from another model.",
    "reserve_models": "Mark a small quick model you want only as the last resort. No mark: the quickest free model goes first.",
    "preset_lists": "Edit it in the Fallback models tab.",
    "failover_after_seconds": "Leave it: Fallback has its own switch.",
    "reply_notice": "Only another model, if a notice after every reply is too much.",
    "max_total_wait_seconds": "Change only if you would rather get an error than wait for your keys to come back.",
    "never_fall_back_to_another_model": "Only if you keep a fallback list but want API Rotation to wait for your keys anyway.",
    "hedge_mode": 'Leave off. Turn on only if every extra request costs you money.',
    "first_token_wait": (
        "Leave on Automatic. Set time only if a provider hangs in silence and Automatic is too "
        "patient for you."),
    "stream_silence_timeout_seconds": "Never: nothing reads it here since 1.9.0.7.",
    "hedge_max_legs": "Lower to 2 to allow at most one request beside a reply.",
    "probe_burst_max_legs": "Never: nothing reads it since 1.9.0.7.",
    "hedge_budget_pct": "Never: nothing reads it since 1.9.0.7.",
    "hedge_burst": "Never: nothing reads it since 1.9.0.7.",
    "hedge_quantile": "Rarely. Only naming a chat reads it since 1.9.0.7; lower = its backup sooner.",
    "hedge_cold_s": "Rarely. Only naming a chat reads it since 1.9.0.7, until the model's speed is learned.",
    "hedge_cold_reasoning_s": "Rarely. Same as above, for thinking models.",
    "thought_quiet_s": "Rarely. Only to turn the watch off (0) or to set one number for every model.",
    "answer_quiet_s": "Rarely. Only to turn the watch off (0) or to wait longer for a very slow model.",
    "hedge_max_prompt_tokens": "Never: nothing reads it since 1.9.0.7.",
    "share_pool_health": "Keep on, so a restart does not spend calls on keys already known to be out.",
    "key_reserve": "Only if some of your keys are paid and the others are free.",
    "prompt_caching": "Leave on Automatic. Off only if you never want the provider's cache used.",
    "pacing_rpm_overrides": "Only if you know a model's per-minute limit and API Rotation keeps hitting it.",
    "key_region_overrides": "Only if one key must be treated as a different region (Vertex, Bedrock).",
    "daily_quota_cooldown_seconds": "Only if your provider's daily quota resets at a known time API Rotation cannot read.",
    "max_hold_seconds": "The longest any key is ever benched. Lower it to retry spent keys sooner.",
    "unsized_throttle_backoff": "Keep on. A key refused again and again with a bare 'rate limit' rests a little longer each time.",
    "unsized_throttle_rest_seconds": "Rarely. The wait for a rate limit that states no time. 0 tries Gemini's bare refusal after 1, 2, 4… seconds.",
    "unsized_backoff_max_seconds": "Rarely. Where the growing rest stops.",
    "stream_resume_limit": "Rarely. Caps how often one cut answer is continued.",
    "kame_log_level": "Only when you are looking for a problem in Agent Zero's console.",
    "key_log_style": "Rarely. Leave it on fingerprint unless you must match a key against your own records.",
    "kame_log_full_errors": "Only when you are looking for a problem.",
    "voice_on_keys": "If you talk to Agent Zero and the local voice is slow, heavy, or hears the wrong language.",
    "kame_unusable_response_limit": "Rarely.Raise it if a model that sometimes answers badly keeps ending your tasks.",
    "rotation_disabled": "Only to check whether API Rotation is behind a problem. Everything goes back to plain Agent Zero.",
    "spread_disabled": "Only to check whether this part of API Rotation is behind a problem.",
    "carousel_disabled": "Only to check whether this part of API Rotation is behind a problem.",
    "storm_collapse_disabled": "Only to check whether this part of API Rotation is behind a problem.",
    "live_status_disabled": "Only to check whether this part of API Rotation is behind a problem.",
    "stream_stitch_disabled": "Only to check whether this part of API Rotation is behind a problem.",
    "refusal_recorder_disabled": "Only to check whether this part of API Rotation is behind a problem.",
    "call_timings_disabled": "Only to check whether this part of API Rotation is behind a problem.",
    "hedging_disabled": "Only to check whether this part of API Rotation is behind a problem.",
}

#: 1.8.4.0 (U5). The ONE line a quick control shows under its title; everything else moves behind
#: its "Why?" toggle. Only the three quick controls have one. The words are identical in the Hermes
#: port (settings words are shared, decisions/0015).
LINE: Dict[str, str] = {
    "hedge_mode": "How hard API Rotation works to answer sooner.",
    "model_switch": "When your model cannot answer, the next one on your list does.",
    "reply_notice": "A short notice after each reply.",
}

#: 1.8.3.0 (A6): the long text of a setting, shown as the tooltip over its sentence (Hermes `_DETAIL`);
#: a setting without one shows its sentence.
DETAIL: Dict[str, str] = {
    "failover_after_seconds": (
        "Works only when you have set fallback models in the Fallback models tab; with no list "
        "nothing ever switches. An older setting, read only as 0, which keeps every reply on the model you "
        "picked, as Fallback off. Any other number changes nothing: "
        "your next model is asked beside a late reply, inside API Rotation, at a time it learns from the "
        "model. Agent Zero's own model setting is not touched: the next reply starts on the model you "
        "picked again."),
    "max_total_wait_seconds": (
        "Unset, a chat waits for as long as every key is resting: each key's own rest is already "
        "capped by the ceiling above, and the call retries the moment one returns, so a spent quota "
        "ends with an answer on the same model. Any value you set wins: 0 means never stop waiting; a"
        " number bounds the wait and hands Agent Zero the provider's original refusal, which ends its"
        " task."),
    "never_fall_back_to_another_model": (
        "API Rotation itself never chooses a model. Off (the default): if you have set fallback models in the"
        " Fallback models tab, they are used automatically when your model is busy, out of today's quota or "
        "has every key resting, and beside a reply that is late; the next reply starts on your model again. "
        "With no list nothing ever switches."
        " On: your list is ignored and API Rotation waits for your keys however long that takes."),
    "hedge_mode": (
        'When a reply is late, API Rotation asks your next model beside it (another key of the same model '
        "when no other model can answer) and uses whichever answers first; it learns each model's usual "
        'first word. On free keys (a daily limit, no bill) another model of your list is asked at the same '
        'time, so one slow model does not hold the reply. On: one request at a time.'),
    # 1.9.0.7: no "stream_silence_timeout_seconds" tooltip - nothing here reads it (its sentence says so).
    "share_pool_health": (
        "Holds are written to one file beside the plugin's other state, as a hash of each key and "
        "never the key, so a bench or a success is still known after Agent Zero restarts, and by "
        "every Agent Zero process that uses the same keys. Off, each process learns a key's rest and "
        "its recovery on its own and starts from zero after a restart. Turning this on never makes a "
        "hold longer than the ceiling above already allows."),
}

#: 1.8.3.0 (A6): the settings a first-time reader can skip (Hermes `_ADVANCED`): hidden behind "Show advanced settings"
#: until changed. The switches of the Troubleshooting shelf are folded on a card of their own instead.
ADVANCED = frozenset({
    "max_total_wait_seconds",
    "never_fall_back_to_another_model",
    "hedge_max_legs",
    "probe_burst_max_legs",
    "hedge_budget_pct",
    "hedge_burst",
    "hedge_quantile",
    "hedge_cold_s",
    "hedge_cold_reasoning_s",
    "thought_quiet_s",
    "answer_quiet_s",
    "hedge_max_prompt_tokens",
    "share_pool_health",
    "key_reserve",
    "pacing_rpm_overrides",
    "key_region_overrides",
    "daily_quota_cooldown_seconds",
    "max_hold_seconds",
    "unsized_throttle_backoff",
    "unsized_throttle_rest_seconds",
    "unsized_backoff_max_seconds",
    "stream_resume_limit",
    "prompt_caching",
    "key_log_style",
    "kame_log_full_errors",
    "kame_unusable_response_limit",
})

#: Units, whole-number counts, floors ('0 or at least') and consequential switches (Hermes `UNITS`,
#: `_NUMBER_INTEGRAL`, `_NUMBER_FLOOR_ABOVE_ZERO`, `CONSEQUENTIAL`).
UNITS: Dict[str, str] = {
    "failover_after_seconds": "seconds",
    "max_total_wait_seconds": "seconds",
    "stream_silence_timeout_seconds": "seconds",
    "hedge_max_legs": "legs",
    "probe_burst_max_legs": "keys",
    "hedge_budget_pct": "% of calls",
    "hedge_burst": "backups",
    "hedge_quantile": "percentile",
    "hedge_cold_s": "seconds",
    "hedge_cold_reasoning_s": "seconds",
    "thought_quiet_s": "seconds",
    "answer_quiet_s": "seconds",
    "hedge_max_prompt_tokens": "tokens",
    "daily_quota_cooldown_seconds": "seconds",
    "max_hold_seconds": "seconds",
    "unsized_throttle_rest_seconds": "seconds",
    "unsized_backoff_max_seconds": "seconds",
    "stream_resume_limit": "times",
}
INTEGRAL = frozenset({"hedge_max_legs", "probe_burst_max_legs", "hedge_burst", "hedge_max_prompt_tokens", "stream_resume_limit"})
OFF_OR_AT_LEAST: Dict[str, float] = {"stream_silence_timeout_seconds": 5.0}
CONSEQUENTIAL = frozenset({"rotation_disabled", "carousel_disabled"})

#: 1.8.4.0: settings that still load (config, ``KAME_`` environment, ``/kame get`` and ``/kame set``)
#: but are on no shelf of the settings page (Hermes ``settings.HIDDEN``). ``key_reserve``: the owner,
#: 2026-11-08, a box someone must fill in before it does anything goes against "nothing to
#: configure", and his fallback list already covers a paid key on another provider. Empty (the
#: default) leaves every pick as in 1.8.3.1.
#: 1.9.1.6 (owner point 281): ``model_switch`` and ``failover_after_seconds``. Fallback is on or off, by the switch of
#: the list itself (the small menu and the Overview draw the same one); "Set time" worked as Automatic since 1.9.0.7,
#: and how long to wait is "Wait for the first token". An older "timed" is still read: 0 seconds is off.
HIDDEN = frozenset({"key_reserve", "model_switch", "failover_after_seconds"})


#: 1.8.2.9 (U4): the shelves of the settings page, ``(id, title, note, keys)``, in the order they
#: are shown. Hermes' five, with its titles and notes word for word, and one more after "Rest
#: times" for what exists only in Agent Zero. 1.8.3.0 (A6): the keys on each shelf are Hermes' keys
#: in Hermes' order (its ``disabled`` is ``rotation_disabled`` here); ``resolver_disabled`` and
#: ``quota_id_disabled`` have no function behind them in Agent Zero (decisions/0015).
GROUPS = (
    ("extra", "If your model cannot answer",
     "When your provider is busy, every key of your model is resting, or a reply takes too long.",
     ("reply_notice", "max_total_wait_seconds", "never_fall_back_to_another_model")),
    ("speed", "Speed",
     "How API Rotation keeps answers fast. Already tuned; the first two are the ones worth knowing.",
     ("hedge_mode", "first_token_wait", "stream_silence_timeout_seconds", "hedge_max_legs",
      "probe_burst_max_legs", "hedge_budget_pct", "hedge_burst", "hedge_quantile", "hedge_cold_s",
      "hedge_cold_reasoning_s", "thought_quiet_s", "answer_quiet_s", "hedge_max_prompt_tokens")),
    ("keyring", "Your API keys",
     "One key per account (for Gemini, one per Google project): every key brings its own quota, "
     "and API Rotation rotates between them.",
     ("share_pool_health", "pacing_rpm_overrides", "key_region_overrides")),
    ("tuning", "Rest times (advanced)",
     "How long a refused key sits out. The provider's own numbers always win; these are the "
     "fallbacks and ceilings.",
     ("daily_quota_cooldown_seconds", "max_hold_seconds", "unsized_throttle_backoff",
      "unsized_throttle_rest_seconds", "unsized_backoff_max_seconds", "stream_resume_limit")),
    ("agentzero", "Agent Zero log and chat",
     "How API Rotation talks in Agent Zero's chat line and log. These exist only in the Agent Zero version.",
     ("voice_on_keys", "kame_log_level", "key_log_style", "kame_log_full_errors", "kame_unusable_response_limit",
      "prompt_caching")),
    ("off", "Troubleshooting: turn parts of API Rotation off",
     "Each switch turns one part of API Rotation off and gives that job back to Agent Zero. For finding "
     "out whether API Rotation is behind a problem. Leave them alone unless something is wrong.",
     ("rotation_disabled", "spread_disabled", "carousel_disabled", "storm_collapse_disabled",
      "live_status_disabled", "stream_stitch_disabled", "refusal_recorder_disabled",
      "call_timings_disabled", "hedging_disabled")),
)

_GROUP_OF = {key: group for group, _title, _note, keys in GROUPS for key in keys}
_GROUP_OF["fallback_models"] = "fallback"        # edited in its own tab, not on this shelf list
#: 1.9.0.9 (decisions/0009): the lane settings, edited in the Fallback models tab (Main model | Utility model) and the
#: chip's menu; Agent Zero-only (Hermes has no utility model), so on no shelf of the shared layout.
LANE_SETTINGS = ("utility_fallback_models", "utility_fallback", "no_fallback_models", "reserve_models", "preset_lists")
for _own_tab in LANE_SETTINGS:
    _GROUP_OF[_own_tab] = "fallback"
_UNGROUPED = "tuning"                            # as in Hermes: a wrong shelf is a small confusion


def group_of(name: str) -> str:
    """Which shelf one setting belongs on."""
    return _GROUP_OF.get(name, _UNGROUPED)


def groups() -> tuple:
    """The shelves for a panel that has to title and explain each one."""
    return tuple({"id": g, "title": t, "note": n, "keys": list(k), "folded": g == "off",
                  "shows_fallback": g == "extra", "shows_keys": g == "keyring"}
                 for g, t, n, k in GROUPS)


#: 1.8.3.0 (A6): on the settings page for everybody - every setting that is not in ``ADVANCED`` (Hermes'
#: ``_ADVANCED``). The rest is under "Show advanced settings"; a changed one is never hidden. The
#: fallback list has its own tab; the switches of the last shelf are folded on a card of their own.
VISIBLE = tuple(key for _g, _t, _n, keys in GROUPS if _g != "off" for key in keys if key not in ADVANCED)
#: 1.9.1.1 (owner points 124, 125): a choice shown as one switch - the stored value when on, and when off (Hermes'
#: settings.py SWITCH): "Save requests (one at a time)", off by default.
SWITCH = {"hedge_mode": ("off", "adaptive")}
#: 1.8.2.8: what each choice is called on screen, in the order it is shown.
CHOICE_LABELS = {
    "hedge_mode": (("adaptive", "Off"), ("off", "On")),      # 1.9.1.1: one switch; "max" still loads as "Off"
    "model_switch": (("auto", "On"), ("never", "Off")),
    "first_token_wait": (("auto", "Automatic"), ("timed", "Set time"), ("off", "Off")),
    "reply_notice": (("always", "Every reply"), ("switches", "Only another model"), ("never", "Never")),
    "prompt_caching": (("auto", "Automatic"), ("off", "Off")),
    "utility_fallback": (("on", "On"), ("off", "Off")),
}
#: 1.8.2.8: a number shown only under one answer of a choice.
DEPENDS_ON = {
    "stream_silence_timeout_seconds": ("first_token_wait", "timed"),
}
#: Switches that turn a part of KAME off: a folded card of their own.
TROUBLESHOOTING = GROUPS[-1][3]

#: 1.8.2.8: the number each choice replaced, its default, and what 0 meant.
LEGACY_NUMBER = {
    "model_switch": ("failover_after_seconds", 60.0, "never"),
    "first_token_wait": ("stream_silence_timeout_seconds", 0.0, "off"),
}


#: 1.8.2.9: the speed words are Hermes' (settings.py `choice_labels_now`, `choice_help_now`,
#: `CHOICE_FOOTNOTE`), text for text; none of the sentences names the host.
#: 1.9.0.7 (2026-12-06): they promised a cap from `hedge_budget_pct` ("Balanced · up to 1.1x", "at most about 10%
#: more requests") and a Faster that races sooner and steps back for 10 minutes. Nothing reads the budget since
#: 1.9.0.7 and one rule of the decision core sets when a late reply is raced, for Balanced and Faster alike, so the
#: words say what each mode does and the counter under the buttons says what was spent.
HEDGE_MODE = "hedge_mode"


def choice_labels_now(name: str, pct: Optional[float] = None) -> Dict[str, str]:
    """The words each choice is shown with, by stored value. ``pct`` (the old budget) is ignored since 1.9.0.7."""
    labels = dict(CHOICE_LABELS.get(name, ()))
    if name == HEDGE_MODE:
        labels = {"off": "On", "adaptive": "Off", "max": "Off"}
    return labels


def choice_help_now(name: str, pct: Optional[float] = None) -> Dict[str, str]:
    """One plain sentence per choice, shown under the buttons for the chosen one. ``pct`` is ignored since 1.9.0.7."""
    if name != HEDGE_MODE:
        return {}
    return {
        "off": 'One request at a time, never more: the cheapest, and a slow reply simply waits.',
        "adaptive": ('When a model is slow, API Rotation asks other keys or models beside it and shows '
                      'the first answer; the line below shows what was really spent.'),
        "max": ('When a model is slow, API Rotation asks other keys or models beside it and shows the '
                 'first answer; the line below shows what was really spent.'),
    }


#: 1.8.2.9. One line under the speed buttons (not for Saver): what the choice's sentence leaves out.
CHOICE_FOOTNOTE: Dict[str, str] = {
    HEDGE_MODE: ('It may also ask a model of your list that is usually much faster at its own usual time, '
                 'and a reply whose every request stays silent far past its usual time up to three more '
                 'times, one at a time. On free keys (the provider told their daily limit) a silent '
                 'reply also asks other models of your list, or other keys of the same one, the likeliest to '
                 'answer first, and when your model is sometimes very late one or two of them leave together '
                 'with the reply, as long as the day has requests to spare: sixteen at most, not counting one '
                 'refused for its quota - the line below shows what was really spent.'),
}


def choice_from_config(cfg: dict, name: str) -> str:
    """The 1.8.2.8 choice a saved configuration means.

    Saved by 1.8.2.8: the choice itself. Saved before it existed: a number left
    at its default is ``auto``, 0 is ``never`` / ``off``, any other number is
    ``timed`` - so a person who chose a time keeps it.
    """
    cfg = cfg or {}
    value = str(cfg.get(name) or "").strip().lower()
    if value in (SETTINGS[name][4] or ()):
        return value
    number, number_default, zero = LEGACY_NUMBER[name]
    try:
        n = float(cfg.get(number, number_default))
    except (TypeError, ValueError):
        n = number_default
    if n == number_default:
        return "auto"
    return zero if n <= 0 else "timed"


_TRUE = ("1", "true", "on", "yes")
_FALSE = ("0", "false", "off", "no")


#: 1.8.3.0 (A6): Agent Zero's old names for two switches that Hermes names the other way round. The
#: old key is still read from a saved configuration and still accepted by `/kame set`; it means the
#: opposite of the new one. ``old name -> new name``.
LEGACY = {
    "kame_collapse_storm_logs": "storm_collapse_disabled",
    "kame_wait_notice": "live_status_disabled",
}


def canonical(name: str, raw: Any = None) -> Tuple[str, Any]:
    """``(current name, value)`` for a name a person may still type: a legacy one is turned round."""
    new = LEGACY.get(str(name).strip())
    if new is None:
        return name, raw
    text = str(raw).strip().lower()
    if text in _TRUE:
        return new, False
    if text in _FALSE:
        return new, True
    return new, raw


def _as_typed(text: str) -> str:
    """What was typed, to say it back; a long word may be an API key pasted in the wrong field (1.9.1.6)."""
    return repr(text) if len(text) < 16 else "what was typed"


def name_typed(name: str) -> str:
    """A setting's name nobody knows, to say it back: it is small letters and ``_``. Anything else may be a key (1.9.1.6)."""
    return f"`{name}`" if name.replace("_", "").isalpha() and name.islower() and len(name) < 48 else "That"


def parse(name: str, raw: Any) -> Tuple[bool, Any, str]:
    """``(ok, value, message)`` for one setting and one typed value.

    The words of a refusal are Hermes' (`settings.parse`), so the panel and `/kame set` say the same
    thing on both hosts.
    """
    name, raw = canonical(name, raw)
    row = SETTINGS.get(name)
    if row is None:
        return False, None, f"{name_typed(str(name))} is not an API Rotation setting. `/kame get` lists them."
    kind, _default, low, high, choices = row[0], row[1], row[2], row[3], row[4]
    text = str(raw).strip() if raw is not None else ""
    lowered = text.lower()
    if kind == "flag":
        if lowered in _TRUE:
            return True, True, ""
        if lowered in _FALSE:
            return True, False, ""
        return False, None, f"{name} takes true or false; {_as_typed(text)} is neither"
    if kind == "text":
        value = text
        limit = 32000 if name == "preset_lists" else 4000     # 1.9.0.9: two lists for each preset
        if len(value) > limit:
            return False, None, f"{name} is at most {limit} characters."
        return True, value, ""
    if kind == "choice":
        if lowered in choices:
            return True, lowered, ""
        return False, None, f"{name} accepts {', '.join(sorted(choices))}; {_as_typed(text)} is not one of them"
    try:
        number = float(text)
    except ValueError:
        number = float("nan")
    if number != number:
        return False, None, f"{name} takes a number of {UNITS.get(name, 'seconds')}; {_as_typed(text)} is not one"
    if number < low or number > high:
        return False, None, f"{name} accepts {low:g} to {high:g}; {number:g} is outside that"
    floor = OFF_OR_AT_LEAST.get(name)
    if floor is not None and 0.0 < number < floor:
        return False, None, (f"{name} is either 0 (off) or at least {floor:g} — anything shorter "
                             "fires while a healthy provider is still connecting")
    if name in INTEGRAL and number != int(number):
        return False, None, f"{name} counts whole things; {number:g} is not a whole number"
    return True, int(number) if number.is_integer() else number, ""


def default(name: str) -> Any:
    row = SETTINGS.get(name)
    return None if row is None else row[1]


def env_name(name: str) -> str:
    row = SETTINGS.get(name)
    return "" if row is None else row[5]


def env_override(name: str, environ: Optional[dict] = None) -> str:
    """The environment variable currently overriding this setting, if any."""
    import os

    environ = os.environ if environ is None else environ
    var = env_name(name).split(" ")[0]
    if var and str(environ.get(var, "")).strip():
        return var
    return ""
