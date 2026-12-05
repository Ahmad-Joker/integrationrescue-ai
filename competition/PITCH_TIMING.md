# Pitch timing

Measured with `python scripts/script_timing.py competition/DEMO_SCRIPT_2_MIN.md competition/PITCH_SCRIPT_6_MIN.md`.
Counts are narration words; the ⚠ fallback sentences and the 🔗 judge-access line are included.

| Part | Window | Words | At 130 wpm | At 140 wpm | At 150 wpm |
|---|---|---|---|---|---|
| Demo (finished cut, `final.mp4`, 2026-12-05) | 0:00–1:52 (measured) | see DEMO_SCRIPT_2_MIN | 1:52 | 1:52 | 1:52 |
| Presentation (PITCH_SCRIPT_6_MIN) | 1:52–5:52 | 523 | 4:01 | 3:44 | 3:29 |
| **Full pitch** (1:52 demo + presentation) | **≤ 6:00** | | **5:53** | **5:36** | **5:21** |

At a natural 140 wpm, the speech alone ends at about 5:36. Pauses on the evidence numbers and slide changes bring a
take to roughly 5:45–5:55. At a slow 130 wpm there is almost no pause budget, so:

- If a rehearsal goes over 5:55, first drop the 🔗 line (only valid with a deployment anyway), then the sentence
  "And we're model-agnostic.", then shorten "Today's tools".
- If a rehearsal is under 5:35, slow down; do not add claims.

## Segment budget (timestamps in the script are proportional to words)
| Segment | Slide | Words | Seconds |
|---|---|---|---|
| The incident | 2 | 45 | 21 |
| Who has it | 3 | 45 | 20 |
| Today's tools (now names AI SRE tools too) | 4 | 43 | 20 |
| Solution and workflow | 5–6 | 82 | 38 |
| Evidence | 9 | 61 | 28 |
| Safety | 10 | 51 | 23 |
| Defensibility | 11 | 30 | 14 |
| Business model | 12 | 32 | 15 |
| Market entry (Egypt, UK, UAE expansion) | 13 | 40 | 18 |
| Roadmap | 14 | 24 | 11 |
| Founder and ask | 15 | 45 | 21 |
| Judge access + close | 15 | 25 | 11 |

Slides 1 and 8 (title, architecture) are shown without narration; slide 8 is a Q&A backup.
`./scripts/dev.ps1 pitch-cut` refuses a joined pitch longer than 6:00 and warns above 5:55.
Rehearsal rule: three timed run-throughs before recording, with a stopwatch, at your natural pace.
