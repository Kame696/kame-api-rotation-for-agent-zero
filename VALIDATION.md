# Agent Zero 1.9.1.9 validation

## 1.9.1.9 - verified runtime

Tested on 2026-12-29 and 30 in one real Agent Zero 2.16 (its launcher's own engine, Windows 11) with free Google keys and seven Gemini models, the small one marked Reserve, while Google was refusing many requests. What 1.9.1.9 did not change was tested on 1.9.1.8, below.

| Check | Result |
|---|---|
| Real app: a task of 7 steps | the better models answered all 7; middle wait 3.2 s, worst 5.1 s; 3.9 requests a step |
| Real app: a task of 6 steps, a few minutes later | the better models answered 2, the marked one 4, asked after 4.9 to 5.1 s with every other silent or refusing; middle wait 6.2 s, worst 6.5 s; 5.5 requests a step |
| Real app: another model picked in the chat, of the list and of none of the lists | the menu, the Overview and the Fallback tab named it as the main with the main of the settings first behind it, each model once; "Use" of a preset, with another model in the chat, put the chat and its button back on the preset's main |
| Real app: voice on Gemini keys, 51 sentences it spoke and then listened to (Portuguese, English, both in one) | 47 written as they were said, three with one letter wrong, one English sentence written in Portuguese; 1.1 to 11 s, the middle one 3.1 s, Google overloaded. Spoken in 1.7 to 9 s, most in 2 to 2.5 s |
| Real app: does the voice say the sentence and nothing else? | yes, 51 of 51. Before the correction it read its own English instruction aloud in 7 of 25 |
| Real app, the released code (2026-12-30, Google overloaded): all nine KAME menus; the first message of a new chat; a task with the code tool | no error on the page; answered in 8.4 to 10.2 s; right, in 12.3 and 15.1 s |
| Real app, the released code: the small menu right after a restart, and with another model just picked | it named the model the next reply started on; the picked model is the main, and the reply of the model before it is not announced |
| A plain-text answer that stops after its first words | found in real use in Hermes on 2026-12-30 (204 s on one model with the others free). Corrected in both and proved by tests with the real walk; not seen live, a provider cannot be made to stop halfway |
| Real app, the final rule of the Reserve (2026-12-30, 18:11 to 18:17, Google overloaded): two first messages of new chats, a task with the code tool, then a task of 6 steps with one call each | all answered and right; first messages in 8.2 s and, right after a restart, about 15 s; the 6 steps in 29 s: the main, tested beside the marked model, answered in 2.8 and 2.1 s and led the next step both times. All nine menus: no error |
| **Beside 1.9.1.7 in the same minutes, real keys, Google overloaded** (2026-12-30, two test installs of Hermes taking turns, the same decision core in both ports), the small model unmarked in 1.9.1.7 -> marked in 1.9.1.9 | the released rule, 19 and 21 steps: wait a step 3.9 -> 2.7 s, middle 3.6 -> 1.4, worst 10.4 -> 6.1, requests 2.5 -> 3.8; the better models answered 8 -> 5. Rounds on earlier drafts of the rule, corrected since: 3.5 -> 5.5 s (43 and 42 steps), 3.8 -> 4.4 s (22 and 20) |
| Simulated, 400 steps each (240 in the last), the same comparison | average wait: calm 4.4 -> 3.6 s; overloaded 11.2 -> 5.8 s (9 of 10 under 28.1 -> 7.6, the longest 87 -> 82); main model down 4.4 -> 3.8 s; hours after an overload 3.6 -> 3.7 s. Middle wait: 3.3 -> 3.2, 3.5 -> 3.0, 3.3 -> 3.5, 2.6 -> 3.2 s. Requests a step: 1.3 to 2.8 -> 3.2 to 3.7 |
| The same runs: was the marked model asked before every other was asked or had just refused? | in 229 of 1,440 steps, while an overload of the others, seen in the replies just before, was remembered; one of the others was then tested beside it |
| Nothing marked, 160 simulated runs | every decision the same as 1.9.1.7 |
| Tests | the whole suite passed on GitHub for this code, on Windows, Linux and macOS (Python 3.11 to 3.14) and inside Agent Zero's own code (2.12, 2.13, 2.15, 2.16) |

What to know: with a model marked Reserve and Google overloaded, KAME sends about one and a half times the requests of 1.9.1.7 with the same small model unmarked; the first replies of an overload wait about 6 s, the next ones begin on the marked model at once. Without a mark nothing changes.

Not tested: a calm day with real keys; 1.9.1.9 beside 1.9.1.7 inside Agent Zero itself (it was run in Hermes); an account as the main model at its real limit (simulated); any provider other than Google with a real key.

# Agent Zero 1.9.1.8 validation

## 1.9.1.8 - verified runtime

Tested on 2026-12-29 in one real Agent Zero 2.16 (its launcher's own engine, Windows 11) with free Google keys, and with Agent Zero 2.16's own code on simulated providers for what needs an account or a local server.

| Check | Result |
|---|---|
| Plugin suite | the whole suite, 209 files: green on the released code |
| **An account at its limit from the start; in the middle of a task; Copilot at its limit; LM Studio off; Ollama off** (simulated providers) | all five tasks ended: 8.5, 8.4, 6.5, 6.1 and 6.2 s. On 1.9.1.7 each one was lost, after 15 to 60 s, and the list was never asked |
| A healthy account that thinks 14 s a step (simulated) | it answered every step; no other model was asked |
| A main model with keys (simulated) | unchanged |
| Real app: chats while every model was overloaded | answered; 26 s for the one sent while every model answered 503 |
| Real app: Reserve marked and unmarked; the agent's questions to `kame_state`, also inside a parallel call | right |
| Real app: voice on Gemini keys, three recordings (Portuguese, English, both) | 1.7 to 7.9 s, 9 s for the first of the day; the local Whisper on the same computer took 18 to 23 s and misread the English |
| Real app: spoken sentences | 3.0 to 3.2 s |
| Speed against 1.9.1.7 (the decision core is the same file in both ports; run in the Hermes one) | equal on twelve simulated situations |

What to know: with a model marked Reserve, a step may wait up to 5 seconds in a storm before the reserve is asked. Without a mark nothing changes.

Voice on your Gemini keys is off at first. With it on, what you say is sent to Google.

Not tested: a real account at its real limit; any provider other than Google with a real key.

# Agent Zero 1.9.1.7 validation

## 1.9.1.7 - verified runtime

Tested on 2026-12-24 in one real Agent Zero (its launcher's own engine, Windows 11), free Google keys and six Gemini models, on an evening when every key had used up its free day.

| Check | Result |
|---|---|
| The silence, seen on 1.9.1.6 in real use the same evening (in Hermes; the decision core is the same file in both) | one reply sent nothing for 1,132 s (19 minutes) while a new message was answered in 5 s |
| The same case as a test (every model overloaded, every key's day over) | 1.9.1.6: no request ever again in 25 simulated minutes; 1.9.1.7: it goes on asking, one key at a time |
| New tests, run on both versions | 1.9.1.6 fails them, 1.9.1.7 passes |
| **1.9.1.7 in the real Agent Zero, three chats, 6 replies of the model, every key's day over** | 6 of 6 answered, 108 requests, 90 of them refused; median 34 s a reply, worst 143 s (Google took 124 s to begin that answer, with other models asked beside it); a request was open nearly all the time |
| Tests | the 94 test files this change touches: all green. The whole suite (200+ files) was last run, all green, on 1.9.1.6 |

What to know: a key whose day is over is asked again after 20 seconds, then after twice as long each time, up to 10 minutes. So late on such a day two tries can be up to about nine minutes apart. That is as in 1.9.1.5 and 1.9.1.6.

Not tested: the exact moment of the silence (all six models overloaded in one reply) did not come back in the live runs, so it is proved by tests and by the log of 1.9.1.6; any provider other than Google with a real key.

# Agent Zero 1.9.1.6 validation

## 1.9.1.6 - verified runtime

Tested from 2026-12-22 to 2026-12-24 in one real Agent Zero (its launcher's own engine, Windows 11), free Google keys and six Gemini models.

| Check | Result |
|---|---|
| Plugin suite | every test file green on the released code |
| **1.9.1.6 against 1.9.1.5 in the real app, in turns (2026-12-24, 12 chats and 54 steps each, all answered)** | wait for the model, a step: 18.1 s -> 8.9 s (median 8.6 -> 6.5, worst 221 -> 31; without that one step of 221 s, 14.2 -> 8.9); whole chat 98 s -> 58 s; requests a step 3.8 -> 3.5 |
| The same two in a calm hour (2026-12-23) | equal: 9.0 s and 8.7 s a step, with more requests in 1.9.1.6 (2.9 and 4.6 a step) |
| An earlier build beside 1.9.0.9 and 1.9.1.5 on the same three tasks, then in reverse order (six chats each) | whole chat 80 s, 60 s and 43 s; wait for the model a step 15.9 s, 9.2 s and 10.4 s; steps 25, 28 and 19 (fewer steps is partly the model's own choice) |
| Every menu of the plugin opened on the final build | nine of nine, no page error |
| Weight (the whole Agent Zero, percent of one core of eight) | at rest 0.5%; during a reply 8.1%; memory 1,590 and 1,638 MB, Agent Zero's own included |
| The page answers after the container starts | 36 s, the engine's own start included |

One isolated test of the new rule alone (does a second request leaving with the reply help?), on 2026-12-24 in an hour of refusals, did not reach the mark set for it beforehand; the whole version did, in both apps.

Not tested: any provider other than Google with a real key (they were checked against the providers' own documents); the same Agent Zero without the plugin, for its share of the weight.

Limits the providers document: 193 read again, 164 as the provider means them, 26 say nothing, 3 are not used by Agent Zero, 0 wrong.
`tools/parity_check.py` and `tools/authorship_check.py`: clean.

The versions between 1.9.0.5 and 1.9.1.5 have their checks in their release notes.

# Agent Zero 1.9.0.5 validation

## 1.9.0.5 - verified runtime

Offline only. No real Agent Zero session was run for this version. The whole offline suite (`tests/run_all.py`):
104 / 104 suites, about 370 s of suite time (the one failure of the first pass, an old key-add test, was the shape
rule of the first D2 draft; it passes with the final rule). New tests: `test_v1_9_0_5_retest`,
`account_confirm`, `reset_report`, `key_check`, `undo_keys`, `chat_notice`. `tools/parity_check.py`: clean (one
new written difference, `live_chat_line`); `tools/authorship_check.py`: ok. `tools/a0_upgrade_check.py` on Agent
Zero v2.16: 14 of 15 patch points unchanged (`save_dotenv_value` only adds a secrets-cache refresh, accepted),
27 of 27 host facts, live harness green. `chaos` and `race_chaos` were not run for this version (nothing in the
race changed). Not covered: a real key and a real provider behind the re-test.

# Agent Zero 1.9.0.1 validation

## 1.9.0.1 - verified runtime

Offline only. No real Agent Zero session was run for this version. 88 / 88 suites green (30 new tests in
`test_v1_9_0_1_matrix`, which ports the Hermes audit matrix: a stalled reply handed to the next free model, one key
and no list, "Never switch", the only key busy, an answer that began and went silent); `tools/chaos.py --hedge`
(400 seeds x 12 calls): 0 defects; `tools/race_chaos.py` (seeds 0-159, with worlds of one key, no list, "Never
switch", a model of another provider, a model whose every request hangs, and the two worlds of the new invariant
I9 - a reply is never left waiting while a free model or key existed that the rules allow): 0 defects, and with the
hand-over of a stalled reply switched off it finds I9 on all 5 stall_exit seeds of the range; `tools/parity_check.py`:
clean (the new `answer_quiet_s` equals Hermes' in default, range and words); `tools/authorship_check.py`: ok; the
package builds. Not covered: a provider-side tool inside one stream (Agent Zero's model call never hands KAME such
an event, see CHANGELOG).

# Agent Zero 1.9.0.0 validation (developed as 1.8.4.3)

## Verified runtime

Offline only. No real Agent Zero session was run for this version. 87 / 87 suites green (93 new tests in
`test_v1_8_4_3_quiet_guard`, `test_v1_8_4_3_busy_cross` and `test_v1_8_4_3_retest`); `tools/chaos.py --hedge`
(400 seeds x 12 calls): 0 defects; `tools/race_chaos.py` (150 raced replies, with a stand-in model that thinks and
then hangs or fails, and three new invariants on what reaches the page): 0 defects; `tools/parity_check.py`: clean (one
written difference, the default of `thought_quiet_s`); `tools/authorship_check.py`: ok; the package builds.

# Agent Zero 1.8.3.1 validation

## Verified runtime

Offline only, so far: 69 / 69 suites green (179 new 1.8.3.1 tests in 7 files, and the 1.8.3.0 tests that pinned
the main-model-only rule or the old words rewritten to the new rule). Among the new tests: a reply that
starts on any model X walks X, the main model, then the rest of the list; a background job and an empty list
never switch; the chat line has seven states whose words are the ones of a fixture shared byte for byte
with the Hermes port; the chip popover (sections, rings, one status per model, the last five replies as
sentences) is built by one pure function tested in node; the page reads every second and the chip every
second or every fifth; Off is 120 seconds; and `tools/parity_check.py` reads the settings and the
timing constants of both ports and fails on any difference that is not written down with its reason
(decision 0017).

# Agent Zero 1.8.3.0 validation

## Verified runtime

Offline only, so far: 62 / 62 suites green (232 new 1.8.3.0 tests in 10 files). Among the new tests: the fallback
list is used only for a reply that started on the main model; a request-shape 400 rests nothing and an NVIDIA 402
rests the key for the long window; a 503 is one second and never escalated; the keys Agent Zero holds are counted
before the first call and the report carries fingerprints only; the Fallback models tab, the Settings tab, the
Events tab, the Background jobs tab and the Overview carry the sentences, labels and order of the Hermes page
(checked against a frozen copy of the Hermes sources, `tests/fixtures/hermes_1829_ui_strings.json`, where each
sentence is shared word for word, adapted with a reason, or left out with a reason); the model search finds
Agent Zero's store when the person types.

## Boundaries

- **Not yet run on a real Agent Zero.** The native checks on pinned v2.12, v2.13 and v2.14, the upgrade check
  against those checkouts and a session on a real server have not been run for 1.8.3.1 (nor 1.8.3.0). The new tabs are checked
  in tests and in the sources, not on a live screen.
- **Not measured:** the cost of the reply path and the idle CPU (`tools/bench_reply_path.py`,
  `tools/bench_status.py`). This version claims no speed-up and no saving there.
- The counters of "This Agent Zero process" start at zero whenever Agent Zero restarts.
- The page reads the status every second, as the Hermes page does (it was every 3 seconds in 1.8.3.0). The chip's
  popover and the chat line are checked in tests and in the sources, not on a live screen.
- Two timing parameters differ from the Hermes port on purpose and are on the parity check's allowlist with their reasons:
  the automatic first-token ceilings and the age at which a reading is called old.
- Hermes items with no Agent Zero twin are listed with their reasons in `decisions/0016-hermes-only-items-left-out.md`.

---

# Agent Zero 1.8.2.9 validation

## Verified runtime

Offline only, so far: 52 / 52 suites green (341 new 1.8.2.9 tests in 23 files). Among the new tests: a busy best model is asked at most
once per 20 seconds across conversations; no reply waits behind two silent models; Faster sends
one request on a good reply and steps back to Balanced after a quota refusal; a background job
stops inside its budget; the instrument logs rotate; every number on the page and in the chip comes
from one view; the page and the settings carry the Hermes port's shelves and words (checked
against a frozen copy of them, `tests/fixtures/hermes_1829_ui_strings.json`); the fallback list
editor merges in the right order and keeps lines written by hand.

## Boundaries

- **Not yet run on a real Agent Zero.** The native checks on pinned v2.12, v2.13 and v2.14, the
  upgrade check against those checkouts and a session on a real server have not been run for
  1.8.2.9. The status-line heading and the page are checked in tests and in the sources, not on a
  live screen.
- **Not measured:** the cost of the reply path and the idle CPU (`tools/bench_reply_path.py`,
  `tools/bench_status.py` exist and are tested offline; their numbers have not been taken). This
  version claims no speed-up and no saving there.
- The speed words give the most a day may spend at the default budget; what a given day spent is
  on the page ("Extra requests this hour").
- Hermes items with no Agent Zero twin: the fallback-list reach warning, reading YAML without
  PyYAML, the Gemini signature check on cross-model legs (reasons in `CHANGELOG.md`).

---

# Agent Zero 1.8.2.8 validation

## Verified runtime

[CI 39127288740](https://github.com/Kame696/kame-api-rotation-for-agent-zero/actions/runs/39127288740) on the
release commit: the offline suites on Linux, Windows and macOS, Python 3.11 / 3.12 / 3.13 / 3.14,
and the pinned official Agent Zero v2.12, v2.13 and v2.14 hosts (Python 3.13). Per host, the 23
1.8.1.8 checks (`tests/native_1818.py`) and 41 checks of `tests/native_1827.py`, all through the
real LiteLLM / OpenAI SDK over local TCP:

- everything listed for 1.8.2.7 below;
- a key that accepts and then says nothing is dropped after the first-token wait, the next one
  answers; an answer cut mid-stream is continued on the next key, which is sent what was shown,
  and nothing is shown twice; an error every key refuses reaches Agent Zero's `format_error`
  text with the line telling the agent that retrying will not help;
- **1.8.2.8:** a model answering 503 "overloaded" on two keys is answered by the next model of
  the list after those two requests, within seconds, and remembered as busy; without a list the
  configured model keeps being asked; a turn ends with the line naming its model and time.

Offline: 29 / 29 suites, 68 new tests (`tests/test_v1_8_2_8.py`, `tests/test_v1_8_2_7_parity.py`), among them: a reply silent past its model's slow bound answered by the next model of the list; a late reply raced by the next model and, when that one is silent too, by the one after it, the first to answer shown and nothing recorded on the first pool; a raced model never cut before its own bound; a model known busy passed down without a request.

## Boundaries

As for 1.8.2.7 below: native Agent Zero ran only on disposable remote runners, with real SDK and
TCP but no real provider credentials. The automatic numbers (switch time, first-token wait) are
learned from each installation's own traffic and start from the stated cold values; their effect
on a real provider's latency has not been measured on this port.

---

# Agent Zero 1.8.2.7 validation

## Verified runtime

[CI 39056656954](https://github.com/Kame696/kame-api-rotation-for-agent-zero/actions/runs/39056656954)
passed all 16 jobs at candidate ef204b4eb14af1ba811553c8ed340f4c12f3bcd6:

- All 27 offline suites on Linux, Windows and macOS, Python 3.11/3.12/3.13/3.14
  (88 new 1.8.2.7 tests: 37 provider, 27 speed and fallback, 24 review regressions).
- Pinned official Agent Zero v2.12 (b1cbd1f960a1a5c4482b324dcff4742aa67b7a51),
  v2.13 (e3051fb584b1a36be2b0a0c90606f1c2c2d356ec) and v2.14
  (ff2a5b9c9c4e490ba38dd7c313e779510bb2071a), Python 3.13.
- Per host: every existing native check and the 23 1.8.1.8 checks
  (`tests/native_1818.py`), then 27 1.8.2.7 checks (`tests/native_1827.py`), all
  through the real LiteLLM/OpenAI SDK over local TCP:
  - a key that stays silent for 4 s gets a backup; the backup answers well before,
    whole and native, and only its words reach the screen;
  - every key of the configured model resting: the first fallback model answers,
    built by Agent Zero's own `models.get_chat_model`, the configured model is not
    asked, and the next call answers on the configured model again;
  - a call outside the conversation (a plugin's own streaming call) never switches;
  - a closed door (503 "no instances") goes to the fallback model after one knock;
    without a list the whole pool waits for the door, one request, not one per key;
  - the panel's two API handlers run in the host's real plugin layout
    (`usr/plugins/api_rotation_by_kame`), a setting is saved and in force, a bad
    value is refused, no key appears in any report.

## Provider answer keys

837 documented error shapes of more than 70 providers (`tests/provider_keys/`, the keys the
Hermes port is graded on), through `_is_terminal_error` and `_kame_decide_failure`
(`tools/provider_doc_gate.py`). Floors pinned in `tests/test_v1_8_2_7_providers.py`.

| Shape | family | action | window | scope | stated waits |
|---|---|---|---|---|---|
| openai-SDK exception | 674 | 675 | 116 | 96 | 6 / 6 |
| LiteLLM exception (what Agent Zero receives) | 670 | 674 | 115 | 96 | 6 / 6 |
| Hermes 1.8.2.7, same keys | 670 | 670 | 116 | 92 | — |

## Reviews

Three adversarial reviews of the whole change.
Every finding is fixed and pinned by a test that fails on the build the review read.

## Boundaries

Native Agent Zero ran only on disposable remote GitHub runners, not on the owner's
computer. Network fixtures used the real SDK and TCP but no real provider
credentials; they do not establish live provider quota, latency gains or model
quality. 1.8.2.7 has not run in a real Agent Zero session with real keys yet;
earlier real-provider results remain historical. The backup and burst speed-ups
were measured on Hermes with real refusal timings, not on this port. Finite tests
establish these contracts, not zero bugs or universal uptime. Restart Agent Zero
after upgrading.

## Preservation

Classification, healthiest-key selection, quota policy, native stream/result
ownership, global settings and public history are retained. Every 1.8.1.8 suite
passes; the pinned source counts that 1.8.2.7 changes on purpose say why in the test.
Model switching happens only through the user's own `fallback_models` list, for the
conversation only, never after anything was shown. Release ZIP inventory, CRC,
SHA-256 and Git-blob equality are checked at publication.

---

# Agent Zero 1.8.1.8 validation (previous release)

## Verified runtime

[CI 37091291526](https://github.com/Kame696/kame-api-rotation-for-agent-zero/actions/runs/37091291526)
passed all 14 jobs at candidate 8f47029ab72a0e356d2a68adbfd9cdd831a5e41b:

- All 24 offline suites on Linux, Windows and macOS, Python 3.11/3.12/3.13/3.14.
- Pinned official Agent Zero v2.12 (b1cbd1f960a1a5c4482b324dcff4742aa67b7a51)
  and v2.13 (e3051fb584b1a36be2b0a0c90606f1c2c2d356ec), Python 3.13.
- All existing native-host compatibility checks, then 23 extended checks per
  host: 20 load/unload cycles, real LiteLLM/OpenAI SDK over local TCP, 429
  rotation, truncated HTTP streams, original messages/model/temperature,
  incomplete tool request followed by exactly one complete ResponseTool call,
  native early-stop, cancellation and a disabled-rotation negative control.
- 18 targeted offline lifecycle/control-flow tests. Fourteen witnesses failed
  on unchanged 1.8.1.6 before the repair; the original 23 suites already passed.

The first candidate CI failure is retained: stale version assertions and using
the v2.13 fingerprint baseline for v2.12. Assertions remain strict. The v2.12
baseline is the unchanged, previously published KAME 1.8.1.2 baseline; no
fingerprint was regenerated merely to accept a failing check.

## Local dispatcher comparison

Matched offline healthy calls, diagnostics disabled equally, six alternating
rounds and 2,850 measured calls per version/key-count. Same answer/reasoning.
This excludes provider latency and is not a claim about end-to-end speed.

| Keys | 1.8.1.6 median / p95 (ms) | 1.8.1.8 median / p95 (ms) |
|---|---|---|
| 1 | 0.0805 / 0.2093 | 0.0915 / 0.2004 |
| 2 | 0.0717 / 0.1435 | 0.0786 / 0.1283 |
| 14 | 0.1362 / 0.4016 | 0.1223 / 0.1993 |

All pass the declared noise gate: p95 increase at most max(0.025 ms, 10% of
baseline). Small mixed median changes and host scheduling noise preclude a
universal speedup claim. Hermes's 63–65% snapshot saving is not attributed here.

## Boundaries

Native Agent Zero ran only on disposable remote GitHub runners, not on the
owner's computer. Network fixtures used the real SDK and TCP but no real
provider credentials; they do not establish live provider quota or model quality.
Earlier 1.8.1.6 real-provider results remain historical, not 1.8.1.8 validation.
One existing platform-specific filesystem test skips on Windows. Earlier host
versions retain historical coverage, not a new native-runtime matrix claim.
Finite tests establish these contracts, not zero bugs or universal uptime.
Restart Agent Zero after upgrading; no transparent legacy hot-reload claim.

## Preservation

Rotation classification, healthiest-key selection, quota policy, native stream/
result ownership, global settings and existing public history are retained.
No request racing, model downgrade, automatic updater or owner installation.
Release ZIP inventory, CRC, SHA-256 and Git-blob equality are checked separately
at publication; the release page records the exact asset digest.
