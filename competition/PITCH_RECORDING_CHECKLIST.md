# Pitch recording checklist (six minutes, face visible)

The pitch is the finished two-minute demo (`competition/video/take_2026-12-05T00-49-52/final.mp4`, 1:52) followed by
about four minutes of you presenting the slides on camera. Everything except your recording is prepared:

| Ready | File / command |
|---|---|
| Narration, timed after the 1:52 demo (523 words, ends about 5:52 at your pace) | `PITCH_SCRIPT_6_MIN.md`, `PITCH_TIMING.md` |
| Teleprompter deck: the competition slides, unchanged (checked pixel-identical), in pitch order, with exactly what to say on each slide in the speaker notes | `IntegrationRescue_Pitch_Recording.pptx` (rebuild: `./scripts/dev.ps1 pitch-deck`) |
| Joining demo + presentation, loudness matched, 6:00 limit enforced, draft captions | `./scripts/dev.ps1 pitch-cut --demo <final.mp4> --talk <recording.mp4>` |

## 0. Before recording (once)
- [ ] Approve the demo video (USER_ACTIONS A6). The pitch reuses it unchanged.
- [ ] Fill the deck assets (A7): photo, email, QR image, video link and date in `deck_data.json`, then
      `python scripts/build_deck.py` and `./scripts/dev.ps1 pitch-deck`. Until then slide 15 shows placeholder boxes,
      and `pitch-deck` warns about them. Do not record with placeholders visible.
- [ ] Open https://integrationrescue-demo.onrender.com the same day, so the 🔗 line ("Judges can try the live demo") is true.
- [ ] Three timed rehearsals with the teleprompter deck at your natural pace (target 3:50–4:00 of speaking).

## 1. Record the presentation: PowerPoint Record (recommended; PowerPoint 365 is installed)
1. Camera at eye level, face lit from the front, plain background; headset or external microphone; quiet room.
   Record a 10-second test and listen back.
2. Open `competition/IntegrationRescue_Pitch_Recording.pptx`, then **Record → From Beginning**.
3. In the recording window: camera **on** (your face appears as a cameo on every slide), microphone selected, and the
   view set to **Teleprompter**, which shows the notes (what to say) beside the camera.
4. Press record, wait one second, and start with slide 2: "What you just saw is a failure no dashboard catches…".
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
- [ ] Captions: the demo part of `pitch_captions.srt` is final; the presentation part is a **draft** (spread by word
      count). Correct its timing, or use YouTube's auto-captions and fix the names (IntegrationRescue, Gemini, webhook)

## 4. Publishing (only after Ahmad approves)
- [ ] Upload **Unlisted**; test the link in a private window
- [ ] Record the link in SUBMISSION_READINESS.md and the deck (`deck_data.json`), rebuild the deck
- [ ] Keep the recording, `pitch_edit.json` and the demo's evidence files (`raw.webm`, `events.json`, `edit.json`)
