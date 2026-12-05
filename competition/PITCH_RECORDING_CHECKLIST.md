# Pitch recording checklist (six minutes, face visible)

The pitch is the finished two-minute demo (`competition/video/take_2026-12-05T00-49-52/final.mp4`, 1:52) followed by
about four minutes of you presenting the slides on camera. Everything except your recording is prepared:

| Ready | File / command |
|---|---|
| Narration for the approved V2 deck, timed after the 1:52 demo (538 words: speech ends about 5:43 at 140 wpm, 5:50–5:55 with pauses) | `PITCH_SCRIPT_6_MIN.md`, `PITCH_TIMING.md` |
| **Teleprompter deck (use this one):** 12 slides of the approved `IntegrationRescue_Championship_V2.pptx` (V2 slides 2–6 and 9–15), unchanged (checked pixel-identical), in pitch order, with exactly what to say on each slide in the speaker notes | **`IntegrationRescue_Pitch_Recording_V2.pptx`** (rebuild: `python scripts/build_pitch_recording_deck.py --deck competition/IntegrationRescue_Championship_V2.pptx --out competition/IntegrationRescue_Pitch_Recording_V2.pptx`). The older `IntegrationRescue_Pitch_Recording.pptx` is the superseded V1 deck. |
| Joining demo + presentation, loudness matched, 6:00 limit enforced, captions embedded as a subtitle track | `./scripts/dev.ps1 pitch-cut --demo <final.mp4> --talk <recording.mp4> [--talk-srt <captions.srt>]` |
| **One-take camera recorder (simplest):** camera preview beside the scrolling final script; you only speak. On Stop it saves the take and builds the whole pitch: V2 slides synced to your speech, your camera beside each slide, your audio unchanged, demo joined | `./scripts/dev.ps1 pitch-record` (`scripts/pitch_recorder.py`, `scripts/build_pitch_presentation.py`) |
| Synthetic-voice preview for timing review only (Windows offline voice, red "SYNTHETIC VOICE PREVIEW — not Ahmad's voice" band on every presentation frame). Never submit it | `./scripts/dev.ps1 pitch-preview` → `competition/video/PREVIEW_synthetic_voice_<stamp>/` |

## 0. Before recording (once)
- [ ] Approve the demo video (USER_ACTIONS A6). The pitch reuses it unchanged.
- [ ] The V2 deck has no placeholders: the QR code is built in, and the photo and email are left out on purpose. Any
      change goes into `scripts/build_championship_deck_v2.py`; then rebuild V2 and the V2 recording deck
      (`CHAMPIONSHIP_V2_NOTES.md`).
- [ ] Open https://integrationrescue-demo.onrender.com the same day, so the 🔗 line ("Judges can try the live demo") is true.
- [ ] Three timed rehearsals with the teleprompter deck at your natural pace (target 3:50–4:00 of speaking).

## 1. Record the presentation: one-take camera recorder (recommended)
1. Camera at eye level, face lit from the front, plain background; quiet room. Close notifications.
2. Run `./scripts/dev.ps1 pitch-record`. Your browser opens http://127.0.0.1:8765 (local only); allow the camera and
   microphone, pick them in the two lists, and watch the level bar move when you speak.
3. Press **● Record**. After 3-2-1 the script scrolls at 140 wpm; read it to the camera. `Space` pauses the scroll,
   `←`/`→` jump a sentence, `↑`/`↓` change speed. The timer turns amber at 3:55 and red at 4:08 (the 6:00 limit).
4. After "Thank you." pause one second and press **■ Stop**. The take is saved as
   `competition/video/pitch_talk_<date-time>.webm` (earlier takes are kept) and the page builds
   `competition/video/pitch_<date-time>/pitch_final.mp4`. Not happy? Press **Record again**.
5. Slide changes are placed in your pauses automatically. If one is late, edit
   `presentation_camera_<date-time>/slide_timings.json` and rebuild:
   `python scripts/build_pitch_presentation.py camera --recording <take.webm> --timings <slide_timings.json>`, then
   pitch-cut with `--talk-srt`.

## 1b. Alternative: PowerPoint Record (PowerPoint 365 is installed)
1. Camera at eye level, face lit from the front, plain background; headset or external microphone; quiet room.
   **Test first:** in the recording window, record slide 1 for 10 seconds (say the first sentence), press stop, play it
   back with **Replay**, check face, framing and sound, then **Clear → Clear Recordings on All Slides** before the
   real take.
2. Open `competition/IntegrationRescue_Pitch_Recording_V2.pptx`, then **Record → From Beginning**.
3. In the recording window: camera **on** (your face appears as a cameo on every slide), microphone selected, and the
   view set to **Teleprompter**, which shows the notes (what to say) beside the camera.
4. Press record, wait one second, and start on the first slide (V2 slide 2): "What you just saw is a failure the
   dashboards didn't flag…".
   Change slides as the notes end. Speak to the lens; pause after each number on slide 9.
5. Stop after "Thank you." Re-record a single slide if one goes wrong (PowerPoint keeps the others).
6. **File → Export → Create a Video → Full HD (1080p) → Use Recorded Timings and Narrations → Create Video.**
   Save it as `competition/video/pitch_talk.mp4` (the `competition/video/` folder is gitignored).

Alternative: **Clipchamp** (built into Windows 11) → Record → **Screen and camera**, while the slideshow runs full
screen, with the teleprompter notes on a second screen or printed. Export at 1080p.

## 2. Join it with the demo
```powershell
./scripts/dev.ps1 pitch-cut --demo competition/video/take_2026-12-05T00-49-52/final.mp4 --talk competition/video/pitch_talk.mp4
```
Use `--talk-from <seconds>` / `--talk-to <seconds>` to trim silence at the very start or end of your recording; no other
edits are made. The tool matches your loudness to the demo (warns if you are much quieter), refuses a pitch over 6:00,
warns above 5:55, and writes `competition/video/pitch_<date-time>/pitch_final.mp4`, `pitch_captions.srt` and
`pitch_edit.json`. If it refuses, cut words using the order in PITCH_TIMING.md and re-record; never speed the video up.

## 3. Check before anyone sees it
- [ ] Watch `pitch_final.mp4` end to end with sound; the change from demo to presentation sounds even
- [ ] Your face is visible from 1:52 to the end
- [ ] Total length ≤ 6:00 (5:40–5:55 ideal)
- [ ] Every number said or shown appears in TECHNICAL_EVIDENCE.md (31/31, 16/17, 11/11, 0, 0, code repair 0/5)
- [ ] ⚠ lines: the fallback sentence was used (no interviews, customers, pilots, revenue or market size are claimed)
- [ ] Location said correctly: based in Egypt; Egypt and UK first; the UAE as a championship-enabled expansion market
- [ ] Founder line: Ahmad Essam Abdelaziz, AI student at AAST, AI-agent developer
- [ ] Limitations said: prototype, simulated systems, fictional data; code repair not reliable yet
- [ ] No other window, notification, email address or access code on screen
- [ ] Captions: the demo part of `pitch_captions.srt` is final; the presentation part is a **draft** (the script's
      words spread over your speech, slide by slide). Check it against what you actually said, or use YouTube's
      auto-captions and fix the names (IntegrationRescue, Gemini, webhook)
- [ ] The file you submit is a `pitch_<date-time>` folder made from your own recording, never a
      `PREVIEW_synthetic_voice_*` folder

## 4. Publishing (only after Ahmad approves)
- [ ] Upload **Unlisted**; test the link in a private window
- [ ] Record the link in SUBMISSION_READINESS.md and the deck (`deck_data.json`), rebuild the deck
- [ ] Keep the recording, `pitch_edit.json` and the demo's evidence files (`raw.webm`, `events.json`, `edit.json`)
