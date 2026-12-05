"""Cut the raw demo footage onto the 2-minute script timeline (ffmpeg), with honest captions.

    python scripts/build_demo_video.py competition/video/take_<stamp>                 # silent draft + subtitles
    python scripts/build_demo_video.py competition/video/take_<stamp> --voice narration.m4a   # final with your voice

Input: the folder written by frontend/scripts/record-demo-video.mjs (raw.webm + events.json).
Output in the same folder: draft_cut.mp4 (silent, on-screen captions burned in), narration.srt (English subtitles of
the voice-over, timed to the cut), edit.json (every cut and speed change), and with --voice: final.mp4.

Honesty rules enforced here rather than left to the editor:
- footage whose incident is not a live Gemini run is refused (the demo must show the live agent);
- footage whose outcome is not VERIFIED is refused (the narration claims verification);
- the only speed change is the agent's waiting time in shot 3, and the caption states the real factor;
- every cut that removes time is captioned;
- a rehearsal take (approval clicked by the script) is stamped REHEARSAL on every frame.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "competition" / "DEMO_SCRIPT_2_MIN.md"
SHOTS = ROOT / "competition" / "DEMO_SHOT_LIST.md"
FONTS = [Path("C:/Windows/Fonts/segoeuib.ttf"), Path("C:/Windows/Fonts/arialbd.ttf"),
         Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")]


def sec(t: str) -> int:
    m, s = t.split(":")
    return int(m) * 60 + int(s)


def script_rows() -> list[tuple[int, int, str]]:
    rows = []
    for a, b, text in re.findall(r"^\| (\d+:\d\d)–(\d+:\d\d) \| [^|]+ \| (.+?) \|$", SCRIPT.read_text("utf-8"), re.M):
        rows.append((sec(a), sec(b), text.strip().strip('"')))
    if len(rows) != 8:
        sys.exit(f"expected 8 timed rows in {SCRIPT.name}, found {len(rows)}")
    return rows


def shot_captions() -> list[tuple[int, int, str]]:
    caps = []
    row = r"^\| \d+ \| (\d+:\d\d)–(\d+:\d\d) \| [^|]+ \| [^|]+ \| \"([^\"]+)\" \|"
    for a, b, cap in re.findall(row, SHOTS.read_text("utf-8"), re.M):
        caps.append((sec(a), sec(b), cap))
    return caps


def srt_time(t: float) -> str:
    ms = round(t * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def narration_srt(rows: list[tuple[int, int, str]]) -> str:
    """One cue per sentence, timed in proportion to its words inside the script row."""
    cues, n = [], 1
    for a, b, text in rows:
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", text) if s]
        words = [len(s.split()) for s in sentences]
        t = float(a)
        for s, w in zip(sentences, words, strict=True):
            d = (b - a) * w / sum(words)
            cues.append(f"{n}\n{srt_time(t)} --> {srt_time(t + d - 0.05)}\n{s}\n")
            n, t = n + 1, t + d
    return "\n".join(cues)


def default_windows(ev: dict, seg: list[float]) -> list[tuple[float, float]]:
    """Source window in raw.webm for each scripted shot; only shot 3 is sped up (agent waiting time).

    The approval shot ends 2.5 s after the click. When the reviewer approved quickly, its natural start would fall
    inside the repair shot and replay footage, so a window never starts before the previous one ends: the video then
    only ever moves forward through the recording.
    """
    src = [
        (ev["s1_new_incident"], ev["s1_new_incident"] + seg[0]),
        (ev["s2_create"], ev["s2_create"] + seg[1]),
        (ev["s3_investigation"], ev["s3_end"]),
        (ev["s4_root_cause"], ev["s4_root_cause"] + seg[3]),
        (ev["s5_repair"], ev["s5_repair"] + seg[4]),
        (ev["approved"] - (seg[5] - 2.5), ev["approved"] + 2.5),
        (ev["s7_verification"], ev["s7_verification"] + seg[6]),
        (ev["s8_eval"], ev["s8_eval"] + seg[7]),
    ]
    for i in range(1, len(src)):
        if i != 2 and src[i][0] < src[i - 1][1]:
            src[i] = (src[i - 1][1], src[i - 1][1] + seg[i])
    return src


def apply_recut(recut: dict, seg: list[float], src: list[tuple[float, float]], ev: dict,
                ) -> tuple[list[float], list[tuple[float, float]], list[float]]:
    """Move shot boundaries onto narration beats using other frames of the same recording.

    Each entry picks a new source window for one shot (1-based) at normal speed. Guard rails: never shot 3 (the only
    sped-up shot); windows inside the recording; every shot later in the recording than the one before it (nothing
    replayed or reordered); the approval shot must still contain the real click; at most 1 s of holding the last
    frame; and the total length is unchanged.
    """
    seg, src, hold = list(seg), list(src), [0.0] * len(seg)
    seen: set[int] = set()
    for item in recut.get("shots", []):
        i = int(item["shot"]) - 1
        s0, s1 = (float(x) for x in item["source_s"])
        d = float(item.get("duration", s1 - s0))
        if i == 2 or not 0 <= i < len(seg) or i in seen:
            sys.exit(f"recut refused: shot {i + 1} cannot be recut (shot 3 is the sped-up shot; one entry per shot)")
        if not (0 <= s0 < s1 <= ev["end"] + 0.05) or d < s1 - s0 - 1e-6 or d - (s1 - s0) > 1.0:
            sys.exit(f"recut refused: shot {i + 1} window {s0}-{s1} for {d}s (no speed-up, hold at most 1 s)")
        if i == 5 and not s0 < ev["approved"] < s1:
            sys.exit("recut refused: the approval shot must contain the real approval click")
        seg[i], src[i], hold[i] = d, (s0, s1), round(d - (s1 - s0), 3)
        seen.add(i)
    # Every shot must come later in the recording than the one before it: no replayed or reordered agent activity.
    if any(src[i][0] < src[i - 1][1] - 1e-6 for i in range(1, len(src))):
        sys.exit("recut refused: shots must stay in recording order without overlapping")
    if abs(sum(seg) - sum(float(b - a) for a, b, _ in script_rows())) > 1e-6:
        sys.exit(f"recut refused: total length {sum(seg):.2f}s differs from the script")
    return seg, src, hold


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # the speed caption uses ×
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("take", type=Path)
    ap.add_argument("--voice", type=Path, help="your recorded narration (m4a/wav/mp3), mixed into final.mp4")
    ap.add_argument("--recut", type=Path, help="JSON with per-shot source windows that land cuts on narration beats")
    ap.add_argument("--burn-subs", action="store_true", help="also burn the narration subtitles into the video")
    a = ap.parse_args()
    take = a.take.resolve()
    meta = json.loads((take / "events.json").read_text("utf-8"))
    ev = meta["events"]
    if meta.get("mode") != "live" or meta.get("provider") != "gemini":
        sys.exit(f"refused: incident {meta.get('incident')} ran mode={meta.get('mode')} "
                 f"provider={meta.get('provider')}; the demo must show a live Gemini run")
    if meta.get("outcome") != "VERIFIED":
        sys.exit(f"refused: outcome {meta.get('outcome')}, but the narration claims VERIFIED; record another take")
    # events.json is a local file; cross-check the claim with the server that ran the incident (reads are public).
    try:
        url = f"{meta['url'].rstrip('/')}/api/incidents/{meta['incident']}"
        with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 (https URL recorded by the recorder)
            server = json.load(r)
        if (server.get("mode"), server.get("provider")) != (meta["mode"], meta["provider"]):
            sys.exit(f"refused: the server reports mode={server.get('mode')} provider={server.get('provider')} "
                     f"for {meta['incident']}, which does not match events.json")
        print(f"server confirms {meta['incident']}: mode={server['mode']} provider={server['provider']} "
              f"calls={server.get('usage', {}).get('calls')} outcome={server.get('outcome')}")
    except (OSError, ValueError, KeyError) as e:
        print(f"note: could not re-check {meta.get('incident')} on the server ({type(e).__name__}); a restart of the "
              "free-tier demo wipes incidents. Keep raw.webm: the LIVE AI AGENT banner is in the footage.")
    if ev["approved"] < ev["s6_gate"]:
        sys.exit("refused: the approval was clicked before the approval shot; record another take")
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found on PATH")

    rows = script_rows()
    seg = [b - a for a, b, _ in rows]
    src = default_windows(ev, seg)
    script_starts = [float(r[0]) for r in rows]
    hold = [0.0] * 8
    recut = json.loads(a.recut.read_text("utf-8")) if a.recut else None
    if recut:
        seg, src, hold = apply_recut(recut, seg, src, ev)
    speed = max(1.0, (src[2][1] - src[2][0]) / seg[2])
    speed_label = f"{speed:.0f}×" if speed >= 1.95 else f"{speed:.1f}×"

    work = take / "_build"
    work.mkdir(exist_ok=True)
    font = next((f for f in FONTS if f.exists()), None)
    if not font:
        sys.exit("no usable font found (looked for Segoe UI Bold, Arial Bold, DejaVu Sans Bold)")
    shutil.copy(font, work / "font.ttf")

    starts = [round(sum(seg[:i]), 3) for i in range(8)]

    def moved(t0: float, t1: float) -> tuple[float, float]:
        """Script-time caption -> cut time, following its shot when a recut moved that shot's boundaries."""
        i = max(k for k in range(8) if script_starts[k] <= t0)
        end = starts[i] + seg[i]
        b = end if t1 >= script_starts[i] + (rows[i][1] - rows[i][0]) else min(t1 - script_starts[i] + starts[i], end)
        return round(t0 - script_starts[i] + starts[i], 3), round(b, 3)
    overlays: list[tuple[float, float, str, str]] = []  # (from, to, text, position)
    for a0, b0, cap in shot_captions():
        if speed > 1.05:
            cap = re.sub(r"Sped up \d+(\.\d+)?×", f"Sped up {speed_label}", cap)
        else:
            cap = re.sub(r"Sped up \d+(\.\d+)?× · ", "", cap)
        overlays.append((*moved(a0, b0), cap, "top"))
    date = meta["recorded_at"][:10]
    overlays.append((0, 5, f"IntegrationRescue · live Gemini run recorded {date} · {meta['incident']}", "lower"))
    # Caption every shot change that skips recorded time (a backward jump in the default approval window included).
    cut_labels = {5: "Cut: reviewer reading time shortened", 6: "Cut: waiting for verification", 7: "Cut: page loading"}
    for i in range(1, 8):
        if abs(src[i][0] - src[i - 1][1]) > 0.1:
            overlays.append((starts[i], starts[i] + 3, cut_labels.get(i, "Cut"), "corner"))
    if meta.get("approval") != "manual":
        overlays.append((0, sum(seg), "REHEARSAL · approval clicked by script · not for submission", "stamp"))

    pos = {
        "top": "x=(w-text_w)/2:y=28:fontsize=34:box=1:boxcolor=black@0.62:boxborderw=14",
        "lower": "x=60:y=h-300:fontsize=30:box=1:boxcolor=0x2b1a5a@0.85:boxborderw=14",
        "corner": "x=w-text_w-40:y=h-text_h-120:fontsize=26:box=1:boxcolor=black@0.62:boxborderw=10",
        "stamp": "x=w-text_w-30:y=100:fontsize=26:fontcolor=0xff5252:box=1:boxcolor=black@0.7:boxborderw=10",
    }
    graph = [f"[0:v]split=8{''.join(f'[v{i}]' for i in range(8))}"]
    for i, ((s0, s1), d) in enumerate(zip(src, seg, strict=True)):
        k = speed if i == 2 else 1.0
        graph.append(f"[v{i}]trim=start={s0:.3f}:end={s1 + 2:.3f},setpts=(PTS-STARTPTS)/{k:.4f},fps=30,"
                     f"scale=1920:1080,setsar=1,tpad=stop_mode=clone:stop_duration=3,trim=duration={d},"
                     f"setpts=PTS-STARTPTS[c{i}]")
    graph.append("".join(f"[c{i}]" for i in range(8)) + "concat=n=8:v=1:a=0[cat]")
    chain, last = [], "cat"
    for j, (t0, t1, text, where) in enumerate(overlays):
        (work / f"t{j}.txt").write_text(text, encoding="utf-8")
        color = "" if "fontcolor" in pos[where] else ":fontcolor=white"
        chain.append(f"[{last}]drawtext=fontfile=font.ttf:textfile=t{j}.txt{color}:{pos[where]}:"
                     f"enable='between(t,{t0},{t1})'[o{j}]")
        last = f"o{j}"
    (take / "narration.srt").write_text(narration_srt(rows), encoding="utf-8")
    if a.burn_subs:
        shutil.copy(take / "narration.srt", work / "narration.srt")
        chain.append(f"[{last}]subtitles=narration.srt:force_style='FontName=Segoe UI,FontSize=20,"
                     f"OutlineColour=&H80000000,BorderStyle=3,MarginV=36'[subs]")
        last = "subs"
    graph += chain

    draft = take / "draft_cut.mp4"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(take / "raw.webm"),
           "-filter_complex", ";".join(graph), "-map", f"[{last}]", "-an", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(draft)]
    subprocess.run(cmd, cwd=work, check=True)

    final = None
    if a.voice:
        final = take / "final.mp4"
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(draft), "-i", str(a.voice.resolve()),
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-af", "apad", "-t", f"{sum(seg):.3f}", str(final)], check=True)

    (take / "edit.json").write_text(json.dumps({
        "incident": meta["incident"], "mode": meta["mode"], "provider": meta["provider"], "outcome": meta["outcome"],
        "approval": meta.get("approval"), "length_s": round(sum(seg), 3), "investigation_speed": round(speed, 2),
        "segments": [{"script": f"{r[0]}-{r[1]}s", "cut_s": [starts[i], round(starts[i] + seg[i], 3)],
                      "source_s": [round(s0, 2), round(s1, 2)], "speed": round(speed if i == 2 else 1.0, 2),
                      **({"hold_last_frame_s": hold[i]} if hold[i] else {})}
                     for i, (r, (s0, s1)) in enumerate(zip(rows, src, strict=True))],
        **({"recut": recut} if recut else {}),
        "captions": [{"from": t0, "to": t1, "text": t} for t0, t1, t, _ in overlays],
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    # The narration names checks the agent usually makes; a live run may differ, and the voice-over must match it.
    tools = meta.get("tools", [])
    print(f"agent called ({len(tools)}): {' → '.join(tools)}")
    narrated = {"webhooks_list_deliveries": "Was the webhook lost?",
                "entitlements_processed_event": "Did the handler crash?",
                "repo_read_file": "it reads the integration code"}
    for tool, line in narrated.items():
        if tool not in tools:
            print(f"WARNING: the narration says \"{line}\" but this run never called {tool}: adapt that sentence")
    print(f"draft:     {draft}  ({sum(seg):.2f} s, investigation sped up {speed_label})")
    print(f"subtitles: {take / 'narration.srt'}")
    if final:
        print(f"final:     {final}")


if __name__ == "__main__":
    main()
