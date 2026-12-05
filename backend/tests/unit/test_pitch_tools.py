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


presentation = load("build_pitch_presentation")


def test_presentation_segments_follow_the_v2_recording_deck():
    segs = presentation.segments()
    assert [n for n, _ in segs] == [2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15, 15]
    assert segs[4][1][0].startswith("Then a separate verifier")
    assert segs[-1][1][-1] == "Thank you."
    assert all("🔗" not in s for _, ss in segs for s in ss)


def test_slide_changes_snap_to_long_pauses_and_stay_ordered():
    # 3 segments of equal length over 0-30 s; pauses near 10 s (short and long) and near 20 s
    pauses = [(9.0, 9.2), (11.0, 12.0), (19.5, 20.5)]
    starts = presentation.plan_boundaries([10, 10, 10], (0.0, 30.0), pauses)
    assert starts == [0.0, 11.5, 20.0]  # the longer pause wins over the closer one
    assert presentation.plan_boundaries([10, 10], (0.0, 20.0), []) == [0.0, 10.0]  # no pause: proportional


def test_captions_split_long_sentences_into_two_line_cues():
    cues = presentation.caption_cues("word " * 40, 0.0, 10.0)
    assert len(cues) > 1 and all(c[2].count("\n") <= 1 for c in cues)
    assert cues[0][0] == 0.0 and cues[-1][1] == pytest.approx(10.0)


def test_phrase_captions_never_leave_a_lone_trailing_word():
    s = "Then an engineer spends hours tracing it across billing, webhooks, code and access data."
    cues = presentation.phrase_cues(s, [(i, i + 0.5) for i in range(len(s.split()))], 0.0)
    assert len(cues) == 2 and all(len(c[2].split()) >= 4 for c in cues)
    tidy = presentation.tidy([(0.0, 0.3, "a b"), (5.0, 6.0, "c d")])
    assert tidy[0][1] - tidy[0][0] >= 1.2 and tidy[0][1] < tidy[1][0]


def test_alignment_times_script_words_from_what_was_heard():
    segs = [(2, ["One two three four."])]
    heard = [{"w": "One", "s": 1.0, "e": 1.2}, {"w": "too", "s": 1.3, "e": 1.5}, {"w": "four.", "s": 2.0, "e": 2.2}]
    wt = presentation.align(segs, heard)[0]
    assert wt[0] == (1.0, 1.2) and wt[3] == (2.0, 2.2)
    assert 1.2 <= wt[1][0] <= wt[2][0] <= 2.0  # misheard / missed words are interpolated in order
