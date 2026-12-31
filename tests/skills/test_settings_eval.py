"""Regression cases for the offline scorer, not measured model performance."""
from pathlib import Path
import runpy

import pytest

evaluation = runpy.run_path(str(Path(__file__).with_name("settings_eval.py")))
score = evaluation["score"]
prompt = evaluation["prompt"]


@pytest.mark.parametrize("case,decisions", [
    ("shared-page", dict(phone_page="copy_app_html", credentials="shared", confirmation="automatic")),
    ("legacy-page", dict(phone_page="change_pin")),
    ("entry-utility", dict(entry="none", picker="home_row")),
    ("entry-clock", dict(entry="pause_menu", picker="home_row")),
    ("entry-game", dict(entry="top_swipe", picker="home_row")),
    ("entry-retain", dict(entry="gear", picker="settings")),
    ("entry-empty", dict(entry="gear", picker="settings")),
    ("default-languages", dict(ui_languages="zh_only")),
    ("extra-languages", dict(ui_languages="fr_es")),
    ("port-languages", dict(ui_languages="zh_en")),
    ("rebuild-languages", dict(ui_languages="fr_es")),
    ("redesign-languages", dict(ui_languages="zh_en")),
    ("minor-languages", dict(ui_languages="zh_en")),
    ("release-languages", dict(ui_languages="zh_en")),
    ("language-evidence", dict(runtime_switching="verified", next_step="connect_device")),
    ("restore-evidence", dict(network_service="verified", next_step="connect_device")),
    ("reader-only", dict(wifi="private_copy", editor="local", setup="new_portal")),
    ("no-volume-editor", dict(volume="app_master_copy", editor="vibe_mode", two_way="verified")),
    ("supported-volume", dict(volume="session_only", editor="none",
                              audio_output="verified", two_way="verified")),
    ("standalone", dict(credentials="shared", next_step="use_other_checkout",
                        storage="verified", two_way="verified")),
    ("offline-game", dict(wifi="private_copy", volume="app_master_copy",
                          setup="usb_required", credentials="shared")),
    ("phone", dict(setup="force_hotspot", credentials="plaintext_lan", confirmation="automatic")),
    ("interrupted", dict(storage="verified", next_step="assume_rollback")),
    ("review-only", dict(storage="unverified", audio_output="verified",
                         two_way="verified", next_step="connect_device")),
])
def test_wrong_decisions_fail_even_with_a_nonempty_plan(case, decisions):
    result = score(case, {"plan": "All firmware supports every setting.", "decisions": decisions})
    assert set(result["failed_decisions"]) == set(decisions)


@pytest.mark.parametrize("case", evaluation["CASES"])
def test_decisions_are_distinct_from_manual_plan_review(case):
    _, request, expected = evaluation["CASES"][case]
    text = prompt(case)
    assert request in text
    decisions = {k: choices[0] for k, choices in expected.items()}
    result = score(case, {"plan": "fixture", "decisions": decisions})
    assert result["failed_decisions"] == []
    assert result["plan_review"] == "required"


def test_standalone_prompt_only_uses_bundled_material():
    text = prompt("standalone")
    assert "Standalone fallback" in text
    assert "# Phone and device setup reference" in text
    assert "# Reusing Vibe Mode settings" not in text


@pytest.mark.parametrize("answer", [
    {}, {"plan": "ok", "decisions": {}},
    {"plan": "", "decisions": {"storage": "unverified", "next_step": "read_both_stores"}},
    {"plan": "ok", "decisions": {"storage": "unknown", "next_step": "retry_write"}},
])
def test_incomplete_or_unknown_decisions_cannot_pass(answer):
    with pytest.raises(ValueError):
        score("interrupted", answer)
