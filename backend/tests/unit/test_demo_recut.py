"""Guard rails of the demo-video editor (scripts/build_demo_video.py): a recut may move shot boundaries onto
narration beats, but must never replay, reorder or speed up real agent activity."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "build_demo_video.py"
spec = importlib.util.spec_from_file_location("build_demo_video", SCRIPT)
editor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(editor)

# Marker times (s) of a real manual-approval take, as written to events.json by the recorder.
EV = {"s1_new_incident": 3.86, "s2_create": 14.86, "s3_investigation": 29.87, "s3_end": 81.94,
      "s4_root_cause": 81.94, "s5_repair": 88.94, "s6_gate": 107.95, "approved": 112.84,
      "s7_verification": 116.64, "s8_eval": 132.65, "end": 145.66}
SEG = [float(b - a) for a, b, _ in editor.script_rows()]
GOOD = {"shots": [{"shot": 6, "source_s": [107.94, 115.85]},
                  {"shot": 7, "source_s": [115.85, 131.7]},
                  {"shot": 8, "source_s": [133.4, 145.66], "duration": 13.24}]}


def forward_only(src: list[tuple[float, float]]) -> bool:
    return all(src[i][0] >= src[i - 1][1] - 1e-6 for i in range(1, len(src)))


def test_default_windows_never_replay_footage_after_a_quick_approval():
    src = editor.default_windows(EV, SEG)
    assert forward_only(src)
    assert src[5][0] < EV["approved"] < src[5][1]  # the approval shot still shows the real click


def test_valid_recut_keeps_total_length_order_and_click():
    seg, src, hold = editor.apply_recut(GOOD, SEG, editor.default_windows(EV, SEG), EV)
    assert sum(seg) == pytest.approx(sum(SEG))
    assert forward_only(src)
    assert src[5][0] < EV["approved"] < src[5][1]
    assert hold[7] == pytest.approx(0.98) and sum(hold) == pytest.approx(0.98)
    assert src[2] == (EV["s3_investigation"], EV["s3_end"])  # the sped-up investigation is untouched


def recut(*shots: dict) -> dict:
    return {"shots": list(shots)}


@pytest.mark.parametrize("bad", [
    recut({"shot": 3, "source_s": [29.87, 60.0]}),                                  # the sped-up shot
    recut({"shot": 7, "source_s": [60.0, 75.85]}, {"shot": 6, "source_s": [107.94, 115.85]}),  # earlier footage
    recut({"shot": 8, "source_s": [118.0, 130.0], "duration": 12.0}),              # overlaps verification
    recut({"shot": 6, "source_s": [113.0, 122.0]}),                                 # click cut out
    recut({"shot": 7, "source_s": [116.64, 124.64], "duration": 16.0}),            # 8 s freeze-frame
    recut({"shot": 7, "source_s": [116.64, 140.64], "duration": 16.0}),            # speed-up
    recut({"shot": 8, "source_s": [133.4, 150.0], "duration": 16.6}),              # beyond the recording
    recut({"shot": 6, "source_s": [107.94, 115.85]}),                               # changes total length
    recut({"shot": 6, "source_s": [107.94, 116.94]}, {"shot": 6, "source_s": [107.94, 116.94]}),  # duplicate
])
def test_misleading_recuts_are_refused(bad):
    with pytest.raises(SystemExit, match="recut refused"):
        editor.apply_recut(bad, SEG, editor.default_windows(EV, SEG), EV)
