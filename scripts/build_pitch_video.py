"""Join the finished two-minute demo and your presentation recording into the six-minute pitch (ffmpeg).

    python scripts/build_pitch_video.py --demo competition/video/take_<stamp>/final.mp4 --talk <presentation.mp4>
        [--talk-from 1.5] [--talk-to 241.0] [--talk-srt talk_captions.srt] [--out competition/video/pitch_<stamp>]

Input: the demo cut (final.mp4, with narration_final.srt next to it if present) and the presentation recording
exported from PowerPoint (Slide Show > Record > Export > MP4, 1080p) or Clipchamp. --talk-from/--talk-to trim the
recording's own start and end (for example the second before you start speaking).
Output in --out: pitch_final.mp4 (1920x1080, 30 fps, AAC), pitch_captions.srt, pitch_edit.json.

What it does and refuses:
- the demo goes first, unchanged apart from format; the presentation follows with no other edit than the trims;
- the presentation's loudness is matched to the demo's (one gain plus a peak limiter), never sped up;
- a pitch longer than 6:00 is refused; above 5:55 it warns;
- captions: the demo's cues are copied exactly; the presentation's cues are a DRAFT, spread over your detected speech
  in proportion to the words of PITCH_SCRIPT_6_MIN.md. Correct them (or use YouTube's auto-captions) before upload.
  --talk-srt uses captions made for the recording instead (build_pitch_presentation.py writes them), shifted by the
  trim; the captions are also embedded as a subtitle track (players show them with CC; nothing is burned in).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "competition" / "PITCH_SCRIPT_6_MIN.md"
MAX_S, WARN_S = 360.0, 355.0
MAX_GAIN_DB = 12.0  # more than this would mostly amplify room noise: re-record closer to the microphone instead
FMT = "fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1"


def run(cmd: list[str]) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True)
    return float(out.stdout.strip())


def loudness(path: Path, start: float = 0.0, end: float | None = None) -> float:
    trim = ["-ss", f"{start:.3f}"] + (["-to", f"{end:.3f}"] if end else [])
    err = run(["ffmpeg", "-hide_banner", "-nostats", *trim, "-i", str(path), "-vn",
               "-af", "ebur128=framelog=quiet", "-f", "null", "-"])
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])


def speech_span(path: Path, start: float, end: float) -> tuple[float, float]:
    """First and last moment of speech in the trimmed recording (seconds from the trim start)."""
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(path),
               "-vn", "-af", "silencedetect=noise=-38dB:d=0.4", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    length = end - start
    first = ends[0] if starts and starts[0] <= 0.05 and ends else 0.0
    # A trailing silence either has no silence_end or one at the very end of the stream (ffmpeg version dependent).
    trailing = starts and (len(ends) < len(starts) or ends[-1] >= length - 0.15)
    last = starts[-1] if trailing and starts[-1] > first else length
    if last - first < 1.0:  # no speech found above the threshold: spread the draft over the whole recording
        return 0.0, length
    return max(0.0, first), min(length, last)


def check_length(total: float) -> str | None:
    if total > MAX_S:
        sys.exit(f"refused: the pitch would be {total:.1f} s, over the 6:00 limit; trim the presentation "
                 "(PITCH_TIMING.md lists what to cut) rather than speeding it up")
    return f"WARNING: {total:.1f} s is above the 5:55 target" if total > WARN_S else None


def script_sentences() -> list[str]:
    """Presentation narration as spoken today (fallback sentences, no markers), one entry per sentence."""
    text = []
    for cell in re.findall(r"^\| \d+:\d\d–\d+:\d\d \| [^|]+ \| (.+) \|$", SCRIPT.read_text("utf-8"), re.M):
        for q in re.findall(r'"([^"]+)"', cell):
            q = re.sub(r"⚠ \[Fallback: ([^\]]+)\]", r"\1", q).replace("🔗 ", "")
            text += [s for s in re.split(r"(?<=[.!?])\s+", q.strip()) if s]
    return text


def srt_time(t: float) -> str:
    ms = round(t * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def talk_cues(sentences: list[str], t0: float, t1: float) -> list[tuple[float, float, str]]:
    """Draft cues: each sentence gets a share of the speech span proportional to its words."""
    words = [len(s.split()) for s in sentences]
    cues, t = [], t0
    for s, w in zip(sentences, words, strict=True):
        d = (t1 - t0) * w / sum(words)
        cues.append((t, t + d - 0.05, s))
        t += d
    return cues


def read_srt(path: Path) -> list[tuple[float, float, str]]:
    sec = lambda x: int(x[:2]) * 3600 + int(x[3:5]) * 60 + float(x[6:].replace(",", "."))  # noqa: E731
    cues = []
    for block in path.read_text("utf-8").strip().split("\n\n"):
        lines = block.splitlines()
        a, b = lines[1].split(" --> ")
        cues.append((sec(a), sec(b), "\n".join(lines[2:])))
    return cues


def embed_captions(video: Path, srt: Path) -> None:
    """Add the captions as a selectable subtitle track (stream copy: picture and sound are not re-encoded)."""
    tmp = video.with_name(video.stem + ".subs.mp4")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video), "-i", str(srt), "-map", "0",
         "-map", "1", "-c", "copy", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-movflags", "+faststart",
         str(tmp)])
    tmp.replace(video)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--demo", type=Path, required=True, help="the finished demo cut (final.mp4)")
    ap.add_argument("--talk", type=Path, required=True, help="your presentation recording (mp4)")
    ap.add_argument("--talk-from", type=float, default=0.0, help="seconds to skip at the start of the recording")
    ap.add_argument("--talk-to", type=float, help="end of the recording to keep (seconds)")
    ap.add_argument("--talk-srt", type=Path, help="captions for the recording (seconds from its start)")
    ap.add_argument("--out", type=Path, help="output folder (default competition/video/pitch_<date-time>)")
    a = ap.parse_args()
    demo, talk = a.demo.resolve(), a.talk.resolve()
    d_demo, d_talk_full = duration(demo), duration(talk)
    t_from, t_to = a.talk_from, min(a.talk_to or d_talk_full, d_talk_full)
    if not 0 <= t_from < t_to:
        sys.exit("refused: --talk-from must be before --talk-to")
    total = d_demo + (t_to - t_from)
    warning = check_length(total)
    out = (a.out or ROOT / "competition" / "video" / f"pitch_{datetime.now():%Y-%m-%dT%H-%M-%S}").resolve()
    out.mkdir(parents=True, exist_ok=True)

    l_demo, l_talk = loudness(demo), loudness(talk, t_from, t_to)
    gain = round(min(l_demo - l_talk, MAX_GAIN_DB), 2)
    if l_demo - l_talk > MAX_GAIN_DB:
        print(f"WARNING: the presentation is {l_demo - l_talk:.1f} dB quieter than the demo; raised by "
              f"{MAX_GAIN_DB} dB only. Record closer to the microphone or raise the input level.")
    graph = (f"[0:v]{FMT}[v0];[1:v]trim=start={t_from:.3f}:end={t_to:.3f},setpts=PTS-STARTPTS,{FMT}[v1];"
             "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];"
             f"[1:a]atrim=start={t_from:.3f}:end={t_to:.3f},asetpts=PTS-STARTPTS,volume={gain}dB,"
             "alimiter=limit=0.8414:level=disabled,aformat=sample_rates=48000:channel_layouts=stereo[a1];"
             "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
    final = out / "pitch_final.mp4"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(demo), "-i", str(talk),
         "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(final)])

    demo_srt = demo.parent / "narration_final.srt"
    cues = read_srt(demo_srt) if demo_srt.exists() else []
    if a.talk_srt:
        talk_part = [(x - t_from, y - t_from, s) for x, y, s in read_srt(a.talk_srt.resolve()) if y > t_from]
        talk_note = f"from {a.talk_srt.name}, shifted by the trim"
    else:
        s0, s1 = speech_span(talk, t_from, t_to)
        talk_part = talk_cues(script_sentences(), s0, s1)
        talk_note = "DRAFT, proportional to script words; correct before upload"
    cues += [(d_demo + max(x, 0.0), d_demo + y, s) for x, y, s in talk_part if x < t_to - t_from]
    srt = out / "pitch_captions.srt"
    srt.write_text(
        "\n".join(f"{i}\n{srt_time(x)} --> {srt_time(y)}\n{s}\n" for i, (x, y, s) in enumerate(cues, 1)),
        encoding="utf-8")
    embed_captions(final, srt)
    (out / "pitch_edit.json").write_text(json.dumps({
        "demo": str(demo), "talk": str(talk), "demo_s": round(d_demo, 3), "talk_trim_s": [t_from, round(t_to, 3)],
        "talk_gain_db": gain, "demo_lufs": l_demo, "talk_lufs_before": l_talk, "length_s": round(duration(final), 3),
        "captions": {"demo": "copied from narration_final.srt" if demo_srt.exists() else "none found",
                     "presentation": talk_note, "embedded": "mov_text subtitle track (English)"},
    }, indent=2) + "\n", encoding="utf-8")
    print(f"pitch:     {final}  ({duration(final):.1f} s; demo {d_demo:.1f} s + presentation {t_to - t_from:.1f} s)")
    print(f"loudness:  demo {l_demo} LUFS, presentation {l_talk} LUFS -> gain {gain:+} dB")
    print(f"captions:  {srt} ({'from --talk-srt' if a.talk_srt else 'presentation part is a draft'}; also embedded)")
    if warning:
        print(warning)
    print("Check before upload: your face is visible from the end of the demo to the end; no other window or "
          "notification is on screen; captions corrected.")


if __name__ == "__main__":
    main()
