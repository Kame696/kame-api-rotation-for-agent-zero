# 🐢⚡ KAME for Agent Zero: every detail

Nothing here is needed to use KAME. The short page is the [README](README.md); versions and tests are in the [history](HISTORY.md).

[🔧 Install by hand, and your keys](#install) · [🖥️ Every screen](#screens) · [🔬 Each step of a reply](#how) · [🆚 KAME vs round-robin, point by point](#vs) · [🧠 How KAME reads every error](#errors) · [⚙️ Settings](#settings) · [💬 Commands and the log](#commands) · [🧩 Everything inside](#inside) · [🏎️ How fast? Measured live](#fast) · [🧭 KAME and the big gateways](#gateways) · [🤖 What your agent knows](#agents) · [🔒 Privacy, in full](#privacy) · [❓ More questions](#faq)

---

<a id="install"></a>
## 🔧 Install by hand, and your keys

### Install

**From the Agent Zero Plugin Hub** — search for **KAME** and install.

**Or by hand** — copy this repository into your Agent Zero's user plugins folder as `api_rotation_by_kame`:

```
/a0/usr/plugins/api_rotation_by_kame/
```

Then **restart Agent Zero** once. Look for `🐢⚡ KAME v1.9.1.9 — ACTIVE` in the log.

| | |
|---|---|
| **Needs** | Agent Zero v1.14+ or the V2 line — nothing else, no extra package |
| **Configuration** | none required |
| **Uninstall** | run `/kame-keys undo` first (Agent Zero then keeps one key per provider), then remove the folder; `hooks.py` reverts every patch |

<a id="keys"></a>

### Add your keys

In **Agent Zero → Settings → Model Provider**, in your provider's **API key** field, **delete the key that is there** and paste **all your keys for that provider, separated by commas**. Do the same for every provider you use, and save. The file `/a0/usr/.env` works too:

```
API_KEY_GOOGLE=AIza...key1,AIza...key2,AIza...key3
API_KEY_GROQ=gsk_...key1,gsk_...key2
```

More keys add quota only when each has its own: Gemini counts per project, and on OpenRouter more keys do not raise the limits.

One key works too: a stalled reply is asked again on it and a busy model hands the reply to your next one; more keys add rotation.

Or from any chat: `/kame-keys add AIza...,AIza...` (the provider is read from the
prefix; name it when it cannot be: `/kame-keys add deepseek sk-...,sk-...`), or
`/kame-keys import google keys.txt` to keep the keys out of the chat history.
Keys already there are skipped, and the previous `.env` is saved beside it as
`.env.kame-<timestamp>.bak` (plaintext like the `.env`, last 5 kept).

<a id="screens"></a>
## 🖥️ Every screen

<p align="center"><img src="https://raw.githubusercontent.com/Kame696/kame-api-rotation/main/assets/agent-zero-models.png" alt="KAME in Agent Zero, Overview: one ring per model, one slice per key, in the order the models are asked" width="90%" /></p>

<p align="center"><img src="https://raw.githubusercontent.com/Kame696/kame-api-rotation/main/assets/agent-zero-menu.png" alt="KAME's small menu beside the message box: models, free keys and the fallback switch" width="42%" /></p>

<sub>Drawn from the plugin's own page with sample data. Keys never appear on it.</sub>

- **The API Rotation page** (central menu → **API Rotation**): what is happening in three sentences, one ring per model in the order of your list, and what KAME did. Click a ring to see that model's keys, with **Wake this model** and **Try this model now**. Tabs: **Overview**, **Settings**, **Fallback models**, **Events** and **Background jobs**.
- **The chip beside the message box:** how many keys are ready right now; a click shows every model and the last decisions.
- **The wait, on the chat's own status line:** which model or key KAME waits for, and when it is back. Counts only, never a key; nothing is added to the chat or to the model's history. `kame_wait_notice` turns it off.

<details>
<summary><b>💬 Commands and the log</b></summary>

- **`/kame`** — build, pools, what is ready. **`/kame doctor`** — every kind of refusal beside the rest it got, how often it happened, and anything only a person can fix.
- **`/kame events`** — the last decisions, newest first: which key was refused and why, which took over, which answered, when the pool waited, when a setting changed.
- **`/kame get` · `/kame set <name> <value>` · `/kame reset <name|all>`** — every setting from the chat, in force on the next call. **`/kame clear-pool`** — every key starts again from zero.
- **`/kame-quota`** — per key and model: resting or ready, back in how long, and why. **`/kame-keys`** — add, import and inspect keys in bulk, masked.
- **One line per decision in the log**, with the key as an anonymous fingerprint (`k3f9a1`):

```
[KAME] Util|gemini-3.8-flash kfb76c ⏳ 503 server-busy → key cooled 1s · rotating to next key...
[KAME] Util|gemini-3.8-flash ✅ kaa51d · 2 rotations
[KAME] Chat|gemini-3.8-flash k0a770 ⏳ 429 per-minute → key waits 4s · rotating to next key... [backoff.3]
```

</details>

<details>
<summary><b>Everything inside</b></summary>

| | What it gives you |
|---|---|
| 🆔 **Identity-aware health** | Health per `provider:model` — a 429 on one model does not disable the key on another |
| 📊 **Predictive selection** | 60-second window per key; the least-loaded key wins, least recently used breaks the tie |
| 🛡️ **Anti-dogpile + anti-herd** | A key counts as busy the moment it is handed out, so concurrent calls pick different keys |
| 💤 **ETA-driven sleep** | When every key rests, sleep until the soonest recovery (checked at least every 60s, with a little jitter) — never call with a resting key |
| 🎯 **Evidence-sized rests** | The provider's number whenever it states one; [every case is here](#errors) |
| 🪜 **Bare RESOURCE_EXHAUSTED** | Next key at once; the refused one rests 30 s, up to 64 s while it keeps refusing; an answer clears it |
| ⛔ **One-hour ceiling** | No hold survives `max_hold_seconds`, whatever set it |
| 🤝 **Delegated execution** | Agent Zero makes the call; KAME picks the key and binds to A0's model layer by shape, so A0 updates rarely break it |
| 📦 **Compression through the carousel** | History summarisation rotates keys too |
| 🔒 **Rate-limiter lock fix** | Replaces an `asyncio.Lock` that could deadlock under a specific concurrency pattern |
| 🧯 **Unusable-response floor** | Raises A0's "stop after N unparseable replies" to a floor (default 5), never a ceiling |
| 💬 **The wait, said out loud** | The chat's own status line tells which key or model it waits for |
| 🗂️ **Events timeline** | The last 150 decisions in memory — refused, took over, answered, waited, handed back, setting changed |
| 📝 **Refusal recorder** | Every refusal to `refusals.jsonl`, keys removed first, rotating (keeps the last ~8 MB) — evidence for the next rule, decides nothing |
| ⏱️ **Call timings** | One line per attempt to `calls.jsonl`: time to first sign, to first text, total, time already waited — no key, prompt or answer; rotating, keeps the last ~4 MB |
| 💾 **Key health across restarts** | Holds kept on disk as hashes; a restart does not re-spend calls on keys known to be out, and never holds past the ceiling |
| 🔌 **Off switches** | Turn KAME off, give back key selection, or stop rotating per call — without uninstalling |
| 🐢 **Same as the Hermes port** | Same error reader, same settings, same environment variables, same commands |
| 🧹 **Clean uninstall** | Every patch reverted by `hooks.py` |

</details>

<a id="how"></a>
## 🔬 Each step of a reply

<table>
<tr><th>Step</th><th>What KAME does</th></tr>
<tr><td>🔑 Pick</td><td>The key with the fewest requests in the last 60 s; a key is marked busy the moment it is handed out, so parallel agents spread across keys.</td></tr>
<tr><td>🏁 Race</td><td>Silent at about 2× its usual first word: your next model gets the request too (another key of the same model when no other can answer), and a third one if both stay silent. On keys whose provider stated a free daily limit it may leave earlier, to the model or key expected to answer sooner, while the day has requests to spare. A reply that thinks and then goes quiet is asked again; one that stops half-way is continued. First to answer wins.</td></tr>
<tr><td>💤 Rest</td><td>As long as the provider says, never more than an hour. A spent key still works on your other models.</td></tr>
<tr><td>🔀 Fallback</td><td>Your fallback models, one per line, in the KAME settings. Only models <b>you</b> listed, never after part of the reply is on screen, for any model a reply starts on (that model, then your main model, then the rest of the list), and the model you picked comes back as soon as it answers well.</td></tr>
</table>

<a id="vs"></a>
## 🆚 KAME vs round-robin, point by point

**Agent Zero alone is a plain round-robin.** It takes your keys in turn and does not remember which one was refused. A refused call gets two more tries, then an error; the next call takes the next key, healthy or not.

<sub>Agent Zero read at its source on 2026-12-23 (v2.16). The ten projects in the [comparison picture](README.md#why) were read on 2026-12-24, their pages and a code search: "none" is what that found, not a proof that none exists.</sub>

Most key rotators cycle keys in order and retry on a timer. KAME decides from the refusal itself.

| | Round-robin rotator | **KAME** |
|---|---|---|
| Which key is next | the next one in the list | **the least-loaded healthy key** (60-second window) |
| Parallel calls | all start on the same key | **spread across keys** (marked busy at hand-out) |
| After a 429 | retry on a fixed backoff | **the provider's own `retryDelay` / `Retry-After`, to the second** |
| Per-minute vs daily quota | same treatment | **told apart** (`quotaId`, reset hints, the pool's own behaviour) |
| Gemini bare `RESOURCE_EXHAUSTED` | fixed backoff or hammering | **your next key at once; the refused one rests 30 s, longer only if it keeps refusing** |
| Outage (5xx) | punishes every key | **1s, never escalates** — the key was never at fault |
| A key spent on one model | benched everywhere | **still used on your other models** |
| All keys resting | error, run over | **sleeps until the first recovery, and says so in the chat** |
| Longest a healthy key can be lost | whatever the provider claimed | **1 hour** (`max_hold_seconds`) |

<a id="errors"></a>
## 🧠 How KAME reads every error

Every refusal is sized from what the provider actually sent. Decisions are made on the payload, never on the provider's name, so a provider that did not exist when this was written is covered by the same rules.

| The provider says | KAME does |
|---|---|
| **429 with a stated wait** (`retryDelay`, `Retry-After`, "retry in N s") | rests that key **exactly that long**, up to the 1-hour ceiling |
| **Gemini `429 RESOURCE_EXHAUSTED`, no number at all** | rests it **30 s**, then 32 and 64 s from the sixth refusal in a row; an answer clears it. With `unsized_throttle_rest_seconds` at 0: 1, 2, 4, 8 … 64 s |
| **Any other throttle with no number** | a flat **30s** — measured: retried sooner, a refused key answered 0 of 73 times |
| **A daily quota** (e.g. `PerDay` in `quotaId`) | re-probes in **5 minutes** while other keys still answer; rests **1 hour** once the whole pool has been silent for 20 minutes |
| **Out of credit** | **1 hour**, and the key rests on **every model** of that provider — the account is empty, not the model |
| **5xx / overloaded** | **1 second**, never escalates — an outage is not the key's fault |
| **Timeout** (the attempt really waited) | next key at once; the key is not rested |
| **A connection that never opened** | 3 seconds, so a network outage cannot turn into a tight loop |
| **Bare 401** | 20s, doubling on a repeat, out of rotation after 3 in a row |
| **"This key is invalid / revoked"** | out of rotation at once — replace it and it comes back by itself |
| **403 for one model only** | that key skips that model and keeps working on the others |
| **Anything it cannot size** | a short rest and the next key; the error is never swallowed silently |
| **A reply cut mid-stream** after words were shown | the next key is sent what you saw and goes on from there; only new words reach the chat |
| **Accepted, then silence** (with `stream_silence_timeout_seconds` set) | that key is dropped after the wait and the next one tried |
| **An error that has to go back to Agent Zero** | ends with one line telling the agent whether retrying helps: a temporary issue, a spent daily quota, or a cause only you can fix |

<a id="settings"></a>
## ⚙️ Settings

Nothing needs changing. Ten settings are on show (the first two of each shelf); the rest sit under **Show advanced settings**, and the switches that turn a part of KAME off are folded under **Troubleshooting**. The shelves, their names and their sentences are the Hermes port's, plus one shelf only Agent Zero has. Every setting is also on the API Rotation page and in `/kame get` / `/kame set`; most read an environment variable with the **same name as on the Hermes port** (the environment wins).

| Setting | Default | What it does |
|---|---|---|
| `fallback_models` | empty | Your fallback models, one `provider/model` per line (optional `@ api_base`), edited in rows on the **Fallback models** tab of the API Rotation page (a line written by hand is kept as it is). When your chat model cannot answer and nothing has been shown yet, the first that can answers. Empty = never switch (`KAME_FALLBACK_MODELS`) |
| `model_switch` | `auto` | *Fallback*: your list is one pool with your chat model first. `auto` asks your next model at once when your model is busy, out of today's quota or has every key resting, and beside a reply that is late (about twice your model's usual first word, at most 22 s, 30 s for a thinking model; learned); the first to answer is shown and the next reply starts on your chat model again while it answers well; `never` waits for your keys. On screen it is the on/off switch of your list; an older `timed` still loads and works as `auto` (`KAME_MODEL_SWITCH`) |
| `failover_after_seconds` | `60` | No longer used and on no screen. Kept for an older configuration with `model_switch: timed`, where `0` still turns fallback off (`KAME_FAILOVER_AFTER`) |
| `reserve_models` | empty | *Reserve*: the models you marked with **R** in your lists. They answer only when the models without the mark all have a problem at that moment: they refused, or stay silent past 5 seconds. A saved preset keeps its marks |
| `voice_on_keys` | off | *Voice on my Gemini keys*: Agent Zero's microphone and spoken replies use your Google keys instead of a model on your computer. What you say is sent to Google |
| `reply_notice` | `never` | One line when a reply ends: its time and the model of each step; `switches` = only when a fallback model answered; `always` = every reply. Off by default since 1.9.0.9: Agent Zero shows progress in its own bar, and the chip's menu lists the last replies (`KAME_REPLY_NOTICE`) |
| `max_total_wait_seconds` | `0` | *Give up after* (advanced): `0` = never give up, wait for a key or use the fallback list; a number gives up with the error after that long (`KAME_MAX_TOTAL_WAIT`) |
| `hedge_mode` | `adaptive` | "Save requests (one at a time)": off (`adaptive`, the default) a late reply is asked on your next model too (another key of the same model when no other model can answer) and the first answer is shown; on free keys (the provider told their daily limit), when your model is sometimes very late and the day has requests to spare, one or two requests to your list leave with the reply; on (`off`) one request at a time. A saved `max` reads as off. The panel's counter shows the extra requests really sent (`KAME_HEDGE_MODE`) |
| `probe_burst_max_legs` | `16` | Not read since 1.9.0.7: a model out of quota is walked one key at a time beside your next model, never in a burst (`KAME_PROBE_BURST`) |
| `first_token_wait` | `auto` | Wait for the first token: `auto` never cuts a silent request on a timer: a second request races it (your next model at about twice your model's usual first word, 6 s before it is measured, 12 s for a thinking model; alone, another key of the same model after 6 s, 30 s for thinking models, then at its slowest usual first word) and a request still silent after 600 s at least ends as a dead connection; never a local model. Since 1.9.0.7 `timed` and `off` work as `auto` in Agent Zero (`KAME_FIRST_TOKEN_WAIT`) |
| `stream_silence_timeout_seconds` | `0` | Not read in Agent Zero since 1.9.0.7 (Hermes reads it with `first_token_wait: timed`); kept so an older configuration still loads (`KAME_STREAM_SILENCE_TIMEOUT`) |
| `stream_resume_limit` | `-1` | Plain text cut mid-stream is continued on the next key (after 5 seconds, on another model of your list too) from where it stopped, shown once (Agent Zero's own chat reply is written again from the start, in place of the cut one); `-1` = while it progresses, `0` = start again (`KAME_STREAM_RESUME_LIMIT`) |
| `pacing_rpm_overrides` | empty | Requests per minute per model, e.g. `google:gemini/gemini-2.5-flash=10`; KAME also learns them from real 429s (`KAME_PACING_RPM_OVERRIDES`) |
| `key_region_overrides` | empty | Region per key for Vertex / Bedrock behind an endpoint that hides it, `k3f9a1=us-central1` (`KAME_KEY_REGION_OVERRIDES`) |
| `hedge_budget_pct` · `hedge_burst` · `hedge_quantile` · `hedge_cold_s` · `hedge_cold_reasoning_s` · `hedge_max_prompt_tokens` | `10` · `3` · `90` · `6` · `30` · `32000` | The old speed boost's numbers. Since 1.9.0.7 the budget, the burst and the long-prompt limit are not read; the percentile and the two cold times only when Agent Zero names a chat (one more key for that background job) (`KAME_HEDGE_*`) |
| `answer_quiet_s` | 45 | How long a reply that has already started to show its answer may stay completely silent (the provider sends nothing at all) before KAME cuts it and asks again to continue it, on another key or on the same key when it is the only one, and after 5 seconds on another model of your list. What you already read stays. `0` turns the watch off; a model on your own machine is never cut (`KAME_ANSWER_QUIET_S`) |
| `thought_quiet_s` | empty (learned) | How long a reply may stay quiet after it started thinking, with nothing shown yet, before it is asked again: on your next model first, or on another key of the same model when no other model can answer; its thoughts keep showing live. Empty: learned for each model (8 to 20 s, never above 90; 20 s before it has learned). A number replaces it, `0` turns the watch off (`KAME_THOUGHT_QUIET_S`) |
| `max_hold_seconds` | `3600` | No key sits out longer than this (`KAME_MAX_HOLD`) |
| `unsized_throttle_backoff` | on | A key that keeps answering Gemini's bare `RESOURCE_EXHAUSTED` rests longer than the usual 30 s (`KAME_UNSIZED_BACKOFF`) |
| `unsized_backoff_max_seconds` | `64` | The longest of those rests, in seconds (`KAME_UNSIZED_BACKOFF_MAX`) |
| `unsized_throttle_rest_seconds` | `30` | Rest after any other throttle that names no wait (`KAME_UNSIZED_REST`) |
| `daily_quota_cooldown_seconds` | `3600` | Rest once a daily quota is confirmed by a silent pool |
| `kame_wait_notice` | on | What KAME waits for, on the chat's status line |
| `kame_unusable_response_limit` | `5` | The floor under A0's unparseable-reply stop (`0` = leave A0 alone) |
| `kame_log_level` | `normal` | `silent` · `normal` · `verbose` · `verbose+errors` |
| `key_log_style` | `fingerprint` | How keys appear in logs; never the full key |
| `share_pool_health` | on | Keep key holds on disk so a restart does not forget them (`KAME_SHARE_POOL_HEALTH`) |
| `refusal_recorder_disabled` | off | Stop writing `refusals.jsonl` (`KAME_RECORDER_DISABLED`) |
| `call_timings_disabled` | off | Stop writing `calls.jsonl` (`KAME_CALL_TIMINGS_DISABLED`) |
| `rotation_disabled` | off | Turn KAME off without uninstalling it (`KAME_ROTATION_DISABLED`) |
| `spread_disabled` | off | First ready key in the order written, not the least loaded (`KAME_SPREAD_DISABLED`) |
| `carousel_disabled` | off | One attempt per call; the error goes back to Agent Zero (`KAME_CAROUSEL_DISABLED`) |
| `hedging_disabled` | off | No request beside a reply, everywhere: one request at a time, as "Save requests" (`KAME_HEDGING_DISABLED`) |
| `stream_stitch_disabled` | off | Plain text cut mid-stream starts again instead of continuing (`KAME_STREAM_STITCH_DISABLED`) |

<a id="commands"></a>
## 💬 Commands and the log

- **`/kame`** — build, pools, what is ready. **`/kame doctor`** — every kind of refusal beside the rest it got, how often it happened, and anything only a person can fix.
- **`/kame events`** — the last decisions, newest first: which key was refused and why, which took over, which answered, when the pool waited, when a setting changed.
- **`/kame get` · `/kame set <name> <value>` · `/kame reset <name|all>`** — every setting from the chat, in force on the next call. **`/kame clear-pool`** — every key starts again from zero.
- **`/kame-quota`** — per key and model: resting or ready, back in how long, and why. **`/kame-keys`** — add, import and inspect keys in bulk, masked.
- **One line per decision in the log**, with the key as an anonymous fingerprint (`k3f9a1`):

```
[KAME] Util|gemini-3.8-flash kfb76c ⏳ 503 server-busy → key cooled 1s · rotating to next key...
[KAME] Util|gemini-3.8-flash ✅ kaa51d · 2 rotations
[KAME] Chat|gemini-3.8-flash k0a770 ⏳ 429 per-minute → key waits 4s · rotating to next key... [backoff.3]
```

<a id="inside"></a>
## 🧩 Everything inside

| | What it gives you |
|---|---|
| 🆔 **Identity-aware health** | Health per `provider:model` — a 429 on one model does not disable the key on another |
| 📊 **Predictive selection** | 60-second window per key; the least-loaded key wins, least recently used breaks the tie |
| 🛡️ **Anti-dogpile + anti-herd** | A key counts as busy the moment it is handed out, so concurrent calls pick different keys |
| 💤 **ETA-driven sleep** | When every key rests, sleep until the soonest recovery (checked at least every 60s, with a little jitter) — never call with a resting key |
| 🎯 **Evidence-sized rests** | The provider's number whenever it states one; [every case is here](#errors) |
| 🪜 **Bare RESOURCE_EXHAUSTED** | Next key at once; the refused one rests 30 s, up to 64 s while it keeps refusing; an answer clears it |
| ⛔ **One-hour ceiling** | No hold survives `max_hold_seconds`, whatever set it |
| 🤝 **Delegated execution** | Agent Zero makes the call; KAME picks the key and binds to A0's model layer by shape, so A0 updates rarely break it |
| 📦 **Compression through the carousel** | History summarisation rotates keys too |
| 🔒 **Rate-limiter lock fix** | Replaces an `asyncio.Lock` that could deadlock under a specific concurrency pattern |
| 🧯 **Unusable-response floor** | Raises A0's "stop after N unparseable replies" to a floor (default 5), never a ceiling |
| 💬 **The wait, said out loud** | The chat's own status line tells which key or model it waits for |
| 🗂️ **Events timeline** | The last 150 decisions in memory — refused, took over, answered, waited, handed back, setting changed |
| 📝 **Refusal recorder** | Every refusal to `refusals.jsonl`, keys removed first, rotating (keeps the last ~8 MB) — evidence for the next rule, decides nothing |
| ⏱️ **Call timings** | One line per attempt to `calls.jsonl`: time to first sign, to first text, total, time already waited — no key, prompt or answer; rotating, keeps the last ~4 MB |
| 💾 **Key health across restarts** | Holds kept on disk as hashes; a restart does not re-spend calls on keys known to be out, and never holds past the ceiling |
| 🔌 **Off switches** | Turn KAME off, give back key selection, or stop rotating per call — without uninstalling |
| 🐢 **Same as the Hermes port** | Same error reader, same settings, same environment variables, same commands |
| 🧹 **Clean uninstall** | Every patch reverted by `hooks.py` |

<a id="fast"></a>
## 🏎️ How fast? Measured live

On the author's own Gemini free-tier keys (four models of one provider, several keys), November 2026:

| Situation | What happens |
|---|---|
| Your **two best models overloaded** (503) | the next model answers: first sign of work **2.7 s** median, none over 20 s (10 live replies) |
| A model **stops mid-thought** | asked again on another key once it is quiet past its own limit (8–20 s), then on your next model or provider |
| An answer **goes silent half-way** | continued after 45 s; when its own model does not go on within 5 seconds more, another model of your list does |
| A key **out of quota** | the next key or model at once; the spent key still works on your other models |

<sub>Live numbers from the Hermes port, which shares these rules; the rows without a number are rules, each tested in the plugin's suite. See <a href="VALIDATION.md">validation and limits</a>.</sub>

<details>
<summary><b>💸 What can cost extra requests</b></summary>

Speed has a price, and it is yours: some of what makes KAME fast sends a request **beyond the one you asked for**, and your provider may bill it. They are: a **backup key** for a slow first word, **the next model racing** a slow reply, **one more model joining** at the slow bound, a reply that thinks and then goes quiet **asked at most twice more**, an answer that goes silent half-way **continued once**, and once more on another model of your list when that stays silent too, and the occasional **ask of a busy best model** (at most 3 a minute, only while replies are flowing). **"Save requests (one at a time)"** turned on sends none of them; off, the default, sends them only for a reply that is late and, on keys whose provider stated a free daily limit, to the model or key expected to answer sooner, while the day has requests to spare: one or two may leave together with the reply when your model is sometimes very late. The *Extra requests this hour* line on the API Rotation page shows what was really spent. Background jobs (chat names, memory, compression) never send backups or races, and have a budget of their own; an important one also goes **down your list** to another model when your best model is busy, and again before it gives up (your provider may bill those requests). A job KAME does not recognise keeps the old endless wait. `KAME_AUX_UNBOUNDED=1` in the environment gives the conversation's endless wait back to every background job, as in 1.8.2.8.

</details>

<a id="gateways"></a>
## 🧭 KAME and the big gateways

LiteLLM, CLIProxyAPI, new-api, Portkey and Bifrost are **gateways**: a server you run, which any client then
calls through one URL. KAME is a **plugin**: it lives inside Agent Zero, so there is nothing else to start, and it
sees what only the agent sees — the model you picked, your fallback list, the reply already on screen.

| | Gateways | **KAME** |
|---|---|---|
| Runs inside the agent, nothing else to start | no | **yes** |
| Tells throttle, daily quota, outage, dead key and no credit apart | partly (cooldowns in LiteLLM and Mirrowel's key proxy) | **yes, 76 providers mapped from their own docs** |
| Waits the provider's own retry time | yes in CLIProxyAPI, LiteLLM and new-api | **yes** |
| Races a second key when the first word is late | none found by a search of their code (Nov 2026) | **yes** |
| Tokens and cost per key | **yes** | no |
| Any client, through one URL | **yes** | no: Agent Zero and Hermes only |

<sub>Where they are ahead, the table says so. Searched in the public repositories of LiteLLM, Bifrost, Portkey,
CLIProxyAPI, new-api and Mirrowel's LLM-API-Key-Proxy in November 2026; "none found" means the search found none, not
that none can exist.</sub>

<a id="agents"></a>
## 🤖 What your agent knows

Your agent is a user of KAME too:

- **It knows its own state.** Each message brings it one short line: how many keys are free, which models are overloaded, how long the last reply took. About 100 tokens, never a key.
- **It can look closer.** A read-only tool, `kame_state`, answers by subject: what is free now, which model wrote each step, why that one answered, what is left before a long task, how KAME decides, your lists and settings, today's numbers, what you changed lately, and what KAME does not know. It changes nothing.
- **You can just ask:** "how are my keys?", "do I have room for a long task?", "why did that model answer?"

An agent that is setting this up for someone finds the short version in [`llms.txt`](https://raw.githubusercontent.com/Kame696/kame-api-rotation/main/llms.txt).

<a id="privacy"></a>
## 🔒 Privacy, in full

- **KAME never prints, logs or sends a key.** Logs, the chip, the chat notice and `/kame` carry fingerprints and counts only.
- **No telemetry, no third-party package.** Agent Zero makes every model call; the only call of KAME's own is `/kame-keys add` checking a new key with its provider.
- **What your agent is told:** the one line above goes to your provider with the message and never holds a key; `kame_state` gives it tool names, never their arguments. When the agent asks, the answer (model and list names, settings, counts, refusals and times, which can include other chats and jobs) goes to your provider as part of the chat. `KAME_NO_AGENT_LINE=1` in the environment turns the line off.
- **Voice on my Gemini keys** (off at first): with it on, the recording, or the text to speak, goes to Google; when one key is silent, to a second key too.
- **What stays on disk** lives in `usr/plugin-data/api_rotation_by_kame/`: `refusals.jsonl` (keys removed before writing), `calls.jsonl` (durations and fingerprints only) and `pool-health.json` (a hash of each key, never the key). Each has an off switch. The two logs rotate instead of stopping: the current file and one previous generation (`calls.1.jsonl`, `refusals.1.jsonl`) are kept, and each rotation prints one line in the console.
- **`/kame-keys add|import`** write `usr/.env`, after saving the previous file as `.env.kame-<timestamp>.bak` beside it — plaintext, like the `.env` itself; the last 5 are kept.

<a id="faq"></a>
## ❓ More questions

<a id="setup"></a>
### Can you show me a complete setup?

This is the author's own, on Gemini's free tier (models offered in December 2026):

| | Model | Fallback list, in this order |
|---|---|---|
| Main model | `gemini-helium` | `gemini-4-hydrogen` → `gemini-3.8-flash` → `gemini-3.7-flash` → `gemini-3.6-flash` → `gemini-3.5-flash` |
| Utility model | `gemini-3.5-flash-lite` | `gemini-3.1-flash-lite` |

Where: menu → **API Rotation** → **Fallback models**, one list for each role. Save it there as a **fallback preset** (the main model and its fallbacks under a name), and one click in the mini menu brings it back.

- **Every model you add brings its own allowance:** Google counts the free daily limit per model. It also counts per project, so two keys of one project share it. AI Studio shows your numbers.
- **Utility jobs (chat titles, memory) on the Lite models** never spend the allowance of the chat's models.
- **Want the chat to go on even when all six are used up or busy?** Put the two Lite models at the end of the first list. Their answers are simpler, and a model in both lists has one allowance for the two.
- **Only two models?** That works too: one as the model, the other alone in its list.

The order is a matter of taste: put the model you like best first.

### Does it work with OpenAI, Anthropic, OpenRouter — not just Gemini?

Yes. KAME decides from the refusal — retry timing, headers, the shape of the error body — never from who the provider is.

### Why does Gemini say <code>RESOURCE_EXHAUSTED</code> on every key at once?

Gemini's quotas are per Google Cloud project, and a bare `429 RESOURCE_EXHAUSTED` with no `quotaId` and no `retryDelay` often arrives on many keys at the same moment and clears on all of them together — which points at a busy model rather than at your quota. KAME asks your next key at once and rests the refused one for 30 seconds (up to 64 while it keeps refusing), instead of benching it for the day; an answer clears it.

### A key was rested for an hour. Is that a bug?

Only a confirmed daily quota or an empty balance rests a key that long. A daily label alone buys a 5-minute re-probe; the hour applies once the whole pool has gone 20 minutes without a single answer. Nothing is ever held longer than `max_hold_seconds`.

### Will an Agent Zero update break it?

Rarely, by design: Agent Zero makes the call and KAME only chooses the key. Every release is checked with `tools/a0_upgrade_check.py`, which fingerprints each Agent Zero function KAME touches and runs the live harness against the new checkout. If a future Agent Zero ever moves out from under it, KAME prints one line and steps aside — your agent keeps running.

### I only have one key. Does KAME help?

Yes: the right wait for each error, the one-hour ceiling, the chat notice and the unusable-response floor all apply. A reply that says nothing or stops mid-thought is asked again on the same key (your next model first), a busy refusal moves the reply to your next model at once, and an answer that goes silent half-way is continued.
