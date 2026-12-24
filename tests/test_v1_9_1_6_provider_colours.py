"""1.9.1.6 (owner points 216-224): the provider's colour on the rings, the limit a key's models share, and a local model."""
from __future__ import annotations

from pathlib import Path

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (loads Agent Zero's stubs first)
from test_v1_8_3_1_chip_popover import NOW, keys, pool, run_js  # noqa: F401
import kame_engine as K

ROOT = Path(__file__).resolve().parents[1]
LIST = ["openrouter:model-a", "gemini:gemini-3.8-flash", "ollama:llama3:8b", "openrouter:model-c"]


def _view(**extra):
    return {"generated_at": NOW, "fallback": {"entries": [{"identity": i, "role": "fallback"} for i in LIST]},
            "pools": [pool(LIST[0], keys("r", "r", "r", "s", "s"), limit_group="openrouter"),
                      pool(LIST[1], keys("r", "r", "s")),
                      pool(LIST[3], keys("r", "r", "r", "r", "r"), limit_group="openrouter")], **extra}


def test_the_rings_wear_the_providers_colours_in_the_list_order():
    out = run_js("""
        const m = V.ringModels(data).main, now = data.generated_at * 1000;
        return { order: m.map((x) => x.identity), looks: V.screenLooks(data), dots: V.providerDots(data, m.map((x) => x.identity)),
                 svg: m.map((x) => V.ringSvg(x, data, now)), lit: V.ringSvg(m[0], data, now, true),
                 word: V.modelState(m[2], data, now).word, row: V.chipRowStatus(m[2], data, now).text,
                 many: V.providerLooks(["groq:a", "openai:b"]) };""", _view())
    assert out["order"] == LIST
    assert [d["name"] for d in out["dots"]] == ["OpenRouter", "Google", "Ollama"]
    colour = {k: v["colour"] for k, v in out["looks"].items()}
    assert len(set(colour.values())) == 3 and len({v["colour"] for v in out["many"].values()}) == 2
    first, google, local, last = out["svg"]
    assert colour["openrouter"] in first and colour["openrouter"] in last and colour["openrouter"] not in google
    assert "#f59e0b" in first and "#f59e0b" in google, "a resting key stays orange"
    assert first.count("<path") == 2 and google.count("<path") == 3, "shared: one piece; its own limit: a slice a key"
    assert last.count("<path") == 0 and last.count("<circle") == 1, "all ready and shared: a closed ring"
    assert 'r="49"' in out["lit"] and 'r="49"' not in first
    assert colour["ollama"] in local
    assert out["word"] == out["row"] == "local model · no key to rotate"


def test_only_the_providers_words_make_a_limit_shared(clean):  # noqa: F811
    a, c = "openrouter:model-a", "openrouter:model-c"
    K._KAME_LIMITS.clear()
    try:
        assert K._kame_limit_group(a) == ""
        K._kame_note_limit(a, "k1", "rate_limit", "unknown", "", NOW, NOW + 60)
        assert K._kame_limit_group(a) == ""
        K._kame_note_limit(a, "k1", "rate_limit", "account", "", NOW, NOW + 60)
        assert K._kame_limit_group(a) == K._kame_limit_group(c) == "openrouter"
        assert K._kame_limit_group("openrouter:model-a:free") == K._kame_limit_group("gemini:g") == ""
        K._kame_note_limit(c, "k2", "daily", "per_model", "", NOW, NOW + 60)
        assert K._kame_limit_group(a) == ""
    finally:
        K._KAME_LIMITS.clear()


def test_the_page_and_the_menu_draw_the_dots_and_light_the_shared_ones():
    page = (ROOT / "webui" / "kame-panel.html").read_text(encoding="utf-8")
    menu = (ROOT / "extensions" / "webui" / "model-context-strip-end" / "kame-rotation.html").read_text(encoding="utf-8")
    assert "ringGroups.dots" in page and page.count("litGroup = c.group") == 4
    assert "p.dots" in menu
