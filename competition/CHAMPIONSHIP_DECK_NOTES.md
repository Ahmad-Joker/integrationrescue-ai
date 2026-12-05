# Championship deck: notes, claim map and QA record

| File | What it is |
|---|---|
| `IntegrationRescue_Championship_Final_15_Slides.pptx` | the 15-slide deck: native, editable text and shapes; screenshots are images |
| `IntegrationRescue_Championship_Final_15_Slides.pdf` | PDF export (PowerPoint) |
| `championship_preview/slide01.png … slide15.png`, `contact_sheet.png` | 1920×1080 renders and a contact sheet |
| `IntegrationRescue_Pitch_Recording.pptx` | teleprompter deck for the six-minute recording, built from this deck (slides 2–6, 9–15) |
| `backup/IntegrationRescue_Competition_Deck_2026-12-05_before_championship_redesign.pptx` | the previous deck, unchanged |

Rebuild (Windows, PowerPoint installed):
```powershell
python scripts/build_championship_deck.py
powershell -NoProfile -File scripts/render_championship_deck.ps1
python scripts/build_pitch_recording_deck.py
```
The builder uses python-pptx (system Python). It reads screenshots from `competition/screenshots/`, demo frames from
`competition/assets/demo_frames/` (cut from the recorded demo `raw.webm`) and the QR code from
`competition/assets/qr_demo.png`.

## Design concept: "the green check that lies"
Dashboards show green while the customer is locked out. The deck is built around that contradiction:
- **Palette.** Midnight navy and graphite. Cyan marks AI investigation, emerald appears only for VERIFIED or
  independently proven results, amber marks limits, hypotheses and the human gate, and coral marks the failure.
  Colour therefore carries meaning: a judge can tell what is proven from the colour alone.
- **Type.** Segoe UI Semibold for headlines, Bahnschrift for labels and numbers, Cascadia Mono for code.
  All three ship with Windows, so the deck renders the same on the recording machine.
- **Structure.** One idea per slide and one sentence per headline. The headlines read as the story on their own:
  problem → who → gap → solution → workflow → proof → architecture → evidence → safety → difference → money → market →
  roadmap → close.
- **Honesty markers.** Every claim block carries MEASURED / DEMONSTRATED / HYPOTHESIS / PLANNED. Every slide carries the
  footer "working prototype · simulated systems · fictional data" or a source line.

## Story in one paragraph
A customer pays for Pro and every system reports success, yet the customer is still on Free; no alert fires, and three
teams absorb the cost. Today's tools stop at "202 Accepted", "no exception" or "tests pass". IntegrationRescue starts
from the symptom. A live model investigates across billing, webhooks, code and entitlements, and proposes the smallest
repair. Deterministic code enforces policy and sandbox tests, and a human approves. Then an independent, read-only
verifier proves the business outcome: right plan, one charge, one grant. The evidence is measured and published,
failures included (code repair 0/5). The business model charges for verified outcomes. Go-to-market starts where the
founder has access (Egypt, UK), and the ask is for design partners.

## Claim → evidence map
| Slide | Claim | Label | Evidence |
|---|---|---|---|
| 2 | Billing success, 202, no error, customer still on Free | DEMONSTRATED (simulated) | scenario family `payment_entitlement`; demo run `inc_c2128855e6` |
| 3 | Target customer, pain order, buyer | HYPOTHESIS | MARKET_ANALYSIS.md; slide says interviews are the next step |
| 4 | Category comparison | public descriptions | COMPETITIVE_POSITIONING.md (research 2026-10-31); slide states no head-to-head benchmark run |
| 5 | Real screenshots, live Gemini, 13 model calls, VERIFIED | DEMONSTRATED | `inc_2376f4f829`: docs/TEST_HISTORY.md, docs/VERIFICATION_REPORT.md |
| 6 | 8–23 model calls per incident | MEASURED | TECHNICAL_EVIDENCE.md cost table (run 3 min 8, run 1 max 23) |
| 6 | Patch allow-list `tenants/*.json`, `sync/*.py` | implemented | `security/policy.py`, CLAUDE.md rules |
| 7 | Recorded 5 Dec 2026, live Gemini, 13 model calls, human click, VERIFIED, waits sped up 2× | DEMONSTRATED | `competition/video/take_2026-12-05T00-49-52/events.json` (`model_calls: 13`), `edit.json` |
| 8 | Architecture, trust boundary, real connectors planned | implemented / PLANNED | docs/ARCHITECTURE, SECURITY_MODEL.md |
| 9 | 31/31 diagnoses | MEASURED | TECHNICAL_EVIDENCE.md "All live" row |
| 9 | 16/17 expected outcomes after the tool fix; 4/14 before | MEASURED | TECHNICAL_EVIDENCE.md rows run 1 and runs 2+3 |
| 9 | 11/11 config and trust repairs VERIFIED | MEASURED | docs/LIMITATIONS.md (8 mapping + 3 signing-key) |
| 9 | 0 false success, 0 duplicate charges | MEASURED | 72 recorded runs (LIMITATIONS.md) |
| 9 | Code repair 0/5 | MEASURED (failure) | TECHNICAL_EVIDENCE.md: 0/5 across runs 1–2 (one standalone VERIFIED run is mentioned only in the notes) |
| 10 | Signing-key lesson, regression test | MEASURED | TECHNICAL_EVIDENCE.md safety table; `tests/integration/test_delivery_families.py` |
| 11 | Exists today vs compounding advantage | DEMONSTRATED / HYPOTHESIS | COMPETITIVE_POSITIONING.md |
| 12 | Pricing tiers | HYPOTHESIS | PRICING_AND_UNIT_ECONOMICS.md |
| 12 | 14.2 calls, ~47k / ~0.9k tokens, $0 free tier, paid cost not measured | MEASURED | TECHNICAL_EVIDENCE.md live run 2 cost table |
| 13 | Egypt → UK → UAE → Global, nothing started | PLANNED | GO_TO_MARKET.md |
| 14 | Built / Next / Future, no dates | DEMONSTRATED / PLANNED | NEXT_ACTIONS.md, LIMITATIONS.md |
| 15 | QR → https://integrationrescue-demo.onrender.com | checked | decoded from the rendered slide at 100 %, 50 % and 30 % scale |

Not claimed anywhere: customers, interviews, pilots, revenue, partnerships, market size, competitor benchmarks,
production readiness. The deterministic baseline appears only as "reported separately, not an LLM" (slide 9).

## QA log (three reviews, re-rendered after each fix)
**A. Creative director**
- Slide 4: footnote overlapped the table, so the rows were tightened.
- Slide 5: the insets were cluttered and the number badges covered screenshot text. Rebuilt as one main shot plus two
  insets, with numbered labels above each image.
- Slide 6: the outcome column overflowed. Pills were resized, the outcomes renamed to the product's own states, and
  the note moved.
- Slide 7: the frames were tiny. They were re-cropped to the proof area, with a caption under each.
- Slide 8: the "patch" label crossed the trust boundary. It is now a tag on the arrow. Numbered U-flow arrows were
  added inside the control zone, plus a "read-only tools" arrow.
- Slide 9: a label wrapped into its qualifier.
- Slide 11: "Done?" overlapped its caption.
- Slide 13: text was clipped at the right edge.
- Slide 14: the title collided with the columns.

**B. Skeptical judge (claims)**
- Every number was checked against TECHNICAL_EVIDENCE.md, LIMITATIONS.md and the demo's `events.json`.
- Slide 11's loop label had implied hidden ground truth for every solved customer incident. It now reads "every repair
  ships with a fails-before / passes-after regression test".
- Slide 7's caption had said "13 tool calls", but the frame shows a 12-row tool list (13 is the *model*-call count). It
  now reads "chose each tool call itself".
- A caption assumed the founder's pronoun. It now says "entered a name".

**C. Technical QA**
- The QR code decodes from the rendered PNG.
- All 15 slides have notes with MAIN IDEA / SAY / EVIDENCE / TRANSITION / JUDGE QUESTIONS / SIX-MINUTE PITCH.
- There are no placeholder strings.
- Teleprompter deck slides are pixel-identical to the championship slides.
- Ruff is clean and the backend tests pass.

Internal rubric (author's self-check, **not** a competition score):

| Criterion | Status |
|---|---|
| Story readable from headlines alone | yes |
| One idea per slide | yes |
| Every number sourced | yes |
| Limits visible on the slides, not only in the notes | yes |
| Real screenshots only | yes |

## Founder assets still missing (optional; the deck has no placeholders without them)
1. **Photo** for slide 15: left out on purpose. The prompt said never invent one. Add a real photo if you want one.
2. **Contact email** for slide 15: left out on purpose, for the same reason.
3. **Public demo-video URL**: slide 7 says "Two-minute demo video provided with the submission". Replace it with the
   unlisted link after you approve and upload the video (USER_ACTIONS A6).
4. **Competition registration** (USER_ACTIONS A0), and opening the live demo the day you record, so the "try the live
   demo" line is true.
