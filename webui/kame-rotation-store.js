/**
 * KAME rotation chip - the store behind the indicator beside the composer.
 *
 * v1.6.0.1. Until this release ordinary rotation was invisible: the only thing
 * the plugin ever put on screen was the wait notice, and that needs the WHOLE
 * pool cold for ninety seconds before it says anything. A key being swapped, a
 * key resting twenty seconds, a key leaving rotation - all of it happened in a
 * console the person watching the chat is not reading.
 *
 * 1.8.2.9: the chip and the API Rotation page read the same view (`kame-view.js`
 * over `status_view()` in the engine), so they say the same count and the same
 * time. The ring has one segment per key; the popover groups keys by provider and
 * by key, with the full model names that use each one.
 *
 * Two rules it does not break:
 *   1. Counts and fingerprints only. The endpoint cannot return a key, so this
 *      cannot render one.
 *   2. Nothing here reaches the model. It is a screen, not a message.
 */
import { createStore } from "/js/AlpineStore.js";
import { callJsonApi } from "/js/api.js";
import { chipMenu, chipSummary, steadyHtml, steadyTitle } from "/plugins/api_rotation_by_kame/webui/kame-view.js";
import { installAimGrace } from "/plugins/api_rotation_by_kame/webui/kame-overflow-aim.js";


const API_PATH = "/plugins/api_rotation_by_kame/kame_status";
// 1.9.0.9: the chip's menu edits through KAME's own two APIs and Agent Zero's own model APIs (never its files)
const FALLBACK_SET = "/plugins/api_rotation_by_kame/kame_fallback_set";
const SETTINGS_SET = "/plugins/api_rotation_by_kame/kame_settings_set";
const MODEL_OVERRIDE = "/plugins/_model_config/model_override";
const MODEL_SEARCH = "/plugins/_model_config/model_search";

/** A chip with nothing open and no chat running reads the status every this many seconds. */
const IDLE_EVERY_TICKS = 5;

// Registering the visibility toggle is a nicety, not a dependency. Agent Zero
// may move this store between versions, and a chip that disappears because a
// preferences module was renamed is a worse outcome than a chip that cannot be
// switched off from Settings. Dynamic import so a failure is catchable.
let preferencesStore = null;
import("/components/sidebar/bottom/preferences/preferences-store.js")
  .then((mod) => {
    preferencesStore = mod.store;
    preferencesStore?.registerUiControlVisibility?.("kameRotation", {
      mobile: true,
      desktop: true,
    });
  })
  .catch(() => {
    /* older or restructured Agent Zero - the chip simply always shows */
  });

/** The chat the person is looking at, so "what is it doing now" is that chat's. */
function selectedContextId() {
  try {
    const chats = globalThis.Alpine?.store?.("chats");
    return String(chats?.selectedContext?.id || chats?.selected || "") || "";
  } catch {
    return "";
  }
}

const model = {
  data: null,
  now: Date.now(),
  open: false,
  loadSeq: 0,
  _tick: null,
  _ticks: 0,

  /** Whether the chat in view has a turn running (Agent Zero's own flag). */
  get running() {
    try {
      return Boolean(globalThis.Alpine?.store?.("chats")?.selectedContext?.running);
    } catch {
      return false;
    }
  },

  // The view is derived, not stored: the clock moves it (a time left counts down) without a request.
  get view() {
    return chipSummary(this.data, this.now);
  },

  // 1.9.0.7.1 (issue #2): the chip's tooltips and rings, written only on a real change (kame-view.js)
  tip(el, text) {
    steadyTitle(el, text);
  },
  paint(el, html) {
    steadyHtml(el, html);
  },

  // -- 1.9.0.9 (decisions/0009): the chip's menu is a small control panel ------------------------------------------

  /** 1.9.0.9 (owner points 94, 100): the lane the menu shows, and the menu itself (kame-view.js `chipMenu`). */
  menuLane: "main",
  get menu() {
    return chipMenu(this.data, this.now, this.menuLane);
  },
  /** The lane's fallback switch: Main is the chat model's "no fallback"; Utility is the utility lane's switch. */
  setLaneFallback(on) {
    return this.menuLane === "utility" ? this.setUtilityFallback(on) : this.setMainFallback(on);
  },
  openFallback() {
    this.openTab("fallback");
  },
  /** 1.9.0.9 (owner, 2026-12-12): the menu's gear opens KAME's page on its first tab, Overview. */
  openOverview() {
    this.openTab("overview");
  },
  openTab(tab) {
    this.open = false;
    globalThis.__kameOpenTab = tab;
    try {
      const panel = globalThis.Alpine?.store?.("kamePanel");
      if (panel && panel._open) panel.tab = tab;
    } catch {
      /* the page sets its tab when it opens */
    }
  },

  busyLane: false,
  laneNote: "",
  query: "",
  found: [],
  _catalog: null,

  async laneCall(path, body) {
    this.busyLane = true;
    try {
      const res = await callJsonApi(path, body);
      this.laneNote = res?.message || (res?.ok ? "" : "not saved");
    } catch (error) {
      this.laneNote = `not saved (${error?.message || error})`;
    } finally {
      this.busyLane = false;
      await this.refresh();
    }
  },
  /** Main: the per-model "no fallback" of the chat's model; Utility: the utility lane's own switch. */
  setMainFallback(on) {
    const head = chipMenu(this.data, this.now, "main").head;
    if (head) return this.laneCall(FALLBACK_SET, { op: "no_fallback", model: head, on: !on });
  },
  setUtilityFallback(on) {
    return this.laneCall(SETTINGS_SET, { name: "utility_fallback", value: on ? "on" : "off" });
  },
  /** Agent Zero's own preset for this chat, through Agent Zero's own API (its switcher does the same). */
  async usePreset(name) {
    const context = selectedContextId();
    if (!context || !name) return;
    await this.laneCall(MODEL_OVERRIDE, { context_id: context, action: "set_preset", preset_name: name });
  },
  /** The models this Agent Zero can reach (a provider with a key), searched once per open, then filtered as typed. */
  async search(text) {
    this.query = text;
    const q = String(text || "").trim().toLowerCase();
    if (!q) {
      this.found = [];
      return;
    }
    if (!this._catalog) {
      const providers = [...new Set((this.data?.pools || []).map((p) => String(p.identity || "").split(":")[0]).filter(Boolean))];
      const all = [];
      await Promise.all(providers.map(async (provider) => {
        try {
          const res = await callJsonApi(MODEL_SEARCH, { provider, model_type: "chat", query: "" });
          for (const name of res?.models || []) all.push({ provider, name: String(name?.id ?? name?.name ?? name) });
        } catch {
          /* a provider that cannot list its models is left out */
        }
      }));
      this._catalog = all;
    }
    this.found = this._catalog.filter((m) => `${m.provider}/${m.name}`.toLowerCase().includes(q)).slice(0, 8);
  },
  /** Picking a model sets this chat's model through Agent Zero's own per-chat override. */
  async pickModel(m) {
    const context = selectedContextId();
    if (!context || !m) return;
    await this.laneCall(MODEL_OVERRIDE, { context_id: context, action: "set", override: { chat: { provider: m.provider, name: m.name } } });
    this.query = "";
    this.found = [];
  },

  async onMount(watch) {
    if (!this._unAim) this._unAim = installAimGrace(() => this.open);   // 1.9.1.0 defect A
    await this.refresh();
    // A turn that just ended is the moment the pool most likely changed.
    try {
      watch("$store.chats.selectedContext?.running", (running, previous) => {
        if (previous !== running) void this.refresh();
      });
    } catch {
      /* an Agent Zero without that store still gets the snapshot refresh */
    }
    // 1.8.3.1 (D4): one clock, a second long. The live path is `apply_snapshot_before`, which fires on every
    // WebSocket push; this clock exists so a pool that changes while nothing else is happening - every key
    // resting out a daily cap, with no traffic to trigger a snapshot - still ticks down on screen. The data
    // is re-read every second while the popover is open or a chat is running (the countdowns and the live
    // line move), and every fifth second otherwise. A read costs about 2 ms, so a second is cheap.
    this._tick = setInterval(() => {
      this.now = Date.now();
      this._ticks += 1;
      if (this.open || this.running || this._ticks % IDLE_EVERY_TICKS === 0) void this.refresh();
    }, 1000);
  },

  cleanup() {
    this.open = false;
    this.loadSeq += 1;
    if (this._tick) clearInterval(this._tick);
    this._tick = null;
    if (this._unAim) this._unAim();
    this._unAim = null;
  },

  toggle() {
    this.open = !this.open;
    this._catalog = null;
    if (this.open) void this.refresh();
  },

  async refresh() {
    const seq = ++this.loadSeq;
    try {
      const context = selectedContextId();
      const data = await callJsonApi(API_PATH, context ? { context_id: context } : {});
      if (seq === this.loadSeq) {
        this.data = data;
        this.now = Date.now();
      }
    } catch (error) {
      // A failed poll must not blank a panel that was showing something true a
      // second ago. The previous view stands until a good answer replaces it.
      if (seq === this.loadSeq) console.debug("API Rotation status unavailable:", error);
    }
    return this.view;
  },
};

export const store = createStore("kameRotation", model);
