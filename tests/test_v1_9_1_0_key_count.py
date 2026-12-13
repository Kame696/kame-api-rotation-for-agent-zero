"""1.9.1.0 defect D (owner point 112): a model counts every key of its provider, not only the keys it has used.

His Hermes said "11 of 11 keys ready" for gemini-4-hydrogen while he has 14 Gemini keys: a model's key table held only
the keys KAME had used on it. Agent Zero built its table the same way (a key added to the key field after the model's
first call, or one the walk never reached, was missing from that model's count). Now a key of the provider that the
model has not used yet joins its row as ready (`_kame_add_unused_keys`, run through the status view here).
"""
from __future__ import annotations

from test_v1_8_2_7_speed_fallback import clean  # noqa: F401  (fixture used by name)
from test_v1_8_3_0_keys_before_call import GEM, calm, pool_of, preset, slot, view  # noqa: F401
import kame_engine as K


def test_a_used_model_counts_the_key_it_has_not_used_yet(monkeypatch):
    preset(monkeypatch, chat=slot("google", "gemini-3.5-flash"))
    K._get_identity_state("google:gemini/gemini-3.5-flash", GEM[:2])     # its first calls knew two keys
    K._KAME_PRIMARY["identity"] = "google:gemini/gemini-3.5-flash"
    v = view()
    pool = pool_of(v, "gemini-3.5-flash")
    assert (pool["keys"], pool["healthy"]) == (3, 3), pool
    assert (v["totals"]["keys"], v["totals"]["ready"]) == (3, 3)


def test_a_rested_key_still_reads_rested_and_the_others_ready(monkeypatch):
    preset(monkeypatch, chat=slot("google", "gemini-3.5-flash"))
    K._get_identity_state("google:gemini/gemini-3.5-flash", GEM[:2])
    K._KAME_PRIMARY["identity"] = "google:gemini/gemini-3.5-flash"
    K._mark_key_health("google:gemini/gemini-3.5-flash", GEM[0], False, 3600, "daily")
    pool = pool_of(view(), "gemini-3.5-flash")
    assert (pool["keys"], pool["healthy"]) == (3, 2), pool


def test_quota_is_per_model_but_a_refused_credential_is_the_whole_key(monkeypatch):
    """RULES F1/F2/F6: a key's day spent on one model leaves it ready on a model it has not used; a key refused as a
    credential is refused on every model (`_kame_fresh_row`)."""
    preset(monkeypatch, chat=slot("google", "gemini-3.5-flash"))
    K._get_identity_state("google:gemini/gemini-3.5-flash", GEM[:2])
    K._KAME_PRIMARY["identity"] = "google:gemini/gemini-3.5-flash"
    K._mark_key_health("google:gemini/gemini-3.5-flash", GEM[0], False, 3600, "daily")
    K._mark_key_health("google:gemini/gemini-3.5-flash", GEM[1], False, 3600, "auth")
    table = {"google:gemini/gemini-3.5-flash": [(GEM[0], 9e12, "daily", False, 0.0), (GEM[1], 9e12, "auth", False, 0.0)]}
    assert K._kame_fresh_row(table, GEM[0]) == (GEM[0], 0.0, "", False, 0.0)       # its day was 3.5's only
    assert K._kame_fresh_row(table, GEM[1])[2] == "auth"                            # the whole key
    assert K._kame_fresh_row(table, GEM[2]) == (GEM[2], 0.0, "", False, 0.0)
