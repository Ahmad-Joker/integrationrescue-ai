# Placeholder register (updated 2026-12-05, after the V2 deck and both videos were approved)

Every placeholder that is deliberately left in the submission materials. None can be filled from the repository:
each needs Ahmad or a completed founder action. Search for them with
`grep -rn "PLACEHOLDER\|\[your email\]\|\[recording date\]\|<service>\|<host>" README.md docs competition`.

| # | File(s) | Field | Why it is missing | Who supplies it | Blocks submission? |
|---|---|---|---|---|---|
| 1 | `competition/AGENT_CARD.md`, `docs/JUDGE_ACCESS.md` (and the superseded `deck_data.json` deck) | `[PLACEHOLDER: founder email]` | No public contact email has been provided; it must not be invented | Ahmad (choose a public address) | **Only if the portal asks**: the official page does not require one. `build_submission_folder.py --allow-placeholders` leaves it out of the PDFs |
| 2 | `competition/INTERVIEW_OUTREACH_MESSAGES.md` | `[your email]` | same as 1 | Ahmad | No (needed only for the cold email) |
| 3 | superseded `deck_data.json` deck | `[PLACEHOLDER: founder photo]` | the approved V2 deck has no photo by design | — | No |
| 4 | `deck_data.json` (slide 15), the .pptx, `docs/JUDGE_ACCESS.md` | `[PLACEHOLDER: public demo URL]` | **resolved in docs 2026-12-05**: https://integrationrescue-demo.onrender.com (verified 15/15 twice). Deck slide 15 filled and re-rendered 2026-12-05 | — | resolved |
| 5 | superseded `deck_data.json` deck | `[PLACEHOLDER: QR code to demo]` | **resolved**: the approved V2 deck has the QR code built in (decodes at 100/50/30 %) | — | resolved |
| 6 | superseded `deck_data.json` deck | `[PLACEHOLDER: 2-minute demo video link]` | **resolved for the deck**: V2 slide 7 says the 1:52 recording is supplied separately; the video was recorded and approved 2026-12-05. Its link exists only after upload | Ahmad (upload, A6) | No |
| 7 | `DEMO_SHOT_LIST.md`, `DEMO_BACKUP_PLAN.md` | `[recording date]` | **known**: 5 December 2026 | — | No |
| 8 | `docs/JUDGE_ACCESS.md` | `[PLACEHOLDER: host and plan]` | **resolved 2026-12-05**: Render, free plan | — | — |
| 9 | `docs/DEPLOYMENT.md`, `competition/USER_ACTIONS.md` | `<service>`, `<host>`, `<URL>`, `<the access code>` | command templates: they are filled in when typing the command, never committed | Ahmad at deploy time | No |
| 10 | Pitch script, deck slide 3 | ⚠ fallback sentences ("We're now interviewing…", "That pricing is a hypothesis…") | no interview or pricing evidence exists | Ahmad (A10, B1) | No: the fallbacks are honest as written |

When a placeholder is filled: edit `deck_data.json`, run `python scripts/build_deck.py` and
`powershell -File scripts/render_deck.ps1`, re-check the affected slides (see DECK_QA.md), and update this register.
