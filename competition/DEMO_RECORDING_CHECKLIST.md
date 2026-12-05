# Demo recording checklist (two minutes, live Gemini)

Two ways to make the video. **Route A is recommended**: the screen part is recorded automatically from a real live
run on the public demo, paced to `DEMO_SCRIPT_2_MIN.md`, and you add your voice afterwards. Route B is a fully manual
take with Snipping Tool.

Tested on 2026-12-05 against https://integrationrescue-demo.onrender.com: three rehearsal takes, each a real live
Gemini incident that reached VERIFIED (12–13 model calls), cut to exactly 1:52 at 1920×1080, 30 fps. Rehearsal takes
are stamped "REHEARSAL" on every frame and must not be submitted.

## Route A: automated screen take + your voice-over (about 30 minutes)

### 1. Record the screen take (you click Approve yourself)
```powershell
./scripts/dev.ps1 demo-video
```
- A browser window opens on the public demo and the script works through the shots: it selects the featured incident
  "Paid for Pro, still on Free" and **Live AI agent (Gemini)**, starts the run, and follows the agent's investigation,
  root cause and repair evidence.
- The access code is read from your gitignored `.env.render` and injected directly; it never appears on screen.
- **At the human-approval gate the script stops**, rings the terminal bell and prints "YOUR TURN". In that browser
  window, type your name in the approver box and click **Approve & promote**. That click is the real human approval
  shown in the video. Do not click anything earlier: the approval box is already visible during the repair shot, and
  a take approved before "YOUR TURN" is refused by the editor. (Tested 2026-12-05: in manual mode the incident stays
  at `awaiting_approval` until a person clicks.)
- The script then shows the independent verification and the Evaluation lab, and prints the incident id, provider and
  outcome. Output folder: `competition/video/take_<date-time>/` (gitignored), containing `raw.webm` and `events.json`.
- It spends one of the demo's 15 live incidents for the day (about 12–20 free-tier model requests).

### 2. Cut it onto the script timeline
```powershell
./scripts/dev.ps1 demo-cut competition/video/take_<date-time> --burn-subs
```
This writes `draft_cut.mp4` (exactly 1:52), `narration.srt` and `edit.json` into the take folder. The editor
**refuses** a take that is not a live Gemini run, did not reach VERIFIED, or was approved before the gate. It
re-checks the incident's mode and provider on the server that ran it. It also lists the tools the agent actually
called and warns if a narrated check is missing, so that you can adapt that sentence. It speeds up only the agent's waiting
time in shot 3, and the caption shows the real factor (it was 1.1–3× in testing). It also captions the two cuts
(reviewer time and verification wait) and adds the lower-third with the date and incident id. `--burn-subs` puts the
narration on screen as a reading guide. For the final export, leave it off and upload `narration.srt` as captions.

Watch `draft_cut.mp4` once. Check that the LIVE AI AGENT banner, your approval click and the VERIFIED checks are
visible.

### 3. Record your voice-over (Windows **Sound Recorder**, built in)
1. Quiet room; headset or phone-earbud microphone if you have one. Test 10 seconds and listen back.
2. Open `draft_cut.mp4` in **Media Player** (the `--burn-subs` version shows each sentence when to say it).
3. Open **Sound Recorder** (Start → "Sound Recorder"). Press record, then immediately press play on the video, and
   read the narration as it appears. Do not speed up: if you fall behind, pause briefly at the next shot change.
4. Stop. Rename the recording `narration.m4a` and move it into the take folder. One or two retakes are normal.

### 4. Make the final video
```powershell
./scripts/dev.ps1 demo-cut competition/video/take_<date-time> --voice competition/video/take_<date-time>/narration.m4a
```
This writes `final.mp4`: video with captions plus your voice, exactly 1:52. If your voice runs past 1:52 it is cut off:
re-record more tightly rather than speaking faster. (Clipchamp, which ships with Windows 11, also works if you prefer
to drag the voice under the video by hand.)

**Syncing the voice-over (what was done for the 2026-12-05 submission take).** Keep the original recording and make
only timing and level edits with ffmpeg: a uniform delay, a pause lengthened or shortened at a sentence boundary
where a shot needs it, and a gentle volume lift with a limiter. Do not change speed or pitch. Then check frames at
every shot change against when each sentence actually starts (not against the proportional `narration.srt`).

**Moving a shot boundary onto a narration beat (`--recut`).** If a shot change lands badly (a page still loading, a
tab not yet open), give the editor other frames of the same recording:
```powershell
./scripts/dev.ps1 demo-cut competition/video/take_<date-time> --recut competition/video/take_<date-time>/recut.json --voice <synced voice>
```
`recut.json` lists `{"shot": n, "source_s": [start, end]}` entries (optional `"duration"` to hold the last frame).
The editor refuses a recut that touches the sped-up investigation shot, speeds anything up, holds a frame for more
than 1 s, leaves the real approval click out of the approval shot, puts any shot earlier in the recording than the
one before it, or changes the total length. Every shot change that skips recorded time gets a "Cut:" caption, and
`edit.json` records the windows and the reason. Tests: `backend/tests/unit/test_demo_recut.py`.

### 5. Before anyone else sees it
- [ ] Watch `final.mp4` end to end with sound
- [ ] No access code, `.env` content, email address of yours, or other tab is visible (the take shows only the demo)
- [ ] The lower-third shows the real recording date and incident id; no "REHEARSAL" stamp
- [ ] All 12 proofs in DEMO_SCRIPT_2_MIN.md ("What the video must visibly prove") are on screen
- [ ] Keep `raw.webm`, `events.json` and `edit.json`: they prove the run was live and show every edit

## Route B: manual take with Snipping Tool
OBS Studio is not installed (checked 2026-12-05). Windows **Snipping Tool → Record** records the browser window and
the microphone together.
1. Open the public demo in Edge or Chrome, unlock it with the access code **before** you start recording, then set
   zoom to 110% and hide the bookmarks bar.
2. On *New incident*, pick "Paid for Pro, still on Free" and **Live AI agent (Gemini)**.
3. Snipping Tool → Record → select the browser window → Start. Narrate from DEMO_SCRIPT_2_MIN.md while you click
   through. Click **Approve & promote** yourself.
4. Trim in Clipchamp. Caption every cut or speed-up ("waiting cut", "sped up N×").

## Publishing (only after Ahmad approves)
- [ ] Upload as **Unlisted** (YouTube) or as the portal requires; title "IntegrationRescue: 2-minute live agent demo"
- [ ] Add `narration.srt` as English captions
- [ ] Test the link in a private window; put it in the deck (slide 7, `deck_data.json` → `placeholders.video` and
  `placeholders.date`), PLACEHOLDER_REGISTER.md and SUBMISSION_READINESS.md
- [ ] Save the incident evidence: `/api/incidents/<id>` JSON and `/api/incidents/<id>/report.md` (fictional data)
