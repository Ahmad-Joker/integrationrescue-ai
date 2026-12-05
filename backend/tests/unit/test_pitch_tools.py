"""Pitch recording tools (scripts/build_pitch_video.py, build_pitch_recording_deck.py): length limit, captions and
teleprompter notes follow the official pitch script, including its evidence fallbacks."""

import importlib.util
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


video = load("build_pitch_video")


def test_pitch_over_six_minutes_is_refused_and_near_limit_warns():
    with pytest.raises(SystemExit, match="refused"):
        video.check_length(360.5)
    assert "5:55" in video.check_length(357.0)
    assert video.check_length(340.0) is None


def test_captions_use_spoken_fallbacks_without_markers():
    sentences = video.script_sentences()
    joined = " ".join(sentences)
    assert "⚠" not in joined and "Fallback" not in joined and "🔗" not in joined
    assert sentences[0].startswith("What you just saw")
    assert sentences[-1] == "Thank you."


def test_draft_cues_cover_the_speech_span_in_order():
    cues = video.talk_cues(["One two.", "Three four five six."], 2.0, 8.0)
    assert cues[0][0] == 2.0 and cues[-1][1] == pytest.approx(7.95)
    assert cues[0][1] < cues[1][0]
    assert cues[1][1] - cues[1][0] > cues[0][1] - cues[0][0]  # more words, more time


def test_teleprompter_notes_cover_every_presented_slide():
    pytest.importorskip("pptx")
    deck = load("build_pitch_recording_deck")
    lines = deck.narration_by_slide()
    assert sorted(lines) == [2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15]
    assert lines[6][0][1].startswith("Then a separate verifier")
    assert all("⚠" not in t and "🔗" not in t for v in lines.values() for _, t in v)
