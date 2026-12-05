# Pitch timing

Measured with `python scripts/script_timing.py competition/DEMO_SCRIPT_2_MIN.md competition/PITCH_SCRIPT_6_MIN.md`.
Counts are narration words, the 🔗 judge-access line included.

| Part | Window | Words | At 130 wpm | At 140 wpm | At 150 wpm |
|---|---|---|---|---|---|
| Demo (finished cut, `final.mp4`, 2026-12-05) | 0:00–1:52 (measured) | see DEMO_SCRIPT_2_MIN | 1:52 | 1:52 | 1:52 |
| Presentation (PITCH_SCRIPT_6_MIN, V2 narration) | 1:52–5:43 | 538 | 4:08 | 3:51 | 3:35 |
| **Full pitch** (1:52 demo + presentation) | **≤ 6:00** | | **6:00** | **5:43** | **5:27** |

At a natural 140 wpm the speech ends at about 5:43; pauses on the numbers and slide changes bring a take to roughly
5:50–5:55. At a slow 130 wpm there is no pause budget, so:

- If a rehearsal goes over 5:55, first drop the 🔗 line (25 words with the close; keep "When software breaks…
  Thank you."), then shorten slide 4 to its first two sentences.
- If a rehearsal is under 5:35, slow down; do not add claims.

## Segment budget (timestamps in the script are proportional to words, 140 wpm)
| Segment | V2 slide | Words | Seconds |
|---|---|---|---|
| The incident | 2 | 45 | 19 |
| Who has it (hypothesis, customer discovery next) | 3 | 45 | 19 |
| The missing layer | 4 | 39 | 17 |
| Solution and workflow (split at "Then a separate verifier") | 5–6 | 83 | 36 |
| Evidence | 9 | 69 | 30 |
| Safety | 10 | 54 | 23 |
| The difference | 11 | 37 | 16 |
| Business model (hypothesis) | 12 | 30 | 13 |
| Market entry (plan) | 13 | 43 | 18 |
| Roadmap | 14 | 24 | 10 |
| Founder and ask | 15 | 45 | 19 |
| Judge access + close | 15 | 25 | 11 |

V2 slides 1, 7 and 8 (title, demo frames, architecture) are left out of the recording deck; the demo video replaces slide 7 and slide 8 is a Q&A backup.
`./scripts/dev.ps1 pitch-cut` refuses a joined pitch longer than 6:00 and warns above 5:55.
Rehearsal rule: three timed run-throughs before recording, with a stopwatch, at your natural pace.
