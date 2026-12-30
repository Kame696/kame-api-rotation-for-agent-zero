/**
 * KAME view logic (1.8.2.9) - what the API Rotation page and the chip above the message box both say.
 *
 * Pure ES module: no Alpine, no DOM, no network. Everything here is a function of the one status
 * view the backend builds (`status_view()` in kame_engine.py, served inside `kame_status` as
 * `view`), so the chip and the page cannot disagree about a count or a time.
 *
 * Ported from the Hermes panel (desktop/plugin.js: KEY_STATE, ringSegments, ringModels,
 * modelState, ringAria, nowSentences, Moves, SpeedCost, quotaShare) with React removed. The rings
 * are returned as SVG text because Alpine cannot repeat an element inside an <svg>.
 *
 * Counts and fingerprints only: the view carries no key, so nothing here can show one.
 */

// -- words -------------------------------------------------------------------------------------

export const RING_COLOUR = {
  bad: "var(--color-error, #ef4444)",
  day: "var(--color-text-quaternary, #8a8f98)",
  ready: "#38bdf8",
  rest: "#f59e0b",
};

/** Per key state: how it is drawn (colour AND shape, so nobody needs to tell colours apart) and
 *  how it reads. `width` is the stroke; `dash` makes a dotted arc. */
export const KEY_STATE = {
  d: { colour: RING_COLOUR.day, dash: "1.2 2.6", glyph: "┈", label: "out for today", width: 6 },
  f: { colour: RING_COLOUR.ready, dash: null, glyph: "◉", label: "answering now", width: 9 },
  o: { colour: RING_COLOUR.bad, dash: "1.2 2.6", glyph: "×", label: "out of rotation — replace it", width: 6 },
  r: { colour: RING_COLOUR.ready, dash: null, glyph: "●", label: "ready", width: 9 },
  s: { colour: RING_COLOUR.rest, dash: null, glyph: "◦", label: "resting", width: 4.5 },
  x: { colour: RING_COLOUR.bad, dash: null, glyph: "×", label: "refused — still being tried", width: 4.5 },
};

export const KEY_ORDER = ["f", "r", "s", "d", "x", "o"];

/** 1.9.1.6 (owner points 216-224): a ready key's colour is its provider's, close to the brand, never orange or red
 *  (those say resting and refused). `[name, slot of the palette]`; two providers on one screen never share a colour
 *  while the palette lasts, and the name beside the dot says it without colours. The same tables as Hermes' panel. */
export const PROVIDER_PALETTE = ["#38bdf8", "#8b7cf6", "#14b8a6", "#ec6fb1", "#84cc16", "#4f7cff", "#c65cf0"];
export const PROVIDER_LOOK = {
  "a0-venice": ["Agent Zero API", 0],
  alibaba: ["Alibaba", 1],
  anthropic: ["Anthropic", 3],
  arcee: ["Arcee", 2],
  azure: ["Azure", 5],
  bedrock: ["Bedrock", 3],
  cerebras: ["Cerebras", 3],
  cohere: ["Cohere", 2],
  cometapi: ["CometAPI", 6],
  commandcode: ["Command Code", 1],
  deepinfra: ["DeepInfra", 5],
  deepseek: ["DeepSeek", 5],
  fireworks: ["Fireworks", 1],
  github: ["GitHub", 6],
  gmi: ["GMI", 2],
  google: ["Google", 0],
  groq: ["Groq", 2],
  huggingface: ["Hugging Face", 4],
  kilocode: ["Kilo Code", 4],
  llamacpp: ["llama.cpp", 6],
  lmstudio: ["LM Studio", 1],
  "meta-ai": ["Meta AI", 5],
  minimax: ["MiniMax", 3],
  mistral: ["Mistral", 6],
  moonshot: ["Moonshot", 5],
  nebius: ["Nebius", 4],
  nous: ["Nous", 1],
  novita: ["Novita", 2],
  nvidia: ["NVIDIA", 4],
  ollama: ["Ollama", 4],
  omlx: ["oMLX", 0],
  openai: ["OpenAI", 2],
  "opencode-zen": ["OpenCode Zen", 2],
  openrouter: ["OpenRouter", 1],
  perplexity: ["Perplexity", 2],
  sambanova: ["SambaNova", 3],
  stepfun: ["StepFun", 0],
  "tencent-tokenhub": ["Tencent", 0],
  together: ["Together", 5],
  upstage: ["Upstage", 1],
  venice: ["Venice", 6],
  vercel: ["Vercel", 5],
  vllm: ["vLLM", 0],
  xai: ["xAI", 6],
  xiaomi: ["Xiaomi", 3],
  zai: ["Z.ai", 5],
};
/** Other names the two apps give the same provider. */
export const PROVIDER_SAME = {
  "ai-gateway": "vercel",
  "alibaba-coding-plan": "alibaba",
  "azure-foundry": "azure",
  gemini: "google",
  "github-copilot": "github",
  "google-gemini": "google",
  "hosted-vllm": "vllm",
  "kimi-coding": "moonshot",
  "llama-cpp": "llamacpp",
  "llama.cpp": "llamacpp",
  "lm-studio": "lmstudio",
  "nebius-token-factory": "nebius",
  "nvidia-nim": "nvidia",
  "ollama-cloud": "ollama",
  "openai-codex": "openai",
  "qwen-oauth": "alibaba",
  veniceai: "venice",
  vertex: "google",
  "x-ai": "xai",
  "z-ai": "zai",
  "zai-coding": "zai",
};

export function providerIdOf(identity) {
  const id = String(identity || "").toLowerCase().split(":")[0].replace(/_/g, "-");
  return PROVIDER_SAME[id] ?? id;
}

/** Models on the person's own machine (`_KAME_LOCAL_PROVIDERS`): no key, so nothing to rotate or count. */
const LOCAL_PROVIDERS = new Set([
  "ollama", "llama-cpp", "llamacpp", "llama.cpp", "lmstudio", "lm-studio", "vllm", "sglang", "localai", "koboldcpp",
  "tabbyapi", "oobabooga", "text-generation-webui", "jan", "gpt4all", "mlx", "local",
]);
const noKeyWord = (identity) =>
  LOCAL_PROVIDERS.has(String(identity || "").toLowerCase().split(":")[0].replace(/_/g, "-")) ? "local model · no key to rotate" : "not used yet";

/** `{ provider: { colour, name } }` for these models, in their order. Pure. */
export function providerLooks(identities) {
  const ids = [...new Set((identities || []).map(providerIdOf).filter(Boolean))];
  const slots = {};
  const free = () => PROVIDER_PALETTE.findIndex((_, slot) => !Object.values(slots).includes(slot));
  for (const id of ids) {
    const wish = PROVIDER_LOOK[id]?.[1];
    if (wish !== undefined && !Object.values(slots).includes(wish)) slots[id] = wish;
  }
  ids.forEach((id, index) => {
    if (slots[id] === undefined) slots[id] = free() < 0 ? index % PROVIDER_PALETTE.length : free();
  });
  return Object.fromEntries(
    ids.map((id) => {
      const words = id.replace(/[-_]+/g, " ");
      return [id, { colour: PROVIDER_PALETTE[slots[id]], name: PROVIDER_LOOK[id]?.[0] ?? words.charAt(0).toUpperCase() + words.slice(1) }];
    }),
  );
}

/** The looks of every model a screen draws (the utility list too), so each provider keeps one colour everywhere. */
export function screenLooks(view) {
  const { also, main } = ringModels(view);
  const utility = [view?.lanes?.utility_model, ...(view?.lanes?.utility || []).map((e) => e.identity)];
  return providerLooks([...[...main, ...also].map((m) => m.identity), ...utility]);
}

/** `[{ id, colour, name }]`: the dots beside "Your models", for the providers of these models. */
export function providerDots(view, identities) {
  const mine = new Set(identities.map(providerIdOf));
  return Object.entries(screenLooks(view)).filter(([id]) => mine.has(id)).map(([id, look]) => ({ id, ...look }));
}

export const SHARED_LIMIT = "The provider counts one limit per key for these models, not one per model.";

/** What tripped a key, in two or three words - the long sentences live in the Events tab. */
export const KIND_SHORT = {
  auth: "refused as a credential",
  billing: "out of credit",
  daily: "daily quota spent",
  denied: "refused",
  empty: "empty answer",
  insufficient_quota: "out of credit",
  other: "refused",
  per_minute: "per-minute limit",
  rate_limit: "rate limit",
  revoked: "key revoked",
  server: "provider error",
  timeout: "timed out",
};

/** One character per kind of move, so a line is never told by colour alone. */
export const MOVE_ICON = {
  backup: "◐",
  cache_off: "○",
  denied_model: "!",
  failure: "↻",
  gave_up: "■",
  invalid_key: "!",
  model_switch: "→",
  quarantine: "■",
  recovery: "✓",
  retest: "↻",
  rotation: "↻",
  storm: "!",
  stream_drop: "↻",
  surfaced: "!",
  switch: "↻",
  wait: "⏸",
};

export const KIND_WORDS = {
  rotation: "Key rests",
  switch: "Next key",
  quarantine: "Key benched",
  invalid_key: "Bad key",
  denied_model: "Not for this model",
  storm: "Provider outage",
  stream_drop: "Answer cut",
  wait: "All keys resting",
  recovery: "Answered on retry",
  surfaced: "Passed to Agent Zero",
  setting: "Setting changed",
  model_switch: "Fallback",
  backup: "Backup key",
  failure: "Next key",       // 1.9.0.9: no answer in time, another key asked (the stall leg)
  stitch: "Answer continued",
  gave_up: "Stopped waiting",
  cache_off: "Prompt cache off",
  retest: "Asked again",
};

/** The engine's short reason in a person's words. */
export const REASON_WORDS = {
  throttled: "a per-minute rate limit",
  "daily quota": "today's quota is spent",
  "out of credit": "the account is out of credit",
  "provider busy": "the provider is busy (overloaded)",
  "no answer in time": "the provider did not answer in time",
  "credential refused": "the provider refused this key",
  "not a valid key": "the provider says this is not a valid key",
  "not allowed on this model": "this key may not use this model",
  "unrecognised error": "an error API Rotation does not recognise - click to read it",
};

// -- time ---------------------------------------------------------------------------------------

/** Seconds from now to an epoch deadline, never negative; null when there is no deadline. */
export function untilEpoch(epoch, nowMs) {
  return typeof epoch === "number" && Number.isFinite(epoch) ? Math.max(0, epoch - nowMs / 1000) : null;
}

const two = (n) => String(n).padStart(2, "0");

/**
 * The ONE formatter of a time LEFT (the twin of `_kame_fmt_left` in the engine): `45 s`, `12 min`,
 * `1 h 05 min`, and past three hours the clock time it ends, `back at 15:40`. Never decimals of hours.
 */
export function fmtLeft(seconds, nowMs = Date.now()) {
  const s = Number(seconds);
  if (!Number.isFinite(s)) return "a while";
  const left = Math.max(0, s);
  if (left < 59.5) return `${Math.max(1, Math.round(left))} s`;
  if (left < 3570) return `${Math.round(left / 60)} min`;
  if (left < 3 * 3600) {
    const minutes = Math.round(left / 60);
    return `${Math.floor(minutes / 60)} h ${two(minutes % 60)} min`;
  }
  const at = new Date(nowMs + left * 1000);
  return `back at ${two(at.getHours())}:${two(at.getMinutes())}`;
}

// -- 1.9.0.7 (A6, plan H11): what holds a waiting reply -----------------------------------------------

/** The words of tests/fixtures/blocking_words_1907.json (a test compares them), with the product named as this page
 *  names it (1.9.0.3 C4): "API Rotation" where the shared words say "KAME".
 *  `{s}` a time left, `{time}` a clock time, `{model}` a model, `{n}` of `{m}`. */
export const BLOCKING_WORDS = {
  lock: "Google is refusing repeated copies of this conversation for a moment - API Rotation asks again in {s}. Clear pool cannot help.",
  busy: "Every model of your list is overloaded right now ({n} of {m}) - API Rotation asks again in {s}. Clear pool cannot help.",
  day: "Today's free quota is used on {n} of {m} keys for {model} (back at {time}). Clear pool cannot help.",
  rests: "{n} keys are resting on the provider's own time (back in {s}). Clear pool lets API Rotation try them now; the provider may refuse again.",
};

/** One blocking text from its kind and its fields; "" for a kind with no words. */
export function blockingText(kind, fields) {
  const template = BLOCKING_WORDS[kind];
  if (!template) return "";
  return template.replace(/\{(\w+)\}/g, (_m, name) => (fields && fields[name] !== undefined && fields[name] !== null ? String(fields[name]) : ""));
}

/** A short time left for the blocking line: `35 s`, `12 min`, `2 h 05 min`. */
function leftShort(seconds) {
  const left = Math.max(0, Number(seconds) || 0);
  if (left < 59.5) return `${Math.max(1, Math.round(left))} s`;
  const minutes = Math.round(left / 60);
  if (minutes < 60) return `${minutes} min`;
  return `${Math.floor(minutes / 60)} h ${two(minutes % 60)} min`;
}

/** The page's line for `activity.blocking` (the decision core's `blocking()`): `{kind, text, clearPoolHelps}`,
 *  or null when nothing holds the reply. */
export function blockingLine(blocking, nowMs = Date.now()) {
  if (!blocking || !BLOCKING_WORDS[blocking.kind]) return null;
  const left = untilEpoch(blocking.until, nowMs) ?? 0;
  const fields = { s: leftShort(left), n: blocking.n, m: blocking.m, model: blocking.model || "your model", time: clockOf(blocking.until) };
  return { kind: blocking.kind, text: blockingText(blocking.kind, fields), clearPoolHelps: !!blocking.clear_pool_helps };
}

/** `back in 12 min` / `back at 15:40`: a time left, ready to follow a name. */
export function backIn(seconds, nowMs = Date.now()) {
  const text = fmtLeft(seconds, nowMs);
  return text.startsWith("back at") ? text : `back in ${text}`;
}

/** `8 min ago`, `just now`. */
export function ago(seconds) {
  const s = Number(seconds);
  if (!Number.isFinite(s) || s < 5) return "just now";
  if (s < 60) return `${Math.round(s)} s ago`;
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return `${Math.round(s / 86400)} d ago`;
}

/** `08:10` from epoch seconds, in the viewer's own clock. */
export function clockOf(epochSeconds) {
  const t = Number(epochSeconds);
  if (!Number.isFinite(t) || t <= 0) return "";
  const at = new Date(t * 1000);
  return `${two(at.getHours())}:${two(at.getMinutes())}`;
}

/** `2 keys` / `1 key`. */
export function count(n, one, many) {
  return `${n} ${n === 1 ? one : many}`;
}

// -- models and keys ---------------------------------------------------------------------------

/** 1.9.1.0 defect A (owner point 112): Agent Zero's "More controls" menu opens the panel of any entry the mouse
 *  crosses, which closes KAME's; on a narrow strip KAME's panel is pushed up, and the way to it crosses "Context
 *  window". True when `point` lies in the triangle from `exit` (where the mouse left KAME's entry) to the near side
 *  of KAME's panel `rect` (the "aim" grace every submenu keeps): the mouse is on its way to the panel. Pure. */
export const AIM_GRACE_MS = 1000;
export function aimingAt(exit, point, rect) {
  if (!exit || !point || !rect) return false;
  const [ex, ey] = exit;
  let a;
  let b;
  if (rect.left >= ex) [a, b] = [[rect.left, rect.top], [rect.left, rect.bottom]];
  else if (rect.right <= ex) [a, b] = [[rect.right, rect.top], [rect.right, rect.bottom]];
  else if (rect.bottom <= ey) [a, b] = [[rect.left, rect.bottom], [rect.right, rect.bottom]];
  else [a, b] = [[rect.left, rect.top], [rect.right, rect.top]];
  const side = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
  const d1 = side(exit, a, point);
  const d2 = side(a, b, point);
  const d3 = side(b, exit, point);
  return !((d1 < 0 || d2 < 0 || d3 < 0) && (d1 > 0 || d2 > 0 || d3 > 0));
}

/** The same model whether the list wrote it ("google:gemini-3.7-flash") or LiteLLM named it
 *  ("google:gemini/gemini-3.7-flash"): the twin of `_kame_names_match`. */
export function namesMatch(a, b) {
  const x = String(a || "").toLowerCase();
  const y = String(b || "").toLowerCase();
  if (x === y) return true;
  if (!x.includes(":") || !y.includes(":")) return false;
  const [px, mx] = [x.slice(0, x.indexOf(":")), x.slice(x.indexOf(":") + 1)];
  const [py, my] = [y.slice(0, y.indexOf(":")), y.slice(y.indexOf(":") + 1)];
  return px === py && mx.split("/").pop() === my.split("/").pop();
}

/** 1.9.1.9: a mark of the list ("no fallback", Reserve) is the model's, however its name is written: as the engine reads it. */
export const marked = (ids, id) => Boolean(id) && (ids || []).some((one) => namesMatch(one, id));

/** 1.9.1.9 (RULES P25): the main model of the settings while the chat on screen is on another one, else "". Pure. */
const formerMain = (view) => (view?.fallback?.entries || []).find((e) => e.role === "main")?.identity || "";

/** 1.9.1.9 (RULES P25): a lane's models from number 0, each once: its own, the settings' main when the chat is on another
 *  model, then the list. The mini menu and the Overview both ask here (his Agent Zero, 2026-12-30: the menu left that main
 *  out and showed a picked model of the list twice). Pure. */
export function laneIds(view, lane = "main") {
  const lanes = view?.lanes || {};
  const own = (view?.fallback?.entries || []).find((e) => e.role === "primary")?.identity;
  const ids = [...(lane === "utility" ? [lanes.utility_model] : [own, formerMain(view)]), ...(lanes[lane] || []).map((e) => e.identity)];
  return ids.map((id) => String(id || "").toLowerCase()).filter((id, i, all) => id && all.findIndex((one) => namesMatch(one, id)) === i);
}

/** The sentence under a lane's switch: who answers when model 0 cannot; `n` models in the list. Pure. */
export function laneOrderText(view, lane, n) {
  const order = Array.from({ length: n }, (_, i) => i + 1).join(" → ");
  const former = lane === "main" ? formerMain(view) : "";
  if (!former) return `If 0 cannot answer${order ? `, ${order} answer in order` : ", it rotates its own keys (no list yet)"}.`;
  return `If 0 cannot answer, ${modelName({ identity: former })} (your main model) is asked first${order ? `, then ${order} answer in order` : ""}.`;
}

/** The pool a list entry (or an activity identity) belongs to. */
export function poolOf(view, identity) {
  return (view?.pools || []).find((pool) => namesMatch(pool.identity, identity));
}

/** The model's full name as the person wrote it, never cut. */
export function labelOf(view, identity) {
  const pool = poolOf(view, identity);
  if (pool?.label) return pool.label;
  const entry = (view?.fallback?.entries || []).find((e) => namesMatch(e.identity, identity));
  if (entry?.label) return entry.label;
  const text = String(identity || "");
  return text.includes(":") ? text.slice(text.indexOf(":") + 1) : text;
}

/** How many keys of a pool are in each state: `{ r, f, s, d, x, o }`. */
export function keyCounts(pool) {
  const out = { d: 0, f: 0, o: 0, r: 0, s: 0, x: 0 };
  for (const row of pool?.key_states || []) out[row[1]] = (out[row[1]] ?? 0) + 1;
  return out;
}

/** The models to draw, in the order of the user's list; pools KAME served that are not in the list
 *  go in `also`. Without a list: the pools seen, the freshest first. */
export function ringModels(view) {
  const entries = [];
  for (const entry of view?.fallback?.entries || []) {
    if (!entries.some((e) => namesMatch(e.identity, entry.identity))) entries.push(entry);
  }
  const pools = view?.pools || [];
  const used = new Set();
  const main = entries.map((entry, index) => {
    const pool = poolOf(view, entry.identity);
    if (pool) used.add(pool.identity);
    return { entry, identity: entry.identity, label: labelOf(view, entry.identity), pool, rank: index + 1 };
  });
  const rest = pools.filter((pool) => !used.has(pool.identity));
  if (!entries.length) {
    return {
      also: [],
      main: [...rest]
        .sort((a, b) => (a.idle_for_s ?? 1e12) - (b.idle_for_s ?? 1e12))
        .map((pool, index) => ({ entry: null, identity: pool.identity, label: pool.label, pool, rank: index + 1 })),
    };
  }
  return {
    also: rest.map((pool) => ({ entry: null, identity: pool.identity, label: pool.label, pool, rank: 0 })),
    main,
  };
}

/** 1.9.0.3 (C5). The hover of a model that is skipped for a while; `undefined` for every other state. */
export function modelStateTitle(model, nowMs) {
  const entry = model.entry;
  const busy = untilEpoch(entry?.busy_until, nowMs);
  if (!model.pool || !busy) return undefined;
  return entry?.busy_kind === "slow"
    ? "This model did not say its first word within the wait limit, so the next replies start on another model " +
        `of your list for a while. It is asked again after ${fmtLeft(busy, nowMs)}.`
    : "The provider answered 'overloaded' or timed out on several keys. Each key rests 1 s; the model is skipped for a while.";
}

/** What a model is doing, in a few words: `{ word, tone }`. */
export function modelState(model, view, nowMs) {
  const { entry, pool } = model;
  // 1.8.3.0 (D4): keys Agent Zero holds for a model that has not been called yet are known, not used
  if (!pool || !pool.keys) return { tone: "quiet", word: noKeyWord(model.identity) };
  if (pool.unused) return { tone: "quiet", word: "not used yet" };
  const busy = untilEpoch(entry?.busy_until, nowMs);
  if (busy) {
    const again = untilEpoch(entry?.probe_at, nowMs);
    return entry?.busy_kind === "slow"
      ? { tone: "warn", word: `slow to start (no first word in time) — skipped for ${fmtLeft(busy, nowMs)}` }
      : {
          tone: "warn",
          word: again
            ? `overloaded (the provider said so) — asked again in ${fmtLeft(again, nowMs)}`
            : "overloaded (the provider said so) — asked again soon",
        };
  }
  // 1.9.1.0 defect E (owner point 112): the decision core still holds it busy (its wait is over, it is not asked until
  // a probe or a leg asks it), so it is not the next reply. 1.9.1.3: it says "overloaded" in yellow, as while its wait
  // ran, in both ports alike; "busy earlier" in grey read as another state.
  if (entry?.marked) return { tone: "warn", word: "overloaded earlier — asked again before it is used" };
  const counts = keyCounts(pool);
  const ready = counts.r + counts.f;
  const total = pool.keys ?? 0;
  if (total && counts.d >= total - counts.o - counts.x && !ready && counts.d) return { tone: "bad", word: "out for today" };
  if (!ready && total) {
    const soonest = Math.min(
      ...(pool.key_states || []).filter((row) => row[2]).map((row) => untilEpoch(row[2], nowMs) ?? Infinity),
      Infinity,
    );
    return {
      tone: "bad",
      word: Number.isFinite(soonest) ? `resting — first key back in ${fmtLeft(soonest, nowMs)}` : "resting",
    };
  }
  return { tone: "good", word: "ready" };
}

function isAnswering(model, view) {
  const activity = view?.activity;
  if (!model.pool) return false;
  // 1.9.1.3: the models the reply really asks now (its lead, a leg, a probe; the winner once one won). Before, the
  // model the reply started on was lit even while it was held busy and another model answered in its place.
  if (Array.isArray(activity?.asking)) {
    return activity.asking.some((id) => namesMatch(model.pool.identity, id));
  }
  const id = activity?.identity;
  return Boolean(id) && namesMatch(model.pool.identity, id);
}

/** 1.9.0.9 (decisions/0009, owner point 84): seconds a ring stays marked "answered just now" after its reply. */
export const ANSWERED_FOR_S = 20;

/** Whether this model's reply is the newest and ended under ANSWERED_FOR_S ago (and no call runs now). A reply row
 *  names its model by label (`_kame_model_label`), so the label or the identity's model part is matched. Pure. */
export function justAnswered(model, view, nowMs) {
  if (view?.activity?.kind === "calling") return false;
  const last = (view?.replies || [])[0];
  if (!last || typeof last.at !== "number" || nowMs / 1000 - last.at > ANSWERED_FOR_S) return false;
  const name = String(last.model || "").toLowerCase();
  const id = String(model?.identity || model?.pool?.identity || "").toLowerCase();
  return !!name && (name === String(model?.label || "").toLowerCase() || id.endsWith(`:${name}`) || id === name);
}

/** The sentence a screen reader gets for a ring (the SVG itself is hidden from it). */
export function ringAria(model, view, nowMs) {
  const counts = keyCounts(model.pool);
  const state = modelState(model, view, nowMs);
  const parts = [
    `${model.label}${model.rank === 1 ? ", your model (0)" : model.rank ? `, number ${model.rank - 1} in your fallback list` : ""}`,
    model.pool && model.pool.keys ? `${counts.r + counts.f} of ${model.pool.keys} keys ready` : "no key used yet",
    counts.s ? `${counts.s} resting` : "",
    counts.d ? `${counts.d} out for today` : "",
    counts.x + counts.o ? `${counts.x + counts.o} to replace` : "",
    state.word,
    isAnswering(model, view) ? "Answering now" : "",
  ];
  return parts.filter(Boolean).join(", ");
}

// -- the rings ---------------------------------------------------------------------------------

/** The arcs of one ring: one per key (in the stable order the backend gives), or - past 40 keys,
 *  where a ring of slivers is noise - one proportional arc per state. Degrees from 12 o'clock.
 *  `whole` (1.9.1.6): the limit is the key's, shared by its models, so no slices. */
export function ringSegments(keyStates, whole = false) {
  const states = Array.isArray(keyStates) ? keyStates : [];
  const total = states.length;
  if (!total) return [];
  if (total > 40 || whole) {
    const counts = {};
    for (const row of states) counts[row[1]] = (counts[row[1]] ?? 0) + 1;
    let at = 0;
    return KEY_ORDER.filter((code) => counts[code]).map((code) => {
      const span = (counts[code] / total) * 360;
      const out = { code, count: counts[code], end: at + span - 1, start: at + 1 };
      at += span;
      return out;
    });
  }
  const slot = 360 / total;
  const gap = total === 1 ? 0 : Math.min(2, slot / 3);
  return states.map((row, index) => ({
    code: row[1],
    count: 1,
    end: (index + 1) * slot - gap / 2,
    fingerprint: row[0],
    start: index * slot + gap / 2,
    until: row[2],
  }));
}

/** SVG path of an arc on the ring (radius `r`, centre 50,50). */
export function arcPath(r, from, to) {
  const point = (angle) => {
    const a = (angle * Math.PI) / 180;
    return [50 + r * Math.sin(a), 50 - r * Math.cos(a)].map((n) => n.toFixed(2)).join(" ");
  };
  return `M ${point(from)} A ${r} ${r} 0 ${to - from > 180 ? 1 : 0} 1 ${point(to)}`;
}

const attr = (name, value) => (value === null || value === undefined ? "" : ` ${name}="${value}"`);

/** One model as a ring, as SVG text: a segment per key, the halo (solid answering, dashed busy,
 *  dotted slow), the number of ready keys in the middle. `small` is the model outside the list.
 *  1.9.1.6: ready keys in the provider's colour, one piece when the limit is shared, and a thin outer line (`lit`)
 *  while a model of the same shared limit is under the pointer. */
export function ringSvg(model, view, nowMs, lit = false) {
  const pool = model.pool && model.pool.keys ? model.pool : null;
  const counts = keyCounts(pool);
  const whole = Boolean(pool?.limit_group);
  const own = screenLooks(view)[providerIdOf(model.identity)]?.colour ?? RING_COLOUR.ready;
  const segments = ringSegments(pool?.key_states || [], whole);
  const entry = model.entry;
  const busy = untilEpoch(entry?.busy_until, nowMs);
  const answering = isAnswering(model, view);
  const parts = [];
  if (!pool) parts.push(`<circle cx="50" cy="50" r="40" fill="none" stroke="${own}" stroke-width="3"/>`);
  if (lit) parts.push(`<circle cx="50" cy="50" r="49" fill="none" stroke="${own}" stroke-width="1.6"/>`);
  if (answering) {
    // 1.9.0.9 (owner point 84): calling now = a thick halo that pulses, plain at a glance
    parts.push(
      `<circle cx="50" cy="50" r="47" fill="none" stroke="${busy ? RING_COLOUR.rest : own}" stroke-width="3">` +
        `<animate attributeName="stroke-opacity" values="1;0.25;1" dur="1.2s" repeatCount="indefinite"/></circle>`,
    );
  } else if (justAnswered(model, view, nowMs)) {
    // ... and answered just now = the same halo, still, with a soft glow behind it
    parts.push(`<circle cx="50" cy="50" r="47" fill="none" stroke="${own}" stroke-width="6" stroke-opacity="0.25"/>`);
    parts.push(`<circle cx="50" cy="50" r="47" fill="none" stroke="${own}" stroke-width="2.4"/>`);
  } else if (busy) {
    parts.push(
      `<circle cx="50" cy="50" r="47" fill="none" stroke="${RING_COLOUR.rest}" stroke-width="1.4"` +
        `${attr("stroke-dasharray", entry?.busy_kind === "slow" ? "1 3" : "5 3")}/>`,
    );
  }
  const marks = [];
  segments.forEach((segment) => {
    const style = KEY_STATE[segment.code] || KEY_STATE.r;
    const colour = style.colour === RING_COLOUR.ready ? own : style.colour;
    if (segments.length === 1 && (segment.count === 1 || whole)) {
      parts.push(
        `<circle cx="50" cy="50" r="40" fill="none" stroke="${colour}" stroke-width="${style.width}"` +
          `${attr("stroke-dasharray", style.dash)}/>`,
      );
    } else {
      parts.push(
        `<path d="${arcPath(40, segment.start, segment.end)}" fill="none" stroke="${colour}" ` +
          `stroke-width="${style.width}"${attr("stroke-dasharray", style.dash)}/>`,
      );
    }
    if (segment.code === "f" || segment.code === "x" || segment.code === "o") {
      const a = (((segment.start + segment.end) / 2) * Math.PI) / 180;
      const x = (50 + 47 * Math.sin(a)).toFixed(2);
      marks.push(
        segment.code === "f"
          ? `<circle cx="${x}" cy="${(50 - 47 * Math.cos(a)).toFixed(2)}" r="2.2" fill="${own}"/>`
          : `<text x="${x}" y="${(53 - 47 * Math.cos(a)).toFixed(2)}" font-size="9" text-anchor="middle" fill="${RING_COLOUR.bad}">×</text>`,
      );
    }
  });
  parts.push(...marks);
  parts.push(
    `<text x="50" y="56" font-size="24" font-weight="600" text-anchor="middle" fill="currentColor">${pool ? counts.r + counts.f : "–"}</text>`,
  );
  if (pool) {
    parts.push(`<text x="50" y="69" font-size="9" opacity="0.6" text-anchor="middle" fill="currentColor">/${pool.keys}</text>`);
  }
  return `<svg viewBox="0 0 100 100" aria-hidden="true" class="kame-ring-svg${pool ? "" : " kame-ring-hollow"}">${parts.join("")}</svg>`;
}

/** The key shapes, drawn small, so the colours are never the only code. */
export function legendItems(ready) {
  return [
    { code: "r", text: "ready" },
    { code: "s", text: "resting (thin)" },
    { code: "d", text: "out for today (dotted)" },
    { code: "x", text: "refused / replace (×)" },
  ].map((item) => ({
    ...item,
    svg:
      `<svg viewBox="0 0 20 8" aria-hidden="true" class="kame-legend-svg"><line x1="1" x2="19" y1="4" y2="4" ` +
      `stroke="${item.code === "r" && ready ? ready : KEY_STATE[item.code].colour}" stroke-width="${Math.min(7, KEY_STATE[item.code].width * 0.7)}"` +
      `${attr("stroke-dasharray", KEY_STATE[item.code].dash ? "1.2 2.2" : null)}/></svg>`,
  }));
}

// -- one count, over physical keys ------------------------------------------------------------

/** `1 of 3 keys ready`: the one count every surface says. */
export function totalsPhrase(totals) {
  if (totals && typeof totals.phrase === "string" && totals.phrase) return totals.phrase;
  return `${Number(totals?.ready) || 0} of ${Number(totals?.keys) || 0} keys ready`;
}

/** The model the next reply goes to: the first of the list whose keys are ready or not used yet. 1.9.0.8 (issue #1):
 *  the chat's own model (role `primary`) before KAME has seen its key - a local model whose key is learned on its
 *  first call - is that model too, since every reply starts on it; before, the next row with a pool was named
 *  ("next reply: gemini-3.1-flash-lite" while the chat ran its local qwen). A list model without a pool still never
 *  is. `undefined` when nothing is ready. Pure. */
export function nextReplyModel(models, view, nowMs) {
  // 1.9.1.0 defect E: the backend's `next_model` is the decision core's own rank; it wins when it names a list model
  const named = view?.next_model;
  if (named) {
    const hit = models.find((model) => namesMatch(model.pool?.identity || model.entry?.identity || "", named));
    if (hit) return hit;
  }
  const lead = models.find((model) => (model.pool ? canStart(model, view, nowMs) : model.entry?.role === "primary"));
  const reserved = (model) => marked(view?.lanes?.reserve, model.pool?.identity || model.entry?.identity);
  if (!lead || lead === models[0] || !reserved(lead)) return lead;
  // 1.9.1.9, as the core's `next_lead`: a model in reserve comes after one whose old overload is over
  const over = (model) => model.pool && model.entry?.marked && !untilEpoch(model.entry.busy_until, nowMs);
  return models.find((model) => over(model) && !reserved(model) && keyCounts(model.pool).r + keyCounts(model.pool).f > 0) ?? lead;
}

/** Whether a reply may start on this model: a ready key, or keys not called yet. 1.9.1.6: not while the core holds it
 *  busy (its ledger is on disk: after a restart in a storm a model is busy with none of its keys called). Pure. */
function canStart(model, view, nowMs) {
  return model.pool.unused ? !model.entry?.marked : modelState(model, view, nowMs).tone === "good";
}

/** 1.8.4.0 (U1). The ONE fraction the header, the chip and the first sentence all say: the keys of the
 *  model the next reply goes to. With no such model (nothing ready), the physical keys over all models,
 *  each key counted once. `{model, ready, total, phrase}`. Pure. */
export function oneCount(view, nowMs) {
  const models = ringModels(view).main;
  const usable = nextReplyModel(models, view, nowMs);
  let ready;
  let total;
  if (usable?.pool) {
    const counts = keyCounts(usable.pool);
    ready = counts.r + counts.f;
    total = Number(usable.pool.keys) || 0;
  } else if (usable) {
    // 1.9.0.9 (issue #1): a model not called yet - its keys are learned on its first call; the totals of every
    // provider ("2 of 2" = one Gemini key + one local key) are not its count
    return { model: modelName(usable), ready: 0, total: 0, unknown: true,
             phrase: `keys of ${modelName(usable)} not known until its first call` };
  } else {
    ready = Number(view?.totals?.ready) || 0;
    total = Number(view?.totals?.keys) || 0;
  }
  return { model: usable ? modelName(usable) : null, ready, total, phrase: `${ready} of ${total} keys ready` };
}

/** 1.8.4.0 (U2). What "What KAME did" says when there is no move to list. The state decides, so the line
 *  is never a claim the screen contradicts. Pure. */
export function movesEmptyLine(view) {
  const totals = view?.totals || {};
  const replied = (view?.replies || []).length > 0 || Number(view?.lifetime?.replies || 0) > 0;
  if (!replied) return "No replies yet.";
  if (Number(totals.keys) > 0 && !Number(totals.ready)) return "Waiting for your keys. Nothing went wrong on your side.";
  return "Nothing to report: every reply went straight out.";
}

/** 1.8.4.0 (U6). The lifetime line under "What KAME did", or null before the first reply. `star` is true from
 *  10 saved replies on: the line then ends with a plain link, in that panel only. */
export function lifetimeLine(lifetime, locale) {
  const replies = Number(lifetime?.replies || 0);
  if (!(replies >= 1)) return null;
  const saved = Number(lifetime?.saved || 0);
  const since =
    typeof lifetime?.since === "number" && lifetime.since > 0
      ? new Date(lifetime.since * 1000).toLocaleDateString(locale, { day: "numeric", month: "short" })
      : "";
  return {
    star: saved >= 10,
    starText: "A star helps others find it.",
    text:
      `${since ? `Since ${since}: ` : ""}${replies.toLocaleString(locale)} ${replies === 1 ? "reply" : "replies"}, ` +
      `${saved.toLocaleString(locale)} saved from a provider error.`,
  };
}

/** 1.8.4.0 (E6). The ring detail's one line about volume. Display only: no percentage and no "left" number,
 *  because the moment the provider's day resets is not known. Empty for a report that does not carry it. */
export function sentLine(pool) {
  if (typeof pool?.sent_24h !== "number") return "";
  const limit = Number(pool.daily_limit);
  return (
    `Sent in the last 24 hours: ${pool.sent_24h.toLocaleString()}.` +
    (limit > 0 ? ` The provider's own limit: ${limit.toLocaleString()} a day per ${pool.daily_scope === "key" ? "key" : "project"}.` : "")
  );
}

/** The physical keys behind `key_groups`: a key shared by several models is ONE entry. A key is
 *  ready when it is ready for any model (the rule `totals` counts by). `[{provider, fingerprint,
 *  api_base, code, until}]`, in the order of the groups. */
export function physicalKeys(view) {
  const slots = new Map();
  for (const group of view?.key_groups || []) {
    const slot = `${group.provider}\u0000${group.fingerprint}\u0000${group.api_base || ""}`;
    const row = slots.get(slot) || {
      provider: group.provider, fingerprint: group.fingerprint, api_base: group.api_base || "", codes: [], until: null,
    };
    row.codes.push(group.code);
    if (typeof group.until_epoch === "number" && (row.until === null || group.until_epoch < row.until)) {
      row.until = group.until_epoch;
    }
    slots.set(slot, row);
  }
  return [...slots.values()].map((row) => {
    const ready = row.codes.includes("r") || row.codes.includes("f");
    const code = ready ? "r" : KEY_ORDER.find((c) => row.codes.includes(c)) || "s";
    return { provider: row.provider, fingerprint: row.fingerprint, api_base: row.api_base, code, until: ready ? null : row.until };
  });
}

/** Keys grouped for the lists: by provider, then by key, with the full names of the models that use
 *  each key (wrapping, never cut). A key whose models all share a state is ONE row. */
export function keyRows(view, nowMs) {
  const byProvider = new Map();
  for (const group of view?.key_groups || []) {
    const style = KEY_STATE[group.code] || KEY_STATE.r;
    const left = untilEpoch(group.until_epoch, nowMs);
    const why = group.kind && group.code !== "r" ? KIND_SHORT[group.kind] || group.kind : "";
    const words = [why || style.label];
    // a refused credential does not come back by waiting: no countdown for it
    if (left && group.code !== "o" && group.code !== "x") words.push(backIn(left, nowMs));
    const rows = byProvider.get(group.provider) || [];
    rows.push({
      fingerprint: String(group.fingerprint).replace(/^key:/, ""),
      api_base: group.api_base || "",
      code: group.code,
      glyph: style.glyph,
      colour: style.colour,
      words: words.join(" · "),
      models: [...(group.models || [])],
      modelsLine: `${(group.models || []).length} model${(group.models || []).length === 1 ? "" : "s"}: ${(group.models || []).join(", ")}`,
      shared: (group.models || []).length > 1,
    });
    byProvider.set(group.provider, rows);
  }
  // a key that is in two states on two models is two rows but one key
  return [...byProvider.entries()].map(([provider, rows]) => ({
    provider,
    rows,
    keyCount: new Set(rows.map((r) => r.fingerprint)).size,
  }));
}

// -- the three sentences -----------------------------------------------------------------------

/** A reading older than this is called old (the header says so, the second sentence says so). */
export const STALE_READING_S = 30;

/** Hermes' duration: `45s`, `1m 15s`, `2h 05m`. */
export function durationWords(seconds) {
  const total = Math.max(0, Math.round(Number(seconds) || 0));
  if (total < 60) return `${total}s`;
  const minutes = Math.floor(total / 60);
  if (minutes < 60) return `${minutes}m ${String(total % 60).padStart(2, "0")}s`;
  return `${Math.floor(minutes / 60)}h ${String(minutes % 60).padStart(2, "0")}m`;
}

/** The three lines at the top of the Overview: what is happening, anything wrong, what is next.
 *  `view` is `status_view()` (the page adds `active` and `build` from the status report).
 *  `ageS` is how long ago the page last read the status (Hermes: the age of the snapshot): an old reading
 *  says so in the second sentence instead of describing a state that may be gone.
 *  `icon` is a character, never colour alone. */
export function nowSentences(view, nowMs, ageS = 0) {
  const nowSec = nowMs / 1000;
  const activity = view?.activity;
  const entries = view?.fallback?.entries || [];
  const models = ringModels(view).main;
  const usable = nextReplyModel(models, view, nowMs);
  const first = models[0];
  const one = oneCount(view, nowMs);

  // -- line 1: what is happening
  let icon = "●";
  const untouched = models.every((model) => !model.pool || !model.pool.keys || model.pool.unused);
  let line1 = usable
    ? usable.pool
      ? `Ready — your next reply goes to ${modelName(usable)} (${one.phrase}).`
      : `Ready — your next reply goes to ${modelName(usable)}.`      // 1.9.0.8: its keys are not known yet
    : untouched
      ? `Ready — nothing has been asked yet.${first ? ` Your first reply goes to ${modelName(first)}.` : ""}`
      : "Nothing is ready right now — see the models below.";
  const lastReply = (view?.replies || [])[0];
  const started = typeof activity?.started_at === "number" ? Math.max(0, nowSec - activity.started_at) : null;

  if (activity?.kind === "calling" && Array.isArray(activity.racing) && activity.racing.length) {
    icon = "◐";
    const joined = activity.racing;
    const last = joined[joined.length - 1];
    const earlier = joined.slice(0, -1);
    line1 =
      (earlier.length
        ? `${activity.model} and ${earlier.join(" and ")} are slow to start — ${last} joined`
        : `${activity.model} is late — ${last} races it`) + (started !== null ? ` — ${started.toFixed(1)} s` : "");
  } else if (activity?.kind === "calling" && typeof activity.probe === "string" && activity.probe) {
    icon = "◐";
    line1 = `Answering with ${activity.model} — asking ${activity.probe} again beside it` + (started !== null ? ` — ${started.toFixed(1)} s` : "");
  } else if (activity?.kind === "calling") {
    icon = "◐";
    line1 =
      `Answering with ${activity.model}` +
      (activity.key ? ` — key ${String(activity.key).replace(/^key:/, "")}` : "") +
      (started !== null ? ` — ${started.toFixed(1)} s` : "") +
      (activity.attempt > 1 ? ` (try ${activity.attempt})` : "");
  } else if (activity?.kind === "waiting") {
    icon = "⏸";
    const eta = typeof activity.eta_s === "number" ? untilEpoch((view.generated_at || nowSec) + activity.eta_s, nowMs) : null;
    line1 = `Every key is resting — back in ${eta === null ? "a moment" : fmtLeft(eta, nowMs)}. Nothing is spent while waiting. Esc stops.`;
  } else if (lastReply && lastReply.for && nowSec - lastReply.at < 120) {
    icon = "→";
    line1 = `${lastReply.name ?? lastReply.model} answered for ${lastReply.for_name ?? lastReply.for} — ${(lastReply.total_s ?? 0).toFixed(1)} s.`;
  }

  // -- line 2: the worst thing wrong, only one
  const sums = (view?.pools || []).reduce(
    (sum, pool) => {
      const c = keyCounts(pool);
      sum.replace += c.x + c.o;
      if (c.d) sum.today.push(`${c.d} of ${pool.keys} keys of ${modelName(pool)}`);
      return sum;
    },
    { replace: 0, today: [] },
  );
  // 1.9.1.9: only of a model the next reply passes over; one further down the list has it on its own row
  const passed = models.includes(usable) ? models.slice(0, models.indexOf(usable)) : models;
  const busyModel = passed.find((model) => {
    const word = modelState(model, view, nowMs).word;
    // 1.9.1.3: "overloaded earlier" (the wait is over) is the row's word, not a line of its own: it may stay for days
    return (word.startsWith("overloaded") && !word.startsWith("overloaded earlier")) || word.startsWith("slow");
  });
  const paused = Object.entries(view?.speed?.paused_until || {}).find(([, until]) => until > nowSec);
  let line2 = "Nothing wrong.";
  let tone = "good";
  if (view?.build?.complete === false) {
    line2 = "This install is incomplete — API Rotation is not rotating.";
    tone = "bad";
  } else if (ageS > STALE_READING_S) {
    line2 = `This reading is ${durationWords(ageS)} old — Agent Zero may be restarting.`;
    tone = "warn";
  } else if (view?.active === false) {
    line2 = "API Rotation is loaded but not rotating — see the note below.";
    tone = "warn";
  } else if (models.length && !usable && !untouched) {
    const everyoneBusy = models.every((model) => model.pool && (untilEpoch(model.entry?.busy_until, nowMs) || model.entry?.marked));
    line2 = everyoneBusy
      ? "Every model is busy — API Rotation keeps asking, your best first, until one answers."
      : "No model can answer right now — API Rotation waits for the first key to come back.";
    tone = "bad";
  } else if (sums.replace > 0) {
    line2 = `${count(sums.replace, "key", "keys")} to replace — the provider refused ${sums.replace === 1 ? "it" : "them"} as credentials.`;
    tone = "bad";
  } else if (busyModel) {
    line2 = `${modelName(busyModel)} is ${modelState(busyModel, view, nowMs).word.split(" —")[0]} — your next model answers meanwhile.`;
    tone = "warn";
  } else if (sums.today.length) {
    // 1.9.1.6: a quota is a key's on one model; the old line added them up ("13 keys are out" of 14 with 9 ready)
    const who = sums.today.length === 1 ? `${sums.today[0]} are` : `Some keys of ${sums.today.length} models are`;
    line2 = `${who} out of quota for today — the others carry on.`;
    tone = "warn";
  } else if (paused) {
    line2 = `Backup requests are paused on ${labelOf(view, paused[0])} for ${fmtLeft(paused[1] - nowSec, nowMs)} — a key hit a rate limit.`;
    tone = "warn";
  }

  // -- line 3: what happens next, unless line 1 has just named that model (owner point 280: nothing said twice)
  const named = usable && line1.split(" ").some((word) => word.replace(/\.$/, "") === modelName(usable));
  let line3 = usable && !named ? `Next reply: ${modelName(usable)}.` : "";
  if (view?.fallback && view.fallback.state !== "on" && view.fallback.why) {
    line3 = view.fallback.why;
  } else if (first && entries.length > 1 && modelState(first, view, nowMs).tone === "warn") {
    const again = untilEpoch(first.entry?.probe_at, nowMs);
    const next = models.find((model) => model !== first && model.pool && canStart(model, view, nowMs));
    line3 =
      `If ${modelName(first)} stays busy, the next reply starts on ${next ? modelName(next) : "the next model"}` +
      (again ? `; ${modelName(first)} is asked again in ${fmtLeft(again, nowMs)}.` : ".");
  }
  const note = typeof view?.fallback?.warning === "string" ? view.fallback.warning : "";
  return { icon, line1, line2, line3, note, tone };
}

// -- what KAME did -----------------------------------------------------------------------------

/** One move as a sentence: who, what, why, and how often when it repeated. */
export function moveSentence(move) {
  const who = move.key || move.identity || "";
  const word = KIND_WORDS[move.kind] || move.kind;
  const reason = REASON_WORDS[move.reason] || move.reason || "";
  const parts = [who, word.toLowerCase() === who.toLowerCase() ? "" : word.toLowerCase(), reason].filter(Boolean);
  const text = parts.join(" · ");
  return move.repeat ? `${text} — ${move.repeat}` : text;
}

/** Repeated decisions as one row each: the backend's `moves` (consecutive events with the same kind,
 *  key and reason), newest first, without the settings you changed yourself. An older engine without
 *  `moves` gets the same grouping done here from `events`. */
export function groupMoves(view, limit = 6) {
  let moves = Array.isArray(view?.moves) ? view.moves : null;
  if (!moves) {
    moves = [];
    for (const ev of view?.events || []) {
      const who = ev.key || ev.identity || "";
      const last = moves[moves.length - 1];
      if (last && last.kind === ev.kind && (last.key || last.identity) === who && last.reason === (ev.reason || "")) {
        last.count += 1;
        last.first_at = ev.at;
        continue;
      }
      moves.push({ kind: ev.kind, key: ev.key || "", identity: ev.identity || "", reason: ev.reason || "", count: 1, first_at: ev.at, last_at: ev.at });
    }
    for (const row of moves) {
      if (row.count > 1 && row.last_at > row.first_at) {
        const every = (row.last_at - row.first_at) / (row.count - 1);
        row.repeat = `${row.count} times, every ${every >= 3300 ? "hour" : fmtLeft(every)}`;
      } else if (row.count > 1) {
        row.repeat = `${row.count} times`;
      }
    }
  }
  return moves
    .filter((move) => move.kind !== "setting")
    .slice(0, limit)
    .map((move) => ({
      icon: MOVE_ICON[move.kind] || "·",
      text: moveSentence(move),
      repeat: move.repeat || "",
      count: move.count || 1,
      last_at: move.last_at,
      kind: move.kind,
      // 1.9.0.7 (A6): a key that stays the same while the row is the same (its count and time may change)
      id: `${move.kind}|${move.key || move.identity || ""}|${move.reason || ""}|${move.first_at || ""}`,
    }));
}

// -- speed and quota ---------------------------------------------------------------------------

/** What the speed mode has really cost. `{text, over}` or null.
 *
 * 1.9.0.7 (Hermes `speedCostParts`): Speed holds no budget any more (nothing reads `hedge_budget_pct`; the decision
 * core keeps the requests it sends for a late reply within a tenth of a model's own, and a reply may need more beside
 * them), so the line says what was really spent and how many of those requests went to other models of the list;
 * "Speed allows about +10%" promised a cap nothing enforces. Saver sends none. */
export function speedCostLine(speed) {
  if (!speed || speed.mode === "off" || !speed.hour) return null;
  const hour = speed.hour;
  const sinceStart = speed.since_start;
  const race = Number(hour.race ?? 0);
  const rescue = Number(hour.rescue ?? 0);
  const parts = [
    hour.replies
      ? `Extra requests this hour: +${hour.extra_pct ?? 0}% (${hour.replies} replies).`
      : "No replies this hour yet.",
    race > 0 ? `${race} of them asked ${race === 1 ? "another model" : "other models"} of your list.` : "",
    // 1.8.4.3: a re-ask of a reply that stopped mid-thought is told, and how many paid off
    rescue > 0 ? `${rescue} re-asked ${rescue === 1 ? "a reply that stopped" : "replies that stopped"} mid-thought.` : "",
    rescue > 0 && Number(hour.rescue_won ?? 0) > 0 ? `${hour.rescue_won} of the re-asks answered first.` : "",
    sinceStart?.replies && sinceStart.extra_pct !== null && sinceStart.extra_pct !== undefined
      ? `Since Agent Zero started: +${sinceStart.extra_pct}% extra requests.`
      : "",
  ];
  return { text: parts.filter(Boolean).join(" "), over: false };
}

/** Requests per model, conversation versus background jobs (titles, summaries...), from `quota_use`. */
export function quotaShare(view) {
  const use = view?.quota_use && typeof view.quota_use === "object" ? view.quota_use : {};
  const models = new Map();
  for (const [identity, row] of Object.entries(use.models || {})) {
    models.set(identity, { main: Number(row?.main) || 0, side: Number(row?.side) || 0, tasks: { ...(row?.tasks || {}) } });
  }
  const forEntry = (identity) => {
    const sum = { main: 0, side: 0, tasks: {} };
    for (const [name, row] of models) {
      if (namesMatch(name, identity)) {
        sum.main += row.main;
        sum.side += row.side;
        for (const [task, n] of Object.entries(row.tasks)) sum.tasks[task] = (sum.tasks[task] ?? 0) + n;
      }
    }
    const total = sum.main + sum.side;
    return { ...sum, pct: total ? Math.round((100 * sum.side) / total) : 0, total };
  };
  return {
    forEntry,
    models,
    since: Number(use.since) || 0,
    stopped: { ...(use.stopped || {}) },
    suggestion: typeof use.suggestion === "string" && use.suggestion ? use.suggestion : null,
  };
}

/** A model's side-job line under its ring: only when background jobs are a real share (10%+). */
export function sideJobsLine(share, identity) {
  const row = share.forEntry(identity);
  return row.side >= 10 && row.pct >= 10 ? `side jobs: ${row.pct}% of requests since ${clockOf(share.since)}` : null;
}

/** The lines of "Background jobs and your quota"; `[]` when there is nothing to say. */
export function backgroundUseLines(view) {
  const share = quotaShare(view);
  const clock = clockOf(share.since);
  const rows = [...share.models.entries()]
    .map(([identity, row]) => ({ identity, ...row, total: row.main + row.side }))
    .filter((row) => row.side > 0)
    .sort((a, b) => b.side - a.side);
  const tasks = (row) =>
    Object.entries(row.tasks)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 3)
      .map(([task, n]) => `${task} ${n}`)
      .join(", ");
  const lines = rows.map(
    (row) =>
      `${labelOf(view, row.identity)}: ${row.total} requests since ${clock}; ${row.side} (${Math.round((100 * row.side) / row.total)}%) were background jobs - ${tasks(row)}`,
  );
  const stopped = Object.entries(share.stopped).filter(([, n]) => n > 0);
  if (stopped.length) lines.push(`Stopped early to save your keys: ${stopped.map(([task, n]) => `${task} ${n}`).join(", ")}`);
  if (share.suggestion) lines.push(share.suggestion);
  return lines;
}

// -- the chip ----------------------------------------------------------------------------------

/** The little ring in the chip: one segment per PHYSICAL key (not per model), `ready/keys` inside. */
export function chipRingSvg(view) {
  const keys = physicalKeys(view);
  const segments = ringSegments(keys.map((k) => [k.fingerprint, k.code, k.until]));
  const parts = [];
  if (!keys.length) {
    parts.push(`<circle cx="50" cy="50" r="40" fill="none" stroke="${RING_COLOUR.day}" stroke-width="9" opacity="0.5"/>`);
  } else if (segments.length === 1 && segments[0].count === 1) {
    const style = KEY_STATE[segments[0].code] || KEY_STATE.r;
    parts.push(`<circle cx="50" cy="50" r="40" fill="none" stroke="${style.colour}" stroke-width="12"${attr("stroke-dasharray", style.dash)}/>`);
  } else {
    for (const segment of segments) {
      const style = KEY_STATE[segment.code] || KEY_STATE.r;
      parts.push(
        `<path d="${arcPath(40, segment.start, segment.end)}" fill="none" stroke="${style.colour}" stroke-width="${Math.max(7, style.width + 3)}"${attr("stroke-dasharray", style.dash)}/>`,
      );
    }
  }
  return `<svg viewBox="0 0 100 100" aria-hidden="true">${parts.join("")}</svg>`;
}

/** Everything the chip and its popover show, from the status report (`data.view` plus `active`). */
export function chipSummary(data, nowMs) {
  const view = data && typeof data === "object" && data.view ? { ...data.view, active: data.active, build: data.build } : null;
  if (!view || !data.available) {
    return { tone: "idle", label: "–", tip: "API Rotation has nothing to show yet.", ring: chipRingSvg(null), aria: "KAME API Rotation: no reading yet",
             said: null, headline: "Waiting for the first call", counts: "", providers: [], moves: [], version: "" };
  }
  const said = nowSentences(view, nowMs);
  const totals = view.totals || {};
  const one = oneCount(view, nowMs);
  const keys = one.total;
  const ready = one.ready;
  let soonest = null;
  for (const group of view.key_groups || []) {
    const left = untilEpoch(group.until_epoch, nowMs);
    if (left && group.code !== "o" && group.code !== "x" && (soonest === null || left < soonest)) soonest = left;
  }
  let tone = said.tone === "good" ? "ok" : said.tone;
  let headline = said.line1;
  if (!data.active) {
    tone = "idle";
    headline = data.layer === 3 ? "Not attached — Agent Zero is running natively" : "Waiting for the first call";
  } else if (!keys && !one.unknown) {      // 1.9.0.9: a model not asked yet keeps the sentence about it
    tone = "idle";
    headline = "No key seen yet — API Rotation learns them on the first call";
  } else if (ready === 0) {
    tone = "bad";
  }
  const counts = keys
    ? `${one.phrase}${ready < keys && soonest ? ` · next key ${backIn(soonest, nowMs)}` : ""}`
    : "";
  return {
    tone,
    label: keys ? `${ready}/${keys}` : "–",
    tip: said.line1,
    ring: chipRingSvg(view),
    aria: (keys || one.unknown) ? `KAME API Rotation: ${one.phrase}` : "KAME API Rotation: no key seen yet",
    said,
    headline,
    counts,
    providers: keyRows(view, nowMs),
    moves: groupMoves(view, 6),
    version: String(data.version || ""),
    retired: Number(totals.retired) || 0,
  };
}

// -- the live line and the chip popover (1.8.3.1, D2 / D3) ---------------------------------------
//
// The words below are the shared table `tests/fixtures/live_words_1831.json`, byte-identical in the Hermes
// port: the node check runs every row through these functions.

/** The one live sentence for an activity (the twin of `_kame_live_line` in the engine). Seven states, icons
 *  included: calling, retrying, racing, standin, waiting, stitching, recovered. `phase` (`racing` /
 *  `standin`) rides beside `kind: "calling"`. `etaSeconds` is the time left as the page counts it (null =
 *  no estimate). `""` when there is nothing to say. */
/** 1.9.0.6 (A6b): one line per model of the fallback list that answered 404 "not found" in the last 6 h. */
export function missingModelLines(view) {
  const out = [];
  for (const entry of view?.fallback?.entries || []) {
    if (!entry || entry.missing_until == null) continue;
    const name = entry.missing_name || entry.label || entry.identity;
    const provider = entry.missing_provider || String(entry.identity || "").split(":")[0];
    out.push(`Model '${name}' was not found by ${provider} - check the name in your fallback list`
      + (entry.missing_hint ? ` (did you mean '${entry.missing_hint}'?)` : ""));
  }
  return out;
}

export function liveLineText(activity, etaSeconds, elapsedSeconds = null) {
  if (!activity || typeof activity !== "object") return "";
  const kind = String(activity.phase || activity.kind || "");
  if (kind === "ended") {
    // 1.9.0.6 (0019 A5): a reply that ended without an answer, said for ten seconds
    const why = String(activity.reason ?? "").trim();
    return why ? `✕ no answer - ${why}` : "✕ no answer";
  }
  const words = liveWords(activity, kind, etaSeconds);
  // 1.9.0.6 (0019 A5, parity with Hermes 0037 C21): every in-flight state ends with the reply's running time
  const elapsed = elapsedSeconds ?? activity.elapsed_s ?? null;
  return words && elapsed != null ? `${words} · ${durationWords(elapsed)}` : words;
}

/** The reply's running time as the page counts it: from `started_at` (epoch seconds), else `elapsed_s`. */
export function elapsedOf(activity, nowMs) {
  if (!activity || typeof activity !== "object") return null;
  if (activity.started_at != null) return Math.max(0, nowMs / 1000 - Number(activity.started_at));
  return activity.elapsed_s ?? null;
}

function liveWords(activity, kind, etaSeconds) {
  const model = activity.name ?? activity.model ?? "";
  const ready = activity.ready ?? activity.healthy;
  const keys = activity.keys;
  const counted = `${ready ?? "?"} of ${keys ?? "?"} keys ready`;
  if (kind === "calling") {
    const resting = (activity.attempt ?? 1) > 1 || (ready != null && keys != null && Number(ready) < Number(keys));
    return resting ? `↻ ${model}: trying another key · ${counted}` : `⏳ Asking ${model} · ${counted}`;
  }
  if (kind === "racing") return `⚡ ${model} is slow to start - a backup key is asking too`;
  if (kind === "standin") return `↪ ${model} can't answer now - ${activity.other ?? ""} is answering instead`;
  if (kind === "waiting") {
    return etaSeconds == null
      ? `⏳ Every key of ${model} is resting - waiting for one to come back`
      : `⏳ Every key of ${model} is resting · next key in ${durationWords(etaSeconds)}`;
  }
  if (kind === "stitching") {
    const done = activity.n ?? activity.resume;
    const limit = activity.max ?? activity.budget;
    return `↻ The answer was cut off - continuing it on another key${done != null && limit != null ? ` (${done} of ${limit})` : ""}`;
  }
  if (kind === "recovered") return `↻ ${model} is back after ${durationWords(activity.duration_s ?? activity.waited_s ?? 0)}`;
  return "";
}

/** "2nd", "3rd", "11th", "22nd". */
export function ordinal(n) {
  const tens = n % 100;
  const unit = n % 10;
  const suffix = tens >= 11 && tens <= 13 ? "th" : unit === 1 ? "st" : unit === 2 ? "nd" : unit === 3 ? "rd" : "th";
  return `${n}${suffix}`;
}

/** One sentence for a reply (`reply` is the generic shape: `kind`, `model`, `other`, `seconds`, `key_index`,
 *  `waited_s`, `why`, `reason`). `""` for nothing or an unknown kind. */
export function replyLineText(reply) {
  if (!reply || typeof reply !== "object") return "";
  const model = reply.model ?? "";
  const seconds = reply.seconds == null ? null : Number(reply.seconds);
  const took = seconds === null ? "" : ` in ${seconds.toFixed(1)}s`;
  const kind = String(reply.kind ?? "");
  if (kind === "answered") return `✓ ${model} answered${took}`;
  if (kind === "retried") return `↻ ${model} answered on the ${ordinal(Number(reply.key_index) || 2)} key${took}`;
  if (kind === "backup") return `⚡ a backup key of ${model} answered first${seconds === null ? "" : ` (${seconds.toFixed(1)}s)`}`;
  if (kind === "standin") return `↪ ${model} answered for ${reply.other ?? ""}${reply.why ? ` (${reply.why})` : ""}${took}`;
  if (kind === "waited") return `⏳ waited ${durationWords(reply.waited_s ?? 0)} for a key, then ${model} answered${took}`;
  if (kind === "cut") return `↻ ${model}'s answer was cut off and finished on another key`;
  if (kind === "failed") return `✕ no answer: ${reply.reason ?? "the request failed"}`;
  return "";
}

/** A row of the engine's `replies` in the generic shape `replyLineText` reads. The most telling thing wins:
 *  no answer, a stand-in, a cut answer, a wait, a backup key, a retry. Old rows have only `model`. */
export function replyFromRow(row) {
  const seconds = row?.total_s ?? null;
  const model = row?.name ?? row?.model ?? "";
  if (row?.failed) return { kind: "failed", model, reason: row.reason };
  if (row?.for) return { kind: "standin", model, other: row.for_name ?? row.for, seconds, why: row.why };
  if (row?.cut) return { kind: "cut", model };
  if (row?.waited_s) return { kind: "waited", model, seconds, waited_s: row.waited_s };
  if (row?.backup) return { kind: "backup", model, seconds };
  if ((row?.attempts ?? 1) > 1) return { kind: "retried", model, key_index: row.attempts, seconds };
  return { kind: "answered", model, seconds };
}

// 1.9.1.1 (owner points 124, 125): Speed is one switch, "Save requests"; only that mode is named on the keys line
const SPEED_LABEL = { off: "Saving requests" };

/** The route LiteLLM puts in front of a model name when the provider's own name is not the route's
 *  (`google` -> `gemini`); the twin of `_KAME_ROUTE_ALIASES` in the engine. */
const ROUTE_ALIASES = {
  // 1.9.0.8 (issue #1): every chat route of Agent Zero v2.16's conf/model_providers.yaml (`litellm_provider`)
  google: "gemini", vllm: "hosted_vllm", llama_cpp: "hosted_vllm", omlx: "hosted_vllm", other: "openai",
  a0_venice: "openai", ollama_cloud: "openai", venice: "veniceai", zai_coding: "zai",
};

/** A model's name as the user wrote it, without the provider or LiteLLM's route (1.8.3.1, review R10): the
 *  twin of `_kame_live_name`. `google:gemini/gemini-3.8-flash` -> `gemini-3.8-flash`; a vendor path that
 *  belongs to the model (`openrouter:meta-llama/llama-4`) stays. Falls back to the pool's own label. */
export function modelName(model) {
  const identity = String(model?.identity ?? "");
  const colon = identity.indexOf(":");
  if (colon < 0) return String(model?.label ?? identity);
  const provider = identity.slice(0, colon).toLowerCase();
  const rest = identity.slice(colon + 1);
  const slash = rest.indexOf("/");
  if (slash > 0) {
    const first = rest.slice(0, slash).toLowerCase();
    if (first === provider || first === (ROUTE_ALIASES[provider] ?? "")) return rest.slice(slash + 1);
  }
  return rest;
}

/** How many models and replies the popover lists. */
export const CHIP_MODELS_MAX = 6;
export const CHIP_REPLIES_MAX = 5;

const PRODUCT = "KAME API Rotation";
/** 1.9.0.3 (C4): what the sentences on screen call the product; PRODUCT stays the full title. */
const NAME = "API Rotation";

/** One model's status, on the right of its row: `{ text, tone }`. */
export function chipRowStatus(model, view, nowMs) {
  const { entry, pool } = model;
  // 1.9.0.9 (seen in his container 2026-12-12): keys Agent Zero holds for a model not called yet (`unused`) are
  // counted as ready keys, as the header counts them and as Hermes' rows do; after any restart every row said
  // "not used yet" with no count. Only a model with no key known says it. The Overview keeps its word under the ring.
  if (!pool || !pool.keys) return { text: noKeyWord(model.identity || pool?.identity || entry?.identity), tone: "quiet" };
  const busy = untilEpoch(entry?.busy_until, nowMs);
  if (busy) {
    const again = untilEpoch(entry?.probe_at, nowMs);
    return entry?.busy_kind === "slow"
      ? { text: `slow to start (no first word in time) · skipped for ${durationWords(busy)}`, tone: "warn" }
      : {
          text: again
            ? `overloaded (the provider said so) · asked again in ${durationWords(again)}`
            : "overloaded (the provider said so) · asked again soon",
          tone: "warn",
        };
  }
  // 1.9.1.2 (owner point 132): the core holds it busy (1.9.1.0 defect E), as the Overview and Hermes' menu say; the
  // menu said "14 ready" beside an Overview saying "busy earlier" in his Agent Zero after a 503 storm
  if (entry?.marked) return { text: "overloaded earlier · asked again before it is used", tone: "warn" };   // 1.9.1.3
  const counts = keyCounts(pool);
  const ready = counts.r + counts.f;
  const total = pool.keys ?? 0;
  const refused = counts.x + counts.o;
  if (!ready && total) {
    if (refused) {
      return { text: `${count(refused, "key", "keys")} refused - replace ${refused === 1 ? "it" : "them"}`, tone: "bad" };
    }
    const soonest = Math.min(
      ...(pool.key_states || []).filter((row) => row[2]).map((row) => untilEpoch(row[2], nowMs) ?? Infinity),
      Infinity,
    );
    if (counts.d && !counts.s) return { text: "out for today", tone: "bad" };
    return { text: Number.isFinite(soonest) ? `resting · back in ${durationWords(soonest)}` : "resting", tone: "bad" };
  }
  return { text: `${ready} of ${total} ready`, tone: ready === total ? "good" : "warn" };
}

/** 1.9.1.3 (owner point 137): the short word a menu row shows on the right of its model; the whole status is its
 *  tooltip. A long status took the row's width and cut the model's name ("overloaded earlier · asked again before it is
 *  used" left "ge…"). "3 of 3 ready" reads "3 ready", "2 of 3 ready" reads "2 of 3". Pure. */
export function chipRowWord(text) {
  const t = String(text || "");
  const all = /^(\d+) of (\d+) ready$/.exec(t);
  if (all) return all[1] === all[2] ? `${all[2]} ready` : `${all[1]} of ${all[2]}`;
  const refused = /^(\d+) keys? refused\b/.exec(t);
  if (refused) return `${refused[1]} refused`;
  return t.split(" · ")[0].replace(/\s*\(.*\)\s*$/, "").trim();
}

/** A small ring for a popover row, as SVG text (Alpine cannot repeat an element inside an <svg>): one arc
 *  per key in the page's colours and shapes. */
export function miniRingSvg(segments) {
  const parts = [];
  if (!segments.length) {
    parts.push(`<circle cx="50" cy="50" r="38" fill="none" stroke="${RING_COLOUR.day}" stroke-width="12"/>`);
  }
  for (const segment of segments) {
    const style = KEY_STATE[segment.code] || KEY_STATE.r;
    if (segments.length === 1 && segment.count === 1) {
      parts.push(`<circle cx="50" cy="50" r="38" fill="none" stroke="${style.colour}" stroke-width="12"${attr("stroke-dasharray", style.dash)}/>`);
    } else {
      parts.push(
        `<path d="${arcPath(38, segment.start, segment.end)}" fill="none" stroke="${style.colour}" stroke-width="12"${attr("stroke-dasharray", style.dash)}/>`,
      );
    }
  }
  return `<svg viewBox="0 0 100 100" aria-hidden="true">${parts.join("")}</svg>`;
}

function popoverTone(view, active, stale) {
  if (!view || !active || stale) return "muted";
  const totals = view.totals || {};
  const keys = Number(totals.keys) || 0;
  const ready = Number(totals.ready) || 0;
  if (!keys) return "muted";
  if (!ready) return "bad";
  return ready < keys || Number(totals.retired) > 0 ? "warn" : "good";
}

/** Everything the chip's popover shows, as plain data (D3): a header, one sentence in the state colour, the
 *  keys line, the models of the ladder (up to six), the last replies (up to five), the retired-key sentence
 *  and the button. A pure function of the status report (`data.view` plus `active`, `build`, `version`). */
export function chipPopover(data, nowMs) {
  const has = data && typeof data === "object";
  const view = has && data.view ? { ...data.view, active: data.active, build: data.build } : null;
  const read = Boolean(view && data.available);
  const active = Boolean(read && data.active);
  const nowSec = nowMs / 1000;
  const generated = Number(view?.generated_at) || 0;
  const ageS = generated ? Math.max(0, nowSec - generated) : 0;
  const stale = ageS > STALE_READING_S;
  const said = active ? nowSentences(view, nowMs, ageS) : null;
  const all = active ? ringModels(view).main : [];
  const hasList = (view?.fallback?.entries || []).some((entry) => entry.role === "fallback");
  const usable = nextReplyModel(all, view, nowMs);
  const activity = view?.activity && view.activity.kind && view.activity.kind !== "idle" ? view.activity : null;
  const inUse = activity?.identity ? poolOf(view, activity.identity)?.identity : null;
  let sentence;
  if (!read) {
    sentence = `${NAME} has not been read yet.`;
  } else if (!active) {
    sentence = `${NAME} is loaded but not rotating: ${data.reason ?? (data.layer === 3 ? "Agent Zero is running natively" : "unknown")}`;
  } else if (said.tone !== "good") {
    sentence = said.line2;
  } else if (activity) {
    const eta = typeof activity.eta_s === "number" ? untilEpoch((generated || nowSec) + activity.eta_s, nowMs) : null;
    sentence = liveLineText(activity, activity.kind === "waiting" ? eta : null, elapsedOf(activity, nowMs));
  } else if (usable) {
    sentence = `Ready - next reply: ${modelName(usable)}`;
  } else if (all.every((model) => !model.pool || !model.pool.keys || model.pool.unused)) {
    sentence = "Ready - nothing has been asked yet";
  } else {
    sentence = "Every model is busy or resting - see the list below";      // 1.9.1.0 defect E
  }
  const totals = view?.totals || {};
  const speed = SPEED_LABEL[view?.speed?.mode];
  const one = oneCount(view, nowMs);
  const keysLine = (one.total || one.unknown) ? `${one.phrase}${speed ? ` · ${speed}` : ""}` : "No pooled key has been used yet";
  const models = all.slice(0, CHIP_MODELS_MAX).map((model) => {
    const status = chipRowStatus(model, view, nowMs);
    const isMain = hasList && model.rank === 1;
    const answering = Boolean(inUse) && model.pool?.identity === inUse;
    const segments = ringSegments(model.pool?.key_states || []);
    return {
      identity: model.identity,
      name: modelName(model),
      segments,
      ring: miniRingSvg(segments),
      status: status.text,
      tags: [...(isMain ? ["main"] : []), ...(answering && !isMain ? ["in use"] : [])],
      tone: status.tone,
    };
  });
  const replies = (view?.replies || []).slice(0, CHIP_REPLIES_MAX).map((row) => ({
    at: row.at,
    line: replyLineText(replyFromRow(row)),
    time: clockOf(row.at),
  }));
  const retired = Number(totals.retired) || (view?.pools || []).reduce((sum, pool) => sum + (pool.retired || 0), 0);
  return {
    button: "Open API Rotation",
    emptyReplies: "No reply yet in this session.",
    keysLine,
    models,
    more: Math.max(0, all.length - CHIP_MODELS_MAX),
    replies,
    retired: retired
      ? `${count(retired, "key is", "keys are")} out of rotation - the provider refused ${retired === 1 ? "it as a credential" : "them as credentials"}. ` +
        "Nothing was deleted: put a working key over the retired one in your .env and it returns by itself."
      : "",
    sentence,
    stale,
    // 1.9.0.6 (0019 A5): a reply in flight - the dot beside the sentence pulses
    live: Boolean(active && activity && activity.kind !== "ended"),
    title: "API Rotation",
    tone: popoverTone(view, active, stale),
    version: has && data.version ? `API Rotation ${data.version}` : "API Rotation",
  };
}

/** 1.9.1.6 (owner point 279): whether a lane really moves down its list, and the settings to write for it to. A lane is
 *  held by its own switch, by "Fallback: Never" (the main lane) or by "Ignore my fallback list" (both); until 1.9.1.5
 *  the switch read only the first and showed ON while the other two kept every reply on model 0. Pure. */
export function laneSwitch(view, lane, head) {
  const lanes = view?.lanes || {};
  const state = view?.fallback?.state;
  const write = [];
  if (state === "off_by_flag") write.push(["never_fall_back_to_another_model", "false"]);
  if (lane !== "utility" && (lanes.main_switch === "never" || state === "off_by_zero")) write.push(["model_switch", "auto"]);
  const own = lane === "utility" ? lanes.utility_fallback !== false : Boolean(head) && !marked(lanes.no_fallback, head);
  return { on: own && !write.length, own, write };
}

/** 1.9.1.6 (owner point 278): the one line of the folded presets - the one in use, else how many are saved. Pure. */
export function presetNow(presets) {
  const used = (presets || []).find((p) => p.state);
  if (used) return used.state === "in use" ? used.name : `${used.name} · ${used.state}`;
  return presets?.length ? `${presets.length} saved` : "";
}

/** 1.9.0.9 (owner points 94, 100; mockup audit/2026-12-07-ui-review-mockups/mini.png): the chip's menu in the order
 *  both ports share - the state, the keys line, the Main model | Utility model switch with its fallback switch, the
 *  lane's models numbered from 0 with their keys, the last replies, the button. `lane` is "main" or "utility". Pure.
 *  1.9.1.3 (owner point 134): none of Agent Zero's presets and no model search - Agent Zero has both, and its chat's
 *  model is model 0. 1.9.1.6 (owner point 276): KAME's own fallback presets, when there is one. */
export function chipMenu(data, nowMs, lane = "main") {
  const base = chipPopover(data, nowMs);
  const view = data?.view || {};
  const lanes = view.lanes && Array.isArray(view.lanes.main) ? view.lanes : null;
  const entries = view.fallback?.entries || [];
  const primary = entries.find((e) => e.role === "primary");
  const head = primary ? String(primary.identity).toLowerCase() : "";
  const mainIds = lanes ? laneIds(view, "main") : [];
  const utilIds = lanes ? laneIds(view, "utility") : [];
  const row = (id, index) => {
    const pool = poolOf(view, id);
    const entry = entries.find((e) => namesMatch(e.identity, id));
    const status = chipRowStatus({ entry, pool }, view, nowMs);
    return {
      identity: id,
      index,
      name: modelName({ identity: id }),
      // 1.9.1.1 (owner point 121): the Overview's own ring, live - a segment per key, the halo while it is asked
      ring: ringSvg({ identity: id, pool, entry }, view, nowMs),
      status: chipRowWord(status.text),
      title: pool?.limit_group ? `${status.text} · ${SHARED_LIMIT}` : status.text,
      tone: status.tone,
      noFallback: marked(lanes?.no_fallback, id),
      reserve: index > 0 && marked(lanes?.reserve, id),
    };
  };
  const rows = (lane === "utility" ? utilIds : mainIds).map(row);
  // 1.9.1.4 (owner, 2026-12-17): on Utility, the last replies are the background jobs' own, numbered on its list
  const last = laneReplies(view, lane)[0];
  const lastName = String(last?.name ?? last?.model ?? "");      // 1.9.1.9: `model` is as LiteLLM calls it ("gemini/...")
  const lastAt = last ? rows.findIndex((r) => r.name === lastName) : -1;
  const lastBits = last && !last.failed && last.total_s != null
    ? [`last reply ${lastAt >= 0 ? lastAt : lastName}`, `${Number(last.total_s).toFixed(1)} s`]
    : [];
  const one = oneCount(view, nowMs);
  return {
    title: "API Rotation",
    version: data?.version ? String(data.version) : "",
    sentence: base.sentence.replace(/^Ready - next reply: /, "Ready, next reply: "),
    tone: base.tone,
    live: base.live,
    stale: base.stale,
    keysLine: one.total ? [one.phrase, ...lastBits].join(" · ") : base.keysLine,
    retired: base.retired,
    lane,
    hasLanes: Boolean(lanes),
    mainCount: mainIds.length,
    utilityCount: utilIds.length,
    fallbackOn: laneSwitch(view, lane, head).on,
    head,
    rows,
    dots: providerDots(view, rows.map((r) => r.identity)),      // 1.9.1.6
    replies: menuReplies(view, lane),
    fallbackPresets: lanes?.fallback_presets || [],             // 1.9.1.6 (owner point 276): KAME's own, never Agent Zero's
    presetNow: presetNow(lanes?.fallback_presets),
    button: "Open Fallback models",
  };
}

// -- the two screens' writes to a model setup, one way for both (`call` is Agent Zero's `callJsonApi`) ----------------

const MODEL_CONFIG = "/plugins/_model_config";
const FALLBACK_SET = "/plugins/api_rotation_by_kame/kame_fallback_set";
const SETTINGS_SET = "/plugins/api_rotation_by_kame/kame_settings_set";

/** 1.9.1.6 (owner point 279): the lane's one switch, for the menu and the page. Off writes the lane's own switch (Main:
 *  the chat model's "no fallback"; Utility: the utility lane's); on also undoes whatever else holds the lane
 *  (`laneSwitch`). Returns the last answer, or the first refusal. */
export async function setLaneSwitch(call, view, lane, head, on) {
  const held = laneSwitch(view, lane, head);
  const steps = on ? held.write.map(([name, value]) => [SETTINGS_SET, { name, value }]) : [];
  if (held.own !== on) {
    steps.push(lane === "utility"
      ? [SETTINGS_SET, { name: "utility_fallback", value: on ? "on" : "off" }]
      : [FALLBACK_SET, { op: "no_fallback", model: head, on: !on }]);
  }
  let res = null;
  for (const [path, body] of steps) {
    res = await call(path, body);
    if (!res?.ok) break;
  }
  return res;
}

/** Agent Zero's main (or utility) model, changed through its own model settings as its settings page does: every other
 *  field of the slot and every other slot is sent back as Agent Zero gave it. Throws when it was not saved. */
export async function setMainModel(call, model, slot = "chat_model") {
  const got = await call(`${MODEL_CONFIG}/model_config_get`, {});
  const config = got?.config;
  if (!config || typeof config !== "object") throw new Error("Agent Zero's model settings did not answer");
  const old = config[slot] && typeof config[slot] === "object" ? config[slot] : {};
  const sameProvider = String(old.provider || "").toLowerCase() === String(model.provider || "").toLowerCase();
  // an endpoint written for another provider does not follow the model (review L4, as in the list's rows)
  config[slot] = { ...old, ...(sameProvider ? {} : { api_base: "" }), ...model };
  const res = await call(`${MODEL_CONFIG}/model_config_set`, { config });
  if (!res || res.ok === false) throw new Error(res?.error || "not saved");
  return res;
}

/** Agent Zero reads the model's name beside its message box once a chat: after a change made here, ask it to read again
 *  (seen live on 2026-12-24: the old name stayed). Its own store and method; without them nothing happens. */
export function showMainModel(screen, contextId = "") {
  try {
    Promise.resolve(screen?.store?.("modelConfig")?.refreshSwitcher?.(contextId)).catch(() => {});
  } catch { /* only the name on Agent Zero's button is at stake */ }
}

/** 1.9.1.6 (owner point 276): use a fallback preset. Its main model goes to Agent Zero's settings (and the chat on
 *  screen, if it had picked another model of its own, follows them again), then its lists to KAME's; `listsOnly` leaves
 *  the main model. The main model goes first: refused, no list has moved. */
export async function usePreset(call, preset, { contextId = "", listsOnly = false, screen = null } = {}) {
  if (!listsOnly && preset.model && !preset.main_on) {
    await setMainModel(call, preset.model);
    const chat = `${MODEL_CONFIG}/model_override`;
    const own = contextId ? await call(chat, { context_id: contextId, action: "get" }) : null;
    if (own?.override) await call(chat, { context_id: contextId, action: "clear" });
    showMainModel(screen, contextId);
  }
  return call(FALLBACK_SET, { op: "use_preset", name: preset.name, context_id: contextId, lists_only: listsOnly });
}

/** 1.9.1.1 (owner point 119): the menu's "Last replies" - the clock, the model, the model it answered for, its first
 *  word and total time (or why there was no answer). The newest first, up to MENU_REPLIES_MAX. Pure. */
export const MENU_REPLIES_MAX = 4;
/** 1.9.1.4 (owner, 2026-12-17): the rows a lane's "Last replies" lists - the chat's on Main, the background jobs'
 *  (the utility model and its list) on Utility. Pure. */
export function laneReplies(view, lane = "main") {
  return (lane === "utility" ? view?.utility_replies : view?.replies) || [];
}
export function menuReplies(view, lane = "main") {
  const secs = (v) => (v === null || v === undefined || !Number.isFinite(Number(v)) ? null : Number(v));
  return laneReplies(view, lane).slice(0, MENU_REPLIES_MAX).map((row) => {
    const first = secs(row.first_s);
    const total = secs(row.total_s);
    const forName = row.for ? String(row.for_name || modelName({ identity: row.for })) : "";
    return {
      time: clockOf(row.at),
      model: String(row.name ?? row.model ?? ""),
      forName,
      failed: Boolean(row.failed),
      job: row.job === "compress" ? "compression" : "",
      times: row.failed
        ? String(row.reason || "no answer")
        : [first === null ? "" : first.toFixed(1), total === null ? "" : `${total.toFixed(1)} s`].filter(Boolean).join(" / "),
    };
  });
}

// -- 1.9.0.7.1 (issue #2): nothing under the pointer changes while its tooltip is read -----------------------------
//
// Both pages move a clock every second. Alpine's `x-html` writes the markup again on every run even when it is the
// same, so the ring under the pointer was a new element each second (measured in Chromium: 14 replacements in 5 s on
// the chat-bar chip), and a `:title` with a countdown in it was new text each second. Either one closes a browser's
// tooltip. These two write only a real change, and a title waits until the pointer leaves.

function hovered(el) {
  try {
    return typeof el.matches === "function" && el.matches(":hover");
  } catch {
    return false;
  }
}

// 1.9.0.8: Agent Zero v2.16 (webui/components/tooltips/tooltip-store.js) moves every `title` into
// `data-bs-original-title` and shows its own Bootstrap tooltip; each later `title` write, even of the same text, calls
// setContent, which redraws the shown tooltip (measured in the owner's Agent Zero v2.16 on 1.9.0.7.1: 12 writes in
// 5 s while hovered, the tooltip at opacity 0). So the text in use is read from either attribute, and an empty
// `title` is what makes that store remove its tooltip.
function shownTitle(el) {
  if (el.hasAttribute("title")) {
    const own = el.getAttribute("title");
    return own === "" ? null : own;
  }
  const moved = el.getAttribute("data-bs-original-title");
  return moved === null || moved === "" ? null : moved;
}

function writeTitle(el) {
  const want = el.__kameTitle;
  if (want === shownTitle(el)) return;
  if (want !== null) {
    el.setAttribute("title", want);
  } else if (el.hasAttribute("data-bs-original-title")) {
    el.setAttribute("title", "");
  } else {
    el.removeAttribute("title");
  }
}

/** Set `el`'s tooltip text; while the pointer rests on `el` the shown text stays, the new one is set when it leaves. */
export function steadyTitle(el, text) {
  if (!el) return;
  el.__kameTitle = text === undefined || text === null || text === "" ? null : String(text);
  if (hovered(el) && shownTitle(el) !== null) {
    if (!el.__kameTitleHooked) {
      el.__kameTitleHooked = true;
      el.addEventListener("mouseleave", () => writeTitle(el));
    }
    return;
  }
  writeTitle(el);
}

/** Put `html` into `el` only when it differs from what was last put there (the same markup keeps the same nodes). */
export function steadyHtml(el, html) {
  if (!el) return;
  const want = html === undefined || html === null ? "" : String(html);
  if (el.__kameHtml === want) return;
  el.__kameHtml = want;
  el.innerHTML = want;
}
