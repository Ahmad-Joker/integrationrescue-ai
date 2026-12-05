"""Turn narration into the presentation part of the pitch: V2 slides synchronised to speech, with captions (ffmpeg).

Two sources of narration:

    # 1. Your own one-take camera recording (from scripts/pitch_recorder.py, or any mp4/webm with sound):
    python scripts/build_pitch_presentation.py camera --recording competition/video/pitch_talk_<stamp>.webm
        [--from 1.2] [--to 236.0] [--timings slide_timings.json]

    # 2. A SYNTHETIC-VOICE PREVIEW for timing review only (Windows' offline voices, no cost, no network):
    python scripts/build_pitch_presentation.py synthetic [--rate 2]

Output folder (default competition/video/presentation_<mode>_<date-time>/): talk.mp4 (1920x1080, 30 fps),
talk_captions.srt, slide_timings.json. Join it to the demo with `./scripts/dev.ps1 pitch-cut --demo ... --talk
talk.mp4 --talk-srt talk_captions.srt`.

Rules this script keeps:
- camera: your audio is used exactly as recorded (no cuts, no speed change, no reordering), so the meaning of your
  words cannot change; only the slide timing and captions are derived from it. Slide changes are placed in the pauses
  closest to where the script's word counts put them; correct them by editing slide_timings.json and passing it back
  with --timings. Captions are a draft (proportional to the script inside each slide) until you have checked them.
- synthetic: every frame carries a burned-in "SYNTHETIC VOICE PREVIEW - not Ahmad's voice" band, and the output
  folder and file names say so. It is for reviewing timing and slide sync; never submit it as the founder speaking.
- the slides are the rendered approved deck (competition/championship_v2_preview/slideNN.png), unchanged; the camera
  picture sits in a column beside the slide so it never covers slide content.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "competition" / "PITCH_SCRIPT_6_MIN.md"
SLIDES = ROOT / "competition" / "championship_v2_preview"
SPLIT_5_6 = "Then a separate verifier"
INK = (16, 24, 32)
LABEL = "SYNTHETIC VOICE PREVIEW  ·  not Ahmad's voice  ·  for timing and slide-sync review only"
FONT = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeuib.ttf"
VOICE = "Microsoft Hazel Desktop"  # a voice clearly unlike the founder's; the preview is labelled anyway
LEAD, SENTENCE_GAP, SLIDE_GAP = 0.5, 0.30, 0.80  # seconds of silence in the synthetic preview
CAPTION_CHARS, CAPTION_LINES = 44, 2

SAPI = r"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice($env:IR_VOICE); $s.Rate = [int]$env:IR_RATE
$lines = Get-Content -LiteralPath $env:IR_SENTENCES -Encoding UTF8
for ($i = 0; $i -lt $lines.Count; $i++) {
  $s.SetOutputToWaveFile((Join-Path $env:IR_OUT ("s{0:D3}.wav" -f $i))); $s.Speak($lines[$i]); $s.SetOutputToNull()
}
"""


# ---------------------------------------------------------------- script ------------------------------------------
def segments() -> list[tuple[int, list[str]]]:
    """(V2 slide number, sentences) in speaking order, from the narration table of PITCH_SCRIPT_6_MIN.md."""
    out: list[tuple[int, str]] = []
    pattern = r"^\| \d+:\d\d–\d+:\d\d \| (\d+)(?:–(\d+))? [^|]+ \| (.+) \|$"
    for first, last, cell in re.findall(pattern, SCRIPT.read_text("utf-8"), re.M):
        text = " ".join(re.findall(r'"([^"]+)"', cell)).replace("🔗 ", "").strip()
        if last:  # one narration row over slides 5 and 6
            i = text.index(SPLIT_5_6)
            out += [(int(first), text[:i].strip()), (int(last), text[i:].strip())]
        else:
            out.append((int(first), text))
    return [(n, [s for s in re.split(r"(?<=[.!?])\s+", t) if s]) for n, t in out]


def words(text: str) -> int:
    return len(text.split())


# ---------------------------------------------------------------- captions ----------------------------------------
def wrap(text: str, width: int = CAPTION_CHARS) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + ([cur] if cur else [])


def caption_cues(sentence: str, start: float, end: float) -> list[tuple[float, float, str]]:
    """One sentence -> cues of at most two lines each, timed in proportion to their characters."""
    lines = wrap(sentence)
    chunks = [lines[i:i + CAPTION_LINES] for i in range(0, len(lines), CAPTION_LINES)]
    total = sum(len(" ".join(c)) for c in chunks)
    cues, t = [], start
    for c in chunks:
        d = (end - start) * len(" ".join(c)) / total
        cues.append((t, t + d, "\n".join(c)))
        t += d
    return cues


def srt_time(t: float) -> str:
    ms = round(max(t, 0.0) * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(path: Path, cues: list[tuple[float, float, str]]) -> None:
    path.write_text("\n".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues, 1)),
                    encoding="utf-8")


# ---------------------------------------------------------------- timing from a recording -------------------------
def run(cmd: list[str]) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         check=True, capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:  # browser (MediaRecorder) webm files carry no duration in the header: decode to measure
        err = run(["ffmpeg", "-hide_banner", "-i", str(path), "-map", "0:a:0", "-f", "null", "-"])
        h, m, sec = re.findall(r"time=(\d+):(\d+):([\d.]+)", err)[-1]
        return int(h) * 3600 + int(m) * 60 + float(sec)


def silences(path: Path, start: float, end: float) -> list[tuple[float, float]]:
    """Pauses (seconds from the trim start) where a slide change will not cut into a word."""
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(path),
               "-vn", "-af", "silencedetect=noise=-35dB:d=0.3", "-f", "null", "-"])
    s = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    e = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return [(a, e[i] if i < len(e) else end - start) for i, a in enumerate(s)]


def speech_span(pauses: list[tuple[float, float]], length: float) -> tuple[float, float]:
    first = pauses[0][1] if pauses and pauses[0][0] <= 0.05 else 0.0
    last = pauses[-1][0] if pauses and pauses[-1][1] >= length - 0.15 and pauses[-1][0] > first else length
    return (first, last) if last - first > 1.0 else (0.0, length)


def plan_boundaries(counts: list[int], span: tuple[float, float], pauses: list[tuple[float, float]],
                    reach: float = 6.0) -> list[float]:
    """Start time of every segment, placed in a pause near where the script's word counts put it.

    Each guess is re-proportioned from the previous change (so one early or late change does not drift the rest),
    and longer pauses win over closer ones: people pause longer between slides than between sentences."""
    t0, t1 = span
    starts = [0.0]
    cands = [((a + b) / 2, b - a) for a, b in pauses if t0 < (a + b) / 2 < t1]
    prev = t0
    for i, c in enumerate(counts[:-1]):
        guess = prev + (t1 - prev) * c / sum(counts[i:])
        near = [(m, d) for m, d in cands if abs(m - guess) <= reach and m > starts[-1] + 1.0]
        best = min(near, key=lambda md: abs(md[0] - guess) - 4.0 * md[1])[0] if near else guess
        starts.append(best)
        prev = best
    return starts


# ---------------------------------------------------------------- timing from a transcript ----------------------
def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def transcribe(rec: Path, out: Path) -> Path:
    """Word timestamps for the recording with a local model (faster-whisper); the audio never leaves the computer."""
    import numpy as np
    from faster_whisper import WhisperModel

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(rec), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    model = WhisperModel("base.en", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio, word_timestamps=True, beam_size=5,
                               initial_prompt="IntegrationRescue, Gemini, webhook, AAST, Ahmad Essam Abdelaziz, SaaS.")
    text, ws = [], []
    for sg in segs:
        text.append(sg.text.strip())
        ws += [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for w in sg.words]
    path = out / "transcript.json"
    path.write_text(json.dumps({"model": "faster-whisper base.en (local)", "text": " ".join(text), "words": ws},
                               indent=0), encoding="utf-8")
    return path


def align(segs: list[tuple[int, list[str]]], heard: list[dict]) -> list[list[tuple[float, float]]]:
    """(start, end) of every script word, from the recogniser's words.

    The script is matched to what was heard (difflib); a script word the recogniser missed or misheard gets a time
    interpolated between its matched neighbours, so captions follow the speech even where the transcript is noisy."""
    from difflib import SequenceMatcher

    script = [w for _, ss in segs for sent in ss for w in sent.split()]
    a, b = [norm(w) for w in script], [norm(w["w"]) for w in heard]
    times: list[tuple[float, float] | None] = [None] * len(script)
    for blk in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            h = heard[blk.b + k]
            times[blk.a + k] = (h["s"], h["e"])
    known = [i for i, t in enumerate(times) if t]
    if not known:
        sys.exit("refused: the transcript does not match the script at all")
    for i, t in enumerate(times):
        if t is None:
            lo = max((k for k in known if k < i), default=None)
            hi = min((k for k in known if k > i), default=None)
            if lo is None:
                times[i] = (times[hi][0], times[hi][0])
            elif hi is None:
                times[i] = (times[lo][1], times[lo][1])
            else:
                f = (i - lo) / (hi - lo)
                x = times[lo][1] + f * (times[hi][0] - times[lo][1])
                times[i] = (x, x)
    out, k = [], 0
    for _, ss in segs:
        for sent in ss:
            n = len(sent.split())
            out.append(times[k:k + n])
            k += n
    return out


def matched_share(segs: list[tuple[int, list[str]]], heard: list[dict]) -> float:
    from difflib import SequenceMatcher

    a = [norm(w) for _, ss in segs for sent in ss for w in sent.split()]
    return SequenceMatcher(None, a, [norm(w["w"]) for w in heard], autojunk=False).ratio()


def phrase_cues(sentence: str, wt: list[tuple[float, float]], shift: float) -> list[tuple[float, float, str]]:
    """Two-line cues of whole phrases, each starting on its first word and ending on its last."""
    toks = sentence.split()
    # Balanced chunks: as many cues as two-line limits need, split near equal length, preferring a break after a
    # comma, so no cue is a lone trailing word.
    n = -(-len(wrap(sentence)) // CAPTION_LINES)
    while True:
        target, chunks, cur = len(sentence) / n, [], []
        for i in range(len(toks)):
            cur.append(i)
            size = len(" ".join(toks[j] for j in cur))
            rest = len(toks) - i - 1
            if len(chunks) < n - 1 and rest and (size >= target or (toks[i].endswith(",") and size >= 0.6 * target)):
                chunks.append(cur)
                cur = []
        chunks.append(cur)
        if all(len(wrap(" ".join(toks[j] for j in c))) <= CAPTION_LINES for c in chunks) or n > len(toks):
            break
        n += 1
    return [(wt[c[0]][0] - shift, wt[c[-1]][1] - shift, "\n".join(wrap(" ".join(toks[j] for j in c)))) for c in chunks]


def tidy(cues: list[tuple[float, float, str]], min_len: float = 1.2) -> list[tuple[float, float, str]]:
    """No flashes: every cue stays up at least min_len (borrowing silence after it), and cues never overlap."""
    out = []
    for i, (a, b, t) in enumerate(cues):
        nxt = cues[i + 1][0] if i + 1 < len(cues) else b + min_len
        b = min(max(b + 0.25, a + min_len), nxt - 0.05) if nxt - 0.05 > a else b
        out.append((a, max(b, a + 0.3), t))
    return out


# ---------------------------------------------------------------- video ----------------------------------------
def slide_png(n: int) -> Path:
    p = SLIDES / f"slide{n:02d}.png"
    if not p.exists():
        sys.exit(f"missing {p}: render the V2 deck first (see competition/CHAMPIONSHIP_V2_NOTES.md)")
    return p


def labelled_slides(nums: list[int], tmp: Path) -> dict[int, Path]:
    """Copies of the slides with the synthetic-voice band burned in (the originals stay untouched)."""
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype(str(FONT), 26)
    out = {}
    for n in sorted(set(nums)):
        im = Image.open(slide_png(n)).convert("RGB")
        d = ImageDraw.Draw(im)
        w = d.textlength(LABEL, font=font)
        d.rectangle([0, 0, im.width, 46], fill=(232, 75, 75))
        d.text(((im.width - w) / 2, 7), LABEL, font=font, fill=(255, 255, 255))
        out[n] = tmp / f"labelled{n:02d}.png"
        im.save(out[n])
    return out


def concat_list(path: Path, timeline: list[tuple[Path, float]]) -> None:
    lines = []
    for png, d in timeline:
        lines += [f"file '{png.as_posix()}'", f"duration {d:.3f}"]
    lines.append(f"file '{timeline[-1][0].as_posix()}'")  # the concat demuxer ignores the last duration otherwise
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def encode(cmd_inputs: list[str], graph: str, out: Path, length: float) -> None:
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *cmd_inputs, "-filter_complex", graph,
         "-map", "[v]", "-map", "[a]", "-t", f"{length:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart",
         str(out)])


# ---------------------------------------------------------------- modes ----------------------------------------
def synthetic(out: Path, rate: int) -> dict:
    segs = segments()
    flat = [s for _, ss in segs for s in ss]
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "sentences.txt").write_text("\n".join(flat) + "\n", encoding="utf-8-sig")
        env = {**os.environ, "IR_VOICE": VOICE, "IR_RATE": str(rate), "IR_SENTENCES": str(tmp / "sentences.txt"),
               "IR_OUT": str(tmp)}
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", SAPI], check=True, env=env)
        clips = [tmp / f"s{i:03d}.wav" for i in range(len(flat))]
        with wave.open(str(clips[0])) as w:
            params = w.getparams()
        bps = params.sampwidth * params.nchannels * params.framerate

        def silence(sec: float) -> bytes:
            return b"\x00" * (round(sec * params.framerate) * params.sampwidth * params.nchannels)

        audio, cues, starts, t, k = [silence(LEAD)], [], [], LEAD, 0
        for si, (_, ss) in enumerate(segs):
            if si:
                audio.append(silence(SLIDE_GAP))
                t += SLIDE_GAP
            starts.append(0.0 if si == 0 else t - SLIDE_GAP / 2)  # change slides in the middle of the pause
            for j, s in enumerate(ss):
                if j:
                    audio.append(silence(SENTENCE_GAP))
                    t += SENTENCE_GAP
                with wave.open(str(clips[k])) as w:
                    data = w.readframes(w.getnframes())
                audio.append(data)
                cues += caption_cues(s, t, t + len(data) / bps)
                t += len(data) / bps
                k += 1
        audio.append(silence(0.8))
        length = t + 0.8
        wav = tmp / "narration.wav"
        with wave.open(str(wav), "wb") as w:
            w.setparams(params)
            w.writeframes(b"".join(audio))
        nums = [n for n, _ in segs]
        pngs = labelled_slides(nums, tmp)
        timeline = [(pngs[n], (starts[i + 1] if i + 1 < len(starts) else length) - starts[i])
                    for i, n in enumerate(nums)]
        concat_list(tmp / "slides.txt", timeline)
        encode(["-f", "concat", "-safe", "0", "-i", str(tmp / "slides.txt"), "-i", str(wav)],
               "[0:v]fps=30,format=yuv420p[v];[1:a]aformat=channel_layouts=stereo[a]", out / "talk.mp4", length)
    write_srt(out / "talk_captions.srt", cues)
    return {"mode": "synthetic", "voice": f"{VOICE} (Windows SAPI, offline), rate {rate}",
            "label": LABEL, "length_s": round(length, 3), "words": sum(words(s) for s in flat),
            "slides": [{"v2_slide": n, "start_s": round(s, 3)} for n, s in zip(nums, starts, strict=True)]}


def camera(out: Path, rec: Path, t_from: float, t_to: float | None, timings: Path | None,
           transcript: Path | None = None, use_asr: bool = True) -> dict:
    segs = segments()
    nums = [n for n, _ in segs]
    full = duration(rec)
    heard: list[dict] = []
    if transcript is None and use_asr:
        try:
            transcript = transcribe(rec, out)
        except ImportError:
            print("faster-whisper not installed: slide timing falls back to pauses and word counts")
    if transcript:
        heard = json.loads(transcript.read_text("utf-8"))["words"]
    if t_from == 0.0 and t_to is None:  # auto-trim: keep 0.6 s before the first word and 0.8 s after the last
        f0, f1 = (heard[0]["s"], heard[-1]["e"]) if heard else speech_span(silences(rec, 0.0, full), full)
        t_from, t_to = max(0.0, f0 - 0.6), min(full, f1 + 0.8)
    end = min(t_to or full, full)
    if not 0 <= t_from < end:
        sys.exit("refused: --from must be before --to")
    length = end - t_from
    pauses = silences(rec, t_from, end)
    span = speech_span(pauses, length)
    if timings:
        starts = [float(x["start_s"]) for x in json.loads(timings.read_text("utf-8"))["slides"]]
        if len(starts) != len(segs) or starts != sorted(starts):
            sys.exit(f"refused: {timings} must list {len(segs)} increasing start times")
        source = f"edited: {timings}"
    elif heard:
        wt = align(segs, heard)
        firsts, lasts, k = [], [], 0
        for _, ss in segs:
            firsts.append(wt[k][0][0] - t_from)
            lasts.append(wt[k + len(ss) - 1][-1][1] - t_from)
            k += len(ss)
        # change slides in the gap between the last word of one slide and the first word of the next
        starts = [0.0] + [(lasts[i] + firsts[i + 1]) / 2 for i in range(len(segs) - 1)]
        source = f"transcript: slide changes between the actual words ({transcript.name})"
    else:
        starts = plan_boundaries([sum(words(s) for s in ss) for _, ss in segs], span, pauses)
        source = "automatic: script word counts snapped to the nearest pause; check and edit if a change is late"
    cues = []
    if heard:
        wt = align(segs, heard)
        k = 0
        for _, ss in segs:
            for s in ss:
                cues += phrase_cues(s, wt[k], t_from)
                k += 1
        cues = tidy(cues)
        caption_note = ("script text timed to the recognised words; where you departed from the script the caption "
                        "still shows the script wording, so read them once")
    else:
        bounds = [*starts[1:], span[1]]
        for (_, ss), a, b in zip(segs, [max(starts[0], span[0]), *starts[1:]], bounds, strict=True):
            total, t = sum(words(s) for s in ss), a
            for s in ss:
                d = (b - a) * words(s) / total
                cues += caption_cues(s, t, t + d - 0.05)
                t += d
        caption_note = "DRAFT: proportional to the script inside each slide; check against what you said"
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        timeline = [(slide_png(n), (starts[i + 1] if i + 1 < len(starts) else length) - starts[i])
                    for i, n in enumerate(nums)]
        concat_list(tmp / "slides.txt", timeline)
        # Side-by-side: slide 1440x810 on the left, a 3:4 crop of the camera on the right; nothing covers the slide.
        graph = (f"color=c=0x{INK[0]:02x}{INK[1]:02x}{INK[2]:02x}:s=1920x1080:r=30[bg];"
                 "[0:v]fps=30,scale=1440:810,setsar=1[s];"
                 f"[1:v]trim=start={t_from:.3f}:end={end:.3f},setpts=PTS-STARTPTS,fps=30,"
                 # zoom slightly and keep the lower part of the frame: webcams usually sit above eye level
                 "scale=-2:720,crop=432:576:(iw-432)/2:ih-576,setsar=1[c];"
                 "[bg][s]overlay=24:135:shortest=0[b1];[b1][c]overlay=1476:252,format=yuv420p[v];"
                 f"[1:a]atrim=start={t_from:.3f}:end={end:.3f},asetpts=PTS-STARTPTS,"
                 "aformat=sample_rates=48000:channel_layouts=stereo[a]")
        encode(["-f", "concat", "-safe", "0", "-i", str(tmp / "slides.txt"), "-i", str(rec)], graph,
               out / "talk.mp4", length)
    write_srt(out / "talk_captions.srt", cues)
    return {"mode": "camera", "recording": str(rec), "trim_s": [t_from, round(end, 3)], "length_s": round(length, 3),
            "audio": "unchanged from the recording (no cuts, no speed change)", "timing_source": source,
            "captions": caption_note,
            "script_match": round(matched_share(segs, heard), 3) if heard else None,
            "speech_span_s": [round(x, 3) for x in span],
            "slides": [{"v2_slide": n, "start_s": round(s, 3)} for n, s in zip(nums, starts, strict=True)]}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("synthetic", help="labelled synthetic-voice preview for timing review")
    s.add_argument("--rate", type=int, default=2,
                   help="Windows voice rate, -10..10 (default 2: about 150 wpm, 3:50 with pauses)")
    c = sub.add_parser("camera", help="your own recording, slides synchronised to it")
    c.add_argument("--recording", type=Path, required=True)
    c.add_argument("--from", dest="t_from", type=float, default=0.0,
                   help="seconds to skip at the start (default: trimmed to your first word automatically)")
    c.add_argument("--to", dest="t_to", type=float,
                   help="end of the recording to keep (default: just after your last word)")
    c.add_argument("--timings", type=Path, help="edited slide_timings.json to use instead of automatic timing")
    c.add_argument("--transcript", type=Path, help="transcript.json from an earlier run (skips transcription)")
    c.add_argument("--no-asr", action="store_true", help="do not transcribe; time slides from pauses only")
    for p in (s, c):
        p.add_argument("--out", type=Path, help="output folder")
    a = ap.parse_args()
    stamp = f"{datetime.now():%Y-%m-%dT%H-%M-%S}"
    name = "PREVIEW_synthetic_voice" if a.mode == "synthetic" else "presentation_camera"
    out = (a.out or ROOT / "competition" / "video" / f"{name}_{stamp}").resolve()
    out.mkdir(parents=True, exist_ok=True)
    info = synthetic(out, a.rate) if a.mode == "synthetic" else camera(
        out, a.recording.resolve(), a.t_from, a.t_to, a.timings and a.timings.resolve(),
        a.transcript and a.transcript.resolve(), not a.no_asr)
    (out / "slide_timings.json").write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"talk:      {out / 'talk.mp4'}  ({info['length_s']:.1f} s)")
    print(f"captions:  {out / 'talk_captions.srt'}")
    print(f"timings:   {out / 'slide_timings.json'}")
    for x in info["slides"]:
        print(f"  slide {x['v2_slide']:>2} from {x['start_s']:7.2f} s")


if __name__ == "__main__":
    main()
