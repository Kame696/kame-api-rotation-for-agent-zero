# 🐢⚡ KAME for Agent Zero: tests and versions

The short page is the [README](README.md); every change in full is in the [changelog](CHANGELOG.md).

[✅ Tests](#verified) · [📣 What's new](#new) · [🪪 Every version](#history)

---

<a id="verified"></a>
## ✅ Verified — tests and real sessions

**1.9.1.9** (2026-12-29 and 30), in a real Agent Zero 2.16 on Windows 11, with free Google keys, while Google was refusing many requests:

| Check | Result |
|---|---|
| Reserve: two tasks, 13 steps, the small model marked **R** | the first: the better models answered 7 of 7, middle wait 3.2 s, worst 5.1 s. The second: 2 of 6, and the marked one 4, asked after about 5 s with every other silent or refusing; middle wait 6.2 s, worst 6.5 s |
| Another model picked in a chat: of the list, and of none of the lists (2026-12-30) | the menu, the Overview and the Fallback tab named it as the main with the main of the settings first behind it, each model once; "Use" of a preset, with another model in the chat, put the chat and its button back on the preset's main |
| Reserve, beside 1.9.1.7 in the same minutes, real keys, Google overloaded (2026-12-30, run in Hermes: the decision core is the same file) | the released rule, 21 steps against 19: a step waited 2.7 s on average against 3.9 with it unmarked in 1.9.1.7 (the middle one 1.4 against 3.6), with 3.8 requests against 2.5; the better models answered 5 steps against 8 |
| Nothing marked, simulated, 160 runs | every decision the same as 1.9.1.7 |
| Main model is an account at its limit, or a local server that is off (seen on 1.9.1.8, simulated providers) | **7 of 7 tasks ended**, in 6 to 9 s when the list had to answer; 1.9.1.7 lost the task after 15 to 60 s |
| Voice on your Gemini keys: Portuguese, English, both in one sentence: 51 sentences it spoke and then listened to (2026-12-30) | 47 written as they were said, three with one letter wrong, one English sentence written in Portuguese; 1.1 to 11 s, the middle one 3.1 s, Google overloaded; spoken in 1.7 to 9 s, most in 2 to 2.5 s; the local Whisper took 18 to 23 s on the same 8 GB computer (seen on 1.9.1.8) |
| Tests | the whole suite runs on GitHub for this commit, on Windows and Linux (Python 3.11 to 3.14) and inside Agent Zero's own code (2.12, 2.13, 2.15, 2.16), and on macOS when GitHub has a machine free |

Not tested: a calm day; a real account at its real limit; a provider other than Google with a real key. Every number is in [VALIDATION.md](VALIDATION.md).

<details>
<summary><b>Earlier versions (click to open)</b></summary>

**1.9.1.7** (2026-12-24), in a real Agent Zero on Windows 11, with free Google keys and six Gemini models:

| Check | Result |
|---|---|
| A bad evening: the free day of every key used up | **6 of 6 replies answered**, while Google refused 90 of the 108 requests; median 34 s a reply, 143 s the worst (Google took 124 s to begin that answer) |
| The bug it fixes: every model overloaded and every key's day over | 1.9.1.6 stopped asking; 1.9.1.7 goes on asking, one key at a time |
| 1.9.1.6 against 1.9.1.5, in turns, 12 chats each | wait for the model, a step: 18.1 s → **8.9 s**; whole chat: 98 s → **58 s**. In a calm hour the two were equal |
| Tests | the 94 test files this change touches: all green. The whole suite (200+ files) was last run, all green, on 1.9.1.6 |

| Check | Result |
|---|---|
| **1.9.0.8** — a real Agent Zero | installed in a real Agent Zero v2.16 and opened in a browser: under a resting pointer the chip's tooltip and a model ring's name tooltip stayed shown for 6 s with no rewrite (1.9.0.7.1 in the same Agent Zero: the chip's title rewritten 12 times in 5 s, its tooltip invisible); a new chat's first reply answered |
| **1.9.0.7.1** — a real browser and the touched suites | the chip and the API Rotation page loaded in Chromium with Agent Zero v2.16's own Alpine and store module and a real status reading: under a resting pointer the published page replaced the hovered ring 10 times in 5 s, this one 0 times, and a changing tooltip text waits until the pointer leaves; the 33 test files that read the pages or the status view pass; the core and the walk are 1.9.0.7's |
| **1.9.0.7** — offline suites | the full suite on a virtual clock, no real Agent Zero, with the tests of the decision core shared with Hermes; the owner's evenings replayed on a fake Google against 1.9.0.6 (`tools/scenario_a0.py`); nothing new read from or patched in Agent Zero (the v2.16 checks of 1.9.0.5 stand) |
| **1.9.0.6** — offline suites | the full suite (111 files) on a virtual clock, no real Agent Zero; nothing new read from or patched in Agent Zero (the v2.16 checks of 1.9.0.5 stand); CI on 3 OS × Python 3.11–3.14 and native Agent Zero v2.12, v2.13, v2.15, v2.16 |
| **1.9.0.5** — offline suites | the full suite (104 files) green on a virtual clock, no real Agent Zero; checked against Agent Zero v2.16 (14 of 15 patch points unchanged, 27 of 27 host facts, live harness green) |
| **1.9.0.3** — offline suites | Run on a virtual clock, no real Agent Zero: the full suite (95 files), 5,000 calls with random refusals, cuts, timeouts and backups (`tools/chaos.py --hedge`) and 200 raced replies (`tools/race_chaos.py`): 0 defects. The same rules were checked live on Hermes 1.9.0.3 |
| **1.9.0.2** — offline suites | Run on a virtual clock, no real Agent Zero: the full suite (91 files), 5,000 calls with random refusals, cuts, timeouts and backups (`tools/chaos.py --hedge`) and 200 raced replies (`tools/race_chaos.py`): 0 defects. The same rules were checked live on Hermes 1.9.0.2 |
| **1.9.0.2** — native Agent Zero | the plugin loaded and exercised on Agent Zero v2.12, v2.13 and v2.15 (CI): green |
| **1.9.0.1** — offline suites | Run on a virtual clock, no real Agent Zero: the full suite, 4,800 calls with random refusals, cuts, timeouts and backups (`tools/chaos.py --hedge`) and 160 raced replies, among them worlds with one key, no list, "Never switch", a model of another provider and a model whose every request hangs (`tools/race_chaos.py`): 0 defects |
| **1.9.0.1** — native Agent Zero | the plugin loaded and exercised on Agent Zero v2.12, v2.13 and v2.15 (CI): green |
| Real sessions — Agent Zero's own model call, real LiteLLM, real Gemini and NVIDIA keys | **56 / 56 answered** over five sessions (1.8.1.x to 1.8.3.1), 28 of them concurrent; every real `503` absorbed at 1 s |

| Check | Result |
|---|---|
| **1.9.0.0** — offline suites | 87 / 87 suites green (82 new tests); 4,800 calls with random refusals, cuts, timeouts and backups (`tools/chaos.py --hedge`) and 150 raced replies whose stand-in model thinks and then hangs (`tools/race_chaos.py`): 0 defects. Not run on a real Agent Zero |
| **1.8.4.2** — offline suites | 84 / 84 suites green; 5,000 calls with random refusals, cuts, timeouts and backups (`tools/chaos.py --hedge`) and 200 raced replies (`tools/race_chaos.py`): 0 defects. The same mechanism, measured live in the Hermes port: the first reply after a restart, with the main model failing, gave its first text in 2.9 s instead of about 20 s. Not yet run on a real Agent Zero |
| **1.8.4.1** — offline suites | 80 / 80 suites green; the settings and timings of both ports compared by machine (`tools/parity_check.py`); 4,800 calls with random refusals, cuts, timeouts and backups (`tools/chaos.py`) and 300 raced replies, some of them repeating text (`tools/race_chaos.py`): 0 defects; checked against Agent Zero v2.15 (15 of 15 patch points unchanged, 27 of 27 host facts). Not yet run on a real Agent Zero |
| **1.8.3.1** — offline suites | 69 / 69 suites green (179 new 1.8.3.1 tests, among them `tools/parity_check.py`: the settings and timings of this port and the Hermes port compared by machine). One live session on a real Agent Zero (its own model call, Gemini, 15 keys): 6 / 6 answered, each on its first key, KAME's own wait 0 ms; remote native acceptance, the reply-path cost and the idle CPU have not been measured for this version |
| **1.8.3.0** — offline suites | 62 / 62 suites green (232 new 1.8.3.0 tests in 10 files, on top of the 341 of 1.8.2.9). Not yet run on a real Agent Zero; remote native acceptance, the reply-path cost and the idle CPU have not been measured for this version |
| **1.8.2.9** — offline suites | 52 / 52 suites green (341 new 1.8.2.9 tests in 23 files). Never released on its own |
| **1.8.2.7** — remote native acceptance, real Agent Zero v2.12 / v2.13 / v2.14, real LiteLLM/OpenAI SDK over local TCP | 16 / 16 CI jobs green, 23 + 27 native checks per host: a backup key answered before a slow key's 4 s; the fallback list answered through Agent Zero's own model factory when every key rested and on a closed door, and the next call went back to the configured model; the panel's API answered in the host's real plugin layout, no key in any report |
| **1.8.2.7** — provider answer keys, 82 providers, 774 documented error shapes | family 674 · action 675 (Hermes 1.8.2.7: 670 · 670); same floors in the LiteLLM shape (670 · 674) |
| **1.8.2.7** — upgrade check | **15 / 15** patch points and **16 / 16** host facts on v2.12, v2.13 and v2.14 |
| **1.8.2.7** — offline suites | 27 / 27 suites green (88 new 1.8.2.7 tests) |
| **1.8.2.7** — three adversarial reviews | 4 high and 8 medium findings, all fixed, each pinned by a test that fails on the build the review read |
| Two real sessions — Agent Zero v2.12 code, real LiteLLM, several real Gemini keys | **26 / 26 answered**, 16 of them concurrent; 13 real `503`s absorbed at 1s each; every key carried traffic |
| A third real session, after the parity work — Agent Zero v2.12, real LiteLLM, NVIDIA NIM, 2 real keys | **12 / 12 answered**, 6 of them concurrent, the two keys sharing the load evenly; every refusal, hold and timing written to disk with **no key fragment** in any file. The same day's Gemini pool (14 keys) was out of its daily quota: every key got a `PerDay` refusal, a 5-minute re-probe, and the holds survived a restart of the process; a retired model (`410 Gone`) was handed back to Agent Zero instead of rotated |
| A fourth real session, on 1.8.1.6 — Agent Zero v2.12 code, real LiteLLM, several real Gemini keys | **12 / 12 answered**, 6 of them concurrent; 48 real `503`s absorbed at 1s each; every key carried traffic |
| Live harness — KAME's real patches applied to a real Agent Zero checkout | **all green** on v2.11, v2.12 and v2.13 |
| Upgrade check — every Agent Zero symbol KAME touches | **15 / 15** fingerprints (three new in 1.8.1.0: the plugin config writer, the `.env` writer, the script-command runner) and **12 / 12** host facts hold on v2.12 and v2.13 |
| Offline tests | **24 / 24** suites green through `tests/run_all.py` (standalone scripts and pytest files, through 1.8.1.8) |
| Answer-key gate — 1,897 real recorded refusals, judged by each port's own engine | A0 and Hermes agree on **every field** (family 100, window 99.69, scope 99.88, action 98.89) |
| Adversarial review | a second model tried to break the port; its 8 findings are fixed and each is now a test |

The real sessions ran with Agent Zero's `nest_asyncio` shim replaced by a no-op, because it breaks HTTP timeouts on the Python 3.14 used for the test; Agent Zero's own Docker image runs an older Python where the shim works. The tool is `tools/live_a0_session.py`.

</details>

<a id="new"></a>
## 📣 What's new in 1.9.1.9

> **1.9.1.9 — The model you pick leads, and the Reserve waits for its turn:** pick another model in a chat and it leads there, in the menu and in the reply, with your main model as its first fallback. A plain-text answer that stops
> halfway is finished by another model of your list after 5 seconds; it could wait minutes for the one that began it. With a model marked **R** (Reserve), KAME asks it only when every other model of your list has a problem now: it refused, or stays silent. The others are asked first, in the same
> reply. In 1.9.1.8, withdrawn the day it came out, an overload from hours before still counted. Everything 1.9.1.8 brought is here: it follows.
>
> **1.9.1.8 — An account or a model on your computer no longer ends the task:** when an account (Codex, Copilot) reaches its limit, or your local server is off, your list
> goes on with the task. Mark a model with **R** (Reserve) and it answers only when the others fail or stay silent for 5 seconds. Your agent can ask KAME anything, and
> changes nothing. With one model and many keys, a silent request no longer holds the reply. New and off at first: Agent Zero's microphone and spoken replies on your Gemini keys.
>
> **1.9.1.7 — It keeps asking when every model is busy and spent:** when every model had answered "overloaded" and every key's day was over, a reply
> could wait in silence for up to an hour. It now goes on asking, one key at a time, as a new message would.
>
> **1.9.1.6 — The agent knows its keys:** ask it "how are my keys?" and it answers from KAME itself (a short line with each message and the
> read-only tool `kame_state`). KAME reads in the provider's own words whether a limit closes one model, a key's free models or the whole key. With one key or one model a
> reply no longer ends on a refusal that another model, or one more try, can answer. More answers that came as
> an unreadable tool call are read, and a burst sends fewer wasted requests.
>
> **1.9.1.5 — A reply no longer waits on one slow key:** when the provider said your keys have a free daily limit,
> a silent reply also asks other models of your list, or other keys, as long as the day has requests to spare; the
> first to speak is the answer. Every model gets its speed measured, and an answer cut by an
> overload goes on at once. "Save requests" turns this off; paid keys are never used for it. Agent Zero: tool calls
> that arrived as empty answers are read, a reply cut in the middle is written again in its place, and an answer that
> starts and freezes gives way to another instead of holding the reply.
>
> **1.9.1.4 — Events lists only real errors as errors, the fallback field keeps its focus:** a yellow row in Events
> opens only when the provider said something, so a hand-over or a wait no longer looks like an error that opens on
> nothing. The "Fallback models" field keeps your cursor and its list while the page refreshes (issue #1). On the
> chip menu's Utility switch, Last replies lists the background jobs' own answers.
>
> **1.9.1.3 — the main model leads again only when it is as fast:** after a busy spell, a main model that answers
> again but much slower than the model that took over waits behind it for a while instead of slowing every reply.
> The chip's menu is shorter (no preset list or model search, a word or two per row, "Events ›" beside Last replies)
> and its pulsing ring marks the model really being asked.
>
> **1.9.1.2 — the mini menu says what the Overview says:** a model held busy after an "overloaded" storm reads
> "busy earlier" in the chip's menu too, not "14 ready".
>
> **1.9.1.1 — an empty answer moves on, speed remembered, a clearer menu.** A model that answers with nothing is
> passed over at once for the next model of your list (in a computer-use chat one model had answered empty 46 times,
> key after key), and waits behind in that chat for a while. Speed is remembered for a week. The chip's menu shows each
> model's live ring and the last replies; the Fallback models tab saves Agent Zero presets with their lists; the preset
> list and the model search read well on the dark theme (#1); Events fit a phone; Speed is one switch, "Save requests (one at a time)", off by default. Released with Hermes 1.9.1.1.
>
> **1.9.1.0 — the main model comes back, a menu that stays open.** After a busy night the main model is asked again
> beside your replies, so it comes back as soon as it answers. On a narrow screen the chip's menu inside "More
> controls" stays open on the way to it, "next reply" names the model KAME will really use, and every model counts
> all your keys. Released with Hermes 1.9.1.0.
>
> **1.9.0.9 — one list per role.** The utility model never moves to your chat's fallback list any more: it has its own
> list (Fallback models → Utility model) and its own switch, and each Agent Zero preset can keep its own lists. A model
> can have fallback off. The chip's menu shows each role's chain, the fallback switches, your presets and a model
> search; the overview shows which model is being called and which just answered. A model not called yet says its keys
> are not known yet ([#1](https://github.com/Kame696/kame-api-rotation-for-agent-zero/issues/1)). Released with Hermes 1.9.0.9.
>
> **1.9.0.8 — the next reply is your chat's own model** ([#1](https://github.com/Kame696/kame-api-rotation-for-agent-zero/issues/1)): before a chat's first reply, a local model whose key API Rotation has not seen yet is named as the next reply (it used to name the next Gemini model of the list), and a local model keeps the name you wrote after its first reply (not "hosted_vllm/…"). Released with Hermes 1.9.0.8.
>
> **Tooltips stay in Agent Zero's own tooltip boxes too** ([#2](https://github.com/Kame696/kame-api-rotation-for-agent-zero/issues/2)): Agent Zero v2.16 shows every tooltip in its own box and redraws that box each time the text is set again, even with the same text. KAME set it every second, so the box stayed invisible. Now the text is set only when it changes, and never while the pointer rests on it.

> **1.9.0.7.1 — two fixes from a user's test of 1.9.0.7.**
>
> - **Tooltips stay while you read them** ([#2](https://github.com/Kame696/kame-api-rotation-for-agent-zero/issues/2)): the chip beside the chat box and the model rings redrew the drawing under the pointer every second, and a countdown in a tooltip changed every second; both closed the tooltip. Now a drawing is written only when it changes, and a tooltip's text waits until the pointer leaves.
> - **The list shows the model of the chat you have open** ([#1](https://github.com/Kame696/kame-api-rotation-for-agent-zero/issues/1)): a chat on its own preset no longer reads "main" and "next reply" with Agent Zero's Settings model. The rows follow that chat's walk: its own model, Agent Zero's main model when the walk would use it (never a local one), then your list. How replies rotate is unchanged.

> **1.9.0.7 — one decision core decides every request.** Kept in step with Hermes 1.9.0.7: both apps ask the same core what to do after every refusal.

- **A model that cannot use the prompt cache is answered anyway:** the same key is asked again at once without the cache, and the model is remembered.
- **A model-specific error hands the reply to your list and never ends it:** a list model that is only busy or resting is waited for; the first model's error is shown only when every model refused the request itself.
- **One answer per kind of refusal:** a key's quota moves to the next key at once; a busy model moves to the next model at once (on its first 503 one other key of it is asked once, beside the next model; after a second 503, none); Google's refusal of repeated copies holds this conversation off Google for 40 s while another provider answers. A refusal is recorded on the model and key that got it.
- **Backups by the same rules:** a backup leaves only when the first request is late for its model, on another model first, within a tenth of the model's requests; a silent paid request is never cut while no other answered.
- **Every request in `calls.jsonl`** — each backup and probe too — with its role, model, conversation and quota bucket. Never a key, never the text.
- **Background jobs keep off your chat's quota.**
- **The page:** settings tooltips stay up ([issue #2](https://github.com/Kame696/kame-api-rotation-for-agent-zero/issues/2)); a waiting reply says what holds it and whether Clear pool can help.

<a id="history"></a>
## 🪪 Version history

In development since early 2026, and every release came from a real log, not from theory. One line per version here; the full story of each is in [CHANGELOG.md](CHANGELOG.md).

> **v1.8.1.0's error reader, by the numbers:** built from **13,561 real
> refusals** (311 distinct messages) and graded against an independent answer
> key of **68 error shapes, sorted into 11 kinds of error, across 12 providers
> and gateways** — Google Gemini, OpenAI, OpenAI Codex, Anthropic, NVIDIA,
> OpenRouter, Groq, DeepSeek, AIHubMix, TokenRouter, ZenMux and GLM. Every
> verdict comes from the payload itself — status, structured error code,
> headers, then prose — never from a list of known provider names, so a
> provider outside these 12, including one that does not exist yet, is read
> by the same rules on its first refusal.

| Version | Focus | In one line |
|---|---|---|
| **v1.9.1.9** | The model you pick leads, and the Reserve waits for its turn | The model picked in a chat is the main there and your main model its first fallback; a plain-text answer that stops halfway is finished by another model; a model marked R is asked only when every other model has a problem now; everything of 1.9.1.8, which was withdrawn the day it came out |
| **v1.9.1.8** | An account or a local model no longer ends the task | At the plan's limit, or with the local server off, your list goes on; Reserve; the agent can ask anything; another key beside a silent one; voice on your Gemini keys (off at first) |
| **v1.9.1.7** | It keeps asking when every model is busy and spent | A reply whose models all said "overloaded" and whose keys' day is over goes on asking, one key at a time, instead of waiting up to an hour in silence |
| **v1.9.1.6** | The agent knows its keys | A line with each message and the tool `kame_state`; how far a limit reaches read from the provider's words; tool calls written with no marks are read; fewer wasted copies in a burst |
| **v1.9.1.5** | No wait on one slow key | On free keys a silent reply also asks other models or keys while the day can spare it; every model gets its speed measured; tool calls that arrived as empty answers are read; a cut or frozen reply gives way to another |
| **v1.9.1.4** | Events and the fallback field (shipped in 1.9.1.5) | A warning in Events opens only when the provider said something; the Fallback models field keeps its focus and list (issue #1); the menu's Utility switch lists the background jobs' last replies |
| **v1.9.1.3** | The main leads again only when as fast | A main model back from a busy spell but much slower than the model that answered waits behind it for 30 s to 5 min; a shorter chip menu with an Events link; the ring marks the model really asked |
| **v1.9.1.2** | Mini menu like the Overview | A model held busy says "busy earlier" in the chip's menu, as on the Overview. |
| **v1.9.1.1** | Empty answers move on, speed remembered | An empty answer goes to the next model at once and that model waits behind in the chat; speed remembered for a week; token counts per request; the menu's live rings and last replies; presets saved with their lists; Events fit a phone; Speed is one switch, "Save requests" |
| **v1.9.1.0** | The main comes back, true menu | After a busy night the main model is asked again beside the reply; the chip's menu stays open inside "More controls"; "next reply" is KAME's own choice; every model counts all its provider's keys |
| **v1.9.0.9** | One list per role | The utility model has its own list and switch (never your chat's list); lists per Agent Zero preset; fallback off per model; the chip's menu with chains, switches, presets and model search; calling and answered shown on the rings; a model not called yet says its keys are not known yet (#1) |
| **v1.9.0.8** | Tooltips stay; the next reply is your chat's model | Before a chat's first reply its own model is the next reply, its keys known yet or not, and a local model keeps the name you wrote (issue #1); Agent Zero v2.16 redraws its tooltip box each time a text is set; KAME now sets a tooltip only when its text changes and never under the pointer, so the chip's and the page's tooltips stay up (issue #2) |
| **v1.9.0.7.1** | Tooltips stay; the list shows the open chat's model | Tooltips on the chip and the model rings no longer vanish while you read them (issue #2); the list and "next reply" follow the model of the chat you have open, its own preset included, instead of Agent Zero's Settings model (issue #1) |
| **v1.9.0.7** | One decision core decides every request | The same core as Hermes: one answer per kind of refusal (a key's quota, a busy model, Google's repeated-copy lock, a cache refusal); backups by one set of rules; every request in calls.jsonl; background jobs off the chat's quota; tooltips stay up; the page says what holds a waiting reply |
| **v1.9.0.6** | A reply is never stopped, many sessions never block each other | A refused best model waits for a busy list; a busy list model is asked again; a refused request walks the list once; a mistyped model is named and skipped; no lock held across disk, sleep or network; the live line shows the running time, a pulsing dot and the end state; ⓘ How to install or configure |
| **v1.9.0.5** | While every key rests, one is asked again | After 20 s (then 40, 80, 160, every 300 s) the waiting request goes to one resting key, so a healthy provider answers at once; an account-wide hold needs a second model; reset says what it cleared; keys are checked when added; `/kame-keys undo` leaves Agent Zero with one key per provider; verified on Agent Zero v2.16 |
| **v1.9.0.4** | The race asks the model that answers, when it usually answers | A model that keeps failing is left out of the race and the fastest model of your list goes first, at its own usual first word; first-word times kept on disk; a raced model that fails is replaced by another key; no timer spin on Windows Python 3.11/3.12 |
| **v1.9.0.3** | The screen says what happened | Every failure row opens with the provider's own text, and a refused request says it is the request, not a key; the status line speaks every 5 s while the model is silent; the Speed line counts only backup requests; "API Rotation" on screen; clearer slow, overloaded and stopped words |
| **v1.9.0.2** | A reply starts on a model that is not failing; the wait is said | A model due a second look is asked beside the reply instead of starting it; the waiting line gives the provider's own return time, or says the provider gave none; one closing row per call without an answer |
| **v1.9.0.1** | A reply is never left waiting when something else could answer | A stalled reply moves on to the next free model of your list; one key or no list still gets its extra request; the only key busy is the model busy; an answer that began and went silent is cut and continued (`answer_quiet_s`, 45 s) |
| **v1.9.0.0** | Thoughts stay live, a stalled reply is asked again, a busy model is raced at once | A thinking reply's thoughts keep showing live; one that goes quiet past a limit learned for each model is asked again on another key, then on the next model of your list; after a 503 the retry is raced by the next model from its first instant. Developed as 1.8.4.3 (none was published); offline suites only, not yet run on a real Agent Zero |
| **v1.8.4.2** | A model that keeps failing stops making you wait | A main model remembered as failing no longer leads the reply: the next model of your list answers at once while yours is asked beside it, and yours leads again the moment it answers; a model refused busy is not handed the same reply twice |
| **v1.8.4.1** | Your prompt cache is back, a blocked prompt stops at once | Agent Zero's prompt cache reaches the provider again (a model that refuses it is remembered 30 days); a safety refusal goes straight back instead of walking every key; one key count everywhere; what KAME did over time |
| **v1.8.3.1** | Any model has a way down, one live line, a popover on the chip | A reply that starts on model X falls back X, then your main model, then the rest of your list; the chat line has seven states with the same words as the Hermes version; a popover on the chip; the page reads the status every second; Wait for the first token: Off is 120 seconds |
| **v1.8.3.0** | The same page as the Hermes port, your fallback list belongs to your main model | Settings, Events, Background jobs and Overview say what the Hermes page says, in the same order; Fallback is Automatic / Set time / Never; model search in the list rows; the list is used only for a reply that started on your main model; request errors are not blamed on keys; includes all of 1.8.2.9 |
| **v1.8.2.9** | A page you can read, the wait on the chat line, back to your best model | No pop-up: the wait is said on the chat's own status line and in the chip, one time (left) and one count (keys) everywhere. Menu and page are **API Rotation**: three sentences, a ring per model, what KAME did, details folded; models on one dead key are one row; Hermes' settings shelves; fallback models edited in rows with a model search. A busy best model is asked again on a 20-second clock, best first; no reply waits behind two silent models; speed in plain words (Saver 1x / Balanced up to 1.1x / Faster up to 1.3x, one request on a good reply); named background jobs get a budget (busy answers do not eat it; `KAME_AUX_UNBOUNDED=1` undoes it) and the page says where your quota went; instrument logs rotate. Offline suites 52 / 52 green (341 new 1.8.2.9 tests); not yet run on a real Agent Zero. |
| **v1.8.2.8** | Busy providers, automatic waits, who answered | Two keys "overloaded" or timing out move the reply to your next fallback model at once (the busy model left alone for a while); the switch counts your wait; every reply starts on your best model again; *Fallback* and *Wait for the first token* are Automatic, learned per model; a line naming the model and time ends every reply. Hermes parity inside the call: cut answers continued, silent keys dropped, retry hints the agent reads, learned pacing, the faster key first, region in the pool. |
| **v1.8.2.7** | Every provider learned, your own fallback models, faster when quota runs dry | 82 providers learned from their own documentation (774 error shapes, A0 ≥ Hermes on every field). A fallback model list KAME uses by itself — Agent Zero has none. Backup keys for a slow first word; 4 → 8 → 16 keys asked together when a pool runs dry. A panel in the central menu: Overview, Events, Background jobs, Fallback models, Settings. Six settings on show, `max_total_wait_seconds` new. Remote native acceptance on v2.12 / v2.13 / v2.14. |
| **v1.8.1.8** | Clean lifecycle, native stops, remote acceptance | Owned bindings preserve foreign extensions and updated host methods on reload; rate limiter methods/locks restore cleanly; compression propagates stop/intervention. 18 targeted regressions, 24 suites, 14 CI jobs; native v2.12/v2.13 with actual SDK/TCP interruption tests. Classifier, selector and native execution preserved. |
| **v1.8.1.6** | Keys land where Agent Zero reads them | `/kame-keys add` no longer takes the first word of a sentence for a provider (`add my keys sk-…` wrote into `API_KEY_MY`, which nothing reads): the word must be a provider Agent Zero knows, or one your `.env` already has keys for, otherwise KAME asks. `/kame-keys import` reads UTF-16 and UTF-32 files of either byte order. |
| **v1.8.1.5** | Only keys go in; the ceiling holds *(inside the v1.8.1.6 release)* | `/kame-keys add` and `import` write only what looks like a key: the words around a paste ("my keys: …"), a whole `OPENAI_API_KEY=…` line or a key mangled by the copy (a zero-width space, smart quotes) no longer land in the `.env` as keys — the rejected ones are listed, masked. A rest can no longer outlast `max_hold_seconds` when the computer's clock steps back (a 30s rest had become two hours) or when the ceiling is lowered mid-rest. |
| **v1.8.1.4** | Same brain as Hermes, closer *(inside the v1.8.1.6 release)* | A cross-port replay of 877 recorded refusal shapes found nine places this port decided differently from Hermes; each is fixed with a test. A busy server ("overloaded") is a server, not a spent key, and a stated server wait is obeyed; a context-too-long error is handed back instead of read as a rate limit because a token count contains 429; a flagged prompt is handed back, a key denial still rotates; Codex's `usage_not_included` is billing by its field. Key backups are owner-only from the first byte; the debug error dump no longer prints a key. |
| **v1.8.1.3** | Checked against Agent Zero v2.13 *(inside the v1.8.1.6 release)* | No runtime change. Compatibility re-verified on v2.13 (live harness green, 12/12 host facts; the one changed symbol is `adaptive`). The upgrade checker no longer mistakes a module its Python cannot parse for a missing symbol. `tests/run_all.py` runs every suite the right way. CI workflows added. |
| **v1.8.1.2** | Ran on a real Agent Zero; one set of settings per process | Verified in a real Agent Zero v2.12 session (12/12 answered). `/kame set` is global again (1.8.1.1's per-profile file let subordinates flip the dials). `.env` import of `GEMINI_API_KEY` / `NVIDIA_API_KEY` lands in `API_KEY_GOOGLE` / `API_KEY_NVIDIA_NIM`. The resting wait keeps its padding. A billing refusal no wait fixes goes back to Agent Zero once every key said so. Same decision as Hermes on all 1,984 recorded refusals. |
| **v1.8.1.1** | Reliability patch for reset and account holds | Account-wide holds remain independent of model holds; reset reports persistence failures instead of claiming success; a resting pool re-checks after each sleep slice. Project/profile settings writes, dotenv import backups, evidence redaction and call IDs are hardened. Offline tests and Agent Zero v2.12 compatibility checks passed. **This version was not installed into Agent Zero for a real-provider session; the sessions below belong to v1.8.1.0.** |
| **v1.8.1.0** | Every refusal sized from its own evidence | A new error reader since v1.2.0, built from **13,561 real refusals** and graded against **68 error shapes** (11 kinds) across **12 providers and gateways** — Gemini, OpenAI, Codex, Anthropic, NVIDIA, OpenRouter, Groq, DeepSeek, AIHubMix, TokenRouter, ZenMux, GLM — evidence-based, so an untested provider reads by the same rules. The provider's own number is obeyed and never inflated, per-minute told from per-day, a daily label costs a 5-minute re-probe instead of an hour, 5xx never escalates. Gemini's bare `429 RESOURCE_EXHAUSTED` climbs a 1-2-4-8…64s ladder, reset the moment a key answers; no key is held longer than an hour; a throttle with no number rests 30s; a real timeout rotates without benching; out of credit rests the key on every model. **Same features as the Hermes 1.8.1.0:** its error reader, `/kame events`, refusal recorder and call timings, key health across restarts, off switches, `/kame get·set·reset`, `/kame-quota`, `/kame-keys` — same setting names and environment variables. Verified in real sessions on A0 **v2.12**. |
| **v1.7.0.5** | Three numbers, measured on real keys | A daily-quota label alone buys a 5-minute re-probe, not an hour (refused keys came back in 6–36 minutes, 21 of 21); a retry hint in **milliseconds** is no longer read as minutes; a **5xx never escalates**. Shipped inside 1.8.1.0. |
| **v1.2.0** | The wait, said out loud | An all-keys-cooling wait now appears **in the chat**, not only on the console, and the settings screen was rebuilt so an on-by-default toggle stops rendering as off. Verified on A0 **v2.10**. |
| **v1.0.9** | KAME stops re-implementing Agent Zero | KAME only **chooses the key**; A0 owns the request, the stream, the parsing and the result. Live-verified on six A0 tags, one code path. |
| **v1.0.8** | Early stop + denied keys | The stream breaks where native A0 breaks it, and a `403 PERMISSION_DENIED` is quarantined instead of returning to the carousel every 20 seconds. |
| **v1.0.7** | Response Shield | A `response` tool arriving with empty or wrongly-keyed arguments is healed instead of crashing the turn. |
| **v1.0.6** | Faster failover, honest numbers | Zero-delay rotation (~750 ms saved per 15-key storm), the provider's own quota tag printed inline, one transient empty stream forgiven. |
| **v1.0.5** | Daily quota, correctly | An existing cooldown can never be shortened, and the carousel honours chat **pause**. |
| **v1.0.4** | Alive on Agent Zero V2 / V2.1 | V2 moved streaming and V2.1 split the entry point — rotation was being bypassed. One engine now serves both majors. |
| **v1.0.3** | Observability + faster recovery | Two real Gemini 503 outages (one **83 minutes**) made the logs readable: precise durations, storm collapse, fast pool thaw. |
| **v1.0.2** | A 5xx is not a daily quota | A 503 whose body mentioned "daily" cooled the whole pool for an hour. Any 5xx is now a short server retry. |
| **v1.0.1** | Quota awareness across providers | Strict daily/account detection, adaptive backoff, and a `silent`/`normal`/`verbose` log switch. |
| **v1.0.0** | First stable release | Validated in production: 1,163 operations, 117 rate limits, 0 crashes. |
| v0.5.x | The Commander → The Trust | Identity-aware health, anti-dogpile, anti-thundering-herd, sleeping exactly until the next key recovers. |
| v0.4.x | The Seed → The Strategist | Foundational rotation, the eternal carousel, basic RPM awareness. |

## 📣 News of the older versions

<a id="new-1906"></a>
<details>
<summary><b>📣 What's new in 1.9.0.6</b></summary>

> **1.9.0.6 — a reply is never stopped, many sessions never block each other.** Kept in step with Hermes 1.9.0.6.

- **No give-up.** A best model that refuses every key waits for a busy list instead of ending the turn; a list model that said busy is asked again after 20 s.
- **A refused request walks your list once** before its error is shown; a model your provider does not know (a typo) is named on the page with the provider's suggestion and skipped for six hours.
- **Many chats and subordinate agents at once** never wait on each other: no KAME lock is held across a disk write, a sleep or a network call.
- **The live line looks alive:** the reply's running time, a pulsing dot in the chip, and `✕ no answer - <reason>` for ten seconds when a reply ends without an answer.
- **A local main model is never a switch target:** a chat on a model of your list no longer moves to a main model that runs on your machine or network (Ollama, llama.cpp, LM Studio, a local address) unless it is in your fallback list too ([issue #1](https://github.com/Kame696/kame-api-rotation-for-agent-zero/issues/1)).
- **ⓘ How to install or configure:** the round "i" at the end of the page's tabs opens a five-step guide.
</details>

<a id="new-1905"></a>
<details>
<summary><b>📣 What's new in 1.9.0.5</b></summary>

> **1.9.0.5 — while every key rests, one is asked again.** Kept in step with Hermes 1.9.0.5. Verified on Agent Zero v2.16.

- **A wait is no longer silent.** When every key rests on a label with no time from the provider, the waiting request is sent to one of them after 20 s, then 40, 80, 160, and every 300 s: a healthy provider answers at once, a refused request costs nothing.
- **An account-wide hold needs a second model** (or a deadline the provider stated, or an account out of credit).
- **Reset says what it cleared**, in counts.
- **Keys are checked when you add them**, never at start.
- **`/kame-keys undo`** keeps one key per provider, so you can remove the plugin cleanly.
</details>

<details>
<summary><b>📣 What's new in 1.9.0.4</b></summary>

> **1.9.0.4 — the race asks the model that answers, when it usually answers.** Kept in step with Hermes 1.9.0.4.

- **The race picks by record, not by place.** A model of your list that keeps failing is left out of the race
  (looked at again when its retest is due); the model that usually answers fastest goes first.
- **It joins when that model usually answers** - not at three times the first model's own time (with a slow
  thinking model first: 31 s before, about 7 s now on the same list), never later than before.
- **What KAME learns is kept** on disk (each model's last 20 first-word times, seven days) and seeded once from
  the plugin's own call log.
- **A raced model that fails is replaced at once** by another key of that model, once per reply.
- **A raced reply never spins on a timer that fires early** (Windows, Python 3.11 and 3.12).
- **What it costs:** with a first model that usually takes longer than a model below it, most replies send one
  more request, to that faster model of your list. Saver turns the race off.

> **1.9.0.3 — the screen says what happened.** Kept in step with Hermes 1.9.0.3.

- **Every failure row in the panel opens** and shows the provider's own text and the error type. A request the
  provider refused (a model at its end of life, a wrong name) says it is the request, not a key.
- **While the model is silent, the status line keeps saying so** every 5 s, with the backup key or the other model
  racing it.
- **The Speed line counts only the backup requests your Speed setting allows**, so it no longer reads as "your
  setting is ignored" when the extra requests came from the provider refusing.
- **"API Rotation" on screen** instead of "KAME"; "slow to start" and "overloaded" say what they mean;
  "stopped before it was sent" instead of "timed out after 0 tries"; the first-word wait help gives the real numbers.

> **1.9.0.2 — a reply starts on a model that is not failing; the wait is said.** Kept in step with Hermes 1.9.0.2.

- **A reply starts on the first model of your list that is not failing.** A model due a second look is asked
  beside it from the first instant: if it answers first, the reply is its own; heard later, it is trusted again.
- **The wait is said in the provider's words.** When every key rests on a spent day, the waiting line gives the
  provider's own return time; when every key refused naming no time for a minute, it says so.
- **One closing row per call without an answer** in `calls.jsonl` (`cancelled`, `handed_over` or `raised`).

> **1.9.0.1 — a reply is never left waiting when something else could answer.**

- **A stalled reply moves on.** When a reply stopped mid-thought and the two extra requests beside it have had
  their turn and stayed silent too, the next free model of your list answers instead of the reply waiting for the
  provider's own timeout. With no such model the reply keeps waiting, as before.
- **One key, or no list, still gets its extra request.** A reply that stops mid-thought is asked again on the same
  key when it is the only one; the second extra request is another key of the same model (or that key again) when
  no other model may be asked (no list, "Never switch", "Ignore my fallback list").
- **The only key busy is the model busy.** A 503 from every key the pool has (one key, or two) counts as "the model
  is busy": the reply is handed to the next model at once, as it is for a larger pool after two busy keys.
- **An answer that began and went silent is cut and continued.** After the first words, a reply that sends nothing
  at all for 45 seconds is cut and carried on from where it stopped (on another key, or the same key when it is
  the only one); what you already read stays. `answer_quiet_s` / `KAME_ANSWER_QUIET_S`: seconds, `0` = off. A
  model running on your own machine is never cut.

> **1.9.0.0 — thoughts stay live, a stalled reply is asked again, a busy model is raced at once.**
> (Developed as 1.8.4.3; no 1.8.4.3 was published.)

- **Thoughts keep showing live, and a reply that stops mid-thought is asked again.** A model that started to
  think but shows no sentence yet is watched: its thoughts reach the screen as they arrive. If it goes quiet for
  longer than its limit with nothing shown, the same request is asked again on another key and, if that one is
  silent too, on the next model of your list; the first sentence wins. The limit is learned for each model
  (8 to 20 seconds, longer for a model that is quiet by nature, never above 90; 20 before it has learned). It
  costs one extra request when a healthy model is quiet past its limit (Gemini writing a very large tool call in
  one piece), counted in "Extra requests" with how many answered first. `thought_quiet_s` /
  `KAME_THOUGHT_QUIET_S`: a number for every model, `0` = off.
- **What it does when a model says busy.** After a 503 ("high demand", "overloaded") on a key, the retry is raced
  by the next model of your list from its first instant instead of after a timer. One request on the next model
  for such a reply.
- **A model left out is looked at again; a dead best model is asked less often.** A list model remembered as
  failing stays behind only until its retest is due (10 minutes after its latest failure, doubling per failure in a
  row, at most 2 hours); your main model, when remembered as failing and not in a busy window, is asked beside a
  reply every 20, 40, 80, 160 seconds, then every 5 minutes.
- **What no rotation can do.** If a provider refuses every model of your list at once, nothing in a one-provider
  list can answer; a model of another provider at the end of the list is what answers then.
- Not for background jobs, not with hedging off; under "Never switch" no other model is asked.

> **1.8.4.2 — a model that keeps failing stops making you wait.**

- **Your best model still leads, unless it keeps failing.** KAME remembers, across restarts, the last outcomes
  of each model. When your main model's latest outcome is a failure and it failed at least twice in its last ten
  tries (seven days), a reply no longer waits on it: it starts on the next model of your list, and your main
  model is asked beside it. If your main model answers first, the reply is its own; if it speaks again while the
  other one answers, the next reply starts on it. While your main model is healthy nothing changes and nothing
  extra is sent. `KAME_NO_REMEMBERED_TROUBLE=1` turns it off.
- **A model refused busy is not handed the same reply again** within that reply.
- **The start probe's event is right again**: the ask beside a reply was read as "no first word" and claimed
  twice (a 1.8.2.9 slip).

> **1.8.4.1 — your prompt cache is back, a blocked prompt stops at once.**

- **Your prompt cache is back.** Since 1.0.4 KAME switched Agent Zero's prompt cache off for every provider,
  because free Gemini keys refuse it. Now the request goes through; a model that refuses it pays one extra
  request, is remembered for 30 days and is sent without it. The rule reads the refusal, never the provider's
  name. The `prompt_caching` setting turns it off.
- **A prompt no key can answer stops at once.** A provider's safety refusal used to be read as a refused
  key: every key was tried and rested, and two wordings never stopped at all. Now it goes straight back and no
  key is punished. The same for Anthropic's "extra usage is required for long context", which only a shorter
  request can cure.
- **A reply soon after your model was busy does not wait for it to refuse again.** It starts on the next model
  of your list and asks yours beside it; whichever starts answering first is shown, yours included.
- **One number on the screen.** The header, the chip and the sentence give the same count.
- **What KAME did for you, over time.** `Since 12 Oct: 1,240 replies, 96 saved from a provider error.` Kept on
  your machine; it survives a restart and Clear pool.
- **Sent in the last 24 hours**, beside the provider's own daily limit when it states one. Display only.
- **A very short cut answer is no longer repeated** ("Hello Hello world").
- **`1. 1.` is gone.** The numbered lists in Settings count once.

> **1.8.3.1 — any model has a way down, one live line, a popover on the chip.** A reply that starts on model X falls back X, then your main model, then the rest of your fallback list; picking another model for a chat no longer switches the help off (a background job is never raced and never switches on its own account, a stopped important job goes down your list once; an empty list still never switches). The chat's "Calling LLM..." line says in seven states what KAME is doing, with the same words as the Hermes version; the chip opens a popover with your models, the last five replies in plain sentences and a button to the page; the page reads the status every second; "Wait for the first token: Off" is 120 seconds. Offline suites 69 / 69 green. Not yet run on a real Agent Zero. See [validation and limits](VALIDATION.md).

> **1.8.3.0 — the same page as the Hermes port, your fallback list belongs to your main model.** Includes everything planned for 1.8.2.9 (never released on its own). Settings, Events, Background jobs and the Overview say what the Hermes page says, in the same order; the fallback is Automatic, Set time or Never; the model field of a fallback row searches Agent Zero's own models; the list is used only for a reply that started on your main model; a request error ("unsupported parameter") is not blamed on your keys and an NVIDIA "payment required" rests the key for the long window; a 503 is a busy server; your keys are counted before the first call. Offline suites 62 / 62 green. See [validation and limits](VALIDATION.md).

> **1.8.2.9 — a page you can read, the wait on the chat line.** No more pop-up per error: when KAME waits for a key, the chat's own status line ("Calling LLM...") and the chip say what it waits for and how long is left, with one time and one count everywhere. The menu entry and the page are called **API Rotation**: three plain sentences first, one ring per model in the order of your fallback list, what KAME did, the three settings you reach for, the rest folded under Details; models that share one dead key are one row. Settings sit on the Hermes port's shelves, and your fallback models are edited in rows with Agent Zero's own model search. When your best model is busy, KAME asks it again on a 20-second clock, best first, instead of once per key; no reply waits behind two silent models; speed has plain words (**Saver · 1x**, **Balanced · up to 1.1x**, **Faster · up to 1.3x**), and Faster sends one request on a good reply. Background jobs (chat names, memory, compression) get a budget, and the page says where your quota went. The instrument logs rotate instead of stopping. Offline suites 52 / 52 green (341 new 1.8.2.9 tests); not yet run on a real Agent Zero, and the reply-path cost and idle CPU have not been measured on a server, so nothing is claimed there. See [the changelog](CHANGELOG.md).

> **1.8.2.8 — speed first.** A reply still silent at about 3× its model's usual first word is raced by the next model of your list, and the first to answer is shown (live on the same rules: median reply 2.6 s on a day the newest Gemini took 2 minutes per word). Two keys answering "overloaded" (or timing out) move the reply to your next fallback model at once; every reply starts on your best model again, one KAME knows is busy is passed down without a request, and a model silent past its own slow bound hands the reply on; *Fallback* and *Wait for the first token* size themselves from what KAME learns about each model; every reply ends with one line naming the model that answered and how long it took. The same as Hermes inside the call, too: a cut answer continued on the next key, a silent key dropped, the agent told whether retrying helps. Offline suites 29 / 29; remote native acceptance on Agent Zero v2.12 / v2.13 / v2.14, 23 + 41 native checks per host. See [validation and limits](VALIDATION.md).

> **1.8.2.7 — every provider learned, your own fallback models, faster when quota runs dry.** 82 providers learned from their own documentation (774 error shapes), a fallback model list KAME uses by itself (Agent Zero has none), keys asked together when a pool runs dry, backup keys for a slow first word, and a panel in Agent Zero's central menu with Events. Offline suites 27 / 27 suites green (88 new 1.8.2.7 tests); remote native acceptance on Agent Zero v2.12 / v2.13 / v2.14 (16 / 16 CI jobs green, 23 + 27 native checks per host). See [validation and limits](VALIDATION.md).

> **1.8.1.8 — clean lifecycle and native interruption handling.** Uninstall/reload preserves other extensions, limiter patches no longer stack, and compression respects native stop/intervention exceptions. All 24 offline suites and remote native Agent Zero v2.12/v2.13 acceptance passed: [14 green CI jobs](https://github.com/Kame696/kame-api-rotation-for-agent-zero/actions/runs/37091291526). See [validation and limits](VALIDATION.md). No Agent Zero installation on the author's computer or real-provider 1.8.1.8 performance claim.

> **Historical real-provider evidence (1.8.1.6).** 1.8.1.6 ran in a real Agent Zero v2.12 session with several real Gemini keys: 12/12 calls answered (6 sequential, 6 concurrent), 48 provider 503s rotated at 1s each, every key used. It also passed all 23 offline suites, the v2.13 compatibility harness, and a cross-port check that gives the same decision as Hermes on all 2,679 recorded refusals.

</details>
