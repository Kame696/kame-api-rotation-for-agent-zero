https://github.com/user-attachments/assets/d2db36b2-f0e7-4de8-b7a5-cbadabeb526d

<div align="center">

# 🐢⚡ KAME: free API key rotation for Agent Zero

### A key hits its limit? Another answers. A model is slow? Another is asked too.

[![Version](https://img.shields.io/badge/version-1.9.1.9-blue.svg)](CHANGELOG.md)
[![Agent Zero](https://img.shields.io/badge/Agent_Zero-v1.14%2B_·_verified_v2.16-purple.svg)](HISTORY.md#verified)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**[⚡ Install](#install-fast) · [🔬 How it works](#how) · [🖥️ Screens](#screens) · [❓ Questions](#faq) · [📚 Details](DETAILS.md)**

</div>

An API key has a limit. When you reach it, or when the model is overloaded, your agent waits or stops with an error.

**KAME keeps it going.** Give it several keys and models, and it changes between them by itself. It is free, runs inside Agent Zero and works with any provider: Gemini, OpenRouter, OpenAI, Anthropic, NVIDIA, DeepSeek and the rest.

<a id="install-fast"></a>
## ⚡ Install in 3 steps

1. **Install.** In Agent Zero: **Plugins → Plugin Hub**, search **KAME**, install.
2. **Add your keys.** In **Settings → Model Provider**, paste all your keys in your provider's API key field, separated by commas: `key1,key2,key3`.
3. **Restart Agent Zero** once. Watch it in **API Rotation**, in the central menu.

**Then add a second model.** In **API Rotation**, tab **Fallback models**. When your model is slow, busy or out of quota, the next one on your list answers.

<a id="how"></a>
## 🔬 How it works

<p align="center"><img src="https://raw.githubusercontent.com/Kame696/kame-api-rotation/main/assets/kame-flow.png" alt="How a request goes and comes back. Your agent asks and KAME picks the healthiest key. If it answers in time, you get the reply. If the model is slow, another one is asked too and the first to answer wins. If the key is at its limit, it rests as long as the provider asks and the next key is picked. If the model is busy, the next one on your list is asked." width="640" /></p>

Your own model is the first choice. When it is busy or slow another one takes its place, and it comes back when it answers well again. KAME only uses models you put on your list.

**Want a small model only as the last resort?** Mark it with **R** (Reserve) in your list: it answers only when the others all have a problem at that moment: they refused, or stay silent past 5 seconds. While that lasts it starts each reply at once, and one of the others is tested beside it, to go back as soon as it answers.

**Is your main model an account or a model on your own computer?** It answers alone and is never left for being slow. If it reaches its limit or is switched off, your list goes on with the task.

<a id="why"></a>
## 🆚 How is it different from plain rotation?

<p align="center"><img src="https://raw.githubusercontent.com/Kame696/kame-api-rotation/main/assets/kame-compare-2.png" alt="Plain rotation just swaps keys. KAME learns from the errors. No rotation, plain round-robin and KAME, side by side. A key hits its limit: a healthy key answers and the other rests. One model ran out: same key, next model. The model is slow: KAME asks another too and the first wins. Every key is at its limit: it waits for the first one back. It learns each model's pace, its requests a day, and which model fails." width="640" /></p>

**Agent Zero alone** is the middle column. It takes your keys in turn and does not remember which one was refused. A refused call gets two more tries, then an error.

**Tested on a bad evening.** Every free key had used up its quota for the day, and Google refused 90 of 108 requests. All 6 replies still came, half of them within 34 seconds. [See every test](HISTORY.md#verified).

<sub>Agent Zero v2.16 read at its source, 2026-12-23. The ten projects in the picture: their pages and a code search, 2026-12-24. "None" is what that found, not a proof that none exists.</sub>

<a id="screens"></a>
## 🖥️ What you see

**One click beside the message box:** your models in order, and the keys that are free.

<p align="center"><img src="https://raw.githubusercontent.com/Kame696/kame-api-rotation/main/assets/agent-zero-menu.png" alt="KAME's small menu beside the message box: models, free keys and the fallback switch" width="320" /></p>

**And a full page:** one ring per model, one slice per key. A thin slice is a key at rest.

<p align="center"><img src="https://raw.githubusercontent.com/Kame696/kame-api-rotation/main/assets/agent-zero-models.png" alt="KAME in Agent Zero, Overview: one ring per model, one slice per key, in the order the models are asked" width="100%" /></p>

<sub>Sample data. A key never appears on a screen. [Every screen](DETAILS.md#screens).</sub>

**Voice too:** turn on "Voice on my Gemini keys" and the microphone and the spoken replies use your keys, usually in 2 to 5 seconds, with nothing heavy on your computer. What you say goes to Google.

<a id="agents"></a>
## 🤖 Your agent knows too

Ask it **"how are my keys?"**. It knows how many are free, which models are busy, which one gave each answer and why. Ask it **"do I have room for a long task?"** or **"why did that model answer?"** too. It never sees a key and changes nothing.

<a id="faq"></a>
## ❓ Questions

<details>
<summary><b>Is it really free?</b></summary>

Yes. MIT license, no account, no telemetry, nothing to buy. You pay only your provider, if it charges, and free keys such as Gemini's work.
</details>

<details>
<summary><b>Do I need it?</b></summary>

- ✅ You use free keys that hit limits.
- ✅ You have one key that sometimes stalls: it gets a second try.
- ✅ You use several models or providers.
- ➖ You do not need it with one paid key that never hits a limit and no second model.
</details>

<details>
<summary><b>Do more keys always mean more quota?</b></summary>

Only when each key has its own. Gemini counts per Google Cloud project, so two keys of one project share one allowance. It also counts per model, so every model you add brings its own.
</details>

<details>
<summary><b>Which providers work?</b></summary>

Any provider Agent Zero uses with an API key. KAME reads the error itself, not the provider's name. 76 providers were studied in their own documentation; Google is the one this version was tested on with real keys.
</details>

<details>
<summary><b>Are my keys safe?</b></summary>

Yes. Each key goes only to its own provider. Screens and logs show a short code in its place, never the key. There is no server of KAME's and no telemetry. [Everything it keeps on your disk](DETAILS.md#privacy).
</details>

<details>
<summary><b>Does it send extra requests?</b></summary>

Sometimes: when a reply is late, stops in the middle, or, on free keys with requests to spare today, together with a model that is often very late. The switch **Save requests** turns this off, and the page shows how many were sent.
</details>

<details>
<summary><b>Can you show me a complete setup?</b></summary>

The author's own, on Gemini's free tier, has six models for the chat and two light ones for small jobs. [See the list and the order](DETAILS.md#setup).
</details>

<details>
<summary><b>Why not LiteLLM or another gateway?</b></summary>

A gateway is a server you start and keep running. KAME is a plugin: nothing else to start, and it sees the model you picked, your list and the reply on your screen. Gateways are ahead on cost tracking and on serving any program. [The full comparison](DETAILS.md#gateways).
</details>

<details>
<summary><b>How do I turn it off or remove it?</b></summary>

**Settings → Troubleshooting**, on its page, has the switch that turns it off. Before you remove it, run `/kame-keys undo`: Agent Zero then keeps the first key of each provider, so put a working one first.
</details>

## 📚 Want more?

<a id="install"></a><a id="keys"></a><a id="panel"></a><a id="settings"></a><a id="commands"></a><a id="errors"></a><a id="vs"></a><a id="fast"></a><a id="gateways"></a><a id="privacy"></a><a id="verified"></a><a id="new"></a><a id="history"></a>

- **[Details](DETAILS.md):** [install by hand](DETAILS.md#install) · [settings](DETAILS.md#settings) · [commands](DETAILS.md#commands) · [how each error is read](DETAILS.md#errors) · [privacy](DETAILS.md#privacy)
- **[Tests and versions](HISTORY.md):** [what was tested](HISTORY.md#verified) · [what is new](HISTORY.md#new) · [every version](HISTORY.md#history) · [changelog](CHANGELOG.md)
- **[KAME for Hermes](https://github.com/Kame696/kame-api-rotation-for-hermes):** the same engine, for the other agent

<div align="center">

⭐ **If KAME saved you a wait, a star helps others find it.**

Made by **[KAME](https://github.com/Kame696)** · Discord [`kame055856`](https://discord.com/users/92623334981775360) · [Report a problem](https://github.com/Kame696/kame-api-rotation-for-agent-zero/issues) · [MIT license](LICENSE)

</div>
